"""Unit tests for LXC container Pydantic models."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from proxmox_mcp.models.lxc import (
    LxcCloneParams,
    LxcConfig,
    LxcCreateParams,
    LxcFeaturesConfig,
    LxcInfo,
    LxcMountPoint,
    LxcMountPointConfig,
    LxcNetworkConfig,
    LxcResizeParams,
    LxcResourcesConfig,
    LxcSnapshot,
    LxcSnapshotInfo,
    LxcSnapshotParams,
    LxcStatus,
)


def test_lxc_create_params_defaults_and_unprivileged() -> None:
    """Verify LxcCreateParams defaults unprivileged=True and validates fields."""
    params = LxcCreateParams(node="pve1", ostemplate="local:vztmpl/ubuntu-22.04.tar.zst")
    assert params.node == "pve1"
    assert params.ostemplate == "local:vztmpl/ubuntu-22.04.tar.zst"
    assert params.unprivileged is True  # CRITICAL: Default must be True
    assert params.memory == 512
    assert params.swap == 512
    assert params.cores == 1
    assert params.storage == "local-lvm"
    assert params.disk_size == "8G"

    # Test custom values
    custom = LxcCreateParams(
        node="pve1",
        vmid=200,
        ostemplate="local:vztmpl/debian-12.tar.zst",
        hostname="my-container",
        memory=1024,
        cores=2,
        unprivileged=True,
    )
    assert custom.vmid == 200
    assert custom.hostname == "my-container"
    assert custom.memory == 1024
    assert custom.cores == 2

    # Validation failure checks
    with pytest.raises(ValidationError):
        LxcCreateParams(node="pve1", ostemplate="tpl", memory=5)  # memory < 16


def test_lxc_features_and_mount_points() -> None:
    """Verify feature config and mount point model parsing."""
    features = LxcFeaturesConfig(nesting=True, keyctl=True, fuse=False)
    assert features.nesting is True
    assert features.keyctl is True
    assert features.fuse is False

    mp = LxcMountPointConfig(
        node="pve1",
        vmid=200,
        mp="/mnt/storage",
        storage="local-lvm",
        size="20G",
        read_only=True,
    )
    assert mp.mp == "/mnt/storage"
    assert mp.storage == "local-lvm"
    assert mp.size == "20G"
    assert mp.read_only is True

    # Check alias
    assert LxcMountPoint is LxcMountPointConfig


def test_lxc_network_and_resources_config() -> None:
    """Verify network adapter and resource limit configuration models."""
    net = LxcNetworkConfig(
        net_id="net0",
        name="eth0",
        bridge="vmbr0",
        ip="192.168.1.100/24",
        gw="192.168.1.1",
        firewall=True,
    )
    assert net.net_id == "net0"
    assert net.name == "eth0"
    assert net.ip == "192.168.1.100/24"
    assert net.firewall is True

    res = LxcResourcesConfig(memory=2048, swap=1024, cores=4, cpuweight=1024)
    assert res.memory == 2048
    assert res.cores == 4
    assert res.cpuweight == 1024

    with pytest.raises(ValidationError):
        LxcResourcesConfig(cores=0)  # cores < 1


def test_lxc_clone_and_resize_params() -> None:
    """Verify container clone and disk resize parameter validation."""
    clone = LxcCloneParams(node="pve1", vmid=200, newid=201, hostname="cloned-ct")
    assert clone.vmid == 200
    assert clone.newid == 201
    assert clone.full is True
    assert clone.hostname == "cloned-ct"

    resize = LxcResizeParams(node="pve1", vmid=200, disk="rootfs", size="+10G")
    assert resize.disk == "rootfs"
    assert resize.size == "+10G"


def test_lxc_snapshot_params_and_info() -> None:
    """Verify LXC snapshot params regex validation and snapshot info parsing."""
    valid_snap = LxcSnapshotParams(node="pve1", vmid=200, snapname="clean-state_1")
    assert valid_snap.snapname == "clean-state_1"

    # Invalid name with spaces/special characters should fail pattern validation
    with pytest.raises(ValidationError):
        LxcSnapshotParams(node="pve1", vmid=200, snapname="invalid snap name!")

    info = LxcSnapshotInfo(name="clean-state_1", description="Initial backup", snaptime=1600000000)
    assert info.name == "clean-state_1"
    assert info.snaptime == 1600000000
    assert LxcSnapshot is LxcSnapshotInfo


def test_lxc_info_status_config() -> None:
    """Verify LxcInfo, LxcStatus, and LxcConfig data structures."""
    info = LxcInfo(vmid=200, name="app-ct", status="running", node="pve1", type="lxc")
    assert info.vmid == 200
    assert info.status == "running"
    assert info.type == "lxc"

    status = LxcStatus(
        vmid=200,
        name="app-ct",
        status="running",
        node="pve1",
        cpus=2,
        mem=512000000,
        maxmem=1024000000,
    )
    assert status.vmid == 200
    assert status.status == "running"
    assert status.cpus == 2

    config = LxcConfig(
        vmid=200,
        hostname="app-ct",
        ostype="ubuntu",
        unprivileged=True,
        memory=1024,
        cores=2,
    )
    assert config.vmid == 200
    assert config.unprivileged is True
    assert config.memory == 1024
