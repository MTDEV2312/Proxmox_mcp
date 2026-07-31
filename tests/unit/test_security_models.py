"""Unit tests for security policy models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from proxmox_mcp.models.security import (
    AuditFilterParams,
    AuditSummary,
    IpFilterRule,
    IpWhitelistConfig,
    RedactionConfig,
    ScrubConfig,
    SecurityAuditStatus,
    SecurityConfig,
    SecurityPolicyConfig,
)


def test_ip_whitelist_config_defaults() -> None:
    """Test IpWhitelistConfig default values."""
    config = IpWhitelistConfig()
    assert config.enabled is False
    assert config.allowed_cidrs == ["0.0.0.0/0"]


def test_ip_whitelist_config_validation_success() -> None:
    """Test IpWhitelistConfig valid CIDR strings."""
    config = IpWhitelistConfig(
        enabled=True,
        allowed_cidrs=["192.168.1.0/24", "10.0.0.0/8", "127.0.0.1/32"],
    )
    assert config.enabled is True
    assert len(config.allowed_cidrs) == 3


def test_ip_whitelist_config_validation_invalid_cidr() -> None:
    """Test IpWhitelistConfig with invalid CIDR string raises ValidationError."""
    with pytest.raises(ValidationError):
        IpWhitelistConfig(allowed_cidrs=["invalid-cidr-subnet"])


def test_redaction_config_defaults() -> None:
    """Test RedactionConfig default values."""
    config = RedactionConfig()
    assert config.enabled is True
    assert "password" in config.sensitive_keys
    assert "token" in config.sensitive_keys
    assert "secret" in config.sensitive_keys


def test_security_policy_config_instantiation() -> None:
    """Test SecurityPolicyConfig instantiation and alias compatibility."""
    config = SecurityPolicyConfig()
    assert isinstance(config.ip_whitelist, IpWhitelistConfig)
    assert isinstance(config.redaction, RedactionConfig)
    assert config.rate_limit_per_minute == 60

    # Alias check
    assert SecurityConfig is SecurityPolicyConfig
    assert IpFilterRule is IpWhitelistConfig
    assert ScrubConfig is RedactionConfig


def test_audit_filter_params() -> None:
    """Test AuditFilterParams model default values."""
    params = AuditFilterParams()
    assert params.tool_name is None
    assert params.limit == 50


def test_security_audit_status() -> None:
    """Test SecurityAuditStatus default metrics and serialization."""
    status = SecurityAuditStatus(
        total_entries=10,
        allowed_requests=8,
        denied_requests=2,
        ip_whitelist_enabled=True,
        allowed_cidrs=["192.168.1.0/24"],
    )
    assert status.total_entries == 10
    assert status.allowed_requests == 8
    assert status.denied_requests == 2
    assert AuditSummary is SecurityAuditStatus
