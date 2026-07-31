"""Workflow domain integration package for FastMCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.workflows.prompts import register_workflow_prompts
from proxmox_mcp.domains.workflows.tools import register_workflow_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware


def register_workflow_domain(
    mcp: FastMCP,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all workflow domain tools and prompts with FastMCP instance."""
    register_workflow_tools(mcp, security=security)
    register_workflow_prompts(mcp)


__all__ = [
    "register_workflow_domain",
    "register_workflow_prompts",
    "register_workflow_tools",
]
