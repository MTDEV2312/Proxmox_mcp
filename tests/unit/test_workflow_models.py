"""Unit tests for workflow data models and parameter validation."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from proxmox_mcp.models.workflows import (
    BackupFlowParams,
    BulkOpParams,
    ClusterCheckParams,
    ProvisioningParams,
    StepResult,
    StepStatus,
    WorkflowResult,
)


def test_step_status_enum_values() -> None:
    assert StepStatus.PENDING.value == "pending"
    assert StepStatus.RUNNING.value == "running"
    assert StepStatus.SUCCESS.value == "success"
    assert StepStatus.FAILED.value == "failed"
    assert StepStatus.ROLLED_BACK.value == "rolled_back"


def test_step_result_instantiation_and_validation() -> None:
    step = StepResult(
        step_name="create_vm",
        status=StepStatus.SUCCESS,
        duration_seconds=1.23456,
        details={"vmid": 100},
    )
    assert step.step_name == "create_vm"
    assert step.status == StepStatus.SUCCESS
    assert step.duration_seconds == 1.2346
    assert step.details == {"vmid": 100}

    with pytest.raises(ValidationError):
        StepResult(step_name="test", duration_seconds=-0.5)


def test_workflow_result_instantiation_and_serialization() -> None:
    step1 = StepResult(step_name="step_1", status=StepStatus.SUCCESS, duration_seconds=0.5)
    step2 = StepResult(step_name="step_2", status=StepStatus.FAILED, error="Timeout")

    wf = WorkflowResult(
        workflow_id="wf-123",
        status=StepStatus.FAILED,
        steps=[step1, step2],
        rollback_executed=True,
        total_duration_seconds=1.5,
        details={"node": "pve1"},
    )

    assert wf.workflow_id == "wf-123"
    assert wf.status == StepStatus.FAILED
    assert len(wf.steps) == 2
    assert wf.rollback_executed is True
    assert wf.total_duration_seconds == 1.5

    data = wf.model_dump()
    assert data["workflow_id"] == "wf-123"
    assert data["status"] == "failed"
    assert data["steps"][0]["status"] == "success"
    assert data["steps"][1]["error"] == "Timeout"

    with pytest.raises(ValidationError):
        WorkflowResult(workflow_id="wf-1", total_duration_seconds=-1.0)


def test_provisioning_params_validation() -> None:
    params = ProvisioningParams(node="pve1", name="test-vm", memory=4096, cores=4)
    assert params.node == "pve1"
    assert params.name == "test-vm"
    assert params.resource_type == "vm"
    assert params.memory == 4096

    with pytest.raises(ValidationError):
        ProvisioningParams(node="pve1", name="test", resource_type="invalid_type")

    with pytest.raises(ValidationError):
        ProvisioningParams(node="pve1", name="test", memory=8)  # < 16 MB


def test_bulk_op_params_validation_and_tag_cleaning() -> None:
    params = BulkOpParams(action="start", tags=[" dev ", "", "prod "])
    assert params.action == "start"
    assert params.tags == ["dev", "prod"]
    assert params.confirm is False

    with pytest.raises(ValidationError):
        BulkOpParams(action="invalid_action")


def test_backup_flow_params_validation() -> None:
    params = BackupFlowParams(node="pve1", vmid=100, storage="local-backup", mode="snapshot")
    assert params.node == "pve1"
    assert params.vmid == 100
    assert params.storage == "local-backup"
    assert params.mode == "snapshot"
    assert params.compress == "zstd"

    with pytest.raises(ValidationError):
        BackupFlowParams(node="pve1", vmid=100, storage="local", mode="invalid_mode")


def test_cluster_check_params_defaults() -> None:
    params = ClusterCheckParams()
    assert params.min_free_storage_bytes == 10737418240
    assert params.check_quorum is True
    assert params.check_node_health is True
    assert params.check_storage is True

    with pytest.raises(ValidationError):
        ClusterCheckParams(min_free_storage_bytes=-100)
