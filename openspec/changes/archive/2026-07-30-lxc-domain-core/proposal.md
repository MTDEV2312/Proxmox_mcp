# Proposal: Phase 2 LXC Domain Core

## Intent
Implement Phase 2 LXC domain models (`models/lxc.py`), ProxmoxClient LXC REST endpoints (`/nodes/{node}/lxc/...`), `LxcService` (`services/lxc_service.py`), FastMCP LXC tools, resources, and prompts (`domains/lxc/`), server tool registration in `main.py`, and comprehensive unit tests as specified in `docs/05-lxc-domain.md` and `docs/11-roadmap.md`.

## Scope

### In Scope
- **Models**: `LxcInfo`, `LxcStatus`, `LxcConfig`, `LxcCreateParams`, `LxcCloneParams`, `LxcResizeParams`, `LxcSnapshotParams`, `LxcSnapshotInfo`, `LxcMountPoint` in `src/proxmox_mcp/models/lxc.py`.
- **ProxmoxClient LXC Endpoints**: Implement LXC endpoints (`list_containers`, `get_container_status`, `get_container_config`, `update_container_config`, `create_container`, `delete_container`, `start_container`, `stop_container`, `shutdown_container`, `restart_container`, `clone_container`, `template_container`, `resize_container_disk`, `list_container_snapshots`, `create_container_snapshot`, `rollback_container_snapshot`, `delete_container_snapshot`) in `src/proxmox_mcp/infrastructure/client.py`.
- **Domain Service**: `LxcService` in `src/proxmox_mcp/services/lxc_service.py` wrapping ProxmoxClient LXC endpoints with validation, features handling (nesting/keyctl), mount points, network, and security/confirmations.
- **FastMCP LXC Domain**: Tools, resources, and prompts in `src/proxmox_mcp/domains/lxc/` (`tools.py`, `resources.py`, `prompts.py`).
- **Server Registration**: Register LXC domain tools, resources, and prompts in `src/proxmox_mcp/main.py`.
- **Testing**: Unit tests in `tests/unit/test_lxc_models.py`, `tests/unit/test_lxc_service.py`, and `tests/unit/test_lxc_tools.py`.

### Out of Scope
- VM domain changes (Phase 1 completed).
- Cloud-Init integration flows (Phase 3).
- Live homelab E2E environment testing.

## Capabilities

### New Capabilities
- `lxc-domain-core`: Full LXC container lifecycle, configuration, rootfs resizing, bind mounts, features (nesting/keyctl), snapshots, and FastMCP integration.

### Modified Capabilities
- `proxmox-client-infrastructure`: Extend `ProxmoxClient` with LXC REST API endpoints.
- `project-baseline`: Register LXC tools, resources, and prompts in `main.py`.

## Approach
1. **LXC Models**: Create `src/proxmox_mcp/models/lxc.py` with Pydantic models for container specs, configs, features, and mounts.
2. **ProxmoxClient LXC Endpoints**: Add LXC API calls to `client.py`.
3. **LxcService Implementation**: Implement container lifecycle, configuration, mount points, features, and snapshot logic in `services/lxc_service.py`.
4. **FastMCP Integration**: Construct `domains/lxc/tools.py`, `resources.py`, and `prompts.py`.
5. **Main Registration & Tests**: Register LXC modules in `main.py` and write unit tests in `tests/unit/`.

## Affected Areas
- `src/proxmox_mcp/models/lxc.py`
- `src/proxmox_mcp/infrastructure/client.py`
- `src/proxmox_mcp/services/lxc_service.py`
- `src/proxmox_mcp/domains/lxc/__init__.py`
- `src/proxmox_mcp/domains/lxc/tools.py`
- `src/proxmox_mcp/domains/lxc/resources.py`
- `src/proxmox_mcp/domains/lxc/prompts.py`
- `src/proxmox_mcp/main.py`
- `tests/unit/test_lxc_models.py`
- `tests/unit/test_lxc_service.py`
- `tests/unit/test_lxc_tools.py`

## Risks
- **Privileged vs Unprivileged Containers**: Misconfiguration could risk host root isolation. *Mitigation*: Default `unprivileged=True` in models.
- **Destructive Operations**: Container deletion or snapshot rollback could cause data loss. *Mitigation*: Require confirmation flag and ADMIN permission level.

## Rollback Plan
Remove `src/proxmox_mcp/domains/lxc/`, `src/proxmox_mcp/services/lxc_service.py`, `models/lxc.py`, remove LXC client endpoints and `main.py` registrations.

## Dependencies
- `pydantic` v2, `httpx`, `fastmcp`, `respx`

## Success Criteria
- All LXC models validate strictly.
- `LxcService` and FastMCP tools pass unit test suite with mocked API responses.
- `ruff check .`, `mypy src`, and `pytest` pass cleanly.
