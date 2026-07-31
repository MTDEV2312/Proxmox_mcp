"""Security and audit middleware for FastMCP tools."""

from __future__ import annotations

import inspect
import time
from collections.abc import Callable
from typing import Any

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.audit import AuditLogger
from proxmox_mcp.infrastructure.exceptions import (
    ConfirmationRequiredError,
    PermissionDeniedError,
)
from proxmox_mcp.infrastructure.security_policy import SecurityPolicyEngine
from proxmox_mcp.models.security import AuditEntry, OperationType, PermissionLevel

PERMISSION_HIERARCHY: dict[PermissionLevel, int] = {
    PermissionLevel.READ_ONLY: 1,
    PermissionLevel.OPERATOR: 2,
    PermissionLevel.ADMIN: 3,
}


def is_permission_allowed(current: PermissionLevel, required: PermissionLevel) -> bool:
    """Check if current permission level satisfies or exceeds required level."""
    return PERMISSION_HIERARCHY.get(current, 0) >= PERMISSION_HIERARCHY.get(required, 0)


class SecurityMiddleware:
    """Interceptor enforcing permission verification, CIDR whitelist, confirmation gating, and audit logging."""

    def __init__(
        self,
        settings: Settings | None = None,
        audit_logger: AuditLogger | None = None,
        security_policy_engine: SecurityPolicyEngine | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self.audit_logger = audit_logger or AuditLogger(self.settings)
        self.security_policy_engine = (
            security_policy_engine or SecurityPolicyEngine(settings=self.settings)
        )

    @property
    def current_permission_level(self) -> PermissionLevel:
        """Resolve current active PermissionLevel from settings."""
        level_str = self.settings.mcp_permission_level
        try:
            return PermissionLevel(level_str)
        except ValueError:
            return PermissionLevel.READ_ONLY

    def check_permission(self, required_level: PermissionLevel) -> None:
        """Verify that active permission level satisfies required level."""
        if not is_permission_allowed(self.current_permission_level, required_level):
            raise PermissionDeniedError(
                f"Active permission level '{self.current_permission_level.value}' "
                f"is insufficient for operation requiring '{required_level.value}'"
            )

    def check_client_ip(self, ip_address: str | None) -> None:
        """Evaluate client IP against CIDR whitelist policy if present."""
        if ip_address:
            self.security_policy_engine.evaluate_client_ip(ip_address)

    def check_confirmation(
        self,
        operation_type: OperationType,
        tool_name: str,
        kwargs: dict[str, Any],
    ) -> None:
        """Verify explicit confirmation parameter for destructive operations."""
        if operation_type == OperationType.DESTRUCTIVE and not bool(kwargs.get("confirm")):
            raise ConfirmationRequiredError(
                f"Operation '{tool_name}' is destructive. Add confirm=true to proceed."
            )

    async def execute_tool(
        self,
        tool_name: str,
        required_level: PermissionLevel,
        operation_type: OperationType,
        func: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """Wrap tool execution with permission checks, IP validation, confirmation gating, and audit logging."""
        start_time = time.perf_counter()
        task_id: str | None = None
        user_context: str | None = kwargs.get("user_context")
        client_ip: str | None = kwargs.get("client_ip") or kwargs.get("_client_ip")

        # Recursively sanitize parameters via SecurityPolicyEngine
        sanitized_params = self.security_policy_engine.scrub_payload(kwargs)

        try:
            self.check_permission(required_level)
            self.check_client_ip(client_ip)
            self.check_confirmation(operation_type, tool_name, kwargs)

            if inspect.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)

            if isinstance(result, dict):
                task_id = result.get("task_id")
            elif hasattr(result, "task_id"):
                task_id = result.task_id

            duration_ms = (time.perf_counter() - start_time) * 1000.0

            self.audit_logger.log(
                AuditEntry(
                    tool_name=tool_name,
                    permission_level=self.current_permission_level,
                    operation_type=operation_type,
                    parameters=sanitized_params,
                    user_context=user_context,
                    success=True,
                    error=None,
                    duration_ms=duration_ms,
                    task_id=task_id,
                )
            )
            return result

        except Exception as exc:
            duration_ms = (time.perf_counter() - start_time) * 1000.0
            error_msg = str(exc)

            self.audit_logger.log(
                AuditEntry(
                    tool_name=tool_name,
                    permission_level=self.current_permission_level,
                    operation_type=operation_type,
                    parameters=sanitized_params,
                    user_context=user_context,
                    success=False,
                    error=error_msg,
                    duration_ms=duration_ms,
                    task_id=task_id,
                )
            )
            raise

