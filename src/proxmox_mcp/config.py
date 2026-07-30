"""Configuration settings for Proxmox MCP server."""

from __future__ import annotations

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
