"""FastMCP Resources for Proxmox Task domain."""

from __future__ import annotations

import json

from fastmcp import FastMCP

from proxmox_mcp.services.task_service import TaskService


def register_task_resources(
    mcp: FastMCP,
    service: TaskService | None = None,
) -> None:
    """Register Task domain resources with FastMCP server."""
    task_service = service or TaskService()

    @mcp.resource("task://{node}/{upid}/log")
    async def get_task_log_resource(node: str, upid: str) -> str:
        """Resource endpoint providing JSON log output for an async task by UPID."""
        logs = await task_service.get_task_log(node=node, upid=upid)
        return json.dumps([item.model_dump() for item in logs], indent=2)
