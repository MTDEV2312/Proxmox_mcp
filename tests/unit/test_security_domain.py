"""Unit tests for FastMCP Security Domain tools, resources, and prompts."""

from __future__ import annotations

import json
from typing import Any, cast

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


def _unpack_tool_result(result: Any) -> dict[str, Any]:
    """Unpack FastMCP call_tool result structure into Python dictionary."""
    if hasattr(result, "data") and isinstance(result.data, dict):
        return result.data
    if hasattr(result, "content") and result.content:
        first = result.content[0]
        text = getattr(first, "text", getattr(first, "content", str(first)))
        parsed = json.loads(text) if isinstance(text, str) else text
        return cast("dict[str, Any]", parsed) if isinstance(parsed, dict) else {}
    if isinstance(result, list) and result:
        text = getattr(result[0], "text", str(result[0]))
        parsed = json.loads(text) if isinstance(text, str) else text
        return cast("dict[str, Any]", parsed) if isinstance(parsed, dict) else {}
    if isinstance(result, dict):
        return result
    raise TypeError(f"Cannot unpack ToolResult: {type(result)}")


def _unpack_resource_result(result: Any) -> dict[str, Any]:
    """Unpack FastMCP read_resource result structure into Python dictionary."""
    if hasattr(result, "contents") and result.contents:
        first = result.contents[0]
        text = getattr(first, "content", getattr(first, "text", str(first)))
        return cast("dict[str, Any]", json.loads(text))
    if hasattr(result, "content") and isinstance(result.content, str):
        return cast("dict[str, Any]", json.loads(result.content))
    if isinstance(result, str):
        return cast("dict[str, Any]", json.loads(result))
    raise TypeError(f"Cannot unpack ResourceResult: {type(result)}")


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
    raw_res = await security_mcp.call_tool("check_client_ip", {"ip_address": "192.168.1.50"})
    result = _unpack_tool_result(raw_res)
    assert result["allowed"] is True
    assert result["ip"] == "192.168.1.50"


@pytest.mark.asyncio
async def test_check_client_ip_tool_denied(security_mcp: FastMCP) -> None:
    """Test check_client_ip tool with denied IP address."""
    raw_res = await security_mcp.call_tool("check_client_ip", {"ip_address": "10.0.0.99"})
    result = _unpack_tool_result(raw_res)
    assert result["allowed"] is False
    assert result["ip"] == "10.0.0.99"


@pytest.mark.asyncio
async def test_audit_security_rules_tool(security_mcp: FastMCP) -> None:
    """Test audit_security_rules tool output."""
    raw_res = await security_mcp.call_tool("audit_security_rules", {})
    result = _unpack_tool_result(raw_res)
    assert result["ip_whitelist_enabled"] is True
    assert "192.168.1.0/24" in result["allowed_cidrs"]


@pytest.mark.asyncio
async def test_get_security_summary_tool(security_mcp: FastMCP) -> None:
    """Test get_security_summary tool output."""
    raw_res = await security_mcp.call_tool("get_security_summary", {})
    result = _unpack_tool_result(raw_res)
    assert "policy" in result
    assert "status" in result


@pytest.mark.asyncio
async def test_security_status_resource(security_mcp: FastMCP) -> None:
    """Test security://status resource endpoint."""
    raw_res = await security_mcp.read_resource("security://status")
    data = _unpack_resource_result(raw_res)
    assert "allowed_requests" in data
    assert data["ip_whitelist_enabled"] is True


@pytest.mark.asyncio
async def test_security_policy_resource(security_mcp: FastMCP) -> None:
    """Test security://policy resource endpoint."""
    raw_res = await security_mcp.read_resource("security://policy")
    data = _unpack_resource_result(raw_res)
    assert "ip_whitelist" in data
    assert "redaction" in data


def test_security_prompts() -> None:
    """Test prompt template generation."""
    audit_prompt = security_audit_prompt()
    assert "security audit workflow" in audit_prompt.lower()

    ip_prompt = ip_permission_check_prompt("192.168.1.10")
    assert "192.168.1.10" in ip_prompt
