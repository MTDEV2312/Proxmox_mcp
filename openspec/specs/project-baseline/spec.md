# project-baseline Specification

## Intent
Define the initial repository scaffolding, directory layout, dependency management, and toolchain configurations for `proxmox-mcp`.

## Requirements

### Requirement 1: Package and Test Directory Structure
The repository MUST organize package source code under `src/proxmox_mcp/` and tests under `tests/`.
- `src/proxmox_mcp/` MUST contain `infrastructure/`, `models/`, `services/`, `domains/`, `workflows/`, and `utils/` subpackages.
- Every package and subpackage directory MUST contain an `__init__.py` file.
- The `tests/` directory MUST contain `unit/`, `integration/`, `mocks/` subdirectories and a `conftest.py` entry point.

### Requirement 2: Toolchain Configuration
The project MUST configure toolchain settings in the repository root for packaging, linting, and type checking.
- Package dependencies and metadata MUST be declared in `pyproject.toml` targeting Python 3.12+ managed by `uv`.
- Code style, formatting, and linting rules MUST be declared in `ruff.toml`.
- Static type checking MUST be configured in `mypy.ini` with strict mode enabled (`strict = true`).

### Requirement 3: Automated Quality Gate Compliance
The repository baseline MUST pass all standard code quality checks without errors.
- `ruff check .` MUST execute with zero linting or formatting violations.
- `mypy src` MUST execute in strict mode with zero type errors.
- `pytest` MUST execute without framework errors or missing module failures.

## Scenarios

### Scenario 1: Scaffolded Directory Verification
- Given the repository root after initial scaffolding setup
- When inspecting the directory structure
- Then `src/proxmox_mcp/` MUST contain all required subpackages (`infrastructure`, `models`, `services`, `domains`, `workflows`, `utils`)
- And each subpackage MUST contain an `__init__.py` module file
- And `tests/` MUST contain `unit/`, `integration/`, `mocks/`, and `conftest.py`.

### Scenario 2: Toolchain Verification Execution
- Given valid root configuration files (`pyproject.toml`, `ruff.toml`, `mypy.ini`)
- When developer verification commands (`ruff check .`, `mypy src`, `pytest`) are executed
- Then `ruff check .` MUST exit with status code 0 and report no linting errors
- And `mypy src` MUST exit with status code 0 under strict type checking rules
- And `pytest` MUST exit with status code 0 without collection or setup failures.

### Scenario 3: Subpackage Module Importability
- Given the `proxmox_mcp` package installed or available in python module search path
- When any core subpackage module is imported
- Then `proxmox_mcp.infrastructure`, `proxmox_mcp.models`, `proxmox_mcp.services`, `proxmox_mcp.domains`, `proxmox_mcp.workflows`, and `proxmox_mcp.utils` MUST resolve successfully without `ImportError` or `ModuleNotFoundError`.
