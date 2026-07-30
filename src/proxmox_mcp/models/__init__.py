"""Models package for Proxmox MCP server."""

from __future__ import annotations

from proxmox_mcp.models.security import AuditEntry, OperationType, PermissionLevel
from proxmox_mcp.models.shared import (
    NodeReference,
    OperationResult,
    PaginationParams,
    VmReference,
)
from proxmox_mcp.models.vm import (
    SnapshotCreateParams,
    VmCloneParams,
    VmCloudInitConfig,
    VmConfig,
    VmCpuConfig,
    VmCreateParams,
    VmDiskConfig,
    VmDiskResize,
    VmInfo,
    VmMemoryConfig,
    VmMigrateParams,
    VmMoveDiskParams,
    VmResizeParams,
    VmSnapshot,
    VmSnapshotInfo,
    VmSnapshotParams,
    VmStatus,
)

__all__ = [
    "AuditEntry",
    "NodeReference",
    "OperationResult",
    "OperationType",
    "PaginationParams",
    "PermissionLevel",
    "SnapshotCreateParams",
    "VmCloneParams",
    "VmCloudInitConfig",
    "VmConfig",
    "VmCpuConfig",
    "VmCreateParams",
    "VmDiskConfig",
    "VmDiskResize",
    "VmInfo",
    "VmMemoryConfig",
    "VmMigrateParams",
    "VmMoveDiskParams",
    "VmReference",
    "VmResizeParams",
    "VmSnapshot",
    "VmSnapshotInfo",
    "VmSnapshotParams",
    "VmStatus",
]
