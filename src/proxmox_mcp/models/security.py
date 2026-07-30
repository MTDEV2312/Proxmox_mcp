"""Security and audit models for Proxmox MCP."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class PermissionLevel(StrEnum):
    """Permission levels for MCP tool authorization."""

    READ_ONLY = "read_only"
    OPERATOR = "operator"
    ADMIN = "admin"


class OperationType(StrEnum):
    """Classification of tool operation risk level."""

    READ = "read"
    WRITE = "write"
    DESTRUCTIVE = "destructive"


class AuditEntry(BaseModel):
    """Structured audit log entry for tool invocations."""

    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    tool_name: str
    permission_level: PermissionLevel
    operation_type: OperationType
    parameters: dict[str, Any] = Field(default_factory=dict)
    user_context: str | None = None
    success: bool
    error: str | None = None
    duration_ms: float | None = None
    task_id: str | None = None
