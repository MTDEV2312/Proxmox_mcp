# 02 — ProxmoxClient: Capa de Infraestructura

> **Propósito**: Definir el diseño del ProxmoxClient, la capa única de acceso a la API REST de Proxmox VE.

---

## Índice

1. [Diseño General](#1-diseño-general)
2. [Autenticación](#2-autenticación)
3. [Manejo de Errores HTTP](#3-manejo-de-errores-http)
4. [Reintentos con Backoff](#4-reintentos-con-backoff)
5. [Métodos por Dominio](#5-métodos-por-dominio)
6. [Logging y Tracing](#6-logging-y-tracing)
7. [Reglas de Uso](#7-reglas-de-uso)
8. [Documentos Relacionados](#8-documentos-relacionados)

---

## 1. Diseño General

El `ProxmoxClient` es la **única** capa que conoce la API REST de Proxmox. Ningún otro módulo del proyecto construye URLs REST, interpreta respuestas HTTP, ni maneja tokens de autenticación.

### Responsabilidades

- Comunicación HTTP con la API de Proxmox (via httpx async).
- Autenticación mediante API Token.
- Construcción de URLs (las Tools NUNCA construyen URLs).
- Manejo de errores HTTP → excepciones tipadas.
- Reintentos con backoff exponencial para errores transitorios.
- Timeouts configurables por operación.
- Logging estructurado de cada request/response.
- Conversión de respuestas JSON a `dict`.

### NO Responsabilidades

- **No contiene lógica de negocio** (eso es responsabilidad de los Services).
- **No valida datos de negocio** (eso es responsabilidad de los modelos Pydantic).
- **No conoce MCP ni FastMCP** (es un módulo puro de infraestructura).

### Estructura Conceptual

```python
class ProxmoxClient:
    def __init__(self, config, auth):
        # Configura httpx.AsyncClient con:
        # - base_url: https://{host}/api2/json
        # - timeout: configurable
        # - verify: configurable (false para homelab con self-signed certs)
        # - headers: autenticación
        ...

    # Métodos HTTP privados
    def _get(path, **params) -> dict
    def _post(path, **data) -> dict
    def _put(path, **data) -> dict
    def _delete(path) -> dict

    # Métodos por dominio (solo algunos ejemplos)
    def get_cluster_status() -> list[dict]
    def list_vms(node) -> list[dict]
    def get_vm_status(node, vmid) -> dict
    def vm_action(node, vmid, action) -> str  # Retorna UPID
    def create_vm(node, **params) -> str
```

### Ciclo de Vida

1. **Inicialización**: Se crea en el lifespan del FastMCP server, configurado con las credenciales.
2. **Operación**: Se reutiliza para todas las llamadas durante la vida del server.
3. **Cierre**: Se cierra al terminar el lifespan, liberando la sesión httpx.

---

## 2. Autenticación

### API Token (Recomendado)

El método de autenticación principal es mediante API Token, que es stateless, no expira y se puede revocar individualmente.

```
Header: Authorization: PVEAPIToken=USER@REALM!TOKENID=UUID
```

### AuthManager

```python
class AuthManager:
    """
    Gestiona la autenticación con Proxmox VE.
    
    Soporta:
    - API Token (recomendado, stateless)
    - Ticket-based (legacy, con renovación automática cada 2h)
    """

    def get_headers(self) -> dict[str, str]:
        """
        Retorna los headers HTTP necesarios para autenticarse.
        Para API Token:
            Authorization: PVEAPIToken=root@pam!mcp=uuid
        Para ticket:
            Cookie: PVEAuthCookie=...
            CSRFPreventionToken: ...
        """
```

### Gestión de Sesión

- El `AuthManager` se inicializa con las credenciales y mantiene el estado de autenticación.
- Para API Token, los headers se generan en cada request (stateless).
- Para ticket, se obtiene un ticket al iniciar y se renueva automáticamente cada 2 horas o al recibir un 401.

---

## 3. Manejo de Errores HTTP

El cliente traduce automáticamente los códigos de estado HTTP en excepciones tipadas.

| HTTP Code | Excepción | Significado |
|---|---|---|
| 400 | `ValidationError` | Parámetros inválidos |
| 401 | `AuthenticationError` | Token inválido o expirado |
| 403 | `PermissionDeniedError` | Sin permisos para la operación |
| 404 | `ResourceNotFoundError` | VM/nodo/storage no encontrado |
| 409 | `ConflictError` | Conflicto (VM ya existe, VM corriendo, etc.) |
| 500 | `ProxmoxApiError` | Error interno de Proxmox |
| 502/503/504 | `ProxmoxApiError` | Gateway/proxy error (reintentable) |

### Jerarquía de Excepciones

```
ProxmoxMcpError (base)
├── ProxmoxApiError
│   ├── AuthenticationError    (401)
│   ├── PermissionDeniedError  (403)
│   ├── ResourceNotFoundError  (404)
│   ├── ConflictError          (409)
│   └── ValidationError        (400)
└── ConfirmationRequiredError
```

### Comportamiento

- Toda excepción incluye: `status_code`, `message`, `endpoint`.
- Las excepciones se propagan hacia arriba hasta el middleware que las traduce a `ToolError`.
- El LLM siempre recibe el mensaje de error para poder tomar acciones correctivas.

---

## 4. Reintentos con Backoff

### Cuándo reintentar

Se reintentan únicamente los códigos de error que indican problemas transitorios:

| Código | Significado | Reintentar |
|---|---|---|
| 408 | Request Timeout | Sí |
| 429 | Too Many Requests | Sí |
| 500 | Internal Server Error | Sí |
| 502 | Bad Gateway | Sí |
| 503 | Service Unavailable | Sí |
| 504 | Gateway Timeout | Sí |
| 400, 401, 403, 404, 409 | Error del cliente | **No** |

### Algoritmo

- **Máximo de reintentos**: 3 (configurable).
- **Backoff exponencial**: `delay = min(base_delay * 2^attempt, max_delay)`.
- **Base**: 1 segundo.
- **Máximo**: 30 segundos.
- **Jitter**: Se agrega un valor aleatorio ±25% para evitar el thundering herd.

### Consideraciones

- Las operaciones de escritura que retornan un UPID no se reintentan automáticamente (el UPID ya se creó en el servidor).
- El timeout total incluye todos los reintentos: `timeout * (max_retries + 1)`.

---

## 5. Métodos por Dominio

### Cluster

| Método | Path API | Descripción |
|---|---|---|
| `get_cluster_status()` | `GET /cluster/status` | Estado del cluster (quorum, nodos) |
| `get_cluster_resources(type=None)` | `GET /cluster/resources` | Recursos (vm, node, storage) |
| `get_cluster_tasks(**filters)` | `GET /cluster/tasks` | Tareas del cluster |

### Nodes

| Método | Path API | Descripción |
|---|---|---|
| `get_nodes()` | `GET /nodes` | Lista de nodos |
| `get_node_status(node)` | `GET /nodes/{node}/status` | Estado de un nodo |
| `get_node_storage(node)` | `GET /nodes/{node}/storage` | Storage de un nodo |
| `get_node_tasks(node, **filters)` | `GET /nodes/{node}/tasks` | Tareas de un nodo |
| `get_node_network(node)` | `GET /nodes/{node}/network` | Red de un nodo |

### VM (QEMU)

| Método | Path API | Descripción |
|---|---|---|
| `list_vms(node)` | `GET /nodes/{node}/qemu` | Lista VMs en un nodo |
| `get_vm_status(node, vmid)` | `GET /nodes/{node}/qemu/{vmid}/status/current` | Estado de una VM |
| `get_vm_config(node, vmid, current=True)` | `GET /nodes/{node}/qemu/{vmid}/config` | Config de una VM |
| `vm_action(node, vmid, action, **kwargs)` | `POST .../qemu/{vmid}/status/{action}` | Acción lifecycle |
| `create_vm(node, **params)` | `POST /nodes/{node}/qemu` | Crear VM |
| `clone_vm(node, vmid, **params)` | `POST .../qemu/{vmid}/clone` | Clonar VM |
| `delete_vm(node, vmid, purge=False)` | `DELETE .../qemu/{vmid}` | Eliminar VM |
| `template_vm(node, vmid)` | `POST .../qemu/{vmid}/template` | Convertir a template |
| `migrate_vm(node, vmid, target, **kwargs)` | `POST .../qemu/{vmid}/migrate` | Migrar VM |
| `resize_vm(node, vmid, disk, size)` | `PUT .../qemu/{vmid}/resize` | Redimensionar disco |
| `set_vm_config(node, vmid, **params)` | `PUT .../qemu/{vmid}/config` | Actualizar config |
| `get_vm_snapshots(node, vmid)` | `GET .../qemu/{vmid}/snapshot` | Lista snapshots |
| `create_vm_snapshot(node, vmid, **params)` | `POST .../qemu/{vmid}/snapshot` | Crear snapshot |
| `rollback_vm_snapshot(node, vmid, snapname)` | `POST .../snapshot/{snapname}/rollback` | Revertir snapshot |
| `delete_vm_snapshot(node, vmid, snapname)` | `DELETE .../snapshot/{snapname}` | Eliminar snapshot |

### LXC

| Método | Path API | Descripción |
|---|---|---|
| `list_containers(node)` | `GET /nodes/{node}/lxc` | Lista contenedores |
| `get_container_status(node, vmid)` | `GET .../lxc/{vmid}/status/current` | Estado |
| `get_container_config(node, vmid)` | `GET .../lxc/{vmid}/config` | Config |
| `container_action(node, vmid, action)` | `POST .../lxc/{vmid}/status/{action}` | Acción lifecycle |
| `create_container(node, **params)` | `POST /nodes/{node}/lxc` | Crear contenedor |
| `delete_container(node, vmid)` | `DELETE .../lxc/{vmid}` | Eliminar contenedor |

### Storage

| Método | Path API | Descripción |
|---|---|---|
| `get_storage(node=None)` | `GET /storage` o `GET /nodes/{node}/storage` | Lista storage |
| `get_storage_content(storage, node=None)` | `GET .../storage/{storage}/content` | Contenido |
| `get_storage_status(storage, node)` | `GET .../storage/{storage}/status` | Estado/uso |

---

## 6. Logging y Tracing

Cada request HTTP se loguea estructuradamente con Loguru:

```json
{
  "method": "POST",
  "path": "/nodes/pve1/qemu",
  "status": 200,
  "duration_ms": 234.5,
  "params": {"node": "pve1"},
  "error": null
}
```

### Niveles de Logging

| Nivel | Evento |
|---|---|
| `DEBUG` | Cada request HTTP (método, path, duración) |
| `INFO` | Operaciones de negocio exitosas |
| `WARNING` | Reintentos, timeouts cercanos |
| `ERROR` | Errores HTTP no recuperables, excepciones |
| `CRITICAL` | Error de autenticación que impide operar |

---

## 7. Reglas de Uso

1. **Nunca construir URLs REST en Tools o Services**. Siempre usar métodos del client.
2. **Nunca llamar al client desde Tools**. Siempre a través de un Service.
3. **Nunca acceder a `_http` directamente**. La sesión httpx es privada del client.
4. **Siempre usar métodos async**. Toda la comunicación es asíncrona.
5. **Siempre cerrar el client** al finalizar (en el lifespan del server).

---

## 8. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general y capas |
| [`03-models.md`](03-models.md) | Modelos Pydantic para inputs/outputs |
| [`07-security-audit.md`](07-security-audit.md) | Sistema de permisos y auditoría |
| [`04-vm-domain.md`](04-vm-domain.md) | Service VM que usa el client |
