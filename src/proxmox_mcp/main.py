"""Main entry point for Proxmox MCP server."""

from __future__ import annotations

from fastmcp import FastMCP

from proxmox_mcp.config import Settings

mcp = FastMCP("Proxmox VE Automation Server")


def main() -> None:
    """Run the FastMCP server."""
    _settings = Settings()
    mcp.run()


if __name__ == "__main__":
    main()
