"""Cluster domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.cluster.prompts import register_cluster_prompts
from proxmox_mcp.domains.cluster.resources import register_cluster_resources
from proxmox_mcp.domains.cluster.tools import register_cluster_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.services.cluster_service import ClusterService


def register_cluster_domain(
    mcp: FastMCP,
    service: ClusterService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all Cluster tools, resources, and prompts with FastMCP instance."""
    register_cluster_tools(mcp, service=service, security=security)
    register_cluster_resources(mcp, service=service)
    register_cluster_prompts(mcp)


__all__ = [
    "register_cluster_domain",
    "register_cluster_prompts",
    "register_cluster_resources",
    "register_cluster_tools",
]
