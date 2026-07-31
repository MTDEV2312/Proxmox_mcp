"""Data models for Proxmox MCP automation workflows."""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class StepStatus(StrEnum):
    """Execution status of an individual workflow step or workflow."""

    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class StepResult(BaseModel):
    """Result and execution trace of a single step within a workflow."""

    step_name: str = Field(min_length=1, description="Unique name of the workflow step")
    status: StepStatus = Field(default=StepStatus.PENDING, description="Execution status")
    duration_seconds: float = Field(default=0.0, ge=0.0, description="Step duration in seconds")
    error: str | None = Field(default=None, description="Failure description if failed")
    details: dict[str, Any] = Field(default_factory=dict, description="Step output or context details")

    @field_validator("duration_seconds")
    @classmethod
    def validate_duration(cls, v: float) -> float:
        """Validate duration is non-negative and round to 4 decimals."""
        if v < 0.0:
            raise ValueError("duration_seconds must be non-negative")
        return round(v, 4)


class WorkflowResult(BaseModel):
    """Overall execution result and step traces of a multi-step workflow."""

    workflow_id: str = Field(min_length=1, description="Unique identifier for workflow run")
    status: StepStatus = Field(default=StepStatus.PENDING, description="Overall workflow status")
    steps: list[StepResult] = Field(default_factory=list, description="Ordered step execution results")
    rollback_executed: bool = Field(default=False, description="Whether cleanup rollback was executed")
    total_duration_seconds: float = Field(
        default=0.0, ge=0.0, description="Total workflow duration in seconds"
    )
    details: dict[str, Any] = Field(default_factory=dict, description="Global workflow summary or data")

    @field_validator("total_duration_seconds")
    @classmethod
    def validate_total_duration(cls, v: float) -> float:
        """Validate total duration is non-negative and round to 4 decimals."""
        if v < 0.0:
            raise ValueError("total_duration_seconds must be non-negative")
        return round(v, 4)


class ProvisioningParams(BaseModel):
    """Parameters for VM/LXC automated provisioning workflow."""

    node: str = Field(min_length=1, description="Proxmox node name")
    name: str = Field(min_length=1, description="Target VM/LXC hostname")
    resource_type: str = Field(
        default="vm",
        pattern="^(vm|lxc)$",
        description="Resource type to provision ('vm' or 'lxc')",
    )
    vmid: int | None = Field(default=None, ge=1, description="Target VM/LXC ID")
    template_id: int | None = Field(default=None, ge=1, description="Source template ID to clone")
    memory: int = Field(default=2048, ge=16, description="Memory in MB")
    cores: int = Field(default=2, ge=1, description="CPU core count")
    sockets: int = Field(default=1, ge=1, description="CPU socket count")
    storage: str | None = Field(default=None, description="Target storage pool")
    disk_size: str | None = Field(default=None, description="Disk volume size (e.g., '32G')")
    net0: str | None = Field(default="virtio,bridge=vmbr0", description="Network device config")
    ostype: str | None = Field(default=None, description="Guest OS type")
    start_after_create: bool = Field(
        default=False, description="Whether to start resource after creation"
    )


class BulkOpParams(BaseModel):
    """Parameters for batch operations across multiple VMs/LXCs."""

    action: str = Field(
        pattern="^(start|stop|shutdown|pause|resume)$",
        description="Bulk lifecycle action",
    )
    resource_type: str = Field(
        default="all",
        pattern="^(vm|lxc|all)$",
        description="Filter by resource category",
    )
    node: str | None = Field(default=None, description="Filter by node name")
    tags: list[str] = Field(default_factory=list, description="Filter resources matching tag list")
    vmids: list[int] = Field(default_factory=list, description="Explicit list of VM/LXC IDs")
    stop_on_error: bool = Field(
        default=False, description="Halt batch execution if an individual step fails"
    )
    confirm: bool = Field(
        default=False, description="Confirmation flag required for destructive bulk actions"
    )

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, v: list[str]) -> list[str]:
        """Sanitize tag list by stripping whitespace and removing empty items."""
        return [t.strip() for t in v if t and t.strip()]


class BackupFlowParams(BaseModel):
    """Parameters for multi-step automated backup workflow."""

    node: str = Field(min_length=1, description="Proxmox node name")
    vmid: int = Field(ge=1, description="Target VM/LXC ID")
    resource_type: str = Field(
        default="vm",
        pattern="^(vm|lxc)$",
        description="Resource type ('vm' or 'lxc')",
    )
    storage: str = Field(min_length=1, description="Target backup storage pool")
    mode: str = Field(
        default="snapshot",
        pattern="^(snapshot|suspend|stop)$",
        description="Vzdump backup mode",
    )
    compress: str = Field(
        default="zstd",
        pattern="^(0|1|gzip|lzo|zstd)$",
        description="Backup compression algorithm",
    )
    create_pre_snapshot: bool = Field(
        default=True, description="Create pre-backup snapshot before vzdump"
    )
    remove_pre_snapshot: bool = Field(
        default=True, description="Clean up pre-backup snapshot after vzdump"
    )


class ClusterCheckParams(BaseModel):
    """Parameters for cluster readiness and health check workflow."""

    min_free_storage_bytes: int = Field(
        default=10 * 1024 * 1024 * 1024,
        ge=0,
        description="Minimum free storage threshold in bytes (default 10GB)",
    )
    check_quorum: bool = Field(default=True, description="Verify cluster quorum status")
    check_node_health: bool = Field(default=True, description="Verify all node health states")
    check_storage: bool = Field(default=True, description="Verify storage pool space and status")
