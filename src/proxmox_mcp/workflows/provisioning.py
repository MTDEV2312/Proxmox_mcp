"""VM and LXC provisioning workflow orchestrator with step tracing and rollback."""

from __future__ import annotations

import time
from uuid import uuid4

from loguru import logger

from proxmox_mcp.models.lxc import (
    LxcCloneParams,
    LxcCreateParams,
    LxcResizeParams,
)
from proxmox_mcp.models.vm import (
    VmCloneParams,
    VmCreateParams,
    VmResizeParams,
)
from proxmox_mcp.models.workflows import (
    ProvisioningParams,
    StepResult,
    StepStatus,
    WorkflowResult,
)
from proxmox_mcp.services.lxc_service import LxcService
from proxmox_mcp.services.vm_service import VmService


async def execute_provisioning_workflow(
    params: ProvisioningParams,
    vm_service: VmService | None = None,
    lxc_service: LxcService | None = None,
) -> WorkflowResult:
    """Execute multi-step VM or container provisioning with automated cleanup rollback."""
    start_total = time.perf_counter()
    vms = vm_service or VmService()
    lxcs = lxc_service or LxcService()

    run_id = uuid4().hex[:8]
    workflow_id = f"prov-{params.resource_type}-{params.name}-{run_id}"

    steps: list[StepResult] = []
    rollback_executed = False
    created_vmid: int | None = None

    # Step 1: Validation
    step_start = time.perf_counter()
    validation_step = StepResult(step_name="validate_params", status=StepStatus.RUNNING)
    try:
        if not params.node or not params.name:
            raise ValueError("Node name and target hostname must be provided")

        if params.vmid is not None and params.vmid < 1:
            raise ValueError("Invalid VMID specified")

        validation_duration = time.perf_counter() - step_start
        validation_step.status = StepStatus.SUCCESS
        validation_step.duration_seconds = validation_duration
        validation_step.details = {
            "node": params.node,
            "name": params.name,
            "resource_type": params.resource_type,
            "template_id": params.template_id,
        }
        steps.append(validation_step)
    except Exception as err:
        validation_duration = time.perf_counter() - step_start
        validation_step.status = StepStatus.FAILED
        validation_step.duration_seconds = validation_duration
        validation_step.error = str(err)
        steps.append(validation_step)
        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.FAILED,
            steps=steps,
            rollback_executed=False,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"error": f"Validation failed: {err}"},
        )

    # Step 2: Create / Clone Resource
    step_start = time.perf_counter()
    creation_step = StepResult(step_name="create_resource", status=StepStatus.RUNNING)
    try:
        if params.resource_type == "vm":
            if params.template_id:
                # Clone VM template
                if not params.vmid:
                    raise ValueError("Target VMID required when cloning template")
                clone_p = VmCloneParams(
                    node=params.node,
                    vmid=params.template_id,
                    newid=params.vmid,
                    name=params.name,
                    storage=params.storage,
                )
                res = await vms.clone_vm(clone_p)
                created_vmid = params.vmid
                creation_step.details = {"action": "clone_vm", "vmid": created_vmid, "result": res.message}
            else:
                # Create clean VM
                create_p = VmCreateParams(
                    node=params.node,
                    name=params.name,
                    vmid=params.vmid,
                    memory=params.memory,
                    cores=params.cores,
                    sockets=params.sockets,
                    net0=params.net0 or "virtio,bridge=vmbr0",
                    ostype=params.ostype,
                )
                res = await vms.create_vm(create_p)
                created_vmid = params.vmid or (res.data.get("vmid") if res.data else None)
                creation_step.details = {"action": "create_vm", "vmid": created_vmid, "result": res.message}
        # LXC Container creation
        elif params.template_id:
            if not params.vmid:
                raise ValueError("Target VMID required when cloning LXC container")
            lxc_clone_p = LxcCloneParams(
                node=params.node,
                vmid=params.template_id,
                newid=params.vmid,
                hostname=params.name,
                storage=params.storage,
            )
            res = await lxcs.clone_container(lxc_clone_p)
            created_vmid = params.vmid
            creation_step.details = {"action": "clone_lxc", "vmid": created_vmid, "result": res.message}
        else:
            if not params.vmid:
                raise ValueError("Target VMID required for LXC creation")
            lxc_create_p = LxcCreateParams(
                node=params.node,
                vmid=params.vmid,
                ostemplate=params.ostype or "local:vztmpl/debian-12-standard_12.2-1_amd64.tar.zst",
                hostname=params.name,
                memory=params.memory,
                cores=params.cores,
                storage=params.storage or "local-lvm",
            )
            res = await lxcs.create_container(lxc_create_p)
            created_vmid = params.vmid
            creation_step.details = {"action": "create_lxc", "vmid": created_vmid, "result": res.message}

        if not res.success:
            raise RuntimeError(res.message)

        creation_step.status = StepStatus.SUCCESS
        creation_step.duration_seconds = time.perf_counter() - step_start
        steps.append(creation_step)
    except Exception as err:
        creation_step.status = StepStatus.FAILED
        creation_step.duration_seconds = time.perf_counter() - step_start
        creation_step.error = str(err)
        steps.append(creation_step)

        # Attempt cleanup if partial creation assigned VMID
        if created_vmid:
            logger.warning(f"Creation failed for {params.resource_type} ID {created_vmid}. Initiating rollback...")
            rollback_executed = await _rollback_provisioning(
                params.node, created_vmid, params.resource_type, vms, lxcs
            )

        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.FAILED,
            steps=steps,
            rollback_executed=rollback_executed,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"error": f"Creation step failed: {err}"},
        )

    # Step 3: Configure Resource
    step_start = time.perf_counter()
    config_step = StepResult(step_name="configure_resource", status=StepStatus.RUNNING)
    try:
        # Post-creation config updates (disk resize / specs if specified)
        if params.disk_size and created_vmid:
            size_str = params.disk_size if params.disk_size.startswith(("+", "-")) else f"+{params.disk_size}"
            if params.resource_type == "vm":
                await vms.resize_disk(
                    VmResizeParams(
                        node=params.node,
                        vmid=created_vmid,
                        disk="scsi0",
                        size=size_str,
                    )
                )
            else:
                await lxcs.resize_disk(
                    LxcResizeParams(
                        node=params.node,
                        vmid=created_vmid,
                        disk="rootfs",
                        size=size_str,
                    )
                )

        config_step.status = StepStatus.SUCCESS
        config_step.duration_seconds = time.perf_counter() - step_start
        config_step.details = {"configured_vmid": created_vmid, "disk_size": params.disk_size}
        steps.append(config_step)
    except Exception as err:
        config_step.status = StepStatus.FAILED
        config_step.duration_seconds = time.perf_counter() - step_start
        config_step.error = str(err)
        steps.append(config_step)

        # Rollback created resource
        if created_vmid:
            logger.warning(f"Configuration failed for VMID {created_vmid}. Rolling back created resource...")
            rollback_executed = await _rollback_provisioning(
                params.node, created_vmid, params.resource_type, vms, lxcs
            )

        return WorkflowResult(
            workflow_id=workflow_id,
            status=StepStatus.FAILED,
            steps=steps,
            rollback_executed=rollback_executed,
            total_duration_seconds=time.perf_counter() - start_total,
            details={"error": f"Configuration step failed: {err}"},
        )

    # Step 4: Start and Verify
    if params.start_after_create and created_vmid:
        step_start = time.perf_counter()
        start_step = StepResult(step_name="start_and_verify", status=StepStatus.RUNNING)
        try:
            if params.resource_type == "vm":
                start_res = await vms.start_vm(node=params.node, vmid=created_vmid)
            else:
                start_res = await lxcs.start_container(node=params.node, vmid=created_vmid)

            if not start_res.success:
                raise RuntimeError(start_res.message)

            start_step.status = StepStatus.SUCCESS
            start_step.duration_seconds = time.perf_counter() - step_start
            start_step.details = {"vmid": created_vmid, "start_result": start_res.message}
            steps.append(start_step)
        except Exception as err:
            start_step.status = StepStatus.FAILED
            start_step.duration_seconds = time.perf_counter() - step_start
            start_step.error = str(err)
            steps.append(start_step)

            # Rollback created resource
            logger.warning(f"Start step failed for VMID {created_vmid}. Rolling back...")
            rollback_executed = await _rollback_provisioning(
                params.node, created_vmid, params.resource_type, vms, lxcs
            )

            return WorkflowResult(
                workflow_id=workflow_id,
                status=StepStatus.FAILED,
                steps=steps,
                rollback_executed=rollback_executed,
                total_duration_seconds=time.perf_counter() - start_total,
                details={"error": f"Start/Verify step failed: {err}"},
            )

    total_duration = time.perf_counter() - start_total
    return WorkflowResult(
        workflow_id=workflow_id,
        status=StepStatus.SUCCESS,
        steps=steps,
        rollback_executed=False,
        total_duration_seconds=total_duration,
        details={"node": params.node, "vmid": created_vmid, "resource_type": params.resource_type},
    )


async def _rollback_provisioning(
    node: str,
    vmid: int,
    resource_type: str,
    vm_service: VmService,
    lxc_service: LxcService,
) -> bool:
    """Execute cleanup rollback by purging the partially or newly created resource."""
    try:
        if resource_type == "vm":
            await vm_service.delete_vm(node=node, vmid=vmid, purge=True, confirm=True)
        else:
            await lxc_service.delete_container(node=node, vmid=vmid, confirm=True)
        return True
    except Exception as err:
        logger.error(f"Rollback cleanup failed for {resource_type} {vmid} on node {node}: {err}")
        return False

