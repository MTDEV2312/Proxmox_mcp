# Tasks: 2026-07-30-vm-domain-core

## 1. Shared & VM Data Models
- [x] 1.1 Implement shared data models in `src/proxmox_mcp/models/shared.py` (`OperationResult`, `NodeReference`, `VmReference`, `PaginationParams`).
- [x] 1.2 Implement VM domain models in `src/proxmox_mcp/models/vm.py` (`VmInfo`, `VmStatus`, `VmConfig`, `VmCreateParams`, `VmCloneParams`, `VmResizeParams`, `VmMoveDiskParams`, `VmSnapshotParams`, `VmSnapshotInfo`).
- [x] 1.3 Update `src/proxmox_mcp/models/__init__.py` to export shared and VM data models.

## 2. ProxmoxClient QEMU API Endpoints
- [x] 2.1 Implement VM lifecycle endpoints in `src/proxmox_mcp/infrastructure/client.py` (`create_vm`, `get_vm_status`, `get_vm_config`, `update_vm_config`, `delete_vm`, `start_vm`, `stop_vm`, `shutdown_vm`, `reboot_vm`, `pause_vm`, `resume_vm`, `suspend_vm`).
- [x] 2.2 Implement VM operation endpoints in `client.py` (`clone_vm`, `migrate_vm`, `template_vm`).
- [x] 2.3 Implement VM disk and snapshot endpoints in `client.py` (`resize_vm_disk`, `move_vm_disk`, `list_vm_snapshots`, `create_vm_snapshot`, `rollback_vm_snapshot`, `delete_vm_snapshot`).

## 3. VmService Domain Logic & Security Gating
- [x] 3.1 Create `src/proxmox_mcp/services/vm_service.py` with `VmService` class wrapping `ProxmoxClient` API methods.
- [x] 3.2 Add parameter validation, audit logging, and permission check decorators to all `VmService` operations.
- [x] 3.3 Enforce explicit confirmation (`confirm=True`) and `ConfirmationRequiredError` guardrails for destructive VM actions (`stop_vm`, `delete_vm`).
- [x] 3.4 Ensure async methods return structured `OperationResult` objects with Proxmox task UPIDs.

## 4. FastMCP Domain Integration & Server Registration
- [x] 4.1 Create `src/proxmox_mcp/domains/vm/tools.py` exposing VM lifecycle, configuration, disk, and snapshot management tools.
- [x] 4.2 Create `src/proxmox_mcp/domains/vm/resources.py` exposing `vm://{node}/{vmid}/status` and `vm://{node}/{vmid}/config` resources.
- [x] 4.3 Create `src/proxmox_mcp/domains/vm/prompts.py` exposing interactive prompt templates for VM provisioning and snapshot workflows.
- [x] 4.4 Update `src/proxmox_mcp/domains/vm/__init__.py` and register VM tools, resources, and prompts in `src/proxmox_mcp/main.py`.

## 5. Unit Testing & Quality Verification
- [x] 5.1 Create `tests/unit/test_vm_models.py` for model instantiation, default values, and Pydantic validation rules.
- [x] 5.2 Create `tests/unit/test_vm_service.py` for business logic, safety checks, confirmation error handling, and `respx` client mocks.
- [x] 5.3 Create `tests/unit/test_vm_tools.py` testing FastMCP tools, resources, and prompt execution.
- [x] 5.4 Execute verification suite: `ruff check .`, `mypy src`, and `pytest`.

## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- Destructive operation safety controls (`confirm=True` enforcement and audit logging).
- Pydantic model validation accuracy and strict type hints across QEMU parameters.
- Mocked Proxmox API response contracts and error propagation in unit tests.
Estimated Review Effort: 35-50 minutes
