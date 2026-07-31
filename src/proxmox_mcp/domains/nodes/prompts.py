"""FastMCP Prompts for Proxmox Node workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def node_diagnostics_prompt(node: str = "pve") -> str:
    """Prompt template guiding node diagnostic and resource inspection workflow."""
    return (
        f"Initiating Proxmox Node Diagnostics for node '{node}':\n\n"
        f"1. Fetch live node runtime metrics and status (`node_status(node='{node}')`).\n"
        f"2. Check node network interfaces (`get_node_network`).\n"
        f"3. Check attached storage pools (`node://{node}/storage`).\n"
        f"4. Provide hardware utilization summary and flag potential resource bottlenecks."
    )


def register_node_prompts(mcp: FastMCP) -> None:
    """Register Node domain interactive prompts with FastMCP server."""
    mcp.prompt("node_diagnostics")(node_diagnostics_prompt)
