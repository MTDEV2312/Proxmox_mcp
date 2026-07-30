# proxmox-client-infrastructure Specification

## Intent
Define specifications for the `proxmox-client-infrastructure` capability, encompassing the `ProxmoxClient` HTTP layer, `AuthManager` header generation, typed exception hierarchy, structured `AuditLogger`, and security middleware for Proxmox VE API interaction.

## Requirements

### Requirement 1: Authentication Header Management
The `AuthManager` component MUST generate valid authorization headers for Proxmox VE API communication.
- The `AuthManager` MUST support API Token authentication by constructing headers in the format `Authorization: PVEAPIToken=TOKEN_ID=TOKEN_SECRET`.
- The `AuthManager` MUST support legacy ticket and cookie authorization mechanisms when API Tokens are not configured.

### Requirement 2: Proxmox HTTP Client and Resiliency
The `ProxmoxClient` component MUST manage asynchronous HTTP communication with Proxmox VE endpoints.
- The `ProxmoxClient` MUST utilize `httpx.AsyncClient` for executing GET, POST, PUT, and DELETE operations.
- The `ProxmoxClient` MUST perform exponential backoff retries with random jitter (±25%) upon encountering transient HTTP errors (status codes 408, 429, 500, 502, 503, 504).
- The `ProxmoxClient` MUST NOT retry non-idempotent write operations after a Proxmox task UPID has been issued.
- The `ProxmoxClient` MUST respect the `proxmox_verify_ssl` configuration setting for SSL certificate verification.
- The `ProxmoxClient` MUST implement initial baseline endpoints (`get_cluster_status`, `get_nodes`, `list_vms`, `get_storage`).

### Requirement 3: Typed Exception Hierarchy
The infrastructure layer MUST translate Proxmox HTTP error responses into a strongly-typed exception hierarchy inheriting from `ProxmoxMcpError`.
- HTTP status 401 MUST raise `AuthenticationError`.
- HTTP status 403 MUST raise `PermissionDeniedError`.
- HTTP status 404 MUST raise `ResourceNotFoundError`.
- HTTP status 409 MUST raise `ConflictError`.
- HTTP status 422 MUST raise `ValidationError`.
- Unresolved HTTP error responses MUST raise `ProxmoxApiError`.
- All typed exceptions MUST contain `status_code`, `endpoint`, and `message` attributes.

### Requirement 4: Structured Audit Logging and Security Middleware
The security and audit subsystem MUST record interaction logs and enforce access restrictions.
- The `AuditLogger` MUST write structured JSON `AuditEntry` records containing timestamp, operation type, target resource, user/token identity, and execution result to configured log outputs.
- Security middleware MUST verify caller `PermissionLevel` prior to executing Proxmox API requests.
- Security middleware MUST require explicit confirmation (`confirm=true`) before executing destructive operations.

## Scenarios

### Scenario 1: API Token Header Construction
- Given a configured `AuthManager` with API Token ID `root@pam!mytoken` and Secret `uuid-secret-key`
- When requesting authorization headers for an API call
- Then `AuthManager` MUST return a header dictionary containing `Authorization: PVEAPIToken=root@pam!mytoken=uuid-secret-key`.

### Scenario 2: Error Status Code Translation
- Given a `ProxmoxClient` making a GET request to `/api2/json/nodes/nonexistent`
- When Proxmox VE returns HTTP 404 Not Found
- Then `ProxmoxClient` MUST raise a `ResourceNotFoundError` containing `status_code=404` and the target endpoint.

### Scenario 3: Transient Network Error Retry
- Given a `ProxmoxClient` executing a GET request to `/api2/json/cluster/status`
- When the remote server responds with HTTP 502 Bad Gateway twice before responding with HTTP 200 OK
- Then `ProxmoxClient` MUST retry the request using exponential backoff with jitter and successfully return the HTTP 200 response payload.

### Scenario 4: Destructive Operation Confirmation Gating
- Given security middleware configured for a destructive VM deletion operation
- When invoked without explicit parameter `confirm=true`
- Then the security middleware MUST raise a `ConfirmationRequiredError` and MUST NOT forward the request to `ProxmoxClient`.
- And an audit record of the blocked attempt MUST be recorded by `AuditLogger`.
