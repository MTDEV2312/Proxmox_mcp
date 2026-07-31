"""FastMCP Tools for Proxmox Task operations."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.services.task_service import TaskService


def register_task_tools(
    mcp: FastMCP,
    service: TaskService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register Task domain tools with FastMCP server."""
    task_service = service or TaskService()
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="recent_tasks",
        description="List recent asynchronous background tasks globally or for a specific node, with optional status and limit filters.",
    )
    async def recent_tasks(
        node: str | None = None,
        limit: int = 50,
        user: str | None = None,
        status_filter: str | None = None,
    ) -> Any:
        return await sec.execute_tool(
            "recent_tasks",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            task_service.list_tasks,
            node=node,
            limit=limit,
            user=user,
            status_filter=status_filter,
        )

    @mcp.tool(
        name="task_status",
        description="Fetch status and exit status of an asynchronous Proxmox background task by UPID.",
    )
    async def task_status(node: str, upid: str) -> Any:
        return await sec.execute_tool(
            "task_status",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            task_service.get_task_status,
            node=node,
            upid=upid,
        )
