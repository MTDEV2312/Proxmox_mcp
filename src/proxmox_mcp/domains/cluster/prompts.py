"""FastMCP Prompts for Proxmox Cluster workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def cluster_diagnostics_prompt() -> str:
    """Prompt template guiding cluster health and diagnostic review."""
    return (
        "Initiating Proxmox Cluster Health Diagnostics:\n\n"
        "1. Check overall cluster quorum and health status (`cluster_health`).\n"
        "2. Review online vs offline node distribution and CPU/RAM pressure.\n"
        "3. Inspect cluster resources for offline VMs or failed containers (`cluster_resources`).\n"
        "4. Output a summary report of cluster status and any active degradation risks."
    )


def register_cluster_prompts(mcp: FastMCP) -> None:
    """Register Cluster domain interactive prompts with FastMCP server."""
    mcp.prompt("cluster_diagnostics")(cluster_diagnostics_prompt)
