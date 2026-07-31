"""Security policy engine for IP whitelisting and payload data scrubbing."""

from __future__ import annotations

import ipaddress
from typing import Any

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.exceptions import IpAccessDeniedError
from proxmox_mcp.models.security import (
    IpWhitelistConfig,
    PermissionLevel,
    RedactionConfig,
    SecurityAuditStatus,
    SecurityPolicyConfig,
)


class SecurityPolicyEngine:
    """Engine enforcing IP whitelist evaluation and recursive payload data scrubbing."""

    def __init__(
        self,
        config: SecurityPolicyConfig | None = None,
        settings: Settings | None = None,
    ) -> None:
        if config is not None:
            self.config = config
        elif settings is not None:
            self.config = SecurityPolicyConfig(
                ip_whitelist=IpWhitelistConfig(
                    enabled=settings.mcp_ip_whitelist_enabled,
                    allowed_cidrs=settings.mcp_allowed_cidrs,
                ),
                redaction=RedactionConfig(
                    sensitive_keys=settings.mcp_sensitive_keys,
                ),
                rate_limit_per_minute=settings.mcp_rate_limit_per_minute,
            )
        else:
            sett = Settings()
            self.config = SecurityPolicyConfig(
                ip_whitelist=IpWhitelistConfig(
                    enabled=sett.mcp_ip_whitelist_enabled,
                    allowed_cidrs=sett.mcp_allowed_cidrs,
                ),
                redaction=RedactionConfig(
                    sensitive_keys=sett.mcp_sensitive_keys,
                ),
                rate_limit_per_minute=sett.mcp_rate_limit_per_minute,
            )

        self.allowed_requests: int = 0
        self.denied_requests: int = 0

    def evaluate_client_ip(self, ip_str: str) -> bool:
        """Validate client IP against configured CIDR whitelist ranges."""
        if not self.config.ip_whitelist.enabled:
            self.allowed_requests += 1
            return True

        try:
            client_ip = ipaddress.ip_address(ip_str)
        except ValueError as err:
            self.denied_requests += 1
            raise IpAccessDeniedError(
                message=f"Invalid client IP address '{ip_str}'",
                ip_address=ip_str,
            ) from err

        for cidr_str in self.config.ip_whitelist.allowed_cidrs:
            try:
                network = ipaddress.ip_network(cidr_str, strict=False)
                if client_ip in network:
                    self.allowed_requests += 1
                    return True
            except ValueError:
                continue

        self.denied_requests += 1
        raise IpAccessDeniedError(
            message=f"Client IP '{ip_str}' is not permitted by CIDR whitelist policy",
            ip_address=ip_str,
        )

    def is_sensitive_key(self, key: str) -> bool:
        """Check if a dictionary key matches any configured sensitive pattern."""
        key_lower = key.lower()
        for sensitive_term in self.config.redaction.sensitive_keys:
            if sensitive_term.lower() in key_lower:
                return True
        return False

    def scrub_payload(self, payload: Any) -> Any:
        """Recursively scrub sensitive dictionary keys and nested structure values."""
        if not self.config.redaction.enabled:
            return payload

        if isinstance(payload, dict):
            scrubbed_dict: dict[str, Any] = {}
            for k, v in payload.items():
                if isinstance(k, str) and self.is_sensitive_key(k):
                    scrubbed_dict[k] = "[REDACTED]"
                else:
                    scrubbed_dict[k] = self.scrub_payload(v)
            return scrubbed_dict
        elif isinstance(payload, list):
            return [self.scrub_payload(item) for item in payload]
        elif isinstance(payload, tuple):
            return tuple(self.scrub_payload(item) for item in payload)
        elif isinstance(payload, set):
            return {self.scrub_payload(item) for item in payload}
        else:
            return payload

    def get_audit_status(
        self,
        active_permission_level: PermissionLevel = PermissionLevel.READ_ONLY,
    ) -> SecurityAuditStatus:
        """Return runtime security audit status summary."""
        return SecurityAuditStatus(
            total_entries=self.allowed_requests + self.denied_requests,
            success_count=self.allowed_requests,
            error_count=self.denied_requests,
            allowed_requests=self.allowed_requests,
            denied_requests=self.denied_requests,
            active_permission_level=active_permission_level,
            ip_whitelist_enabled=self.config.ip_whitelist.enabled,
            allowed_cidrs=self.config.ip_whitelist.allowed_cidrs,
            sensitive_keys=self.config.redaction.sensitive_keys,
            scrubbing_enabled=self.config.redaction.enabled,
        )
