"""FastMCP Prompts for Proxmox Storage workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def storage_inspection_prompt(node: str = "pve", storage: str = "local-lvm") -> str:
    """Prompt template guiding storage usage inspection workflow."""
    return (
        f"Initiating Storage Pool Inspection for storage '{storage}' on node '{node}':\n\n"
        f"1. Fetch storage capacity and usage summary (`storage_status(node='{node}', storage='{storage}')`).\n"
        f"2. Query volume contents and ISO/container templates (`storage_content(storage='{storage}', node='{node}')`).\n"
        f"3. Summarize disk space utilization and recommend cleanup of stale images if threshold > 85%."
    )


def register_storage_prompts(mcp: FastMCP) -> None:
    """Register Storage domain interactive prompts with FastMCP server."""
    mcp.prompt("storage_inspection")(storage_inspection_prompt)
