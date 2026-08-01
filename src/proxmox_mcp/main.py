"""Main entry point for Proxmox MCP server."""

from __future__ import annotations

import sys

from fastmcp import FastMCP
from loguru import logger

from proxmox_mcp.config import Settings
from proxmox_mcp.domains.cluster import register_cluster_domain
from proxmox_mcp.domains.lxc import register_lxc_domain
from proxmox_mcp.domains.nodes import register_node_domain
from proxmox_mcp.domains.security import register_security_domain
from proxmox_mcp.domains.storage import register_storage_domain
from proxmox_mcp.domains.tasks import register_task_domain
from proxmox_mcp.domains.vm import register_vm_domain
from proxmox_mcp.domains.workflows import register_workflow_domain

logger.remove()
logger.add(sys.stderr, level="INFO")

mcp = FastMCP("Proxmox VE Automation Server")

# Register domain capabilities
register_vm_domain(mcp)
register_lxc_domain(mcp)
register_cluster_domain(mcp)
register_node_domain(mcp)
register_storage_domain(mcp)
register_task_domain(mcp)
register_workflow_domain(mcp)
register_security_domain(mcp)


def main() -> None:
    """Run the FastMCP server."""
    _settings = Settings()
    mcp.run(show_banner=False)


if __name__ == "__main__":
    main()
