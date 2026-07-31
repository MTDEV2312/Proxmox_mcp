"""Backup flow workflow orchestrator with storage pre-checks, snapshotting, and vzdump execution."""

from __future__ import annotations

import asyncio
import time
from uuid import uuid4

from loguru import logger

from proxmox_mcp.models.lxc import LxcSnapshotParams
from proxmox_mcp.models.vm import VmSnapshotParams
from proxmox_mcp.models.workflows import (
    BackupFlowParams,
    StepResult,
    StepStatus,
    WorkflowResult,
)
from proxmox_mcp.services.lxc_service import LxcService
from proxmox_mcp.services.storage_service import StorageService
from proxmox_mcp.services.task_service import TaskService
from proxmox_mcp.services.vm_service import VmService


async def execute_backup_flow(
    params: BackupFlowParams,
    storage_service: StorageService | None = None,
    vm_service: VmService | None = None,
    lxc_service: LxcService | None = None,
    task_service: TaskService | None = None,
) -> WorkflowResult:
    """Execute multi-step backup workflow: storage pre-check, pre-backup snapshot, vzdump, and cleanup."""
    start_total = time.perf_counter()
    storage_s = storage_service or StorageService()
    vms = vm_service or VmService()
    lxcs = lxc_service or LxcService()
    task_s = task_service or TaskService(client=storage_s.client)

    run_id = uuid4().hex[:8]
    workflow_id = f"backup-{params.resource_type}-{params.vmid}-{run_id}"
    snap_name = f"pre-backup-{run_id}"

    steps: list[StepResult] = []
    pre_snapshot_created = False

    # Step 1: Storage Pre-check
    step_start = time.perf_counter()
    storage_step = StepResult(step_name="storage_precheck", status=StepStatus.RUNNING)
    try:
        st_info = await storage_s.get_storage_status(node=params.node, storage=params.storage)
        if hasattr(st_info, "status") and st_info.status and st_info.status.lower() != "active":
            raise ValueError(f"Storage pool '{params.storage}' is inactive or unavailable (status={st_info.status})")

        storage_step.status = StepStatus.SUCCESS
        storage_step.duration_seconds = time.perf_counter() - step_start
        storage_step.details = {"storage": params.storage, "status": getattr(st_info, "status", "active")}
        steps.append(storage_step)
    except Exception as err:
        storage_step.status = StepStatus.FAILED
        storage_step.duration_seconds = time.perf_counter() - step_start
        storage_step.error = str(err)
        steps.append(storage_step)

        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.FAILED,
            steps=steps,
            rollback_executed=False,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"error": f"Storage precheck failed: {err}"},
        )

    # Step 2: Pre-backup Snapshot Creation
    if params.create_pre_snapshot:
        step_start = time.perf_counter()
        snap_step = StepResult(step_name="create_pre_snapshot", status=StepStatus.RUNNING)
        try:
            if params.resource_type == "vm":
                snap_p = VmSnapshotParams(
                    node=params.node,
                    vmid=params.vmid,
                    snapname=snap_name,
                    description="Automated workflow pre-backup snapshot",
                )
                res = await vms.create_snapshot(snap_p)
            else:
                lxc_snap_p = LxcSnapshotParams(
                    node=params.node,
                    vmid=params.vmid,
                    snapname=snap_name,
                    description="Automated workflow pre-backup snapshot",
                )
                res = await lxcs.create_snapshot(lxc_snap_p)

            if not res.success:
                raise RuntimeError(res.message)

            pre_snapshot_created = True
            snap_step.status = StepStatus.SUCCESS
            snap_step.duration_seconds = time.perf_counter() - step_start
            snap_step.details = {"snapname": snap_name, "result": res.message}
            steps.append(snap_step)
        except Exception as err:
            snap_step.status = StepStatus.FAILED
            snap_step.duration_seconds = time.perf_counter() - step_start
            snap_step.error = str(err)
            steps.append(snap_step)

            return WorkflowResult(
                workflow_id=workflow_id,
                status=StepStatus.FAILED,
                steps=steps,
                rollback_executed=False,
                total_duration_seconds=time.perf_counter() - start_total,
                details={"error": f"Pre-backup snapshot failed: {err}"},
            )

    # Step 3: Vzdump Backup Execution
    step_start = time.perf_counter()
    vzdump_step = StepResult(step_name="execute_vzdump", status=StepStatus.RUNNING)
    try:
        # Call vzdump endpoint via StorageService public API
        vzdump_res = await storage_s.create_backup(
            node=params.node,
            vmid=params.vmid,
            storage=params.storage,
            mode=params.mode,
            compress=params.compress,
        )

        upid = vzdump_res if isinstance(vzdump_res, str) else (
            vzdump_res.get("upid") if isinstance(vzdump_res, dict) else None
        )

        if upid:
            for _ in range(30):
                t_info = await task_s.get_task_status(node=params.node, upid=upid)
                if t_info.status == "stopped":
                    if t_info.exitstatus and t_info.exitstatus != "OK":
                        raise RuntimeError(f"Backup task failed with exit status: {t_info.exitstatus}")
                    break
                await asyncio.sleep(0.1)

        vzdump_step.status = StepStatus.SUCCESS
        vzdump_step.duration_seconds = time.perf_counter() - step_start
        vzdump_step.details = {"upid": upid, "storage": params.storage, "mode": params.mode}
        steps.append(vzdump_step)
    except Exception as err:
        vzdump_step.status = StepStatus.FAILED
        vzdump_step.duration_seconds = time.perf_counter() - step_start
        vzdump_step.error = str(err)
        steps.append(vzdump_step)

        # Clean up pre-snapshot if created
        rollback_executed = False
        if pre_snapshot_created and params.remove_pre_snapshot:
            rollback_executed = await _cleanup_snapshot(params.node, params.vmid, params.resource_type, snap_name, vms, lxcs)

        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.FAILED,
            steps=steps,
            rollback_executed=rollback_executed,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"error": f"Vzdump backup execution failed: {err}"},
        )

    # Step 4: Post-backup Cleanup
    if pre_snapshot_created and params.remove_pre_snapshot:
        step_start = time.perf_counter()
        cleanup_step = StepResult(step_name="post_backup_cleanup", status=StepStatus.RUNNING)
        try:
            cleaned = await _cleanup_snapshot(params.node, params.vmid, params.resource_type, snap_name, vms, lxcs)
            if not cleaned:
                raise RuntimeError("Snapshot cleanup failed")

            cleanup_step.status = StepStatus.SUCCESS
            cleanup_step.duration_seconds = time.perf_counter() - step_start
            cleanup_step.details = {"removed_snapshot": snap_name}
            steps.append(cleanup_step)
        except Exception as err:
            cleanup_step.status = StepStatus.FAILED
            cleanup_step.duration_seconds = time.perf_counter() - step_start
            cleanup_step.error = str(err)
            steps.append(cleanup_step)
            logger.warning(f"Post-backup snapshot cleanup failed for {snap_name}: {err}")

    total_duration = time.perf_counter() - start_total
    return WorkflowResult(
        workflow_id=workflow_id,
        status=StepStatus.SUCCESS,
        steps=steps,
        rollback_executed=False,
        total_duration_seconds=total_duration,
        details={"node": params.node, "vmid": params.vmid, "storage": params.storage},
    )


async def _cleanup_snapshot(
    node: str,
    vmid: int,
    resource_type: str,
    snap_name: str,
    vm_service: VmService,
    lxc_service: LxcService,
) -> bool:
    """Delete pre-backup snapshot."""
    try:
        if resource_type == "vm":
            res = await vm_service.delete_snapshot(node=node, vmid=vmid, snapname=snap_name, confirm=True)
        else:
            res = await lxc_service.delete_snapshot(node=node, vmid=vmid, snapname=snap_name, confirm=True)
        return res.success
    except Exception as err:
        logger.error(f"Error removing snapshot {snap_name}: {err}")
        return False
