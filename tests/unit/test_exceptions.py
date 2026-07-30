"""Unit tests for typed exception hierarchy."""

from __future__ import annotations

import pytest

from proxmox_mcp.infrastructure.exceptions import (
    AuthenticationError,
    ConfirmationRequiredError,
    ConflictError,
    PermissionDeniedError,
    ProxmoxApiError,
    ProxmoxMcpError,
    ResourceNotFoundError,
    ValidationError,
)


def test_exception_inheritance() -> None:
    """Verify that all custom exceptions inherit from ProxmoxMcpError."""
    assert issubclass(ProxmoxApiError, ProxmoxMcpError)
    assert issubclass(ValidationError, ProxmoxApiError)
    assert issubclass(AuthenticationError, ProxmoxApiError)
    assert issubclass(PermissionDeniedError, ProxmoxApiError)
    assert issubclass(ResourceNotFoundError, ProxmoxApiError)
    assert issubclass(ConflictError, ProxmoxApiError)
    assert issubclass(ConfirmationRequiredError, ProxmoxMcpError)


def test_exception_attributes_and_defaults() -> None:
    """Verify status codes, messages, and endpoints on exception instances."""
    val_err = ValidationError("Bad param", endpoint="/nodes/pve1/qemu")
    assert val_err.status_code == 400
    assert val_err.endpoint == "/nodes/pve1/qemu"
    assert val_err.message == "Bad param"

    auth_err = AuthenticationError(endpoint="/access/ticket")
    assert auth_err.status_code == 401
    assert auth_err.endpoint == "/access/ticket"

    perm_err = PermissionDeniedError()
    assert perm_err.status_code == 403

    not_found = ResourceNotFoundError(endpoint="/nodes/pve1/qemu/999")
    assert not_found.status_code == 404

    conflict = ConflictError()
    assert conflict.status_code == 409

    confirm = ConfirmationRequiredError()
    assert confirm.status_code is None


def test_exception_str_representation() -> None:
    """Verify string formatting of exception instances."""
    err = ProxmoxApiError(message="Server failure", status_code=500, endpoint="/cluster/status")
    assert "Server failure" in str(err)
    assert "status: 500" in str(err)
    assert "endpoint: /cluster/status" in str(err)
