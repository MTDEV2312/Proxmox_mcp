"""FastMCP Tools for Proxmox Cluster operations."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.services.cluster_service import ClusterService


def register_cluster_tools(
    mcp: FastMCP,
    service: ClusterService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register Cluster domain tools with FastMCP server."""
    cluster_service = service or ClusterService()
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="cluster_health",
        description="Fetch aggregated health summary, node counts, VM counts, and CPU/memory utilization of the Proxmox cluster.",
    )
    async def cluster_health() -> Any:
        return await sec.execute_tool(
            "cluster_health",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            cluster_service.get_cluster_health,
        )

    @mcp.tool(
        name="cluster_resources",
        description="Fetch resource list across the Proxmox cluster with optional type filtering (node, qemu, lxc, storage).",
    )
    async def cluster_resources(type_filter: str | None = None) -> Any:
        return await sec.execute_tool(
            "cluster_resources",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            cluster_service.get_cluster_resources,
            type_filter=type_filter,
        )
