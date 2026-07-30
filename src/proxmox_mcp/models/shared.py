"""Shared data models for Proxmox MCP."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class OperationResult(BaseModel):
    """Standard result model returned by MCP operations."""

    success: bool = Field(description="Whether the operation succeeded")
    message: str = Field(description="Descriptive status or result message")
    data: dict[str, Any] | None = Field(default=None, description="Additional result data")
    task_id: str | None = Field(
        default=None, description="Proxmox UPID task ID for async tracking"
    )
    duration_ms: float | None = Field(
        default=None, description="Operation duration in milliseconds"
    )


class NodeReference(BaseModel):
    """Reference to a Proxmox cluster node."""

    node: str = Field(min_length=1, description="Proxmox node name")


class VmReference(BaseModel):
    """Reference to a VM or container on a Proxmox node."""

    node: str = Field(min_length=1, description="Proxmox node name")
    vmid: int = Field(ge=1, description="VM or Container ID")


class PaginationParams(BaseModel):
    """Pagination configuration parameters."""

    limit: int = Field(default=50, ge=1, le=500, description="Maximum number of items to return")
    offset: int = Field(default=0, ge=0, description="Offset index for pagination")
