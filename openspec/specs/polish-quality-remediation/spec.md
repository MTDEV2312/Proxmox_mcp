# polish-quality-remediation Specification

## Intent
Remediate code quality defects, service method signature mismatches, async task status polling, type annotation gaps, and test assertion handling across Phase 5 workflows and core services to ensure 100% test suite pass rate, zero MyPy strict type errors, and zero Ruff lint violations.

## Requirements

### Requirement 1: LXC Service Method Name Alignment
Container workflow implementations in `src/proxmox_mcp/workflows/` MUST invoke `LxcService` methods matching their actual service declarations.
- Workflow methods MUST call `start_lxc`, `create_lxc`, `delete_lxc`, and `clone_lxc` on `LxcService` instances instead of deprecated or mismatched method aliases.
- `LxcService` invocations MUST pass required parameter types without type conversion errors.

### Requirement 2: Provisioning Disk Resize Parameter Formatting
Disk resizing logic in `src/proxmox_mcp/workflows/provisioning.py` MUST construct and map parameters using valid `VmResizeParams` and `LxcResizeParams` data models.
- Disk size values MUST be formatted as valid size delta strings (e.g., `+10G` or absolute sizes per API expectations).
- Parameter mapping MUST pass strongly typed attributes to underlying VM and LXC resize service calls.

### Requirement 3: Async Task Polling in Backup Workflows
Backup workflow functions in `src/proxmox_mcp/workflows/backup_flow.py` MUST asynchronously await task completion for all initiated Proxmox VE backup UPIDs.
- UPID task execution MUST be polled until reaching a terminal state (`stopped` or `OK`).
- If an async backup task fails, the backup workflow MUST raise or propagate an error indicating task failure.

### Requirement 4: Cluster Check Type Safety and Model Attribute Access
Cluster status workflows in `src/proxmox_mcp/workflows/cluster_check.py` MUST maintain strict type safety and valid model attribute resolution.
- `cluster_check.py` MUST import all referenced typing constructs including `Any`.
- Field access on `NodeInfo` objects MUST reference valid declared attributes such as `.node`.

### Requirement 5: Security Domain Test Assertion Integrity
Test cases in `tests/test_security_domain.py` MUST correctly inspect `ToolResult` and `ResourceResult` objects returned by FastMCP tools and resources.
- Test assertions MUST unpack response objects using proper field or element access before performing equivalence checks.
- Assertion checks MUST verify actual payload data rather than un-parsed container structures.

### Requirement 6: Repository Quality Gates
The entire repository MUST pass all quality verification checks cleanly.
- `pytest` execution MUST achieve a 100% pass rate across all 129 test cases.
- `mypy src tests` MUST complete with 0 strict type errors.
- `ruff check .` MUST report 0 linting violations.

## Scenarios

### Scenario 1: Executing LXC Container Lifecycle Workflows
- Given an LXC workflow initiating container operations with `LxcService`
- When calling container creation, start, clone, or deletion steps
- Then the workflow MUST execute `create_lxc`, `start_lxc`, `clone_lxc`, or `delete_lxc` service methods without encountering `AttributeError`.

### Scenario 2: Formatting Disk Resize Parameters
- Given a provisioning request to resize a VM or LXC disk by 10 Gigabytes
- When `provisioning.py` constructs `VmResizeParams` or `LxcResizeParams`
- Then the resulting parameters MUST contain accurately formatted size strings and map correctly to service parameters.

### Scenario 3: Polling Backup UPID Async Completion
- Given a backup operation initiating a Proxmox VE cluster or VM backup task
- When a valid task UPID is returned by the Proxmox service
- Then `backup_flow.py` MUST await task completion until UPID status is verified terminal.

### Scenario 4: Querying Cluster Check Node Information
- Given cluster status checking logic evaluating active node status
- When inspecting `NodeInfo` instances within `cluster_check.py`
- Then access to `.node` and related attributes MUST resolve successfully without type checker or runtime errors.

### Scenario 5: Validating Security Domain Tool and Resource Output
- Given test cases in `tests/test_security_domain.py` calling security tools or reading `security://status`
- When unpacking `ToolResult` or `ResourceResult` structures
- Then assertions MUST extract and validate exact string content and JSON payloads.
