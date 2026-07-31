# Tasks: 2026-07-30-workflows-automation-core

## 1. Workflow Data Models
- [x] 1.1 Create `src/proxmox_mcp/models/workflows.py` defining `StepStatus` enum, `StepResult`, `WorkflowResult`, and parameter schemas (`ProvisioningParams`, `BulkOpParams`, `BackupFlowParams`, `ClusterCheckParams`).
- [x] 1.2 Implement validation for step timing, error detail structures, rollback flags, and filter matching parameters.
- [x] 1.3 Export workflow models in `src/proxmox_mcp/models/__init__.py`.

## 2. Workflow Orchestrators
- [x] 2.1 Create `src/proxmox_mcp/workflows/provisioning.py` for VM/LXC creation flows with multi-step execution tracing and automated cleanup rollback on step failure.
- [x] 2.2 Create `src/proxmox_mcp/workflows/bulk_operations.py` for batch actions (start, stop, shutdown, pause) matching filter criteria with per-resource `StepResult` error isolation.
- [x] 2.3 Create `src/proxmox_mcp/workflows/backup_flow.py` for multi-step storage pre-checks, pre-backup snapshot creation, and `vzdump` task execution.
- [x] 2.4 Create `src/proxmox_mcp/workflows/cluster_check.py` aggregating node status, quorum state, storage space, and service health checks.
- [x] 2.5 Export orchestrator functions in `src/proxmox_mcp/workflows/__init__.py`.

## 3. FastMCP Domain Integration
- [x] 3.1 Create `src/proxmox_mcp/domains/workflows/tools.py` exposing tools for provisioning, bulk operations, backup flows, and cluster checks returning `WorkflowResult`.
- [x] 3.2 Create `src/proxmox_mcp/domains/workflows/prompts.py` for interactive workflow selection and guided provisioning parameters.
- [x] 3.3 Export workflow tools and prompts in `src/proxmox_mcp/domains/workflows/__init__.py`.

## 4. Server Registration
- [x] 4.1 Update `src/proxmox_mcp/main.py` to register workflow tools and prompts during server startup.

## 5. Unit Testing & Verification
- [x] 5.1 Create `tests/unit/test_workflow_models.py` verifying model validation, status transitions, and serialization.
- [x] 5.2 Create `tests/unit/test_workflows.py` with `respx` mocked endpoints testing provisioning rollback, bulk action error isolation, backup flows, and cluster checks.
- [x] 5.3 Run verification suite: `ruff check .`, `mypy src`, and `pytest`.

## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- Automated rollback reliability in `provisioning.py` when intermediate steps fail.
- Exception handling in `bulk_operations.py` ensuring single resource failures do not halt batch execution.
- FastMCP tool schema formatting and step duration tracing in `WorkflowResult`.
Estimated Review Effort: 35-45 minutes
