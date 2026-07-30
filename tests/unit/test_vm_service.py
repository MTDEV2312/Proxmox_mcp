"""Unit tests for VmService business logic and confirmation gating."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import ConfirmationRequiredError
from proxmox_mcp.models.vm import (
    VmCloneParams,
    VmCreateParams,
    VmMigrateParams,
    VmSnapshotParams,
)
from proxmox_mcp.services.vm_service import VmService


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
async def test_list_vms(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"vmid": 100, "name": "vm1", "status": "running"},
                        {"vmid": 101, "name": "vm2", "status": "stopped"},
                    ]
                },
            )
        )
        vms = await service.list_vms("pve1")
        assert len(vms) == 2
        assert vms[0].vmid == 100
        assert vms[0].name == "vm1"
        assert vms[0].node == "pve1"
        assert vms[1].vmid == 101


@pytest.mark.asyncio
async def test_get_vm_status(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/status/current").mock(
            return_value=Response(
                200,
                json={
                    "data": {
                        "vmid": 100,
                        "name": "test-vm",
                        "status": "running",
                        "cpu": 0.05,
                        "cpus": 2,
                        "mem": 1024000000,
                        "maxmem": 2048000000,
                        "uptime": 3600,
                    }
                },
            )
        )
        status = await service.get_vm_status("pve1", 100)
        assert status.vmid == 100
        assert status.status == "running"
        assert status.cpus == 2


@pytest.mark.asyncio
async def test_create_vm(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00001234:00000000:60A00000:qmcreate:100:root@pam:"},
            )
        )
        params = VmCreateParams(node="pve1", vmid=100, name="new-vm", memory=2048, cores=2)
        res = await service.create_vm(params)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00001234:00000000:60A00000:qmcreate:100:root@pam:"


@pytest.mark.asyncio
async def test_destructive_stop_vm_requires_confirmation(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with pytest.raises(ConfirmationRequiredError):
        await service.stop_vm("pve1", 100, confirm=False)


@pytest.mark.asyncio
async def test_destructive_stop_vm_with_confirmation(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/status/stop").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00001235:00000000:60A00000:qmstop:100:root@pam:"},
            )
        )
        res = await service.stop_vm("pve1", 100, confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00001235:00000000:60A00000:qmstop:100:root@pam:"


@pytest.mark.asyncio
async def test_destructive_delete_vm_gating(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with pytest.raises(ConfirmationRequiredError):
        await service.delete_vm("pve1", 100, confirm=False)

    with respx.mock:
        respx.delete("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00001236:00000000:60A00000:qmdestroy:100:root@pam:"},
            )
        )
        res = await service.delete_vm("pve1", 100, confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00001236:00000000:60A00000:qmdestroy:100:root@pam:"


@pytest.mark.asyncio
async def test_snapshot_lifecycle(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00001237:00000000:60A00000:qmsnapshot:100:root@pam:"},
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"name": "snap1", "description": "pre-update", "snaptime": 1600000000}
                    ]
                },
            )
        )

        params = VmSnapshotParams(node="pve1", vmid=100, snapname="snap1", description="pre-update")
        create_res = await service.create_snapshot(params)
        assert create_res.success is True
        assert create_res.task_id == "UPID:pve1:00001237:00000000:60A00000:qmsnapshot:100:root@pam:"

        snaps = await service.list_snapshots("pve1", 100)
        assert len(snaps) == 1
        assert snaps[0].name == "snap1"
