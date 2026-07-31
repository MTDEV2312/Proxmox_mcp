"""FastMCP Tools for multi-step workflows and automation routines."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.models.workflows import (
    BackupFlowParams,
    BulkOpParams,
    ClusterCheckParams,
    ProvisioningParams,
)
from proxmox_mcp.workflows.backup_flow import execute_backup_flow
from proxmox_mcp.workflows.bulk_operations import execute_bulk_operation
from proxmox_mcp.workflows.cluster_check import execute_cluster_check
from proxmox_mcp.workflows.provisioning import execute_provisioning_workflow


def register_workflow_tools(
    mcp: FastMCP,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register workflow domain tools with FastMCP server."""
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="run_provisioning_workflow",
        description="Execute multi-step VM or LXC container provisioning with automated step tracing and failure rollback.",
    )
    async def run_provisioning_workflow(
        node: str,
        name: str,
        resource_type: str = "vm",
        vmid: int | None = None,
        template_id: int | None = None,
        memory: int = 2048,
        cores: int = 2,
        sockets: int = 1,
        storage: str | None = None,
        disk_size: str | None = None,
        net0: str | None = "virtio,bridge=vmbr0",
        ostype: str | None = None,
        start_after_create: bool = False,
    ) -> Any:
        params = ProvisioningParams(
            node=node,
            name=name,
            resource_type=resource_type,
            vmid=vmid,
            template_id=template_id,
            memory=memory,
            cores=cores,
            sockets=sockets,
            storage=storage,
            disk_size=disk_size,
            net0=net0,
            ostype=ostype,
            start_after_create=start_after_create,
        )
        return await sec.execute_tool(
            "run_provisioning_workflow",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            execute_provisioning_workflow,
            params=params,
        )

    @mcp.tool(
        name="run_bulk_operation",
        description="Execute batch lifecycle actions (start, stop, shutdown, pause, resume) across VMs or LXC containers matching filters.",
    )
    async def run_bulk_operation(
        action: str,
        resource_type: str = "all",
        node: str | None = None,
        tags: list[str] | None = None,
        vmids: list[int] | None = None,
        stop_on_error: bool = False,
        confirm: bool = False,
    ) -> Any:
        params = BulkOpParams(
            action=action,
            resource_type=resource_type,
            node=node,
            tags=tags or [],
            vmids=vmids or [],
            stop_on_error=stop_on_error,
            confirm=confirm,
        )
        op_type = OperationType.DESTRUCTIVE if action in ("stop",) else OperationType.WRITE
        perm = PermissionLevel.OPERATOR
        return await sec.execute_tool(
            "run_bulk_operation",
            perm,
            op_type,
            execute_bulk_operation,
            params=params,
        )

    @mcp.tool(
        name="run_backup_flow",
        description="Execute multi-step backup workflow: storage pre-checks, pre-backup snapshotting, vzdump execution, and cleanup.",
    )
    async def run_backup_flow(
        node: str,
        vmid: int,
        storage: str,
        resource_type: str = "vm",
        mode: str = "snapshot",
        compress: str = "zstd",
        create_pre_snapshot: bool = True,
        remove_pre_snapshot: bool = True,
    ) -> Any:
        params = BackupFlowParams(
            node=node,
            vmid=vmid,
            storage=storage,
            resource_type=resource_type,
            mode=mode,
            compress=compress,
            create_pre_snapshot=create_pre_snapshot,
            remove_pre_snapshot=remove_pre_snapshot,
        )
        return await sec.execute_tool(
            "run_backup_flow",
            PermissionLevel.OPERATOR,
            OperationType.WRITE,
            execute_backup_flow,
            params=params,
        )

    @mcp.tool(
        name="run_cluster_check",
        description="Aggregate cluster readiness state including node health, quorum state, storage space, and task health.",
    )
    async def run_cluster_check(
        min_free_storage_bytes: int = 10 * 1024 * 1024 * 1024,
        check_quorum: bool = True,
        check_node_health: bool = True,
        check_storage: bool = True,
    ) -> Any:
        params = ClusterCheckParams(
            min_free_storage_bytes=min_free_storage_bytes,
            check_quorum=check_quorum,
            check_node_health=check_node_health,
            check_storage=check_storage,
        )
        return await sec.execute_tool(
            "run_cluster_check",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            execute_cluster_check,
            params=params,
        )
