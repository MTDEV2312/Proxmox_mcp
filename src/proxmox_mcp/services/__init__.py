"""Domain services package for Proxmox MCP server."""

from __future__ import annotations

from proxmox_mcp.services.cluster_service import ClusterService
from proxmox_mcp.services.lxc_service import LxcService
from proxmox_mcp.services.node_service import NodeService
from proxmox_mcp.services.storage_service import StorageService
from proxmox_mcp.services.task_service import TaskService
from proxmox_mcp.services.vm_service import VmService

__all__ = [
    "ClusterService",
    "LxcService",
    "NodeService",
    "StorageService",
    "TaskService",
    "VmService",
]
