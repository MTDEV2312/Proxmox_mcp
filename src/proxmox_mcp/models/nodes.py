"""Node data models for Proxmox MCP."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class NodeInfo(BaseModel):
    """Basic metadata for a Proxmox cluster node."""

    model_config = ConfigDict(populate_by_name=True)

    node: str = Field(description="Node name")
    status: str = Field(default="online", description="Node online status (online, offline)")
    cpu: float | None = Field(default=None, description="Current CPU utilization fraction")
    maxcpu: float | int | None = Field(default=None, description="Total CPU count")
    mem: int | None = Field(default=None, description="Used RAM bytes")
    maxmem: int | None = Field(default=None, description="Total RAM bytes")
    uptime: int | None = Field(default=None, description="Uptime in seconds")
    ssl_fingerprint: str | None = Field(default=None, description="SSL fingerprint")
    level: str | None = Field(default=None, description="Subscription level")
    id: str | None = Field(default=None, description="Node resource ID")


class NodeStatus(BaseModel):
    """Detailed runtime status and host hardware metrics for a node."""

    model_config = ConfigDict(populate_by_name=True)

    node: str = Field(description="Node name")
    status: str = Field(default="online", description="Node status")
    cpu: float | None = Field(default=None, description="CPU usage fraction")
    cpuinfo: dict[str, Any] | None = Field(default=None, description="Host CPU hardware information")
    memory: dict[str, Any] | None = Field(default=None, description="Memory details (total, used, free)")
    rootfs: dict[str, Any] | None = Field(default=None, description="Root filesystem details")
    swap: dict[str, Any] | None = Field(default=None, description="Swap storage details")
    uptime: int | None = Field(default=None, description="Uptime in seconds")
    kversion: str | None = Field(default=None, description="Linux kernel version")
    pveversion: str | None = Field(default=None, description="Proxmox VE package version")
    loadavg: list[Any] | None = Field(default=None, description="System load averages")
    wait: float | None = Field(default=None, description="I/O wait fraction")


class NodeNetwork(BaseModel):
    """Network interface details on a Proxmox node."""

    model_config = ConfigDict(populate_by_name=True)

    iface: str = Field(description="Interface name (e.g. eth0, vmbr0)")
    type: str = Field(description="Interface type (eth, bridge, bond, vlan, etc.)")
    active: bool | int | None = Field(default=None, description="Whether interface is active")
    autostart: bool | int | None = Field(default=None, description="Whether interface starts on boot")
    address: str | None = Field(default=None, description="IP address assigned to interface")
    netmask: str | None = Field(default=None, description="Network mask or prefix length")
    gateway: str | None = Field(default=None, description="Gateway IP address")
    bridge_ports: str | None = Field(default=None, description="Bridge ports attached if type is bridge")
    options: str | list[str] | None = Field(default=None, description="Interface configuration options")
