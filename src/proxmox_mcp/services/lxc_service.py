"""LXC domain service encapsulating Proxmox LXC container business logic."""

from __future__ import annotations

import time
from typing import Any

from loguru import logger

from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import (
    ConfirmationRequiredError,
    ProxmoxMcpError,
)
from proxmox_mcp.models.lxc import (
    LxcCloneParams,
    LxcConfig,
    LxcCreateParams,
    LxcFeaturesConfig,
    LxcInfo,
    LxcMountPointConfig,
    LxcNetworkConfig,
    LxcResizeParams,
    LxcResourcesConfig,
    LxcSnapshotInfo,
    LxcSnapshotParams,
    LxcStatus,
)
from proxmox_mcp.models.shared import OperationResult


def _extract_task_id(res: Any) -> str | None:
    """Extract Proxmox task UPID string from API response."""
    if isinstance(res, str) and res.startswith("UPID:"):
        return res
    if isinstance(res, dict):
        if res.get("task_id"):
            return str(res["task_id"])
        if res.get("upid"):
            return str(res["upid"])
    return None


def _format_features(features: LxcFeaturesConfig | dict[str, Any] | str) -> str:
    """Format LXC feature specs into Proxmox feature comma-separated string."""
    if isinstance(features, str):
        return features
    if isinstance(features, LxcFeaturesConfig):
        items: list[str] = []
        if features.nesting is not None:
            items.append(f"nesting={1 if features.nesting else 0}")
        if features.keyctl is not None:
            items.append(f"keyctl={1 if features.keyctl else 0}")
        if features.fuse is not None:
            items.append(f"fuse={1 if features.fuse else 0}")
        if features.mknod is not None:
            items.append(f"mknod={1 if features.mknod else 0}")
        if features.mount is not None:
            items.append(f"mount={features.mount}")
        return ",".join(items)
    if isinstance(features, dict):
        items = []
        for k, v in features.items():
            if isinstance(v, bool):
                items.append(f"{k}={1 if v else 0}")
            else:
                items.append(f"{k}={v}")
        return ",".join(items)
    return str(features)


class LxcService:
    """Business logic service layer for LXC Containers."""

    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()

    def _check_confirmation(self, confirm: bool, action: str) -> None:
        """Enforce confirmation guardrail for destructive operations."""
        if not confirm:
            logger.warning("Blocked unconfirmed destructive action: {}", action)
            raise ConfirmationRequiredError(
                f"Operation '{action}' is destructive and requires explicit confirmation. Set confirm=True."
            )

    async def list_containers(self, node: str) -> list[LxcInfo]:
        """List all LXC containers on a specific node."""
        raw = await self.client.list_containers(node)
        containers: list[LxcInfo] = []
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    data = dict(item)
                    data["node"] = node
                    if "vmid" in data:
                        data["vmid"] = int(data["vmid"])
                    containers.append(LxcInfo.model_validate(data))
        return containers

    async def get_container_status(self, node: str, vmid: int) -> LxcStatus:
        """Fetch current detailed status for an LXC container."""
        raw = await self.client.get_container_status(node, vmid)
        if isinstance(raw, dict):
            data = dict(raw)
            data["node"] = node
            data["vmid"] = vmid
            return LxcStatus.model_validate(data)
        raise ProxmoxMcpError(f"Invalid status response for container {vmid}")

    async def get_container_config(self, node: str, vmid: int) -> LxcConfig:
        """Fetch configuration options for an LXC container."""
        raw = await self.client.get_container_config(node, vmid)
        if isinstance(raw, dict):
            data = dict(raw)
            mount_points: dict[str, Any] = {}
            networks: dict[str, Any] = {}
            extra: dict[str, Any] = {}
            known_keys = {
                "vmid",
                "hostname",
                "name",
                "ostype",
                "arch",
                "unprivileged",
                "features",
                "memory",
                "swap",
                "cores",
                "cpulimit",
                "cpuweight",
                "rootfs",
                "nameserver",
                "searchdomain",
                "description",
                "tags",
                "protection",
                "onboot",
                "startup",
            }
            for k, v in data.items():
                if k.startswith("mp") and len(k) > 2 and k[2:].isdigit():
                    mount_points[k] = v
                elif k.startswith("net") and len(k) > 3 and k[3:].isdigit():
                    networks[k] = v
                elif k not in known_keys:
                    extra[k] = v

            cfg_data = {k: v for k, v in data.items() if k in known_keys}
            cfg_data["vmid"] = vmid
            cfg_data["mount_points"] = mount_points
            cfg_data["networks"] = networks
            cfg_data["extra"] = extra
            return LxcConfig.model_validate(cfg_data)
        raise ProxmoxMcpError(f"Invalid config response for container {vmid}")

    async def create_container(self, params: LxcCreateParams) -> OperationResult:
        """Create a new LXC container (defaults to unprivileged=True)."""
        start_time = time.perf_counter()
        data = params.model_dump(exclude_none=True)
        node = data.pop("node")

        # Resolve hostname/name display alias
        if "name" in data and "hostname" not in data:
            data["hostname"] = data.pop("name")

        # Handle disk rootfs spec
        storage = data.pop("storage", "local-lvm")
        disk_size = data.pop("disk_size", "8G")
        if "rootfs" not in data and storage and disk_size:
            data["rootfs"] = f"{storage}:{disk_size}"

        # Handle features formatting
        if "features" in data:
            data["features"] = _format_features(data["features"])

        res = await self.client.create_container(node, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        cname = params.hostname or params.name or f"CT{params.vmid or ''}"
        return OperationResult(
            success=True,
            message=f"LXC Container '{cname}' creation submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": params.vmid, "response": res},
        )

    async def clone_container(self, params: LxcCloneParams) -> OperationResult:
        """Clone an existing container or template."""
        start_time = time.perf_counter()
        data = params.model_dump(exclude_none=True)
        node = data.pop("node")
        vmid = data.pop("vmid")
        newid = data.pop("newid")
        if "name" in data and "hostname" not in data:
            data["hostname"] = data.pop("name")
        res = await self.client.clone_container(node, vmid, newid, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} clone to ID {newid} submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "newid": newid, "response": res},
        )

    async def template_container(self, node: str, vmid: int) -> OperationResult:
        """Convert an LXC container to a template."""
        start_time = time.perf_counter()
        res = await self.client.template_container(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} conversion to template submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def delete_container(
        self,
        node: str,
        vmid: int,
        destroy_unreferenced_disks: bool = True,
        confirm: bool = False,
    ) -> OperationResult:
        """Delete an LXC container (requires confirmation)."""
        self._check_confirmation(confirm, f"delete_container(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.delete_container(
            node, vmid, destroy_unreferenced_disks=destroy_unreferenced_disks
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} deletion submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def start_container(self, node: str, vmid: int) -> OperationResult:
        """Start a stopped LXC container."""
        start_time = time.perf_counter()
        res = await self.client.start_container(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} start submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def stop_container(
        self, node: str, vmid: int, confirm: bool = False
    ) -> OperationResult:
        """Force stop an LXC container (requires confirmation)."""
        self._check_confirmation(confirm, f"stop_container(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.stop_container(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} force-stop submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def shutdown_container(
        self, node: str, vmid: int, timeout_sec: int | None = None, confirm: bool = False
    ) -> OperationResult:
        """Gracefully shutdown an LXC container (requires confirmation)."""
        self._check_confirmation(confirm, f"shutdown_container(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.shutdown_container(node, vmid, timeout_sec=timeout_sec)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} graceful shutdown submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def restart_container(
        self, node: str, vmid: int, confirm: bool = False
    ) -> OperationResult:
        """Reboot/restart an LXC container (requires confirmation)."""
        self._check_confirmation(confirm, f"restart_container(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.restart_container(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} reboot submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def resize_disk(self, params: LxcResizeParams) -> OperationResult:
        """Resize LXC container rootfs or mount volume."""
        start_time = time.perf_counter()
        res = await self.client.resize_container_disk(
            params.node, params.vmid, params.disk, params.size
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {params.vmid} disk '{params.disk}' resize to '{params.size}' submitted.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "disk": params.disk, "response": res},
        )

    async def update_resources(self, params: LxcResourcesConfig) -> OperationResult:
        """Update CPU and Memory resources for an LXC container."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for update_resources")
        start_time = time.perf_counter()
        data = params.model_dump(exclude={"node", "vmid"}, exclude_none=True)
        res = await self.client.update_container_config(params.node, params.vmid, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {params.vmid} resources updated on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "response": res},
        )

    async def configure_features(
        self,
        node: str,
        vmid: int,
        features: LxcFeaturesConfig | str | dict[str, Any],
    ) -> OperationResult:
        """Configure feature flags (nesting, keyctl, etc.) for an LXC container."""
        start_time = time.perf_counter()
        feat_str = _format_features(features)
        res = await self.client.update_container_config(node, vmid, features=feat_str)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"LXC Container {vmid} features updated on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "features": feat_str, "response": res},
        )

    async def add_bind_mount(self, params: LxcMountPointConfig) -> OperationResult:
        """Add or update a mount point (mp0..mp99) on an LXC container."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for add_bind_mount")
        start_time = time.perf_counter()

        # Build volume spec string
        spec_base = params.volume or params.storage or "local-lvm"
        spec = f"{spec_base},mp={params.mp}"
        options: list[str] = []
        if params.size and "size=" not in spec:
            options.append(f"size={params.size}")
        if params.read_only:
            options.append("ro=1")
        if params.backup is False:
            options.append("backup=0")
        if params.shared:
            options.append("shared=1")
        if params.replicate:
            options.append("replicate=1")

        if options:
            spec += f",{','.join(options)}"

        # Find key or default to mp0
        mp_key = "mp0"
        res = await self.client.update_container_config(
            params.node, params.vmid, **{mp_key: spec}
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Mount point '{params.mp}' ({mp_key}) added to LXC container {params.vmid} on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "mp": mp_key, "response": res},
        )

    async def remove_bind_mount(
        self, node: str, vmid: int, mp_key: str, confirm: bool = False
    ) -> OperationResult:
        """Remove a mount point from an LXC container (requires confirmation)."""
        self._check_confirmation(
            confirm, f"remove_bind_mount(node={node}, vmid={vmid}, mp_key={mp_key})"
        )
        start_time = time.perf_counter()
        res = await self.client.update_container_config(node, vmid, delete=mp_key)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Mount point '{mp_key}' removed from LXC container {vmid} on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "mp_key": mp_key, "response": res},
        )

    async def configure_network(self, params: LxcNetworkConfig) -> OperationResult:
        """Configure network adapter settings for an LXC container."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for configure_network")
        start_time = time.perf_counter()

        net_spec = f"name={params.name},bridge={params.bridge}"
        if params.ip:
            net_spec += f",ip={params.ip}"
        if params.ip6:
            net_spec += f",ip6={params.ip6}"
        if params.gw:
            net_spec += f",gw={params.gw}"
        if params.gw6:
            net_spec += f",gw6={params.gw6}"
        if params.hwaddr:
            net_spec += f",hwaddr={params.hwaddr}"
        if params.tag is not None:
            net_spec += f",tag={params.tag}"
        if params.firewall is not None:
            net_spec += f",firewall={1 if params.firewall else 0}"
        if params.rate is not None:
            net_spec += f",rate={params.rate}"

        net_key = params.net_id or "net0"
        res = await self.client.update_container_config(
            params.node, params.vmid, **{net_key: net_spec}
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Network adapter '{net_key}' updated for LXC container {params.vmid} on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "net_key": net_key, "response": res},
        )

    async def configure_dns(
        self,
        node: str,
        vmid: int,
        nameserver: str | None = None,
        searchdomain: str | None = None,
    ) -> OperationResult:
        """Configure DNS settings for an LXC container."""
        start_time = time.perf_counter()
        data: dict[str, Any] = {}
        if nameserver is not None:
            data["nameserver"] = nameserver
        if searchdomain is not None:
            data["searchdomain"] = searchdomain

        res = await self.client.update_container_config(node, vmid, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"DNS settings updated for LXC container {vmid} on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def list_snapshots(self, node: str, vmid: int) -> list[LxcSnapshotInfo]:
        """List all snapshots for an LXC container."""
        raw = await self.client.list_container_snapshots(node, vmid)
        if isinstance(raw, list):
            return [
                LxcSnapshotInfo.model_validate(item)
                for item in raw
                if isinstance(item, dict)
            ]
        return []

    async def create_snapshot(self, params: LxcSnapshotParams) -> OperationResult:
        """Create a snapshot of an LXC container."""
        start_time = time.perf_counter()
        res = await self.client.create_container_snapshot(
            params.node,
            params.vmid,
            params.snapname,
            description=params.description,
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Snapshot '{params.snapname}' creation submitted for LXC container {params.vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "snapname": params.snapname, "response": res},
        )

    async def rollback_snapshot(
        self, node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> OperationResult:
        """Rollback container state to a snapshot (requires confirmation)."""
        self._check_confirmation(
            confirm, f"rollback_snapshot(node={node}, vmid={vmid}, snapname={snapname})"
        )
        start_time = time.perf_counter()
        res = await self.client.rollback_container_snapshot(node, vmid, snapname)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Rollback to snapshot '{snapname}' submitted for LXC container {vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "snapname": snapname, "response": res},
        )

    async def delete_snapshot(
        self, node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> OperationResult:
        """Delete container snapshot (requires confirmation)."""
        self._check_confirmation(
            confirm, f"delete_snapshot(node={node}, vmid={vmid}, snapname={snapname})"
        )
        start_time = time.perf_counter()
        res = await self.client.delete_container_snapshot(node, vmid, snapname)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Deletion of snapshot '{snapname}' submitted for LXC container {vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "snapname": snapname, "response": res},
        )
