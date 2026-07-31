"""Unit tests for workflow automation orchestrators with respx mocked endpoints."""

from __future__ import annotations

import pytest
import respx
from httpx import Response

from proxmox_mcp.config import Settings
from proxmox_mcp.infrastructure.client import ProxmoxClient
from proxmox_mcp.models.workflows import (
    BackupFlowParams,
    BulkOpParams,
    ClusterCheckParams,
    ProvisioningParams,
    StepStatus,
)
from proxmox_mcp.services.cluster_service import ClusterService
from proxmox_mcp.services.lxc_service import LxcService
from proxmox_mcp.services.node_service import NodeService
from proxmox_mcp.services.storage_service import StorageService
from proxmox_mcp.services.vm_service import VmService
from proxmox_mcp.workflows.backup_flow import execute_backup_flow
from proxmox_mcp.workflows.bulk_operations import execute_bulk_operation
from proxmox_mcp.workflows.cluster_check import execute_cluster_check
from proxmox_mcp.workflows.provisioning import execute_provisioning_workflow


@pytest.fixture
def mock_client() -> ProxmoxClient:
    settings = Settings(
        proxmox_host="pve.example.com",
        proxmox_port=8006,
        proxmox_token_id="root@pam!test",
        proxmox_token_secret="secret-token-1234",
    )
    return ProxmoxClient(settings=settings)


@pytest.mark.asyncio
async def test_provisioning_workflow_success(mock_client: ProxmoxClient) -> None:
    vm_svc = VmService(mock_client)
    lxc_svc = LxcService(mock_client)

    params = ProvisioningParams(
        node="pve1",
        name="web-app",
        vmid=105,
        memory=2048,
        cores=2,
        start_after_create=True,
    )

    with respx.mock:
        # Create VM
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001000:00000000:60A00000:qmcreate:105:root@pam:"}
            )
        )
        # Start VM
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/105/status/start").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001001:00000000:60A00000:qmstart:105:root@pam:"}
            )
        )

        wf_result = await execute_provisioning_workflow(
            params, vm_service=vm_svc, lxc_service=lxc_svc
        )

        assert wf_result.status == StepStatus.SUCCESS
        assert wf_result.rollback_executed is False
        assert len(wf_result.steps) == 4
        assert wf_result.steps[0].step_name == "validate_params"
        assert wf_result.steps[1].step_name == "create_resource"
        assert wf_result.steps[2].step_name == "configure_resource"
        assert wf_result.steps[3].step_name == "start_and_verify"


@pytest.mark.asyncio
async def test_provisioning_workflow_failure_with_rollback(mock_client: ProxmoxClient) -> None:
    vm_svc = VmService(mock_client)
    lxc_svc = LxcService(mock_client)

    params = ProvisioningParams(
        node="pve1",
        name="failed-app",
        vmid=106,
        disk_size="20G",
        start_after_create=False,
    )

    with respx.mock:
        # Create VM succeeds
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001002:00000000:60A00000:qmcreate:106:root@pam:"}
            )
        )
        # Configure step (resize disk) fails with HTTP 500
        respx.put("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/106/resize").mock(
            return_value=Response(500, json={"errors": "Disk resize error"})
        )
        # Rollback (delete VM) succeeds
        respx.delete("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/106").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001003:00000000:60A00000:qmdestroy:106:root@pam:"}
            )
        )

        wf_result = await execute_provisioning_workflow(
            params, vm_service=vm_svc, lxc_service=lxc_svc
        )

        assert wf_result.status == StepStatus.FAILED
        assert wf_result.rollback_executed is True
        assert any(s.status == StepStatus.FAILED for s in wf_result.steps)


@pytest.mark.asyncio
async def test_bulk_operation_execution(mock_client: ProxmoxClient) -> None:
    vm_svc = VmService(mock_client)
    cluster_svc = ClusterService(mock_client)

    params = BulkOpParams(action="shutdown", vmids=[100, 101], node="pve1")

    with respx.mock:
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/status/shutdown").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001004:00000000:60A00000:qmshutdown:100:root@pam:"}
            )
        )
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/101/status/shutdown").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001005:00000000:60A00000:qmshutdown:101:root@pam:"}
            )
        )

        wf_result = await execute_bulk_operation(
            params, vm_service=vm_svc, cluster_service=cluster_svc
        )

        assert wf_result.status == StepStatus.SUCCESS
        assert len(wf_result.steps) == 2
        assert wf_result.details["success_count"] == 2
        assert wf_result.details["failed_count"] == 0


@pytest.mark.asyncio
async def test_bulk_operation_error_isolation(mock_client: ProxmoxClient) -> None:
    vm_svc = VmService(mock_client)
    cluster_svc = ClusterService(mock_client)

    params = BulkOpParams(action="shutdown", vmids=[100, 101], node="pve1", stop_on_error=False)

    with respx.mock:
        # VM 100 shutdown succeeds
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/status/shutdown").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001004:00000000:60A00000:qmshutdown:100:root@pam:"}
            )
        )
        # VM 101 shutdown fails
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/101/status/shutdown").mock(
            return_value=Response(500, json={"errors": "VM is locked"})
        )

        wf_result = await execute_bulk_operation(
            params, vm_service=vm_svc, cluster_service=cluster_svc
        )

        assert len(wf_result.steps) == 2
        assert wf_result.steps[0].status == StepStatus.SUCCESS
        assert wf_result.steps[1].status == StepStatus.FAILED
        assert wf_result.details["success_count"] == 1
        assert wf_result.details["failed_count"] == 1


@pytest.mark.asyncio
async def test_backup_flow_success(mock_client: ProxmoxClient) -> None:
    storage_svc = StorageService(mock_client)
    vm_svc = VmService(mock_client)
    lxc_svc = LxcService(mock_client)

    params = BackupFlowParams(
        node="pve1",
        vmid=100,
        storage="local-backup",
        create_pre_snapshot=True,
        remove_pre_snapshot=True,
    )

    with respx.mock:
        # Storage check
        respx.get("https://pve.example.com:8006/api2/json/nodes/pve1/storage/local-backup/status").mock(
            return_value=Response(
                200, json={"data": {"storage": "local-backup", "status": "active", "total": 1000, "used": 200}}
            )
        )
        # Snapshot create
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001006:00000000:60A00000:qmsnapshot:100:root@pam:"}
            )
        )
        # Vzdump call
        respx.post("https://pve.example.com:8006/api2/json/nodes/pve1/vzdump").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001007:00000000:60A00000:vzdump:100:root@pam:"}
            )
        )
        # Task status poll
        respx.get(url__startswith="https://pve.example.com:8006/api2/json/nodes/pve1/tasks/").mock(
            return_value=Response(
                200, json={"data": {"status": "stopped", "exitstatus": "OK"}}
            )
        )
        # Delete snapshot
        respx.delete(url__startswith="https://pve.example.com:8006/api2/json/nodes/pve1/qemu/100/snapshot/").mock(
            return_value=Response(
                200, json={"data": "UPID:pve1:00001008:00000000:60A00000:qmdelsnapshot:100:root@pam:"}
            )
        )

        wf_result = await execute_backup_flow(
            params, storage_service=storage_svc, vm_service=vm_svc, lxc_service=lxc_svc
        )

        assert wf_result.status == StepStatus.SUCCESS, f"Steps: {wf_result.steps}, Details: {wf_result.details}"
        assert len(wf_result.steps) == 4
        assert wf_result.steps[0].step_name == "storage_precheck"
        assert wf_result.steps[1].step_name == "create_pre_snapshot"
        assert wf_result.steps[2].step_name == "execute_vzdump"
        assert wf_result.steps[3].step_name == "post_backup_cleanup"


@pytest.mark.asyncio
async def test_cluster_check_workflow_success(mock_client: ProxmoxClient) -> None:
    cluster_svc = ClusterService(mock_client)
    node_svc = NodeService(mock_client)
    storage_svc = StorageService(mock_client)

    params = ClusterCheckParams(min_free_storage_bytes=1000)

    with respx.mock:
        # Cluster status (quorum)
        respx.get("https://pve.example.com:8006/api2/json/cluster/status").mock(
            return_value=Response(
                200, json={"data": [{"type": "cluster", "quorate": 1}, {"type": "node", "name": "pve1"}]}
            )
        )
        # Cluster resources
        respx.get("https://pve.example.com:8006/api2/json/cluster/resources").mock(
            return_value=Response(
                200, json={"data": [{"type": "node", "name": "pve1", "status": "online"}]}
            )
        )
        # List nodes
        respx.get("https://pve.example.com:8006/api2/json/nodes").mock(
            return_value=Response(
                200, json={"data": [{"node": "pve1", "status": "online"}]}
            )
        )
        # List storage
        respx.get("https://pve.example.com:8006/api2/json/storage").mock(
            return_value=Response(
                200, json={"data": [{"storage": "local", "type": "dir", "status": "active", "total": 100000, "used": 50000}]}
            )
        )
        # Cluster tasks
        respx.get("https://pve.example.com:8006/api2/json/cluster/tasks").mock(
            return_value=Response(
                200, json={"data": []}
            )
        )

        wf_result = await execute_cluster_check(
            params, cluster_service=cluster_svc, node_service=node_svc, storage_service=storage_svc
        )

        assert wf_result.status == StepStatus.SUCCESS
        assert len(wf_result.steps) == 4
        assert wf_result.details["readiness"] == "ready"
