"""Unit tests for ProxmoxClient HTTP access, error translation, and retries."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import (
    AuthenticationError,
    ConflictError,
    PermissionDeniedError,
    ProxmoxApiError,
    ResourceNotFoundError,
    ValidationError,
)


@pytest.mark.asyncio
@respx.mock
async def test_get_baseline_methods() -> None:
    """Verify base GET methods (get_cluster_status, get_nodes, list_vms, get_storage)."""
    settings = Settings(
        proxmox_host="localhost",
        proxmox_port=8006,
        proxmox_token_id="root@pam!token",
        proxmox_token_secret="secret",
    )

    respx.get("https://localhost:8006/api2/json/cluster/status").respond(
        json={"data": [{"type": "cluster", "name": "pve-cluster"}]}
    )
    respx.get("https://localhost:8006/api2/json/nodes").respond(
        json={"data": [{"node": "pve1", "status": "online"}]}
    )
    respx.get("https://localhost:8006/api2/json/nodes/pve1/qemu").respond(
        json={"data": [{"vmid": 100, "name": "web-server", "status": "running"}]}
    )
    respx.get("https://localhost:8006/api2/json/storage").respond(
        json={"data": [{"storage": "local-lvm", "type": "lvmthin"}]}
    )
    respx.get("https://localhost:8006/api2/json/nodes/pve1/storage").respond(
        json={"data": [{"storage": "local", "type": "dir"}]}
    )

    async with ProxmoxClient(settings) as client:
        cluster = await client.get_cluster_status()
        assert cluster == [{"type": "cluster", "name": "pve-cluster"}]

        nodes = await client.get_nodes()
        assert nodes == [{"node": "pve1", "status": "online"}]

        vms = await client.list_vms("pve1")
        assert vms == [{"vmid": 100, "name": "web-server", "status": "running"}]

        storage = await client.get_storage()
        assert storage == [{"storage": "local-lvm", "type": "lvmthin"}]

        node_storage = await client.get_storage(node="pve1")
        assert node_storage == [{"storage": "local", "type": "dir"}]


@pytest.mark.asyncio
@respx.mock
async def test_error_status_code_translation_scenario_2() -> None:
    """Scenario 2: HTTP 404 Not Found translates to ResourceNotFoundError."""
    settings = Settings(
        proxmox_host="localhost",
        proxmox_port=8006,
        proxmox_token_id="root@pam!token",
        proxmox_token_secret="secret",
    )

    respx.get("https://localhost:8006/api2/json/nodes/nonexistent").respond(
        status_code=404,
        json={"errors": "Node nonexistent does not exist"},
    )

    async with ProxmoxClient(settings) as client:
        with pytest.raises(ResourceNotFoundError) as exc_info:
            await client._get("/nodes/nonexistent")

        assert exc_info.value.status_code == 404
        assert exc_info.value.endpoint == "/nodes/nonexistent"


@pytest.mark.asyncio
@respx.mock
async def test_all_http_error_mappings() -> None:
    """Verify HTTP status code mappings for 400, 401, 403, 409."""
    settings = Settings(
        proxmox_host="localhost",
        proxmox_port=8006,
        proxmox_token_id="root@pam!token",
        proxmox_token_secret="secret",
    )

    respx.get("https://localhost:8006/api2/json/test/400").respond(status_code=400, json={"errors": "Bad request"})
    respx.get("https://localhost:8006/api2/json/test/401").respond(status_code=401, json={"errors": "Unauthorized"})
    respx.get("https://localhost:8006/api2/json/test/403").respond(status_code=403, json={"errors": "Forbidden"})
    respx.get("https://localhost:8006/api2/json/test/409").respond(status_code=409, json={"errors": "Conflict"})

    async with ProxmoxClient(settings) as client:
        with pytest.raises(ValidationError):
            await client._get("/test/400")

        with pytest.raises(AuthenticationError):
            await client._get("/test/401")

        with pytest.raises(PermissionDeniedError):
            await client._get("/test/403")

        with pytest.raises(ConflictError):
            await client._get("/test/409")


@pytest.mark.asyncio
@respx.mock
async def test_transient_retry_scenario_3() -> None:
    """Scenario 3: Transient 502 error retry with exponential backoff before 200 OK."""
    settings = Settings(
        proxmox_host="localhost",
        proxmox_port=8006,
        proxmox_token_id="root@pam!token",
        proxmox_token_secret="secret",
        proxmox_max_retries=3,
    )

    route = respx.get("https://localhost:8006/api2/json/cluster/status")
    route.side_effect = [
        Response(502, json={"errors": "Bad Gateway"}),
        Response(502, json={"errors": "Bad Gateway"}),
        Response(200, json={"data": [{"quorate": 1}]}),
    ]

    async with ProxmoxClient(settings) as client:
        result = await client.get_cluster_status()

    assert result == [{"quorate": 1}]
    assert route.call_count == 3
