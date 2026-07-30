"""FastMCP Tools for QEMU Virtual Machines."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.models.vm import (
    VmCloneParams,
    VmCloudInitConfig,
    VmCpuConfig,
    VmCreateParams,
    VmDiskConfig,
    VmMemoryConfig,
    VmMigrateParams,
    VmMoveDiskParams,
    VmResizeParams,
    VmSnapshotParams,
)
from proxmox_mcp.services.vm_service import VmService


def register_vm_tools(
    mcp: FastMCP,
    service: VmService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register VM domain tools with FastMCP server."""
    vm_service = service or VmService()
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="list_vms",
        description="List all QEMU virtual machines on a specified node.",
    )
    async def list_vms(node: str) -> Any:
        return await sec.execute_tool(
            "list_vms",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            vm_service.list_vms,
            node=node,
        )

    @mcp.tool(
        name="get_vm_status",
        description="Fetch detailed runtime status of a QEMU virtual machine.",
    )
    async def get_vm_status(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "get_vm_status",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            vm_service.get_vm_status,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="get_vm_config",
        description="Fetch configuration settings of a QEMU virtual machine.",
    )
    async def get_vm_config(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "get_vm_config",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            vm_service.get_vm_config,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="create_vm",
        description="Create a new QEMU virtual machine on a specified node.",
    )
    async def create_vm(
        node: str,
        name: str,
        vmid: int | None = None,
        memory: int = 2048,
        cores: int = 2,
        sockets: int = 1,
        cpu: str = "host",
        ostype: str | None = None,
        net0: str = "virtio,bridge=vmbr0",
        scsihw: str = "virtio-scsi-pci",
        scsi0: str | None = None,
        ide2: str | None = None,
        boot: str | None = None,
        bios: str | None = None,
        description: str | None = None,
    ) -> Any:
        params = VmCreateParams(
            node=node,
            name=name,
            vmid=vmid,
            memory=memory,
            cores=cores,
            sockets=sockets,
            cpu=cpu,
            ostype=ostype,
            net0=net0,
            scsihw=scsihw,
            scsi0=scsi0,
            ide2=ide2,
            boot=boot,
            bios=bios,
            description=description,
        )
        return await sec.execute_tool(
            "create_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.create_vm,
            params=params,
        )

    @mcp.tool(
        name="clone_vm",
        description="Clone an existing virtual machine or template.",
    )
    async def clone_vm(
        node: str,
        vmid: int,
        newid: int,
        name: str | None = None,
        target: str | None = None,
        full: bool = True,
        storage: str | None = None,
    ) -> Any:
        params = VmCloneParams(
            node=node,
            vmid=vmid,
            newid=newid,
            name=name,
            target=target,
            full=full,
            storage=storage,
        )
        return await sec.execute_tool(
            "clone_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.clone_vm,
            params=params,
        )

    @mcp.tool(
        name="migrate_vm",
        description="Migrate a virtual machine to another node in the cluster.",
    )
    async def migrate_vm(
        node: str,
        vmid: int,
        target: str,
        online: bool = True,
        with_local_disks: bool = False,
        storage: str | None = None,
    ) -> Any:
        params = VmMigrateParams(
            node=node,
            vmid=vmid,
            target=target,
            online=online,
            with_local_disks=with_local_disks,
            storage=storage,
        )
        return await sec.execute_tool(
            "migrate_vm",
            PermissionLevel.ADMIN,
            OperationType.WRITE,
            vm_service.migrate_vm,
            params=params,
        )

    @mcp.tool(
        name="delete_vm",
        description="Delete a QEMU virtual machine and purge resources. DESTRUCTIVE: Requires confirm=True.",
    )
    async def delete_vm(
        node: str, vmid: int, purge: bool = True, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "delete_vm",
            PermissionLevel.ADMIN,
            OperationType.DESTRUCTIVE,
            vm_service.delete_vm,
            node=node,
            vmid=vmid,
            purge=purge,
            confirm=confirm,
        )

    @mcp.tool(
        name="start_vm",
        description="Start a stopped QEMU virtual machine.",
    )
    async def start_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "start_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.start_vm,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="stop_vm",
        description="Forcefully stop (power off) a QEMU virtual machine. DESTRUCTIVE: Requires confirm=True.",
    )
    async def stop_vm(node: str, vmid: int, confirm: bool = False) -> Any:
        return await sec.execute_tool(
            "stop_vm",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            vm_service.stop_vm,
            node=node,
            vmid=vmid,
            confirm=confirm,
        )

    @mcp.tool(
        name="shutdown_vm",
        description="Gracefully shutdown a QEMU virtual machine via ACPI signal.",
    )
    async def shutdown_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "shutdown_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.shutdown_vm,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="reboot_vm",
        description="Reboot a running QEMU virtual machine.",
    )
    async def reboot_vm(node: str, vmid: int, confirm: bool = False) -> Any:
        return await sec.execute_tool(
            "reboot_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.reboot_vm,
            node=node,
            vmid=vmid,
            confirm=confirm,
        )

    @mcp.tool(
        name="pause_vm",
        description="Pause execution of a running QEMU virtual machine.",
    )
    async def pause_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "pause_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.pause_vm,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="resume_vm",
        description="Resume execution of a paused QEMU virtual machine.",
    )
    async def resume_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "resume_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.resume_vm,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="suspend_vm",
        description="Suspend virtual machine state to disk.",
    )
    async def suspend_vm(node: str, vmid: int, todisk: bool = True) -> Any:
        return await sec.execute_tool(
            "suspend_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.suspend_vm,
            node=node,
            vmid=vmid,
            todisk=todisk,
        )

    @mcp.tool(
        name="template_vm",
        description="Convert a QEMU virtual machine to a reusable template.",
    )
    async def template_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "template_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.template_vm,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="update_cpu_vm",
        description="Update CPU core and socket allocation of a virtual machine.",
    )
    async def update_cpu_vm(
        node: str,
        vmid: int,
        cores: int,
        sockets: int = 1,
        cpu: str = "host",
        numa: bool | None = None,
        vcpus: int | None = None,
    ) -> Any:
        params = VmCpuConfig(
            node=node,
            vmid=vmid,
            cores=cores,
            sockets=sockets,
            cpu=cpu,
            numa=numa,
            vcpus=vcpus,
        )
        return await sec.execute_tool(
            "update_cpu_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.update_cpu,
            params=params,
        )

    @mcp.tool(
        name="update_memory_vm",
        description="Update RAM memory size and ballooning configuration of a VM.",
    )
    async def update_memory_vm(
        node: str,
        vmid: int,
        memory: int,
        ballooning: bool | None = None,
        hugepages: str | None = None,
    ) -> Any:
        params = VmMemoryConfig(
            node=node,
            vmid=vmid,
            memory=memory,
            ballooning=ballooning,
            hugepages=hugepages,
        )
        return await sec.execute_tool(
            "update_memory_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.update_memory,
            params=params,
        )

    @mcp.tool(
        name="resize_vm_disk",
        description="Extend the capacity of a virtual machine disk.",
    )
    async def resize_vm_disk(node: str, vmid: int, disk: str, size: str) -> Any:
        params = VmResizeParams(node=node, vmid=vmid, disk=disk, size=size)
        return await sec.execute_tool(
            "resize_vm_disk",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.resize_disk,
            params=params,
        )

    @mcp.tool(
        name="add_vm_disk",
        description="Attach a new virtual disk volume to a VM.",
    )
    async def add_vm_disk(
        node: str,
        vmid: int,
        storage: str,
        size: str,
        disk_type: str = "scsi",
        cache: str | None = None,
        discard: bool | None = None,
        iothread: bool | None = None,
        ssd: bool | None = None,
        backup: bool | None = None,
    ) -> Any:
        params = VmDiskConfig(
            node=node,
            vmid=vmid,
            storage=storage,
            size=size,
            type=disk_type,
            cache=cache,
            discard=discard,
            iothread=iothread,
            ssd=ssd,
            backup=backup,
        )
        return await sec.execute_tool(
            "add_vm_disk",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.add_disk,
            params=params,
        )

    @mcp.tool(
        name="move_vm_disk",
        description="Move a virtual machine disk to a different storage pool.",
    )
    async def move_vm_disk(
        node: str, vmid: int, disk: str, storage: str, delete: bool = True
    ) -> Any:
        params = VmMoveDiskParams(
            node=node, vmid=vmid, disk=disk, storage=storage, delete=delete
        )
        return await sec.execute_tool(
            "move_vm_disk",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.move_disk,
            params=params,
        )

    @mcp.tool(
        name="get_cloudinit_config_vm",
        description="Fetch Cloud-Init configuration settings of a virtual machine.",
    )
    async def get_cloudinit_config_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "get_cloudinit_config_vm",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            vm_service.get_cloudinit_config,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="configure_cloudinit_vm",
        description="Configure Cloud-Init settings for automated OS setup.",
    )
    async def configure_cloudinit_vm(
        node: str,
        vmid: int,
        ciuser: str | None = None,
        cipassword: str | None = None,
        sshkeys: str | None = None,
        ipconfig0: str | None = None,
        ipconfig1: str | None = None,
        nameserver: str | None = None,
        searchdomain: str | None = None,
        cicustom: str | None = None,
        ciupgrade: bool | None = None,
        citype: str | None = None,
    ) -> Any:
        params = VmCloudInitConfig(
            node=node,
            vmid=vmid,
            ciuser=ciuser,
            cipassword=cipassword,
            sshkeys=sshkeys,
            ipconfig0=ipconfig0,
            ipconfig1=ipconfig1,
            nameserver=nameserver,
            searchdomain=searchdomain,
            cicustom=cicustom,
            ciupgrade=ciupgrade,
            citype=citype,
        )
        return await sec.execute_tool(
            "configure_cloudinit_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.configure_cloudinit,
            params=params,
        )

    @mcp.tool(
        name="regenerate_cloudinit_vm",
        description="Regenerate the Cloud-Init drive image for a VM.",
    )
    async def regenerate_cloudinit_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "regenerate_cloudinit_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.regenerate_cloudinit,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="list_snapshots_vm",
        description="List all snapshots for a specified virtual machine.",
    )
    async def list_snapshots_vm(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "list_snapshots_vm",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            vm_service.list_snapshots,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="create_snapshot_vm",
        description="Create a snapshot of a virtual machine.",
    )
    async def create_snapshot_vm(
        node: str,
        vmid: int,
        snapname: str,
        description: str | None = None,
        vmstate: bool = False,
    ) -> Any:
        params = VmSnapshotParams(
            node=node,
            vmid=vmid,
            snapname=snapname,
            description=description,
            vmstate=vmstate,
        )
        return await sec.execute_tool(
            "create_snapshot_vm",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            vm_service.create_snapshot,
            params=params,
        )

    @mcp.tool(
        name="rollback_snapshot_vm",
        description="Rollback virtual machine state to a snapshot. DESTRUCTIVE: Requires confirm=True.",
    )
    async def rollback_snapshot_vm(
        node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "rollback_snapshot_vm",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            vm_service.rollback_snapshot,
            node=node,
            vmid=vmid,
            snapname=snapname,
            confirm=confirm,
        )

    @mcp.tool(
        name="delete_snapshot_vm",
        description="Delete a virtual machine snapshot. DESTRUCTIVE: Requires confirm=True.",
    )
    async def delete_snapshot_vm(
        node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "delete_snapshot_vm",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            vm_service.delete_snapshot,
            node=node,
            vmid=vmid,
            snapname=snapname,
            confirm=confirm,
        )
