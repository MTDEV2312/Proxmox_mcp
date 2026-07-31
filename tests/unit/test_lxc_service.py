"""Unit tests for LxcService business logic, safety guardrails, and feature management."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import ConfirmationRequiredError
from proxmox_mcp.models.lxc import (
    LxcCreateParams,
    LxcFeaturesConfig,
    LxcMountPointConfig,
    LxcNetworkConfig,
    LxcResizeParams,
    LxcSnapshotParams,
)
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
async def test_list_containers(mock_client: ProxmoxClient) -> None:
    """Verify list_containers parses container list items accurately."""
    service = LxcService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/lxc").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"vmid": 200, "name": "ct1", "status": "running", "type": "lxc"},
                        {"vmid": 201, "name": "ct2", "status": "stopped", "type": "lxc"},
                    ]
                },
            )
        )
        cts = await service.list_containers("pve1")
        assert len(cts) == 2
        assert cts[0].vmid == 200
        assert cts[0].name == "ct1"
        assert cts[0].node == "pve1"
        assert cts[1].vmid == 201


@pytest.mark.asyncio
async def test_get_container_status_and_config(mock_client: ProxmoxClient) -> None:
    """Verify get_container_status and get_container_config parsing."""
    service = LxcService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/status/current").mock(
            return_value=Response(
                200,
                json={
                    "data": {
                        "vmid": 200,
                        "name": "ct200",
                        "status": "running",
                        "cpu": 0.02,
                        "cpus": 2,
                        "mem": 256000000,
                        "maxmem": 512000000,
                        "uptime": 7200,
                    }
                },
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/config").mock(
            return_value=Response(
                200,
                json={
                    "data": {
                        "hostname": "ct200",
                        "ostype": "ubuntu",
                        "unprivileged": 1,
                        "features": "nesting=1,keyctl=1",
                        "memory": 512,
                        "cores": 2,
                        "mp0": "local-lvm:vm-200-disk-1,mp=/data,size=10G",
                        "net0": "name=eth0,bridge=vmbr0,ip=dhcp",
                    }
                },
            )
        )

        status = await service.get_container_status("pve1", 200)
        assert status.vmid == 200
        assert status.status == "running"
        assert status.cpus == 2

        config = await service.get_container_config("pve1", 200)
        assert config.vmid == 200
        assert config.hostname == "ct200"
        assert config.unprivileged == 1
        assert "mp0" in config.mount_points
        assert "net0" in config.networks


@pytest.mark.asyncio
async def test_create_container_unprivileged(mock_client: ProxmoxClient) -> None:
    """Verify create_container submits unprivileged=True and parses UPID task ID."""
    service = LxcService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/lxc").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002000:00000000:60A00000:pctcreate:200:root@pam:"},
            )
        )
        params = LxcCreateParams(
            node="pve1",
            vmid=200,
            ostemplate="local:vztmpl/ubuntu-22.04.tar.zst",
            hostname="test-lxc",
            memory=512,
            cores=1,
            unprivileged=True,
        )
        res = await service.create_container(params)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00002000:00000000:60A00000:pctcreate:200:root@pam:"
        assert "test-lxc" in res.message


@pytest.mark.asyncio
async def test_destructive_operations_confirmation_gating(mock_client: ProxmoxClient) -> None:
    """Verify destructive operations enforce explicit confirm=True guardrail."""
    service = LxcService(mock_client)

    # 1. delete_container
    with pytest.raises(ConfirmationRequiredError):
        await service.delete_container("pve1", 200, confirm=False)

    # 2. stop_container
    with pytest.raises(ConfirmationRequiredError):
        await service.stop_container("pve1", 200, confirm=False)

    # 3. shutdown_container
    with pytest.raises(ConfirmationRequiredError):
        await service.shutdown_container("pve1", 200, confirm=False)

    # 4. restart_container
    with pytest.raises(ConfirmationRequiredError):
        await service.restart_container("pve1", 200, confirm=False)

    # Executing delete_container with confirm=True
    with respx.mock:
        respx.delete("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002001:00000000:60A00000:pctdestroy:200:root@pam:"},
            )
        )
        res = await service.delete_container("pve1", 200, confirm=True)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00002001:00000000:60A00000:pctdestroy:200:root@pam:"


@pytest.mark.asyncio
async def test_configure_features_and_bind_mounts(mock_client: ProxmoxClient) -> None:
    """Verify feature configuration and bind mount additions/removals."""
    service = LxcService(mock_client)
    with respx.mock:
        respx.put("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/config").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002002:00000000:60A00000:pctconfig:200:root@pam:"},
            )
        )

        # Configure features
        feats = LxcFeaturesConfig(nesting=True, keyctl=True)
        feat_res = await service.configure_features("pve1", 200, feats)
        assert feat_res.success is True
        assert feat_res.data is not None
        assert "nesting=1,keyctl=1" in feat_res.data["features"]

        # Add bind mount
        mp_params = LxcMountPointConfig(
            node="pve1",
            vmid=200,
            mp="/mnt/data",
            storage="local-lvm",
            size="20G",
            read_only=True,
        )
        mp_res = await service.add_bind_mount(mp_params)
        assert mp_res.success is True

    # Remove bind mount requires confirmation
    with pytest.raises(ConfirmationRequiredError):
        await service.remove_bind_mount("pve1", 200, "mp0", confirm=False)

    with respx.mock:
        respx.put("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/config").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002003:00000000:60A00000:pctconfig:200:root@pam:"},
            )
        )
        rm_res = await service.remove_bind_mount("pve1", 200, "mp0", confirm=True)
        assert rm_res.success is True


@pytest.mark.asyncio
async def test_snapshot_lifecycle(mock_client: ProxmoxClient) -> None:
    """Verify snapshot creation, listing, rollback, and deletion for LXC containers."""
    service = LxcService(mock_client)
    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot").mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002004:00000000:60A00000:pctsnapshot:200:root@pam:"},
            )
        )
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot").mock(
            return_value=Response(
                200,
                json={
                    "data": [
                        {"name": "snap1", "description": "pre-upgrade", "snaptime": 1600000000}
                    ]
                },
            )
        )
        respx.post(
            "https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot/snap1/rollback"
        ).mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002005:00000000:60A00000:pctrollback:200:root@pam:"},
            )
        )
        respx.delete(
            "https://pve.example.com:8006/api2/json/nodes/pve1/lxc/200/snapshot/snap1"
        ).mock(
            return_value=Response(
                200,
                json={"data": "UPID:pve1:00002006:00000000:60A00000:pctdelsnapshot:200:root@pam:"},
            )
        )

        params = LxcSnapshotParams(node="pve1", vmid=200, snapname="snap1", description="pre-upgrade")
        create_res = await service.create_snapshot(params)
        assert create_res.success is True
        assert create_res.task_id == "UPID:pve1:00002004:00000000:60A00000:pctsnapshot:200:root@pam:"

        snaps = await service.list_snapshots("pve1", 200)
        assert len(snaps) == 1
        assert snaps[0].name == "snap1"

        # Rollback requires confirm
        with pytest.raises(ConfirmationRequiredError):
            await service.rollback_snapshot("pve1", 200, "snap1", confirm=False)

        rb_res = await service.rollback_snapshot("pve1", 200, "snap1", confirm=True)
        assert rb_res.success is True

        # Delete snapshot requires confirm
        with pytest.raises(ConfirmationRequiredError):
            await service.delete_snapshot("pve1", 200, "snap1", confirm=False)

        del_res = await service.delete_snapshot("pve1", 200, "snap1", confirm=True)
        assert del_res.success is True
