"""Cluster domain service layer."""

from __future__ import annotations

from typing import Any

from loguru import logger

from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.models.cluster import (
    ClusterHealthSummary,
    ClusterResource,
    ClusterStatus,
)
from proxmox_mcp.models.tasks import TaskInfo


def _evaluate_quorum(raw_status: Any) -> bool:
    """Evaluate cluster quorum state from cluster status response."""
    if not isinstance(raw_status, list):
        return False
    for entry in raw_status:
        if isinstance(entry, dict) and (entry.get("type") == "cluster" or "quorate" in entry):
            q_val = entry.get("quorate")
            if q_val in (1, True):
                return True
    # Standalone PVE node fallback
    return len(raw_status) > 0 and any(isinstance(e, dict) and e.get("type") == "node" for e in raw_status)


def _aggregate_resources(raw_resources: Any) -> dict[str, Any]:
    """Aggregate metrics across cluster resources."""
    counts = {
        "total_nodes": 0,
        "online_nodes": 0,
        "offline_nodes": 0,
        "total_vms": 0,
        "running_vms": 0,
        "total_containers": 0,
        "running_containers": 0,
        "sum_cpu": 0.0,
        "sum_maxcpu": 0.0,
        "sum_mem": 0.0,
        "sum_maxmem": 0.0,
    }
    if not isinstance(raw_resources, list):
        return counts

    for res in raw_resources:
        if not isinstance(res, dict):
            continue
        res_type = res.get("type")
        res_status = res.get("status")

        if res_type == "node":
            counts["total_nodes"] += 1
            is_online = res_status == "online" or res.get("online") in (1, True)
            if is_online:
                counts["online_nodes"] += 1
                cpu = float(res.get("cpu") or 0.0)
                maxcpu = float(res.get("maxcpu") or 0.0)
                mem = float(res.get("mem") or 0.0)
                maxmem = float(res.get("maxmem") or 0.0)
                counts["sum_cpu"] += cpu * maxcpu if maxcpu else cpu
                counts["sum_maxcpu"] += maxcpu
                counts["sum_mem"] += mem
                counts["sum_maxmem"] += maxmem
            else:
                counts["offline_nodes"] += 1
        elif res_type == "qemu":
            counts["total_vms"] += 1
            if res_status == "running":
                counts["running_vms"] += 1
        elif res_type == "lxc":
            counts["total_containers"] += 1
            if res_status == "running":
                counts["running_containers"] += 1

    return counts


class ClusterService:
    """Service layer encapsulating Proxmox cluster operations and health monitoring."""

    def __init__(self, client: ProxmoxClient | None = None) -> None:
        self.client = client or ProxmoxClient()

    async def get_cluster_status(self) -> list[ClusterStatus]:
        """Fetch raw cluster status entries."""
        raw_status = await self.client.get_cluster_status()
        if not isinstance(raw_status, list):
            return []
        return [ClusterStatus.model_validate(item) for item in raw_status]

    async def get_cluster_resources(self, type_filter: str | None = None) -> list[ClusterResource]:
        """Fetch cluster resources with optional type filtering."""
        raw_resources = await self.client.get_cluster_resources(type_filter=type_filter)
        if not isinstance(raw_resources, list):
            return []
        return [ClusterResource.model_validate(item) for item in raw_resources]

    async def get_cluster_health(self) -> ClusterHealthSummary:
        """Aggregate node metrics, quorum status, and compute overall cluster health summary."""
        raw_status: Any = []
        raw_resources: Any = []

        try:
            raw_status = await self.client.get_cluster_status()
        except Exception as exc:
            logger.warning(f"Failed to fetch cluster status: {exc}")

        try:
            raw_resources = await self.client.get_cluster_resources()
        except Exception as exc:
            logger.warning(f"Failed to fetch cluster resources: {exc}")

        quorate = _evaluate_quorum(raw_status)
        counts = _aggregate_resources(raw_resources)

        sum_maxcpu = counts["sum_maxcpu"]
        sum_maxmem = counts["sum_maxmem"]
        cpu_usage_pct = (counts["sum_cpu"] / sum_maxcpu * 100.0) if sum_maxcpu > 0 else 0.0
        mem_usage_pct = (counts["sum_mem"] / sum_maxmem * 100.0) if sum_maxmem > 0 else 0.0

        total_nodes = counts["total_nodes"]
        online_nodes = counts["online_nodes"]
        offline_nodes = counts["offline_nodes"]

        if not quorate or (total_nodes > 0 and online_nodes == 0):
            overall_status = "critical"
        elif offline_nodes > 0:
            overall_status = "degraded"
        else:
            overall_status = "healthy"

        return ClusterHealthSummary(
            overall_status=overall_status,
            quorate=quorate,
            total_nodes=total_nodes,
            online_nodes=online_nodes,
            offline_nodes=offline_nodes,
            total_vms=counts["total_vms"],
            running_vms=counts["running_vms"],
            total_containers=counts["total_containers"],
            running_containers=counts["running_containers"],
            total_cpu_usage_pct=round(cpu_usage_pct, 2),
            total_mem_usage_pct=round(mem_usage_pct, 2),
        )

    async def get_cluster_tasks(self, limit: int = 50) -> list[TaskInfo]:
        """Fetch recent cluster-wide task history."""
        raw_tasks = await self.client.get_cluster_tasks(limit=limit)
        if not isinstance(raw_tasks, list):
            return []
        return [TaskInfo.model_validate(item) for item in raw_tasks]
