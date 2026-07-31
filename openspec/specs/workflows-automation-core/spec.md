# workflows-automation-core Specification

## Intent
Define specifications for the `workflows-automation-core` capability, providing structured multi-step automation workflows, step execution tracking, automated rollback handling, batch operations, backup routines, cluster readiness checks, and FastMCP integration.

## Requirements

### Requirement 1: Workflow Data Models
The data model layer MUST define Pydantic models for step results, workflow execution state, and input parameters in `src/proxmox_mcp/models/workflows.py`.
- `StepResult` MUST track `step_name`, `status` (`pending`, `running`, `success`, `failed`, `rolled_back`), `duration_seconds`, `error`, and context `details`.
- `WorkflowResult` MUST record `workflow_id`, overall `status`, ordered list of `StepResult` instances, and `rollback_executed` flag.
- Input parameter models MUST validate parameters for provisioning, bulk operations, backups, and cluster checks.

### Requirement 2: Provisioning Workflow Orchestration
The provisioning orchestrator in `src/proxmox_mcp/workflows/provisioning.py` MUST execute multi-step VM or container creation routines with automated rollback capability.
- Provisioning MUST trace each step (`clone`/`create`, `configure`, `start`, `verify`) in `WorkflowResult`.
- If any provisioning step fails, the orchestrator MUST execute reverse rollback steps for successfully completed steps and set `rollback_executed=True`.

### Requirement 3: Bulk Operations Workflow Orchestration
The bulk operations orchestrator in `src/proxmox_mcp/workflows/bulk_operations.py` MUST execute batch actions (start, stop, shutdown, pause) across VMs or LXC containers matching filter criteria.
- The orchestrator MUST process items iteratively and record individual `StepResult` per resource.
- Failure of a single resource operation MUST NOT halt remaining operations unless explicitly configured.

### Requirement 4: Backup Flow Workflow Orchestration
The backup flow orchestrator in `src/proxmox_mcp/workflows/backup_flow.py` MUST execute multi-step backup procedures.
- The workflow MUST check storage availability before initiating backups.
- The workflow MUST execute pre-backup snapshotting and trigger `vzdump` backup tasks while recording step progress.

### Requirement 5: Cluster Readiness Check Workflow Orchestration
The cluster check orchestrator in `src/proxmox_mcp/workflows/cluster_check.py` MUST aggregate cross-domain health metrics.
- The workflow MUST check cluster node status, quorum state, storage space, and critical service health.
- Overall workflow status MUST evaluate to `success` only if all node and storage readiness checks pass.

### Requirement 6: FastMCP Tools and Prompts Integration
The FastMCP domain layer in `src/proxmox_mcp/domains/workflows/` MUST expose workflow tools and interactive prompts.
- `tools.py` MUST expose tools for provisioning, bulk operations, backup flows, and cluster checks returning `WorkflowResult`.
- `prompts.py` MUST provide workflow selection and interactive provisioning guidance.
- `src/proxmox_mcp/main.py` MUST register workflow tools and prompts during server startup.

## Scenarios

### Scenario 1: Provisioning Workflow Failure with Rollback
- Given a VM provisioning request for node `pve1`
- When step 1 (creation) succeeds but step 2 (network config) fails
- Then the workflow MUST execute cleanup for step 1
- And `WorkflowResult` MUST contain `status="failed"`, `rollback_executed=True`, and failure details in `StepResult`.

### Scenario 2: Bulk Shutdown Execution
- Given a filter targeting VMs matching tag `dev`
- When `execute_bulk_operation` is called with action `shutdown`
- Then the orchestrator MUST attempt shutdown for each matching VM
- And return `WorkflowResult` detailing per-VM `StepResult` status.

### Scenario 3: Cluster Readiness Verification
- Given Proxmox cluster nodes `pve1` and `pve2` in quorum
- When `execute_cluster_check` is invoked
- Then all node and storage checks MUST execute sequentially
- And return `WorkflowResult` with overall `status="success"`.
