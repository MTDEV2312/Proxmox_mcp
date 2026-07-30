"""FastMCP Tools for LXC Containers."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.lxc import (
    LxcCloneParams,
    LxcCreateParams,
    LxcFeaturesConfig,
    LxcMountPointConfig,
    LxcNetworkConfig,
    LxcResizeParams,
    LxcResourcesConfig,
    LxcSnapshotParams,
)
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.services.lxc_service import LxcService


def register_lxc_tools(
    mcp: FastMCP,
    service: LxcService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register LXC domain tools with FastMCP server."""
    lxc_service = service or LxcService()
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="list_containers",
        description="List all LXC containers on a specified node.",
    )
    async def list_containers(node: str) -> Any:
        return await sec.execute_tool(
            "list_containers",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            lxc_service.list_containers,
            node=node,
        )

    @mcp.tool(
        name="get_container_status",
        description="Fetch detailed runtime status of an LXC container.",
    )
    async def get_container_status(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "get_container_status",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            lxc_service.get_container_status,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="get_container_config",
        description="Fetch configuration settings of an LXC container.",
    )
    async def get_container_config(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "get_container_config",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            lxc_service.get_container_config,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="create_container",
        description="Create a new LXC container. Default unprivileged=True.",
    )
    async def create_container(
        node: str,
        ostemplate: str,
        vmid: int | None = None,
        hostname: str | None = None,
        name: str | None = None,
        memory: int = 512,
        swap: int = 512,
        cores: int = 1,
        storage: str = "local-lvm",
        disk_size: str | None = "8G",
        rootfs: str | None = None,
        unprivileged: bool = True,
        net0: str = "name=eth0,bridge=vmbr0,ip=dhcp",
        password: str | None = None,
        ssh_public_keys: str | None = None,
        nameserver: str | None = None,
        searchdomain: str | None = None,
        start: bool = False,
        protection: bool | None = None,
        tags: str | None = None,
        description: str | None = None,
    ) -> Any:
        params = LxcCreateParams(
            node=node,
            vmid=vmid,
            ostemplate=ostemplate,
            hostname=hostname or name,
            name=name or hostname,
            memory=memory,
            swap=swap,
            cores=cores,
            storage=storage,
            disk_size=disk_size,
            rootfs=rootfs,
            unprivileged=unprivileged,
            net0=net0,
            password=password,
            ssh_public_keys=ssh_public_keys,
            nameserver=nameserver,
            searchdomain=searchdomain,
            start=start,
            protection=protection,
            tags=tags,
            description=description,
        )
        return await sec.execute_tool(
            "create_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.create_container,
            params=params,
        )

    @mcp.tool(
        name="clone_container",
        description="Clone an existing LXC container or template.",
    )
    async def clone_container(
        node: str,
        vmid: int,
        newid: int,
        hostname: str | None = None,
        name: str | None = None,
        target: str | None = None,
        full: bool = True,
        storage: str | None = None,
        snapname: str | None = None,
    ) -> Any:
        params = LxcCloneParams(
            node=node,
            vmid=vmid,
            newid=newid,
            hostname=hostname or name,
            name=name or hostname,
            target=target,
            full=full,
            storage=storage,
            snapname=snapname,
        )
        return await sec.execute_tool(
            "clone_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.clone_container,
            params=params,
        )

    @mcp.tool(
        name="template_container",
        description="Convert an LXC container to a reusable template.",
    )
    async def template_container(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "template_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.template_container,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="delete_container",
        description="Delete an LXC container and purge resources. DESTRUCTIVE: Requires confirm=True.",
    )
    async def delete_container(
        node: str,
        vmid: int,
        destroy_unreferenced_disks: bool = True,
        confirm: bool = False,
    ) -> Any:
        return await sec.execute_tool(
            "delete_container",
            PermissionLevel.ADMIN,
            OperationType.DESTRUCTIVE,
            lxc_service.delete_container,
            node=node,
            vmid=vmid,
            destroy_unreferenced_disks=destroy_unreferenced_disks,
            confirm=confirm,
        )

    @mcp.tool(
        name="start_container",
        description="Start a stopped LXC container.",
    )
    async def start_container(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "start_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.start_container,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="stop_container",
        description="Forcefully stop an LXC container. DESTRUCTIVE: Requires confirm=True.",
    )
    async def stop_container(node: str, vmid: int, confirm: bool = False) -> Any:
        return await sec.execute_tool(
            "stop_container",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            lxc_service.stop_container,
            node=node,
            vmid=vmid,
            confirm=confirm,
        )

    @mcp.tool(
        name="shutdown_container",
        description="Gracefully shutdown an LXC container. DESTRUCTIVE: Requires confirm=True.",
    )
    async def shutdown_container(
        node: str, vmid: int, timeout_sec: int | None = None, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "shutdown_container",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            lxc_service.shutdown_container,
            node=node,
            vmid=vmid,
            timeout_sec=timeout_sec,
            confirm=confirm,
        )

    @mcp.tool(
        name="restart_container",
        description="Reboot/restart an LXC container. DESTRUCTIVE: Requires confirm=True.",
    )
    async def restart_container(node: str, vmid: int, confirm: bool = False) -> Any:
        return await sec.execute_tool(
            "restart_container",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            lxc_service.restart_container,
            node=node,
            vmid=vmid,
            confirm=confirm,
        )

    @mcp.tool(
        name="resize_container_disk",
        description="Extend rootfs or disk capacity of an LXC container.",
    )
    async def resize_container_disk(
        node: str, vmid: int, disk: str = "rootfs", size: str = "+5G"
    ) -> Any:
        params = LxcResizeParams(node=node, vmid=vmid, disk=disk, size=size)
        return await sec.execute_tool(
            "resize_container_disk",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.resize_disk,
            params=params,
        )

    @mcp.tool(
        name="update_resources_container",
        description="Update CPU cores, memory, or swap resources of an LXC container.",
    )
    async def update_resources_container(
        node: str,
        vmid: int,
        memory: int | None = None,
        swap: int | None = None,
        cores: int | None = None,
        cpulimit: float | None = None,
        cpuweight: int | None = None,
    ) -> Any:
        params = LxcResourcesConfig(
            node=node,
            vmid=vmid,
            memory=memory,
            swap=swap,
            cores=cores,
            cpulimit=cpulimit,
            cpuweight=cpuweight,
        )
        return await sec.execute_tool(
            "update_resources_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.update_resources,
            params=params,
        )

    @mcp.tool(
        name="configure_features_container",
        description="Configure feature flags (nesting, keyctl, fuse) for an LXC container.",
    )
    async def configure_features_container(
        node: str,
        vmid: int,
        nesting: bool | None = None,
        keyctl: bool | None = None,
        fuse: bool | None = None,
        mknod: bool | None = None,
        mount: str | None = None,
    ) -> Any:
        features = LxcFeaturesConfig(
            nesting=nesting,
            keyctl=keyctl,
            fuse=fuse,
            mknod=mknod,
            mount=mount,
        )
        return await sec.execute_tool(
            "configure_features_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.configure_features,
            node=node,
            vmid=vmid,
            features=features,
        )

    @mcp.tool(
        name="add_bind_mount_container",
        description="Add a mount point or bind mount to an LXC container.",
    )
    async def add_bind_mount_container(
        node: str,
        vmid: int,
        mp: str,
        volume: str | None = None,
        size: str | None = None,
        storage: str | None = None,
        read_only: bool | None = None,
        backup: bool | None = None,
        shared: bool | None = None,
    ) -> Any:
        params = LxcMountPointConfig(
            node=node,
            vmid=vmid,
            mp=mp,
            volume=volume,
            size=size,
            storage=storage,
            read_only=read_only,
            backup=backup,
            shared=shared,
        )
        return await sec.execute_tool(
            "add_bind_mount_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.add_bind_mount,
            params=params,
        )

    @mcp.tool(
        name="remove_bind_mount_container",
        description="Remove a mount point from an LXC container. DESTRUCTIVE: Requires confirm=True.",
    )
    async def remove_bind_mount_container(
        node: str, vmid: int, mp_key: str, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "remove_bind_mount_container",
            PermissionLevel.ADMIN,
            OperationType.DESTRUCTIVE,
            lxc_service.remove_bind_mount,
            node=node,
            vmid=vmid,
            mp_key=mp_key,
            confirm=confirm,
        )

    @mcp.tool(
        name="configure_network_container",
        description="Configure network adapter settings for an LXC container.",
    )
    async def configure_network_container(
        node: str,
        vmid: int,
        net_id: str = "net0",
        name: str = "eth0",
        bridge: str = "vmbr0",
        hwaddr: str | None = None,
        ip: str | None = "dhcp",
        ip6: str | None = None,
        gw: str | None = None,
        gw6: str | None = None,
        tag: int | None = None,
        firewall: bool | None = None,
        rate: float | None = None,
    ) -> Any:
        params = LxcNetworkConfig(
            node=node,
            vmid=vmid,
            net_id=net_id,
            name=name,
            bridge=bridge,
            hwaddr=hwaddr,
            ip=ip,
            ip6=ip6,
            gw=gw,
            gw6=gw6,
            tag=tag,
            firewall=firewall,
            rate=rate,
        )
        return await sec.execute_tool(
            "configure_network_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.configure_network,
            params=params,
        )

    @mcp.tool(
        name="configure_dns_container",
        description="Update DNS nameserver and searchdomain settings for an LXC container.",
    )
    async def configure_dns_container(
        node: str,
        vmid: int,
        nameserver: str | None = None,
        searchdomain: str | None = None,
    ) -> Any:
        return await sec.execute_tool(
            "configure_dns_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.configure_dns,
            node=node,
            vmid=vmid,
            nameserver=nameserver,
            searchdomain=searchdomain,
        )

    @mcp.tool(
        name="list_snapshots_container",
        description="List all snapshots for an LXC container.",
    )
    async def list_snapshots_container(node: str, vmid: int) -> Any:
        return await sec.execute_tool(
            "list_snapshots_container",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            lxc_service.list_snapshots,
            node=node,
            vmid=vmid,
        )

    @mcp.tool(
        name="create_snapshot_container",
        description="Create a snapshot of an LXC container.",
    )
    async def create_snapshot_container(
        node: str,
        vmid: int,
        snapname: str,
        description: str | None = None,
    ) -> Any:
        params = LxcSnapshotParams(
            node=node,
            vmid=vmid,
            snapname=snapname,
            description=description,
        )
        return await sec.execute_tool(
            "create_snapshot_container",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            lxc_service.create_snapshot,
            params=params,
        )

    @mcp.tool(
        name="rollback_snapshot_container",
        description="Rollback LXC container state to a snapshot. DESTRUCTIVE: Requires confirm=True.",
    )
    async def rollback_snapshot_container(
        node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "rollback_snapshot_container",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            lxc_service.rollback_snapshot,
            node=node,
            vmid=vmid,
            snapname=snapname,
            confirm=confirm,
        )

    @mcp.tool(
        name="delete_snapshot_container",
        description="Delete an LXC container snapshot. DESTRUCTIVE: Requires confirm=True.",
    )
    async def delete_snapshot_container(
        node: str, vmid: int, snapname: str, confirm: bool = False
    ) -> Any:
        return await sec.execute_tool(
            "delete_snapshot_container",
            PermissionLevel.OPERATOR,
            OperationType.DESTRUCTIVE,
            lxc_service.delete_snapshot,
            node=node,
            vmid=vmid,
            snapname=snapname,
            confirm=confirm,
        )
