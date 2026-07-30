"""FastMCP Prompts for QEMU Virtual Machine workflows."""

from __future__ import annotations

from fastmcp import FastMCP


def provision_vm_prompt(
    node: str,
    name: str,
    template_id: int | None = None,
    memory_mb: int = 2048,
    cpu_cores: int = 2,
) -> str:
    """Prompt template guiding VM provisioning workflow."""
    tpl_clause = (
        f"Cloning from template ID {template_id}."
        if template_id
        else "Creating a new clean VM instance."
    )
    return (
        f"Please prepare provisioning for VM '{name}' on node '{node}'.\n"
        f"Hardware Allocation:\n"
        f"- Memory: {memory_mb} MB\n"
        f"- CPU Cores: {cpu_cores}\n"
        f"{tpl_clause}\n"
        f"Steps:\n"
        f"1. Validate node capacity and target VM ID.\n"
        f"2. Issue VM creation/cloning command.\n"
        f"3. Verify creation status."
    )


def vm_snapshot_workflow_prompt(node: str, vmid: int, action: str = "create") -> str:
    """Prompt template guiding VM snapshot maintenance workflow."""
    return (
        f"Initiating VM snapshot workflow for VM ID {vmid} on node '{node}'.\n"
        f"Requested Action: {action.upper()}\n\n"
        f"Safety Check:\n"
        f"- Ensure disk write consistency before creating snapshot.\n"
        f"- Confirm parameter for destructive actions (rollback / delete).\n"
        f"- Report resulting snapshot tree or UPID."
    )


def cloudinit_config_prompt(node: str, vmid: int, ciuser: str = "admin") -> str:
    """Prompt template guiding Cloud-Init configuration and drive setup workflow."""
    return (
        f"Initiating Cloud-Init configuration workflow for VM ID {vmid} on node '{node}'.\n"
        f"Target Administrative User: '{ciuser}'\n\n"
        f"Workflow Steps:\n"
        f"1. Retrieve current VM configuration (`get_vm_config`).\n"
        f"2. Configure Cloud-Init user credentials, network interfaces, or SSH keys (`configure_cloudinit_vm`).\n"
        f"3. Verify auto-binding of Cloud-Init drive (ide2).\n"
        f"4. Regenerate Cloud-Init ISO image (`regenerate_cloudinit_vm`)."
    )


def register_vm_prompts(mcp: FastMCP) -> None:
    """Register VM domain interactive prompts with FastMCP server."""
    mcp.prompt("provision_vm")(provision_vm_prompt)
    mcp.prompt("vm_snapshot_workflow")(vm_snapshot_workflow_prompt)
    mcp.prompt("cloudinit_config")(cloudinit_config_prompt)
