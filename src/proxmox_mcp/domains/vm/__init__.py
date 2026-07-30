"""VM domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.vm.prompts import register_vm_prompts
from proxmox_mcp.domains.vm.resources import register_vm_resources
from proxmox_mcp.domains.vm.tools import register_vm_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.services.vm_service import VmService


def register_vm_domain(
    mcp: FastMCP,
    service: VmService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all VM tools, resources, and prompts with FastMCP instance."""
    register_vm_tools(mcp, service=service, security=security)
    register_vm_resources(mcp, service=service)
    register_vm_prompts(mcp)


__all__ = [
    "register_vm_domain",
    "register_vm_prompts",
    "register_vm_resources",
    "register_vm_tools",
]
