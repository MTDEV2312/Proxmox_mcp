# Tasks: 2026-07-30-hardening-security-polish

## 1. Security Policy Data Models
- [x] 1.1 Create `src/proxmox_mcp/models/security.py` defining `SecurityConfig`, `IpFilterRule`, `ScrubConfig`, and `SecurityAuditStatus` Pydantic models.
- [x] 1.2 Implement validation logic for CIDR network strings and sensitive key pattern definitions.
- [x] 1.3 Export security models in `src/proxmox_mcp/models/__init__.py`.

## 2. Security Policy Engine & IP Whitelisting
- [x] 2.1 Create `src/proxmox_mcp/infrastructure/security_policy.py` implementing `SecurityPolicyEngine` and `IpAccessDeniedError`.
- [x] 2.2 Implement `evaluate_client_ip` with `ipaddress` CIDR range checking, raising `IpAccessDeniedError` on non-whitelisted IPs and permitting wildcard ranges (`0.0.0.0/0`).
- [x] 2.3 Implement recursive payload scrubbing in `scrub_payload` to replace sensitive dictionary key values (`password`, `token`, `secret`, `ticket`, `api_key`) with `[REDACTED]`.

## 3. FastMCP Security Domain Handlers
- [x] 3.1 Create `src/proxmox_mcp/domains/security/__init__.py`, `tools.py`, `resources.py`, and `prompts.py`.
- [x] 3.2 Implement `security://status` resource returning serialized JSON `SecurityAuditStatus`.
- [x] 3.3 Implement client IP permission check tools and security rule audit prompts.

## 4. FastMCP Server Integration
- [x] 4.1 Register security domain tools, resources, and prompts in `src/proxmox_mcp/main.py`.
- [x] 4.2 Verify initialization logic and error middleware integration.

## 5. Security Documentation Polish
- [x] 5.1 Update `docs/07-security-audit.md` with guidelines on IP CIDR whitelist configuration, payload data scrubbing behavior, and security audit resource details.

## 6. Unit Testing & Quality Assurance
- [x] 6.1 Create `tests/unit/test_security_models.py` to validate security model instantiation and CIDR string validation.
- [x] 6.2 Create `tests/unit/test_security_policy.py` testing CIDR evaluation, `IpAccessDeniedError`, wildcard matching, and recursive payload scrubbing.
- [x] 6.3 Create `tests/unit/test_security_domain.py` testing `security://status` resource formatting and tool execution.
- [x] 6.4 Run full quality checks: `ruff check .`, `mypy src`, and `pytest`.


## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- Precise CIDR subnet evaluation and error handling with `IpAccessDeniedError` to prevent lockouts.
- Comprehensive recursive scrubbing of nested dictionaries and lists without masking non-sensitive payload structure.
- Proper registration of security tools, prompts, and `security://status` resource in `main.py`.
Estimated Review Effort: 25-35 minutes
