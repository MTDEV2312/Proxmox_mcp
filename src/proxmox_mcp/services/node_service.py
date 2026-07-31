"""Node domain service layer."""

from __future__ import annotations

from typing import Any

from loguru import logger

from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.infrastructure.exceptions import ProxmoxApiError
from proxmox_mcp.models.nodes import NodeInfo, NodeNetwork, NodeStatus
from proxmox_mcp.models.storage import StorageInfo


class NodeService:
    """Service layer encapsulating Proxmox node operations, hardware metrics, and network interfaces."""

    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()

    async def list_nodes(self) -> list[NodeInfo]:
        """List all cluster nodes."""
        raw_nodes = await self.client.list_nodes()
        if not isinstance(raw_nodes, list):
            return []
        return [NodeInfo.model_validate(item) for item in raw_nodes]

    async def get_node_status(self, node: str) -> NodeStatus:
        """Fetch detailed runtime status for a node, handling offline nodes gracefully."""
        try:
            raw_data = await self.client.get_node_status(node)
            if isinstance(raw_data, dict):
                data = dict(raw_data)
                data["node"] = node
                if "status" not in data:
                    data["status"] = "online"
                return NodeStatus.model_validate(data)
            return NodeStatus(node=node, status="online")
        except ProxmoxApiError as exc:
            logger.warning(f"Proxmox API error when fetching status for node '{node}': {exc}")
            return NodeStatus(node=node, status="offline")
        except Exception as exc:
            logger.warning(f"Unexpected error when fetching status for node '{node}': {exc}")
            return NodeStatus(node=node, status="offline")

    async def get_node_network(self, node: str) -> list[NodeNetwork]:
        """Fetch network interfaces configured on a node."""
        raw_network = await self.client.get_node_network(node)
        if not isinstance(raw_network, list):
            return []
        return [NodeNetwork.model_validate(item) for item in raw_network]

    async def get_node_storage(self, node: str) -> list[StorageInfo]:
        """Fetch storage pools configured/active on a node."""
        raw_storage = await self.client.get_node_storage(node)
        if not isinstance(raw_storage, list):
            return []
        return [StorageInfo.model_validate(item) for item in raw_storage]
