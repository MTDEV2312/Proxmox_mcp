# Proposal: Phase 1 VM Domain Core

## Intent
Implement Phase 1 VM domain models (`models/shared.py`, `models/vm.py`), ProxmoxClient QEMU endpoints, `VmService` (`services/vm_service.py`), FastMCP VM tools/resources/prompts (`domains/vm/`), server tool registration in `main.py`, and comprehensive unit test suite as specified in `docs/04-vm-domain.md` and `docs/11-roadmap.md`.

## Scope

### In Scope
- **Models**: `OperationResult`, `NodeReference`, `VmReference`, `PaginationParams` in `src/proxmox_mcp/models/shared.py`, and `VmInfo`, `VmStatus`, `VmConfig`, `VmCreateParams`, `VmCloneParams`, `VmResizeParams`, `VmMoveDiskParams`, `VmSnapshotParams`, `VmSnapshotInfo` in `src/proxmox_mcp/models/vm.py`.
- **ProxmoxClient QEMU Endpoints**: Implement `create_vm`, `get_vm_status`, `get_vm_config`, `update_vm_config`, `delete_vm`, `start_vm`, `stop_vm`, `shutdown_vm`, `reboot_vm`, `pause_vm`, `resume_vm`, `suspend_vm`, `clone_vm`, `migrate_vm`, `template_vm`, `resize_vm_disk`, `move_vm_disk`, `list_vm_snapshots`, `create_vm_snapshot`, `rollback_vm_snapshot`, `delete_vm_snapshot` in `src/proxmox_mcp/infrastructure/client.py`.
- **Domain Service**: `VmService` in `src/proxmox_mcp/services/vm_service.py` wrapping ProxmoxClient QEMU endpoints with business logic and audit/permission validation.
- **FastMCP VM Domain**: Implement tools, resources, and prompts in `src/proxmox_mcp/domains/vm/` (`tools.py`, `resources.py`, `prompts.py`).
- **Server Registration**: Register VM domain tools and resources in `src/proxmox_mcp/main.py`.
- **Testing**: Comprehensive unit tests in `tests/unit/test_vm_service.py`, `tests/unit/test_vm_tools.py`, and client QEMU endpoint tests.

### Out of Scope
- LXC domain implementation (Phase 2).
- Advanced Cloud-Init auto-generation flows (Phase 3).
- Live homelab network integration tests (deferred to E2E phase).

## Capabilities

### New Capabilities
- `vm-domain-core`: Full QEMU/KVM virtual machine lifecycle, hardware updates, disk management, snapshot management, and FastMCP tools/resources/prompts integration.

### Modified Capabilities
- `proxmox-client-infrastructure`: Extend `ProxmoxClient` with QEMU REST API endpoints.
- `project-baseline`: Register VM tools, resources, and prompts in `main.py`.

## Approach
1. **Shared & VM Models**: Create `shared.py` and `vm.py` Pydantic models with strict typing and validation.
2. **ProxmoxClient Endpoints**: Add QEMU REST API methods to `client.py`.
3. **VmService Implementation**: Implement business logic for VM lifecycle, hardware, disks, snapshots, and configuration.
4. **FastMCP Integration**: Build `domains/vm/tools.py`, `resources.py`, and `prompts.py` registering FastMCP handlers.
5. **Main Registration & Tests**: Connect tools in `main.py` and write full unit test coverage using `respx`.

## Affected Areas
- `src/proxmox_mcp/models/shared.py`
- `src/proxmox_mcp/models/vm.py`
- `src/proxmox_mcp/infrastructure/client.py`
- `src/proxmox_mcp/services/vm_service.py`
- `src/proxmox_mcp/domains/vm/__init__.py`
- `src/proxmox_mcp/domains/vm/tools.py`
- `src/proxmox_mcp/domains/vm/resources.py`
- `src/proxmox_mcp/domains/vm/prompts.py`
- `src/proxmox_mcp/main.py`
- `tests/unit/test_vm_models.py`
- `tests/unit/test_vm_service.py`
- `tests/unit/test_vm_tools.py`

## Risks
- **Destructive VM Actions**: Forcing `stop` or `delete` on active VMs could cause data loss. *Mitigation*: Require confirmation flag and enforce strict permission levels (`ADMIN`).
- **Asynchronous UPIDs**: Proxmox API returns task UPIDs for async operations. *Mitigation*: Return `OperationResult` with `task_id` for tracking.

## Rollback Plan
Revert commit changes in `src/proxmox_mcp/domains/vm/`, `src/proxmox_mcp/services/vm_service.py`, `models/shared.py`, `models/vm.py`, and restore `main.py` to baseline.

## Dependencies
- `pydantic` v2, `httpx`, `fastmcp`, `respx`

## Success Criteria
- All VM models validate inputs/outputs strictly.
- `VmService` and FastMCP tools pass unit tests with mocked API responses.
- `ruff check .`, `mypy src`, and `pytest` pass with 100% success.
