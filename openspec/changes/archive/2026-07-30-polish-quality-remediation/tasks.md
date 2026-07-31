# Tasks: 2026-07-30-polish-quality-remediation

## 1. LXC Service Method Alignment
- [x] 1.1 Update `src/proxmox_mcp/workflows/` implementations to invoke `LxcService` methods matching their declarations (`start_lxc`, `create_lxc`, `delete_lxc`, `clone_lxc`).
- [x] 1.2 Validate that parameter types passed to `LxcService` methods conform strictly to signatures.

## 2. Provisioning Disk Resize Parameter Formatting
- [x] 2.1 Refactor disk resize parameter construction in `src/proxmox_mcp/workflows/provisioning.py` using `VmResizeParams` and `LxcResizeParams`.
- [x] 2.2 Format disk size delta strings (e.g., `+10G`) and map strongly typed parameters to underlying VM and LXC resize service calls.

## 3. Async Task Polling in Backup Workflows
- [x] 3.1 Update `src/proxmox_mcp/workflows/backup_flow.py` to asynchronously await completion of backup UPID tasks.
- [x] 3.2 Ensure task status is polled until terminal state (`stopped`/`OK`) and propagate error on task failure.

## 4. Cluster Check Type Safety and Attribute Access
- [x] 4.1 Import missing `Any` type construct in `src/proxmox_mcp/workflows/cluster_check.py`.
- [x] 4.2 Fix `NodeInfo` field references (e.g., `.node`) to resolve valid model attributes without runtime or type checker errors.

## 5. Security Domain Test Assertion Integrity
- [x] 5.1 Update `tests/test_security_domain.py` to correctly unpack `ToolResult` and `ResourceResult` objects.
- [x] 5.2 Assert against parsed payload values and content strings instead of container wrappers.

## 6. Repository Quality Gate Verification
- [x] 6.1 Execute `ruff check .` and fix any remaining linting violations across `src/` and `tests/`.
- [x] 6.2 Execute `mypy src tests` and resolve all strict typing errors.
- [x] 6.3 Execute `pytest` and verify 100% pass rate (129/129 passing tests).

## Review Workload Forecast
Primary Risk Level: Low
Reviewer Focus Areas:
- Correct method signature mapping between LXC workflow calls and `LxcService` implementations.
- Asynchronous UPID polling completion logic in `backup_flow.py`.
- Accuracy of `ToolResult` / `ResourceResult` unpacking in `tests/test_security_domain.py`.
Estimated Review Effort: 15-20 minutes
