# Tasks: proxmox-client-infrastructure

## 1. Models & Configuration Setup
- [x] 1.1 Update `src/proxmox_mcp/config.py` to include `proxmox_token_id`, `proxmox_token_secret`, `proxmox_timeout`, `proxmox_max_retries`, and `mcp_audit_enabled`.
- [x] 1.2 Create `src/proxmox_mcp/models/security.py` with `PermissionLevel`, `OperationType`, and `AuditEntry` models.
- [x] 1.3 Update `src/proxmox_mcp/models/__init__.py` to export security models.

## 2. Infrastructure Exceptions & Authentication
- [x] 2.1 Create `src/proxmox_mcp/infrastructure/exceptions.py` with `ProxmoxMcpError` hierarchy (`ProxmoxApiError`, `AuthenticationError`, `PermissionDeniedError`, `ResourceNotFoundError`, `ConflictError`, `ValidationError`, `ConfirmationRequiredError`).
- [x] 2.2 Create `src/proxmox_mcp/infrastructure/auth.py` with `AuthManager` supporting API Token header construction and ticket auth fallback.

## 3. Proxmox Client Implementation
- [x] 3.1 Create `src/proxmox_mcp/infrastructure/client.py` with `ProxmoxClient` class managing `httpx.AsyncClient`.
- [x] 3.2 Implement HTTP status error handling and translation in `ProxmoxClient`.
- [x] 3.3 Implement exponential backoff retries with jitter for transient HTTP status codes (408, 429, 500, 502, 503, 504).
- [x] 3.4 Implement base Proxmox GET methods (`get_cluster_status`, `get_nodes`, `list_vms`, `get_storage`).

## 4. Audit Logging & Security Middleware
- [x] 4.1 Create `src/proxmox_mcp/infrastructure/audit.py` with `AuditLogger` supporting JSON file and stdout output.
- [x] 4.2 Create `src/proxmox_mcp/infrastructure/middleware.py` with permission level verification, confirmation gating (`confirm=true`), and audit log interceptors.
- [x] 4.3 Update `src/proxmox_mcp/infrastructure/__init__.py` to export client, auth, exceptions, audit, and middleware components.

## 5. Testing & Quality Assurance
- [x] 5.1 Create `tests/unit/test_exceptions.py` testing exception inheritance and status code mapping.
- [x] 5.2 Create `tests/unit/test_auth.py` testing header generation for token and ticket modes.
- [x] 5.3 Create `tests/unit/test_client.py` using `respx` for GET request, status error, and backoff retry test scenarios.
- [x] 5.4 Create `tests/unit/test_audit.py` testing log entry creation and persistence.
- [x] 5.5 Create `tests/unit/test_middleware.py` testing permission enforcement and confirmation requirements.
- [x] 5.6 Run `ruff check .`, `mypy src`, and `pytest` quality gates.

## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- HTTP status code mapping and retry safety (idempotency guardrails).
- Security middleware permission scope checking and confirmation logic.
- MyPy strict typing compliance across async methods.
Estimated Review Effort: 30-45 minutes
