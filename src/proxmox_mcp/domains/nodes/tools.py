"""FastMCP Tools for Proxmox Node operations."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.services.node_service import NodeService


def register_node_tools(
    mcp: FastMCP,
    service: NodeService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register Node domain tools with FastMCP server."""
    node_service = service or NodeService()
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="list_nodes",
        description="List all nodes in the Proxmox cluster with status and resource utilization.",
    )
    async def list_nodes() -> Any:
        return await sec.execute_tool(
            "list_nodes",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            node_service.list_nodes,
        )

    @mcp.tool(
        name="node_status",
        description="Fetch detailed hardware metrics, CPU/memory usage, kernel version, and status for a specific node.",
    )
    async def node_status(node: str) -> Any:
        return await sec.execute_tool(
            "node_status",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            node_service.get_node_status,
            node=node,
        )
