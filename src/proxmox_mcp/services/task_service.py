"""Task domain service layer."""

from __future__ import annotations

from typing import Any

from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.models.tasks import TaskInfo, TaskLogEntry


class TaskService:
    """Service layer encapsulating Proxmox task execution tracking, status queries, and log retrieval."""

    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()

    async def list_tasks(
        self,
        node: str | None = None,
        limit: int = 50,
        user: str | None = None,
        status_filter: str | None = None,
    ) -> list[TaskInfo]:
        """List recent tasks globally or per node, supporting filtering by user or status."""
        raw_tasks = await self.client.list_tasks(node=node, limit=limit, user=user)
        if not isinstance(raw_tasks, list):
            return []

        tasks: list[TaskInfo] = []
        for item in raw_tasks:
            if not isinstance(item, dict):
                continue
            task = TaskInfo.model_validate(item)
            if status_filter:
                st = (task.status or "").lower()
                exit_st = (task.exitstatus or "").lower()
                sf = status_filter.lower()
                if sf not in (st, exit_st):
                    continue
            tasks.append(task)
        return tasks

    async def get_task_status(self, node: str, upid: str) -> TaskInfo:
        """Fetch real-time status for an async task identified by UPID."""
        raw_status = await self.client.get_task_status(node=node, upid=upid)
        if isinstance(raw_status, dict):
            data = dict(raw_status)
            if "upid" not in data:
                data["upid"] = upid
            if "node" not in data:
                data["node"] = node
            return TaskInfo.model_validate(data)
        return TaskInfo(upid=upid, node=node, status="unknown")

    async def get_task_log(
        self,
        node: str,
        upid: str,
        start: int = 0,
        limit: int = 50,
    ) -> list[TaskLogEntry]:
        """Fetch log output entries for an async task by UPID with pagination/truncation support."""
        raw_logs = await self.client.get_task_log(node=node, upid=upid, start=start, limit=limit)
        if not isinstance(raw_logs, list):
            return []

        entries: list[TaskLogEntry] = []
        for idx, item in enumerate(raw_logs):
            if isinstance(item, dict):
                entries.append(TaskLogEntry.model_validate(item))
            elif isinstance(item, str):
                entries.append(TaskLogEntry(n=start + idx + 1, t=item))
        return entries
