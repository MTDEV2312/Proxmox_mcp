"""Cluster readiness and health check workflow orchestrator."""

from __future__ import annotations

import time
from typing import Any
from uuid import uuid4

from loguru import logger

from proxmox_mcp.models.workflows import (
    ClusterCheckParams,
    StepResult,
    StepStatus,
    WorkflowResult,
)
from proxmox_mcp.services.cluster_service import ClusterService
from proxmox_mcp.services.node_service import NodeService
from proxmox_mcp.services.storage_service import StorageService


async def execute_cluster_check(
    params: ClusterCheckParams,
    cluster_service: ClusterService | None = None,
    node_service: NodeService | None = None,
    storage_service: StorageService | None = None,
) -> WorkflowResult:
    """Execute cluster readiness workflow aggregating quorum state, node health, storage space, and service status."""
    start_total = time.perf_counter()
    cluster = cluster_service or ClusterService()
    nodes = node_service or NodeService()
    storage = storage_service or StorageService()

    run_id = uuid4().hex[:8]
    workflow_id = f"cluster-check-{run_id}"

    steps: list[StepResult] = []
    all_passed = True

    # Step 1: Quorum Check
    if params.check_quorum:
        step_start = time.perf_counter()
        quorum_step = StepResult(step_name="check_quorum", status=StepStatus.RUNNING)
        try:
            health = await cluster.get_cluster_health()
            if not health.quorate:
                raise ValueError("Cluster has lost quorum")

            quorum_step.status = StepStatus.SUCCESS
            quorum_step.duration_seconds = time.perf_counter() - step_start
            quorum_step.details = {
                "quorate": health.quorate,
                "overall_status": health.overall_status,
                "online_nodes": health.online_nodes,
                "total_nodes": health.total_nodes,
            }
            steps.append(quorum_step)
        except Exception as err:
            all_passed = False
            quorum_step.status = StepStatus.FAILED
            quorum_step.duration_seconds = time.perf_counter() - step_start
            quorum_step.error = str(err)
            steps.append(quorum_step)
            logger.warning(f"Quorum check failed: {err}")

    # Step 2: Node Health Check
    if params.check_node_health:
        step_start = time.perf_counter()
        node_step = StepResult(step_name="check_node_health", status=StepStatus.RUNNING)
        try:
            node_list = await nodes.list_nodes()
            offline_nodes: list[str] = []
            online_nodes: list[str] = []

            for n in node_list:
                node_name = n.node or "unknown"
                is_online = (n.status == "online") or (getattr(n, "online", None) in (1, True))
                if is_online:
                    online_nodes.append(node_name)
                else:
                    offline_nodes.append(node_name)

            if offline_nodes:
                raise ValueError(f"Nodes offline or unreachable: {', '.join(offline_nodes)}")

            node_step.status = StepStatus.SUCCESS
            node_step.duration_seconds = time.perf_counter() - step_start
            node_step.details = {"online_nodes": online_nodes, "offline_nodes": offline_nodes}
            steps.append(node_step)
        except Exception as err:
            all_passed = False
            node_step.status = StepStatus.FAILED
            node_step.duration_seconds = time.perf_counter() - step_start
            node_step.error = str(err)
            steps.append(node_step)
            logger.warning(f"Node health check failed: {err}")

    # Step 3: Storage Space Check
    if params.check_storage:
        step_start = time.perf_counter()
        storage_step = StepResult(step_name="check_storage_space", status=StepStatus.RUNNING)
        try:
            storage_pools = await storage.list_storage()
            insufficient_pools: list[dict[str, Any]] = []
            total_free_bytes = 0

            for sp in storage_pools:
                # Check status and capacity
                if sp.status and sp.status.lower() != "active":
                    continue

                free_b = sp.avail if sp.avail is not None else max(0, (sp.total or 0) - (sp.used or 0))
                total_free_bytes += free_b

                if (sp.total or 0) > 0 and free_b < params.min_free_storage_bytes:
                    insufficient_pools.append(
                        {
                            "storage": sp.storage,
                            "free_bytes": free_b,
                            "min_required_bytes": params.min_free_storage_bytes,
                        }
                    )

            if insufficient_pools:
                pool_names = [p["storage"] for p in insufficient_pools]
                raise ValueError(
                    f"Storage pool(s) below free threshold {params.min_free_storage_bytes} bytes: {', '.join(pool_names)}"
                )

            storage_step.status = StepStatus.SUCCESS
            storage_step.duration_seconds = time.perf_counter() - step_start
            storage_step.details = {
                "storage_pools_checked": len(storage_pools),
                "total_free_bytes": total_free_bytes,
                "min_free_required_bytes": params.min_free_storage_bytes,
            }
            steps.append(storage_step)
        except Exception as err:
            all_passed = False
            storage_step.status = StepStatus.FAILED
            storage_step.duration_seconds = time.perf_counter() - step_start
            storage_step.error = str(err)
            steps.append(storage_step)
            logger.warning(f"Storage space check failed: {err}")

    # Step 4: Service Health Check
    step_start = time.perf_counter()
    svc_step = StepResult(step_name="check_service_health", status=StepStatus.RUNNING)
    try:
        raw_tasks = await cluster.get_cluster_tasks()
        tasks = raw_tasks[:10] if isinstance(raw_tasks, list) else []
        recent_failed = [t.upid for t in tasks if getattr(t, "status", "") == "ERROR"]

        svc_step.status = StepStatus.SUCCESS
        svc_step.duration_seconds = time.perf_counter() - step_start
        svc_step.details = {"recent_tasks_checked": len(tasks), "recent_failed_tasks": len(recent_failed)}
        steps.append(svc_step)
    except Exception as err:
        all_passed = False
        svc_step.status = StepStatus.FAILED
        svc_step.duration_seconds = time.perf_counter() - step_start
        svc_step.error = str(err)
        steps.append(svc_step)
        logger.warning(f"Service health check failed: {err}")

    total_duration = time.perf_counter() - start_total
    overall_status = StepStatus.SUCCESS if all_passed else StepStatus.FAILED

    return WorkflowResult(
        workflow_id=workflow_id,
        status=overall_status,
        steps=steps,
        rollback_executed=False,
        total_duration_seconds=total_duration,
        details={"readiness": "ready" if all_passed else "not_ready"},
    )
