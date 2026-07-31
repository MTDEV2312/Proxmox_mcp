# 07 — Seguridad y Auditoría

> **Propósito**: Documentar el sistema de seguridad en capas, la política RBAC, la guía de autenticación por Token, las especificaciones de filtrado IP por CIDR y el sistema de auditoría del proyecto proxmox-mcp.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Guía de Autenticación por API Token](#2-guía-de-autenticación-por-api-token)
3. [Especificación de Filtrado IP / Lista Blanca CIDR](#3-especificación-de-filtrado-ip--lista-blanca-cidr)
4. [Sistema de Permisos (RBAC)](#4-sistema-de-permisos-rbac)
5. [Confirmación de Operaciones Destructivas](#5-confirmación-de-operaciones-destructivas)
6. [Saneamiento de Datos y Auditoría Estructurada](#6-saneamiento-de-datos-y-auditoría-estructurada)
7. [Matriz Completa de Seguridad por Tool](#7-matriz-completa-de-seguridad-por-tool)
8. [Buenas Prácticas de Operación](#8-buenas-prácticas-de-operación)
9. [Documentos Relacionados](#9-documentos-relacionados)

---

## 1. Visión General

El proyecto `proxmox-mcp` implementa un modelo de seguridad defensiva en 5 capas:

```
[ Solicitud MCP de Cliente ]
            │
            ▼
 1. Filtrado IP CIDR ─────────► ¿IP en MCP_ALLOWED_CLIENT_IPS? ──► No ──► IpAccessDeniedError
            │ Sí
            ▼
 2. Nivel de Permiso RBAC ────► ¿Nivel >= Permiso de Tool? ─────► No ──► PermissionDeniedError
            │ Sí
            ▼
 3. Escudo Destructivo ──────► ¿Tool destructiva y confirm? ────► No ──► ConfirmationRequiredError
            │ Sí
            ▼
 4. Ejecución & Saneamiento ──► Enmascara secretos (scrub_payload)
            │
            ▼
 5. Auditoría JSON Structured ─► Escribe AuditEntry en audit.log
```

---

## 2. Guía de Autenticación por API Token

Aunque el servidor soporta autenticación tradicional por usuario/contraseña (tickets PVE), el método recomendado para producción es **API Tokens**.

### Ventajas de los API Tokens
- No exponen la contraseña principal de Proxmox VE.
- Permiten otorgar privilegios separados de la cuenta de usuario principal.
- Pueden ser revocados individualmente sin afectar al usuario.

### Configuración en Proxmox VE
1. En Proxmox VE Datacenter → **Permissions** → **API Tokens**:
   - Usuario: `mcp-automation@pam` (o `root@pam`).
   - Token ID: `mcp_token`.
   - Privilege Separation: Marcar opcionalmente para restringir privilegios.
2. Copiar el valor del Secret generado (e.g. `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`).
3. Configurar en `.env`:
   ```ini
   PROXMOX_TOKEN_ID=mcp-automation@pam!mcp_token
   PROXMOX_TOKEN_SECRET=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   ```

---

## 3. Especificación de Filtrado IP / Lista Blanca CIDR

### Mecanismo
El motor `SecurityPolicyEngine` evalúa la dirección IP de origen de la conexión MCP utilizando la librería nativa `ipaddress` de Python.

### Variables de Configuración
```ini
MCP_ALLOWED_CLIENT_IPS=127.0.0.1/32,192.168.1.0/24
```

- Si `MCP_ALLOWED_CLIENT_IPS` está vacío (`""`), se permite el acceso desde cualquier IP (modo por defecto en entornos de desarrollo).
- Si contiene subredes CIDR válidas, cualquier conexión proveniente de una IP que no pertenezca a los rangos autorizados lanzará inmediatamente `IpAccessDeniedError`.

---

## 4. Sistema de Permisos (RBAC)

### Niveles de Permisos

| Nivel | Nombre | Descripción |
|---|---|---|
| **READ_ONLY** | `read_only` | Solo lectura de estado, métricas y recursos |
| **OPERATOR** | `operator` | Operaciones de lectura y escritura no destructiva (start, create, clone, update) |
| **ADMIN** | `admin` | Acceso completo incluyendo eliminación permanentemente de recursos |

### Configuración Global
El permiso base del servidor se ajusta mediante:
```ini
MCP_PERMISSION_LEVEL=operator
```

Si el servidor se ejecuta en `MCP_PERMISSION_LEVEL=read_only`, cualquier invocación a una tool que requiera `OPERATOR` o `ADMIN` será rechazada inmediatamente.

---

## 5. Confirmación de Operaciones Destructivas

### Regla de Confirmación Explicita
Toda tool clasificada como `DESTRUCTIVE` requiere el parámetro boolean `confirm=true`.

Si `confirm` es `False` u se omite, la tool responde con un error descriptivo:
```json
{
  "error": "ConfirmationRequiredError",
  "message": "Operation 'delete_vm' is destructive and requires explicit confirm=true parameter."
}
```

### Herramientas que Requieren Confirmación
- **VM**: `delete_vm`, `stop_vm`, `shutdown_vm`, `reboot_vm`, `remove_disk_vm`, `rollback_snapshot_vm`, `delete_snapshot_vm`, `migrate_vm`.
- **LXC**: `delete_container`, `stop_container`, `shutdown_container`, `restart_container`, `remove_bind_mount`, `rollback_snapshot_lxc`, `delete_snapshot_lxc`.
- **Workflows**: `run_bulk_operation` (cuando la acción es `stop`).

---

## 6. Saneamiento de Datos y Auditoría Estructurada

### Saneamiento Recursivo de Payloads (`scrub_payload`)
Antes de escribir cualquier entrada en los registros de auditoría o loggers, las estructuras de parámetros son procesadas recursivamente. Cualquier clave que contenga:
`password`, `token`, `secret`, `ticket`, `api_key`
es automáticamente enmascarada con el valor `'***SCRUBBED***'`.

### Estructura del Registro de Auditoría (`AuditEntry`)

```json
{
  "timestamp": "2026-07-30T23:00:00.123456Z",
  "tool_name": "configure_cloudinit_vm",
  "permission_level": "operator",
  "operation_type": "write",
  "parameters": {
    "node": "pve1",
    "vmid": 100,
    "ciuser": "admin",
    "cipassword": "***SCRUBBED***"
  },
  "client_ip": "192.168.1.50",
  "success": true,
  "error": null,
  "duration_ms": 142.5,
  "task_id": "UPID:pve1:00001A2B:00000000:66A9B000:qmconfig:100:root@pam:"
}
```

---

## 7. Matriz Completa de Seguridad por Tool

| Dominio | Tool | Permiso | Confirmación | OperationType |
|---|---|---|---|---|
| **VM** | `list_vms`, `vm_status`, `vm_config`, `list_snapshots_vm` | READ_ONLY | No | READ |
| **VM** | `create_vm`, `clone_vm`, `start_vm`, `pause_vm`, `resume_vm`, `suspend_vm`, `template_vm`, `update_cpu_vm`, `update_memory_vm`, `resize_vm`, `add_disk_vm`, `move_disk_vm`, `update_network_vm`, `configure_cloudinit_vm`, `regenerate_cloudinit_vm`, `create_snapshot_vm` | OPERATOR | No | WRITE |
| **VM** | `stop_vm`, `shutdown_vm`, `reboot_vm` | OPERATOR | **Sí** | DESTRUCTIVE |
| **VM** | `delete_vm`, `remove_disk_vm`, `rollback_snapshot_vm`, `delete_snapshot_vm`, `migrate_vm` | ADMIN | **Sí** | DESTRUCTIVE |
| **LXC** | `list_containers`, `container_status`, `container_config`, `list_mount_points`, `list_snapshots_lxc` | READ_ONLY | No | READ |
| **LXC** | `create_container`, `clone_container`, `start_container`, `template_container`, `update_hostname_lxc`, `update_dns_lxc`, `set_container_password`, `inject_ssh_key_lxc`, `resize_rootfs_lxc`, `update_memory_lxc`, `update_cpu_lxc`, `add_bind_mount`, `enable_nesting_lxc`, `enable_keyctl_lxc`, `enable_fuse_lxc`, `create_snapshot_lxc` | OPERATOR | No | WRITE |
| **LXC** | `stop_container`, `shutdown_container`, `restart_container` | OPERATOR | **Sí** | DESTRUCTIVE |
| **LXC** | `delete_container`, `remove_bind_mount`, `rollback_snapshot_lxc`, `delete_snapshot_lxc` | ADMIN | **Sí** | DESTRUCTIVE |
| **Support** | `cluster_health`, `cluster_resources`, `list_nodes`, `node_status`, `list_storage`, `storage_content`, `storage_status`, `recent_tasks`, `task_status` | READ_ONLY | No | READ |
| **Workflows** | `run_provisioning_workflow`, `run_backup_flow` | OPERATOR | No | WRITE |
| **Workflows** | `run_bulk_operation` (stop) | OPERATOR | **Sí** | DESTRUCTIVE |
| **Workflows** | `run_cluster_check` | READ_ONLY | No | READ |
| **Security** | `check_client_ip`, `audit_security_rules`, `get_security_summary` | READ_ONLY | No | READ |

---

## 8. Buenas Prácticas de Operación

1. **Principio de Menor Privilegio**: Asignar API Tokens en Proxmox VE con el rol mínimo necesario (e.g. `PVEVMAdmin` o un rol personalizado de solo lectura).
2. **Restricción de Red**: Definir `MCP_ALLOWED_CLIENT_IPS` con las subredes exactas de las estaciones de trabajo autorizadas.
3. **Auditoría Persistente**: Mantener `MCP_AUDIT_ENABLED=true` y revisar periódicamente `audit.log` usando herramientas SIEM o scripts de inspección.
4. **Verificación Certificada**: Activar `PROXMOX_VERIFY_SSL=true` en producción importando el certificado CA del cluster.

---

## 9. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura y excepciones |
| [`03-models.md`](03-models.md) | Modelos Pydantic de seguridad |
| [`08-mcp-components.md`](08-mcp-components.md) | Catálogo de herramientas FastMCP |
