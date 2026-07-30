# Tasks: 2026-07-30-cloudinit-snapshots-domain

## 1. Cloud-Init Data Models
- [x] 1.1 Create `src/proxmox_mcp/models/cloudinit.py` defining Pydantic models: `CloudInitConfig`, `CloudInitConfigUpdate`, `CloudInitDriveConfig`, and `SSHKeyModel`.
- [x] 1.2 Implement validation for IPv4/IPv6 CIDRs, network gateways, DNS settings, user credentials, and SSH public key formatting.
- [x] 1.3 Update `src/proxmox_mcp/models/__init__.py` to export Cloud-Init models.

## 2. VmService Cloud-Init Extensions
- [x] 2.1 Implement `configure_cloudinit`, `get_cloudinit_config`, and `regenerate_cloudinit_drive` methods in `src/proxmox_mcp/services/vm_service.py`.
- [x] 2.2 Add automatic Cloud-Init drive inspection and binding (e.g., auto-attaching `ide2` as `cloudinit` media if not present).
- [x] 2.3 Ensure setting updates trigger Proxmox VE API ISO regeneration.

## 3. VM & LXC Snapshot Workflows & Safety Controls
- [x] 3.1 Implement snapshot CRUD (`list_snapshots`, `create_snapshot`, `delete_snapshot`) and `rollback_snapshot` in `src/proxmox_mcp/services/vm_service.py`.
- [x] 3.2 Implement snapshot CRUD (`list_snapshots`, `create_snapshot`, `delete_snapshot`) and `rollback_snapshot` in `src/proxmox_mcp/services/lxc_service.py`.
- [x] 3.3 Enforce `confirm=True` parameter gating and `ConfirmationRequiredError` on destructive snapshot operations (`delete_snapshot`, `rollback_snapshot`).
- [x] 3.4 Ensure async deletion and rollback operations return `OperationResult` with tracking task UPIDs.

## 4. FastMCP Integration & Server Registration
- [x] 4.1 Expose Cloud-Init configuration and VM snapshot tools, resources (`vm://{node}/{vmid}/snapshots`), and prompts in `src/proxmox_mcp/domains/vm/`.
- [x] 4.2 Expose LXC snapshot tools, resources (`lxc://{node}/{vmid}/snapshots`), and prompts in `src/proxmox_mcp/domains/lxc/`.
- [x] 4.3 Register all new Cloud-Init and snapshot tools, resources, and prompts in `src/proxmox_mcp/main.py`.

## 5. Unit Testing & Quality Verification
- [x] 5.1 Create `tests/unit/test_cloudinit_models.py` to test model validation and SSH key/IP checks.
- [x] 5.2 Create `tests/unit/test_cloudinit_service.py` testing Cloud-Init drive auto-attachment, ISO regeneration calls, and `respx` API mocks.
- [x] 5.3 Create `tests/unit/test_vm_snapshots.py` and `tests/unit/test_lxc_snapshots.py` testing snapshot CRUD, confirmation gating, and rollback handling.
- [x] 5.4 Execute verification suite: `ruff check .`, `mypy src`, and `pytest`.


## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- Destructive snapshot safety controls (`confirm=True` gating for deletion and rollback).
- Automatic Cloud-Init drive bus allocation to avoid overwriting existing drive configurations.
- Task UPID tracking and mock coverage for Proxmox API snapshot and Cloud-Init endpoints.
Estimated Review Effort: 30-40 minutes
