"""FastMCP Resources for Proxmox Cluster domain."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.services.cluster_service import ClusterService


def register_cluster_resources(
    mcp: FastMCP,
    service: ClusterService | None = None,
) -> None:
    """Register Cluster domain resources with FastMCP server."""
    cluster_service = service or ClusterService()

    @mcp.resource("cluster://summary")
    async def get_cluster_summary_resource() -> str:
        """Resource endpoint providing live JSON summary of cluster health and metrics."""
        summary = await cluster_service.get_cluster_health()
        return summary.model_dump_json(indent=2)

    @mcp.resource("cluster://health")
    async def get_cluster_health_resource() -> str:
        """Resource endpoint providing JSON health summary of the cluster."""
        summary = await cluster_service.get_cluster_health()
        return summary.model_dump_json(indent=2)
