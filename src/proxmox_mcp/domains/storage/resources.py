"""FastMCP Resources for Proxmox Storage domain."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from proxmox_mcp.services.storage_service import StorageService


def register_storage_resources(
    mcp: FastMCP,
    service: StorageService | None = None,
) -> None:
    """Register Storage domain resources with FastMCP server."""
    storage_service = service or StorageService()

    @mcp.resource("storage://{node}/summary")
    async def get_storage_summary_resource(node: str) -> str:
        """Resource endpoint providing JSON summary of storage pools on a node."""
        pools = await storage_service.list_storage(node=node)
        return json.dumps([p.model_dump() for p in pools], indent=2)
