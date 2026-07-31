"""FastMCP Tools for Security Policy operations."""

from __future__ import annotations

from typing import Any, cast

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.exceptions import IpAccessDeniedError
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.infrastructure.security_policy import SecurityPolicyEngine
from proxmox_mcp.models.security import OperationType, PermissionLevel


def register_security_tools(
    mcp: FastMCP,
    engine: SecurityPolicyEngine | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register Security domain tools with FastMCP server."""
    sec_engine = engine or SecurityPolicyEngine()
    sec = security or SecurityMiddleware(security_policy_engine=sec_engine)

    @mcp.tool(
        name="check_client_ip",
        description="Verify whether a given client IP address is allowed by the security policy whitelist.",
    )
    async def check_client_ip(ip_address: str) -> dict[str, Any]:
        async def _action() -> dict[str, Any]:
            try:
                allowed = sec_engine.evaluate_client_ip(ip_address)
                return {
                    "ip": ip_address,
                    "allowed": allowed,
                    "reason": "IP allowed by CIDR whitelist policy",
                }
            except IpAccessDeniedError as err:
                return {
                    "ip": ip_address,
                    "allowed": False,
                    "reason": str(err),
                }

        return cast(
            "dict[str, Any]",
            await sec.execute_tool(
                "check_client_ip",
                PermissionLevel.READ_ONLY,
                OperationType.READ,
                _action,
            ),
        )

    @mcp.tool(
        name="audit_security_rules",
        description="Fetch current security audit status, CIDR rules, and sensitive key scrubbing configuration.",
    )
    async def audit_security_rules() -> dict[str, Any]:
        async def _action() -> dict[str, Any]:
            status = sec_engine.get_audit_status(sec.current_permission_level)
            return status.model_dump()

        return cast(
            "dict[str, Any]",
            await sec.execute_tool(
                "audit_security_rules",
                PermissionLevel.READ_ONLY,
                OperationType.READ,
                _action,
            ),
        )

    @mcp.tool(
        name="get_security_summary",
        description="Retrieve security policy configuration and status summary.",
    )
    async def get_security_summary() -> dict[str, Any]:
        async def _action() -> dict[str, Any]:
            return {
                "policy": sec_engine.config.model_dump(),
                "status": sec_engine.get_audit_status(sec.current_permission_level).model_dump(),
            }

        return cast(
            "dict[str, Any]",
            await sec.execute_tool(
                "get_security_summary",
                PermissionLevel.READ_ONLY,
                OperationType.READ,
                _action,
            ),
        )
