# 06 — Dominios de Soporte

> **Propósito**: Documentar los dominios secundarios (Cluster, Nodes, Storage, Tasks) que existen para dar soporte a las operaciones principales de VM y LXC.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Dominio Cluster](#2-dominio-cluster)
3. [Dominio Nodes](#3-dominio-nodes)
4. [Dominio Storage](#4-dominio-storage)
5. [Dominio Tasks](#5-dominio-tasks)
6. [Documentos Relacionados](#6-documentos-relacionados)

---

## 1. Visión General

Estos dominios proporcionan información contextual necesaria para las operaciones de VM y LXC. Por ejemplo:
- **Cluster**: Para saber en qué nodos hay recursos disponibles.
- **Nodes**: Para conocer el estado y capacidad de los nodos.
- **Storage**: Para saber dónde crear discos y templates.
- **Tasks**: Para hacer seguimiento de operaciones asíncronas.

**Principio**: Son dominios de **solo lectura** en su mayoría. Las operaciones de escritura sobre estos dominios se implementarán en fases posteriores del roadmap.

### Arquitectura

Cada dominio sigue el mismo patrón que VM/LXC:
- `models/` → Modelos Pydantic.
- `services/` → Lógica de negocio.
- `domains/*/tools.py` → Tools MCP.
- `domains/*/resources.py` → Resources MCP.

---

## 2. Dominio Cluster

### Propósito

Proporcionar información sobre el estado de salud del cluster Proxmox, incluyendo nodos, quorum, recursos agregados.

### ClusterService

| Método | API Proxmox | Descripción |
|---|---|---|
| `get_status()` | `GET /cluster/status` | Estado del cluster (quorum, nodos) |
| `get_resources(type=None)` | `GET /cluster/resources` | Recursos agregados (vm, node, storage) |
| `get_health()` | Compuesto | Resumen de salud del cluster |

### Tools

| Tool | Permiso | Descripción |
|---|---|---|
| `cluster_health` | READ_ONLY | Estado de salud del cluster |
| `cluster_resources` | READ_ONLY | Recursos agregados (VMs, storage, nodos) |

### Resources

| URI | Descripción |
|---|---|
| `cluster://summary` | Resumen del cluster |
| `cluster://health` | Estado de salud (quorum, nodos online/offline) |
| `cluster://nodes` | Lista de nodos |
| `cluster://vms` | Todas las VMs del cluster |
| `cluster://containers` | Todos los contenedores |
| `cluster://storage` | Pools de almacenamiento |
| `cluster://tasks` | Tareas recientes |

### ClusterHealthSummary

Modelo de salida que incluye:
- `cluster_name`: Nombre del cluster.
- `total_nodes`, `online_nodes`, `offline_nodes`.
- `quorate`: Si hay quorum.
- `total_vms`, `running_vms`, `stopped_vms`.
- `total_containers`.
- `total_storage`.
- `overall_status`: "healthy", "degraded", "critical".

---

## 3. Dominio Nodes

### Propósito

Proporcionar información detallada sobre los nodos del cluster: estado, recursos, versión.

### NodesService

| Método | API Proxmox | Descripción |
|---|---|---|
| `list_nodes()` | `GET /nodes` | Lista todos los nodos |
| `get_status(node)` | `GET /nodes/{node}/status` | Estado detallado de un nodo |
| `get_storage(node)` | `GET /nodes/{node}/storage` | Storage disponible en un nodo |
| `get_network(node)` | `GET /nodes/{node}/network` | Configuración de red |

### Tools

| Tool | Permiso | Descripción |
|---|---|---|
| `list_nodes` | READ_ONLY | Lista nodos del cluster |
| `node_status` | READ_ONLY | Estado detallado de un nodo |

### Resources

| URI | Descripción |
|---|---|
| `node://{node}/status` | Estado de un nodo específico |
| `node://{node}/storage` | Storage de un nodo específico |

### NodeStatus

Incluye:
- `node`: Nombre del nodo.
- `status`: "online" / "offline".
- `cpu`, `maxcpu`: Uso y capacidad de CPU.
- `mem`, `maxmem`: Uso y capacidad de RAM.
- `disk`, `maxdisk`: Uso y capacidad de disco.
- `uptime`: Tiempo encendido.
- `kversion`: Versión del kernel.
- `pveversion`: Versión de Proxmox VE.

---

## 4. Dominio Storage

### Propósito

Proporcionar información sobre los pools de almacenamiento y su contenido (ISOs, templates, backups, discos).

### StorageService

| Método | API Proxmox | Descripción |
|---|---|---|
| `list_storage(node=None)` | `GET /storage` o `GET /nodes/{node}/storage` | Lista pools |
| `get_content(storage, node=None)` | `GET .../storage/{storage}/content` | Contenido del pool |
| `get_status(storage, node)` | `GET .../storage/{storage}/status` | Estado y uso |

### Tools

| Tool | Permiso | Descripción |
|---|---|---|
| `list_storage` | READ_ONLY | Lista pools de almacenamiento |
| `storage_content` | READ_ONLY | Contenido de un storage pool |
| `storage_status` | READ_ONLY | Estado y uso de un storage pool |

### Resources

| URI | Descripción |
|---|---|
| `storage://{node}/summary` | Resumen de storage de un nodo |

### Tipos de Storage Soportados

| Tipo | Descripción |
|---|---|
| `dir` | Directorio local |
| `nfs` | NFS mount |
| `cifs` | CIFS/SMB mount |
| `lvm` | LVM thin pool |
| `lvmthin` | LVM thin provisioning |
| `zfs` | ZFS pool |
| `zfsoverlay` | ZFS overlay |
| `pbs` | Proxmox Backup Server |

### Tipos de Contenido

| Tipo | Descripción |
|---|---|
| `images` | Discos de VM/CT |
| `rootdir` | Root de contenedores |
| `vztmpl` | Templates de contenedores |
| `backup` | Backups (vzdump) |
| `iso` | Imágenes ISO |
| `snippets` | Snippets (scripts, cloud-init) |

---

## 5. Dominio Tasks

### Propósito

Permite consultar y monitorear tareas asíncronas en Proxmox. Las operaciones como crear VM, clonar, migrar, etc., retornan un UPID que puede usarse para hacer seguimiento.

### TasksService

| Método | API Proxmox | Descripción |
|---|---|---|
| `get_tasks(node=None, **filters)` | `GET /cluster/tasks` o `GET /nodes/{node}/tasks` | Lista tareas recientes |
| `get_task_status(node, upid)` | `GET /nodes/{node}/tasks/{upid}/status` | Estado de una tarea |

### Tools

| Tool | Permiso | Descripción |
|---|---|---|
| `recent_tasks` | READ_ONLY | Tareas recientes del cluster |
| `task_status` | READ_ONLY | Estado de una tarea específica |

### TaskInfo

| Campo | Descripción |
|---|---|
| `upid` | ID único de la tarea (Universal Process ID) |
| `type` | Tipo: "qmstart", "qmstop", "vzdump", etc. |
| `id` | ID del recurso (e.g. "100" para una VM) |
| `user` | Usuario que inició la tarea |
| `status` | "running", "stopped" |
| `exitstatus` | "OK", "failed" (solo cuando status=stopped) |
| `starttime` | Timestamp de inicio |

### Filtros de Consulta

| Parámetro | Descripción |
|---|---|
| `node` | Filtrar por nodo |
| `type` | Filtrar por tipo (qmstart, vzdump, etc.) |
| `status` | Filtrar por estado (running, stopped) |
| `user` | Filtrar por usuario |
| `since` | Timestamp: solo tareas después de |
| `until` | Timestamp: solo tareas antes de |
| `limit` | Máximo de resultados |

---

## 6. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`03-models.md`](03-models.md) | Modelos Pydantic de soporte |
| [`02-proxmox-client.md`](02-proxmox-client.md) | Métodos del client |
| [`08-mcp-components.md`](08-mcp-components.md) | Catálogo completo de Tools/Resources |
