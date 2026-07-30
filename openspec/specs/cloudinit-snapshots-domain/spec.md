# cloudinit-snapshots-domain Specification

## Intent
Define specifications for the `cloudinit-snapshots-domain` capability, covering Cloud-Init configuration models, drive attachment and ISO regeneration in `VmService`, and full snapshot CRUD and rollback operations across both VM (`VmService`) and LXC (`LxcService`) domains, exposed via FastMCP tools, resources, and prompts.

## Requirements

### Requirement 1: Cloud-Init Models and Data Contracts
The data model layer MUST define strongly typed Pydantic models for Cloud-Init configuration in `src/proxmox_mcp/models/cloudinit.py`.
- `CloudInitConfig`, `CloudInitConfigUpdate`, `CloudInitDriveConfig`, and `SSHKeyModel` MUST validate cloud-init settings including user credentials, network configuration (IPv4/IPv6, gateway), DNS settings, and SSH public keys.
- Models MUST enforce RFC-compliant field formats and validation for IP addresses and SSH keys.

### Requirement 2: VmService Cloud-Init Management
The `VmService` MUST support Cloud-Init drive configuration and lifecycle operations for virtual machines.
- `VmService` MUST provide `configure_cloudinit`, `get_cloudinit_config`, and `regenerate_cloudinit_drive` methods.
- Configuring Cloud-Init MUST automatically inspect and attach a dedicated Cloud-Init drive (e.g., `ide2` set to `cloudinit` media) if one is not already attached.
- Modifying Cloud-Init settings MUST trigger drive ISO regeneration (`regenerate_cloudinit_drive`) via Proxmox VE API.

### Requirement 3: VM and LXC Snapshot CRUD and Rollback Workflows
The `VmService` and `LxcService` MUST provide complete snapshot lifecycle management for VMs and LXC containers.
- Both services MUST implement `list_snapshots`, `create_snapshot`, `delete_snapshot`, and `rollback_snapshot`.
- Snapshot rollback operations MUST require explicit `confirm=True` parameter gating to prevent accidental data loss or workload disruption.
- Destructive snapshot operations (deletion and rollback) MUST return `OperationResult` containing tracking UPIDs and audit details.

### Requirement 4: FastMCP Exposure and Server Registration
The FastMCP layer MUST expose Cloud-Init and snapshot capabilities as MCP tools, resources, and prompts.
- Cloud-Init configuration/regeneration tools and snapshot tools MUST be implemented in `src/proxmox_mcp/domains/vm/` and `src/proxmox_mcp/domains/lxc/`.
- Snapshot resources (`vm://{node}/{vmid}/snapshots`, `lxc://{node}/{vmid}/snapshots`) MUST expose existing snapshot trees.
- `src/proxmox_mcp/main.py` MUST register all newly introduced Cloud-Init and snapshot tools, resources, and prompts.

## Scenarios

### Scenario 1: Cloud-Init Configuration and Auto Drive Binding
- Given VM `100` on node `pve1` without a Cloud-Init drive attached
- When `VmService.configure_cloudinit` is invoked with `user="admin"` and SSH public key
- Then `VmService` MUST automatically attach a Cloud-Init drive on `ide2`
- And `VmService` MUST trigger `regenerate_cloudinit_drive` to generate the Cloud-Init ISO image on Proxmox VE.

### Scenario 2: Unconfirmed Snapshot Rollback Gating
- Given VM `100` on node `pve1` with snapshot `snap-before-update`
- When `VmService.rollback_snapshot` is called with `snap_name="snap-before-update"` and `confirm=False`
- Then `VmService` MUST raise a `ConfirmationRequiredError` and MUST NOT send a rollback request to Proxmox VE.

### Scenario 3: LXC Snapshot Deletion
- Given LXC container `200` on node `pve1` with snapshot `temp-backup`
- When `LxcService.delete_snapshot` is called with `snap_name="temp-backup"` and `confirm=True`
- Then `LxcService` MUST issue a snapshot deletion call to Proxmox VE API
- And return an `OperationResult` with `status="pending"` and the task UPID.

### Scenario 4: Querying Snapshot Resources via FastMCP
- Given registered snapshot resource URI `vm://pve1/100/snapshots`
- When an MCP client queries the resource
- Then the handler MUST call `VmService.list_snapshots("pve1", 100)`
- And return the formatted JSON snapshot tree structure.
