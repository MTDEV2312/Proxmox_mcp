"""Storage domain service layer."""

from __future__ import annotations

from typing import Any

from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.models.storage import StorageContent, StorageInfo


class StorageService:
    """Service layer encapsulating Proxmox storage pool queries, analytics, and content listing."""

    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()

    async def list_storage(self, node: str | None = None) -> list[StorageInfo]:
        """List storage pools globally or for a specific node, calculating usage fractions."""
        raw_storage = await self.client.list_storage(node=node)
        if not isinstance(raw_storage, list):
            return []

        results: list[StorageInfo] = []
        for item in raw_storage:
            if not isinstance(item, dict):
                continue
            data = dict(item)
            # Normalize field names if needed
            total = data.get("total")
            used = data.get("used")
            if total and used and float(total) > 0:
                data["used_fraction"] = round(float(used) / float(total), 4)
            results.append(StorageInfo.model_validate(data))
        return results

    async def get_storage_status(self, node: str, storage: str) -> StorageInfo:
        """Fetch status and capacity statistics for a specific storage pool."""
        raw_status = await self.client.get_storage_status(node=node, storage=storage)
        if isinstance(raw_status, dict):
            data = dict(raw_status)
            if "storage" not in data:
                data["storage"] = storage
            total = data.get("total")
            used = data.get("used")
            if total and used and float(total) > 0:
                data["used_fraction"] = round(float(used) / float(total), 4)
            return StorageInfo.model_validate(data)
        return StorageInfo(storage=storage, type="unknown", status="active")

    async def get_storage_content(
        self,
        storage: str,
        node: str = "pve",
        content_type: str | None = None,
    ) -> list[StorageContent]:
        """Fetch content volume listing for a storage pool, filtered by content_type."""
        raw_content = await self.client.get_storage_content(
            node=node,
            storage=storage,
            content_type=content_type,
        )
        if not isinstance(raw_content, list):
            return []

        contents: list[StorageContent] = []
        for item in raw_content:
            if not isinstance(item, dict):
                continue
            c_model = StorageContent.model_validate(item)
            if content_type and c_model.content != content_type and content_type not in c_model.content:
                continue
            contents.append(c_model)
        return contents

    async def create_backup(
        self,
        node: str,
        vmid: int,
        storage: str,
        mode: str = "snapshot",
        compress: str = "zstd",
        **params: Any,
    ) -> Any:
        """Trigger vzdump backup operation for VM or LXC container."""
        return await self.client.create_backup(
            node=node,
            vmid=vmid,
            storage=storage,
            mode=mode,
            compress=compress,
            **params,
        )

