# 09 — Workflows

> **Propósito**: Documentar las automatizaciones complejas que combinan múltiples tools para lograr un objetivo de alto nivel.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Arquitectura de Workflows](#2-arquitectura-de-workflows)
3. [VM Lifecycle Workflows](#3-vm-lifecycle-workflows)
4. [LXC Lifecycle Workflows](#4-lxc-lifecycle-workflows)
5. [Operational Workflows](#5-operational-workflows)
6. [Documentos Relacionados](#6-documentos-relacionados)

---

## 1. Visión General

Los Workflows son automatizaciones de **múltiples pasos** que combinan varias tools MCP en una operación coordinada. A diferencia de las tools individuales, los workflows:

1. **Orquestan múltiples llamadas** a services/ProxmoxClient.
2. **Manejan estado intermedio** entre pasos.
3. **Recuperan errores** con rollback parcial.
4. **Reportan progreso** durante la ejecución.
5. **Validan precondiciones** antes de empezar.

### ¿Workflow o Tool?

| Situación | Solución |
|---|---|
| Una sola operación atómica | Tool MCP |
| Secuencia de operaciones coordinadas | Workflow |
| Operación que afecta múltiples VMs | Workflow |
| Operación multi-recuso (e.g., crear cluster) | Workflow |
| Operación que requiere verificación posterior | Workflow |

### Implementación

Los workflows se implementan en `src/proxmox_mcp/workflows/` como módulos independientes. Cada workflow:

1. Expone una función asíncrona pública.
2. Acepta un modelo Pydantic como input.
3. Reporta progreso via callbacks o logs.
4. Retorna un `WorkflowResult` con resultado y traza de pasos.

---

## 2. Arquitectura de Workflows

### WorkflowResult

| Campo | Tipo | Descripción |
|---|---|---|
| `workflow` | str | Nombre del workflow |
| `status` | "started" \| "running" \| "completed" \| "failed" \| "rolled_back" | Estado final |
| `steps` | list[StepResult] | Traza de cada paso ejecutado |
| `summary` | str | Resumen legible del resultado |
| `duration_ms` | float | Duración total |
| `error` | str \| None | Mensaje de error si falló |

### StepResult

| Campo | Tipo | Descripción |
|---|---|---|
| `step` | str | Nombre del paso |
| `status` | "success" \| "failed" \| "skipped" \| "rolled_back" | Estado del paso |
| `details` | str \| None | Detalles del resultado |
| `duration_ms` | float | Duración del paso |

### Estrategia de Rollback

Los workflows definen explícitamente qué pasos son **rollbackeables** y cuáles no. Por ejemplo:

| Paso | Rollbackeable | Acción de rollback |
|---|---|---|
| Crear VM | Sí | `delete_vm` |
| Configurar red | Sí | Revertir config de red |
| Iniciar VM | Sí | `stop_vm` |
| Clonar VM | Sí | `delete_vm` |
| Verificar estado | No | (solo lectura) |
| Conectar a VPN | No | Cambio externo al cluster |

Un workflow conrollback=true intentará revertir los pasos rollbackeables en orden inverso si un paso crítico falla.

---

## 3. VM Lifecycle Workflows

### 3.1 full_vm_provisioning

**Propósito**: Crear y configurar completamente una VM desde cero.

**Input**: `FullVmProvisioningParams`

| Paso | Service | Rollback | Descripción |
|---|---|---|---|
| 1. Detectar storage ISO | StorageService | No | Buscar ISO |
| 2. Verificar recursos del nodo | NodesService | No | CPU/RAM/disco |
| 3. Crear VM | VmService | Sí | `create_vm` |
| 4. Agregar discos adicionales (opcional) | VmService | Sí | `add_disk_vm` |
| 5. Configurar red | VmService | Sí | `update_network_vm` |
| 6. Configurar cloud-init | VmService | Sí | `configure_cloudinit_vm` |
| 7. Iniciar VM | VmService | Sí | `start_vm` |
| 8. Esperar estado running | VmService (pooling) | No | Verificar arranque |
| 9. Verificar conectividad | — | No | Reporte final |

**Output**: Información completa de la VM creada + estado post-arranque.

### 3.2 safe_vm_shutdown

**Propósito**: Intentar shutdown graceful con fallback a stop forzado si no responde.

**Input**: `node, vmid, timeout_graceful: int (default 120), confirm: bool`

| Paso | Rollback | Descripción |
|---|---|---|
| 1. Verificar VM running | No | Estado actual |
| 2. Enviar shutdown | No | `shutdown_vm(timeout)` |
| 3. Esperar | No | Pooling hasta timeout |
| 4. Si no se apagó: stop | No | `stop_vm` |
| 5. Verificar VM stopped | No | Estado final |

**Output**: Resultado con método de apagado usado (graceful/forced).

### 3.3 vm_migration_plan

**Propósito**: Evaluar y ejecutar migración de VM entre nodos con verificación pre/post.

**Input**: `node, vmid, target_node, online: bool (default true), confirm: bool`

| Paso | Rollback | Descripción |
|---|---|---|
| 1. Verificar nodo destino | No | Recursos, status |
| 2. Verificar compatibilidad | No | CPU, storage |
| 3. Migrar VM | Sí | `migrate_vm` |
| 4. Monitorear hasta completar | No | Pooling task |
| 5. Verificar VM en destino | No | Estado y respuesta |

### 3.4 bulk_vm_operations

**Propósito**: Ejecutar una operación sobre múltiples VMs identificadas por filtro.

**Input**: `filter: VmFilter, operation: str, params: dict`

**Soporta**:
- `start` — Iniciar todas las VMs del filtro
- `stop` — Detener (con confirmación individual)
- `shutdown` — Apagado graceful en lote
- `pause` — Pausar todas
- `resume` — Reanudar todas
- `migrate` — Migrar todas a un nodo
- `template` — Convertir todas a template

**Comportamiento**:
- Falla rápido: si una VM falla, se detiene (por defecto) o continúa (skip_on_error).
- Reporte por VM: indica éxito/fallo y duración por cada una.

---

## 4. LXC Lifecycle Workflows

### 4.1 full_container_provisioning

**Propósito**: Crear y configurar completamente un contenedor LXC.

**Input**: `FullLxcProvisioningParams`

| Paso | Rollback | Descripción |
|---|---|---|
| 1. Buscar template | Sí (no-op) | Localizar template en storage |
| 2. Verificar recursos | No | CPU/RAM/disco |
| 3. Crear contenedor | Sí | `create_container` |
| 4. Configurar recursos | Sí | CPU/RAM/rootfs |
| 5. Configurar red | Sí | (config LXC) |
| 6. Configurar DNS | Sí | `update_dns_lxc` |
| 7. Establecer contraseña | No | `set_container_password` |
| 8. Inyectar SSH key | No | `inject_ssh_key_lxc` |
| 9. Configurar features | Sí | Nesting, keyctl, FUSE |
| 10. Iniciar contenedor | Sí | `start_container` |
| 11. Verificar estado | No | Estado running |

### 4.2 container_template_prep

**Propósito**: Preparar un contenedor para convertirlo en template reusable.

| Paso | Descripción |
|---|---|
| 1. Verificar que el contenedor existe | Estado |
| 2. Configurar hostname genérico | `update_hostname_lxc` |
| 3. Limpiar hosts SSH / claves | Comando en CT |
| 4. Limpiar logs temporales | Comando en CT |
| 5. Detener contenedor | `stop_container` |
| 6. Convertir a template | `template_container` |

---

## 5. Operational Workflows

### 5.1 full_offsite_backup

**Propósito**: Backup completo de una VM con estados intermedios.

| Paso | Descripción |
|---|---|
| 1. Verificar storage de backups | Espacio, accesible |
| 2. Crear snapshot previo (opcional) | Consistencia (parallel) |
| 3. Ejecutar vzdump | Crear backup |
| 4. Verificar archivo de backup | Comprobar integridad |
| 5. Eliminar snapshot temporal (opcional) | Cleanup |

### 5.2 cluster_readiness_check

**Propósito**: Evaluar el estado general del cluster antes de operaciones críticas.

| Verificación | Fuente |
|---|---|
| Quorum del cluster | ClusterService |
| Nodos online | ClusterService |
| Storage disponible | StorageService |
| Alertas activas | (futuro: notificaciones) |
| Versiones de nodos consistentes | NodesService |

### 5.3 update_all_templates

**Propósito**: Descargar las últimas versiones de templates de contenedores.

| Paso | Descripción |
|---|---|
| 1. Listar templates disponibles | StorageService |
| 2. Verificar espacio en storage | StorageService |
| 3. Descargar nuevos templates | (futuro) |

---

## 6. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`04-vm-domain.md`](04-vm-domain.md) | Tools de VM usadas en workflows |
| [`05-lxc-domain.md`](05-lxc-domain.md) | Tools de LXC usadas en workflows |
| [`06-support-domains.md`](06-support-domains.md) | Tools de soporte |
| [`08-mcp-components.md`](08-mcp-components.md) | Catálogo de tools |
