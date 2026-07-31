# Proposal: Phase 5 Workflows Automation Core

## Intent
Implement Phase 5 Workflows Automation Core including `WorkflowResult` and `StepResult` models (`models/workflows.py`), workflow orchestrators in `src/proxmox_mcp/workflows/` (`provisioning.py`, `bulk_operations.py`, `backup_flow.py`, `cluster_check.py`), FastMCP workflow tools and prompts in `src/proxmox_mcp/domains/workflows/`, server registration in `main.py`, and unit test suite as specified in `docs/09-workflows.md` and `docs/11-roadmap.md`.

## Scope

### In Scope
- **Workflow Models**: `WorkflowResult`, `StepResult`, and execution parameter schemas in `src/proxmox_mcp/models/workflows.py`.
- **Workflow Orchestrators**: Multi-step workflow logic in `src/proxmox_mcp/workflows/`:
  - `provisioning.py`: Full VM and container provisioning flows with step tracking and rollback.
  - `bulk_operations.py`: Batch VM/LXC actions (start, stop, shutdown, pause) with filter matching and step-level error handling.
  - `backup_flow.py`: Pre-check storage, create snapshot, and execute vzdump backup workflows.
  - `cluster_check.py`: Multi-domain cluster readiness and health check workflow.
- **FastMCP Integration**: Expose workflow execution tools and interactive prompts in `src/proxmox_mcp/domains/workflows/` (`tools.py`, `prompts.py`).
- **Server Registration**: Register workflow tools and prompts within FastMCP app in `src/proxmox_mcp/main.py`.
- **Testing**: Unit tests in `tests/unit/test_workflow_models.py` and `tests/unit/test_workflows.py` verifying successful steps, error recovery, and rollback mechanisms.

### Out of Scope
- Live Proxmox Backup Server (PBS) integration (Phase 6).
- Live VNC/Spice console stream connections (Phase 6).
- Live homelab cluster execution (deferred to E2E phase).

## Capabilities

### New Capabilities
- `workflows-automation-core`: Multi-step automation workflows with structured execution tracing (`StepResult`, `WorkflowResult`), automated rollback capabilities, batch operations, backup flows, and cluster readiness checks.

### Modified Capabilities
- `project-baseline`: FastMCP server registration in `main.py` updated to register workflow tools and prompts.

## Approach
1. **Workflow Models**: Define Pydantic models for step results, workflow results, status enums, and input parameters in `models/workflows.py`.
2. **Workflow Orchestrators**: Implement async workflow functions in `src/proxmox_mcp/workflows/` using domain services (`VmService`, `LxcService`, `ClusterService`, `StorageService`).
3. **FastMCP Domain Integration**: Build `src/proxmox_mcp/domains/workflows/` containing FastMCP tools and prompts to trigger workflows.
4. **Server Integration**: Register domain tools and prompts in `src/proxmox_mcp/main.py`.
5. **Unit Testing**: Add unit test coverage for models, success paths, step failures, and rollback behavior with `respx` mocked Proxmox endpoints.

## Affected Areas
- `src/proxmox_mcp/models/workflows.py`
- `src/proxmox_mcp/workflows/__init__.py`
- `src/proxmox_mcp/workflows/provisioning.py`
- `src/proxmox_mcp/workflows/bulk_operations.py`
- `src/proxmox_mcp/workflows/backup_flow.py`
- `src/proxmox_mcp/workflows/cluster_check.py`
- `src/proxmox_mcp/domains/workflows/__init__.py`
- `src/proxmox_mcp/domains/workflows/tools.py`
- `src/proxmox_mcp/domains/workflows/prompts.py`
- `src/proxmox_mcp/main.py`
- `tests/unit/test_workflow_models.py`
- `tests/unit/test_workflows.py`

## Risks
- **Partial State on Failures**: Workflow steps might fail mid-execution leaving resources partially created. *Mitigation*: Track rollbackable steps in `WorkflowResult` and execute structured rollback functions on failure.
- **Long Execution Timeouts**: Batch or provisioning workflows may take time. *Mitigation*: Provide per-step timing and status tracing within `StepResult`.

## Rollback Plan
Revert added files in `src/proxmox_mcp/models/workflows.py`, `src/proxmox_mcp/workflows/`, and `src/proxmox_mcp/domains/workflows/`, remove workflow tool/prompt registration in `main.py`, and delete test files.

## Dependencies
- `pydantic` v2, `httpx`, `fastmcp`, `respx`, `pytest`, `pytest-asyncio`

## Success Criteria
- `WorkflowResult` accurately records step status (`success`, `failed`, `rolled_back`) and duration.
- Workflows properly handle provisioning, bulk operations, backups, and cluster checks with unit tests passing.
- `ruff check .`, `mypy src`, and `pytest` execute cleanly without errors.
