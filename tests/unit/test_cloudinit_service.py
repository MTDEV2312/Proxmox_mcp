"""Unit tests for VmService Cloud-Init drive auto-binding and ISO regeneration."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.models.cloudinit import CloudInitConfig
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
async def test_configure_cloudinit_auto_attach_drive(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        # GET config returns VM config without cloud-init drive
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/config").mock(
            return_value=Response(200, json={"data": {"scsi0": "local-lvm:vm-100-disk-0,size=32G"}})
        )
        # POST config (auto-attach ide2 & parameters update)
        post_config_route = respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/config").mock(
            return_value=Response(200, json={"data": "UPID:pve1:00001000:00000000:60A00000:qmconfig:100:root@pam:"})
        )
        # PUT cloudinit regeneration
        put_cloudinit_route = respx.put("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/cloudinit").mock(
            return_value=Response(200, json={"data": "UPID:pve1:00001001:00000000:60A00000:qmcloudinit:100:root@pam:"})
        )

        params = CloudInitConfig(
            node="pve1",
            vmid=100,
            ciuser="admin",
            ipconfig0="ip=192.168.1.50/24,gw=192.168.1.1",
        )
        res = await service.configure_cloudinit(params)

        assert res.success is True
        assert post_config_route.called
        assert put_cloudinit_route.called


@pytest.mark.asyncio
async def test_configure_cloudinit_existing_drive(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        # GET config returns VM config with cloud-init drive on ide2
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/config").mock(
            return_value=Response(200, json={"data": {"ide2": "local-lvm:vm-100-cloudinit,media=cdrom"}})
        )
        post_config_route = respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/config").mock(
            return_value=Response(200, json={"data": "UPID:pve1:00001000:00000000:60A00000:qmconfig:100:root@pam:"})
        )
        respx.put("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/cloudinit").mock(
            return_value=Response(200, json={"data": "UPID:pve1:00001001:00000000:60A00000:qmcloudinit:100:root@pam:"})
        )

        params = CloudInitConfig(node="pve1", vmid=100, ciuser="admin")
        res = await service.configure_cloudinit(params)

        assert res.success is True
        # Only 1 POST call for config parameters (no auto-attach ide2 call)
        assert post_config_route.call_count == 1


@pytest.mark.asyncio
async def test_get_cloudinit_config(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/config").mock(
            return_value=Response(
                200,
                json={
                    "data": {
                        "ciuser": "sysadmin",
                        "ipconfig0": "ip=10.0.0.10/24,gw=10.0.0.1",
                        "nameserver": "1.1.1.1",
                        "cores": 4,
                    }
                },
            )
        )
        config = await service.get_cloudinit_config("pve1", 100)
        assert config.ciuser == "sysadmin"
        assert config.ipconfig0 == "ip=10.0.0.10/24,gw=10.0.0.1"
        assert config.nameserver == "1.1.1.1"
        assert config.node == "pve1"
        assert config.vmid == 100


@pytest.mark.asyncio
async def test_regenerate_cloudinit_drive(mock_client: ProxmoxClient) -> None:
    service = VmService(mock_client)
    with respx.mock:
        respx.put("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/cloudinit").mock(
            return_value=Response(200, json={"data": "UPID:pve1:00002000:00000000:60A00000:qmcloudinit:100:root@pam:"})
        )
        res = await service.regenerate_cloudinit_drive("pve1", 100)
        assert res.success is True
        assert res.task_id == "UPID:pve1:00002000:00000000:60A00000:qmcloudinit:100:root@pam:"
