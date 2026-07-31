"""Configuration settings for Proxmox MCP server."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    proxmox_host: str = ""
    proxmox_port: int = 8006
    proxmox_user: str = ""
    proxmox_password: str = ""
    proxmox_token_name: str = ""
    proxmox_token_value: str = ""
    proxmox_token_id: str = ""
    proxmox_token_secret: str = ""
    proxmox_verify_ssl: bool = True
    proxmox_timeout: float = 30.0
    proxmox_max_retries: int = 3
    mcp_permission_level: str = "read_only"
    mcp_audit_enabled: bool = True
    audit_log_file: str = "audit.log"
    mcp_ip_whitelist_enabled: bool = False
    mcp_allowed_cidrs: list[str] = Field(default_factory=lambda: ["0.0.0.0/0"])
    mcp_sensitive_keys: list[str] = Field(
        default_factory=lambda: ["password", "token", "secret", "ticket", "api_key"]
    )
    mcp_rate_limit_per_minute: int = 60

