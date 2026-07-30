"""FastMCP Resources for QEMU Virtual Machines."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from proxmox_mcp.services.vm_service import VmService


def register_vm_resources(
    mcp: FastMCP,
    service: VmService | None = None,
) -> None:
    """Register VM domain resources with FastMCP server."""
    vm_service = service or VmService()

    @mcp.resource("vm://{node}/{vmid}/status")
    async def get_vm_status_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing live JSON status of a QEMU VM."""
        status = await vm_service.get_vm_status(node, int(vmid))
        return status.model_dump_json(indent=2)

    @mcp.resource("vm://{node}/{vmid}/config")
    async def get_vm_config_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing full JSON configuration of a QEMU VM."""
        config = await vm_service.get_vm_config(node, int(vmid))
        return config.model_dump_json(indent=2)

    @mcp.resource("vm://{node}/{vmid}/snapshots")
    async def get_vm_snapshots_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing formatted JSON snapshot tree structure of a QEMU VM."""
        snapshots = await vm_service.list_snapshots(node, int(vmid))
        return json.dumps([s.model_dump() for s in snapshots], indent=2)

    @mcp.resource("vm://{node}/{vmid}/cloudinit")
    async def get_vm_cloudinit_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing Cloud-Init configuration of a QEMU VM."""
        config = await vm_service.get_cloudinit_config(node, int(vmid))
        return config.model_dump_json(indent=2)
