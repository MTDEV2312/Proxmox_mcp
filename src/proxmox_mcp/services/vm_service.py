"""VM domain service encapsulating Proxmox QEMU business logic."""

from __future__ import annotations

import time
from typing import Any

from loguru import logger

from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import (
    ConfirmationRequiredError,
    ProxmoxMcpError,
)
from proxmox_mcp.models.cloudinit import (
    CloudInitConfig,
    CloudInitConfigUpdate,
    CloudInitDriveConfig,
    SSHKeyModel,
)
from proxmox_mcp.models.shared import OperationResult
from proxmox_mcp.models.vm import (
    VmCloneParams,
    VmCloudInitConfig,
    VmConfig,
    VmCpuConfig,
    VmCreateParams,
    VmDiskConfig,
    VmInfo,
    VmMemoryConfig,
    VmMigrateParams,
    VmMoveDiskParams,
    VmResizeParams,
    VmSnapshotInfo,
    VmSnapshotParams,
    VmStatus,
)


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


class VmService:
    """Business logic service layer for QEMU Virtual Machines."""

    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()

    def _check_confirmation(self, confirm: bool, action: str) -> None:
        """Enforce confirmation guardrail for destructive operations."""
        if not confirm:
            logger.warning("Blocked unconfirmed destructive action: {}", action)
            raise ConfirmationRequiredError(
                f"Operation '{action}' is destructive and requires explicit confirmation. Set confirm=True."
            )

    async def list_vms(self, node: str) -> list[VmInfo]:
        """List all QEMU virtual machines on a specific node."""
        raw = await self.client.list_vms(node)
        vms: list[VmInfo] = []
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    data = dict(item)
                    data["node"] = node
                    vms.append(VmInfo.model_validate(data))
        return vms

    async def get_vm_status(self, node: str, vmid: int) -> VmStatus:
        """Fetch current detailed status for a QEMU VM."""
        raw = await self.client.get_vm_status(node, vmid)
        if isinstance(raw, dict):
            data = dict(raw)
            data["node"] = node
            data["vmid"] = vmid
            return VmStatus.model_validate(data)
        raise ProxmoxMcpError(f"Invalid status response for VM {vmid}")

    async def get_vm_config(self, node: str, vmid: int) -> VmConfig:
        """Fetch configuration options for a QEMU VM."""
        raw = await self.client.get_vm_config(node, vmid)
        if isinstance(raw, dict):
            data = dict(raw)
            disks: dict[str, Any] = {}
            networks: dict[str, Any] = {}
            extra: dict[str, Any] = {}
            known_keys = {
                "vmid",
                "name",
                "cores",
                "sockets",
                "cpu",
                "numa",
                "vcpus",
                "memory",
                "ballooning",
                "hugepages",
                "boot",
                "bios",
                "ciuser",
                "ipconfig0",
                "sshkeys",
                "agent",
                "tags",
                "protection",
                "startup",
                "watchdog",
                "description",
            }
            for k, v in data.items():
                if (
                    k.startswith(("scsi", "virtio", "ide", "sata"))
                    and len(k) > 4
                    and k[4:].isdigit()
                ):
                    disks[k] = v
                elif k.startswith("net") and len(k) > 3 and k[3:].isdigit():
                    networks[k] = v
                elif k not in known_keys:
                    extra[k] = v

            cfg_data = {k: v for k, v in data.items() if k in known_keys}
            cfg_data["vmid"] = vmid
            cfg_data["disks"] = disks
            cfg_data["networks"] = networks
            cfg_data["extra"] = extra
            return VmConfig.model_validate(cfg_data)
        raise ProxmoxMcpError(f"Invalid config response for VM {vmid}")

    async def create_vm(self, params: VmCreateParams) -> OperationResult:
        """Create a new QEMU virtual machine."""
        start_time = time.perf_counter()
        data = params.model_dump(exclude_none=True)
        node = data.pop("node")
        res = await self.client.create_vm(node, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        vmid_msg = f" (ID: {params.vmid})" if params.vmid else ""
        return OperationResult(
            success=True,
            message=f"VM '{params.name}'{vmid_msg} creation submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": params.vmid, "response": res},
        )

    async def clone_vm(self, params: VmCloneParams) -> OperationResult:
        """Clone an existing VM or template."""
        start_time = time.perf_counter()
        data = params.model_dump(exclude_none=True)
        node = data.pop("node")
        vmid = data.pop("vmid")
        newid = data.pop("newid")
        res = await self.client.clone_vm(node, vmid, newid, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} clone to ID {newid} submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "newid": newid, "response": res},
        )

    async def migrate_vm(self, params: VmMigrateParams) -> OperationResult:
        """Migrate VM to target node."""
        start_time = time.perf_counter()
        data = params.model_dump(exclude_none=True)
        node = data.pop("node")
        vmid = data.pop("vmid")
        target = data.pop("target")
        res = await self.client.migrate_vm(node, vmid, target, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} migration from '{node}' to '{target}' submitted.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "target": target, "response": res},
        )

    async def delete_vm(
        self, node: str, vmid: int, purge: bool = True, confirm: bool = False
    ) -> OperationResult:
        """Delete a QEMU VM (requires confirmation)."""
        self._check_confirmation(confirm, f"delete_vm(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.delete_vm(node, vmid, purge=purge)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} deletion submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def start_vm(self, node: str, vmid: int) -> OperationResult:
        """Start a stopped QEMU VM."""
        start_time = time.perf_counter()
        res = await self.client.start_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} start submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def stop_vm(self, node: str, vmid: int, confirm: bool = False) -> OperationResult:
        """Force stop a running QEMU VM (requires confirmation)."""
        self._check_confirmation(confirm, f"stop_vm(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.stop_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} force-stop submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def shutdown_vm(self, node: str, vmid: int) -> OperationResult:
        """Gracefully shutdown a QEMU VM via ACPI."""
        start_time = time.perf_counter()
        res = await self.client.shutdown_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} graceful shutdown submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def reboot_vm(self, node: str, vmid: int, confirm: bool = False) -> OperationResult:
        """Reboot a running QEMU VM."""
        if not confirm:
            self._check_confirmation(confirm, f"reboot_vm(node={node}, vmid={vmid})")
        start_time = time.perf_counter()
        res = await self.client.reboot_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} reboot submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def pause_vm(self, node: str, vmid: int) -> OperationResult:
        """Pause a running QEMU VM."""
        start_time = time.perf_counter()
        res = await self.client.pause_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} pause submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def resume_vm(self, node: str, vmid: int) -> OperationResult:
        """Resume a paused QEMU VM."""
        start_time = time.perf_counter()
        res = await self.client.resume_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} resume submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def suspend_vm(self, node: str, vmid: int, todisk: bool = True) -> OperationResult:
        """Suspend VM state to disk."""
        start_time = time.perf_counter()
        res = await self.client.suspend_vm(node, vmid, todisk=todisk)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} suspend submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def template_vm(self, node: str, vmid: int) -> OperationResult:
        """Convert a QEMU VM to a template."""
        start_time = time.perf_counter()
        res = await self.client.template_vm(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {vmid} conversion to template submitted on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def update_cpu(self, params: VmCpuConfig) -> OperationResult:
        """Update CPU configuration of a VM."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for update_cpu")
        start_time = time.perf_counter()
        data = params.model_dump(exclude={"node", "vmid"}, exclude_none=True)
        res = await self.client.update_vm_config(params.node, params.vmid, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {params.vmid} CPU configuration updated on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "response": res},
        )

    async def update_memory(self, params: VmMemoryConfig) -> OperationResult:
        """Update RAM memory configuration of a VM."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for update_memory")
        start_time = time.perf_counter()
        data = params.model_dump(exclude={"node", "vmid"}, exclude_none=True)
        res = await self.client.update_vm_config(params.node, params.vmid, **data)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"VM {params.vmid} Memory configuration updated on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "response": res},
        )

    async def resize_disk(self, params: VmResizeParams) -> OperationResult:
        """Resize a Virtual Disk."""
        start_time = time.perf_counter()
        res = await self.client.resize_vm_disk(
            params.node, params.vmid, params.disk, params.size
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Disk '{params.disk}' resize to '{params.size}' submitted for VM {params.vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "disk": params.disk, "response": res},
        )

    async def add_disk(self, params: VmDiskConfig) -> OperationResult:
        """Attach/create a new disk on a VM."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for add_disk")
        start_time = time.perf_counter()
        # Format disk key e.g., scsi0 or find next free index in config
        # Defaulting disk slot key or receiving in parameters
        disk_spec = f"{params.storage}:{params.size}"
        options = []
        if params.cache:
            options.append(f"cache={params.cache}")
        if params.discard:
            options.append("discard=on")
        if params.iothread:
            options.append("iothread=1")
        if params.ssd:
            options.append("ssd=1")
        if params.backup is False:
            options.append("backup=0")

        if options:
            disk_spec += f",{','.join(options)}"

        # Default to scsi0 if not specified
        disk_key = f"{params.type}0"
        res = await self.client.update_vm_config(params.node, params.vmid, **{disk_key: disk_spec})
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Disk '{disk_key}' added to VM {params.vmid} on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "disk": disk_key, "response": res},
        )

    async def move_disk(self, params: VmMoveDiskParams) -> OperationResult:
        """Move a disk volume to a different storage pool."""
        start_time = time.perf_counter()
        target_stg = params.target_storage or params.storage
        res = await self.client.move_vm_disk(
            params.node, params.vmid, params.disk, target_stg, delete=params.delete
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Move of disk '{params.disk}' to storage '{target_stg}' submitted for VM {params.vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "disk": params.disk, "response": res},
        )

    async def configure_cloudinit(
        self, params: CloudInitConfig, storage: str = "local-lvm"
    ) -> OperationResult:
        """Update Cloud-Init settings for a VM, auto-attaching drive if missing, and regenerating ISO."""
        if not params.node or not params.vmid:
            raise ProxmoxMcpError("node and vmid are required for configure_cloudinit")
        start_time = time.perf_counter()

        # Check existing drive configuration for cloudinit media
        raw_cfg = await self.client.get_vm_config(params.node, params.vmid)
        has_cloudinit_drive = False
        if isinstance(raw_cfg, dict):
            for v in raw_cfg.values():
                if isinstance(v, str) and "cloudinit" in v:
                    has_cloudinit_drive = True
                    break

        if not has_cloudinit_drive:
            logger.info(
                "No Cloud-Init drive found for VM {}. Auto-attaching ide2 with storage '{}'",
                params.vmid,
                storage,
            )
            await self.client.update_vm_config(
                params.node, params.vmid, ide2=f"{storage}:cloudinit"
            )

        data = params.model_dump(exclude={"node", "vmid"}, exclude_none=True)
        res = await self.client.update_vm_config(params.node, params.vmid, **data)

        # Trigger Cloud-Init ISO regeneration
        await self.client.regenerate_cloudinit(params.node, params.vmid)

        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Cloud-Init parameters updated and ISO regenerated for VM {params.vmid} on node '{params.node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "response": res},
        )

    async def get_cloudinit_config(self, node: str, vmid: int) -> CloudInitConfig:
        """Fetch Cloud-Init configuration options for a VM."""
        raw = await self.client.get_vm_config(node, vmid)
        if isinstance(raw, dict):
            ci_keys = {
                "ciuser",
                "cipassword",
                "sshkeys",
                "ipconfig0",
                "ipconfig1",
                "nameserver",
                "searchdomain",
                "cicustom",
                "ciupgrade",
                "citype",
            }
            ci_data = {k: v for k, v in raw.items() if k in ci_keys}
            ci_data["node"] = node
            ci_data["vmid"] = vmid
            return CloudInitConfig.model_validate(ci_data)
        raise ProxmoxMcpError(f"Invalid config response for VM {vmid}")

    async def regenerate_cloudinit_drive(self, node: str, vmid: int) -> OperationResult:
        """Regenerate Cloud-Init ISO image for a VM."""
        return await self.regenerate_cloudinit(node, vmid)

    async def regenerate_cloudinit(self, node: str, vmid: int) -> OperationResult:
        """Regenerate Cloud-Init ISO image."""
        start_time = time.perf_counter()
        res = await self.client.regenerate_cloudinit(node, vmid)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Cloud-Init image regenerated for VM {vmid} on node '{node}'.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "response": res},
        )

    async def list_snapshots(self, node: str, vmid: int) -> list[VmSnapshotInfo]:
        """List all snapshots for a VM."""
        raw = await self.client.list_vm_snapshots(node, vmid)
        if isinstance(raw, list):
            return [
                VmSnapshotInfo.model_validate(item)
                for item in raw
                if isinstance(item, dict)
            ]
        return []

    async def create_snapshot(self, params: VmSnapshotParams) -> OperationResult:
        """Create a snapshot of a VM."""
        start_time = time.perf_counter()
        res = await self.client.create_vm_snapshot(
            params.node,
            params.vmid,
            params.snapname,
            description=params.description,
            vmstate=params.vmstate,
        )
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Snapshot '{params.snapname}' creation submitted for VM {params.vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": params.node, "vmid": params.vmid, "snapname": params.snapname, "response": res},
        )

    async def rollback_snapshot(
        self, node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> OperationResult:
        """Rollback VM state to snapshot (requires confirmation)."""
        self._check_confirmation(
            confirm, f"rollback_snapshot(node={node}, vmid={vmid}, snapname={snapname})"
        )
        start_time = time.perf_counter()
        res = await self.client.rollback_vm_snapshot(node, vmid, snapname)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Rollback to snapshot '{snapname}' submitted for VM {vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "snapname": snapname, "response": res},
        )

    async def delete_snapshot(
        self, node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> OperationResult:
        """Delete VM snapshot (requires confirmation)."""
        self._check_confirmation(
            confirm, f"delete_snapshot(node={node}, vmid={vmid}, snapname={snapname})"
        )
        start_time = time.perf_counter()
        res = await self.client.delete_vm_snapshot(node, vmid, snapname)
        duration = (time.perf_counter() - start_time) * 1000.0
        task_id = _extract_task_id(res)
        return OperationResult(
            success=True,
            message=f"Deletion of snapshot '{snapname}' submitted for VM {vmid}.",
            task_id=task_id,
            duration_ms=duration,
            data={"node": node, "vmid": vmid, "snapname": snapname, "response": res},
        )
