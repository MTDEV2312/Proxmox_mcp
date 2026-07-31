# Proposal: Phase 4 Support Domains Core

## Intent
Implement Phase 4 Support Domains (Cluster, Nodes, Storage, Tasks) with Pydantic models (`cluster.py`, `nodes.py`, `storage.py`, `tasks.py`), ProxmoxClient endpoints, domain services (`ClusterService`, `NodeService`, `StorageService`, `TaskService`), FastMCP tools, resources (`cluster://...`, `node://...`, `storage://...`), prompts, server registration in `main.py`, and comprehensive unit test suite as specified in `docs/06-support-domains.md` and `docs/11-roadmap.md`.

## Scope

### In Scope
- **Models**: Create `models/cluster.py`, `models/nodes.py`, `models/storage.py`, and `models/tasks.py` with strict Pydantic schemas.
- **ProxmoxClient Support Endpoints**: Add REST API client methods for Cluster, Node, Storage, and Task endpoints in `infrastructure/client.py`.
- **Domain Services**: Implement `ClusterService`, `NodeService`, `StorageService`, and `TaskService` in `services/` with business logic, composite health checks, and audit logging.
- **FastMCP Support Domains**: Create tools, resources, and prompts under `domains/cluster/`, `domains/nodes/`, `domains/storage/`, and `domains/tasks/`.
- **Server Registration**: Register Cluster, Node, Storage, and Task tools and resources in `main.py`.
- **Testing**: Comprehensive unit tests covering models, client endpoints, services, tools, and resources in `tests/unit/`.

### Out of Scope
- Destructive node management (e.g. node shutdown/reboot execution).
- Storage creation, deletion, or format modifications.
- Live homelab integration tests (deferred to E2E phase).

## Capabilities

### New Capabilities
- `support-domains-core`: Full cluster health monitoring, node status/network visibility, storage pool listing/usage analytics, and task log tracking/status querying capabilities.

### Modified Capabilities
- `proxmox-client-infrastructure`: Extend `ProxmoxClient` with REST API methods for cluster, node, storage, and task endpoints.
- `project-baseline`: Register support domain tools, resources, and prompts in `main.py`.

## Approach
1. **Pydantic Models**: Define models for Cluster (`ClusterStatus`, `ClusterResource`), Nodes (`NodeInfo`, `NodeStatus`, `NodeNetwork`), Storage (`StorageInfo`, `StorageContent`), and Tasks (`TaskInfo`, `TaskLogEntry`).
2. **ProxmoxClient Endpoints**: Implement client methods for `/cluster/*`, `/nodes/*`, `/storage/*`, and `/nodes/{node}/tasks/*`.
3. **Domain Services**: Construct `ClusterService`, `NodeService`, `StorageService`, and `TaskService` to aggregate Proxmox API calls and enforce permissions.
4. **FastMCP Integration**: Build tools, resources, and prompts for each support domain under `domains/`.
5. **Registration & Testing**: Connect domains in `main.py` and implement unit tests with `respx` mocks.

## Affected Areas
- `src/proxmox_mcp/models/cluster.py`
- `src/proxmox_mcp/models/nodes.py`
- `src/proxmox_mcp/models/storage.py`
- `src/proxmox_mcp/models/tasks.py`
- `src/proxmox_mcp/infrastructure/client.py`
- `src/proxmox_mcp/services/cluster_service.py`
- `src/proxmox_mcp/services/node_service.py`
- `src/proxmox_mcp/services/storage_service.py`
- `src/proxmox_mcp/services/task_service.py`
- `src/proxmox_mcp/domains/cluster/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`)
- `src/proxmox_mcp/domains/nodes/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`)
- `src/proxmox_mcp/domains/storage/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`)
- `src/proxmox_mcp/domains/tasks/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`)
- `src/proxmox_mcp/main.py`
- `tests/unit/test_support_services.py`
- `tests/unit/test_support_tools.py`

## Risks
- **Large Aggregated Payloads**: Querying cluster resources or full task logs may return large JSON payloads. *Mitigation*: Limit task log tailing and paginate/filter resource lists.
- **Node Unavailable State**: Offline nodes may fail API sub-queries. *Mitigation*: Handle offline node exceptions gracefully in composite service health methods.

## Rollback Plan
Remove new files under `models/`, `services/`, `domains/cluster/`, `domains/nodes/`, `domains/storage/`, `domains/tasks/`, revert `client.py` extensions, and restore `main.py` to baseline.

## Dependencies
- `pydantic` v2, `httpx`, `fastmcp`, `respx`

## Success Criteria
- All support domain models validate strictly.
- Support domain services and FastMCP tools/resources pass unit tests with 100% mocked coverage.
- Code quality checks (`ruff check .`, `mypy src`, `pytest`) pass without errors.
