"""Unit tests for Support Domain FastMCP tools, resources, and prompts."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from fastmcp import FastMCP

from proxmox_mcp.domains.cluster import register_cluster_domain
from proxmox_mcp.domains.cluster.prompts import cluster_diagnostics_prompt
from proxmox_mcp.domains.nodes import register_node_domain
from proxmox_mcp.domains.nodes.prompts import node_diagnostics_prompt
from proxmox_mcp.domains.storage import register_storage_domain
from proxmox_mcp.domains.storage.prompts import storage_inspection_prompt
from proxmox_mcp.domains.tasks import register_task_domain
from proxmox_mcp.domains.tasks.prompts import task_troubleshooting_prompt
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.cluster import ClusterHealthSummary, ClusterResource
from proxmox_mcp.models.nodes import NodeInfo, NodeStatus
from proxmox_mcp.models.storage import StorageContent, StorageInfo
from proxmox_mcp.models.tasks import TaskInfo, TaskLogEntry


@pytest.fixture
def mock_cluster_service() -> MagicMock:
    service = MagicMock()
    service.get_cluster_health = AsyncMock(
        return_value=ClusterHealthSummary(
            overall_status="healthy",
            quorate=True,
            total_nodes=2,
            online_nodes=2,
            offline_nodes=0,
            total_vms=2,
            running_vms=2,
            total_containers=1,
            running_containers=1,
        )
    )
    service.get_cluster_resources = AsyncMock(
        return_value=[ClusterResource(id="node/pve1", type="node", status="online")]
    )
    return service


@pytest.fixture
def mock_node_service() -> MagicMock:
    service = MagicMock()
    service.list_nodes = AsyncMock(
        return_value=[NodeInfo(node="pve1", status="online")]
    )
    service.get_node_status = AsyncMock(
        return_value=NodeStatus(node="pve1", status="online", pveversion="8.1.3")
    )
    service.get_node_storage = AsyncMock(
        return_value=[StorageInfo(storage="local", type="dir")]
    )
    return service


@pytest.fixture
def mock_storage_service() -> MagicMock:
    service = MagicMock()
    service.list_storage = AsyncMock(
        return_value=[StorageInfo(storage="local-lvm", type="lvmthin")]
    )
    service.get_storage_status = AsyncMock(
        return_value=StorageInfo(storage="local-lvm", type="lvmthin", status="active")
    )
    service.get_storage_content = AsyncMock(
        return_value=[StorageContent(volid="local-lvm:vm-100-disk-0", content="images")]
    )
    return service


@pytest.fixture
def mock_task_service() -> MagicMock:
    service = MagicMock()
    service.list_tasks = AsyncMock(
        return_value=[TaskInfo(upid="UPID:pve1:123", node="pve1", status="stopped", exitstatus="OK")]
    )
    service.get_task_status = AsyncMock(
        return_value=TaskInfo(upid="UPID:pve1:123", node="pve1", status="stopped", exitstatus="OK")
    )
    service.get_task_log = AsyncMock(
        return_value=[TaskLogEntry(n=1, t="task start")]
    )
    return service


@pytest.fixture
def test_mcp(
    mock_cluster_service: MagicMock,
    mock_node_service: MagicMock,
    mock_storage_service: MagicMock,
    mock_task_service: MagicMock,
) -> FastMCP:
    app = FastMCP("Support Domain Test Server")
    sec = SecurityMiddleware()
    register_cluster_domain(app, service=mock_cluster_service, security=sec)
    register_node_domain(app, service=mock_node_service, security=sec)
    register_storage_domain(app, service=mock_storage_service, security=sec)
    register_task_domain(app, service=mock_task_service, security=sec)
    return app


@pytest.mark.asyncio
async def test_cluster_tools_and_resources(
    test_mcp: FastMCP,
    mock_cluster_service: MagicMock,
) -> None:
    res = await test_mcp.call_tool("cluster_health", {})
    assert res is not None
    mock_cluster_service.get_cluster_health.assert_called_once()

    res_res = await test_mcp.call_tool("cluster_resources", {"type_filter": "node"})
    assert res_res is not None
    mock_cluster_service.get_cluster_resources.assert_called_with(type_filter="node")

    summary_resource = await test_mcp.read_resource("cluster://summary")
    assert "healthy" in summary_resource.contents[0].content


@pytest.mark.asyncio
async def test_node_tools_and_resources(
    test_mcp: FastMCP,
    mock_node_service: MagicMock,
) -> None:
    nodes = await test_mcp.call_tool("list_nodes", {})
    assert nodes is not None
    mock_node_service.list_nodes.assert_called_once()

    status = await test_mcp.call_tool("node_status", {"node": "pve1"})
    assert status is not None
    mock_node_service.get_node_status.assert_called_with(node="pve1")

    node_res = await test_mcp.read_resource("node://pve1/status")
    assert "pve1" in node_res.contents[0].content


@pytest.mark.asyncio
async def test_storage_tools_and_resources(
    test_mcp: FastMCP,
    mock_storage_service: MagicMock,
) -> None:
    pools = await test_mcp.call_tool("list_storage", {"node": "pve1"})
    assert pools is not None
    mock_storage_service.list_storage.assert_called_with(node="pve1")

    content = await test_mcp.call_tool(
        "storage_content",
        {"storage": "local-lvm", "node": "pve1", "content_type": "images"},
    )
    assert content is not None
    mock_storage_service.get_storage_content.assert_called_with(
        storage="local-lvm",
        node="pve1",
        content_type="images",
    )

    storage_res = await test_mcp.read_resource("storage://pve1/summary")
    assert "local-lvm" in storage_res.contents[0].content


@pytest.mark.asyncio
async def test_task_tools_and_resources(
    test_mcp: FastMCP,
    mock_task_service: MagicMock,
) -> None:
    tasks = await test_mcp.call_tool("recent_tasks", {"node": "pve1", "limit": 10})
    assert tasks is not None

    status = await test_mcp.call_tool("task_status", {"node": "pve1", "upid": "UPID:pve1:123"})
    assert status is not None

    task_res = await test_mcp.read_resource("task://pve1/UPID:pve1:123/log")
    assert "task start" in task_res.contents[0].content


def test_prompts() -> None:
    assert "Cluster Health Diagnostics" in cluster_diagnostics_prompt()
    assert "pve1" in node_diagnostics_prompt("pve1")
    assert "local-lvm" in storage_inspection_prompt("pve1", "local-lvm")
    assert "UPID" in task_troubleshooting_prompt("pve1", upid="UPID:pve1:123")
