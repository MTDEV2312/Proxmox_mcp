"""Security domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.security.prompts import register_security_prompts
from proxmox_mcp.domains.security.resources import register_security_resources
from proxmox_mcp.domains.security.tools import register_security_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.infrastructure.security_policy import SecurityPolicyEngine


def register_security_domain(
    mcp: FastMCP,
    engine: SecurityPolicyEngine | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all Security tools, resources, and prompts with FastMCP instance."""
    sec_engine = engine or SecurityPolicyEngine()
    register_security_tools(mcp, engine=sec_engine, security=security)
    register_security_resources(mcp, engine=sec_engine)
    register_security_prompts(mcp)


__all__ = [
    "register_security_domain",
    "register_security_prompts",
    "register_security_resources",
    "register_security_tools",
]
