"""Unit tests for Support Domain data models."""

from __future__ import annotations

import pytest

from proxmox_mcp.models.cluster import (
    ClusterHealthSummary,
    ClusterResource,
    ClusterStatus,
)
from proxmox_mcp.models.nodes import NodeInfo, NodeNetwork, NodeStatus
from proxmox_mcp.models.storage import StorageContent, StorageInfo
from proxmox_mcp.models.tasks import TaskInfo, TaskLogEntry


def test_cluster_models() -> None:
    c_status = ClusterStatus(name="cluster1", nodes=3, quorate=1, type="cluster")
    assert c_status.name == "cluster1"
    assert c_status.nodes == 3
    assert c_status.quorate == 1

    c_res = ClusterResource(
        id="node/pve1",
        type="node",
        node="pve1",
        status="online",
        cpu=0.15,
        maxcpu=8,
    )
    assert c_res.id == "node/pve1"
    assert c_res.type == "node"
    assert c_res.cpu == 0.15

    health = ClusterHealthSummary(
        overall_status="healthy",
        quorate=True,
        total_nodes=3,
        online_nodes=3,
        offline_nodes=0,
        total_vms=5,
        running_vms=4,
        total_containers=2,
        running_containers=2,
        total_cpu_usage_pct=12.5,
        total_mem_usage_pct=45.2,
    )
    assert health.overall_status == "healthy"
    assert health.quorate is True


def test_node_models() -> None:
    info = NodeInfo(node="pve1", status="online", cpu=0.25, maxcpu=4, mem=2048, maxmem=8192)
    assert info.node == "pve1"
    assert info.status == "online"

    status = NodeStatus(node="pve1", status="online", uptime=10000, kversion="6.8.4-1-pve")
    assert status.node == "pve1"
    assert status.kversion == "6.8.4-1-pve"

    net = NodeNetwork(iface="vmbr0", type="bridge", active=True, address="192.168.1.10")
    assert net.iface == "vmbr0"
    assert net.type == "bridge"
    assert net.address == "192.168.1.10"


def test_storage_models() -> None:
    s_info = StorageInfo(
        storage="local-lvm",
        type="lvmthin",
        status="active",
        total=1000000,
        used=200000,
        used_fraction=0.2,
    )
    assert s_info.storage == "local-lvm"
    assert s_info.used_fraction == 0.2

    content = StorageContent(
        volid="local-lvm:vm-100-disk-0",
        content="images",
        format="raw",
        size=10737418240,
        vmid=100,
    )
    assert content.volid == "local-lvm:vm-100-disk-0"
    assert content.content == "images"
    assert content.vmid == 100


def test_task_models() -> None:
    task = TaskInfo(
        upid="UPID:pve1:00001234:00005678:64B0A123:qmstart:100:root@pam:",
        node="pve1",
        type="qmstart",
        status="stopped",
        exitstatus="OK",
    )
    assert task.node == "pve1"
    assert task.type == "qmstart"
    assert task.exitstatus == "OK"

    log_entry = TaskLogEntry(n=1, t="Starting VM 100")
    assert log_entry.n == 1
    assert log_entry.t == "Starting VM 100"
