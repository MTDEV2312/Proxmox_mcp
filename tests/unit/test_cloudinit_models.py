"""Unit tests for Cloud-Init Pydantic models and field validators."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from proxmox_mcp.models.cloudinit import (
    CloudInitConfig,
    CloudInitConfigUpdate,
    CloudInitDriveConfig,
    SSHKeyModel,
)


def test_ssh_key_model_valid() -> None:
    rsa_key = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQC... user@host"
    ed25519_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... user@host"
    ecdsa_key = "ecdsa-sha2-nistp256 AAAAE2VjZHNhLXNoYTItbmlzdHAyNTY... user@host"

    m1 = SSHKeyModel(key=rsa_key)
    assert m1.key == rsa_key

    m2 = SSHKeyModel(key=ed25519_key)
    assert m2.key == ed25519_key

    m3 = SSHKeyModel(key=ecdsa_key)
    assert m3.key == ecdsa_key


def test_ssh_key_model_invalid() -> None:
    with pytest.raises(ValidationError):
        SSHKeyModel(key="")

    with pytest.raises(ValidationError):
        SSHKeyModel(key="invalid-prefix-key-string")


def test_cloudinit_drive_config_defaults() -> None:
    drive_cfg = CloudInitDriveConfig()
    assert drive_cfg.storage == "local-lvm"
    assert drive_cfg.drive == "ide2"
    assert drive_cfg.format is None


def test_cloudinit_config_ipconfig_valid() -> None:
    cfg1 = CloudInitConfig(
        node="pve1",
        vmid=100,
        ipconfig0="ip=192.168.1.50/24,gw=192.168.1.1",
        ipconfig1="dhcp",
    )
    assert cfg1.ipconfig0 == "ip=192.168.1.50/24,gw=192.168.1.1"
    assert cfg1.ipconfig1 == "dhcp"

    cfg2 = CloudInitConfig(ipconfig0="10.0.0.5/16")
    assert cfg2.ipconfig0 == "10.0.0.5/16"


def test_cloudinit_config_ipconfig_invalid() -> None:
    with pytest.raises(ValidationError):
        CloudInitConfig(ipconfig0="ip=999.999.999.999/24,gw=192.168.1.1")

    with pytest.raises(ValidationError):
        CloudInitConfig(ipconfig0="ip=192.168.1.50/24,gw=invalid-gw")


def test_cloudinit_config_nameserver_valid() -> None:
    cfg = CloudInitConfig(nameserver="1.1.1.1 8.8.8.8")
    assert cfg.nameserver == "1.1.1.1 8.8.8.8"

    cfg2 = CloudInitConfig(nameserver="1.1.1.1, 8.8.8.8")
    assert cfg2.nameserver == "1.1.1.1, 8.8.8.8"


def test_cloudinit_config_nameserver_invalid() -> None:
    with pytest.raises(ValidationError):
        CloudInitConfig(nameserver="invalid-dns-ip")


def test_cloudinit_config_user_credentials() -> None:
    cfg = CloudInitConfig(ciuser="admin", cipassword="secret-password")
    assert cfg.ciuser == "admin"
    assert cfg.cipassword == "secret-password"

    with pytest.raises(ValidationError):
        CloudInitConfig(ciuser="   ")

    with pytest.raises(ValidationError):
        CloudInitConfig(cipassword="")


def test_cloudinit_config_sshkeys_list() -> None:
    key1 = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI1 user1"
    key2 = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQC2 user2"
    cfg = CloudInitConfig(sshkeys=[key1, key2])
    assert cfg.sshkeys == f"{key1}\n{key2}"


def test_cloudinit_config_update() -> None:
    update = CloudInitConfigUpdate(ciuser="newuser", ciupgrade=True)
    assert update.ciuser == "newuser"
    assert update.ciupgrade is True
