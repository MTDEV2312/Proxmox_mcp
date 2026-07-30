"""FastMCP Prompts for LXC Container workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def provision_container_prompt(
    node: str,
    hostname: str,
    ostemplate: str,
    memory_mb: int = 512,
    cpu_cores: int = 1,
    unprivileged: bool = True,
) -> str:
    """Prompt template guiding LXC container provisioning workflow."""
    unpriv_clause = "Unprivileged container (root isolation active)." if unprivileged else "Privileged container."
    return (
        f"Please prepare provisioning for LXC container '{hostname}' on node '{node}'.\n"
        f"Template: {ostemplate}\n"
        f"Hardware & Security Specs:\n"
        f"- Memory: {memory_mb} MB\n"
        f"- CPU Cores: {cpu_cores}\n"
        f"- Isolation: {unpriv_clause}\n"
        f"Steps:\n"
        f"1. Check node storage capacity for OS template and rootfs.\n"
        f"2. Issue container creation request with unprivileged={unprivileged}.\n"
        f"3. Verify container startup and network status."
    )


def lxc_troubleshooting_prompt(node: str, vmid: int, issue: str = "container unreachable") -> str:
    """Prompt template guiding LXC container diagnostic and troubleshooting workflow."""
    return (
        f"Initiating LXC container diagnostic workflow for Container ID {vmid} on node '{node}'.\n"
        f"Reported Issue: {issue}\n\n"
        f"Troubleshooting Steps:\n"
        f"1. Fetch current runtime status (`get_container_status`).\n"
        f"2. Inspect configuration settings (`get_container_config`) for features, mount points, network interfaces.\n"
        f"3. Check rootfs storage utilization and task logs.\n"
        f"4. Recommend corrective actions or safe restart (`restart_container` with confirm=True if needed)."
    )


def lxc_snapshot_workflow_prompt(node: str, vmid: int, action: str = "create") -> str:
    """Prompt template guiding LXC container snapshot maintenance workflow."""
    return (
        f"Initiating LXC container snapshot workflow for Container ID {vmid} on node '{node}'.\n"
        f"Requested Action: {action.upper()}\n\n"
        f"Safety Check:\n"
        f"- Ensure filesystem consistency before creating container snapshot.\n"
        f"- Confirm parameter for destructive actions (rollback / delete).\n"
        f"- Report resulting snapshot list or UPID."
    )


def register_lxc_prompts(mcp: FastMCP) -> None:
    """Register LXC domain interactive prompts with FastMCP server."""
    mcp.prompt("provision_container")(provision_container_prompt)
    mcp.prompt("lxc_troubleshooting")(lxc_troubleshooting_prompt)
    mcp.prompt("lxc_snapshot_workflow")(lxc_snapshot_workflow_prompt)
