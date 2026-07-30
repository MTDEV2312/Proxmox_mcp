# AGENTS.md — Guía para Agentes de IA

> **Propósito**: Este documento sirve como guía principal para cualquier agente de IA que trabaje en el proyecto `proxmox-mcp`. Define el contexto, la arquitectura, las reglas y el flujo de trabajo esperado.

---

## Contexto del Proyecto

`proxmox-mcp` es un **servidor MCP** (Model Context Protocol) construido con **FastMCP** que permite administrar completamente un homelab **Proxmox VE** mediante lenguaje natural.

**NO** es un wrapper de la API REST de Proxmox. Es un **agente de automatización** de alto nivel que abstrae la complejidad de la API detrás de herramientas semánticas.

### Objetivo Principal

Administrar completamente el ciclo de vida de **máquinas virtuales (QEMU)** y **contenedores (LXC)**. Todo lo demás (Storage, Cluster, Nodes, Network, Firewall) existe únicamente para dar soporte a esas operaciones.

### Stack Tecnológico

| Capa | Tecnología |
|---|---|
| Runtime | Python 3.12+ |
| MCP Framework | FastMCP |
| HTTP Client | httpx (async) |
| Validación | Pydantic v2 |
| Package manager | uv |
| Linting | Ruff |
| Type checking | MyPy (strict mode) |
| Testing | pytest + respx |
| Logging | Loguru |
| Config | python-dotenv + pydantic-settings |

---

## Arquitectura del Proyecto

### Principios Arquitectónicos

| Principio | Aplicación |
|---|---|
| **SOLID** | Cada dominio tiene una única responsabilidad. ProxmoxClient es abierto a extensión, cerrado a modificación. |
| **Clean Architecture** | Flujo estricto: Tool → Domain Service → ProxmoxClient → API. Dependencias apuntan hacia adentro. |
| **Domain-Driven** | Cada dominio encapsula completamente su lógica: modelos, servicios, tools. |
| **Tipado fuerte** | Pydantic v2 en cada boundary. MyPy strict mode. Sin `Any` excepto donde es genuinamente necesario. |
| **Fail loudly** | Errores explícitos con excepciones tipadas. Nunca `except Exception: pass`. |
| **Seguridad por diseño** | Permisos por herramienta. Confirmación en operaciones destructivas. Auditoría automática. |

### Estructura del Repositorio

```
proxmox-mcp/
├── AGENTS.md                  # ← Este archivo
├── docs/                      # Documentación del proyecto
│   ├── README.md              # Índice de documentación
│   ├── 01-architecture.md     # Arquitectura general
│   ├── 02-proxmox-client.md   # Cliente Proxmox
│   ├── 03-models.md           # Modelos Pydantic
│   ├── 04-vm-domain.md        # Dominio VM (QEMU)
│   ├── 05-lxc-domain.md       # Dominio LXC
│   ├── 06-support-domains.md  # Cluster, Nodes, Storage, Tasks
│   ├── 07-security-audit.md   # Seguridad y auditoría
│   ├── 08-mcp-components.md   # Tools, Resources, Prompts
│   ├── 09-workflows.md        # Workflows
│   ├── 10-testing.md          # Estrategia de testing
│   ├── 11-roadmap.md          # Roadmap de implementación
│   └── 12-conventions.md      # Convenciones de desarrollo
├── src/                       # Código fuente
│   └── proxmox_mcp/
│       ├── main.py            # Entry point del MCP server
│       ├── config.py          # Configuración (pydantic-settings)
│       ├── infrastructure/    # Capa de infraestructura
│       │   ├── client.py      # ProxmoxClient
│       │   ├── auth.py        # AuthManager
│       │   ├── exceptions.py  # Excepciones tipadas
│       │   ├── audit.py       # AuditLogger
│       │   └── middleware.py   # Middleware FastMCP
│       ├── models/            # Modelos Pydantic
│       ├── services/          # Servicios de dominio
│       ├── domains/           # Tools, Resources, Prompts por dominio
│       │   ├── vm/
│       │   ├── lxc/
│       │   ├── cluster/
│       │   ├── storage/
│       │   ├── nodes/
│       │   └── security/
│       ├── workflows/         # Automatizaciones complejas
│       └── utils/             # Utilidades
├── tests/
│   ├── conftest.py
│   ├── unit/
│   ├── integration/
│   └── mocks/
├── pyproject.toml
├── ruff.toml
└── mypy.ini
```

### Arquitectura de Capas

```
┌─────────────────────────────────────────────┐
│              MCP Protocol Layer              │
│   Tools · Resources · Prompts · Middleware   │
├─────────────────────────────────────────────┤
│              Domain Services                 │
│   VmService · LxcService · ClusterService    │
├─────────────────────────────────────────────┤
│           Infrastructure Layer               │
│   ProxmoxClient · AuthManager · AuditLogger  │
├─────────────────────────────────────────────┤
│           External API                       │
│   Proxmox VE REST API (HTTPS :8006)         │
└─────────────────────────────────────────────┘
```

**Regla estricta**: Una Tool NUNCA llama directamente a `ProxmoxClient`. Siempre pasa por un Domain Service.

```
Tool "create_vm" → VmService.create() → ProxmoxClient.post(...)
```

---

## Convenciones de Desarrollo

### Naming

| Tipo | Convención | Ejemplo |
|---|---|---|
| Módulos | `snake_case.py` | `vm_service.py` |
| Clases | `PascalCase` | `VmService`, `ProxmoxClient` |
| Funciones/métodos | `snake_case` | `get_vm_config()` |
| Tools MCP | `snake_case` semántico | `create_vm`, `stop_vm` |
| Resources URIs | `schema://path` | `cluster://health` |
| Env vars | `UPPER_SNAKE_CASE` | `PROXMOX_HOST` |
| Modelos Pydantic | `PascalCase` | `VmCreateParams` |

### Docstrings

Toda Tool MCP debe tener docstring que describa su propósito y parámetros. El LLM lee estos docstrings para decidir qué tool invocar.

### Output de Tools

Toda Tool debe retornar `OperationResult` con `success`, `message`, `data` y opcionalmente `task_id`.

### Importaciones

- Preferir imports absolutos: `from proxmox_mcp.services.vm_service import VmService`
- Agrupar: stdlib → third-party → interno
- Un import por línea

---

## Reglas y Restricciones

### Reglas de Arquitectura

1. **Nunca construir URLs REST dentro de Tools**. Toda comunicación con Proxmox pasa por `ProxmoxClient`.
2. **Nunca llamar a ProxmoxClient desde Tools**. Siempre a través de un Service.
3. **Nunca importar de otro dominio**. Los dominios son independientes.
4. **Nunca duplicar lógica de negocio**. Cada operación vive en un único Service.
5. **Siempre usar Pydantic v2** en los boundaries de cada módulo.
6. **Siempre tipar retornos**. `-> OperationResult`, `-> list[VmInfo]`, nunca `-> Any`.

### Reglas de Seguridad

1. **Toda tool destructiva requiere `confirm=true`**.
2. **Toda tool tiene un `PermissionLevel`** asignado.
3. **Toda operación se registra en auditoría**.
4. **Las credenciales solo existen en variables de entorno**.

### Reglas de Testing

1. **Todo Service debe tener tests unitarios**.
2. **Toda Tool debe tener tests de integración**.
3. **Usar `respx` para mockear httpx**, no mockear ProxmoxClient.
4. **No usar fixtures de red** para tests unitarios.

### Reglas de Git y Workflow

1. **Usar `/safe-commit` al finalizar cada tarea o ciclo SDD**.
2. **Escaneo de seguridad obligatorio**: Verificar que no se commiteen secrets, tokens, `.env` ni binarios/caches.
3. **Commits locales y convencionales**: Usar formato Conventional Commits (`feat:`, `fix:`, `chore:`) sin Push directo ni atribución AI (`Co-Authored-By`).

---

## Flujo de Trabajo Recomendado para Agentes

### 1. Comprensión del Contexto

Antes de escribir código:

1. Leer `AGENTS.md` (este archivo) para contexto general.
2. Leer `docs/01-architecture.md` para entender la arquitectura.
3. Leer `docs/12-conventions.md` para convenciones de código.
4. Identificar el dominio afectado y leer su documentación específica.

### 2. Exploración del Código

Buscar en el código existente antes de escribir nuevo código:

- Usar el grafo de código si está disponible.
- Revisar Services existentes para operaciones similares.
- Revisar Models existentes para estructuras de datos similares.

### 3. Implementación

1. **Models primero**: Definir los modelos Pydantic.
2. **Client después**: Agregar métodos a ProxmoxClient si es necesario.
3. **Service luego**: Implementar la lógica de negocio.
4. **Tools al final**: Registrar la MCP Tool.

### 4. Verificación

1. MyPy strict mode pasa sin errores.
2. Ruff pasa sin warnings.
3. Tests unitarios pasan.
4. Tests de integración pasan.

### 5. Documentación

1. Si se crea un nuevo Service, documentar sus métodos.
2. Si se crea una nueva Tool, documentarla en el catálogo.
3. Si se cambia la arquitectura, actualizar los docs relevantes.
4. Mantener los docstrings actualizados.

---

## Referencias a Documentación

| Documento | Contenido | Cuándo consultarlo |
|---|---|---|
| [`docs/README.md`](docs/README.md) | Índice de toda la documentación | Siempre, punto de entrada |
| [`docs/01-architecture.md`](docs/01-architecture.md) | Arquitectura general del proyecto | Antes de cualquier implementación |
| [`docs/02-proxmox-client.md`](docs/02-proxmox-client.md) | Diseño del ProxmoxClient | Al trabajar con el cliente HTTP |
| [`docs/03-models.md`](docs/03-models.md) | Catálogo de modelos Pydantic | Al crear o modificar modelos |
| [`docs/04-vm-domain.md`](docs/04-vm-domain.md) | Dominio VM: service, tools, modelos | Al trabajar con VMs |
| [`docs/05-lxc-domain.md`](docs/05-lxc-domain.md) | Dominio LXC: service, tools, modelos | Al trabajar con contenedores |
| [`docs/06-support-domains.md`](docs/06-support-domains.md) | Cluster, Nodes, Storage, Tasks | Al trabajar con dominios de soporte |
| [`docs/07-security-audit.md`](docs/07-security-audit.md) | Permisos, confirmación, auditoría | Al implementar seguridad |
| [`docs/08-mcp-components.md`](docs/08-mcp-components.md) | Catálogo de Tools, Resources, Prompts | Al registrar componentes MCP |
| [`docs/09-workflows.md`](docs/09-workflows.md) | Workflows de automatización | Al crear workflows |
| [`docs/10-testing.md`](docs/10-testing.md) | Estrategia de testing | Al escribir tests |
| [`docs/11-roadmap.md`](docs/11-roadmap.md) | Roadmap de implementación | Para entender el orden de desarrollo |
| [`docs/12-conventions.md`](docs/12-conventions.md) | Convenciones de código | Siempre, guía de estilo |

---

## Notas para el Agente

- **No generar código fuente** que no sea específicamente solicitado. Este documento es una guía para que TÚ puedas escribir código correctamente alineado con la arquitectura.
- **No modificar la arquitectura** sin actualizar primero los documentos de diseño.
- **No duplicar documentación**. Cada tema tiene un único documento fuente; los demás lo referencian.
- **Priorizar la consistencia** sobre la velocidad. El proyecto está diseñado para crecer durante meses.
- **Al encontrar ambigüedad**, remitirse al documento de arquitectura (`01-architecture.md`) o preguntar.
