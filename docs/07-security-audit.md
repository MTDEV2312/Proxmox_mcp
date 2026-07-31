# 07 — Seguridad y Auditoría

> **Propósito**: Documentar el sistema de permisos, confirmación de operaciones destructivas y auditoría del proyecto.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Sistema de Permisos](#2-sistema-de-permisos)
3. [Confirmación de Operaciones Destructivas](#3-confirmación-de-operaciones-destructivas)
4. [Auditoría](#4-auditoría)
5. [Matriz de Seguridad](#5-matriz-de-seguridad)
6. [Buenas Prácticas](#6-buenas-prácticas)
7. [Documentos Relacionados](#7-documentos-relacionados)

---

## 1. Visión General

El proyecto implementa seguridad en cinco capas integradas:

1. **Permisos**: Cada Tool requiere un nivel mínimo de permiso (READ_ONLY, OPERATOR, ADMIN).
2. **Filtrado CIDR / IP Whitelist**: Validación de direcciones IP de cliente contra subredes autorizadas (`ipaddress`).
3. **Ofuscación Recursiva**: Enmascaramiento recursivo (`scrub_payload`) de campos sensibles (`password`, `token`, `secret`, `ticket`, `api_key`).
4. **Confirmación**: Las operaciones destructivas requieren un parámetro `confirm=true` explícito.
5. **Auditoría**: Toda operación se registra automáticamente con timestamp, parámetros saneados y resultado.

Estas capas son independientes pero complementarias: un cliente en `10.0.0.5` fuera de la lista CIDR recibe un `IpAccessDeniedError`, mientras que un usuario verificado en `192.168.1.42` ejecutando `delete_vm` requiere tanto nivel ADMIN como `confirm=true`.


---

## 2. Sistema de Permisos

### Niveles

| Nivel | Valor | Tools incluidas | Ejemplo |
|---|---|---|---|
| **READ_ONLY** | `read_only` | Solo lectura | `list_vms`, `cluster_health`, `vm_status` |
| **OPERATOR** | `operator` | Lectura + escritura no destructiva | `create_vm`, `start_vm`, `clone_vm`, `create_snapshot` |
| **ADMIN** | `admin` | Todo, incluyendo operaciones destructivas | `delete_vm`, `migrate_vm`, `purge` |

### Implementación

El sistema de permisos se implementa mediante el mecanismo de **authorization scopes** de FastMCP:

```
@mcp.tool(auth=require_scopes("operator"))
def start_vm(...) ...
```

### Mapa Tool → Permiso

#### READ_ONLY
- `list_vms`, `vm_status`, `vm_config`
- `list_containers`, `container_status`, `container_config`
- `list_nodes`, `node_status`
- `cluster_health`, `cluster_resources`
- `list_storage`, `storage_content`, `storage_status`
- `recent_tasks`, `task_status`
- `list_snapshots_vm`, `list_snapshots_lxc`
- `list_mount_points`

#### OPERATOR
- `create_vm`, `clone_vm`, `start_vm`, `pause_vm`, `resume_vm`, `suspend_vm`
- `template_vm`, `rename_vm`
- `update_cpu_vm`, `update_memory_vm`
- `resize_vm`, `add_disk_vm`, `move_disk_vm`
- `configure_cloudinit_vm`, `regenerate_cloudinit_vm`
- `update_network_vm`
- `create_snapshot_vm`
- `set_vm_option`
- `create_container`, `clone_container`, `start_container`
- `update_hostname_lxc`, `update_dns_lxc`
- `set_container_password`, `inject_ssh_key_lxc`
- `resize_rootfs_lxc`, `update_memory_lxc`, `update_cpu_lxc`
- `add_bind_mount`, `enable_nesting_lxc`, `enable_keyctl_lxc`
- `create_snapshot_lxc`
- `template_container`, `set_container_option`

#### ADMIN (+ confirmación)
- `delete_vm`, `migrate_vm`, `remove_disk_vm`
- `rollback_snapshot_vm`, `delete_snapshot_vm`
- `delete_container`, `remove_bind_mount`
- `rollback_snapshot_lxc`, `delete_snapshot_lxc`

#### OPERATOR (+ confirmación)
- `stop_vm`, `shutdown_vm`, `reboot_vm`
- `stop_container`, `restart_container`, `shutdown_container`

### Configuración del Nivel por Defecto

El nivel de permiso por defecto se configura via variable de entorno:

```
MCP_PERMISSION_LEVEL=read_only  # Default: solo lectura
```

Esto permite que el servidor arranque en modo seguro y el usuario lo configure según su necesidad.

---

## 3. Confirmación de Operaciones Destructivas

### Lista de Operaciones que Requieren Confirmación

| Operación | Dominio | Riesgo |
|---|---|---|
| `stop_vm` | VM | Hard stop (pérdida de datos en buffers) |
| `shutdown_vm` | VM | Apagado graceful (potencial pérdida si falla) |
| `reboot_vm` | VM | Reinicio |
| `delete_vm` | VM | Eliminación permanente |
| `remove_disk_vm` | VM | Pérdida de datos del disco |
| `rollback_snapshot_vm` | VM | Pérdida de cambios desde el snapshot |
| `delete_snapshot_vm` | VM | Eliminación de snapshot |
| `migrate_vm` | VM | Migración a otro nodo |
| `stop_container` | LXC | Detención del contenedor |
| `shutdown_container` | LXC | Apagado del contenedor |
| `restart_container` | LXC | Reinicio |
| `delete_container` | LXC | Eliminación permanente |
| `remove_bind_mount` | LXC | Desmontaje |
| `rollback_snapshot_lxc` | LXC | Pérdida de cambios |
| `delete_snapshot_lxc` | LXC | Eliminación de snapshot |

### Comportamiento

Cuando una tool destructiva es invocada sin `confirm=true`:

```
ToolError: "Operation 'delete_vm' is destructive. Add confirm=true to proceed."
```

El LLM recibe este error y debe preguntar al usuario si desea proceder, o el usuario debe incluir `confirm=true` explícitamente.

### Implementación Conceptual

La verificación se realiza en el service o en la tool antes de ejecutar la operación:

```
function require_confirmation(tool_name, params):
    if tool_name in DESTRUCTIVE_OPS and not params.get("confirm"):
        raise ConfirmationRequiredError("...")
```

---

## 4. Auditoría

### Formato de Entrada

Cada operación genera un `AuditEntry` con la siguiente estructura:

| Campo | Tipo | Descripción |
|---|---|---|
| `timestamp` | datetime | Momento exacto de la operación |
| `tool_name` | str | Nombre de la tool invocada |
| `permission_level` | PermissionLevel | Nivel de permiso efectivo |
| `operation_type` | OperationType | READ / WRITE / DESTRUCTIVE |
| `parameters` | dict | Parámetros de la llamada (sin secrets) |
| `user_context` | str \| None | Identificación del usuario/cliente |
| `success` | bool | Si la operación fue exitosa |
| `error` | str \| None | Mensaje de error si falló |
| `duration_ms` | float \| None | Duración en milisegundos |
| `task_id` | str \| None | UPID de Proxmox si aplica |

### Ejemplo

```json
{
  "timestamp": "2026-07-27T15:30:00.000Z",
  "tool_name": "stop_vm",
  "permission_level": "operator",
  "operation_type": "destructive",
  "parameters": {"node": "pve1", "vmid": 100, "confirm": true},
  "success": true,
  "error": null,
  "duration_ms": 450.2,
  "task_id": "UPID:pve1:0003ABCD::qmstop:100:root@pam:"
}
```

### Integración

La auditoría se integra mediante un middleware de FastMCP que intercepta todas las llamadas a tools:

1. **Antes de ejecutar**: Registra el inicio de la operación.
2. **Después de ejecutar**: Registra el resultado (éxito o error) con duración.
3. **En caso de excepción**: Registra el error antes de propagarlo.

### Backend de Almacenamiento

| Backend | Formato | Uso |
|---|---|---|
| Archivo JSON | JSON por línea | Homelab/producción |
| stdout | JSON | Desarrollo |
| Extensible | — | Futuro: base de datos |

---

## 5. Matriz de Seguridad

| Tool | Permiso | Confirmación | OperationType |
|---|---|---|---|
| `list_vms` | READ_ONLY | No | READ |
| `vm_status` | READ_ONLY | No | READ |
| `vm_config` | READ_ONLY | No | READ |
| `create_vm` | OPERATOR | No | WRITE |
| `clone_vm` | OPERATOR | No | WRITE |
| `delete_vm` | ADMIN | Sí | DESTRUCTIVE |
| `start_vm` | OPERATOR | No | WRITE |
| `stop_vm` | OPERATOR | Sí | DESTRUCTIVE |
| `shutdown_vm` | OPERATOR | Sí | DESTRUCTIVE |
| `reboot_vm` | OPERATOR | Sí | DESTRUCTIVE |
| `pause_vm` | OPERATOR | No | WRITE |
| `resume_vm` | OPERATOR | No | WRITE |
| `migrate_vm` | ADMIN | Sí | DESTRUCTIVE |
| `template_vm` | OPERATOR | No | WRITE |
| `resize_vm` | OPERATOR | No | WRITE |
| `add_disk_vm` | OPERATOR | No | WRITE |
| `remove_disk_vm` | ADMIN | Sí | DESTRUCTIVE |
| `create_snapshot_vm` | OPERATOR | No | WRITE |
| `rollback_snapshot_vm` | ADMIN | Sí | DESTRUCTIVE |
| `list_containers` | READ_ONLY | No | READ |
| `create_container` | OPERATOR | No | WRITE |
| `delete_container` | ADMIN | Sí | DESTRUCTIVE |
| `start_container` | OPERATOR | No | WRITE |
| `stop_container` | OPERATOR | Sí | DESTRUCTIVE |
| `add_bind_mount` | OPERATOR | No | WRITE |
| `enable_nesting_lxc` | OPERATOR | No | WRITE |
| `cluster_health` | READ_ONLY | No | READ |
| `list_nodes` | READ_ONLY | No | READ |
| `list_storage` | READ_ONLY | No | READ |
| `recent_tasks` | READ_ONLY | No | READ |
| `check_client_ip` | READ_ONLY | No | READ |
| `audit_security_rules` | READ_ONLY | No | READ |
| `get_security_summary` | READ_ONLY | No | READ |


---

## 6. Buenas Prácticas

### Para Desarrolladores

1. **Toda nueva tool** debe tener un `PermissionLevel` asignado explícitamente.
2. **Si la tool modifica estado**, es WRITE (OPERATOR) como mínimo.
3. **Si la tool puede causar pérdida de datos**, requiere confirmación.
4. **Si la tool elimina recursos**, es DESTRUCTIVE + ADMIN.
5. **Nunca loguear secrets** en los parámetros de auditoría (contraseñas, tokens).

### Para Usuarios

1. Configurar `MCP_PERMISSION_LEVEL=read_only` para exploración segura.
2. Usar API tokens con permisos mínimos necesarios en Proxmox.
3. Revisar periódicamente el archivo de auditoría para detectar anomalías.
4. No compartir tokens de API entre diferentes sistemas.

---

## 7. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`03-models.md`](03-models.md) | Modelos de seguridad (PermissionLevel, AuditEntry) |
| [`08-mcp-components.md`](08-mcp-components.md) | Catálogo de Tools con permisos |
| [`02-proxmox-client.md`](02-proxmox-client.md) | Manejo de errores HTTP |
