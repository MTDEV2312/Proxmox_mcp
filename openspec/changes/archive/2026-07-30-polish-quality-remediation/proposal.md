# Proposal: Polish Quality Remediation

## Intent
Remediate code quality defects, service method name mismatches, type hints, linting violations, and test assertions in Phase 5 Workflows and core services to achieve a clean 100% test pass rate (129/129), zero MyPy strict type errors, and zero Ruff lint errors across the entire codebase.

## Scope
- **In Scope**:
  - Correct `LxcService` method call mismatches in container workflows (`start_container` -> `start_lxc`, `create_container` -> `create_lxc`, `delete_container` -> `delete_lxc`, `clone_container` -> `clone_lxc`).
  - Fix `VmResizeParams` / `LxcResizeParams` string payload formatting and parameter mapping in `src/proxmox_mcp/workflows/provisioning.py`.
  - Ensure background Task UPID polling is properly awaited in `src/proxmox_mcp/workflows/backup_flow.py`.
  - Fix missing `Any` import and correct attribute access (`NodeInfo.node`) in `src/proxmox_mcp/workflows/cluster_check.py`.
  - Adjust `ToolResult` / `ResourceResult` unpacking and assertions in `tests/test_security_domain.py`.
  - Eliminate all remaining MyPy strict type errors and Ruff lint violations across `src/` and `tests/`.
- **Out of Scope**:
  - Adding new API tools or changing existing MCP tool schemas.
  - Modifying external Proxmox VE API specifications or endpoints.

## Capabilities
### Modified Capabilities
- `polish-quality-remediation`: Enhanced robustness and type safety for Phase 5 LXC, VM provisioning, backup workflows, cluster status checks, and security domain tests.

## Approach
1. Align method invocations in `src/proxmox_mcp/workflows/` with `LxcService` definitions (`start_lxc`, `create_lxc`, `delete_lxc`, `clone_lxc`).
2. Format resize parameters for VM/LXC disks accurately in `provisioning.py`.
3. Add proper async task status polling for backup UPIDs in `backup_flow.py`.
4. Fix missing imports and field references in `cluster_check.py`.
5. Update test assertions in `test_security_domain.py` to correctly unpack `ToolResult` / `ResourceResult` structures.
6. Execute `ruff check`, `mypy src tests`, and `pytest` to verify complete compliance.

## Affected Areas
- `src/proxmox_mcp/workflows/` (`provisioning.py`, `backup_flow.py`, `cluster_check.py`)
- `src/proxmox_mcp/services/` (`lxc.py` or workflow calls)
- `tests/test_security_domain.py`
- Repository-wide type hints and formatting standards

## Risks
- Low risk of breaking existing behavior since all changes align implementation with actual service interfaces and type definitions.

## Rollback Plan
- Revert git commit(s) associated with change `2026-07-30-polish-quality-remediation`.

## Dependencies
- None.

## Success Criteria
- 100% test pass rate (129/129 tests passing).
- 0 MyPy strict errors across all code files (`mypy src tests`).
- 0 Ruff lint errors across the repository (`ruff check .`).
