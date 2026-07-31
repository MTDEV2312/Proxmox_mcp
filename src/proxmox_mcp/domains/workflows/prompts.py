"""FastMCP Prompts for workflow automation and guided execution."""

from __future__ import annotations

from fastmcp import FastMCP


def workflow_selection_prompt(workflow_type: str = "provisioning") -> str:
    """Prompt template guiding interactive workflow selection and parameter gathering."""
    wf_type = workflow_type.lower()
    return (
        f"Selected Workflow: {wf_type.upper()}\n\n"
        f"Available Automation Core Workflows:\n"
        f"1. `run_provisioning_workflow`: Automated multi-step VM/LXC creation with rollback on failure.\n"
        f"2. `run_bulk_operation`: Batch lifecycle operations across filtered resources with error isolation.\n"
        f"3. `run_backup_flow`: Storage pre-checks, pre-backup snapshot, vzdump execution, and cleanup.\n"
        f"4. `run_cluster_check`: Cluster readiness assessment across quorum, nodes, and storage capacity.\n\n"
        f"Recommendation:\n"
        f"- Ensure required target node and parameters are gathered before triggering tool execution.\n"
        f"- Confirm destructive bulk operations explicitly with `confirm=True`."
    )


def guided_provisioning_prompt(
    node: str,
    name: str,
    resource_type: str = "vm",
    memory_mb: int = 2048,
    cores: int = 2,
) -> str:
    """Prompt template guiding structured VM or LXC container provisioning parameters."""
    return (
        f"Guided Provisioning Setup for '{name}' on node '{node}':\n"
        f"- Target Type: {resource_type.upper()}\n"
        f"- Memory: {memory_mb} MB\n"
        f"- CPU Cores: {cores}\n\n"
        f"Execution Sequence:\n"
        f"1. Validate input parameters and target ID availability.\n"
        f"2. Trigger resource creation or cloning step.\n"
        f"3. Apply disk or network configuration.\n"
        f"4. Optionally start instance and verify health status.\n"
        f"5. If any step fails, cleanup rollback will purge intermediate resources automatically."
    )


def register_workflow_prompts(mcp: FastMCP) -> None:
    """Register workflow domain interactive prompts with FastMCP server."""
    mcp.prompt("workflow_selection")(workflow_selection_prompt)
    mcp.prompt("guided_provisioning")(guided_provisioning_prompt)
