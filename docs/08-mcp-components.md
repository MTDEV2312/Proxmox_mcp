# 08 — Componentes MCP

> **Propósito**: Catalogar el inventario autoritativo y completo de todas las 72 Tools, 18 Resources y 14 Prompts expuestos por el servidor FastMCP en sus 8 dominios.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Tools — Dominio QEMU Virtual Machine (`vm`)](#2-tools--dominio-qemu-virtual-machine-vm)
3. [Tools — Dominio LXC Container (`lxc`)](#3-tools--dominio-lxc-container-lxc)
4. [Tools — Dominio Cluster (`cluster`)](#4-tools--dominio-cluster-cluster)
5. [Tools — Dominio Nodes (`nodes`)](#5-tools--dominio-nodes-nodes)
6. [Tools — Dominio Storage (`storage`)](#6-tools--dominio-storage-storage)
7. [Tools — Dominio Tasks (`tasks`)](#7-tools--dominio-tasks-tasks)
8. [Tools — Dominio Workflows (`workflows`)](#8-tools--dominio-workflows-workflows)
9. [Tools — Dominio Security (`security`)](#9-tools--dominio-security-security)
10. [Resources (18 Resources)](#10-resources-18-resources)
11. [Prompts (14 Prompts)](#11-prompts-14-prompts)
12. [Documentos Relacionados](#12-documentos-relacionados)

---

## 1. Visión General

El servidor FastMCP expone tres categorías de primitivas MCP:

| Componente | Total | Propósito | Ejemplo |
|---|---|---|---|
| **Tools** | 72 | Acciones de lectura, escritura y administración ejecutable | `create_vm`, `run_provisioning_workflow` |
| **Resources** | 18 | Puntos de datos contextuales que el LLM puede leer | `cluster://health`, `vm://{node}/{vmid}/status` |
| **Prompts** | 14 | Plantillas de mensajes e instructivos guidos reutilizables | `provision_vm`, `security_audit` |

---

## 2. Tools — Dominio QEMU Virtual Machine (`vm`)

Catálogo de 28 herramientas para gestión completa de máquinas virtuales QEMU:

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_vms` | `node` | READ_ONLY | No | Listar VMs en el cluster o nodo |
| `vm_status` | `node, vmid` | READ_ONLY | No | Obtener estado de ejecución |
| `vm_config` | `node, vmid, current` | READ_ONLY | No | Consultar configuración |
| `create_vm` | `VmCreateParams` | OPERATOR | No | Crear una nueva VM |
| `clone_vm` | `node, vmid, newid, target, name, full` | OPERATOR | No | Clonar VM o plantilla |
| `delete_vm` | `node, vmid, confirm, purge` | ADMIN | **Sí** | Eliminar VM y sus discos |
| `start_vm` | `node, vmid` | OPERATOR | No | Iniciar encendido de la VM |
| `stop_vm` | `node, vmid, confirm` | OPERATOR | **Sí** | Detención forzada |
| `shutdown_vm` | `node, vmid, timeout, confirm` | OPERATOR | **Sí** | Apagado ACPI graceful |
| `reboot_vm` | `node, vmid, timeout, confirm` | OPERATOR | **Sí** | Reiniciar sistema operativo |
| `pause_vm` | `node, vmid` | OPERATOR | No | Pausar ejecución en RAM |
| `resume_vm` | `node, vmid` | OPERATOR | No | Reanudar VM pausada |
| `suspend_vm` | `node, vmid` | OPERATOR | No | Suspender estado a disco |
| `template_vm` | `node, vmid` | OPERATOR | No | Convertir VM a plantilla |
| `update_cpu_vm` | `node, vmid, cores, sockets, type, numa` | OPERATOR | No | Ajustar vCPUs y topología |
| `update_memory_vm` | `node, vmid, memory` | OPERATOR | No | Ajustar memoria RAM |
| `resize_vm` | `node, vmid, disk, size` | OPERATOR | No | Incrementar tamaño de disco |
| `add_disk_vm` | `node, vmid, AddDiskParams` | OPERATOR | No | Adjuntar nuevo disco |
| `remove_disk_vm` | `node, vmid, disk, confirm` | ADMIN | **Sí** | Eliminar disco virtual |
| `move_disk_vm` | `node, vmid, disk, storage` | OPERATOR | No | Mover disco a otro storage pool |
| `update_network_vm` | `node, vmid, network_id, model, bridge, ...` | OPERATOR | No | Reconfigurar interfaz de red |
| `configure_cloudinit_vm` | `CloudInitConfig` | OPERATOR | No | Configurar datos Cloud-Init |
| `regenerate_cloudinit_vm` | `node, vmid` | OPERATOR | No | Regenerar ISO Cloud-Init |
| `list_snapshots_vm` | `node, vmid` | READ_ONLY | No | Listar árbol de snapshots |
| `create_snapshot_vm` | `node, vmid, name, description` | OPERATOR | No | Crear snapshot |
| `rollback_snapshot_vm` | `node, vmid, snapname, confirm` | ADMIN | **Sí** | Revertir estado a snapshot |
| `delete_snapshot_vm` | `node, vmid, snapname, confirm` | ADMIN | **Sí** | Eliminar snapshot |
| `migrate_vm` | `node, vmid, target, online, confirm` | ADMIN | **Sí** | Migrar VM a otro nodo |

---

## 3. Tools — Dominio LXC Container (`lxc`)

Catálogo de 28 herramientas para contenedores LXC:

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_containers` | `node` | READ_ONLY | No | Listar contenedores LXC |
| `container_status` | `node, vmid` | READ_ONLY | No | Obtener estado de runtime |
| `container_config` | `node, vmid, current` | READ_ONLY | No | Obtener configuración |
| `create_container` | `LxcCreateParams` | OPERATOR | No | Crear contenedor LXC |
| `clone_container` | `node, vmid, newid, target, full` | OPERATOR | No | Clonar contenedor |
| `delete_container` | `node, vmid, confirm, purge` | ADMIN | **Sí** | Eliminar contenedor |
| `start_container` | `node, vmid` | OPERATOR | No | Iniciar contenedor |
| `stop_container` | `node, vmid, confirm` | OPERATOR | **Sí** | Detención forzada |
| `shutdown_container` | `node, vmid, timeout, confirm` | OPERATOR | **Sí** | Apagado graceful |
| `restart_container` | `node, vmid, timeout, confirm` | OPERATOR | **Sí** | Reiniciar contenedor |
| `template_container` | `node, vmid` | OPERATOR | No | Convertir a plantilla |
| `update_hostname_lxc` | `node, vmid, hostname` | OPERATOR | No | Cambiar hostname |
| `update_dns_lxc` | `node, vmid, searchdomain, nameserver` | OPERATOR | No | Cambiar DNS |
| `set_container_password` | `node, vmid, password` | OPERATOR | No | Cambiar clave root |
| `inject_ssh_key_lxc` | `node, vmid, ssh_public_key` | OPERATOR | No | Inyectar clave SSH |
| `resize_rootfs_lxc` | `node, vmid, size` | OPERATOR | No | Redimensionar rootfs |
| `update_memory_lxc` | `node, vmid, memory, swap` | OPERATOR | No | Cambiar RAM y Swap |
| `update_cpu_lxc` | `node, vmid, cores, units, cpulimit` | OPERATOR | No | Cambiar CPU |
| `list_mount_points` | `node, vmid` | READ_ONLY | No | Listar puntos de montaje |
| `add_bind_mount` | `node, vmid, host_path, mp, acl, ...` | OPERATOR | No | Agregar bind mount |
| `remove_bind_mount` | `node, vmid, mp, confirm` | ADMIN | **Sí** | Remover bind mount |
| `enable_nesting_lxc` | `node, vmid` | OPERATOR | No | Habilitar nesting (Docker) |
| `enable_keyctl_lxc` | `node, vmid` | OPERATOR | No | Habilitar keyctl |
| `enable_fuse_lxc` | `node, vmid` | OPERATOR | No | Habilitar FUSE |
| `list_snapshots_lxc` | `node, vmid` | READ_ONLY | No | Listar snapshots |
| `create_snapshot_lxc` | `node, vmid, name, description` | OPERATOR | No | Crear snapshot |
| `rollback_snapshot_lxc` | `node, vmid, snapname, confirm` | ADMIN | **Sí** | Revertir snapshot |
| `delete_snapshot_lxc` | `node, vmid, snapname, confirm` | ADMIN | **Sí** | Eliminar snapshot |

---

## 4. Tools — Dominio Cluster (`cluster`)

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `cluster_health` | — | READ_ONLY | No | Evaluación de salud y quorum del cluster |
| `cluster_resources` | `type` | READ_ONLY | No | Resumen agregado de recursos virtuales |

---

## 5. Tools — Dominio Nodes (`nodes`)

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_nodes` | — | READ_ONLY | No | Listar miembros del cluster |
| `node_status` | `node` | READ_ONLY | No | Métricas de CPU, RAM, uptime del nodo |

---

## 6. Tools — Dominio Storage (`storage`)

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `list_storage` | — | READ_ONLY | No | Listar pools de almacenamiento |
| `storage_content` | `storage, node, type, content_type` | READ_ONLY | No | Consultar volumenes e imágenes |
| `storage_status` | `storage, node` | READ_ONLY | No | Estado de capacidad y espacio usado |

---

## 7. Tools — Dominio Tasks (`tasks`)

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `recent_tasks` | `node, limit, status, type, user` | READ_ONLY | No | Consultar historial de tareas |
| `task_status` | `node, upid` | READ_ONLY | No | Estado de tarea por UPID |

---

## 8. Tools — Dominio Workflows (`workflows`)

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `run_provisioning_workflow` | `ProvisioningParams` | OPERATOR | No | Provisionamiento multi-paso VM/LXC con rollback automático |
| `run_bulk_operation` | `BulkOpParams` | OPERATOR | Si (acción `stop`) | Acciones en lote filtradas por tags o IDs |
| `run_backup_flow` | `BackupFlowParams` | OPERATOR | No | Flujo de backup completo (pre-check, pre-snap, vzdump, cleanup) |
| `run_cluster_check` | `ClusterCheckParams` | READ_ONLY | No | Chequeo integral de capacidad y tareas del cluster |

---

## 9. Tools — Dominio Security (`security`)

| Tool | Parámetros | Permiso | Confirmación | Descripción |
|---|---|---|---|---|
| `check_client_ip` | `ip_address` | READ_ONLY | No | Probar IP contra la lista blanca CIDR |
| `audit_security_rules` | — | READ_ONLY | No | Consultar reglas activas de seguridad |
| `get_security_summary` | — | READ_ONLY | No | Resumen de métricas de seguridad y auditoría |

---

## 10. Resources (18 Resources)

| URI Resource | Dominio | Permiso | Fuente de Datos |
|---|---|---|---|
| `cluster://summary` | Cluster | READ_ONLY | `ClusterService.get_status()` |
| `cluster://health` | Cluster | READ_ONLY | `ClusterService.get_health()` |
| `node://{node}/status` | Nodes | READ_ONLY | `NodesService.get_status(node)` |
| `node://{node}/storage` | Nodes | READ_ONLY | `NodesService.get_storage(node)` |
| `storage://{node}/summary` | Storage | READ_ONLY | `StorageService.get_status(node)` |
| `vm://{node}/{vmid}/status` | VM | READ_ONLY | `VmService.get_status(node, vmid)` |
| `vm://{node}/{vmid}/config` | VM | READ_ONLY | `VmService.get_config(node, vmid)` |
| `vm://{node}/{vmid}/snapshots` | VM | READ_ONLY | `VmService.list_snapshots(node, vmid)` |
| `lxc://{node}/{vmid}/status` | LXC | READ_ONLY | `LxcService.get_status(node, vmid)` |
| `lxc://{node}/{vmid}/config` | LXC | READ_ONLY | `LxcService.get_config(node, vmid)` |
| `lxc://{node}/{vmid}/snapshots` | LXC | READ_ONLY | `LxcService.list_snapshots(node, vmid)` |
| `container://{node}/{vmid}/status` | LXC | READ_ONLY | Alias de `lxc://.../status` |
| `container://{node}/{vmid}/config` | LXC | READ_ONLY | Alias de `lxc://.../config` |
| `container://{node}/{vmid}/snapshots` | LXC | READ_ONLY | Alias de `lxc://.../snapshots` |
| `task://{node}/{upid}/log` | Tasks | READ_ONLY | `TasksService.get_task_log(node, upid)` |
| `security://status` | Security | READ_ONLY | `SecurityPolicyEngine.get_audit_status()` |
| `security://policy` | Security | READ_ONLY | `SecurityPolicyEngine.config` |
| `security://audit_summary` | Security | READ_ONLY | `SecurityPolicyEngine.get_audit_summary()` |

---

## 11. Prompts (14 Prompts)

| Prompt Name | Dominio | Descripción |
|---|---|---|
| `provision_vm` | VM | Guía interactiva de asignación de hardware y creación de VM |
| `vm_snapshot_workflow` | VM | Guía paso a paso para snapshots y rollback de VM |
| `cloudinit_config` | VM | Instructivo para inyección de usuarios y red con Cloud-Init |
| `provision_container` | LXC | Checklist de creación de contenedores LXC |
| `lxc_troubleshooting` | LXC | Guía de diagnóstico para contenedores con fallos |
| `lxc_snapshot_workflow` | LXC | Instructivo para snapshots de contenedores |
| `cluster_diagnostics` | Cluster | Diagnóstico integral de quorum y nodos |
| `node_diagnostics` | Nodes | Análisis de saturación de recursos en hosts |
| `storage_inspection` | Storage | Inspección de espacio y limpieza de volumenes |
| `task_troubleshooting` | Tasks | Análisis de logs de tareas Proxmox fallidas (UPID) |
| `workflow_selection` | Workflows | Árbol de decisión para seleccionar flujos de automatización |
| `guided_provisioning` | Workflows | Asistente de despliegue multi-capa |
| `security_audit` | Security | Auditoría de reglas RBAC, IPs y logs de auditoría |
| `ip_permission_check` | Security | Verificación de permisos por dirección IP |

---

## 12. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general del servidor |
| [`07-security-audit.md`](07-security-audit.md) | Detalles de seguridad y permisos |
| [`09-workflows.md`](09-workflows.md) | Documentación de automatizaciones complejas |
