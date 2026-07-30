# Proposal: Initial Repository Scaffolding

## Intent
Establish the baseline project structure, Python package configuration, toolchain settings, and module layout for `proxmox-mcp` as defined in `docs/` and `AGENTS.md`.

## Scope

### In Scope
- Core configuration files: `pyproject.toml` (packaging/dependencies via `uv`), `ruff.toml` (linting/formatting), and `mypy.ini` (strict type checking).
- Package source layout in `src/proxmox_mcp/` including subpackages (`infrastructure`, `models`, `services`, `domains`, `workflows`, `utils`), `main.py`, `config.py`, and `__init__.py` files.
- Test directory structure in `tests/` (`unit/`, `integration/`, `mocks/`, `conftest.py`).
- Basic project metadata, dependency declarations, and entry point configuration.

### Out of Scope
- Functional domain implementations (VM, LXC, Cluster, Storage domain services or MCP tools).
- Live Proxmox VE API client logic or HTTP connection handling.
- CI/CD workflow automation scripts.

## Capabilities

### New Capabilities
- `project-baseline`: Standardized Python 3.12+ project configuration with `uv` package management, Ruff linter/formatter rules, MyPy strict type checking, and test framework setup.

### Modified Capabilities
- None (Initial baseline setup).

## Approach
- Create root-level toolchain configuration files matching project conventions (`ruff.toml`, `mypy.ini`, `pyproject.toml`).
- Scaffold package directories under `src/proxmox_mcp/` and `tests/` with proper `__init__.py` module declarations and minimal boilerplate placeholders.
- Verify environment setup by ensuring `ruff check`, `mypy`, and `pytest` run cleanly against the initial scaffolding.

## Affected Areas
- Root repository configuration files (`pyproject.toml`, `ruff.toml`, `mypy.ini`).
- `src/proxmox_mcp/**`
- `tests/**`

## Risks
- Toolchain configuration mismatches between Ruff, MyPy, and `uv` default behaviors.
- Mitigation: Explicitly declare Python 3.12 target versions and strictly align rules with `docs/12-conventions.md`.

## Rollback Plan
- Remove created scaffolding files and directory trees, reverting repository to initial state via Git (`git checkout` / `git clean`).

## Dependencies
- Python 3.12+ runtime environment.
- `uv` package manager.

## Success Criteria
- All baseline directories and configuration files exist according to `AGENTS.md` and `docs/12-conventions.md`.
- `ruff check .` executes with zero errors or warnings.
- `mypy src` passes in strict mode without errors.
- `pytest` executes without setup errors.
