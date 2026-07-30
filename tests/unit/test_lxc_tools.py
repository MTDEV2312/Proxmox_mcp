"""Unit tests for LXC FastMCP tools, resources, and prompts."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from proxmox_mcp.config import Settings
from proxmox_mcp.domains.lxc import register_lxc_domain
from proxmox_mcp.domains.lxc.prompts import (
    lxc_troubleshooting_prompt,
    provision_container_prompt,
)
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.lxc import LxcConfig, LxcInfo, LxcStatus
from proxmox_mcp.models.shared import OperationResult


@pytest.fixture
def mock_lxc_service() -> MagicMock:
    service = MagicMock()
    service.list_containers = AsyncMock(
        return_value=[LxcInfo(vmid=200, name="test-ct", status="running", node="pve1")]
    )
    service.get_container_status = AsyncMock(
        return_value=LxcStatus(vmid=200, name="test-ct", status="running", node="pve1")
    )
    service.get_container_config = AsyncMock(
        return_value=LxcConfig(vmid=200, hostname="test-ct", cores=1, memory=512, unprivileged=True)
    )
    service.create_container = AsyncMock(
        return_value=OperationResult(
            success=True, message="LXC Container created", task_id="UPID:pve1:200"
        )
    )
    service.delete_container = AsyncMock()
    service.delete_container.side_effect = lambda node, vmid, destroy_unreferenced_disks=True, confirm=False: (
        OperationResult(success=True, message="Container deleted", task_id="UPID:pve1:201")
        if confirm
        else (_ for _ in ()).throw(ValueError("Confirmation required"))
    )
    return service


@pytest.fixture
def test_mcp(mock_lxc_service: MagicMock) -> FastMCP:
    app = FastMCP("Test LXC Server")
    settings = Settings(mcp_permission_level="admin")
    security = SecurityMiddleware(settings=settings)
    register_lxc_domain(app, service=mock_lxc_service, security=security)
    return app


@pytest.mark.asyncio
async def test_tool_list_containers(
    test_mcp: FastMCP, mock_lxc_service: MagicMock
) -> None:
    """Verify calling list_containers tool invokes service.list_containers."""
    res = await test_mcp.call_tool("list_containers", {"node": "pve1"})
    assert res is not None
    mock_lxc_service.list_containers.assert_called_once_with(node="pve1")


@pytest.mark.asyncio
async def test_tool_create_container(
    test_mcp: FastMCP, mock_lxc_service: MagicMock
) -> None:
    """Verify calling create_container tool passes parameters to service."""
    res = await test_mcp.call_tool(
        "create_container",
        {
            "node": "pve1",
            "ostemplate": "local:vztmpl/ubuntu-22.04.tar.zst",
            "hostname": "new-ct",
            "unprivileged": True,
        },
    )
    assert res is not None
    mock_lxc_service.create_container.assert_called_once()


@pytest.mark.asyncio
async def test_tool_destructive_delete_container_gating(
    test_mcp: FastMCP, mock_lxc_service: MagicMock
) -> None:
    """Verify destructive delete_container tool blocks confirm=False and passes confirm=True."""
    with pytest.raises(ToolError):
        await test_mcp.call_tool(
            "delete_container", {"node": "pve1", "vmid": 200, "confirm": False}
        )

    res = await test_mcp.call_tool(
        "delete_container", {"node": "pve1", "vmid": 200, "confirm": True}
    )
    assert res is not None


@pytest.mark.asyncio
async def test_lxc_status_and_config_resources(
    test_mcp: FastMCP, mock_lxc_service: MagicMock
) -> None:
    """Verify reading status and config resources for LXC containers."""
    status_res = await test_mcp.read_resource("lxc://pve1/200/status")
    status_content = status_res.contents[0].content
    assert "running" in status_content
    mock_lxc_service.get_container_status.assert_called_with("pve1", 200)

    config_res = await test_mcp.read_resource("lxc://pve1/200/config")
    config_content = config_res.contents[0].content
    assert "test-ct" in config_content
    mock_lxc_service.get_container_config.assert_called_with("pve1", 200)

    # Test container:// scheme alias
    c_status_res = await test_mcp.read_resource("container://pve1/200/status")
    c_status_content = c_status_res.contents[0].content
    assert "running" in c_status_content

    c_config_res = await test_mcp.read_resource("container://pve1/200/config")
    c_config_content = c_config_res.contents[0].content
    assert "test-ct" in c_config_content


def test_lxc_prompts_direct() -> None:
    """Verify prompt output content for LXC provisioning and troubleshooting."""
    text = provision_container_prompt(
        node="pve1",
        hostname="db-ct",
        ostemplate="local:vztmpl/debian-12.tar.zst",
        unprivileged=True,
    )
    assert "db-ct" in text
    assert "pve1" in text
    assert "unprivileged=True" in text

    tb_text = lxc_troubleshooting_prompt(node="pve1", vmid=200, issue="CPU spike")
    assert "200" in tb_text
    assert "CPU spike" in tb_text
