"""Typed exception hierarchy for Proxmox MCP."""

from __future__ import annotations


class ProxmoxMcpError(Exception):
    """Base exception for all Proxmox MCP errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.endpoint = endpoint

    def __str__(self) -> str:
        """Return formatted error message string."""
        parts = [self.message]
        if self.status_code is not None:
            parts.append(f"(status: {self.status_code})")
        if self.endpoint is not None:
            parts.append(f"(endpoint: {self.endpoint})")
        return " ".join(parts)


class ProxmoxApiError(ProxmoxMcpError):
    """Exception raised when Proxmox VE API returns an error status code."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class ValidationError(ProxmoxApiError):
    """Exception raised for HTTP 400 or parameter validation failures."""

    def __init__(
        self,
        message: str = "Invalid parameters or request format",
        status_code: int | None = 400,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class AuthenticationError(ProxmoxApiError):
    """Exception raised for HTTP 401 authentication failures."""

    def __init__(
        self,
        message: str = "Authentication failed",
        status_code: int | None = 401,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class PermissionDeniedError(ProxmoxApiError):
    """Exception raised for HTTP 403 authorization failures."""

    def __init__(
        self,
        message: str = "Permission denied",
        status_code: int | None = 403,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class ResourceNotFoundError(ProxmoxApiError):
    """Exception raised for HTTP 404 resource not found errors."""

    def __init__(
        self,
        message: str = "Resource not found",
        status_code: int | None = 404,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class ConflictError(ProxmoxApiError):
    """Exception raised for HTTP 409 resource conflict errors."""

    def __init__(
        self,
        message: str = "Resource state conflict",
        status_code: int | None = 409,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class ConfirmationRequiredError(ProxmoxMcpError):
    """Exception raised when a destructive operation lacks confirm=true."""

    def __init__(
        self,
        message: str = "Confirmation required for destructive operation",
        status_code: int | None = None,
        endpoint: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)


class IpAccessDeniedError(PermissionDeniedError):
    """Exception raised when client IP address is not permitted by whitelist configuration."""

    def __init__(
        self,
        message: str = "Client IP access denied by security whitelist policy",
        status_code: int | None = 403,
        endpoint: str | None = None,
        ip_address: str | None = None,
    ) -> None:
        super().__init__(message=message, status_code=status_code, endpoint=endpoint)
        self.ip_address = ip_address

