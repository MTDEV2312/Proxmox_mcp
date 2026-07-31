"""FastMCP Prompts for Security Domain workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def security_audit_prompt() -> str:
    """Prompt template guiding runtime security policy audit and verification."""
    return (
        "Initiating security audit workflow for Proxmox MCP server.\n\n"
        "Audit Steps:\n"
        "1. Inspect active security audit status resource (`security://status` or `security://audit_summary`).\n"
        "2. Check current active permission level (mcp_permission_level) and client IP CIDR whitelist.\n"
        "3. Verify recursive data scrubbing rules for sensitive keys (passwords, tokens, API keys).\n"
        "4. Audit tool call history and report any denied requests or security anomalies."
    )


def ip_permission_check_prompt(ip_address: str = "127.0.0.1") -> str:
    """Prompt template guiding client IP access evaluation."""
    return (
        f"Evaluating client IP permission for address: {ip_address}\n\n"
        "Verification Steps:\n"
        f"1. Call `check_client_ip` tool with parameter ip_address='{ip_address}'.\n"
        "2. Inspect active CIDR whitelist policy in `security://policy`.\n"
        "3. Confirm if connection is permitted or blocked by network rules."
    )


def register_security_prompts(mcp: FastMCP) -> None:
    """Register Security domain interactive prompts with FastMCP server."""
    mcp.prompt("security_audit")(security_audit_prompt)
    mcp.prompt("ip_permission_check")(ip_permission_check_prompt)
