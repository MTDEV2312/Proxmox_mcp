"""Infrastructure package for Proxmox MCP server."""

from __future__ import annotations

from proxmox_mcp.infrastructure.audit import AuditLogger
from proxmox_mcp.infrastructure.auth import AuthManager
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import (
    AuthenticationError,
    ConfirmationRequiredError,
    ConflictError,
    PermissionDeniedError,
    ProxmoxApiError,
    ProxmoxMcpError,
    ResourceNotFoundError,
    ValidationError,
)
from proxmox_mcp.infrastructure.middleware import (
    SecurityMiddleware,
    is_permission_allowed,
)

__all__ = [
    "AuditLogger",
    "AuthManager",
    "AuthenticationError",
    "ConfirmationRequiredError",
    "ConflictError",
    "PermissionDeniedError",
    "ProxmoxApiError",
    "ProxmoxClient",
    "ProxmoxMcpError",
    "ResourceNotFoundError",
    "SecurityMiddleware",
    "ValidationError",
    "is_permission_allowed",
]
