# lxc-domain-core Specification

## Intent
Define specifications for the `lxc-domain-core` capability, encompassing LXC container data models, Proxmox client LXC API endpoints, `LxcService` domain business logic, and FastMCP tools, resources, and prompts integration.

## Requirements

### Requirement 1: LXC Data Models
The data model layer MUST define strongly typed Pydantic models for LXC entities, configuration, and operation parameters in `src/proxmox_mcp/models/lxc.py`.
- `LxcCreateParams` MUST default `unprivileged` to `True` to enforce root isolation on host nodes.
- Models MUST include `LxcInfo`, `LxcStatus`, `LxcConfig`, `LxcCreateParams`, `LxcCloneParams`, `LxcResizeParams`, `LxcSnapshotParams`, `LxcSnapshotInfo`, and `LxcMountPoint`.
- Field types, network interfaces, features (nesting, keyctl), and mount point structures MUST be strictly validated.

### Requirement 2: ProxmoxClient LXC REST API Endpoints
The `ProxmoxClient` HTTP client MUST implement raw REST API methods for LXC container operations under `/api2/json/nodes/{node}/lxc/{vmid}`.
- `ProxmoxClient` MUST provide methods for container lifecycle (`list_containers`, `get_container_status`, `get_container_config`, `update_container_config`, `create_container`, `delete_container`, `start_container`, `stop_container`, `shutdown_container`, `restart_container`).
- `ProxmoxClient` MUST provide methods for container cloning, conversion, disk resizing (`clone_container`, `template_container`, `resize_container_disk`).
- `ProxmoxClient` MUST provide methods for snapshot operations (`list_container_snapshots`, `create_container_snapshot`, `rollback_container_snapshot`, `delete_container_snapshot`).
- Asynchronous container operations MUST return the task UPID issued by Proxmox VE.

### Requirement 3: LxcService Business Logic and Security Controls
The `LxcService` component in `src/proxmox_mcp/services/lxc_service.py` MUST encapsulate `ProxmoxClient` LXC endpoints with validation, feature management, mount point handling, and security gating.
- `LxcService` MUST enforce explicit `confirm=True` and ADMIN authorization for destructive operations (`delete_container`, `stop_container`, `shutdown_container`, `restart_container`, `remove_bind_mount`, `rollback_container_snapshot`, `delete_container_snapshot`).
- `LxcService` MUST support helper operations for container features (nesting, keyctl), hostnames, DNS settings, rootfs resizing, and bind mounts.
- All operations MUST return `OperationResult` containing operation status, target container identifiers, and task UPIDs.

### Requirement 4: FastMCP LXC Tools, Resources, and Prompts
The FastMCP layer MUST expose LXC capabilities as tools, resources, and prompts registered in the server.
- `src/proxmox_mcp/domains/lxc/tools.py` MUST register tools for LXC lifecycle, configuration, features, bind mounts, and snapshots.
- `src/proxmox_mcp/domains/lxc/resources.py` MUST expose URI resources for container status (`lxc://{node}/{vmid}/status`) and config (`lxc://{node}/{vmid}/config`).
- `src/proxmox_mcp/domains/lxc/prompts.py` MUST provide interactive prompts for container creation and troubleshooting.
- `src/proxmox_mcp/main.py` MUST register all LXC tools, resources, and prompts during server startup.

## Scenarios

### Scenario 1: Unprivileged Container Creation
- Given an `LxcCreateParams` request with node `pve1`, vmid `200`, and default `unprivileged=True`
- When `LxcService.create_container` is invoked
- Then `LxcService` MUST validate parameters and issue a POST request to Proxmox VE
- And return an `OperationResult` with `status="pending"` and task UPID.

### Scenario 2: Unconfirmed Container Deletion Gating
- Given an existing LXC container `200` on node `pve1`
- When `LxcService.delete_container` is invoked with `confirm=False`
- Then `LxcService` MUST raise a `ConfirmationRequiredError` and MUST NOT call Proxmox VE API.

### Scenario 3: FastMCP LXC Status Resource Retrieval
- Given registered FastMCP resource URI `lxc://pve1/200/status`
- When an MCP client reads the resource
- Then the handler MUST call `LxcService.get_status("pve1", 200)`
- And return the formatted JSON representation of `LxcStatus`.

### Scenario 4: LXC Snapshot Management
- Given container `200` on node `pve1`
- When `LxcService.create_snapshot` is called with snapshot name `backup-snap`
- Then `ProxmoxClient.create_container_snapshot` MUST execute
- And subsequent call to `list_snapshots` MUST include `backup-snap`.
