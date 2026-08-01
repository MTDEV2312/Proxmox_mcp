"""Structured JSON audit logger for Proxmox MCP."""

from __future__ import annotations

import sys
from pathlib import Path

from loguru import logger

from proxmox_mcp.config import Settings
from proxmox_mcp.models.security import AuditEntry


class AuditLogger:
    """Logs AuditEntry records to JSON lines file, stderr, or stdout."""

    def __init__(
        self,
        settings: Settings | None = None,
        file_path: str | Path | None = None,
        to_stdout: bool = False,
        to_stderr: bool = False,
    ) -> None:
        self.settings = settings or Settings()
        self.enabled = self.settings.mcp_audit_enabled
        self.file_path = Path(file_path or self.settings.audit_log_file)
        self.to_stdout = to_stdout
        self.to_stderr = to_stderr

    def log(self, entry: AuditEntry) -> None:
        """Record an audit entry to configured outputs."""
        if not self.enabled:
            return

        json_line = entry.model_dump_json()

        if self.to_stdout:
            sys.stdout.write(f"{json_line}\n")
            sys.stdout.flush()

        if self.to_stderr:
            sys.stderr.write(f"{json_line}\n")
            sys.stderr.flush()

        if self.file_path:
            try:
                self.file_path.parent.mkdir(parents=True, exist_ok=True)
                with self.file_path.open("a", encoding="utf-8") as f:
                    f.write(f"{json_line}\n")
            except Exception as err:
                logger.error("Failed to write audit entry to file {}: {}", self.file_path, err)
