"""Unit tests for SecurityPolicyEngine and IP whitelisting."""

from __future__ import annotations

import pytest

from proxmox_mcp.infrastructure.exceptions import IpAccessDeniedError
from proxmox_mcp.infrastructure.security_policy import SecurityPolicyEngine
from proxmox_mcp.models.security import (
    IpWhitelistConfig,
    RedactionConfig,
    SecurityPolicyConfig,
)


def test_evaluate_client_ip_whitelist_disabled() -> None:
    """Test evaluate_client_ip returns True for any IP when whitelist is disabled."""
    config = SecurityPolicyConfig(
        ip_whitelist=IpWhitelistConfig(enabled=False),
    )
    engine = SecurityPolicyEngine(config=config)

    assert engine.evaluate_client_ip("192.168.1.100") is True
    assert engine.evaluate_client_ip("10.0.0.1") is True
    assert engine.allowed_requests == 2


def test_evaluate_client_ip_allowed_cidr() -> None:
    """Test evaluate_client_ip with matching whitelisted CIDR range."""
    config = SecurityPolicyConfig(
        ip_whitelist=IpWhitelistConfig(
            enabled=True,
            allowed_cidrs=["192.168.1.0/24"],
        ),
    )
    engine = SecurityPolicyEngine(config=config)

    assert engine.evaluate_client_ip("192.168.1.42") is True
    assert engine.allowed_requests == 1


def test_evaluate_client_ip_denied_cidr() -> None:
    """Test evaluate_client_ip raises IpAccessDeniedError for non-whitelisted IP."""
    config = SecurityPolicyConfig(
        ip_whitelist=IpWhitelistConfig(
            enabled=True,
            allowed_cidrs=["192.168.1.0/24"],
        ),
    )
    engine = SecurityPolicyEngine(config=config)

    with pytest.raises(IpAccessDeniedError) as exc_info:
        engine.evaluate_client_ip("10.0.0.5")

    assert exc_info.value.ip_address == "10.0.0.5"
    assert engine.denied_requests == 1


def test_evaluate_client_ip_invalid_ip_string() -> None:
    """Test evaluate_client_ip raises IpAccessDeniedError for invalid IP format."""
    config = SecurityPolicyConfig(
        ip_whitelist=IpWhitelistConfig(
            enabled=True,
            allowed_cidrs=["192.168.1.0/24"],
        ),
    )
    engine = SecurityPolicyEngine(config=config)

    with pytest.raises(IpAccessDeniedError):
        engine.evaluate_client_ip("not-a-valid-ip")

    assert engine.denied_requests == 1


def test_evaluate_client_ip_wildcard() -> None:
    """Test evaluate_client_ip with 0.0.0.0/0 permits all client connections."""
    config = SecurityPolicyConfig(
        ip_whitelist=IpWhitelistConfig(
            enabled=True,
            allowed_cidrs=["0.0.0.0/0"],
        ),
    )
    engine = SecurityPolicyEngine(config=config)

    assert engine.evaluate_client_ip("10.10.10.10") is True
    assert engine.evaluate_client_ip("172.16.0.1") is True


def test_scrub_payload_nested_dictionary() -> None:
    """Test recursive data scrubbing of sensitive keys in nested payloads."""
    engine = SecurityPolicyEngine()
    payload = {
        "node": "pve1",
        "auth": {
            "ticket": "PVE:root:12345678",
            "user": "root",
        },
        "credentials": {
            "password": "super-secret-password",
            "api_key": "xyz-987",
        },
        "normal_key": "safe_value",
    }

    scrubbed = engine.scrub_payload(payload)

    assert scrubbed["node"] == "pve1"
    assert scrubbed["auth"]["ticket"] == "[REDACTED]"
    assert scrubbed["auth"]["user"] == "root"
    assert scrubbed["credentials"]["password"] == "[REDACTED]"
    assert scrubbed["credentials"]["api_key"] == "[REDACTED]"
    assert scrubbed["normal_key"] == "safe_value"


def test_scrub_payload_lists_and_tuples() -> None:
    """Test recursive scrubbing inside lists and tuples."""
    engine = SecurityPolicyEngine()
    payload = [
        {"vmid": 100, "secret_token": "abc123secret"},
        {"vmid": 101, "name": "webserver"},
    ]

    scrubbed = engine.scrub_payload(payload)

    assert scrubbed[0]["vmid"] == 100
    assert scrubbed[0]["secret_token"] == "[REDACTED]"
    assert scrubbed[1]["name"] == "webserver"


def test_scrub_payload_disabled() -> None:
    """Test scrubbing when redaction is disabled."""
    config = SecurityPolicyConfig(
        redaction=RedactionConfig(enabled=False),
    )
    engine = SecurityPolicyEngine(config=config)
    payload = {"password": "unmasked_password"}

    assert engine.scrub_payload(payload) == {"password": "unmasked_password"}


def test_get_audit_status() -> None:
    """Test audit status retrieval."""
    engine = SecurityPolicyEngine()
    engine.evaluate_client_ip("127.0.0.1")
    status = engine.get_audit_status()

    assert status.total_entries == 1
    assert status.allowed_requests == 1
    assert status.denied_requests == 0
