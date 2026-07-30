# vm-domain-core Specification

## Intent
Define specifications for the `vm-domain-core` capability, encompassing QEMU/KVM virtual machine data models, Proxmox client QEMU API endpoints, `VmService` domain business logic, and FastMCP tools, resources, and prompts integration.

## Requirements

### Requirement 1: Strong Domain and Shared Data Models
The data model layer MUST define strongly typed Pydantic models for VM entities, parameters, and operation results.
- `src/proxmox_mcp/models/shared.py` MUST define `OperationResult`, `NodeReference`, `VmReference`, and `PaginationParams`.
- `src/proxmox_mcp/models/vm.py` MUST define `VmInfo`, `VmStatus`, `VmConfig`, `VmCreateParams`, `VmCloneParams`, `VmResizeParams`, `VmMoveDiskParams`, `VmSnapshotParams`, and `VmSnapshotInfo`.
- All models MUST perform strict input validation and field type enforcement.

### Requirement 2: ProxmoxClient QEMU Endpoints
The `ProxmoxClient` HTTP client MUST implement raw REST API methods for QEMU virtual machine operations under `/api2/json/nodes/{node}/qemu/{vmid}`.
- `ProxmoxClient` MUST provide endpoints for VM lifecycle (`create_vm`, `get_vm_status`, `get_vm_config`, `update_vm_config`, `delete_vm`, `start_vm`, `stop_vm`, `shutdown_vm`, `reboot_vm`, `pause_vm`, `resume_vm`, `suspend_vm`).
- `ProxmoxClient` MUST provide endpoints for VM cloning, migration, conversion (`clone_vm`, `migrate_vm`, `template_vm`).
- `ProxmoxClient` MUST provide endpoints for disk and snapshot management (`resize_vm_disk`, `move_vm_disk`, `list_vm_snapshots`, `create_vm_snapshot`, `rollback_vm_snapshot`, `delete_vm_snapshot`).
- Asynchronous actions MUST return the task UPID issued by Proxmox VE.

### Requirement 3: VmService Business Logic and Security Gating
The `VmService` component MUST encapsulate Proxmox QEMU client endpoints, applying audit logging and safety controls.
- `VmService` MUST validate parameter constraints prior to calling `ProxmoxClient`.
- `VmService` MUST enforce permission checks and require explicit `confirm=true` for destructive actions (`stop_vm`, `delete_vm`).
- `VmService` MUST return `OperationResult` objects containing operation status, target identifiers, and tracking task UPIDs.

### Requirement 4: FastMCP VM Tools, Resources, and Prompts
The FastMCP layer MUST expose VM capabilities as tools, resources, and prompts registered in the server.
- `src/proxmox_mcp/domains/vm/tools.py` MUST register tools for VM lifecycle, hardware configuration, disk modifications, and snapshot operations.
- `src/proxmox_mcp/domains/vm/resources.py` MUST expose URI resources for VM status (`vm://{node}/{vmid}/status`) and VM config (`vm://{node}/{vmid}/config`).
- `src/proxmox_mcp/domains/vm/prompts.py` MUST expose interactive prompt templates for VM workflows.
- `src/proxmox_mcp/main.py` MUST register all VM tools, resources, and prompts upon server initialization.

## Scenarios

### Scenario 1: VM Creation and Parameter Validation
- Given a `VmCreateParams` request with node `pve1`, vmid `100`, memory `2048`, cores `2`
- When `VmService.create_vm` is invoked
- Then `VmService` MUST validate parameters and send a POST request to Proxmox VE
- And return an `OperationResult` containing `status="pending"` and the returned task UPID.

### Scenario 2: Destructive Stop Gating
- Given a running VM `100` on node `pve1`
- When `VmService.stop_vm` is invoked with `confirm=False`
- Then `VmService` MUST raise a `ConfirmationRequiredError` and MUST NOT send a stop request to Proxmox VE
- And an audit record of the unconfirmed action MUST be logged.

### Scenario 3: FastMCP Resource Query
- Given a registered FastMCP resource URI `vm://pve1/100/status`
- When an MCP client queries the resource
- Then the handler MUST call `VmService.get_vm_status("pve1", 100)`
- And return the formatted JSON representation of `VmStatus`.

### Scenario 4: VM Snapshot Lifecycle
- Given VM `100` on node `pve1`
- When `VmService.create_snapshot` is called with snapshot name `snap1`
- Then `ProxmoxClient.create_vm_snapshot` MUST execute
- And subsequent call to `list_snapshots` MUST include `snap1` in the returned `VmSnapshotInfo` list.
