# Tasks: initial-scaffolding

## 1. Environment & Toolchain Configuration
- [x] 1.1 Create `pyproject.toml` with Python 3.12+ dependency configuration managed by `uv`.
- [x] 1.2 Create `ruff.toml` with linting, formatting, and import sorting rules matching `docs/12-conventions.md`.
- [x] 1.3 Create `mypy.ini` with strict type checking enabled (`strict = true`).

## 2. Directory Layout & Module Scaffolding
- [x] 2.1 Create package directory `src/proxmox_mcp/` and subpackages (`infrastructure`, `models`, `services`, `domains`, `workflows`, `utils`).
- [x] 2.2 Add `__init__.py` module entry points to `src/proxmox_mcp/` and all subpackage directories.
- [x] 2.3 Create minimal baseline entry points `src/proxmox_mcp/main.py` and `src/proxmox_mcp/config.py`.
- [x] 2.4 Create test directory structure: `tests/unit/`, `tests/integration/`, `tests/mocks/`, and `tests/conftest.py`.

## 3. Automated Quality Gate Verification
- [x] 3.1 Execute `ruff check .` to verify zero linting and formatting violations.
- [x] 3.2 Execute `mypy src` to verify strict mode static typing compliance without errors.
- [x] 3.3 Execute `pytest` to confirm test framework initialization without errors.

## Review Workload Forecast
Primary Risk Level: Low
Reviewer Focus Areas:
- Alignment of toolchain rules (`pyproject.toml`, `ruff.toml`, `mypy.ini`) with project conventions.
- Completeness of subpackage `__init__.py` files and module importability.
Estimated Review Effort: 15-20 minutes
