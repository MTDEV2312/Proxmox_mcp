"""Storage data models for Proxmox MCP."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class StorageInfo(BaseModel):
    """Storage pool configuration and capacity model."""

    model_config = ConfigDict(populate_by_name=True)

    storage: str = Field(description="Storage pool identifier/name")
    type: str | None = Field(default=None, description="Storage type (dir, lvm, zfspool, nfs, etc.)")
    status: str | None = Field(default=None, description="Storage status (available, active, etc.)")
    content: str | list[str] | None = Field(default=None, description="Allowed content types (images, iso, vztmpl, backup, etc.)")
    total: int | None = Field(default=None, description="Total storage space in bytes")
    used: int | None = Field(default=None, description="Used storage space in bytes")
    avail: int | None = Field(default=None, description="Available storage space in bytes")
    shared: bool | int | None = Field(default=None, description="Whether storage pool is shared across nodes")
    enabled: bool | int | None = Field(default=None, description="Whether storage pool is enabled")
    active: bool | int | None = Field(default=None, description="Whether storage pool is active")
    used_fraction: float | None = Field(default=None, description="Calculated used fraction (0.0 .. 1.0)")


class StorageContent(BaseModel):
    """Storage content item model (VM image, ISO, backup archive, container template)."""

    model_config = ConfigDict(populate_by_name=True)

    volid: str = Field(description="Volume identifier string (e.g. local:iso/ubuntu.iso)")
    content: str = Field(description="Content category (images, iso, vztmpl, backup, rootdir)")
    format: str | None = Field(default=None, description="File/disk format (raw, qcow2, iso, tar.xz, etc.)")
    size: int | None = Field(default=None, description="Volume file size in bytes")
    vmid: int | None = Field(default=None, description="Owner VM or container ID if applicable")
    notes: str | None = Field(default=None, description="Notes attached to backup or volume")
    ctime: int | None = Field(default=None, description="Creation timestamp")
    used: int | None = Field(default=None, description="Used bytes if different from size")
