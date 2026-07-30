# 12 — Convenciones de Desarrollo

> **Propósito**: Definir las convenciones de código, estructura, estilo y procesos del proyecto.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Convenciones de Código](#2-convenciones-de-código)
3. [Estructura de Archivos](#3-estructura-de-archivos)
4. [Naming](#4-naming)
5. [Importaciones](#5-importaciones)
6. [Docstrings y Comentarios](#6-docstrings-y-comentarios)
7. [Errores y Excepciones](#7-errores-y-excepciones)
8. [Logging](#8-logging)
9. [Configuración](#9-configuración)
10. [Commits y Git](#10-commits-y-git)
11. [Documentos Relacionados](#11-documentos-relacionados)

---

## 1. Visión General

Este documento establece las reglas de estilo y estructura que todo el código del proyecto debe seguir. Están diseñadas para mantener **consistencia**, **legibilidad** y **mantenibilidad** a medida que el proyecto crece.

### Referencias Externas

| Estándar | Referencia |
|---|---|
| Python Style | PEP 8 |
| Type Hints | PEP 484 |
| Docstrings | PEP 257 (Google Style) |
| Pydantic v2 | [Docs](https://docs.pydantic.dev/latest/) |
| MyPy strict | `--strict` flag |

---

## 2. Convenciones de Código

### Estilo General

- **Indentación**: 4 espacios (no tabs).
- **Línea máxima**: 88 caracteres (Ruff default, compatible con Black).
- **Encoding**: UTF-8.
- **Fin de línea**: LF (`\n`).
- **Trailing whitespace**: Prohibido.

### Ruff

```toml
[tool.ruff]
line-length = 88
target-version = "py312"

[tool.ruff.lint]
select = ["ALL"]  # Ruff ALL rules (reemplaza Flake8 + isort + pyupgrade + etc.)
ignore = [
    "D203",     # 1 blank line required before class docstring (incompatible with D211)
    "D213",     # Multi-line docstring summary should start at second line (D212 preferred)
    "COM812",   # Trailing comma missing (incompatible with formatter)
    "ISC001",   # Implicit string concatenation (incompatible with formatter)
    "E501",     # Line too long (ruff format handles this)
    "ANN101",   # Missing type annotation for `self` (redundant)
    "ANN102",   # Missing type annotation for `cls` (redundant)
    "F401",     # Unused import (handled by `__init__.py`)
    "D100",     # Missing docstring in public module
    "D104",     # Missing docstring in public package
    "D107",     # Missing docstring in __init__
]

[tool.ruff.lint.per-file-ignores]
"__init__.py" = ["D104", "F401"]
"tests/**" = ["D", "ANN", "S101"]  # S101: assert allowed in tests
```

### MyPy

```toml
[tool.mypy]
strict = true
python_version = "3.12"
warn_unused_ignores = true
warn_redundant_casts = true
warn_unused_configs = true
disallow_any_unimported = true

[[tool.mypy.overrides]]
module = "tests.*"
ignore_errors = true
```

---

## 3. Estructura de Archivos

### Orden Interno de un Módulo

```python
"""Module docstring."""

from __future__ import annotations  # always first

# Standard library
import enum
from dataclasses import dataclass
from typing import TYPE_CHECKING

# Third-party
import httpx
from pydantic import BaseModel

# Local
from proxmox_mcp.models.common import OperationResult
from proxmox_mcp.infrastructure.exceptions import ProxmoxError

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

# Constants (UPPER_CASE)
MAX_RETRIES = 3

# Enums
class VmStatus(enum.StrEnum):
    RUNNING = "running"
    STOPPED = "stopped"

# Exceptions
class VmError(ProxmoxError):
    ...

# Models
class VmConfig(BaseModel):
    ...

# Service
class VmService:
    ...

# Functions (module-level)
def create_service(...) -> VmService:
    ...
```

### Reglas por Archivo

- **Un `class Service` por archivo** (a menos que sean triviales).
- **Máximo ~400 líneas por archivo** (más allá de eso, dividir).
- **Archivos de tools**: un archivo por dominio (`vm/tools.py`, `lxc/tools.py`).
- **Archivos de modelos**: un archivo por dominio (`vm_models.py`, `lxc_models.py`).
- **Archivos de resources**: `resources.py` dentro del dominio.
- **Archivos de prompts**: `prompts.py` dentro del dominio.

---

## 4. Naming

| Tipo | Convención | Ejemplo |
|---|---|---|
| Módulos | `snake_case.py` | `vm_service.py` |
| Clases | `PascalCase` | `VmService`, `ProxmoxClient` |
| Funciones/métodos | `snake_case` | `get_vm_config()` |
| Atributos/parámetros | `snake_case` | `vmid`, `node_name` |
| Constantes | `UPPER_SNAKE_CASE` | `DEFAULT_TIMEOUT` |
| Enums | `PascalCase` (class) + `UPPER_SNAKE_CASE` (values) | `class VmStatus: RUNNING` |
| Variables privadas | `_snake_case` | `_client`, `_parse_response()` |
| Type vars | `T`, `T_co`, `K`, `V` (corto) | `T = TypeVar("T")` |
| Tools MCP | `snake_case` semántico | `create_vm`, `cluster_health` |
| Resources URIs | `schema://path` | `cluster://health` |
| Env vars | `UPPER_SNAKE_CASE` | `PROXMOX_HOST` |
| Modelos Pydantic | `PascalCase` | `VmCreateParams` |

### Prefijos para Recursos URI

| Recurso | Prefijo |
|---|---|
| Cluster | `cluster://` |
| Node | `node://{node}/` |
| Storage | `storage://{storage}/` |
| VM | `vm://{node}/{vmid}/` |
| Container | `container://{node}/{vmid}/` |

---

## 5. Importaciones

### Reglas

1. **Absolutas siempre**: No usar imports relativos.
2. **Un import por línea**: No agrupar en una línea.
3. **Tres grupos** separados por línea en blanco:
   - stdlib
   - third-party
   - local (proxmox_mcp.*)
4. **`TYPE_CHECKING`** para imports usados solo en type hints.
5. **No `from module import *`**.

### Correcto

```python
from __future__ import annotations

import enum
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING, Any

import httpx
from pydantic import BaseModel, Field

from proxmox_mcp.models.vm import VmConfig, VmStatus
from proxmox_mcp.infrastructure.exceptions import ProxmoxError

if TYPE_CHECKING:
    from proxmox_mcp.infrastructure.client import ProxmoxClient
```

### Incorrecto

```python
from proxmox_mcp import *
import proxmox_mcp.services
from ..infrastructure import client
```

---

## 6. Docstrings y Comentarios

### Formato

Usamos **Google Style** para docstrings:

```python
def get_vm_status(node: str, vmid: int) -> VmStatus:
    """Get the current status of a virtual machine.

    Args:
        node: Proxmox node name (e.g., "pve1").
        vmid: VM identifier (100-999999999).

    Returns:
        VmStatus with power state, CPU, memory, and uptime.

    Raises:
        VmNotFoundError: If the VM does not exist on the node.
        ProxmoxAuthError: If authentication has expired.
    """
    ...
```

### Reglas

- **Todas las funciones públicas** deben tener docstring.
- **Funciones privadas**: opcional, pero recomendado si la lógica no es obvia.
- **Tools MCP**: docstring descriptivo porque el LLM lo lee para decidir.
- **Comentarios de código**: explicar el "por qué", no el "qué".
- **No comentarios superfluos**: `# increment counter` al lado de `i += 1`.

---

## 7. Errores y Excepciones

### Jerarquía

```
ProxmoxError (base)
├── ProxmoxAuthError         # Login/token expirado
├── ProxmoxConnectionError   # Red, timeout, DNS
├── ProxmoxApiError          # Error genérico de API
│   └── ProxmoxNotFoundError  # 404
│   └── ProxmoxBadRequestError  # 400
│   └── ProxmoxConflictError  # 409
├── VmNotFoundError          # VM 404 específico
├── VmOperationError         # Fallo en operación de VM
├── LxcNotFoundError         # CT 404 específico
├── LxcOperationError        # Fallo en operación de CT
├── StorageNotFoundError     # Storage 404
├── ConfirmationRequiredError # Falta confirmación
└── PermissionDeniedError    # Permiso insuficiente
```

### Reglas

- **Nunca `raise Exception`** sin una subclase específica.
- **Nunca `except Exception: pass`** — como mínimo loguear.
- **Propagar errores** con contexto adicional.
- **Crear excepción específica** cuando se necesita manejo diferenciado.

---

## 8. Logging

### Logger

Usar Loguru con un logger por módulo:

```python
from loguru import logger

class VmService:
    async def start_vm(self, node: str, vmid: int) -> OperationResult:
        logger.info("Starting VM {vmid} on {node}", vmid=vmid, node=node)
        ...
        logger.success("VM {vmid} started", vmid=vmid)
```

### Niveles

| Nivel | Uso |
|---|---|
| `TRACE` | Datos de request/response (solo debugging) |
| `DEBUG` | Estados intermedios, decisiones |
| `INFO` | Operaciones iniciadas/completadas |
| `SUCCESS` | Operaciones exitosas importantes |
| `WARNING` | Comportamiento inesperado no crítico |
| `ERROR` | Error operativo (con recuperación) |
| `CRITICAL` | Error no recuperable (shutdown) |

### Reglas

- Los logs de errores deben incluir el **contexto necesario** para debugging.
- No loguear **secrets** (contraseñas, tokens, claves SSH).
- Usar **formato estructurado** (key=value) cuando sea posible.

---

## 9. Configuración

### Variables de Entorno

| Variable | Default | Descripción |
|---|---|---|
| `PROXMOX_HOST` | — | Host/IP del nodo/cluster |
| `PROXMOX_PORT` | 8006 | Puerto HTTPS |
| `PROXMOX_USER` | — | Usuario (e.g., `root@pam`) |
| `PROXMOX_PASSWORD` | — | Contraseña |
| `PROXMOX_TOKEN_NAME` | — | Nombre del API token |
| `PROXMOX_TOKEN_VALUE` | — | Valor del API token |
| `PROXMOX_VERIFY_SSL` | true | Verificar certificado SSL |
| `MCP_PERMISSION_LEVEL` | `read_only` | Nivel de permiso por defecto |
| `AUDIT_LOG_FILE` | `audit.log` | Archivo de auditoría |

### Validación

Toda configuración se valida al arrancar el servidor:

```python
from proxmox_mcp.config import Settings

settings = Settings()  # Valida al instanciar
```

Si falta una variable obligatoria, el servidor falla al arrancar con un mensaje claro.

---

## 10. Commits y Git

### Formato de Commits

Usamos **Conventional Commits**:

```
<type>(<scope>): <description>

[optional body]
[optional footer]
```

### Tipos

| Tipo | Uso |
|---|---|
| `feat` | Nueva funcionalidad |
| `fix` | Corrección de bug |
| `docs` | Documentación |
| `refactor` | Refactorización (sin cambio funcional) |
| `test` | Tests |
| `chore` | Mantenimiento (CI, config, dependencias) |
| `style` | Formato, linting |
| `perf` | Performance |

### Ejemplos

```
feat(vm): add cloud-init configuration tool

Implement configure_cloudinit tool that accepts network config,
user data, and custom CI config for VM provisioning.

Closes #42
```

```
fix(client): handle empty response body on 204

Proxmox returns 204 No Content for delete operations.
ProxmoxClient was trying to parse the body as JSON.
```

### Reglas

1. **Commits atómicos**: un cambio lógico por commit.
2. **Línea de asunto**: máximo 72 caracteres.
3. **Modo imperativo**: "add" no "added" / "adds".
4. **Referenciar issues**: `Closes #N`, `Refs #N`.
5. **Mensaje en inglés** (proyecto internacional).
6. **No commits de WIP** — commits deben estar completos.

---

## 11. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`07-security-audit.md`](07-security-audit.md) | Seguridad y permisos |
| [`10-testing.md`](10-testing.md) | Testing y herramientas |
| [`AGENTS.md`](../AGENTS.md) | Guía para agentes de IA |
