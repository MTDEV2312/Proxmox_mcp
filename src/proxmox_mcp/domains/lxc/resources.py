"""FastMCP Resources for LXC Containers."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.services.lxc_service import LxcService


def register_lxc_resources(
    mcp: FastMCP,
    service: LxcService | None = None,
) -> None:
    """Register LXC domain resources with FastMCP server."""
    lxc_service = service or LxcService()

    @mcp.resource("lxc://{node}/{vmid}/status")
    async def get_lxc_status_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing live JSON status of an LXC container."""
        status = await lxc_service.get_container_status(node, int(vmid))
        return status.model_dump_json(indent=2)

    @mcp.resource("lxc://{node}/{vmid}/config")
    async def get_lxc_config_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing full JSON configuration of an LXC container."""
        config = await lxc_service.get_container_config(node, int(vmid))
        return config.model_dump_json(indent=2)

    @mcp.resource("container://{node}/{vmid}/status")
    async def get_container_status_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing live JSON status of an LXC container (container:// alias)."""
        status = await lxc_service.get_container_status(node, int(vmid))
        return status.model_dump_json(indent=2)

    @mcp.resource("container://{node}/{vmid}/config")
    async def get_container_config_resource(node: str, vmid: str) -> str:
        """Resource endpoint providing full JSON configuration of an LXC container (container:// alias)."""
        config = await lxc_service.get_container_config(node, int(vmid))
        return config.model_dump_json(indent=2)
