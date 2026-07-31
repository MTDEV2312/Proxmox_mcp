"""Cloud-Init models for Proxmox MCP."""

from __future__ import annotations

import ipaddress

from pydantic import BaseModel, Field, field_validator


class SSHKeyModel(BaseModel):
    """Model for validating SSH public key format."""

    key: str = Field(description="SSH public key string")

    @field_validator("key")
    @classmethod
    def validate_ssh_key(cls, v: str) -> str:
        """Validate SSH public key format prefix."""
        v_str = v.strip()
        if not v_str:
            raise ValueError("SSH key cannot be empty")
        valid_prefixes = (
            "ssh-rsa",
            "ssh-ed25519",
            "ecdsa-sha2-nistp256",
            "ecdsa-sha2-nistp384",
            "ecdsa-sha2-nistp521",
            "sk-ssh-ed25519@openssh.com",
            "sk-ecdsa-sha2-nistp256@openssh.com",
            "ssh-dss",
        )
        if not any(v_str.startswith(prefix) for prefix in valid_prefixes):
            raise ValueError("Invalid SSH public key format prefix")
        return v_str


class CloudInitDriveConfig(BaseModel):
    """Configuration for Cloud-Init drive location and storage."""

    storage: str = Field(default="local-lvm", description="Target storage pool name")
    format: str | None = Field(default=None, description="Disk format (raw, qcow2, etc.)")
    drive: str = Field(default="ide2", description="Bus drive slot key (e.g., 'ide2', 'sata0')")


class CloudInitConfig(BaseModel):
    """Configuration options for Cloud-Init automation."""

    node: str | None = Field(default=None, description="Target node name")
    vmid: int | None = Field(default=None, ge=1, description="VM ID")
    ciuser: str | None = Field(default=None, description="Default administrative user")
    cipassword: str | None = Field(default=None, description="User account password")
    sshkeys: str | list[str] | None = Field(
        default=None, description="Public SSH keys (string or list of keys)"
    )
    ipconfig0: str | None = Field(default=None, description="Network interface 0 IP configuration")
    ipconfig1: str | None = Field(default=None, description="Network interface 1 IP configuration")
    nameserver: str | None = Field(default=None, description="DNS server addresses")
    searchdomain: str | None = Field(default=None, description="DNS search domain")
    cicustom: str | None = Field(default=None, description="Custom cloud-init file specifications")
    ciupgrade: bool | None = Field(default=None, description="Upgrade packages on initial boot")
    citype: str | None = Field(
        default=None, description="Cloud-init format ('nocloud' or 'configdrive2')"
    )

    @field_validator("ciuser")
    @classmethod
    def validate_ciuser(cls, v: str | None) -> str | None:
        """Validate cloud-init administrative username."""
        if v is None:
            return v
        v_str = v.strip()
        if not v_str:
            raise ValueError("ciuser cannot be empty")
        return v_str

    @field_validator("cipassword")
    @classmethod
    def validate_cipassword(cls, v: str | None) -> str | None:
        """Validate cloud-init user password."""
        if v is None:
            return v
        if not v:
            raise ValueError("cipassword cannot be empty")
        return v

    @field_validator("sshkeys")
    @classmethod
    def validate_sshkeys(cls, v: str | list[str] | None) -> str | None:
        """Validate and format public SSH keys."""
        if v is None:
            return None
        if isinstance(v, list):
            keys = []
            for item in v:
                key_obj = SSHKeyModel(key=item)
                keys.append(key_obj.key)
            return "\n".join(keys)
        if isinstance(v, str):
            lines = [line.strip() for line in v.strip().splitlines() if line.strip()]
            for line in lines:
                SSHKeyModel(key=line)
            return v
        return str(v)

    @field_validator("nameserver")
    @classmethod
    def validate_nameserver(cls, v: str | None) -> str | None:
        """Validate DNS nameserver IP addresses."""
        if v is None:
            return v
        servers = [s.strip() for s in v.replace(",", " ").split() if s.strip()]
        for s in servers:
            try:
                ipaddress.ip_address(s)
            except ValueError as err:
                raise ValueError(f"Invalid DNS nameserver IP address: {s}") from err
        return v

    @field_validator("ipconfig0", "ipconfig1")
    @classmethod
    def validate_ipconfig(cls, v: str | None) -> str | None:
        """Validate IP configuration string."""
        if v is None:
            return v
        s = v.strip()
        if not s:
            return v
        if s == "dhcp":
            return v

        parts = dict(item.split("=", 1) for item in s.split(",") if "=" in item)
        if "ip" in parts:
            ip_val = parts["ip"]
            if ip_val != "dhcp":
                try:
                    ipaddress.ip_network(ip_val, strict=False)
                except ValueError as err:
                    raise ValueError(f"Invalid IPv4/IPv6 CIDR in ipconfig: {ip_val}") from err
        elif "/" in s and not s.startswith("ip="):
            cidr_val = s.split(",")[0]
            try:
                ipaddress.ip_network(cidr_val, strict=False)
            except ValueError as err:
                raise ValueError(f"Invalid IPv4/IPv6 CIDR: {cidr_val}") from err

        if "gw" in parts:
            gw_val = parts["gw"]
            try:
                ipaddress.ip_address(gw_val)
            except ValueError as err:
                raise ValueError(f"Invalid gateway IP address in ipconfig: {gw_val}") from err
        return v


class CloudInitConfigUpdate(CloudInitConfig):
    """Partial update model for Cloud-Init settings."""

