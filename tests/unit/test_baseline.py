"""Baseline unit tests verifying package structure and imports."""

from __future__ import annotations

import importlib


def test_package_imports() -> None:
    """Verify all core subpackages can be imported without error."""
    subpackages = [
        "proxmox_mcp.infrastructure",
        "proxmox_mcp.models",
        "proxmox_mcp.services",
        "proxmox_mcp.domains",
        "proxmox_mcp.workflows",
        "proxmox_mcp.utils",
        "proxmox_mcp.config",
        "proxmox_mcp.main",
    ]
    for pkg in subpackages:
        mod = importlib.import_module(pkg)
        assert mod is not None
