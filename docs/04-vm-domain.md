# 04 — Dominio VM (QEMU)

> **Propósito**: Documentar el diseño completo del dominio de máquinas virtuales QEMU/KVM, incluyendo su service, tools, y flujo de operaciones.

---

## Índice

1. [Visión General](#1-visión-general)
2. [VmService](#2-vmservice)
3. [Lifecycle](#3-lifecycle)
4. [Hardware](#4-hardware)
5. [Discos](#5-discos)
6. [Cloud-Init](#6-cloud-init)
7. [Boot y Firmware](#7-boot-y-firmware)
8. [Snapshots](#8-snapshots)
9. [Network](#9-network)
10. [Periféricos](#10-periféricos)
11. [Extras](#11-extras)
12. [Catálogo de Tools](#12-catálogo-de-tools)
13. [Documentos Relacionados](#13-documentos-relacionados)

---

## 1. Visión General

El dominio VM es el **dominio principal** del proyecto. Su objetivo es permitir la administración completa del ciclo de vida de máquinas virtuales QEMU/KVM en Proxmox VE.

**Principio**: Cada Tool representa una operación semántica que el usuario puede realizar desde la interfaz web de Proxmox, no un endpoint de la API.

**Arquitectura**:
- `services/vm_service.py` → Lógica de negocio.
- `domains/vm/tools.py` → Tools MCP.
- `domains/vm/resources.py` → Resources MCP.
- `domains/vm/prompts.py` → Prompts MCP.
- `models/vm.py` → Modelos Pydantic.

---

## 2. VmService

El `VmService` encapsula toda la lógica de negocio para VMs. Es el único módulo que conoce los detalles de la API de Proxmox para QEMU.

### Métodos del Service

| Categoría | Método | Descripción |
|---|---|---|
| Lifecycle | `list_vms(node)` | Lista VMs en un nodo |
| Lifecycle | `get_status(node, vmid)` | Estado de una VM |
| Lifecycle | `get_config(node, vmid)` | Configuración completa |
| Lifecycle | `create(params)` | Crear VM |
| Lifecycle | `clone(params)` | Clonar VM |
| Lifecycle | `delete(node, vmid, purge)` | Eliminar VM |
| Lifecycle | `start(node, vmid)` | Iniciar VM |
| Lifecycle | `stop(node, vmid)` | Detener (hard) |
| Lifecycle | `shutdown(node, vmid)` | Apagar (ACPI) |
| Lifecycle | `reboot(node, vmid)` | Reiniciar |
| Lifecycle | `pause(node, vmid)` | Pausar |
| Lifecycle | `resume(node, vmid)` | Reanudar |
| Lifecycle | `suspend(node, vmid)` | Suspender a disco |
| Lifecycle | `migrate(params)` | Migrar a otro nodo |
| Lifecycle | `template(node, vmid)` | Convertir a template |
| Lifecycle | `rename(node, vmid, name)` | Renombrar |
| Hardware | `update_cpu(node, vmid, config)` | Actualizar CPU |
| Hardware | `update_memory(node, vmid, config)` | Actualizar memoria |
| Disks | `resize_disk(params)` | Redimensionar disco |
| Disks | `add_disk(node, vmid, disk)` | Agregar disco |
| Disks | `remove_disk(node, vmid, disk)` | Eliminar disco |
| Disks | `move_disk(node, vmid, disk, target)` | Mover disco |
| Cloud-Init | `configure_cloudinit(node, vmid, config)` | Configurar Cloud-Init |
| Cloud-Init | `regenerate_cloudinit(node, vmid)` | Regenerar drive CI |
| Network | `update_network(node, vmid, config)` | Actualizar red |
| Snapshots | `list_snapshots(node, vmid)` | Listar snapshots |
| Snapshots | `create_snapshot(params)` | Crear snapshot |
| Snapshots | `rollback_snapshot(node, vmid, snapname)` | Revertir |
| Snapshots | `delete_snapshot(node, vmid, snapname)` | Eliminar |
| Config | `set_config(node, vmid, **params)` | Actualizar config |

---

## 3. Lifecycle

### Creación de VM

El flujo de creación coordina:
1. Validar parámetros (VmidCreateParams) con Pydantic.
2. Asignar VM ID automático si no se especifica.
3. Llamar a ProxmoxClient.create_vm().
4. Retornar OperationResult con task_id para tracking async.

### Operaciones de Estado

| Operación | Endpoint API | Descripción |
|---|---|---|
| start | `POST .../status/start` | Encender VM |
| stop | `POST .../status/stop` | Apagado forzado (como pull the plug) |
| shutdown | `POST .../status/shutdown` | Apagado graceful (ACPI) |
| reboot | `POST .../status/reboot` | Reinicio |
| pause | `POST .../status/suspend` | Pausar (mantiene RAM) |
| resume | `POST .../status/resume` | Reanudar desde pausa |
| suspend | `POST .../status/suspend` | Suspender a disco (libera RAM) |

Todas retornan un UPID que se incluye en el `OperationResult.task_id`.

### Clonación

Soporta:
- **Full clone**: Copia completa del disco. Independiente del template.
- **Linked clone**: Snapshot + copy-on-write. Dependiente del template.

### Migración

Soporta:
- **Live migration** (online): Sin tiempo de inactividad. Requiere shared storage o migración con discos locales.
- **Offline migration**: La VM se apaga durante la migración.

### Conversión a Template

Convierte una VM en un template. Esto permite crear clones linked clones rápidamente.

---

## 4. Hardware

### CPU

| Parámetro | Valores típicos | Descripción |
|---|---|---|
| `cores` | 1–128 | Cores visibles para el SO invitado |
| `sockets` | 1–255 | Sockets (afecta licencias) |
| `cpu` | host, kvm64, x86-64-v2-AES, etc. | Modelo de CPU expuesto |
| `numa` | 0/1 | Habilitar NUMA |
| `vcpus` | 1–128 | Hotplug CPUs (solo Linux) |

### Memoria

| Parámetro | Valores típicos | Descripción |
|---|---|---|
| `memory` | 512–1048576 | Memoria en MB |
| `ballooning` | 0/1 | Ballooning: permite reclamar RAM no usada |
| `hugepages` | any, 2048, 1048576 | Hugepages para rendimiento |

---

## 5. Discos

### Tipos de Disco Soportados

- **scsi**: VirtIO SCSI (recomendado, mejor rendimiento con `virtio-scsi-pci`).
- **virtio**: VirtIO Block (legado, sin soporte de discard/trim).
- **sata**: Emulación SATA (compatibilidad con SO antiguos).
- **ide**: Emulación IDE (solo para CD-ROMs o SO muy antiguos).

### Operaciones

| Operación | Descripción | Permiso | Confirmación |
|---|---|---|---|
| `add_disk` | Agregar nuevo disco | OPERATOR | No |
| `remove_disk` | Eliminar disco existente | OPERATOR | Sí |
| `resize_disk` | Redimensionar disco | OPERATOR | No |
| `move_disk` | Mover disco a otro storage | OPERATOR | No |

### Parámetros de Disco

| Parámetro | Opciones | Descripción |
|---|---|---|
| `cache` | none, writethrough, writeback, unsafe, directsync | Política de cache |
| `discard` | 0/1 | TRIM/discard (solo SCSI) |
| `iothread` | 0/1 | IO thread dedicado por disco |
| `ssd` | 0/1 | Marcar como SSD (TRIM) |
| `backup` | 0/1 | Incluir en backups |
| `replicate` | 0/1 | Incluir en replicación |

---

## 6. Cloud-Init

### Parámetros Cloud-Init

| Parámetro | Propósito |
|---|---|
| `ciuser` | Usuario a crear en primer boot |
| `cipassword` | Contraseña del usuario |
| `sshkeys` | Claves SSH públicas para acceso |
| `ipconfigN` | Configuración IP estática o DHCP |
| `nameserver` | Servidores DNS |
| `searchdomain` | Dominio de búsqueda DNS |
| `cicustom` | Archivos cloud-init personalizados |
| `ciupgrade` | Actualizar paquetes en primer boot |
| `citype` | nocloud (Linux) o configdrive2 (Windows) |

### Flujo de Configuración

1. La VM debe tener un drive Cloud-Init (ci idealmente en `ide2`).
2. Se configuran los parámetros via `set_vm_config()`.
3. Se regenera el drive Cloud-Init via `PUT .../qemu/{vmid}/cloudinit`.
4. Al iniciar la VM, cloud-init dentro del SO lee los parámetros y configura.

---

## 7. Boot y Firmware

### BIOS

| Tipo | Descripción |
|---|---|
| `seabios` | BIOS clásica. Compatible con todos los SO. |
| `ovmf` | UEFI. Requiere disco EFI (`efidisk0`). |

### UEFI + Secure Boot + TPM

Para habilitar UEFI con Secure Boot y TPM:

1. `bios=ovmf` → Usar firmware UEFI.
2. `efidisk0=storage:1` → Disco EFI (preformateado por Proxmox).
3. `tpm0=v2.0` → Módulo TPM 2.0 (requiere `tpmstate0=storage:1`).
4. Secure Boot se habilita via la config de OVMF.

### Orden de Boot

Formato: `boot="order=scsi0;net0;ide2"`

Se puede especificar el orden exacto de dispositivos.

### Watchdog

| Parámetro | Descripción |
|---|---|
| `watchdog=model=i6300esb,action=reset` | Watchdog que reinicia la VM si el SO no responde |

---

## 8. Snapshots

### Operaciones

| Operación | Confirmación | Descripción |
|---|---|---|
| `list_snapshots` | No | Listar snapshots existentes |
| `create_snapshot` | No | Crear nuevo snapshot |
| `rollback_snapshot` | **Sí** | Revertir la VM a un snapshot |
| `delete_snapshot` | **Sí** | Eliminar snapshot |

### Parámetros de Creación

- `snapname`: Nombre alfanumérico (máx 256 chars).
- `description`: Descripción opcional.
- `vmstate`: Si es `true`, incluye el estado de la RAM (el snapshot ocupa más pero captura el estado completo).

### Consideraciones

- Los snapshots no son backups. No protegen contra fallo del storage.
- Rollback requiere que la VM esté apagada (o se apaga durante la operación).
- Snapshots con `vmstate=true` requieren más espacio en disco.

---

## 9. Network

### Parámetros de Interfaz

| Parámetro | Ejemplo | Descripción |
|---|---|---|
| `model` | virtio, e1000, vmxnet3 | Modelo NIC |
| `bridge` | vmbr0, vmbr1 | Bridge al que conectar |
| `tag` | 100, 200 | VLAN tag (trunk si se omite) |
| `firewall` | 1 | Habilitar firewall de Proxmox |
| `rate` | 100 | Rate limit en MB/s |
| `queues` | 4 | Multi-queue (rendimiento) |
| `macaddr` | `BC:24:11:XX:YY:ZZ` | MAC address específica |

### Formato Interno

```
net0: virtio=BC:24:11:AA:BB:CC,bridge=vmbr0,firewall=1,tag=100,rate=100
```

---

## 10. Periféricos

### USB Passthrough

Se pasa un dispositivo USB del host a la VM:
```
args: -usb -device usb-host,hostbus=1,hostaddr=5
```

### PCI Passthrough

Se pasa un dispositivo PCI completo a la VM:
```
hostpci0: 01:00.0,pcie=1,x-vga=1
```

### GPU Passthrough

Requiere: IOMMU habilitado en el host, PCIe ACS, y config específica en la VM:
- `hostpci0: 01:00.0,pcie=1,x-vga=1`
- `machine: q35` (necesario para PCIe)
- `cpu: host,hidden=1` (ocultar que es VM)
- `vga: none` (desactivar VGA virtual)

### VirtIOFS

Compartir directorios host con la VM via `virtiofsd`:
```
args: -chardev socket,id=char0,path=/run/virtiofs-{tag}.sock \
      -device vhost-user-fs-pci,queue-size=1024,chardev=char0,tag={tag}
```

---

## 11. Extras

| Parámetro | Descripción |
|---|---|
| `tags` | Tags semánticos separados por `;` |
| `protection` | Si está activo, impide operaciones de borrado |
| `startup` | Orden de inicio: `order=N` o `order=N,up=N` |
| `watchdog` | Watchdog: `model=i6300esb,action=reset` |
| `agent` | QEMU Guest Agent: `enabled=1,fstrim_cloned_disks=1` |
| `description` | Descripción en texto libre de la VM |

---

## 12. Catálogo de Tools

### Tools VM (~30)

| Tool | Permiso | Confirmación | Input principal | Descripción |
|---|---|---|---|---|
| `list_vms` | READ_ONLY | No | node | Lista VMs en un nodo |
| `vm_status` | READ_ONLY | No | node, vmid | Estado de una VM |
| `vm_config` | READ_ONLY | No | node, vmid | Configuración completa |
| `create_vm` | OPERATOR | No | VmCreateParams | Crear VM |
| `clone_vm` | OPERATOR | No | VmCloneParams | Clonar VM |
| `delete_vm` | ADMIN | Sí | node, vmid, purge | Eliminar VM |
| `start_vm` | OPERATOR | No | node, vmid | Iniciar VM |
| `stop_vm` | OPERATOR | Sí | node, vmid | Hard stop |
| `shutdown_vm` | OPERATOR | Sí | node, vmid | Graceful shutdown |
| `reboot_vm` | OPERATOR | Sí | node, vmid | Reiniciar |
| `pause_vm` | OPERATOR | No | node, vmid | Pausar |
| `resume_vm` | OPERATOR | No | node, vmid | Reanudar |
| `suspend_vm` | OPERATOR | No | node, vmid | Suspender |
| `migrate_vm` | ADMIN | Sí | VmMigrateParams | Migrar |
| `template_vm` | OPERATOR | No | node, vmid | Convertir a template |
| `rename_vm` | OPERATOR | No | node, vmid, name | Renombrar |
| `update_cpu_vm` | OPERATOR | No | VmCpuConfig | Configurar CPU |
| `update_memory_vm` | OPERATOR | No | VmMemoryConfig | Configurar RAM |
| `resize_vm` | OPERATOR | No | VmDiskResize | Redimensionar disco |
| `add_disk_vm` | OPERATOR | No | VmDiskConfig | Agregar disco |
| `remove_disk_vm` | OPERATOR | Sí | node, vmid, disk | Quitar disco |
| `move_disk_vm` | OPERATOR | No | node, vmid, disk, target | Mover disco |
| `configure_cloudinit_vm` | OPERATOR | No | VmCloudInitConfig | Configurar CI |
| `update_network_vm` | OPERATOR | No | VmNetworkConfig | Configurar red |
| `list_snapshots_vm` | READ_ONLY | No | node, vmid | Listar snapshots |
| `create_snapshot_vm` | OPERATOR | No | SnapshotCreateParams | Crear snapshot |
| `rollback_snapshot_vm` | OPERATOR | Sí | node, vmid, snapname | Revertir |
| `delete_snapshot_vm` | OPERATOR | Sí | node, vmid, snapname | Eliminar snapshot |
| `regenerate_cloudinit_vm` | OPERATOR | No | node, vmid | Regenerar CI |
| `set_vm_option` | OPERATOR | No | node, vmid, **params | Opciones avanzadas |

---

## 13. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`03-models.md`](03-models.md) | Modelos Pydantic VM |
| [`02-proxmox-client.md`](02-proxmox-client.md) | Métodos VM del cliente |
| [`07-security-audit.md`](07-security-audit.md) | Permisos y confirmación |
| [`09-workflows.md`](09-workflows.md) | Workflows que usan VmService |
