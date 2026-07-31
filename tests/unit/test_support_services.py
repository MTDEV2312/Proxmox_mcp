"""Unit tests for Support Domain services logic and API interactions."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.services.cluster_service import ClusterService
from proxmox_mcp.services.node_service import NodeService
from proxmox_mcp.services.storage_service import StorageService
from proxmox_mcp.services.task_service import TaskService


@pytest.fixture
def mock_client() -> ProxmoxClient:
    settings = Settings(
        proxmox_host="pve.example.com",
        proxmox_port=8006,
        proxmox_token_id="root@pam!test",
        proxmox_token_secret="secret-token-1234",
    )
    return ProxmoxClient(settings=settings)


@pytest.mark.asyncio
async def test_cluster_service(mock_client: ProxmoxClient) -> None:
    service = ClusterService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/cluster/status").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"type": "cluster", "name": "cl1", "quorate": 1},
                        {"type": "node", "name": "pve1", "online": 1},
                        {"type": "node", "name": "pve2", "online": 1},
                    ]
                },
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/cluster/resources").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"id": "node/pve1", "type": "node", "status": "online", "cpu": 0.1, "maxcpu": 4, "mem": 1000, "maxmem": 4000},
                        {"id": "node/pve2", "type": "node", "status": "online", "cpu": 0.2, "maxcpu": 4, "mem": 2000, "maxmem": 4000},
                        {"id": "qemu/100", "type": "qemu", "status": "running"},
                        {"id": "lxc/101", "type": "lxc", "status": "running"},
                    ]
                },
            )
        )

        health = await service.get_cluster_health()
        assert health.overall_status == "healthy"
        assert health.quorate is True
        assert health.total_nodes == 2
        assert health.online_nodes == 2
        assert health.offline_nodes == 0
        assert health.total_vms == 1
        assert health.running_vms == 1
        assert health.total_containers == 1
        assert health.running_containers == 1


@pytest.mark.asyncio
async def test_cluster_service_degraded(mock_client: ProxmoxClient) -> None:
    service = ClusterService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/cluster/status").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"type": "cluster", "name": "cl1", "quorate": 1},
                    ]
                },
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/cluster/resources").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"id": "node/pve1", "type": "node", "status": "online", "cpu": 0.1, "maxcpu": 4, "mem": 1000, "maxmem": 4000},
                        {"id": "node/pve2", "type": "node", "status": "offline"},
                    ]
                },
            )
        )

        health = await service.get_cluster_health()
        assert health.overall_status == "degraded"
        assert health.quorate is True
        assert health.online_nodes == 1
        assert health.offline_nodes == 1


@pytest.mark.asyncio
async def test_node_service(mock_client: ProxmoxClient) -> None:
    service = NodeService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes").mock(
            return_value=Response(
                200,
                json={"data": [{"node": "pve1", "status": "online"}]},
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/status").mock(
            return_value=Response(
                200,
                json={"data": {"cpu": 0.1, "uptime": 5000, "pveversion": "8.1.3"}},
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/nodes/offline-node/status").mock(
            return_value=Response(500, json={"message": "Node unreachable"})
        )

        nodes = await service.list_nodes()
        assert len(nodes) == 1
        assert nodes[0].node == "pve1"

        status_online = await service.get_node_status("pve1")
        assert status_online.status == "online"
        assert status_online.pveversion == "8.1.3"

        status_offline = await service.get_node_status("offline-node")
        assert status_offline.status == "offline"


@pytest.mark.asyncio
async def test_storage_service(mock_client: ProxmoxClient) -> None:
    service = StorageService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/storage").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"storage": "local", "type": "dir", "total": 1000, "used": 400},
                        {"storage": "local-lvm", "type": "lvmthin", "total": 2000, "used": 1000},
                    ]
                },
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/storage/local/content").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"volid": "local:iso/ubuntu.iso", "content": "iso", "size": 500},
                        {"volid": "local:vztmpl/alpine.tar.xz", "content": "vztmpl", "size": 100},
                    ]
                },
            )
        )

        pools = await service.list_storage(node="pve1")
        assert len(pools) == 2
        assert pools[0].used_fraction == 0.4

        content_iso = await service.get_storage_content("local", node="pve1", content_type="iso")
        assert len(content_iso) == 1
        assert content_iso[0].volid == "local:iso/ubuntu.iso"


@pytest.mark.asyncio
async def test_task_service(mock_client: ProxmoxClient) -> None:
    service = TaskService(mock_client)
    upid = "UPID:pve1:00001234:00005678:64B0A123:qmstart:100:root@pam:"
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/tasks").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"upid": upid, "node": "pve1", "type": "qmstart", "status": "stopped", "exitstatus": "OK"},
                    ]
                },
            )
        )
        respx.get(f"https://pve.example.com:8006/api2/json/nodes/pve1/tasks/{upid}/status").mock(
            return_value=Response(
                200,
                json={"data": {"upid": upid, "node": "pve1", "status": "stopped", "exitstatus": "OK"}},
            )
        )
        respx.get(f"https://pve.example.com:8006/api2/json/nodes/pve1/tasks/{upid}/log").mock(
            return_value=Response(
                200,
                json={"data": [{"n": 1, "t": "starting vmid 100"}, {"n": 2, "t": "task complete"}]},
            )
        )

        tasks = await service.list_tasks(node="pve1")
        assert len(tasks) == 1
        assert tasks[0].upid == upid

        status = await service.get_task_status("pve1", upid)
        assert status.exitstatus == "OK"

        logs = await service.get_task_log("pve1", upid)
        assert len(logs) == 2
        assert logs[0].t == "starting vmid 100"
