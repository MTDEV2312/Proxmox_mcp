# Tasks: 2026-07-30-support-domains-core

## 1. Support Domain Data Models
- [x] 1.1 Create `src/proxmox_mcp/models/cluster.py` with `ClusterStatus`, `ClusterResource`, and `ClusterHealthSummary` Pydantic models.
- [x] 1.2 Create `src/proxmox_mcp/models/nodes.py` with `NodeInfo`, `NodeStatus`, and `NodeNetwork` models.
- [x] 1.3 Create `src/proxmox_mcp/models/storage.py` with `StorageInfo` and `StorageContent` models.
- [x] 1.4 Create `src/proxmox_mcp/models/tasks.py` with `TaskInfo` and `TaskLogEntry` models.
- [x] 1.5 Update `src/proxmox_mcp/models/__init__.py` to export support domain data models.

## 2. ProxmoxClient Support Endpoints
- [x] 2.1 Add cluster endpoints to `src/proxmox_mcp/infrastructure/client.py`: `get_cluster_status`, `get_cluster_resources`, `get_cluster_tasks`.
- [x] 2.2 Add node endpoints to `client.py`: `list_nodes`, `get_node_status`, `get_node_network`, `get_node_storage`.
- [x] 2.3 Add storage endpoints to `client.py`: `list_storage`, `get_storage_status`, `get_storage_content`.
- [x] 2.4 Add task endpoints to `client.py`: `list_tasks`, `get_task_status`, `get_task_log`.

## 3. Support Domain Services Business Logic
- [x] 3.1 Implement `ClusterService` in `src/proxmox_mcp/services/cluster_service.py` to aggregate node status, quorum availability, and health metrics (`healthy`, `degraded`, `critical`).
- [x] 3.2 Implement `NodeService` in `src/proxmox_mcp/services/node_service.py` with offline node exception handling and resource aggregation.
- [x] 3.3 Implement `StorageService` in `src/proxmox_mcp/services/storage_service.py` supporting storage pool filtering by node and content type (`images`, `iso`, `vztmpl`, `backup`).
- [x] 3.4 Implement `TaskService` in `src/proxmox_mcp/services/task_service.py` with UPID/status filtering and log line truncation.

## 4. FastMCP Integration & Server Registration
- [x] 4.1 Create `src/proxmox_mcp/domains/cluster/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`) supporting `cluster_health`, `cluster_resources`, `cluster://summary`, and `cluster://health`.
- [x] 4.2 Create `src/proxmox_mcp/domains/nodes/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`) supporting `list_nodes`, `node_status`, `node://{node}/status`, and `node://{node}/storage`.
- [x] 4.3 Create `src/proxmox_mcp/domains/storage/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`) supporting `list_storage`, `storage_content`, `storage_status`, and `storage://{node}/summary`.
- [x] 4.4 Create `src/proxmox_mcp/domains/tasks/` (`__init__.py`, `tools.py`, `resources.py`, `prompts.py`) supporting `recent_tasks` and `task_status`.
- [x] 4.5 Register Cluster, Node, Storage, and Task domain components in `src/proxmox_mcp/main.py`.

## 5. Unit Testing & Quality Verification
- [x] 5.1 Create `tests/unit/test_support_services.py` testing `ClusterService`, `NodeService`, `StorageService`, and `TaskService` logic with `respx` mocks.
- [x] 5.2 Create `tests/unit/test_support_tools.py` testing MCP tools, resources, and prompt execution across support domains.
- [x] 5.3 Execute verification checks (`ruff check .`, `mypy src`, `pytest`).

## Review Workload Forecast
Primary Risk Level: Medium
Reviewer Focus Areas:
- Graceful error handling and status evaluation (`healthy`, `degraded`, `critical`) during offline node states.
- Resource URI route parsing (`cluster://...`, `node://...`, `storage://...`) and schema consistency.
- Large payload control via log line truncation and resource listing pagination/filtering.
Estimated Review Effort: 25-35 minutes
