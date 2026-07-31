"""Security and audit models for Proxmox MCP."""

from __future__ import annotations

import ipaddress
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator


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


class IpWhitelistConfig(BaseModel):
    """Configuration for IP CIDR whitelist filtering."""

    enabled: bool = False
    allowed_cidrs: list[str] = Field(default_factory=lambda: ["0.0.0.0/0"])

    @field_validator("allowed_cidrs", mode="before")
    @classmethod
    def validate_cidrs(cls, v: Any) -> list[str]:
        """Validate CIDR network string format."""
        if isinstance(v, str):
            v = [v]
        if isinstance(v, list):
            validated: list[str] = []
            for cidr in v:
                try:
                    ipaddress.ip_network(cidr, strict=False)
                    validated.append(str(cidr))
                except ValueError as err:
                    raise ValueError(f"Invalid CIDR network string: '{cidr}'") from err
            return validated
        return []


class RedactionConfig(BaseModel):
    """Configuration for recursive payload data scrubbing and redaction."""

    enabled: bool = True
    sensitive_keys: list[str] = Field(
        default_factory=lambda: ["password", "token", "secret", "ticket", "api_key"]
    )


class SecurityPolicyConfig(BaseModel):
    """Overall security policy configuration model."""

    ip_whitelist: IpWhitelistConfig = Field(default_factory=IpWhitelistConfig)
    redaction: RedactionConfig = Field(default_factory=RedactionConfig)
    rate_limit_per_minute: int = 60


# Domain Aliases
IpFilterRule = IpWhitelistConfig
ScrubConfig = RedactionConfig
SecurityConfig = SecurityPolicyConfig


class AuditFilterParams(BaseModel):
    """Parameters for filtering audit log entries."""

    tool_name: str | None = None
    success_only: bool | None = None
    min_duration_ms: float | None = None
    limit: int = 50


class SecurityAuditStatus(BaseModel):
    """Runtime security status and audit metric summary."""

    total_entries: int = 0
    success_count: int = 0
    error_count: int = 0
    allowed_requests: int = 0
    denied_requests: int = 0
    active_permission_level: PermissionLevel = PermissionLevel.READ_ONLY
    ip_whitelist_enabled: bool = False
    allowed_cidrs: list[str] = Field(default_factory=list)
    sensitive_keys: list[str] = Field(default_factory=list)
    scrubbing_enabled: bool = True


AuditSummary = SecurityAuditStatus

