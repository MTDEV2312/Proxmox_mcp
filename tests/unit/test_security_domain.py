"""Unit tests for FastMCP Security Domain tools, resources, and prompts."""

from __future__ import annotations

import json
import pytest
from fastmcp import FastMCP

from proxmox_mcp.domains.security import register_security_domain
from proxmox_mcp.domains.security.prompts import (
    ip_permission_check_prompt,
    security_audit_prompt,
)
from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.infrastructure.security_policy import SecurityPolicyEngine
from proxmox_mcp.models.security import IpWhitelistConfig, SecurityPolicyConfig


@pytest.fixture
def security_mcp() -> FastMCP:
    """Fixture providing FastMCP instance with security domain registered."""
    mcp = FastMCP("Test Security App")
    config = SecurityPolicyConfig(
        ip_whitelist=IpWhitelistConfig(
            enabled=True,
            allowed_cidrs=["192.168.1.0/24"],
        ),
    )
    engine = SecurityPolicyEngine(config=config)
    security = SecurityMiddleware(security_policy_engine=engine)
    register_security_domain(mcp, engine=engine, security=security)
    return mcp


@pytest.mark.asyncio
async def test_check_client_ip_tool_allowed(security_mcp: FastMCP) -> None:
    """Test check_client_ip tool with allowed IP address."""
    result = await security_mcp.call_tool("check_client_ip", {"ip_address": "192.168.1.50"})
    assert result["allowed"] is True
    assert result["ip"] == "192.168.1.50"


@pytest.mark.asyncio
async def test_check_client_ip_tool_denied(security_mcp: FastMCP) -> None:
    """Test check_client_ip tool with denied IP address."""
    result = await security_mcp.call_tool("check_client_ip", {"ip_address": "10.0.0.99"})
    assert result["allowed"] is False
    assert result["ip"] == "10.0.0.99"


@pytest.mark.asyncio
async def test_audit_security_rules_tool(security_mcp: FastMCP) -> None:
    """Test audit_security_rules tool output."""
    result = await security_mcp.call_tool("audit_security_rules", {})
    assert result["ip_whitelist_enabled"] is True
    assert "192.168.1.0/24" in result["allowed_cidrs"]


@pytest.mark.asyncio
async def test_get_security_summary_tool(security_mcp: FastMCP) -> None:
    """Test get_security_summary tool output."""
    result = await security_mcp.call_tool("get_security_summary", {})
    assert "policy" in result
    assert "status" in result


@pytest.mark.asyncio
async def test_security_status_resource(security_mcp: FastMCP) -> None:
    """Test security://status resource endpoint."""
    content = await security_mcp.read_resource("security://status")
    data = json.loads(content)
    assert "allowed_requests" in data
    assert data["ip_whitelist_enabled"] is True


@pytest.mark.asyncio
async def test_security_policy_resource(security_mcp: FastMCP) -> None:
    """Test security://policy resource endpoint."""
    content = await security_mcp.read_resource("security://policy")
    data = json.loads(content)
    assert "ip_whitelist" in data
    assert "redaction" in data


def test_security_prompts() -> None:
    """Test prompt template generation."""
    audit_prompt = security_audit_prompt()
    assert "security audit workflow" in audit_prompt.lower()

    ip_prompt = ip_permission_check_prompt("192.168.1.10")
    assert "192.168.1.10" in ip_prompt
