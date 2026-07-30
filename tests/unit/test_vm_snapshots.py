"""Unit tests for VmService snapshot workflows and safety controls."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import ConfirmationRequiredError
from proxmox_mcp.models.vm import VmSnapshotParams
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
async def test_list_vm_snapshots(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"name": "parent-snap", "description": "Base image", "snaptime": 1700000000},
                        {"name": "child-snap", "parent": "parent-snap", "vmstate": 1, "snaptime": 1700001000},
                    ]
                },
            )
        )
        snaps = await service.list_snapshots("pve1", 100)
        assert len(snaps) == 2
        assert snaps[0].name == "parent-snap"
        assert snaps[1].name == "child-snap"
        assert snaps[1].parent == "parent-snap"
        assert snaps[1].vmstate in (1, True)


@pytest.mark.asyncio
async def test_create_vm_snapshot_with_vmstate(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00003000:00000000:60A00000:qmsnapshot:100:root@pam:"},
            )
        )
        params = VmSnapshotParams(
            node="pve1",
            vmid=100,
            snapname="snap-with-ram",
            description="RAM state included",
            vmstate=True,
        )
        res = await service.create_snapshot(params)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00003000:00000000:60A00000:qmsnapshot:100:root@pam:"


@pytest.mark.asyncio
async def test_rollback_vm_snapshot_confirmation_gating(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)

    # Unconfirmed rollback must raise ConfirmationRequiredError
    with pytest.raises(ConfirmationRequiredError):
        await service.rollback_snapshot("pve1", 100, "snap1", confirm=False)

    # Confirmed rollback issues API request
    with respx.mock:
        route = respx.post(
            "https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot/snap1/rollback"
        ).mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00003001:00000000:60A00000:qmrollback:100:root@pam:"},
            )
        )
        res = await service.rollback_snapshot("pve1", 100, "snap1", confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00003001:00000000:60A00000:qmrollback:100:root@pam:"
        assert route.called


@pytest.mark.asyncio
async def test_delete_vm_snapshot_confirmation_gating(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)

    # Unconfirmed deletion must raise ConfirmationRequiredError
    with pytest.raises(ConfirmationRequiredError):
        await service.delete_snapshot("pve1", 100, "snap1", confirm=False)

    # Confirmed deletion issues API request
    with respx.mock:
        route = respx.delete(
            "https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot/snap1"
        ).mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00003002:00000000:60A00000:delsnapshot:100:root@pam:"},
            )
        )
        res = await service.delete_snapshot("pve1", 100, "snap1", confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00003002:00000000:60A00000:delsnapshot:100:root@pam:"
        assert route.called
