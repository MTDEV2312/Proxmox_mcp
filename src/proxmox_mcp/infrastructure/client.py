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

        raw_host = self.settings.proxmox_host or "localhost"
        port = self.settings.proxmox_port

        if "://" in raw_host:
            raw_host = raw_host.split("://", 1)[1]

        if ":" in raw_host:
            host_part, port_part = raw_host.split(":", 1)
            raw_host = host_part
            if port_part.isdigit():
                port = int(port_part)

        self.base_url = f"https://{raw_host}:{port}/api2/json"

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

    # QEMU Virtual Machine Methods
    async def create_vm(self, node: str, **params: Any) -> Any:
        """Create a new QEMU virtual machine."""
        clean_params = {k: v for k, v in params.items() if v is not None}
        return await self._post(f"/nodes/{node}/qemu", **clean_params)

    async def get_vm_status(self, node: str, vmid: int) -> Any:
        """Fetch detailed runtime status of a QEMU VM."""
        return await self._get(f"/nodes/{node}/qemu/{vmid}/status/current")

    async def get_vm_config(self, node: str, vmid: int) -> Any:
        """Fetch full configuration properties of a QEMU VM."""
        return await self._get(f"/nodes/{node}/qemu/{vmid}/config")

    async def update_vm_config(self, node: str, vmid: int, **params: Any) -> Any:
        """Update configuration parameters of a QEMU VM."""
        clean_params = {k: v for k, v in params.items() if v is not None}
        return await self._post(f"/nodes/{node}/qemu/{vmid}/config", **clean_params)

    async def delete_vm(
        self,
        node: str,
        vmid: int,
        purge: bool = True,
        destroy_unreferenced_disks: bool = True,
    ) -> Any:
        """Delete a QEMU VM and purge allocated resources."""
        params: dict[str, Any] = {}
        if purge:
            params["purge"] = 1
        if destroy_unreferenced_disks:
            params["destroy-unreferenced-disks"] = 1
        return await self._delete(f"/nodes/{node}/qemu/{vmid}", **params)

    async def start_vm(self, node: str, vmid: int) -> Any:
        """Start a QEMU VM."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/start")

    async def stop_vm(self, node: str, vmid: int) -> Any:
        """Stop a QEMU VM forcefully (power off)."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/stop")

    async def shutdown_vm(self, node: str, vmid: int) -> Any:
        """Gracefully shutdown a QEMU VM via ACPI."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/shutdown")

    async def reboot_vm(self, node: str, vmid: int) -> Any:
        """Reboot a QEMU VM."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/reboot")

    async def pause_vm(self, node: str, vmid: int) -> Any:
        """Pause execution of a running QEMU VM."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/suspend")

    async def resume_vm(self, node: str, vmid: int) -> Any:
        """Resume a paused QEMU VM."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/resume")

    async def suspend_vm(self, node: str, vmid: int, todisk: bool = True) -> Any:
        """Suspend a QEMU VM state to disk."""
        data: dict[str, Any] = {}
        if todisk:
            data["todisk"] = 1
        return await self._post(f"/nodes/{node}/qemu/{vmid}/status/suspend", **data)

    async def clone_vm(self, node: str, vmid: int, newid: int, **params: Any) -> Any:
        """Clone a QEMU VM or template to a new VM ID."""
        data: dict[str, Any] = {"newid": newid}
        for k, v in params.items():
            if v is not None:
                if k == "full":
                    data["full"] = 1 if v else 0
                else:
                    data[k] = v
        return await self._post(f"/nodes/{node}/qemu/{vmid}/clone", **data)

    async def migrate_vm(self, node: str, vmid: int, target: str, **params: Any) -> Any:
        """Migrate a QEMU VM to another cluster node."""
        data: dict[str, Any] = {"target": target}
        for k, v in params.items():
            if v is not None:
                if isinstance(v, bool):
                    data[k] = 1 if v else 0
                else:
                    data[k] = v
        return await self._post(f"/nodes/{node}/qemu/{vmid}/migrate", **data)

    async def template_vm(self, node: str, vmid: int) -> Any:
        """Convert a QEMU VM to a template."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/template")

    async def resize_vm_disk(self, node: str, vmid: int, disk: str, size: str) -> Any:
        """Resize a virtual disk attached to a VM."""
        return await self._put(f"/nodes/{node}/qemu/{vmid}/resize", disk=disk, size=size)

    async def move_vm_disk(
        self, node: str, vmid: int, disk: str, storage: str, delete: bool = True
    ) -> Any:
        """Move a VM virtual disk to a different storage pool."""
        data: dict[str, Any] = {"disk": disk, "storage": storage}
        if delete:
            data["delete"] = 1
        return await self._post(f"/nodes/{node}/qemu/{vmid}/move_disk", **data)

    async def list_vm_snapshots(self, node: str, vmid: int) -> Any:
        """List snapshots for a QEMU VM."""
        return await self._get(f"/nodes/{node}/qemu/{vmid}/snapshot")

    async def create_vm_snapshot(
        self,
        node: str,
        vmid: int,
        snapname: str,
        description: str | None = None,
        vmstate: bool = False,
    ) -> Any:
        """Create a new snapshot for a QEMU VM."""
        data: dict[str, Any] = {"snapname": snapname}
        if description:
            data["description"] = description
        if vmstate:
            data["vmstate"] = 1
        return await self._post(f"/nodes/{node}/qemu/{vmid}/snapshot", **data)

    async def rollback_vm_snapshot(self, node: str, vmid: int, snapname: str) -> Any:
        """Rollback a QEMU VM state to a specific snapshot."""
        return await self._post(f"/nodes/{node}/qemu/{vmid}/snapshot/{snapname}/rollback")

    async def delete_vm_snapshot(self, node: str, vmid: int, snapname: str) -> Any:
        """Delete a snapshot of a QEMU VM."""
        return await self._delete(f"/nodes/{node}/qemu/{vmid}/snapshot/{snapname}")

    async def regenerate_cloudinit(self, node: str, vmid: int) -> Any:
        """Regenerate the cloud-init disk image for a QEMU VM."""
        return await self._put(f"/nodes/{node}/qemu/{vmid}/cloudinit")

    # LXC Container Methods
    async def list_containers(self, node: str) -> Any:
        """Fetch list of LXC containers on a specific node."""
        return await self._get(f"/nodes/{node}/lxc")

    async def get_container_status(self, node: str, vmid: int) -> Any:
        """Fetch detailed runtime status of an LXC container."""
        return await self._get(f"/nodes/{node}/lxc/{vmid}/status/current")

    async def get_container_config(self, node: str, vmid: int) -> Any:
        """Fetch full configuration properties of an LXC container."""
        return await self._get(f"/nodes/{node}/lxc/{vmid}/config")

    async def update_container_config(self, node: str, vmid: int, **params: Any) -> Any:
        """Update configuration parameters of an LXC container."""
        data: dict[str, Any] = {}
        for k, v in params.items():
            if v is not None:
                if isinstance(v, bool):
                    data[k] = 1 if v else 0
                else:
                    data[k] = v
        return await self._put(f"/nodes/{node}/lxc/{vmid}/config", **data)

    async def create_container(self, node: str, **params: Any) -> Any:
        """Create a new LXC container."""
        data: dict[str, Any] = {}
        for k, v in params.items():
            if v is not None:
                if isinstance(v, bool):
                    data[k] = 1 if v else 0
                else:
                    data[k] = v
        return await self._post(f"/nodes/{node}/lxc", **data)

    async def delete_container(
        self,
        node: str,
        vmid: int,
        destroy_unreferenced_disks: bool = True,
    ) -> Any:
        """Delete an LXC container."""
        params: dict[str, Any] = {}
        if destroy_unreferenced_disks:
            params["destroy-unreferenced-disks"] = 1
        return await self._delete(f"/nodes/{node}/lxc/{vmid}", **params)

    async def start_container(self, node: str, vmid: int) -> Any:
        """Start an LXC container."""
        return await self._post(f"/nodes/{node}/lxc/{vmid}/status/start")

    async def stop_container(self, node: str, vmid: int) -> Any:
        """Stop an LXC container forcefully."""
        return await self._post(f"/nodes/{node}/lxc/{vmid}/status/stop")

    async def shutdown_container(self, node: str, vmid: int, timeout_sec: int | None = None) -> Any:
        """Gracefully shutdown an LXC container."""
        data: dict[str, Any] = {}
        if timeout_sec is not None:
            data["timeout"] = timeout_sec
        return await self._post(f"/nodes/{node}/lxc/{vmid}/status/shutdown", **data)

    async def restart_container(self, node: str, vmid: int) -> Any:
        """Reboot/restart an LXC container."""
        return await self._post(f"/nodes/{node}/lxc/{vmid}/status/reboot")

    async def clone_container(self, node: str, vmid: int, newid: int, **params: Any) -> Any:
        """Clone an LXC container or template to a new container ID."""
        data: dict[str, Any] = {"newid": newid}
        for k, v in params.items():
            if v is not None:
                if isinstance(v, bool):
                    data[k] = 1 if v else 0
                else:
                    data[k] = v
        return await self._post(f"/nodes/{node}/lxc/{vmid}/clone", **data)

    async def template_container(self, node: str, vmid: int) -> Any:
        """Convert an LXC container to a template."""
        return await self._post(f"/nodes/{node}/lxc/{vmid}/template")

    async def resize_container_disk(self, node: str, vmid: int, disk: str, size: str) -> Any:
        """Resize a disk/volume attached to an LXC container."""
        return await self._put(f"/nodes/{node}/lxc/{vmid}/resize", disk=disk, size=size)

    async def list_container_snapshots(self, node: str, vmid: int) -> Any:
        """List snapshots for an LXC container."""
        return await self._get(f"/nodes/{node}/lxc/{vmid}/snapshot")

    async def create_container_snapshot(
        self,
        node: str,
        vmid: int,
        snapname: str,
        description: str | None = None,
    ) -> Any:
        """Create a new snapshot for an LXC container."""
        data: dict[str, Any] = {"snapname": snapname}
        if description:
            data["description"] = description
        return await self._post(f"/nodes/{node}/lxc/{vmid}/snapshot", **data)

    async def rollback_container_snapshot(self, node: str, vmid: int, snapname: str) -> Any:
        """Rollback an LXC container state to a specific snapshot."""
        return await self._post(f"/nodes/{node}/lxc/{vmid}/snapshot/{snapname}/rollback")

    async def delete_container_snapshot(self, node: str, vmid: int, snapname: str) -> Any:
        """Delete a snapshot of an LXC container."""
        return await self._delete(f"/nodes/{node}/lxc/{vmid}/snapshot/{snapname}")

    # Support Domains Endpoints: Cluster
    async def get_cluster_resources(self, type_filter: str | None = None) -> Any:
        """Fetch resources across the cluster."""
        params: dict[str, Any] = {}
        if type_filter:
            params["type"] = type_filter
        return await self._get("/cluster/resources", **params)

    async def get_cluster_tasks(self, limit: int | None = None) -> Any:
        """Fetch cluster-wide task history."""
        res = await self._get("/cluster/tasks")
        if isinstance(res, list) and limit is not None:
            return res[:limit]
        return res

    # Support Domains Endpoints: Nodes
    async def list_nodes(self) -> Any:
        """List all cluster nodes."""
        return await self._get("/nodes")

    async def get_node_status(self, node: str) -> Any:
        """Fetch status and hardware utilization for a node."""
        return await self._get(f"/nodes/{node}/status")

    async def get_node_network(self, node: str) -> Any:
        """Fetch network interface configuration for a node."""
        return await self._get(f"/nodes/{node}/network")

    async def get_node_storage(self, node: str) -> Any:
        """Fetch storage pools available on a node."""
        return await self._get(f"/nodes/{node}/storage")

    # Support Domains Endpoints: Storage
    async def list_storage(self, node: str | None = None) -> Any:
        """List storage pools globally or on a specific node."""
        if node:
            return await self._get(f"/nodes/{node}/storage")
        return await self._get("/storage")

    async def get_storage_status(self, node: str, storage: str) -> Any:
        """Fetch status for a specific storage pool on a node."""
        return await self._get(f"/nodes/{node}/storage/{storage}/status")

    async def get_storage_content(
        self,
        node: str,
        storage: str,
        content_type: str | None = None,
    ) -> Any:
        """Fetch content listing for a storage pool on a node."""
        params: dict[str, Any] = {}
        if content_type:
            params["content"] = content_type
        return await self._get(f"/nodes/{node}/storage/{storage}/content", **params)

    async def create_backup(
        self,
        node: str,
        vmid: int,
        storage: str,
        mode: str = "snapshot",
        compress: str = "zstd",
        **params: Any,
    ) -> Any:
        """Execute a vzdump backup operation for a VM or LXC container."""
        return await self._post(
            f"/nodes/{node}/vzdump",
            vmid=vmid,
            storage=storage,
            mode=mode,
            compress=compress,
            **params,
        )

    # Support Domains Endpoints: Tasks
    async def list_tasks(
        self,
        node: str | None = None,
        limit: int | None = None,
        user: str | None = None,
    ) -> Any:
        """List task log history globally or for a node."""
        if node:
            params: dict[str, Any] = {}
            if limit is not None:
                params["limit"] = limit
            if user:
                params["userfilter"] = user
            return await self._get(f"/nodes/{node}/tasks", **params)

        res = await self._get("/cluster/tasks")
        if isinstance(res, list):
            if user:
                res = [t for t in res if isinstance(t, dict) and t.get("user") == user]
            if limit is not None:
                res = res[:limit]
        return res

    async def get_task_status(self, node: str, upid: str) -> Any:
        """Fetch status of an asynchronous task by UPID."""
        return await self._get(f"/nodes/{node}/tasks/{upid}/status")

    async def get_task_log(
        self,
        node: str,
        upid: str,
        start: int = 0,
        limit: int = 50,
    ) -> Any:
        """Fetch log output lines of an asynchronous task by UPID."""
        params = {"start": start, "limit": limit}
        return await self._get(f"/nodes/{node}/tasks/{upid}/log", **params)



