# Tasks: 2026-07-30-lxc-domain-core

## 1. LXC Data Models
- [x] 1.1 Create `src/proxmox_mcp/models/lxc.py` defining Pydantic models: `LxcInfo`, `LxcStatus`, `LxcConfig`, `LxcCreateParams`, `LxcCloneParams`, `LxcResizeParams`, `LxcSnapshotParams`, `LxcSnapshotInfo`, and `LxcMountPoint`.
- [x] 1.2 Enforce strict validation rules, container features (nesting, keyctl), mount point specs, and default `unprivileged=True` in `LxcCreateParams`.
- [x] 1.3 Update `src/proxmox_mcp/models/__init__.py` to export LXC data models.

## 2. ProxmoxClient LXC Endpoints
- [x] 2.1 Implement container lifecycle endpoints in `src/proxmox_mcp/infrastructure/client.py` (`list_containers`, `get_container_status`, `get_container_config`, `update_container_config`, `create_container`, `delete_container`, `start_container`, `stop_container`, `shutdown_container`, `restart_container`).
- [x] 2.2 Implement container operation endpoints in `client.py` (`clone_container`, `template_container`, `resize_container_disk`).
- [x] 2.3 Implement container snapshot endpoints in `client.py` (`list_container_snapshots`, `create_container_snapshot`, `rollback_container_snapshot`, `delete_container_snapshot`).

## 3. LxcService Business Logic & Security Controls
- [x] 3.1 Create `src/proxmox_mcp/services/lxc_service.py` with `LxcService` class wrapping `ProxmoxClient` LXC endpoints.
- [x] 3.2 Add parameter validation, audit logging, and authorization level checks to all `LxcService` operations.
- [x] 3.3 Enforce explicit confirmation (`confirm=True`) and `ConfirmationRequiredError` guardrails for destructive actions (`delete_container`, `stop_container`, `shutdown_container`, `restart_container`, `rollback_container_snapshot`, `delete_container_snapshot`).
- [x] 3.4 Support features (nesting, keyctl), mount points, DNS settings, rootfs resizing, and ensure async operations return `OperationResult` with task UPIDs.

## 4. FastMCP LXC Integration & Server Registration
- [x] 4.1 Create `src/proxmox_mcp/domains/lxc/tools.py` exposing tools for LXC lifecycle, configuration, features, bind mounts, and snapshot operations.
- [x] 4.2 Create `src/proxmox_mcp/domains/lxc/resources.py` exposing URI resources `lxc://{node}/{vmid}/status` and `lxc://{node}/{vmid}/config`.
- [x] 4.3 Create `src/proxmox_mcp/domains/lxc/prompts.py` exposing interactive prompt templates for container creation and troubleshooting.
- [x] 4.4 Create `src/proxmox_mcp/domains/lxc/__init__.py` and register LXC tools, resources, and prompts in `src/proxmox_mcp/main.py`.

## 5. Unit Testing & Quality Verification
- [x] 5.1 Create `tests/unit/test_lxc_models.py` testing model instantiation, default `unprivileged=True`, and validation bounds.
- [x] 5.2 Create `tests/unit/test_lxc_service.py` testing business logic, safety checks, confirmation gating, feature handling, and `respx` mocked API responses.
- [x] 5.3 Create `tests/unit/test_lxc_tools.py` testing FastMCP tools, resources, and prompt handlers.
- [x] 5.4 Execute quality verification suite: `ruff check .`, `mypy src`, and `pytest`.


## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- Destructive operation safety controls (`confirm=True` enforcement and root isolation via `unprivileged=True` default).
- Pydantic model validation completeness for container features and mount points.
- Mocked Proxmox API response handling and UPID task tracking in unit tests.
Estimated Review Effort: 35-45 minutes
