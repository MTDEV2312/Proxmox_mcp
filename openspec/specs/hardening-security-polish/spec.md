# hardening-security-polish Specification

## Intent
Define specifications for the `hardening-security-polish` capability, establishing security policy models, client IP CIDR whitelist evaluation, recursive payload data scrubbing, FastMCP security resources and administrative tools, and server registration.

## Requirements

### Requirement 1: Security Policy Models
The data model layer MUST define strongly typed Pydantic models in `src/proxmox_mcp/models/security.py`.
- `SecurityConfig`, `IpFilterRule`, and `ScrubConfig` MUST validate client IP/CIDR definitions and payload scrubbing key specifications.
- `SecurityAuditStatus` MUST represent the active runtime security state, allowed/denied client metrics, and scrubbing rules.

### Requirement 2: Security Policy Engine and IP Whitelisting
The infrastructure layer MUST implement a `SecurityPolicyEngine` and `IpAccessDeniedError` in `src/proxmox_mcp/infrastructure/security_policy.py`.
- `SecurityPolicyEngine.evaluate_client_ip` MUST validate incoming client IP addresses against configured CIDR whitelist ranges using Python `ipaddress` parsing.
- If a client IP address does not match any allowed CIDR range, the engine MUST raise an `IpAccessDeniedError`.
- Unrestricted wildcards (such as `0.0.0.0/0`) MUST permit all client connections.

### Requirement 3: Recursive Payload Data Scrubbing
The `SecurityPolicyEngine` MUST provide recursive sensitive data masking via `scrub_payload`.
- `scrub_payload` MUST recursively traverse nested dictionary keys and list elements.
- Keys matching sensitive terms (including `password`, `token`, `secret`, `ticket`, `api_key`) MUST have their values replaced with `[REDACTED]`.
- Non-sensitive dictionary keys and primitive scalar values MUST remain unmasked.

### Requirement 4: FastMCP Domain Exposure and Server Integration
The FastMCP layer MUST expose security status and administrative utilities under `src/proxmox_mcp/domains/security/`.
- `security://status` resource MUST output the current runtime `SecurityAuditStatus`.
- Administrative tools and prompts in `domains/security/` MUST allow checking client IP permissions and auditing active rules.
- `src/proxmox_mcp/main.py` MUST register all security tools, resources, and prompts during server initialization.

## Scenarios

### Scenario 1: Denying Access from Non-Whitelisted IP
- Given a `SecurityPolicyEngine` configured with whitelist CIDR `192.168.1.0/24`
- When evaluating client IP address `10.0.0.5`
- Then `evaluate_client_ip` MUST raise `IpAccessDeniedError`
- And access MUST be denied.

### Scenario 2: Allowing Access from Whitelisted CIDR
- Given a `SecurityPolicyEngine` configured with whitelist CIDR `192.168.1.0/24`
- When evaluating client IP address `192.168.1.42`
- Then `evaluate_client_ip` MUST return `True` without throwing an exception.

### Scenario 3: Recursive Data Scrubbing of Sensitive Fields
- Given a nested dictionary response payload containing `{"node": "pve1", "auth": {"ticket": "PVE:root:1234", "user": "root"}}`
- When `scrub_payload` is executed on the payload
- Then the resulting dictionary MUST equal `{"node": "pve1", "auth": {"ticket": "[REDACTED]", "user": "root"}}`.

### Scenario 4: FastMCP Security Status Resource Query
- Given a running FastMCP server with security domain tools and resources registered in `main.py`
- When an MCP client queries resource `security://status`
- Then the handler MUST return the serialized JSON `SecurityAuditStatus` containing active IP whitelist rules and scrubbing configuration.
