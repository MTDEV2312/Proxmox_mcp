"""FastMCP Prompts for Proxmox Task workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def task_troubleshooting_prompt(node: str = "pve", upid: str | None = None) -> str:
    """Prompt template guiding task log and UPID inspection workflow."""
    target_clause = f"Target UPID: '{upid}'" if upid else "Scanning recent background tasks."
    return (
        f"Initiating Proxmox Task Troubleshooting for node '{node}':\n"
        f"{target_clause}\n\n"
        f"Workflow Steps:\n"
        f"1. Query recent tasks (`recent_tasks(node='{node}')`).\n"
        f"2. Inspect specific task status (`task_status(node='{node}', upid='...').\n"
        f"3. Fetch log output tail (`task://{node}/<upid>/log`).\n"
        f"4. Parse exit errors or warnings and summarize execution outcome."
    )


def register_task_prompts(mcp: FastMCP) -> None:
    """Register Task domain interactive prompts with FastMCP server."""
    mcp.prompt("task_troubleshooting")(task_troubleshooting_prompt)
