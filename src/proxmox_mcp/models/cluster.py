"""Cluster data models for Proxmox MCP."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ClusterStatus(BaseModel):
    """Model representing a single item from /cluster/status (cluster node or quorum metadata)."""

    model_config = ConfigDict(populate_by_name=True)

    id: str | None = Field(default=None, description="Item identifier")
    name: str | None = Field(default=None, description="Cluster or node name")
    type: str | None = Field(default=None, description="Status entry type (cluster, node)")
    nodes: int | None = Field(default=None, description="Number of nodes in cluster")
    quorate: bool | int | None = Field(default=None, description="Whether cluster has quorum")
    version: int | float | None = Field(default=None, description="Cluster configuration version")
    ip: str | None = Field(default=None, description="Node IP address")
    level: str | None = Field(default=None, description="Node level")
    local: bool | int | None = Field(default=None, description="Whether this node is the local node")
    online: bool | int | None = Field(default=None, description="Whether node is online")


class ClusterResource(BaseModel):
    """Model representing a single resource from /cluster/resources."""

    model_config = ConfigDict(populate_by_name=True)

    id: str = Field(description="Unique resource identifier (e.g. node/pve1, qemu/100)")
    type: str = Field(description="Resource type (node, qemu, lxc, storage, sdn, pool)")
    node: str | None = Field(default=None, description="Node hosting the resource")
    name: str | None = Field(default=None, description="Resource display name")
    status: str | None = Field(default=None, description="Runtime status (online, offline, running, stopped)")
    vmid: int | None = Field(default=None, description="VM or container ID if applicable")
    cpu: float | None = Field(default=None, description="Current CPU usage fraction")
    maxcpu: float | int | None = Field(default=None, description="Allocated CPU cores/count")
    mem: int | None = Field(default=None, description="Used memory bytes")
    maxmem: int | None = Field(default=None, description="Maximum allocated memory bytes")
    disk: int | None = Field(default=None, description="Used disk space bytes")
    maxdisk: int | None = Field(default=None, description="Maximum allocated disk space bytes")
    uptime: int | None = Field(default=None, description="Resource uptime in seconds")
    storage: str | None = Field(default=None, description="Storage pool identifier")
    plugstate: str | None = Field(default=None, description="Plug state")


class ClusterHealthSummary(BaseModel):
    """Aggregated health metrics and overall status of Proxmox cluster."""

    overall_status: str = Field(description="Aggregated health status: healthy, degraded, or critical")
    quorate: bool = Field(description="Quorum availability indicator")
    total_nodes: int = Field(default=0, description="Total node count")
    online_nodes: int = Field(default=0, description="Count of online nodes")
    offline_nodes: int = Field(default=0, description="Count of offline nodes")
    total_vms: int = Field(default=0, description="Total VM count across cluster")
    running_vms: int = Field(default=0, description="Count of running VMs")
    total_containers: int = Field(default=0, description="Total LXC container count across cluster")
    running_containers: int = Field(default=0, description="Count of running LXC containers")
    total_cpu_usage_pct: float = Field(default=0.0, description="Average CPU usage percentage across nodes")
    total_mem_usage_pct: float = Field(default=0.0, description="Average Memory usage percentage across nodes")
