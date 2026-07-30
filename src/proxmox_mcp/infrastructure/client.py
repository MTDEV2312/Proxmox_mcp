"""Async HTTP client for Proxmox VE REST API."""

from __future__ import annotations

import asyncio
import random
import time
from typing import Any

import httpx
from loguru import logger

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.auth import AuthManager
from proxmox_mcp.infrastructure.exceptions import (
    AuthenticationError,
    ConflictError,
    PermissionDeniedError,
    ProxmoxApiError,
    ResourceNotFoundError,
    ValidationError,
)

TRANSIENT_STATUS_CODES = {408, 429, 500, 502, 503, 504}


class ProxmoxClient:
    """Proxmox VE API Client managing HTTP requests, retries, and error handling."""

    def __init__(
        self,
        settings: Settings | None = None,
        auth_manager: AuthManager | None = None,
    ) -> None:
        self.settings = settings or Settings()
        self.auth_manager = auth_manager or AuthManager(self.settings)

        host = self.settings.proxmox_host or "localhost"
        port = self.settings.proxmox_port
        self.base_url = f"https://{host}:{port}/api2/json"

        self._client: httpx.AsyncClient | None = None

    @property
    def client(self) -> httpx.AsyncClient:
        """Get or initialize the underlying httpx.AsyncClient instance."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                verify=self.settings.proxmox_verify_ssl,
                timeout=httpx.Timeout(self.settings.proxmox_timeout),
            )
        return self._client

    async def close(self) -> None:
        """Close underlying HTTP client session."""
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def __aenter__(self) -> ProxmoxClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc_val: BaseException | None,
        exc_tb: Any,
    ) -> None:
        await self.close()

    def _translate_error(self, status_code: int, endpoint: str, message: str) -> ProxmoxApiError:
        """Translate HTTP status codes to typed exceptions."""
        if status_code in (400, 422):
            return ValidationError(message=message, status_code=status_code, endpoint=endpoint)
        if status_code == 401:
            return AuthenticationError(message=message, status_code=status_code, endpoint=endpoint)
        if status_code == 403:
            return PermissionDeniedError(
                message=message, status_code=status_code, endpoint=endpoint
            )
        if status_code == 404:
            return ResourceNotFoundError(
                message=message, status_code=status_code, endpoint=endpoint
            )
        if status_code == 409:
            return ConflictError(message=message, status_code=status_code, endpoint=endpoint)
        return ProxmoxApiError(message=message, status_code=status_code, endpoint=endpoint)

    def _calculate_backoff(self, attempt: int) -> float:
        """Calculate exponential backoff with ±25% random jitter."""
        base_delay = min(1.0 * (2**attempt), 30.0)
        jitter = random.uniform(0.75, 1.25)
        return float(base_delay * jitter)

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        data: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
    ) -> Any:
        """Execute HTTP request with retries, logging, and exception translation."""
        clean_path = "/" + path.lstrip("/")
        max_retries = self.settings.proxmox_max_retries

        for attempt in range(max_retries + 1):
            start_time = time.perf_counter()
            headers = await self.auth_manager.get_auth_headers(self.client)

            try:
                response = await self.client.request(
                    method=method.upper(),
                    url=clean_path,
                    headers=headers,
                    params=params,
                    data=data,
                    json=json_data,
                )
                duration_ms = (time.perf_counter() - start_time) * 1000.0

                logger.debug(
                    "HTTP {} {} - Status {} ({:.1f}ms)",
                    method.upper(),
                    clean_path,
                    response.status_code,
                    duration_ms,
                )

                if response.status_code < 400:
                    try:
                        payload = response.json()
                        if isinstance(payload, dict) and "data" in payload:
                            return payload["data"]
                        return payload
                    except Exception:
                        return response.text

                # Check if transient error suitable for retry
                is_transient = response.status_code in TRANSIENT_STATUS_CODES
                is_idempotent_or_safe = method.upper() == "GET" or not is_transient

                if is_transient and is_idempotent_or_safe and attempt < max_retries:
                    delay = self._calculate_backoff(attempt)
                    logger.warning(
                        "Transient HTTP error {} for {} {}. Retrying attempt {}/{} in {:.2f}s...",
                        response.status_code,
                        method.upper(),
                        clean_path,
                        attempt + 1,
                        max_retries,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    continue

                # Parse error response body
                error_msg = f"HTTP {response.status_code} error for {clean_path}"
                try:
                    err_json = response.json()
                    if isinstance(err_json, dict):
                        if "errors" in err_json:
                            error_msg = f"{error_msg}: {err_json['errors']}"
                        elif "message" in err_json:
                            error_msg = f"{error_msg}: {err_json['message']}"
                        elif "data" in err_json and isinstance(err_json["data"], str):
                            error_msg = f"{error_msg}: {err_json['data']}"
                except Exception:
                    if response.text:
                        error_msg = f"{error_msg}: {response.text}"

                exc = self._translate_error(
                    status_code=response.status_code,
                    endpoint=clean_path,
                    message=error_msg,
                )
                logger.error("Proxmox API request failed: {}", exc)
                raise exc

            except (httpx.TransportError, httpx.TimeoutException) as err:
                duration_ms = (time.perf_counter() - start_time) * 1000.0
                is_idempotent = method.upper() == "GET"

                if is_idempotent and attempt < max_retries:
                    delay = self._calculate_backoff(attempt)
                    logger.warning(
                        "Network/Timeout error for {} {}: {}. Retrying attempt {}/{} in {:.2f}s...",
                        method.upper(),
                        clean_path,
                        err,
                        attempt + 1,
                        max_retries,
                        delay,
                    )
                    await asyncio.sleep(delay)
                    continue

                exc = ProxmoxApiError(
                    message=f"Network error during {method.upper()} {clean_path}: {err}",
                    endpoint=clean_path,
                )
                logger.error("Proxmox API connection failed: {}", exc)
                raise exc from err

        raise ProxmoxApiError(
            message=f"Request failed after {max_retries} retries",
            endpoint=clean_path,
        )

    # Base HTTP Helpers
    async def _get(self, path: str, **params: Any) -> Any:
        return await self._request("GET", path, params=params)

    async def _post(self, path: str, **data: Any) -> Any:
        return await self._request("POST", path, data=data)

    async def _put(self, path: str, **data: Any) -> Any:
        return await self._request("PUT", path, data=data)

    async def _delete(self, path: str, **params: Any) -> Any:
        return await self._request("DELETE", path, params=params)

    # Initial Baseline Proxmox GET Methods
    async def get_cluster_status(self) -> Any:
        """Fetch Proxmox cluster status."""
        return await self._get("/cluster/status")

    async def get_nodes(self) -> Any:
        """Fetch list of Proxmox nodes."""
        return await self._get("/nodes")

    async def list_vms(self, node: str) -> Any:
        """Fetch list of QEMU VMs on a specific node."""
        return await self._get(f"/nodes/{node}/qemu")

    async def get_storage(self, node: str | None = None) -> Any:
        """Fetch storage pools (cluster-wide or for specific node)."""
        if node:
            return await self._get(f"/nodes/{node}/storage")
        return await self._get("/storage")
