"""LXC domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.lxc.prompts import register_lxc_prompts
from proxmox_mcp.domains.lxc.resources import register_lxc_resources
from proxmox_mcp.domains.lxc.tools import register_lxc_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.services.lxc_service import LxcService


def register_lxc_domain(
    mcp: FastMCP,
    service: LxcService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all LXC tools, resources, and prompts with FastMCP instance."""
    register_lxc_tools(mcp, service=service, security=security)
    register_lxc_resources(mcp, service=service)
    register_lxc_prompts(mcp)


__all__ = [
    "register_lxc_domain",
    "register_lxc_prompts",
    "register_lxc_resources",
    "register_lxc_tools",
]
