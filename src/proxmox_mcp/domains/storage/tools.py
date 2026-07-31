"""FastMCP Tools for Proxmox Storage operations."""

from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from proxmox_mcp.infrastructure.middleware import SecurityMiddleware
from proxmox_mcp.models.security import OperationType, PermissionLevel
from proxmox_mcp.services.storage_service import StorageService


def register_storage_tools(
    mcp: FastMCP,
    service: StorageService | None = None,
    security: SecurityMiddleware | None = None,
) -> None:
    """Register Storage domain tools with FastMCP server."""
    storage_service = service or StorageService()
    sec = security or SecurityMiddleware()

    @mcp.tool(
        name="list_storage",
        description="List storage pools globally or for a specific node, including type, status, and calculated space usage.",
    )
    async def list_storage(node: str | None = None) -> Any:
        return await sec.execute_tool(
            "list_storage",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            storage_service.list_storage,
            node=node,
        )

    @mcp.tool(
        name="storage_content",
        description="List volume items (VM disks, ISOs, LXC templates, backups) inside a storage pool on a node with optional content_type filter.",
    )
    async def storage_content(
        storage: str,
        node: str = "pve",
        content_type: str | None = None,
    ) -> Any:
        return await sec.execute_tool(
            "storage_content",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            storage_service.get_storage_content,
            storage=storage,
            node=node,
            content_type=content_type,
        )

    @mcp.tool(
        name="storage_status",
        description="Fetch capacity, total/used bytes, and detailed status for a specific storage pool on a node.",
    )
    async def storage_status(node: str, storage: str) -> Any:
        return await sec.execute_tool(
            "storage_status",
            PermissionLevel.READ_ONLY,
            OperationType.READ,
            storage_service.get_storage_status,
            node=node,
            storage=storage,
        )
