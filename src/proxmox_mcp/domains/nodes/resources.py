"""FastMCP Resources for Proxmox Node domain."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from proxmox_mcp.services.node_service import NodeService


def register_node_resources(
    mcp: FastMCP,
    service: NodeService | None = None,
) -> None:
    """Register Node domain resources with FastMCP server."""
    node_service = service or NodeService()

    @mcp.resource("node://{node}/status")
    async def get_node_status_resource(node: str) -> str:
        """Resource endpoint providing live JSON status of a node."""
        status = await node_service.get_node_status(node)
        return status.model_dump_json(indent=2)

    @mcp.resource("node://{node}/storage")
    async def get_node_storage_resource(node: str) -> str:
        """Resource endpoint providing JSON list of storage pools on a node."""
        pools = await node_service.get_node_storage(node)
        return json.dumps([p.model_dump() for p in pools], indent=2)
