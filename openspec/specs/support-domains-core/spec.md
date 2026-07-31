# support-domains-core Specification

## Intent
Define specifications for the `support-domains-core` capability, encompassing data models, Proxmox HTTP endpoints, service logic, and FastMCP tools, resources, and prompts for Cluster, Node, Storage, and Task domains.

## Requirements

### Requirement 1: Support Domain Data Models
The data model layer MUST define strongly typed Pydantic models for Cluster, Node, Storage, and Task entities in `src/proxmox_mcp/models/`.
- `ClusterStatus`, `ClusterResource`, and `ClusterHealthSummary` MUST model cluster topology, quorum status, and aggregated node/VM metrics in `cluster.py`.
- `NodeInfo`, `NodeStatus`, and `NodeNetwork` MUST model node resources, capacity, system uptime, versions, and network interfaces in `nodes.py`.
- `StorageInfo` and `StorageContent` MUST model storage pool capabilities, total/used bytes, and item content types in `storage.py`.
- `TaskInfo` and `TaskLogEntry` MUST model async process UPIDs, task state, user actions, and output lines in `tasks.py`.

### Requirement 2: ProxmoxClient Support REST API Endpoints
The `ProxmoxClient` HTTP client MUST implement REST API methods for support domains in `src/proxmox_mcp/infrastructure/client.py`.
- `ProxmoxClient` MUST provide methods for cluster queries (`get_cluster_status`, `get_cluster_resources`, `get_cluster_tasks`).
- `ProxmoxClient` MUST provide methods for node queries (`list_nodes`, `get_node_status`, `get_node_network`, `get_node_storage`).
- `ProxmoxClient` MUST provide methods for storage queries (`list_storage`, `get_storage_status`, `get_storage_content`).
- `ProxmoxClient` MUST provide methods for task operations (`list_tasks`, `get_task_status`, `get_task_log`).

### Requirement 3: Support Domain Services Business Logic
The service layer MUST encapsulate `ProxmoxClient` API calls with composite health aggregation, data normalization, and filtering logic.
- `ClusterService` in `src/proxmox_mcp/services/cluster_service.py` MUST calculate overall cluster health status (`healthy`, `degraded`, `critical`) based on node online status and quorum availability.
- `NodeService` in `src/proxmox_mcp/services/node_service.py` MUST handle node offline exceptions gracefully during composite resource queries.
- `StorageService` in `src/proxmox_mcp/services/storage_service.py` MUST filter storage pools by node and content type (`images`, `iso`, `vztmpl`, `backup`).
- `TaskService` in `src/proxmox_mcp/services/task_service.py` MUST support task filtering by UPID, node, status, and user, with log line truncation.

### Requirement 4: FastMCP Integration and Registration
The FastMCP layer MUST expose support domain tools, resources, and prompts registered in `src/proxmox_mcp/main.py`.
- MCP tools MUST expose read-only operations: `cluster_health`, `cluster_resources`, `list_nodes`, `node_status`, `list_storage`, `storage_content`, `storage_status`, `recent_tasks`, `task_status`.
- MCP resources MUST expose read URIs: `cluster://summary`, `cluster://health`, `node://{node}/status`, `node://{node}/storage`, `storage://{node}/summary`.
- Prompts MUST provide interactive guidance for cluster diagnostics and storage inspection under `src/proxmox_mcp/domains/`.
- `src/proxmox_mcp/main.py` MUST register all tools, resources, and prompts from `domains/cluster/`, `domains/nodes/`, `domains/storage/`, and `domains/tasks/` during server initialization.

## Scenarios

### Scenario 1: Cluster Health Summary Aggregation
- Given a 3-node Proxmox cluster with 1 node offline and active quorum
- When `ClusterService.get_health()` is invoked
- Then `ClusterService` MUST aggregate node metrics and return `ClusterHealthSummary` with `overall_status="degraded"` and `quorate=True`.

### Scenario 2: Node Status Query via Resource URI
- Given registered resource URI `node://pve1/status`
- When an MCP client reads the resource URI
- Then the resource handler MUST call `NodeService.get_status("pve1")`
- And return the JSON-formatted representation of `NodeStatus`.

### Scenario 3: Filtered Storage Content Listing
- Given storage pool `local-lvm` on node `pve1` containing ISOs and container templates
- When `StorageService.get_content("local-lvm", node="pve1", content_type="iso")` is called
- Then `StorageService` MUST request content from `ProxmoxClient`
- And return only items matching `content_type="iso"`.

### Scenario 4: Task Status Tracking by UPID
- Given an asynchronous task UPID `UPID:pve1:00001234:00005678:64B0A123:qmstart:100:root@pam:`
- When `TaskService.get_task_status("pve1", upid)` is invoked
- Then `TaskService` MUST query `ProxmoxClient` for task status
- And return `TaskInfo` containing `status="stopped"` and `exitstatus="OK"`.
