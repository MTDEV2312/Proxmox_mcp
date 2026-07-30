"""LXC Container models for Proxmox MCP."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LxcFeaturesConfig(BaseModel):
    """Configuration for LXC container features."""

    nesting: bool | None = Field(default=None, description="Enable nesting for nested containers/Docker")
    keyctl: bool | None = Field(default=None, description="Enable keyctl system call")
    fuse: bool | None = Field(default=None, description="Enable FUSE filesystems")
    mknod: bool | None = Field(default=None, description="Allow mknod system call")
    mount: str | None = Field(default=None, description="Allowed filesystem mount types (e.g. 'nfs;cifs')")


class LxcMountPointConfig(BaseModel):
    """Configuration for LXC mount points (mp0..mp99)."""

    model_config = ConfigDict(populate_by_name=True)

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="Container ID")
    volume: str | None = Field(default=None, description="Volume ID or host path")
    mp: str = Field(description="Mount point path inside container (e.g., '/mnt/data')")
    size: str | None = Field(default=None, description="Volume capacity size (e.g., '10G')")
    storage: str | None = Field(default=None, description="Target storage pool name")
    backup: bool | None = Field(default=None, description="Include in container backups")
    read_only: bool | None = Field(
        default=None,
        validation_alias="ro",
        serialization_alias="ro",
        description="Mount as read-only",
    )
    shared: bool | None = Field(default=None, description="Mark volume as shared")
    replicate: bool | None = Field(default=None, description="Enable replication for volume")


LxcMountPoint = LxcMountPointConfig  # Alias for model consistency


class LxcNetworkConfig(BaseModel):
    """Configuration for LXC network interface (net0..net31)."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="Container ID")
    net_id: str = Field(default="net0", description="Network interface slot key")
    name: str = Field(default="eth0", description="Interface name inside container")
    bridge: str = Field(default="vmbr0", description="Host bridge interface")
    hwaddr: str | None = Field(default=None, description="MAC address")
    ip: str | None = Field(default="dhcp", description="IPv4 address specification or 'dhcp'")
    ip6: str | None = Field(default=None, description="IPv6 address specification")
    gw: str | None = Field(default=None, description="IPv4 default gateway")
    gw6: str | None = Field(default=None, description="IPv6 default gateway")
    tag: int | None = Field(default=None, ge=1, le=4094, description="VLAN tag")
    firewall: bool | None = Field(default=None, description="Enable firewall rules")
    rate: float | None = Field(default=None, description="Bandwidth rate limit in MB/s")


class LxcResourcesConfig(BaseModel):
    """Configuration for LXC CPU and Memory resources."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="Container ID")
    memory: int | None = Field(default=None, ge=16, description="RAM memory size in MB")
    swap: int | None = Field(default=None, ge=0, description="Swap memory size in MB")
    cores: int | None = Field(default=None, ge=1, le=128, description="Number of CPU cores")
    cpulimit: float | None = Field(default=None, ge=0.0, description="CPU usage limit ratio")
    cpuweight: int | None = Field(default=None, ge=8, le=500000, description="CPU weight allocation")


class LxcCreateParams(BaseModel):
    """Parameters for creating a new LXC container."""

    node: str = Field(description="Proxmox node name")
    vmid: int | None = Field(default=None, ge=1, description="Container ID (auto-assigned if omitted)")
    ostemplate: str = Field(description="OS template volume or file path")
    hostname: str | None = Field(default=None, description="Container hostname")
    name: str | None = Field(default=None, description="Alias for container hostname")
    memory: int = Field(default=512, ge=16, description="RAM memory size in MB")
    swap: int = Field(default=512, ge=0, description="Swap memory size in MB")
    cores: int = Field(default=1, ge=1, le=128, description="Number of CPU cores")
    storage: str = Field(default="local-lvm", description="Target storage pool for rootfs")
    disk_size: str | None = Field(default="8G", description="Rootfs disk capacity (e.g. '8G')")
    rootfs: str | None = Field(default=None, description="Explicit rootfs specification string")
    unprivileged: bool = Field(
        default=True,
        description="Enforce root isolation by running container unprivileged",
    )
    net0: str = Field(
        default="name=eth0,bridge=vmbr0,ip=dhcp",
        description="Network adapter 0 configuration",
    )
    password: str | None = Field(default=None, description="Root password")
    ssh_public_keys: str | None = Field(default=None, description="Public SSH keys for root user")
    features: str | dict[str, Any] | LxcFeaturesConfig | None = Field(
        default=None, description="Container feature flags"
    )
    nameserver: str | None = Field(default=None, description="DNS nameserver addresses")
    searchdomain: str | None = Field(default=None, description="DNS search domain")
    start: bool = Field(default=False, description="Auto-start container after creation")
    protection: bool | None = Field(default=None, description="Enable deletion protection flag")
    tags: str | None = Field(default=None, description="Semicolon-separated tags")
    description: str | None = Field(default=None, description="Container description notes")


class LxcCloneParams(BaseModel):
    """Parameters for cloning an LXC container or template."""

    node: str = Field(description="Source container node name")
    vmid: int = Field(ge=1, description="Source LXC ID")
    newid: int = Field(ge=1, description="Target new LXC ID")
    hostname: str | None = Field(default=None, description="New container hostname")
    name: str | None = Field(default=None, description="Alias for new container hostname")
    target: str | None = Field(default=None, description="Target node for cross-node cloning")
    full: bool = Field(
        default=True, description="True for full clone, False for linked clone"
    )
    storage: str | None = Field(default=None, description="Target storage pool for full clone")
    snapname: str | None = Field(default=None, description="Source snapshot name")


class LxcResizeParams(BaseModel):
    """Parameters for extending disk capacity of an LXC container."""

    node: str = Field(description="Proxmox node name")
    vmid: int = Field(ge=1, description="Container ID")
    disk: str = Field(default="rootfs", description="Disk device key (e.g. 'rootfs', 'mp0')")
    size: str = Field(description="Size increment or absolute target size (e.g., '+10G', '20G')")


class LxcSnapshotParams(BaseModel):
    """Parameters for creating an LXC container snapshot."""

    node: str = Field(description="Proxmox node name")
    vmid: int = Field(ge=1, description="Container ID")
    snapname: str = Field(
        min_length=1,
        max_length=256,
        pattern=r"^[a-zA-Z0-9_\-]+$",
        description="Snapshot identifier name",
    )
    description: str | None = Field(default=None, description="Snapshot description notes")


class LxcSnapshotInfo(BaseModel):
    """Model representing snapshot metadata for LXC container."""

    name: str = Field(description="Snapshot name")
    description: str | None = Field(default=None, description="Snapshot description")
    snaptime: int | None = Field(default=None, description="Unix timestamp of creation")
    parent: str | None = Field(default=None, description="Parent snapshot name if nested")


LxcSnapshot = LxcSnapshotInfo  # Alias for model consistency


class LxcInfo(BaseModel):
    """Summary overview information model for an LXC container."""

    vmid: int = Field(description="Container ID")
    name: str | None = Field(default=None, description="Container display name / hostname")
    status: str | None = Field(default=None, description="Current execution state")
    node: str = Field(description="Host node location")
    cpu: float | None = Field(default=None, description="CPU utilization ratio (0.0 - 1.0)")
    cpus: int | None = Field(default=None, description="Total assigned CPU cores")
    mem: int | None = Field(default=None, description="Current RAM usage in bytes")
    maxmem: int | None = Field(default=None, description="Maximum allocated RAM in bytes")
    swap: int | None = Field(default=None, description="Current Swap usage in bytes")
    maxswap: int | None = Field(default=None, description="Maximum allocated Swap in bytes")
    disk: int | None = Field(default=None, description="Disk space usage in bytes")
    maxdisk: int | None = Field(default=None, description="Maximum allocated disk in bytes")
    uptime: int | None = Field(default=None, description="Runtime uptime in seconds")
    template: int | bool | None = Field(default=None, description="Flag indicating if container is template")
    tags: str | None = Field(default=None, description="Assigned tags")
    type: str | None = Field(default="lxc", description="Resource type identifier")
    lock: str | None = Field(default=None, description="Container lock status if busy")


class LxcStatus(BaseModel):
    """Detailed runtime status model for an LXC container."""

    vmid: int = Field(description="Container ID")
    name: str | None = Field(default=None, description="Container display name / hostname")
    status: str = Field(description="Execution status string ('running', 'stopped', etc.)")
    node: str = Field(description="Host node name")
    cpu: float | None = Field(default=None, description="Current CPU usage ratio")
    cpus: int | None = Field(default=None, description="Assigned CPU core count")
    mem: int | None = Field(default=None, description="Current RAM byte usage")
    maxmem: int | None = Field(default=None, description="Maximum RAM byte capacity")
    swap: int | None = Field(default=None, description="Current Swap byte usage")
    maxswap: int | None = Field(default=None, description="Maximum Swap byte capacity")
    disk: int | None = Field(default=None, description="Current disk byte usage")
    maxdisk: int | None = Field(default=None, description="Maximum disk byte capacity")
    uptime: int | None = Field(default=None, description="Uptime in seconds")
    netin: int | None = Field(default=None, description="Network inbound bytes")
    netout: int | None = Field(default=None, description="Network outbound bytes")
    diskread: int | None = Field(default=None, description="Total disk bytes read")
    diskwrite: int | None = Field(default=None, description="Total disk bytes written")
    pid: int | None = Field(default=None, description="LXC container init PID on node")
    lock: str | None = Field(default=None, description="Lock status string")


class LxcConfig(BaseModel):
    """Detailed configuration properties model for an LXC container."""

    vmid: int | None = Field(default=None, description="Container ID")
    hostname: str | None = Field(default=None, description="Container hostname")
    name: str | None = Field(default=None, description="Alias for hostname")
    ostype: str | None = Field(default=None, description="OS distribution type (e.g. 'ubuntu')")
    arch: str | None = Field(default="amd64", description="Architecture")
    unprivileged: bool | int | None = Field(default=True, description="Unprivileged container status")
    features: dict[str, Any] | str | LxcFeaturesConfig | None = Field(
        default=None, description="Configured LXC feature flags"
    )
    memory: int | None = Field(default=None, description="RAM size in MB")
    swap: int | None = Field(default=None, description="Swap size in MB")
    cores: int | None = Field(default=None, description="Assigned CPU core count")
    cpulimit: float | None = Field(default=None, description="CPU quota ratio limit")
    cpuweight: int | None = Field(default=None, description="CPU weight allocation")
    rootfs: str | dict[str, Any] | None = Field(default=None, description="Root filesystem spec")
    mount_points: dict[str, Any] = Field(
        default_factory=dict, description="Configured mount points dictionary"
    )
    networks: dict[str, Any] = Field(
        default_factory=dict, description="Configured network interfaces dictionary"
    )
    nameserver: str | None = Field(default=None, description="DNS nameserver addresses")
    searchdomain: str | None = Field(default=None, description="DNS search domain")
    description: str | None = Field(default=None, description="Container notes and description")
    tags: str | None = Field(default=None, description="Semicolon-separated tags")
    protection: bool | None = Field(default=None, description="Deletion protection flag")
    onboot: bool | None = Field(default=None, description="Auto-start on node boot")
    startup: str | None = Field(default=None, description="Startup sequence configuration")
    extra: dict[str, Any] = Field(
        default_factory=dict, description="Unrecognized or raw PVE config key-values"
    )
