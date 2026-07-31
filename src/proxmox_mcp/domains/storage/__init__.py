"""Storage domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.storage.prompts import register_storage_prompts
from proxmox_mcp.domains.storage.resources import register_storage_resources
from proxmox_mcp.domains.storage.tools import register_storage_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.services.storage_service import StorageService


def register_storage_domain(
    mcp: FastMCP,
    service: StorageService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all Storage tools, resources, and prompts with FastMCP instance."""
    register_storage_tools(mcp, service=service, security=security)
    register_storage_resources(mcp, service=service)
    register_storage_prompts(mcp)


__all__ = [
    "register_storage_domain",
    "register_storage_prompts",
    "register_storage_resources",
    "register_storage_tools",
]
