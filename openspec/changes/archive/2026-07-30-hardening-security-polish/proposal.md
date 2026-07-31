# Proposal: Phase 6 Hardening Security Polish

## Intent
Implement Phase 6 Hardening, Security, and Polish by introducing Security Policy models (`models/security.py`), a `SecurityPolicyEngine` (`infrastructure/security_policy.py`) for IP/CIDR whitelist filtering, recursive sensitive data scrubbing, and `IpAccessDeniedError`, FastMCP security domain tools/resources/prompts (`domains/security/`), server registration in `main.py`, documentation polish, and a comprehensive unit test suite.

## Scope

### In Scope
- **Security Policy Models**: Pydantic models for IP whitelist configuration, data scrubbing rules, and security status in `src/proxmox_mcp/models/security.py`.
- **Security Policy Engine**: `SecurityPolicyEngine` and `IpAccessDeniedError` in `src/proxmox_mcp/infrastructure/security_policy.py` providing IP/CIDR evaluation and recursive scrubbing of sensitive fields (passwords, tokens, keys) in audit/response payloads.
- **FastMCP Integration**: Security tools, resources (`security://status`), and prompts in `src/proxmox_mcp/domains/security/` (`tools.py`, `resources.py`, `prompts.py`).
- **Server Registration**: Integration of security domain components within the FastMCP app entry point in `src/proxmox_mcp/main.py`.
- **Documentation & Polish**: Technical documentation updates covering security policy enforcement, IP filtering, and data scrubbing.
- **Unit Testing**: Suite in `tests/unit/test_security_models.py`, `tests/unit/test_security_policy.py`, and `tests/unit/test_security_domain.py`.

### Out of Scope
- External dynamic IAM / OAuth2 server integration (homelab API token model retained).
- Hardware security module (HSM) or secret vault integrations.

## Capabilities

### New Capabilities
- `hardening-security-polish`: IP/CIDR client whitelist filtering, recursive payload sensitive data scrubbing, security status inspection resources, administrative security tools/prompts, and hardening polish.

### Modified Capabilities
- `project-baseline`: FastMCP server entry point in `main.py` updated to register security domain tools, resources, and prompts.

## Approach
1. **Security Models**: Define models for IP CIDR rules, scrubbing patterns, and security audit status in `models/security.py`.
2. **Security Engine**: Implement `SecurityPolicyEngine` with CIDR matching and recursive dict/list data scrubbing logic in `infrastructure/security_policy.py`.
3. **FastMCP Security Domain**: Construct FastMCP tools, resources, and prompts under `domains/security/`.
4. **Server Integration**: Register domain handlers into `main.py`.
5. **Docs & Tests**: Update security documentation and add unit tests validating CIDR matching, data scrubbing, and endpoint behavior.

## Affected Areas
- `src/proxmox_mcp/models/security.py`
- `src/proxmox_mcp/infrastructure/security_policy.py`
- `src/proxmox_mcp/domains/security/__init__.py`
- `src/proxmox_mcp/domains/security/tools.py`
- `src/proxmox_mcp/domains/security/resources.py`
- `src/proxmox_mcp/domains/security/prompts.py`
- `src/proxmox_mcp/main.py`
- `docs/07-security-audit.md`
- `tests/unit/test_security_models.py`
- `tests/unit/test_security_policy.py`
- `tests/unit/test_security_domain.py`

## Risks
- **Over-Scrubbing Payload Data**: Structural dictionary key matching could inadvertently mask non-sensitive fields. *Mitigation*: Restrict scrubbing triggers to exact sensitive keys and pattern match regexes.
- **Strict CIDR Locking**: Misconfigured CIDR lists might block valid clients. *Mitigation*: Allow wildcard defaults and provide explicit exception handling with `IpAccessDeniedError`.

## Rollback Plan
Revert added security models, engine, and domain modules; revert `main.py` additions and remove security unit test files.

## Dependencies
- `pydantic` v2, `fastmcp`, `ipaddress`, `pytest`, `pytest-asyncio`

## Success Criteria
- IP CIDR evaluation correctly allows or denies access based on whitelist rules.
- Recursive scrubber cleans all sensitive keys from nested dictionaries/lists.
- All unit tests pass cleanly and `ruff check .` / `mypy src` report zero issues.
