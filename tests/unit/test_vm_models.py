"""Unit tests for shared and VM Pydantic models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from proxmox_mcp.models.shared import (
    NodeReference,
    OperationResult,
    PaginationParams,
    VmReference,
)
from proxmox_mcp.models.vm import (
    VmCloneParams,
    VmCloudInitConfig,
    VmConfig,
    VmCpuConfig,
    VmCreateParams,
    VmDiskConfig,
    VmInfo,
    VmMemoryConfig,
    VmMigrateParams,
    VmMoveDiskParams,
    VmResizeParams,
    VmSnapshotInfo,
    VmSnapshotParams,
    VmStatus,
)


def test_operation_result_instantiation() -> None:
    res = OperationResult(success=True, message="VM created", task_id="UPID:pve1:1234")
    assert res.success is True
    assert res.message == "VM created"
    assert res.task_id == "UPID:pve1:1234"
    assert res.data is None
    assert res.duration_ms is None


def test_node_and_vm_reference() -> None:
    node_ref = NodeReference(node="pve1")
    assert node_ref.node == "pve1"

    vm_ref = VmReference(node="pve1", vmid=100)
    assert vm_ref.node == "pve1"
    assert vm_ref.vmid == 100

    with pytest.raises(ValidationError):
        VmReference(node="pve1", vmid=0)


def test_pagination_params() -> None:
    params = PaginationParams()
    assert params.limit == 50
    assert params.offset == 0

    custom = PaginationParams(limit=100, offset=20)
    assert custom.limit == 100
    assert custom.offset == 20

    with pytest.raises(ValidationError):
        PaginationParams(limit=600)


def test_vm_create_params_defaults_and_validation() -> None:
    create = VmCreateParams(node="pve1", name="test-vm")
    assert create.node == "pve1"
    assert create.name == "test-vm"
    assert create.memory == 2048
    assert create.cores == 2
    assert create.cpu == "host"

    with pytest.raises(ValidationError):
        VmCreateParams(node="pve1", name="test-vm", memory=10)


def test_vm_clone_and_migrate_params() -> None:
    clone = VmCloneParams(node="pve1", vmid=100, newid=101, name="cloned-vm")
    assert clone.full is True
    assert clone.newid == 101

    migrate = VmMigrateParams(node="pve1", vmid=100, target="pve2")
    assert migrate.online is True
    assert migrate.target == "pve2"


def test_vm_cpu_and_memory_config() -> None:
    cpu_cfg = VmCpuConfig(cores=4, sockets=2)
    assert cpu_cfg.cores == 4
    assert cpu_cfg.sockets == 2

    mem_cfg = VmMemoryConfig(memory=4096, ballooning=True)
    assert mem_cfg.memory == 4096
    assert mem_cfg.ballooning is True


def test_vm_disk_and_cloudinit_config() -> None:
    disk_cfg = VmDiskConfig(storage="local-lvm", size="20G", type="scsi")
    assert disk_cfg.storage == "local-lvm"
    assert disk_cfg.size == "20G"

    ci_cfg = VmCloudInitConfig(ciuser="admin", ipconfig0="ip=dhcp")
    assert ci_cfg.ciuser == "admin"
    assert ci_cfg.ipconfig0 == "ip=dhcp"


def test_vm_snapshot_params_pattern_validation() -> None:
    valid_snap = VmSnapshotParams(node="pve1", vmid=100, snapname="snap_1")
    assert valid_snap.snapname == "snap_1"

    with pytest.raises(ValidationError):
        VmSnapshotParams(node="pve1", vmid=100, snapname="snap 1 invalid!")


def test_vm_info_status_config_models() -> None:
    info = VmInfo(vmid=100, name="web-server", status="running", node="pve1")
    assert info.vmid == 100
    assert info.status == "running"

    status = VmStatus(vmid=100, status="running", node="pve1", cpus=4)
    assert status.vmid == 100
    assert status.cpus == 4

    config = VmConfig(vmid=100, name="web-server", cores=4, memory=2048)
    assert config.vmid == 100
    assert config.cores == 4
