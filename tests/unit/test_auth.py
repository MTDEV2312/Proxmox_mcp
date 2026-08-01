"""Unit tests for AuthManager authorization header generation."""

from __future__ import annotations

import httpx
import pytest
import respx

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.auth import AuthManager
from proxmox_mcp.infrastructure.exceptions import AuthenticationError


def test_api_token_header_construction() -> None:
    """Scenario 1: API Token Header Construction."""
    settings = Settings(
        proxmox_token_id="root@pam!mytoken",
        proxmox_token_secret="uuid-secret-key",
    )
    auth = AuthManager(settings)

    headers = auth.get_headers()
    assert headers == {"Authorization": "PVEAPIToken=root@pam!mytoken=uuid-secret-key"}
    assert auth.is_token_auth is True


def test_api_token_fallback_construction() -> None:
    """Verify API token ID assembly from user and token_name."""
    settings = Settings(
        proxmox_token_id="",
        proxmox_token_secret="",
        proxmox_user="admin@pam",
        proxmox_token_name="cli-token",
        proxmox_token_value="secret-val",
    )
    auth = AuthManager(settings)

    assert auth.token_id == "admin@pam!cli-token"
    assert auth.token_secret == "secret-val"
    headers = auth.get_headers()
    assert headers == {"Authorization": "PVEAPIToken=admin@pam!cli-token=secret-val"}


@pytest.mark.asyncio
@respx.mock
async def test_ticket_authentication_flow() -> None:
    """Verify legacy ticket authentication and header generation."""
    settings = Settings(
        proxmox_token_id="",
        proxmox_token_secret="",
        proxmox_host="localhost",
        proxmox_port=8006,
        proxmox_user="root@pam",
        proxmox_password="secretpassword",
    )
    auth = AuthManager(settings)

    respx.post("https://localhost:8006/api2/json/access/ticket").respond(
        json={
            "data": {
                "ticket": "PVE:root@pam:TICKET_DATA",
                "CSRFPreventionToken": "CSRF_TOKEN_DATA",
            }
        }
    )

    async with httpx.AsyncClient() as client:
        headers = await auth.get_auth_headers(client)

    assert headers == {
        "Cookie": "PVEAuthCookie=PVE:root@pam:TICKET_DATA",
        "CSRFPreventionToken": "CSRF_TOKEN_DATA",
    }


@pytest.mark.asyncio
async def test_ticket_auth_missing_credentials() -> None:
    """Verify error when authenticating ticket without credentials."""
    settings = Settings()
    auth = AuthManager(settings)

    async with httpx.AsyncClient() as client:
        with pytest.raises(AuthenticationError):
            await auth.authenticate_ticket(client)
