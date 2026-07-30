# Proposal: Phase 3 Cloud-Init and Snapshots Domain

## Intent
Implement Phase 3 Cloud-Init models (`models/cloudinit.py`), automatic cloud-init drive attachment and ISO regeneration in `VmService`, enhanced VM and LXC snapshot CRUD/rollback operations in `VmService` and `LxcService`, FastMCP tools, resources, and prompts for cloud-init and snapshots, and unit tests as specified in `docs/04-vm-domain.md`, `docs/05-lxc-domain.md`, and `docs/11-roadmap.md`.

## Scope

### In Scope
- **Cloud-Init Models**: `CloudInitConfig`, `CloudInitConfigUpdate`, `CloudInitDriveConfig`, `SSHKeyModel` in `src/proxmox_mcp/models/cloudinit.py`.
- **VmService Cloud-Init Extensions**: `configure_cloudinit`, `get_cloudinit_config`, and automatic drive attachment (e.g., `ide2` as `cloudinit`) with ISO regeneration (`regenerate_cloudinit_drive`) in `src/proxmox_mcp/services/vm_service.py`.
- **VmService & LxcService Snapshot Workflows**: Full snapshot CRUD (`list_snapshots`, `create_snapshot`, `delete_snapshot`) and snapshot rollback (`rollback_snapshot`) methods with validation and state checks in both `VmService` and `LxcService`.
- **FastMCP Integration**: Expose cloud-init configuration/regeneration tools and VM/LXC snapshot management tools, resources, and prompts in `src/proxmox_mcp/domains/vm/` and `src/proxmox_mcp/domains/lxc/`.
- **Server Registration**: Register cloud-init and snapshot tools, resources, and prompts in `src/proxmox_mcp/main.py`.
- **Testing**: Complete unit test suite in `tests/unit/test_cloudinit_models.py`, `tests/unit/test_cloudinit_service.py`, `tests/unit/test_vm_snapshots.py`, and `tests/unit/test_lxc_snapshots.py`.

### Out of Scope
- Multi-node automated provisioning workflows (Phase 5).
- Advanced automated backup schedules / Proxmox Backup Server integration (Phase 6).
- Live homelab network integration tests (deferred to E2E phase).

## Capabilities

### New Capabilities
- `cloudinit-snapshots-domain`: Cloud-Init configuration and drive lifecycle management for VMs, alongside complete snapshot creation, listing, deletion, and state rollback for both VM and LXC domains.

### Modified Capabilities
- `vm-domain-core`: Extended `VmService` and VM MCP tools with Cloud-Init auto-drive binding and snapshot management handlers.
- `lxc-domain-core`: Extended `LxcService` and LXC MCP tools with snapshot CRUD and rollback handlers.
- `project-baseline`: Server registration of cloud-init and snapshot tools, resources, and prompts in `main.py`.

## Approach
1. **Cloud-Init Models**: Define Pydantic models for Cloud-Init user, network, DNS, and SSH key configurations.
2. **VmService Cloud-Init Methods**: Implement Cloud-Init drive attachment, configuration updates, and ISO regeneration endpoint calls.
3. **Snapshot Services**: Implement snapshot creation, deletion, listing, and rollback for `VmService` and `LxcService`.
4. **FastMCP Integration**: Create dedicated FastMCP tools, resources, and prompts for Cloud-Init and Snapshot operations.
5. **Main Registration & Verification**: Wire new tools into `main.py` and implement unit tests with `respx` mock coverage.

## Affected Areas
- `src/proxmox_mcp/models/cloudinit.py`
- `src/proxmox_mcp/services/vm_service.py`
- `src/proxmox_mcp/services/lxc_service.py`
- `src/proxmox_mcp/domains/vm/tools.py`
- `src/proxmox_mcp/domains/lxc/tools.py`
- `src/proxmox_mcp/main.py`
- `tests/unit/test_cloudinit_service.py`
- `tests/unit/test_snapshots.py`

## Risks
- **Snapshot Rollback Downtime**: Rolling back a running VM/container can disrupt active workloads. *Mitigation*: Require confirmation parameter and validate node/guest power state.
- **Drive Attachment Overwrite**: Auto-attaching cloud-init drive might conflict with existing IDE/SATA drives. *Mitigation*: Safely inspect target bus interface before binding.

## Rollback Plan
Revert commits in `src/proxmox_mcp/models/cloudinit.py`, modifications in `vm_service.py` and `lxc_service.py`, domain tool files, and clean up test files.

## Dependencies
- `pydantic` v2, `httpx`, `fastmcp`, `respx`, `pytest`

## Success Criteria
- Cloud-Init configuration updates automatically trigger ISO regeneration.
- Snapshot CRUD and rollback operations pass unit test suite for both VM and LXC.
- `ruff check .`, `mypy src`, and `pytest` execute cleanly without errors.
