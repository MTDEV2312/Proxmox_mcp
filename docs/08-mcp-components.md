# 08 — Componentes MCP

> **Propósito**: Catalogar todas las Tools, Resources y Prompts del servidor MCP, documentando firma, parámetros y propósito de cada uno.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Tools — Dominio VM](#2-tools--dominio-vm)
3. [Tools — Dominio LXC](#3-tools--dominio-lxc)
4. [Tools — Dominio Cluster](#4-tools--dominio-cluster)
5. [Tools — Dominio Nodes](#5-tools--dominio-nodes)
6. [Tools — Dominio Storage](#6-tools--dominio-storage)
7. [Tools — Dominio Tasks](#7-tools--dominio-tasks)
8. [Resources](#8-resources)
9. [Prompts](#9-prompts)
10. [Documentos Relacionados](#10-documentos-relacionados)

---

## 1. Visión General

El servidor MCP expone tres tipos de componentes:

| Componente | Propósito | Ejemplo |
|---|---|---|
| **Tools** | Acciones que el LLM puede ejecutar | `create_vm`, `stop_vm` |
| **Resources** | Datos contextuales que el LLM puede leer | `cluster://health` |
| **Prompts** | Plantillas de mensajes reutilizables | `migrate-vm` |

### Convenciones

- **Naming**: `snake_case`, semántico, prefijo del dominio cuando hay ambigüedad (`list_vms`, `cluster_health`).
- **Parámetros**: Usar modelos Pydantic como input. Campos con valores por defecto son opcionales.
- **Retorno**: Siempre `OperationResult` (o `list[Model]` para consultas de solo lectura).
- **Permisos**: Ver [07-security-audit.md](07-security-audit.md).

---

## 2. Tools — Dominio VM

### Ciclo de Vida

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `create_vm` | `VmCreateParams` | OPERATOR | No | Crear VM desde configuración |
| `clone_vm` | `node, vmid, newid, target, name, full` | OPERATOR | No | Clonar VM existente |
| `delete_vm` | `node, vmid, confirm, purge` | ADMIN | Sí | Eliminar VM permanentemente |
| `start_vm` | `node, vmid` | OPERATOR | No | Iniciar VM |
| `stop_vm` | `node, vmid, confirm` | OPERATOR | Sí | Forzar detención |
| `shutdown_vm` | `node, vmid, timeout, confirm` | OPERATOR | Sí | Apagado graceful |
| `reboot_vm` | `node, vmid, timeout, confirm` | OPERATOR | Sí | Reiniciar VM |
| `pause_vm` | `node, vmid` | OPERATOR | No | Pausar VM (suspend-to-RAM) |
| `resume_vm` | `node, vmid` | OPERATOR | No | Reanudar VM pausada |
| `suspend_vm` | `node, vmid` | OPERATOR | No | Suspender VM |
| `migrate_vm` | `node, vmid, target, online, confirm` | ADMIN | Sí | Migrar a otro nodo |
| `template_vm` | `node, vmid` | OPERATOR | No | Convertir VM a template |

### Hardware

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `vm_status` | `node, vmid` | READ_ONLY | No | Estado actual |
| `vm_config` | `node, vmid, current` | READ_ONLY | No | Configuración actual |
| `update_cpu_vm` | `node, vmid, cores, sockets, type, numa` | OPERATOR | No | Cambiar CPU |
| `update_memory_vm` | `node, vmid, memory` | OPERATOR | No | Cambiar RAM |
| `resize_vm` | `node, vmid, disk, size` | OPERATOR | No | Redimensionar disco |
| `add_disk_vm` | `node, vmid, AddDiskParams` | OPERATOR | No | Agregar disco |
| `remove_disk_vm` | `node, vmid, disk, confirm` | ADMIN | Sí | Remover disco |
| `move_disk_vm` | `node, vmid, disk, storage` | OPERATOR | No | Mover disco a otro storage |
| `list_snapshots_vm` | `node, vmid` | READ_ONLY | No | Listar snapshots |
| `create_snapshot_vm` | `node, vmid, name, description` | OPERATOR | No | Crear snapshot |
| `rollback_snapshot_vm` | `node, vmid, snapname, confirm` | ADMIN | Sí | Revertir a snapshot |
| `delete_snapshot_vm` | `node, vmid, snapname, confirm` | ADMIN | Sí | Eliminar snapshot |

### Cloud-Init

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `configure_cloudinit_vm` | `CloudInitConfig` | OPERATOR | No | Configurar cloud-init |
| `regenerate_cloudinit_vm` | `node, vmid` | OPERATOR | No | Regenerar cloud-init |

### Red / Periféricos / Extras

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `update_network_vm` | `node, vmid, network_id, model, bridge, ...` | OPERATOR | No | Configurar NIC |
| `set_vm_option` | `node, vmid, option, value` | OPERATOR | No | Opción genérica |

---

## 3. Tools — Dominio LXC

### Ciclo de Vida

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `create_container` | `LxcCreateParams` | OPERATOR | No | Crear contenedor |
| `clone_container` | `node, vmid, newid, target, full` | OPERATOR | No | Clonar contenedor |
| `delete_container` | `node, vmid, confirm, purge` | ADMIN | Sí | Eliminar permanentemente |
| `start_container` | `node, vmid` | OPERATOR | No | Iniciar contenedor |
| `stop_container` | `node, vmid, confirm` | OPERATOR | Sí | Detener contenedor |
| `shutdown_container` | `node, vmid, timeout, confirm` | OPERATOR | Sí | Apagado graceful |
| `restart_container` | `node, vmid, timeout, confirm` | OPERATOR | Sí | Reiniciar contenedor |
| `template_container` | `node, vmid` | OPERATOR | No | Convertir a template |
| `migrate_container` | — | — | — | Futura implementación |

### Configuración

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `container_status` | `node, vmid` | READ_ONLY | No | Estado actual |
| `container_config` | `node, vmid, current` | READ_ONLY | No | Configuración actual |
| `update_hostname_lxc` | `node, vmid, hostname` | OPERATOR | No | Cambiar hostname |
| `update_dns_lxc` | `node, vmid, searchdomain, nameserver` | OPERATOR | No | Configurar DNS |
| `set_container_password` | `node, vmid, password` | OPERATOR | No | Contraseña del root |
| `inject_ssh_key_lxc` | `node, vmid, ssh_public_key` | OPERATOR | No | Inyectar clave SSH |
| `resize_rootfs_lxc` | `node, vmid, size` | OPERATOR | No | Redimensionar rootfs |
| `update_memory_lxc` | `node, vmid, memory, swap` | OPERATOR | No | Cambiar RAM |
| `update_cpu_lxc` | `node, vmid, cores, units, cpulimit` | OPERATOR | No | Cambiar CPU |

### Storage / Features / Snapshots

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_mount_points` | `node, vmid` | READ_ONLY | No | Puntos de montaje |
| `add_bind_mount` | `node, vmid, host_path, mp, acl, ...` | OPERATOR | No | Bind mount |
| `remove_bind_mount` | `node, vmid, mp, confirm` | ADMIN | Sí | Remover bind mount |
| `enable_nesting_lxc` | `node, vmid` | OPERATOR | No | Habilitar nesting |
| `enable_keyctl_lxc` | `node, vmid` | OPERATOR | No | Habilitar keyctl |
| `enable_fuse_lxc` | `node, vmid` | OPERATOR | No | Habilitar FUSE |
| `list_snapshots_lxc` | `node, vmid` | READ_ONLY | No | Listar snapshots |
| `create_snapshot_lxc` | `node, vmid, name, description` | OPERATOR | No | Crear snapshot |
| `rollback_snapshot_lxc` | `node, vmid, snapname, confirm` | ADMIN | Sí | Revertir snapshot |
| `delete_snapshot_lxc` | `node, vmid, snapname, confirm` | ADMIN | Sí | Eliminar snapshot |

---

## 4. Tools — Dominio Cluster

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `cluster_health` | — | READ_ONLY | No | Salud del cluster |
| `cluster_resources` | `type` | READ_ONLY | No | Recursos agregados |

---

## 5. Tools — Dominio Nodes

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_nodes` | — | READ_ONLY | No | Lista de nodos |
| `node_status` | `node` | READ_ONLY | No | Estado detallado |

---

## 6. Tools — Dominio Storage

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_storage` | — | READ_ONLY | No | Pools de almacenamiento |
| `storage_content` | `storage, node, type, content_type` | READ_ONLY | No | Contenido de un pool |
| `storage_status` | `storage, node` | READ_ONLY | No | Estado y uso |

---

## 7. Tools — Dominio Tasks

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `recent_tasks` | `node, limit, status, type, user` | READ_ONLY | No | Tareas recientes |
| `task_status` | `node, upid` | READ_ONLY | No | Estado de una tarea |

---

## 7b. Tools — Dominio Security

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `check_client_ip` | `ip_address` | READ_ONLY | No | Evaluar IP contra whitelist CIDR |
| `audit_security_rules` | — | READ_ONLY | No | Reglas de seguridad y estado de auditoría |
| `get_security_summary` | — | READ_ONLY | No | Resumen de política de seguridad |

---

## 8. Resources

Los Resources MCP proporcionan datos contextuales que el LLM puede leer automáticamente.

### Security

| URI | Descripción | Permiso | Data Source |
|---|---|---|---|
| `security://status` | Estado runtime de seguridad | READ_ONLY | `SecurityPolicyEngine.get_audit_status()` |
| `security://policy` | Configuración de política activa | READ_ONLY | `SecurityPolicyEngine.config` |
| `security://audit_summary` | Estadísticas de auditoría | READ_ONLY | `SecurityPolicyEngine.get_audit_status()` |

### Cluster

| URI | Descripción | Permiso | Data Source |
|---|---|---|---|
| `cluster://summary` | Resumen del cluster | READ_ONLY | `ClusterService.get_status()` |
| `cluster://health` | Salud del cluster | READ_ONLY | `ClusterService.get_health()` |
| `cluster://nodes` | Lista de nodos y estado | READ_ONLY | `NodesService.list_nodes()` |
| `cluster://vms` | Todas las VMs del cluster | READ_ONLY | `ClusterService.get_resources(type="vm")` |
| `cluster://containers` | Todos los CT del cluster | READ_ONLY | `ClusterService.get_resources(type="lxc")` |
| `cluster://storage` | Pools de almacenamiento | READ_ONLY | `StorageService.list_storage()` |
| `cluster://tasks` | Tareas recientes | READ_ONLY | `TasksService.get_tasks()` |

### Node

| URI | Descripción | Permiso | Data Source |
|---|---|---|---|
| `node://{node}/status` | Estado de nodo específico | READ_ONLY | `NodesService.get_status(node)` |
| `node://{node}/storage` | Storage de un nodo | READ_ONLY | `NodesService.get_storage(node)` |

### Storage

| URI | Descripción | Permiso | Data Source |
|---|---|---|---|
| `storage://{node}/summary` | Resumen de storage del nodo | READ_ONLY | Compuesto |

### VM

| URI | Descripción | Permiso | Data Source |
|---|---|---|---|
| `vm://{node}/{vmid}/status` | Estado de una VM | READ_ONLY | `VmService.get_status()` |
| `vm://{node}/{vmid}/config` | Config de una VM | READ_ONLY | `VmService.get_config()` |

### Container

| URI | Descripción | Permiso | Data Source |
|---|---|---|---|
| `container://{node}/{vmid}/status` | Estado de un CT | READ_ONLY | `LxcService.get_status()` |
| `container://{node}/{vmid}/config` | Config de un CT | READ_ONLY | `LxcService.get_config()` |


---

## 9. Prompts

Los Prompts MCP son plantillas de mensajes que guían al LLM en tareas específicas.

| Prompt | Descripción | Template |
|---|---|---|
| `migrate-vm` | Guía paso a paso para migrar una VM | Instrucciones de migración |
| `backup-strategy` | Guía para crear una estrategia de backups | Mejores prácticas |
| `new-vm-checklist` | Checklist pre-creación de VM | Requisitos mínimos |
| `troubleshoot-vm` | Diagnóstico de problemas de VM | Pasos de troubleshooting |

### migrate-vm

```
Guía para migrar VM "{vmid}" al nodo "{target_node}":

1. Verificar que el nodo destino tiene recursos disponibles
2. Verificar que ambos nodos están online
3. Si la VM está encendida, usar migración online
4. Monitorear el progreso con task_status
5. Verificar que la VM responde en el nodo destino

Riesgos: La migración online requiere CPU compatibles.
```

### backup-strategy

```
Crear una estrategia de backups:

1. Identificar VMs/CTs críticos
2. Elegir storage para backups (idealmente remoto: PBS/NFS)
3. Configurar schedule (diario, semanal, retención)
4. Verificar primer backup manualmente
5. Monitorear backups fallidos
```

### new-vm-checklist

```
Checklist pre-creación de VM:

1. ¿En qué nodo? Verificar recursos disponibles
2. ¿Qué storage para el disco? Verificar espacio
3. ¿ISO o template? Verificar disponibilidad
4. ¿Red? Verificar bridge disponible y VLAN si aplica
5. ¿Cloud-init? Preparar datos de configuración
6. ¿Tipo de disco? SCSI, VirtIO, SATA
7. ¿BIOS? SeaBIOS, OVMF (UEFI)
```

### troubleshoot-vm

```
Diagnóstico de VM "{vmid}":

1. Verificar estado de la VM: ¿running?
2. Verificar el nodo: ¿online? ¿recursos?
3. Verificar tareas recientes: ¿alguna falló?
4. Verificar logs si hay problemas recurrentes
5. Verificar conectividad de red
6. Verificar uso de recursos (CPU, RAM, disk I/O)
```

---

## 10. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`04-vm-domain.md`](04-vm-domain.md) | Dominio VM: tools en detalle |
| [`05-lxc-domain.md`](05-lxc-domain.md) | Dominio LXC: tools en detalle |
| [`06-support-domains.md`](06-support-domains.md) | Cluster, Nodes, Storage, Tasks |
| [`07-security-audit.md`](07-security-audit.md) | Permisos y confirmación |
