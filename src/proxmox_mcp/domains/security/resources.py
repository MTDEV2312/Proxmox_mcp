"""FastMCP Resources for Security Domain."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.security_policy import SecurityPolicyEngine


def register_security_resources(
    mcp: FastMCP,
    engine: SecurityPolicyEngine | None = None,
) -> None:
    """Register Security domain resource endpoints with FastMCP server."""
    sec_engine = engine or SecurityPolicyEngine()

    @mcp.resource("security://status")
    async def get_security_status_resource() -> str:
        """Resource endpoint providing live JSON status of runtime security configuration and metrics."""
        status = sec_engine.get_audit_status()
        return status.model_dump_json(indent=2)

    @mcp.resource("security://policy")
    async def get_security_policy_resource() -> str:
        """Resource endpoint providing active security policy configuration as JSON."""
        return sec_engine.config.model_dump_json(indent=2)

    @mcp.resource("security://audit_summary")
    async def get_security_audit_summary_resource() -> str:
        """Resource endpoint providing audit summary statistics as JSON."""
        status = sec_engine.get_audit_status()
        return status.model_dump_json(indent=2)
