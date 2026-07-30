"""Unit tests for AuditLogger and AuditEntry records."""

from __future__ import annotations

import json
from pathlib import Path

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.audit import AuditLogger
from proxmox_mcp.models.security import AuditEntry, OperationType, PermissionLevel


def test_audit_entry_serialization() -> None:
    """Verify AuditEntry field serialization to JSON."""
    entry = AuditEntry(
        tool_name="stop_vm",
        permission_level=PermissionLevel.OPERATOR,
        operation_type=OperationType.DESTRUCTIVE,
        parameters={"node": "pve1", "vmid": 100, "confirm": True},
        user_context="user1",
        success=True,
        duration_ms=123.4,
        task_id="UPID:pve1:0001::qmstop:100:root@pam:",
    )

    data = json.loads(entry.model_dump_json())
    assert data["tool_name"] == "stop_vm"
    assert data["permission_level"] == "operator"
    assert data["operation_type"] == "destructive"
    assert data["parameters"] == {"node": "pve1", "vmid": 100, "confirm": True}
    assert data["success"] is True
    assert data["task_id"] == "UPID:pve1:0001::qmstop:100:root@pam:"


def test_audit_logger_file_output(tmp_path: Path) -> None:
    """Verify AuditLogger appends JSON lines to configured log file."""
    log_file = tmp_path / "test_audit.log"
    settings = Settings(mcp_audit_enabled=True, audit_log_file=str(log_file))
    logger = AuditLogger(settings=settings, file_path=log_file, to_stdout=False)

    entry1 = AuditEntry(
        tool_name="list_vms",
        permission_level=PermissionLevel.READ_ONLY,
        operation_type=OperationType.READ,
        parameters={"node": "pve1"},
        success=True,
    )
    entry2 = AuditEntry(
        tool_name="delete_vm",
        permission_level=PermissionLevel.ADMIN,
        operation_type=OperationType.DESTRUCTIVE,
        parameters={"node": "pve1", "vmid": 105, "confirm": True},
        success=True,
    )

    logger.log(entry1)
    logger.log(entry2)

    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2

    parsed1 = json.loads(lines[0])
    parsed2 = json.loads(lines[1])

    assert parsed1["tool_name"] == "list_vms"
    assert parsed2["tool_name"] == "delete_vm"


def test_audit_logger_disabled(tmp_path: Path) -> None:
    """Verify AuditLogger does not write when mcp_audit_enabled is False."""
    log_file = tmp_path / "disabled_audit.log"
    settings = Settings(mcp_audit_enabled=False, audit_log_file=str(log_file))
    logger = AuditLogger(settings=settings, file_path=log_file, to_stdout=False)

    entry = AuditEntry(
        tool_name="list_vms",
        permission_level=PermissionLevel.READ_ONLY,
        operation_type=OperationType.READ,
        success=True,
    )
    logger.log(entry)

    assert not log_file.exists()
