"""QEMU Virtual Machine models for Proxmox MCP."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class VmCpuConfig(BaseModel):
    """Configuration for VM CPU resources."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="VM ID")
    cores: int = Field(ge=1, le=128, description="Number of CPU cores per socket")
    sockets: int = Field(default=1, ge=1, le=255, description="Number of CPU sockets")
    cpu: str = Field(default="host", description="Emulated CPU type")
    numa: bool | None = Field(default=None, description="Enable NUMA support")
    vcpus: int | None = Field(default=None, ge=1, description="Number of hotplugged vCPUs")


class VmMemoryConfig(BaseModel):
    """Configuration for VM RAM memory resources."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="VM ID")
    memory: int = Field(ge=16, description="Memory size in MB")
    ballooning: bool | None = Field(default=None, description="Enable RAM ballooning")
    hugepages: str | None = Field(
        default=None, description="Hugepages setting ('any', '2048', '1048576')"
    )


class VmDiskConfig(BaseModel):
    """Configuration for VM Virtual Disk creation."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="VM ID")
    storage: str = Field(description="Target storage pool name")
    size: str = Field(description="Disk capacity size (e.g., '32G')")
    type: str = Field(default="scsi", description="Bus type ('scsi', 'virtio', 'ide', 'sata')")
    cache: str | None = Field(default=None, description="Cache mode")
    discard: bool | None = Field(default=None, description="Enable TRIM/discard")
    iothread: bool | None = Field(default=None, description="Enable dedicated IO thread")
    ssd: bool | None = Field(default=None, description="Emulate SSD drive")
    backup: bool | None = Field(default=None, description="Include in backups")


class VmCloudInitConfig(BaseModel):
    """Configuration options for Cloud-Init automation."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="VM ID")
    ciuser: str | None = Field(default=None, description="Default administrative user")
    cipassword: str | None = Field(default=None, description="User account password")
    sshkeys: str | None = Field(default=None, description="Public SSH keys (URL-encoded or string)")
    ipconfig0: str | None = Field(default=None, description="Network interface 0 IP configuration")
    ipconfig1: str | None = Field(default=None, description="Network interface 1 IP configuration")
    nameserver: str | None = Field(default=None, description="DNS server addresses")
    searchdomain: str | None = Field(default=None, description="DNS search domain")
    cicustom: str | None = Field(default=None, description="Custom cloud-init file specifications")
    ciupgrade: bool | None = Field(default=None, description="Upgrade packages on initial boot")
    citype: str | None = Field(
        default=None, description="Cloud-init format ('nocloud' or 'configdrive2')"
    )


class VmCreateParams(BaseModel):
    """Parameters for creating a new QEMU virtual machine."""

    node: str = Field(description="Proxmox node name")
    vmid: int | None = Field(default=None, ge=1, description="VM ID (auto-assigned if omitted)")
    name: str = Field(min_length=1, description="Virtual Machine display name")
    memory: int = Field(default=2048, ge=16, description="RAM memory size in MB")
    cores: int = Field(default=2, ge=1, le=128, description="Number of CPU cores")
    sockets: int = Field(default=1, ge=1, le=255, description="Number of CPU sockets")
    cpu: str = Field(default="host", description="CPU emulation model")
    ostype: str | None = Field(default=None, description="Guest OS type (e.g., 'l26', 'win11')")
    net0: str = Field(
        default="virtio,bridge=vmbr0", description="Network adapter 0 configuration"
    )
    scsihw: str = Field(
        default="virtio-scsi-pci", description="SCSI controller hardware type"
    )
    scsi0: str | None = Field(default=None, description="Primary SCSI disk specification")
    ide2: str | None = Field(default=None, description="IDE bus 2 drive (CD-ROM or Cloud-Init)")
    boot: str | None = Field(default=None, description="Boot order configuration string")
    bios: str | None = Field(default=None, description="BIOS type ('seabios' or 'ovmf')")
    efidisk0: str | None = Field(default=None, description="EFI disk specification for UEFI")
    tpmstate0: str | None = Field(default=None, description="TPM state storage specification")
    tpm0: str | None = Field(default=None, description="Emulated TPM version (e.g., 'v2.0')")
    agent: str | None = Field(default=None, description="QEMU Guest Agent configuration")
    tags: str | None = Field(default=None, description="Semicolon-separated tags")
    protection: bool | None = Field(default=None, description="Enable deletion protection flag")
    startup: str | None = Field(default=None, description="Startup/shutdown behavior order")
    watchdog: str | None = Field(default=None, description="Hardware watchdog device options")
    description: str | None = Field(default=None, description="Free-form markdown description")


class VmCloneParams(BaseModel):
    """Parameters for cloning a virtual machine or template."""

    node: str = Field(description="Source template node name")
    vmid: int = Field(ge=1, description="Source VM ID")
    newid: int = Field(ge=1, description="Target new VM ID")
    name: str | None = Field(default=None, description="New VM display name")
    target: str | None = Field(default=None, description="Target node for cross-node cloning")
    full: bool = Field(
        default=True, description="True for full clone, False for linked clone"
    )
    storage: str | None = Field(default=None, description="Target storage pool for full clones")


class VmMigrateParams(BaseModel):
    """Parameters for migrating a VM between cluster nodes."""

    node: str = Field(description="Source node name")
    vmid: int = Field(ge=1, description="Target VM ID")
    target: str = Field(description="Destination node name")
    online: bool = Field(default=True, description="Enable live migration without downtime")
    with_local_disks: bool = Field(
        default=False, description="Enable migration of non-shared local disk storage"
    )
    storage: str | None = Field(
        default=None, description="Target storage pool for local disk migration"
    )


class VmResizeParams(BaseModel):
    """Parameters for extending disk capacity of a VM."""

    node: str = Field(description="Proxmox node name")
    vmid: int = Field(ge=1, description="VM ID")
    disk: str = Field(description="Disk device key (e.g., 'scsi0', 'virtio0')")
    size: str = Field(description="Size increment or absolute target size (e.g., '+10G', '50G')")


VmDiskResize = VmResizeParams  # Alias for backward compatibility / docs match


class VmMoveDiskParams(BaseModel):
    """Parameters for moving a VM disk to a different storage pool."""

    node: str = Field(description="Proxmox node name")
    vmid: int = Field(ge=1, description="VM ID")
    disk: str = Field(description="Disk device key (e.g., 'scsi0')")
    storage: str = Field(description="Destination storage pool name")
    target_storage: str | None = Field(
        default=None, description="Alias for storage destination"
    )
    delete: bool = Field(
        default=True, description="Delete original disk volume after successful move"
    )


class VmSnapshotParams(BaseModel):
    """Parameters for creating a VM snapshot."""

    node: str = Field(description="Proxmox node name")
    vmid: int = Field(ge=1, description="VM ID")
    snapname: str = Field(
        min_length=1,
        max_length=256,
        pattern=r"^[a-zA-Z0-9_\-]+$",
        description="Snapshot identifier name",
    )
    description: str | None = Field(default=None, description="Snapshot notes and description")
    vmstate: bool = Field(
        default=False, description="Include RAM memory dump state in snapshot"
    )


SnapshotCreateParams = VmSnapshotParams  # Alias for docs match


class VmSnapshotInfo(BaseModel):
    """Model representing snapshot metadata."""

    name: str = Field(description="Snapshot name")
    description: str | None = Field(default=None, description="Snapshot description")
    vmstate: int | bool | None = Field(
        default=None, description="Whether snapshot includes RAM state"
    )
    snaptime: int | None = Field(default=None, description="Unix timestamp of snapshot creation")
    parent: str | None = Field(default=None, description="Parent snapshot name if nested")


VmSnapshot = VmSnapshotInfo  # Alias for docs match


class VmInfo(BaseModel):
    """Summary overview information model for a QEMU VM."""

    vmid: int = Field(description="VM ID")
    name: str | None = Field(default=None, description="VM display name")
    status: str | None = Field(
        default=None, description="Current runtime execution state"
    )
    node: str = Field(description="Host node location")
    cpu: float | None = Field(default=None, description="CPU utilization ratio (0.0 - 1.0)")
    cpus: int | None = Field(default=None, description="Total assigned vCPUs")
    mem: int | None = Field(default=None, description="Current RAM usage in bytes")
    maxmem: int | None = Field(default=None, description="Maximum allocated RAM in bytes")
    disk: int | None = Field(default=None, description="Disk space usage in bytes")
    maxdisk: int | None = Field(default=None, description="Maximum allocated disk in bytes")
    uptime: int | None = Field(default=None, description="Runtime uptime in seconds")
    template: int | bool | None = Field(default=None, description="Flag indicating if VM is a template")
    tags: str | None = Field(default=None, description="Assigned tags")
    protection: bool | None = Field(default=None, description="Deletion protection flag")


class VmStatus(BaseModel):
    """Detailed runtime status model for a QEMU VM."""

    vmid: int = Field(description="VM ID")
    name: str | None = Field(default=None, description="VM display name")
    status: str = Field(description="Execution status string ('running', 'stopped', etc.)")
    node: str = Field(description="Host node name")
    cpu: float | None = Field(default=None, description="Current CPU usage ratio")
    cpus: int | None = Field(default=None, description="Assigned vCPU count")
    mem: int | None = Field(default=None, description="Current RAM byte usage")
    maxmem: int | None = Field(default=None, description="Maximum RAM byte capacity")
    disk: int | None = Field(default=None, description="Current disk byte usage")
    maxdisk: int | None = Field(default=None, description="Maximum disk byte capacity")
    uptime: int | None = Field(default=None, description="Uptime in seconds")
    netin: int | None = Field(default=None, description="Network inbound bytes")
    netout: int | None = Field(default=None, description="Network outbound bytes")
    diskread: int | None = Field(default=None, description="Total disk bytes read")
    diskwrite: int | None = Field(default=None, description="Total disk bytes written")
    qmpstatus: str | None = Field(default=None, description="QEMU QMP status")
    pid: int | None = Field(default=None, description="QEMU process PID on node")


class VmConfig(BaseModel):
    """Detailed configuration properties model for a QEMU VM."""

    vmid: int | None = Field(default=None, description="VM ID")
    name: str | None = Field(default=None, description="VM display name")
    cores: int | None = Field(default=None, description="Assigned CPU cores count")
    sockets: int | None = Field(default=None, description="Assigned CPU sockets count")
    cpu: str | None = Field(default=None, description="Emulated CPU model")
    numa: bool | int | None = Field(default=None, description="NUMA configuration")
    vcpus: int | None = Field(default=None, description="Hotplug vCPU count")
    memory: int | None = Field(default=None, description="RAM size in MB")
    ballooning: int | None = Field(default=None, description="Ballooning RAM allocation")
    hugepages: str | None = Field(default=None, description="Hugepages configuration")
    boot: str | None = Field(default=None, description="Boot order configuration")
    bios: str | None = Field(default=None, description="Firmware type ('seabios' or 'ovmf')")
    disks: dict[str, Any] = Field(
        default_factory=dict, description="Configured disk drives dictionary"
    )
    networks: dict[str, Any] = Field(
        default_factory=dict, description="Configured network adapters dictionary"
    )
    ciuser: str | None = Field(default=None, description="Cloud-init user")
    ipconfig0: str | None = Field(default=None, description="Cloud-init IP config 0")
    sshkeys: str | None = Field(default=None, description="Cloud-init SSH public keys")
    agent: str | None = Field(default=None, description="QEMU Guest Agent configuration")
    tags: str | None = Field(default=None, description="Semicolon separated tags")
    protection: bool | None = Field(default=None, description="Deletion protection flag")
    startup: str | None = Field(default=None, description="Startup and shutdown sequence")
    watchdog: str | None = Field(default=None, description="Watchdog device config")
    description: str | None = Field(default=None, description="VM notes and description")
    extra: dict[str, Any] = Field(
        default_factory=dict, description="Unrecognized or raw PVE config key-values"
    )
