# 03 — Modelos Pydantic

> **Propósito**: Catálogo completo de los modelos Pydantic v2 del proyecto, organizados por dominio.

---

## Índice

1. [Principios de Diseño](#1-principios-de-diseño)
2. [Modelos Compartidos](#2-modelos-compartidos)
3. [Modelos VM (QEMU)](#3-modelos-vm-qemu)
4. [Modelos LXC](#4-modelos-lxc)
5. [Modelos Cluster](#5-modelos-cluster)
6. [Modelos Nodes](#6-modelos-nodes)
7. [Modelos Storage](#7-modelos-storage)
8. [Modelos Tasks](#8-modelos-tasks)
9. [Modelos de Seguridad](#9-modelos-de-seguridad)
10. [Documentos Relacionados](#10-documentos-relacionados)

---

## 1. Principios de Diseño

- **Tipado fuerte**: Todos los modelos usan tipos concretos. Sin `Any` ni `dict` genéricos.
- **Validación en el boundary**: Los modelos definen constraints (rangos, patrones) en los campos.
- **Serialización directa**: Los modelos se serializan/deserializan automáticamente a/desde JSON.
- **Modelos de input vs output**: Los modelos de creación (params) son separados de los modelos de consulta (info/config).
- **Campos opcionales**: Se usan `| None` para campos que pueden no estar presentes en la respuesta de la API.
- **Documentación en el campo**: Cada campo crítico tiene `description` y `examples` en el `Field`.

---

## 2. Modelos Compartidos

### OperationResult

Resultado estándar que toda Tool MCP retorna.

| Campo | Tipo | Descripción |
|---|---|---|
| `success` | `bool` | Si la operación fue exitosa |
| `message` | `str` | Mensaje descriptivo para el LLM |
| `data` | `dict[str, Any] \| None` | Datos adicionales de la operación |
| `task_id` | `str \| None` | UPID de Proxmox para tracking async |
| `duration_ms` | `float \| None` | Duración de la operación |

### NodeReference

| Campo | Tipo | Descripción |
|---|---|---|
| `node` | `str` | Nombre del nodo Proxmox (e.g. "pve1") |

### VmReference

| Campo | Tipo | Descripción |
|---|---|---|
| `node` | `str` | Nombre del nodo |
| `vmid` | `int` | ID de la VM o contenedor |

### PaginationParams

| Campo | Tipo | Default | Descripción |
|---|---|---|---|
| `limit` | `int` | 50 | Máximo de resultados (1–500) |
| `offset` | `int` | 0 | Desplazamiento para paginación |

---

## 3. Modelos VM (QEMU)

### VmCreateParams

Parámetros para crear una máquina virtual.

| Campo | Tipo | Requerido | Descripción |
|---|---|---|---|
| `node` | `str` | Sí | Nodo Proxmox |
| `vmid` | `int \| None` | No | VM ID (auto si no se especifica) |
| `name` | `str` | Sí | Nombre de la VM |
| `memory` | `int` | Sí | Memoria en MB |
| `cores` | `int` | Sí | Número de cores CPU |
| `sockets` | `int` | No | Número de sockets (default: 1) |
| `cpu` | `str` | No | Tipo de CPU (default: "host") |
| `ostype` | `str \| None` | No | Tipo de OS invitado |
| `net0` | `str` | No | Config de red (default: "virtio,bridge=vmbr0") |
| `scsihw` | `str` | No | Controlador SCSI (default: "virtio-scsi-pci") |
| `scsi0` | `str \| None` | No | Disco SCSI (e.g. "local-lvm:32G") |
| `ide2` | `str \| None` | No | Cloud-init drive o ISO |
| `boot` | `str \| None` | No | Orden de boot |
| `bios` | `str \| None` | No | BIOS: "ovmf" (UEFI) o "seabios" |
| `efidisk0` | `str \| None` | No | Disco EFI para UEFI |
| `tpmstate0` | `str \| None` | No | Estado TPM |
| `tpm0` | `str \| None` | No | Versión TPM (e.g. "v2.0") |
| `agent` | `str \| None` | No | QEMU Guest Agent (e.g. "enabled=1") |
| `tags` | `str \| None` | No | Tags separados por punto y coma |
| `protection` | `bool \| None` | No | Protección contra borrado |
| `startup` | `str \| None` | No | Orden de inicio (e.g. "order=1") |
| `watchdog` | `str \| None` | No | Watchdog (e.g. "watchdog0=1") |
| `description` | `str \| None` | No | Descripción de la VM |

### VmCloneParams

Parámetros para clonar una VM.

| Campo | Tipo | Requerido | Descripción |
|---|---|---|---|
| `node` | `str` | Sí | Nodo del template |
| `vmid` | `int` | Sí | VM ID del template |
| `newid` | `int` | Sí | Nuevo VM ID |
| `name` | `str \| None` | No | Nuevo nombre |
| `target` | `str \| None` | No | Nodo destino (cross-node clone) |
| `full` | `bool` | No | Full clone (True) o linked clone (False) |
| `storage` | `str \| None` | No | Storage destino para full clone |

### VmMigrateParams

Parámetros para migrar una VM.

| Campo | Tipo | Requerido | Descripción |
|---|---|---|---|
| `node` | `str` | Sí | Nodo origen |
| `vmid` | `int` | Sí | VM ID |
| `target` | `str` | Sí | Nodo destino |
| `online` | `bool` | No | Live migration (default: True) |
| `with_local_disks` | `bool` | No | Migrar discos locales |
| `storage` | `str \| None` | No | Storage destino |

### VmCpuConfig

| Campo | Tipo | Descripción |
|---|---|---|
| `cores` | `int` | Número de cores |
| `sockets` | `int` | Número de sockets |
| `cpu` | `str` | Tipo de CPU |
| `numa` | `bool \| None` | Habilitar NUMA |
| `vcpus` | `int \| None` | Hotplug CPUs |

### VmMemoryConfig

| Campo | Tipo | Descripción |
|---|---|---|
| `memory` | `int` | Memoria en MB |
| `ballooning` | `bool \| None` | Habilitar ballooning |
| `hugepages` | `str \| None` | Hugepages: "any", "2048", "1048576" |

### VmDiskConfig

| Campo | Tipo | Descripción |
|---|---|---|
| `storage` | `str` | Storage pool |
| `size` | `str` | Tamaño (e.g. "32G") |
| `type` | `str` | Tipo: "scsi", "virtio", "ide", "sata" |
| `cache` | `str \| None` | Modo cache |
| `discard` | `bool \| None` | Habilitar discard |
| `iothread` | `bool \| None` | IO thread dedicado |
| `ssd` | `bool \| None` | Marcar como SSD |
| `backup` | `bool \| None` | Incluir en backups |

### VmDiskResize

| Campo | Tipo | Descripción |
|---|---|---|
| `node` | `str` | Nodo |
| `vmid` | `int` | VM ID |
| `disk` | `str` | Identificador del disco (e.g. "scsi0") |
| `size` | `str` | Tamaño a agregar/quitar (e.g. "+10G", "-5G") |

### VmCloudInitConfig

| Campo | Tipo | Descripción |
|---|---|---|
| `ciuser` | `str \| None` | Usuario a crear |
| `cipassword` | `str \| None` | Contraseña del usuario |
| `sshkeys` | `str \| None` | Claves SSH públicas |
| `ipconfig0` | `str \| None` | Config IP net0 |
| `ipconfig1` | `str \| None` | Config IP net1 |
| `nameserver` | `str \| None` | DNS servers |
| `searchdomain` | `str \| None` | Dominio de búsqueda DNS |
| `cicustom` | `str \| None` | Archivos cloud-init personalizados |
| `ciupgrade` | `bool \| None` | Actualizar paquetes en primer boot |
| `citype` | `str \| None` | Tipo: "nocloud" o "configdrive2" |

### VmNetworkConfig

| Campo | Tipo | Descripción |
|---|---|---|
| `interface` | `str` | Identificador (default: "net0") |
| `model` | `str` | Modelo: "virtio", "e1000", "vmxnet3" |
| `bridge` | `str` | Bridge (default: "vmbr0") |
| `firewall` | `bool \| None` | Habilitar firewall |
| `tag` | `int \| None` | VLAN tag |
| `rate` | `int \| None` | Rate limit en MB/s |
| `macaddr` | `str \| None` | MAC address |
| `queues` | `int \| None` | Multi-queue |

### SnapshotCreateParams

| Campo | Tipo | Descripción |
|---|---|---|
| `node` | `str` | Nodo |
| `vmid` | `int` | VM ID |
| `snapname` | `str` | Nombre del snapshot (solo alfanumérico y _-) |
| `description` | `str` | Descripción |
| `vmstate` | `bool` | Incluir estado de memoria (RAM) |

### VmInfo

Modelo de salida para información resumida de una VM.

| Campo | Tipo | Descripción |
|---|---|---|
| `vmid` | `int` | VM ID |
| `name` | `str \| None` | Nombre |
| `status` | `Literal["running","stopped","paused"] \| None` | Estado |
| `node` | `str` | Nodo |
| `cpu` | `float \| None` | Uso de CPU |
| `cpus` | `int \| None` | CPUs asignadas |
| `mem` | `int \| None` | Memoria usada |
| `maxmem` | `int \| None` | Memoria máxima |
| `disk` | `int \| None` | Disco usado |
| `maxdisk` | `int \| None` | Disco máximo |
| `uptime` | `int \| None` | Tiempo encendido |
| `template` | `int \| None` | Es template |
| `tags` | `str \| None` | Tags |
| `protection` | `bool \| None` | Protección activa |

### VmConfig

Modelo de salida para configuración detallada de una VM.

Campos que captura desde la API: vmid, name, cores, sockets, cpu, numa, vcpus, memory, ballooning, hugepages, boot, bios, disks (dict dinámico), networks (dict dinámico), ciuser, ipconfig0, sshkeys, agent, tags, protection, startup, watchdog, description.

### VmSnapshot

| Campo | Tipo | Descripción |
|---|---|---|
| `name` | `str` | Nombre del snapshot |
| `description` | `str \| None` | Descripción |
| `vmstate` | `int \| None` | Incluye RAM |
| `snaptime` | `int \| None` | Timestamp de creación |
| `parent` | `str \| None` | Snapshot padre |

---

## 4. Modelos LXC

### LxcCreateParams

| Campo | Tipo | Requerido | Descripción |
|---|---|---|---|
| `node` | `str` | Sí | Nodo Proxmox |
| `vmid` | `int \| None` | No | Container ID |
| `hostname` | `str` | Sí | Hostname |
| `ostype` | `Literal[...]` | Sí | "debian", "ubuntu", "centos", "alpine", "archlinux", "fedora" |
| `storage` | `str` | No | Storage (default: "local-lvm") |
| `rootfs_size` | `str` | No | Tamaño rootfs (default: "8G") |
| `memory` | `int` | Sí | Memoria en MB |
| `swap` | `int \| None` | No | Swap en MB |
| `cores` | `int` | Sí | Cores CPU |
| `unprivileged` | `bool` | No | Contenedor no privilegiado (default: True) |
| `nesting` | `bool \| None` | No | Habilitar nesting |
| `keyctl` | `bool \| None` | No | Habilitar keyctl |
| `fuse` | `bool \| None` | No | Habilitar FUSE |
| `net0` | `str` | No | Config de red (default: "name=eth0,bridge=vmbr0,ip=dhcp") |
| `password` | `str \| None` | No | Contraseña root |
| `ssh_public_keys` | `str \| None` | No | Claves SSH públicas |

### LxcConfig

Modelo de salida que captura: vmid, hostname, cores, memory, swap, unprivileged, ostype, rootfs, mount_points (dict dinámico), networks (dict dinámico), nesting, keyctl, fuse, nameserver, searchdomain, password, ssh_public_keys, apparmor, onboot, startup, description, protection, tags.

### LxcMountPoint

| Campo | Tipo | Descripción |
|---|---|---|
| `key` | `str` | Identificador (mp0, mp1, etc.) |
| `host_path` | `str` | Ruta en el host |
| `container_path` | `str` | Ruta en el contenedor |
| `shared` | `bool \| None` | Compartido entre nodos |
| `backup` | `bool \| None` | Incluir en backups |
| `read_only` | `bool \| None` | Solo lectura |

### LxcFeatures

| Campo | Tipo | Default | Descripción |
|---|---|---|---|
| `nesting` | `bool` | False | Nesting (Docker-in-LXC) |
| `keyctl` | `bool` | False | Keyctl |
| `fuse` | `bool \| None` | None | FUSE mounts |

### LxcSnapshot

| Campo | Tipo | Descripción |
|---|---|---|
| `name` | `str` | Nombre del snapshot |
| `description` | `str \| None` | Descripción |
| `snaptime` | `int \| None` | Timestamp de creación |
| `parent` | `str \| None` | Snapshot padre |

---

## 5. Modelos Cluster

### ClusterNodeInfo

| Campo | Tipo | Descripción |
|---|---|---|
| `node` | `str` | Nombre del nodo |
| `status` | `Literal["online", "offline"]` | Estado |
| `cpu` | `float \| None` | Uso de CPU |
| `maxcpu` | `int \| None` | CPUs totales |
| `mem` | `int \| None` | Memoria usada |
| `maxmem` | `int \| None` | Memoria total |
| `disk` | `int \| None` | Disco usado |
| `maxdisk` | `int \| None` | Disco total |
| `uptime` | `int \| None` | Tiempo encendido |

### ClusterStatus

| Campo | Tipo | Descripción |
|---|---|---|
| `nodes` | `list[ClusterNodeInfo]` | Lista de nodos |
| `quorate` | `bool \| None` | Hay quorum |
| `version` | `int \| None` | Versión del cluster |
| `name` | `str \| None` | Nombre del cluster |

### ClusterHealthSummary

| Campo | Tipo | Descripción |
|---|---|---|
| `cluster_name` | `str \| None` | Nombre del cluster |
| `total_nodes` | `int` | Total de nodos |
| `online_nodes` | `int` | Nodos online |
| `offline_nodes` | `int` | Nodos offline |
| `quorate` | `bool` | Hay quorum |
| `total_vms` | `int` | Total VMs |
| `running_vms` | `int` | VMs encendidas |
| `stopped_vms` | `int` | VMs apagadas |
| `total_containers` | `int` | Total contenedores |
| `total_storage` | `int` | Total storage pools |
| `overall_status` | `Literal["healthy", "degraded", "critical"]` | Estado general |

---

## 6. Modelos Nodes

### NodeInfo

| Campo | Tipo | Descripción |
|---|---|---|
| `node` | `str` | Nombre del nodo |
| `status` | `Literal["online", "offline"]` | Estado |
| `cpu` | `float \| None` | Uso de CPU |
| `maxcpu` | `int \| None` | CPUs totales |
| `mem` | `int \| None` | Memoria usada |
| `maxmem` | `int \| None` | Memoria total |
| `disk` | `int \| None` | Disco usado |
| `maxdisk` | `int \| None` | Disco total |
| `uptime` | `int \| None` | Tiempo encendido |

### NodeStatus

Igual que NodeInfo pero incluye además `kversion` (kernel version) y `pveversion` (versión de Proxmox).

---

## 7. Modelos Storage

### StoragePool

| Campo | Tipo | Descripción |
|---|---|---|
| `storage` | `str` | Nombre del storage |
| `type` | `str \| None` | Tipo (dir, nfs, cifs, lvm, zfs, etc.) |
| `status` | `str \| None` | Estado |
| `content` | `list[str] \| None` | Tipos de contenido soportados |
| `node` | `str \| None` | Nodo al que pertenece |
| `total` | `int \| None` | Capacidad total en bytes |
| `used` | `int \| None` | Usado en bytes |
| `avail` | `int \| None` | Disponible en bytes |

### StorageSummary

| Campo | Tipo | Descripción |
|---|---|---|
| `pools` | `list[StoragePool]` | Lista de pools |
| `total_space` | `int \| None` | Espacio total |
| `used_space` | `int \| None` | Espacio usado |
| `available_space` | `int \| None` | Espacio disponible |

---

## 8. Modelos Tasks

### TaskInfo

| Campo | Tipo | Descripción |
|---|---|---|
| `upid` | `str` | ID único de la tarea |
| `type` | `str \| None` | Tipo (qmstart, vzdump, etc.) |
| `id` | `str \| None` | ID del recurso afectado |
| `user` | `str \| None` | Usuario que inició la tarea |
| `status` | `str \| None` | Estado actual |
| `starttime` | `int \| None` | Timestamp de inicio |
| `node` | `str \| None` | Nodo |

### TaskList

| Campo | Tipo | Descripción |
|---|---|---|
| `tasks` | `list[TaskInfo]` | Lista de tareas |
| `total` | `int` | Total de tareas |

---

## 9. Modelos de Seguridad

### PermissionLevel

Enum con los valores: `READ_ONLY`, `OPERATOR`, `ADMIN`.

### OperationType

Enum con los valores: `READ`, `WRITE`, `DESTRUCTIVE`.

### AuditEntry

| Campo | Tipo | Descripción |
|---|---|---|
| `timestamp` | `datetime` | Momento de la operación |
| `tool_name` | `str` | Nombre de la tool invocada |
| `permission_level` | `PermissionLevel` | Nivel de permiso usado |
| `operation_type` | `OperationType` | Tipo de operación |
| `parameters` | `dict[str, Any]` | Parámetros de la llamada |
| `user_context` | `str \| None` | Contexto del usuario |
| `success` | `bool` | Si fue exitosa |
| `error` | `str \| None` | Mensaje de error si falló |
| `duration_ms` | `float \| None` | Duración en milisegundos |
| `task_id` | `str \| None` | UPID de Proxmox si aplica |

---

## 10. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`04-vm-domain.md`](04-vm-domain.md) | Service y Tools VM |
| [`05-lxc-domain.md`](05-lxc-domain.md) | Service y Tools LXC |
| [`07-security-audit.md`](07-security-audit.md) | Sistema de permisos |
