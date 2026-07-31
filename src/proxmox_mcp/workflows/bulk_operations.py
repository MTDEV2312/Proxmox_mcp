"""Bulk operations workflow orchestrator for batch actions across VMs and containers."""

from __future__ import annotations

import time
from uuid import uuid4

from loguru import logger

from proxmox_mcp.models.workflows import (
    BulkOpParams,
    StepResult,
    StepStatus,
    WorkflowResult,
)
from proxmox_mcp.services.cluster_service import ClusterService
from proxmox_mcp.services.lxc_service import LxcService
from proxmox_mcp.services.vm_service import VmService


async def execute_bulk_operation(
    params: BulkOpParams,
    vm_service: VmService | None = None,
    lxc_service: LxcService | None = None,
    cluster_service: ClusterService | None = None,
) -> WorkflowResult:
    """Execute batch lifecycle operations across matching VMs or LXCs with step-level error isolation."""
    start_total = time.perf_counter()
    vms = vm_service or VmService()
    lxcs = lxc_service or LxcService()
    cluster = cluster_service or ClusterService()

    run_id = uuid4().hex[:8]
    workflow_id = f"bulk-{params.action}-{run_id}"

    # Destructive check
    if params.action == "stop" and not params.confirm:
        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.FAILED,
            steps=[],
            rollback_executed=False,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"error": f"Action '{params.action}' is destructive and requires confirm=True"},
        )

    steps: list[StepResult] = []

    # Target resource resolution
    targets: list[tuple[str, str, int]] = []  # (resource_type, node, vmid)

    if params.vmids:
        # Explicit VMIDs provided
        node_name = params.node or "pve"
        res_type = "lxc" if params.resource_type == "lxc" else "vm"
        targets.extend((res_type, node_name, vmid) for vmid in params.vmids)
    else:
        # Query cluster resources
        try:
            raw_resources = await cluster.get_cluster_resources()
            for res in raw_resources:
                if res.vmid is None or not res.node:
                    continue

                target_type = "vm" if res.type == "qemu" else ("lxc" if res.type == "lxc" else None)
                if not target_type:
                    continue

                if params.resource_type not in ("all", target_type):
                    continue

                if params.node and res.node != params.node:
                    continue

                # If tag filter specified (check resource name or tag match if available)
                if params.tags:
                    name = res.name or ""
                    # simple tag or substring match
                    if not any(tag.lower() in name.lower() for tag in params.tags):
                        continue

                targets.append((target_type, res.node, res.vmid))
        except Exception as err:
            logger.error(f"Failed to query cluster resources for bulk operation: {err}")
            return WorkflowResult(
                workflow_id=workflow_id,
                status=StepStatus.FAILED,
                steps=[],
                rollback_executed=False,
                total_duration_seconds=time.perf_counter() - start_total,
                details={"error": f"Failed to discover target resources: {err}"},
            )

    if not targets:
        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.SUCCESS,
            steps=[],
            rollback_executed=False,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"message": "No matching resources found for bulk operation", "targets_count": 0},
        )

    # Process each target resource with per-item step isolation
    failed_count = 0
    success_count = 0

    for res_type, node, vmid in targets:
        step_name = f"{params.action}_{res_type}_{vmid}"
        step_start = time.perf_counter()
        step = StepResult(step_name=step_name, status=StepStatus.RUNNING)

        try:
            res_msg = ""
            if res_type == "vm":
                if params.action == "start":
                    op = await vms.start_vm(node=node, vmid=vmid)
                elif params.action == "stop":
                    op = await vms.stop_vm(node=node, vmid=vmid, confirm=params.confirm)
                elif params.action == "shutdown":
                    op = await vms.shutdown_vm(node=node, vmid=vmid)
                elif params.action == "pause":
                    op = await vms.pause_vm(node=node, vmid=vmid)
                elif params.action == "resume":
                    op = await vms.resume_vm(node=node, vmid=vmid)
                else:
                    raise ValueError(f"Unsupported action: {params.action}")
                if not op.success:
                    raise RuntimeError(op.message)
                res_msg = op.message
            else:
                if params.action == "start":
                    op = await lxcs.start_container(node=node, vmid=vmid)
                elif params.action == "stop":
                    op = await lxcs.stop_container(node=node, vmid=vmid, confirm=params.confirm)
                elif params.action == "shutdown":
                    op = await lxcs.shutdown_container(node=node, vmid=vmid)
                elif params.action == "pause":
                    op = await lxcs.stop_container(node=node, vmid=vmid, confirm=True)
                elif params.action == "resume":
                    op = await lxcs.start_container(node=node, vmid=vmid)
                else:
                    raise ValueError(f"Unsupported action: {params.action}")
                if not op.success:
                    raise RuntimeError(op.message)
                res_msg = op.message

            step.status = StepStatus.SUCCESS
            step.duration_seconds = time.perf_counter() - step_start
            step.details = {"node": node, "vmid": vmid, "resource_type": res_type, "result": res_msg}
            success_count += 1

        except Exception as err:
            step.status = StepStatus.FAILED
            step.duration_seconds = time.perf_counter() - step_start
            step.error = str(err)
            step.details = {"node": node, "vmid": vmid, "resource_type": res_type}
            failed_count += 1
            logger.warning(f"Bulk action '{params.action}' failed for {res_type} {vmid} on node {node}: {err}")

        steps.append(step)

        if step.status == StepStatus.FAILED and params.stop_on_error:
            logger.info(f"Halting bulk operation due to stop_on_error flag after failure on {step_name}")
            break

    overall_status = StepStatus.FAILED if failed_count > 0 and success_count == 0 else (
        StepStatus.FAILED if failed_count > 0 and params.stop_on_error else StepStatus.SUCCESS
    )

    total_duration = time.perf_counter() - start_total
    return WorkflowResult(
        workflow_id=workflow_id,
        status=overall_status,
        steps=steps,
        rollback_executed=False,
        total_duration_seconds=total_duration,
        details={
            "action": params.action,
            "total_targets": len(targets),
            "success_count": success_count,
            "failed_count": failed_count,
        },
    )
