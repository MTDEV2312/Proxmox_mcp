"""Task domain integration package for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.domains.tasks.prompts import register_task_prompts
from proxmox_mcp.domains.tasks.resources import register_task_resources
from proxmox_mcp.domains.tasks.tools import register_task_tools
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.services.task_service import TaskService


def register_task_domain(
    mcp: FastMCP,
    service: TaskService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register all Task tools, resources, and prompts with FastMCP instance."""
    register_task_tools(mcp, service=service, security=security)
    register_task_resources(mcp, service=service)
    register_task_prompts(mcp)


__all__ = [
    "register_task_domain",
    "register_task_prompts",
    "register_task_resources",
    "register_task_tools",
]
