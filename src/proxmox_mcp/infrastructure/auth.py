"""Authentication manager for Proxmox VE API."""

from __future__ import annotations

from typing import TYPE_CHECKING

from loguru import logger

if TYPE_CHECKING:
    import httpx

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.exceptions import AuthenticationError


class AuthManager:
    """Manages Proxmox VE authentication headers for API Token and Ticket auth."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self._ticket: str | None = None
        self._csrf_token: str | None = None

    @property
    def token_id(self) -> str:
        """Resolve API Token ID from settings."""
        if self.settings.proxmox_token_id:
            return self.settings.proxmox_token_id
        if self.settings.proxmox_user and self.settings.proxmox_token_name:
            user = self.settings.proxmox_user
            if "@" not in user:
                user = f"{user}@pam"
            return f"{user}!{self.settings.proxmox_token_name}"
        return ""

    @property
    def token_secret(self) -> str:
        """Resolve API Token Secret from settings."""
        if self.settings.proxmox_token_secret:
            return self.settings.proxmox_token_secret
        if self.settings.proxmox_token_value:
            return self.settings.proxmox_token_value
        return ""

    @property
    def is_token_auth(self) -> bool:
        """Check if API Token authentication is configured."""
        return bool(self.token_id and self.token_secret)

    def get_headers(self) -> dict[str, str]:
        """Generate HTTP authentication headers synchronously.

        Returns API Token headers if configured, or existing ticket headers.
        """
        if self.is_token_auth:
            return {"Authorization": f"PVEAPIToken={self.token_id}={self.token_secret}"}

        if self._ticket and self._csrf_token:
            return {
                "Cookie": f"PVEAuthCookie={self._ticket}",
                "CSRFPreventionToken": self._csrf_token,
            }

        return {}

    async def authenticate_ticket(self, client: httpx.AsyncClient) -> None:
        """Authenticate using user/password ticket endpoint."""
        user = self.settings.proxmox_user
        password = self.settings.proxmox_password
        if not user or not password:
            raise AuthenticationError(
                "Neither API Token nor valid username/password credentials were provided."
            )

        if "@" not in user:
            user = f"{user}@pam"

        auth_url = f"https://{self.settings.proxmox_host}:{self.settings.proxmox_port}/api2/json/access/ticket"
        try:
            response = await client.post(
                auth_url,
                data={"username": user, "password": password},
            )
            if response.status_code != 200:
                raise AuthenticationError(
                    f"Ticket authentication failed with status {response.status_code}",
                    status_code=response.status_code,
                    endpoint="/access/ticket",
                )
            data = response.json().get("data", {})
            self._ticket = data.get("ticket")
            self._csrf_token = data.get("CSRFPreventionToken")
            if not self._ticket or not self._csrf_token:
                raise AuthenticationError("Invalid ticket response payload from Proxmox VE")
            logger.info("Successfully authenticated ticket for user {}", user)
        except AuthenticationError:
            raise
        except Exception as err:
            raise AuthenticationError(
                f"Failed to obtain ticket: {err}",
                endpoint="/access/ticket",
            ) from err

    async def get_auth_headers(self, client: httpx.AsyncClient | None = None) -> dict[str, str]:
        """Get authentication headers, refreshing ticket if required."""
        if self.is_token_auth:
            return self.get_headers()

        if not (self._ticket and self._csrf_token) and client is not None:
            await self.authenticate_ticket(client)

        return self.get_headers()
