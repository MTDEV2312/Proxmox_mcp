"""Unit tests for LxcService snapshot workflows and safety controls."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import ConfirmationRequiredError
from proxmox_mcp.models.lxc import LxcSnapshotParams
from proxmox_mcp.services.lxc_service import LxcService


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
async def test_list_lxc_snapshots(mock_client: ProxmoxClient) -> None:
    service = LxcService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"name": "snap-root", "description": "Root snapshot", "snaptime": 1700000000},
                        {"name": "temp-backup", "parent": "snap-root", "snaptime": 1700002000},
                    ]
                },
            )
        )
        snaps = await service.list_snapshots("pve1", 200)
        assert len(snaps) == 2
        assert snaps[0].name == "snap-root"
        assert snaps[1].name == "temp-backup"
        assert snaps[1].parent == "snap-root"


@pytest.mark.asyncio
async def test_create_lxc_snapshot(mock_client: ProxmoxClient) -> None:
    service = LxcService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00004000:00000000:60A00000:vzsnapshot:200:root@pam:"},
            )
        )
        params = LxcSnapshotParams(
            node="pve1",
            vmid=200,
            snapname="temp-backup",
            description="Pre-update container backup",
        )
        res = await service.create_snapshot(params)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00004000:00000000:60A00000:vzsnapshot:200:root@pam:"


@pytest.mark.asyncio
async def test_rollback_lxc_snapshot_confirmation_gating(mock_client: ProxmoxClient) -> None:
    service = LxcService(mock_client)

    # Unconfirmed rollback must raise ConfirmationRequiredError
    with pytest.raises(ConfirmationRequiredError):
        await service.rollback_snapshot("pve1", 200, "temp-backup", confirm=False)

    # Confirmed rollback issues API request
    with respx.mock:
        route = respx.post(
            "https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot/temp-backup/rollback"
        ).mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00004001:00000000:60A00000:vzrollback:200:root@pam:"},
            )
        )
        res = await service.rollback_snapshot("pve1", 200, "temp-backup", confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00004001:00000000:60A00000:vzrollback:200:root@pam:"
        assert route.called


@pytest.mark.asyncio
async def test_delete_lxc_snapshot_confirmation_gating(mock_client: ProxmoxClient) -> None:
    service = LxcService(mock_client)

    # Unconfirmed deletion must raise ConfirmationRequiredError
    with pytest.raises(ConfirmationRequiredError):
        await service.delete_snapshot("pve1", 200, "temp-backup", confirm=False)

    # Confirmed deletion issues API request
    with respx.mock:
        route = respx.delete(
            "https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot/temp-backup"
        ).mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00004002:00000000:60A00000:delsnapshot:200:root@pam:"},
            )
        )
        res = await service.delete_snapshot("pve1", 200, "temp-backup", confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00004002:00000000:60A00000:delsnapshot:200:root@pam:"
        assert route.called
