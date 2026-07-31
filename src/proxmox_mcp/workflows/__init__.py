"""Workflows automation core package for Proxmox MCP server."""

from __future__ import annotations

from proxmox_mcp.workflows.backup_flow import execute_backup_flow
from proxmox_mcp.workflows.bulk_operations import execute_bulk_operation
from proxmox_mcp.workflows.cluster_check import execute_cluster_check
from proxmox_mcp.workflows.provisioning import execute_provisioning_workflow

__all__ = [
    "execute_backup_flow",
    "execute_bulk_operation",
    "execute_cluster_check",
    "execute_provisioning_workflow",
]
