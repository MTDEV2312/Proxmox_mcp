"""Main entry point for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.config import Settings
from proxmox_mcp.domains.lxc import register_lxc_domain
from proxmox_mcp.domains.vm import register_vm_domain

mcp = FastMCP("Proxmox VE Automation Server")

# Register domain capabilities
register_vm_domain(mcp)
register_lxc_domain(mcp)



def main() -> None:
    """Run the FastMCP server."""
    _settings = Settings()
    mcp.run()


if __name__ == "__main__":
    main()
