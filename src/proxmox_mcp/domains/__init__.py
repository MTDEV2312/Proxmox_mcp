"""MCP domain registration package for Proxmox MCP server."""

from __future__ import annotations

from proxmox_mcp.domains.lxc import register_lxc_domain
from proxmox_mcp.domains.vm import register_vm_domain

__all__ = ["register_lxc_domain", "register_vm_domain"]

