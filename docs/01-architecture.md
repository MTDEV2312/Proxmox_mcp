# 01 — Arquitectura General

> **Propósito**: Definir la arquitectura completa del proyecto proxmox-mcp, sus principios de diseño, capas, flujo de datos y estructura de directorios.

---

## Índice

1. [Visión del Proyecto](#1-visión-del-proyecto)
2. [Principios de Diseño](#2-principios-de-diseño)
3. [Arquitectura de Capas](#3-arquitectura-de-capas)
4. [Estructura de Directorios](#4-estructura-de-directorios)
5. [Flujo de Datos](#5-flujo-de-datos)
6. [Dependencias entre Módulos](#6-dependencias-entre-módulos)
7. [Gestión de Configuración](#7-gestión-de-configuración)
8. [Documentos Relacionados](#8-documentos-relacionados)

---

## 1. Visión del Proyecto

**Nombre**: `proxmox-mcp`

**Propósito**: Servidor MCP que permite administrar completamente un homelab Proxmox VE mediante lenguaje natural. NO es un wrapper de la API REST. Es un sistema de orquestación de alto nivel que abstrae la complejidad de la API detrás de herramientas semánticas.

**Prioridad absoluta**: Administración completa del ciclo de vida de máquinas virtuales (QEMU) y contenedores (LXC). Todo lo demás (Storage, Cluster, Nodes, Network, Firewall) existe para dar soporte a esas operaciones.

**Filosofía de diseño**: Cada herramienta MCP representa una **intención del usuario**, no un endpoint HTTP. Cuando el usuario dice "crea una VM Ubuntu con 4GB de RAM", el MCP interpreta esa intención y ejecuta las llamadas necesarias a la API internamente.

---

## 2. Principios de Diseño

| Principio | Aplicación |
|---|---|
| **SOLID** | Cada dominio tiene una única responsabilidad. ProxmoxClient es abierto a extensión, cerrado a modificación. Las tools dependen de abstracciones (services), no de implementaciones concretas. |
| **Clean Architecture** | Flujo estricto: Tool → Domain Service → ProxmoxClient → API REST. Las dependencias apuntan hacia adentro. Sin dependencias circulares. |
| **Domain-Driven Design** | Cada dominio encapsula completamente su lógica: modelos, servicios, tools. Un dominio no conoce la implementación interna de otro. |
| **Tipado fuerte** | Pydantic v2 en cada boundary. Return types tipados. MyPy strict mode. |
| **Fail loudly** | Errores explícitos con excepciones tipadas. Nunca `except Exception: pass`. El MCP traduce excepciones internas en `ToolError`. |
| **Seguridad por diseño** | Permisos por herramienta. Confirmación explícita en operaciones destructivas. Auditoría automática. |
| **Convención sobre configuración** | Nombres predecibles. Estructura de carpetas consistente. |

---

## 3. Arquitectura de Capas

```
┌─────────────────────────────────────────────────────────┐
│                    MCP Protocol Layer                     │
│                                                          │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
│  │  Tools   │  │Resources │  │ Prompts  │  │ Middle. │ │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘  └────┬────┘ │
│       │              │              │              │      │
├───────┼──────────────┼──────────────┼──────────────┼──────┤
│       │         Domain Services     │              │      │
│  ┌────┴───┐  ┌──────┴────┐  ┌──────┴────┐  ┌─────┴───┐ │
│  │   VM   │  │   LXC    │  │  Storage  │  │ Cluster │ │
│  │Service │  │ Service  │  │  Service  │  │ Service │ │
│  └────┬───┘  └──────┬────┘  └──────┬────┘  └────┬────┘ │
│       │             │              │             │      │
├───────┼─────────────┼──────────────┼─────────────┼──────┤
│       │        Infrastructure Layer │             │      │
│       │   ┌─────────┴──────────┐    │             │      │
│       │   │   ProxmoxClient    │◄───┼─────────────┘      │
│       │   │   AuthManager      │                        │
│       │   │   AuditLogger      │                        │
│       │   └─────────┬──────────┘                        │
├───────┼─────────────┼────────────────────────────────────┤
│       │        External API                              │
│       │   Proxmox VE REST API (HTTPS :8006)             │
└─────────────────────────────────────────────────────────┘
```

### Descripción de las Capas

#### Capa MCP (Protocol Layer)
- **Responsabilidad**: Exponer la funcionalidad del proyecto como un servidor MCP.
- **Componentes**: Tools (operaciones ejecutables), Resources (datos consultables), Prompts (plantillas reutilizables), Middleware (interceptores de requests).
- **Regla**: Nunca contiene lógica de negocio. Solo orquesta llamadas a Services.

#### Capa de Servicios (Domain Services)
- **Responsabilidad**: Encapsular toda la lógica de negocio del dominio.
- **Componentes**: `VmService`, `LxcService`, `ClusterService`, `NodesService`, `StorageService`, `TasksService`.
- **Regla**: Cada service es independiente. No se importan entre sí.

#### Capa de Infraestructura
- **Responsabilidad**: Comunicación con sistemas externos (Proxmox API).
- **Componentes**: `ProxmoxClient` (HTTP), `AuthManager` (autenticación), `AuditLogger` (registro), `exceptions` (errores tipados).
- **Regla**: Solo los Services conocen esta capa. Las Tools nunca la llaman directamente.

### Regla Fundamental

```
Tool "create_vm" → VmService.create() → ProxmoxClient.post(...)
```

Una Tool NUNCA llama directamente a `ProxmoxClient`. Siempre pasa por un Domain Service. Esto permite:
- Reutilizar la lógica de negocio desde Resources, Prompts o Workflows sin duplicar código.
- Testear el Service sin levantar el MCP server.
- Cambiar la implementación del client sin tocar las tools.

---

## 4. Estructura de Directorios

```
proxmox-mcp/
├── AGENTS.md                       # Guía principal para agentes de IA
├── docs/                           # Documentación del proyecto
│   ├── README.md                   # Índice
│   ├── 01-architecture.md          # ← Este archivo
│   ├── 02-proxmox-client.md        # Diseño del cliente HTTP
│   ├── 03-models.md                # Modelos Pydantic
│   ├── 04-vm-domain.md             # Dominio VM
│   ├── 05-lxc-domain.md            # Dominio LXC
│   ├── 06-support-domains.md       # Cluster, Nodes, Storage, Tasks
│   ├── 07-security-audit.md        # Seguridad y auditoría
│   ├── 08-mcp-components.md        # Tools, Resources, Prompts
│   ├── 09-workflows.md             # Workflows
│   ├── 10-testing.md               # Estrategia de testing
│   ├── 11-roadmap.md               # Roadmap de implementación
│   └── 12-conventions.md           # Convenciones de código
├── src/
│   └── proxmox_mcp/
│       ├── __init__.py
│       ├── main.py                 # Entry point: crea FastMCP server, registra dominios
│       ├── config.py               # ProxmoxConfig + McpConfig con pydantic-settings
│       │
│       ├── infrastructure/
│       │   ├── __init__.py
│       │   ├── client.py           # ProxmoxClient: httpx async wrapper
│       │   ├── auth.py             # AuthManager: API token management
│       │   ├── exceptions.py       # Excepciones tipadas del dominio infra
│       │   ├── audit.py            # AuditLogger: registro estructurado de operaciones
│       │   └── middleware.py        # Middleware FastMCP (audit, auth, logging)
│       │
│       ├── models/
│       │   ├── __init__.py
│       │   ├── common.py           # OperationResult, VmReference, PaginationParams
│       │   ├── vm.py               # VmCreateParams, VmConfig, VmSnapshot, etc.
│       │   ├── lxc.py              # LxcCreateParams, LxcConfig, LxcFeatures, etc.
│       │   ├── cluster.py          # ClusterStatus, ClusterHealthSummary
│       │   ├── nodes.py            # NodeInfo, NodeStatus
│       │   ├── storage.py          # StoragePool, StorageSummary
│       │   ├── tasks.py            # TaskInfo, TaskList
│       │   └── security.py         # PermissionLevel, AuditEntry
│       │
│       ├── services/
│       │   ├── __init__.py
│       │   ├── vm_service.py       # VmService: lógica de negocio VM
│       │   ├── lxc_service.py      # LxcService: lógica de negocio LXC
│       │   ├── cluster_service.py  # ClusterService
│       │   ├── nodes_service.py    # NodesService
│       │   ├── storage_service.py  # StorageService
│       │   └── tasks_service.py    # TasksService
│       │
│       ├── domains/
│       │   ├── __init__.py
│       │   ├── vm/                 # Tools/Resources/Prompts VM
│       │   ├── lxc/                # Tools/Resources/Prompts LXC
│       │   ├── cluster/            # Tools/Resources/Prompts Cluster
│       │   ├── storage/            # Tools/Resources/Prompts Storage
│       │   ├── nodes/              # Tools/Resources/Prompts Nodes
│       │   └── security/           # Permisos y confirmación
│       │
│       ├── workflows/              # Automatizaciones complejas
│       │   ├── deploy_ubuntu_vm.py
│       │   ├── deploy_docker_host.py
│       │   ├── prepare_template.py
│       │   └── ...
│       │
│       └── utils/
│           ├── formatting.py       # Formateo de outputs para LLM
│           └── validation.py       # Utilidades de validación
│
├── tests/
│   ├── conftest.py                 # Fixtures compartidos
│   ├── unit/                       # Tests unitarios
│   │   ├── test_vm_service.py
│   │   ├── test_lxc_service.py
│   │   ├── test_client.py
│   │   └── ...
│   ├── integration/                # Tests de integración
│   │   ├── test_vm_tools.py
│   │   ├── test_lxc_tools.py
│   │   └── test_workflows.py
│   └── mocks/                      # Mock responses de Proxmox API
│       ├── responses.py
│       └── fixtures.py
│
├── pyproject.toml                  # Dependencias y metadatos
├── ruff.toml                       # Configuración de Ruff
└── mypy.ini                        # Configuración de MyPy
```

### Responsabilidades por Carpeta

| Carpeta | Responsabilidad | Depende de |
|---|---|---|
| `infrastructure/client.py` | Comunicación HTTP con Proxmox. Autenticación, retries, timeouts, logging. **Nunca se usa desde Tools.** | `config.py`, `auth.py`, `exceptions.py` |
| `infrastructure/auth.py` | Gestión de API tokens. Headers de autenticación. | `config.py` |
| `infrastructure/audit.py` | Registro estructurado de operaciones. Backends: archivo JSON, stdout. | `models/security.py` |
| `infrastructure/security_policy.py` | Engine de política de seguridad, validación de CIDR e IP whitelist, enmascaramiento de datos sensible. | `config.py`, `exceptions.py` |
| `infrastructure/middleware.py` | Middleware FastMCP (auditoría, control RBAC, verificación de confirmación y captura de errores). | `security_policy.py`, `audit.py` |
| `models/` | Modelos Pydantic v2 para input/output. Shared models. | pydantic |
| `services/` | Lógica de negocio. Validaciones pre-operación. Orquestación de llamadas al client. | `client.py`, `models/` |
| `domains/*/tools.py` | Definición de Tools MCP. Solo orquestan → llaman al service. | `services/` |
| `domains/*/resources.py` | Resources MCP con URIs parameterizadas. | `services/` |
| `domains/*/prompts.py` | Prompts MCP reutilizables para el LLM. | (solo strings) |
| `workflows/` | Composición de múltiples services para tareas completas. | `services/` |
| `utils/` | Utilidades de formateo, validación. | — |

---

## 5. Flujo de Datos

### Llamada a una Tool de Lectura

```
LLM → FastMCP → list_vms(node="pve1")
                     │
                     ▼
              VmService.list_vms(node)
                     │
                     ▼
              ProxmoxClient.list_vms(node="pve1")
                     │
                     ▼
              httpx GET /api2/json/nodes/pve1/qemu
                     │
                     ▼
              ProxmoxClient retorna list[VmInfo]
                     │
                     ▼
              VmService retorna list[VmInfo]
                     │
                     ▼
              FastMCP serializa y envía al LLM
```

### Llamada a una Tool de Escritura (con auditoría y seguridad)

```
LLM → FastMCP → shutdown_vm(node="pve1", vmid=100, confirm=true)
                     │
                 ┌───┴───┐
                 │ SecurityMiddleware: verifica IP cliente (CIDR whitelist) │
                 └───┬───┘
                     ▼
                 ┌───┴───┐
                 │ SecurityMiddleware: verifica permiso RBAC (OPERATOR)      │
                 └───┬───┘
                     ▼
                 ┌───┴───┐
                 │ SecurityMiddleware: exige confirm=true en destructivas   │
                 └───┬───┘
                     ▼
              VmService.shutdown(node, vmid)
                     │
                     ▼
              ProxmoxClient.vm_action(...)
                     │
                     ▼
              httpx POST .../qemu/100/status/shutdown
                     │
                     ▼
              Retorna OperationResult{task_id: "UPID:..."}
                     │
                 ┌───┴───┐
                 │ AuditLogger: registra AuditEntry saneado (scrub_payload) │
                 └───────┘
```

---

## 6. Dependencias entre Módulos

```
main.py
  ├── config.py
  ├── infrastructure/
  │     ├── client.py          ← auth.py, exceptions.py
  │     ├── auth.py            ← config.py
  │     ├── audit.py           ← models/security.py
  │     ├── security_policy.py ← config.py, exceptions.py
  │     └── middleware.py       ← security_policy.py, audit.py
  ├── models/                  ← pydantic (sin dependencias internas)
  ├── services/
  │     ├── lxc_service.py  ← client.py, models/lxc.py
  │     ├── cluster_service.py ← client.py, models/cluster.py
  │     ├── nodes_service.py   ← client.py, models/nodes.py
  │     ├── storage_service.py ← client.py, models/storage.py
  │     └── tasks_service.py   ← client.py, models/tasks.py
  ├── domains/
  │     ├── */tools.py      ← services/*_service.py, models/*
  │     ├── */resources.py  ← services/*_service.py, models/*
  │     └── */prompts.py    ← (solo genera strings)
  ├── workflows/
  │     └── *.py            ← services/*_service.py, client.py
  └── utils/                ← (sin dependencias internas)
```

**Reglas de dependencia**:
- Las dependencias siempre apuntan hacia abajo (hacia infraestructura).
- Nunca hay dependencias circulares.
- Un módulo de un dominio nunca importa de otro dominio.
- `models/` no depende de nada excepto pydantic.

---

## 7. Gestión de Configuración

La configuración se maneja mediante variables de entorno y `pydantic-settings`.

### Variables de Entorno

| Variable | Descripción | Default |
|---|---|---|
| `PROXMOX_HOST` | Host del servidor Proxmox (con puerto) | — |
| `PROXMOX_TOKEN_ID` | ID del API Token | — |
| `PROXMOX_TOKEN_SECRET` | Secret del API Token | — |
| `PROXMOX_VERIFY_SSL` | Verificar certificado SSL | `false` |
| `PROXMOX_TIMEOUT` | Timeout de requests (segundos) | `30.0` |
| `PROXMOX_MAX_RETRIES` | Número máximo de reintentos | `3` |
| `MCP_LOG_LEVEL` | Nivel de logging | `INFO` |
| `MCP_PERMISSION_LEVEL` | Nivel de permiso por defecto | `read_only` |
| `MCP_AUDIT_ENABLED` | Habilitar auditoría | `true` |

---

## 8. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`02-proxmox-client.md`](02-proxmox-client.md) | Diseño detallado del ProxmoxClient |
| [`07-security-audit.md`](07-security-audit.md) | Sistema de permisos y auditoría |
| [`12-conventions.md`](12-conventions.md) | Convenciones de código |
| [`AGENTS.md`](../AGENTS.md) | Guía principal para agentes de IA |
