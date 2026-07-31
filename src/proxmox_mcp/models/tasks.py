"""Task data models for Proxmox MCP."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class TaskInfo(BaseModel):
    """Model representing asynchronous Proxmox task status and metadata."""

    model_config = ConfigDict(populate_by_name=True)

    upid: str = Field(description="Unique Process Identifier (UPID)")
    node: str = Field(description="Node where task executed")
    pid: int | None = Field(default=None, description="Process ID")
    pvecommand: str | None = Field(default=None, description="Proxmox VE command name")
    type: str | None = Field(default=None, description="Task operation type (qmstart, qmclone, vzcreate, etc.)")
    id: str | None = Field(default=None, description="Target resource ID (e.g., vmid)")
    user: str | None = Field(default=None, description="User who initiated the task")
    status: str | None = Field(default=None, description="Task status (running, stopped)")
    exitstatus: str | None = Field(default=None, description="Task exit status (OK, WARNINGS, ERROR...)")
    starttime: int | None = Field(default=None, description="Task start timestamp")
    endtime: int | None = Field(default=None, description="Task completion timestamp")


class TaskLogEntry(BaseModel):
    """Model representing a single log output line from a task log."""

    model_config = ConfigDict(populate_by_name=True)

    n: int = Field(description="Log line index number")
    t: str = Field(description="Log line text content")
