"""Unit tests for SecurityMiddleware permission gating and confirmation requirement."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.audit import AuditLogger
from proxmox_mcp.infrastructure.exceptions import (
    ConfirmationRequiredError,
    PermissionDeniedError,
)
from proxmox_mcp.infrastructure.middleware import (
    SecurityMiddleware,
    is_permission_allowed,
)
from proxmox_mcp.models.security import OperationType, PermissionLevel


def test_is_permission_allowed() -> None:
    """Verify permission level hierarchy comparison."""
    assert is_permission_allowed(PermissionLevel.ADMIN, PermissionLevel.READ_ONLY) is True
    assert is_permission_allowed(PermissionLevel.ADMIN, PermissionLevel.OPERATOR) is True
    assert is_permission_allowed(PermissionLevel.ADMIN, PermissionLevel.ADMIN) is True

    assert is_permission_allowed(PermissionLevel.OPERATOR, PermissionLevel.READ_ONLY) is True
    assert is_permission_allowed(PermissionLevel.OPERATOR, PermissionLevel.OPERATOR) is True
    assert is_permission_allowed(PermissionLevel.OPERATOR, PermissionLevel.ADMIN) is False

    assert is_permission_allowed(PermissionLevel.READ_ONLY, PermissionLevel.READ_ONLY) is True
    assert is_permission_allowed(PermissionLevel.READ_ONLY, PermissionLevel.OPERATOR) is False
    assert is_permission_allowed(PermissionLevel.READ_ONLY, PermissionLevel.ADMIN) is False


@pytest.mark.asyncio
async def test_permission_level_enforcement() -> None:
    """Verify that insufficient permission level raises PermissionDeniedError."""
    settings = Settings(mcp_permission_level="read_only")
    middleware = SecurityMiddleware(settings=settings)

    async def dummy_tool() -> dict[str, Any]:
        return {"status": "ok"}

    with pytest.raises(PermissionDeniedError):
        await middleware.execute_tool(
            tool_name="create_vm",
            required_level=PermissionLevel.OPERATOR,
            operation_type=OperationType.WRITE,
            func=dummy_tool,
        )


@pytest.mark.asyncio
async def test_destructive_operation_confirmation_scenario_4(tmp_path: Path) -> None:
    """Scenario 4: Destructive operation without confirm=true raises ConfirmationRequiredError and records audit."""
    log_file = tmp_path / "scenario_4_audit.log"
    settings = Settings(mcp_permission_level="admin", audit_log_file=str(log_file))
    audit_logger = AuditLogger(settings=settings, file_path=log_file, to_stdout=False)
    middleware = SecurityMiddleware(settings=settings, audit_logger=audit_logger)

    called = False

    async def delete_vm_tool(node: str, vmid: int, confirm: bool = False) -> dict[str, Any]:
        nonlocal called
        called = True
        return {"success": True}

    # Invoke without confirm=True
    with pytest.raises(ConfirmationRequiredError):
        await middleware.execute_tool(
            tool_name="delete_vm",
            required_level=PermissionLevel.ADMIN,
            operation_type=OperationType.DESTRUCTIVE,
            func=delete_vm_tool,
            node="pve1",
            vmid=100,
            confirm=False,
        )

    # Tool function MUST NOT have been called
    assert called is False

    # Audit log MUST contain blocked attempt
    assert log_file.exists()
    content = log_file.read_text(encoding="utf-8")
    assert "delete_vm" in content
    assert "Operation 'delete_vm' is destructive. Add confirm=true to proceed." in content


@pytest.mark.asyncio
async def test_destructive_operation_proceeds_with_confirm(tmp_path: Path) -> None:
    """Verify destructive operation executes when confirm=True is passed."""
    log_file = tmp_path / "confirm_ok_audit.log"
    settings = Settings(mcp_permission_level="admin", audit_log_file=str(log_file))
    audit_logger = AuditLogger(settings=settings, file_path=log_file, to_stdout=False)
    middleware = SecurityMiddleware(settings=settings, audit_logger=audit_logger)

    async def delete_vm_tool(node: str, vmid: int, confirm: bool = False) -> dict[str, Any]:
        return {"success": True, "task_id": "UPID:pve1:001::qmdelete:100:root@pam:"}

    result = await middleware.execute_tool(
        tool_name="delete_vm",
        required_level=PermissionLevel.ADMIN,
        operation_type=OperationType.DESTRUCTIVE,
        func=delete_vm_tool,
        node="pve1",
        vmid=100,
        confirm=True,
    )

    assert result == {"success": True, "task_id": "UPID:pve1:001::qmdelete:100:root@pam:"}
    content = log_file.read_text(encoding="utf-8")
    assert "UPID:pve1:001::qmdelete:100:root@pam:" in content
