# Proposal: ProxmoxClient Infrastructure Phase

## Intent
Implement Phase 0 core infrastructure for `proxmox-mcp`, establishing the `ProxmoxClient` HTTP access layer, `AuthManager` credential/token handling, typed exception hierarchy, `AuditLogger`, security middleware, and configuration settings as defined in `docs/01-architecture.md`, `docs/02-proxmox-client.md`, `docs/07-security-audit.md`, and `docs/11-roadmap.md`.

## Scope

### In Scope
- **Configuration**: Extend `Settings` in `src/proxmox_mcp/config.py` with Proxmox API token credentials (`proxmox_token_id`, `proxmox_token_secret`), timeout (`proxmox_timeout`), retry settings (`proxmox_max_retries`), and audit settings.
- **Typed Exceptions**: Implement `src/proxmox_mcp/infrastructure/exceptions.py` with hierarchical exceptions (`ProxmoxMcpError`, `ProxmoxApiError`, `AuthenticationError`, `PermissionDeniedError`, `ResourceNotFoundError`, `ConflictError`, `ValidationError`, `ConfirmationRequiredError`).
- **Authentication**: Implement `AuthManager` in `src/proxmox_mcp/infrastructure/auth.py` supporting both stateless API Token (`PVEAPIToken`) and legacy ticket/cookie authorization with automatic token header generation.
- **ProxmoxClient**: Implement `ProxmoxClient` in `src/proxmox_mcp/infrastructure/client.py` using `httpx.AsyncClient` with exponential backoff retries (jitter ±25% for 408, 429, 500, 502, 503, 504), status-code error translation, Loguru structured logging, and base GET/POST/PUT/DELETE helper methods along with initial baseline Proxmox GET endpoints (`get_cluster_status`, `get_nodes`, `list_vms`, `get_storage`).
- **Security & Audit**: Implement `PermissionLevel`, `OperationType`, and `AuditEntry` models in `src/proxmox_mcp/models/security.py`, `AuditLogger` in `src/proxmox_mcp/infrastructure/audit.py` (JSON lines file and stdout backends), and permission gating / confirmation check / audit interceptor in `src/proxmox_mcp/infrastructure/middleware.py`.
- **Testing**: Unit tests using `respx` for HTTP mocking and `pytest-asyncio` for client, auth, exceptions, audit, and middleware components under `tests/unit/`.

### Out of Scope
- Full VM or LXC Domain Service logic (Phase 1 and Phase 2).
- FastMCP tool registrations for full VM lifecycle (Fase 1).
- Live homelab network integration tests (deferred to E2E phase).

## Capabilities

### New Capabilities
- `proxmox-client-infrastructure`: Async HTTP client layer with automatic auth header injection, typed exception translation from Proxmox HTTP status codes, retry logic for transient errors, structured audit logging, and permission/confirmation verification middleware.

### Modified Capabilities
- `project-baseline`: Extend configuration settings to include complete Proxmox token and client runtime parameters.

## Approach

1. **Models & Exceptions**:
   - Create `src/proxmox_mcp/models/security.py` defining `PermissionLevel`, `OperationType`, and `AuditEntry`.
   - Create `src/proxmox_mcp/infrastructure/exceptions.py` defining typed exception classes with `status_code`, `endpoint`, and `message`.

2. **Auth & Client Layer**:
   - Implement `AuthManager` in `src/proxmox_mcp/infrastructure/auth.py` to construct API Token headers (`PVEAPIToken=USER@REALM!TOKENID=UUID`) and handle ticket-based credentials.
   - Implement `ProxmoxClient` in `src/proxmox_mcp/infrastructure/client.py` wrapping `httpx.AsyncClient`. Includes helper methods `_request`, `_get`, `_post`, `_put`, `_delete`, status error mapping, exponential backoff retries for transient codes, and structured Loguru logs.

3. **Audit & Middleware**:
   - Implement `AuditLogger` in `src/proxmox_mcp/infrastructure/audit.py` writing structured JSON log entries.
   - Implement `middleware.py` for permission level verification, destructive operation confirmation (`confirm=true`), and call instrumentation.

4. **Verification**:
   - Build comprehensive unit test suite in `tests/unit/` using `respx` to mock Proxmox API responses.
   - Verify MyPy strict compliance and Ruff linting.

## Affected Areas
- `src/proxmox_mcp/config.py`
- `src/proxmox_mcp/infrastructure/auth.py`
- `src/proxmox_mcp/infrastructure/client.py`
- `src/proxmox_mcp/infrastructure/exceptions.py`
- `src/proxmox_mcp/infrastructure/audit.py`
- `src/proxmox_mcp/infrastructure/middleware.py`
- `src/proxmox_mcp/models/security.py`
- `src/proxmox_mcp/models/__init__.py`
- `tests/unit/test_exceptions.py`
- `tests/unit/test_auth.py`
- `tests/unit/test_client.py`
- `tests/unit/test_audit.py`
- `tests/unit/test_middleware.py`

## Implementation Options Comparison

| Option | Description | Pros | Cons | Decision |
|---|---|---|---|---|
| **Option A: Monolithic Client** | Put Auth, HTTP, Retry, Audit and exceptions in a single `client.py` file | Single file, quick initial setup | Violates Single Responsibility Principle; hard to test auth vs retries vs middleware independently | Rejected |
| **Option B: Modular Infrastructure Layer** | Decoupled `AuthManager`, `ProxmoxClient`, `AuditLogger`, `exceptions`, and `middleware` | Strict alignment with Clean Architecture and `docs/02-proxmox-client.md`, easily mockable with `respx`, maintainable | Slightly more boilerplate files | **Selected** |

## Risks & Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Retrying non-idempotent write operations on Proxmox VE | Duplicate VM creation or task execution | Limit automatic retries to GET operations and specific network/gateway errors (502, 503, 504, 408, 429) prior to task UPID issuance. |
| Self-signed SSL certificates in homelabs causing connection failures | Request exceptions during homelab testing | Support `proxmox_verify_ssl=False` configuration option in `Settings` passed to `httpx.AsyncClient(verify=...)`. |
| API Token vs Ticket auth divergence | Auth failure for users using standard user/password tickets | `AuthManager` supports both API Token generation and ticket authentication header fallbacks. |

## Dependencies
- `httpx` (async HTTP client)
- `respx` (HTTP mocking for tests)
- `pydantic` & `pydantic-settings`
- `loguru`

## Success Criteria
- `ProxmoxClient` successfully authenticates and executes GET requests against Proxmox endpoints in unit tests (`respx`).
- HTTP error status codes (400, 401, 403, 404, 409, 500) map to expected typed exceptions.
- Backoff retries execute correctly for 502/503 status codes.
- `AuditLogger` outputs valid `AuditEntry` JSON strings.
- `ruff check .`, `mypy src`, and `pytest` run cleanly with 100% pass rate.
