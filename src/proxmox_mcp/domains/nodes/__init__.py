"""Node domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.nodes.prompts import register_node_prompts
from proxmox_mcp.domains.nodes.resources import register_node_resources
from proxmox_mcp.domains.nodes.tools import register_node_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.services.node_service import NodeService


def register_node_domain(
    mcp: FastMCP,
    service: NodeService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all Node tools, resources, and prompts with FastMCP instance."""
    register_node_tools(mcp, service=service, security=security)
    register_node_resources(mcp, service=service)
    register_node_prompts(mcp)


__all__ = [
    "register_node_domain",
    "register_node_prompts",
    "register_node_resources",
    "register_node_tools",
]
