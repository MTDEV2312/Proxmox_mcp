"""Unit tests for VM FastMCP tools, resources, and prompts."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from proxmox_mcp.config import Settings
from proxmox_mcp.domains.vm import register_vm_domain
from proxmox_mcp.domains.vm.prompts import (
    provision_vm_prompt,
    vm_snapshot_workflow_prompt,
)
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.shared import OperationResult
from proxmox_mcp.models.vm import VmConfig, VmInfo, VmStatus


@pytest.fixture
def mock_service() -> MagicMock:
    service = MagicMock()
    service.list_vms = AsyncMock(
        return_value=[VmInfo(vmid=100, name="test-vm", status="running", node="pve1")]
    )
    service.get_vm_status = AsyncMock(
        return_value=VmStatus(vmid=100, name="test-vm", status="running", node="pve1")
    )
    service.get_vm_config = AsyncMock(
        return_value=VmConfig(vmid=100, name="test-vm", cores=2, memory=2048)
    )
    service.create_vm = AsyncMock(
        return_value=OperationResult(
            success=True, message="VM created", task_id="UPID:pve1:123"
        )
    )
    service.stop_vm = AsyncMock()
    service.stop_vm.side_effect = lambda node, vmid, confirm=False: (
        OperationResult(success=True, message="VM stopped", task_id="UPID:pve1:124")
        if confirm
        else (_ for _ in ()).throw(ValueError("Confirmation required"))
    )
    return service


@pytest.fixture
def test_mcp(mock_service: MagicMock) -> FastMCP:
    app = FastMCP("Test Server")
    settings = Settings(mcp_permission_level="admin")
    security = SecurityMiddleware(settings=settings)
    register_vm_domain(app, service=mock_service, security=security)
    return app


@pytest.mark.asyncio
async def test_tool_registration_and_list_vms(
    test_mcp: FastMCP, mock_service: MagicMock
) -> None:
    res = await test_mcp.call_tool("list_vms", {"node": "pve1"})
    assert res is not None
    mock_service.list_vms.assert_called_once_with(node="pve1")


@pytest.mark.asyncio
async def test_tool_create_vm(test_mcp: FastMCP, mock_service: MagicMock) -> None:
    res = await test_mcp.call_tool(
        "create_vm", {"node": "pve1", "name": "new-vm", "memory": 2048}
    )
    assert res is not None
    mock_service.create_vm.assert_called_once()


@pytest.mark.asyncio
async def test_tool_destructive_stop_vm_gating(
    test_mcp: FastMCP, mock_service: MagicMock
) -> None:
    with pytest.raises(ToolError):
        await test_mcp.call_tool("stop_vm", {"node": "pve1", "vmid": 100, "confirm": False})

    res = await test_mcp.call_tool("stop_vm", {"node": "pve1", "vmid": 100, "confirm": True})
    assert res is not None


@pytest.mark.asyncio
async def test_vm_status_and_config_resources(
    test_mcp: FastMCP, mock_service: MagicMock
) -> None:
    status_res = await test_mcp.read_resource("vm://pve1/100/status")
    status_content = status_res.contents[0].content
    assert "running" in status_content
    mock_service.get_vm_status.assert_called_with("pve1", 100)

    config_res = await test_mcp.read_resource("vm://pve1/100/config")
    config_content = config_res.contents[0].content
    assert "test-vm" in config_content
    mock_service.get_vm_config.assert_called_with("pve1", 100)


def test_vm_prompts_direct() -> None:
    text = provision_vm_prompt(node="pve1", name="web-server")
    assert "web-server" in text
    assert "pve1" in text

    snap_text = vm_snapshot_workflow_prompt(node="pve1", vmid=100)
    assert "100" in snap_text
