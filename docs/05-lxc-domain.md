# 05 — Dominio LXC

> **Propósito**: Documentar el diseño completo del dominio de contenedores LXC, incluyendo su service, tools, y flujo de operaciones.

---

## Índice

1. [Visión General](#1-visión-general)
2. [LxcService](#2-lxcservice)
3. [Lifecycle](#3-lifecycle)
4. [Recursos](#4-recursos)
5. [Configuración](#5-configuración)
6. [Mount Points](#6-mount-points)
7. [Features](#7-features)
8. [Network](#8-network)
9. [Snapshots](#9-snapshots)
10. [Templates](#10-templates)
11. [Catálogo de Tools](#11-catálogo-de-tools)
12. [Documentos Relacionados](#12-documentos-relacionados)

---

## 1. Visión General

El dominio LXC es el **segundo dominio principal** del proyecto, con igual prioridad que VM. Su objetivo es permitir la administración completa del ciclo de vida de contenedores LXC en Proxmox VE.

**Diferencia clave con VM**: Los contenedores LXC comparten el kernel del host, lo que permite:
- Mayor densidad de instancias.
- Menor overhead de recursos.
- Arranque casi instantáneo.
- Características especiales como nesting, mount points, features.

**Arquitectura**:
- `services/lxc_service.py` → Lógica de negocio.
- `domains/lxc/tools.py` → Tools MCP.
- `domains/lxc/resources.py` → Resources MCP.
- `domains/lxc/prompts.py` → Prompts MCP.
- `models/lxc.py` → Modelos Pydantic.

---

## 2. LxcService

El `LxcService` encapsula toda la lógica de negocio para contenedores LXC.

### Métodos del Service

| Categoría | Método | Descripción |
|---|---|---|
| Lifecycle | `list_containers(node)` | Lista contenedores |
| Lifecycle | `get_status(node, vmid)` | Estado |
| Lifecycle | `get_config(node, vmid)` | Configuración |
| Lifecycle | `create(params)` | Crear contenedor |
| Lifecycle | `clone(node, vmid, newid, **kwargs)` | Clonar |
| Lifecycle | `delete(node, vmid)` | Eliminar |
| Lifecycle | `start(node, vmid)` | Iniciar |
| Lifecycle | `stop(node, vmid)` | Detener |
| Lifecycle | `restart(node, vmid)` | Reiniciar |
| Lifecycle | `shutdown(node, vmid)` | Apagar |
| Config | `set_config(node, vmid, **params)` | Actualizar config |
| Config | `update_hostname(node, vmid, hostname)` | Cambiar hostname |
| Config | `update_dns(node, vmid, ns, sd)` | Configurar DNS |
| Config | `set_password(node, vmid, password)` | Establecer contraseña |
| Config | `set_ssh_keys(node, vmid, keys)` | Inyectar SSH keys |
| Resources | `resize_rootfs(node, vmid, size)` | Redimensionar rootfs |
| Resources | `update_memory(node, vmid, mem, swap)` | Actualizar RAM |
| Resources | `update_cpu(node, vmid, cores)` | Actualizar CPUs |
| Mount Points | `add_mount_point(node, vmid, mp)` | Agregar bind mount |
| Mount Points | `remove_mount_point(node, vmid, key)` | Quitar bind mount |
| Mount Points | `list_mount_points(node, vmid)` | Listar mounts |
| Features | `enable_nesting(node, vmid)` | Habilitar nesting |
| Features | `enable_keyctl(node, vmid)` | Habilitar keyctl |
| Features | `set_features(node, vmid, features)` | Configurar features |
| Snapshots | `list_snapshots(node, vmid)` | Listar snapshots |
| Snapshots | `create_snapshot(node, vmid, name, desc)` | Crear snapshot |
| Snapshots | `rollback_snapshot(node, vmid, name)` | Revertir |
| Snapshots | `delete_snapshot(node, vmid, name)` | Eliminar |
| Network | `update_network(node, vmid, iface, config)` | Actualizar red |
| Templates | `template(node, vmid)` | Convertir a template |
| Templates | `list_templates(node)` | Listar templates disponibles |

---

## 3. Lifecycle

### Creación de Contenedor

El flujo de creación:
1. Validar parámetros con `LxcCreateParams` (Pydantic).
2. Determinar storage y template automáticamente si no se especifican.
3. Llamar a `ProxmoxClient.create_container()`.
4. Retornar `OperationResult` con task_id.

### Parámetros Principales de Creación

| Parámetro | Ejemplo | Descripción |
|---|---|---|
| `ostype` | ubuntu | Debian, Ubuntu, CentOS, Alpine, Arch, Fedora |
| `hostname` | web-server | Hostname del contenedor |
| `storage` | local-lvm | Storage para rootfs |
| `rootfs_size` | 8G | Tamaño del disco root |
| `memory` | 1024 | Memoria en MB |
| `cores` | 2 | CPUs |
| `unprivileged` | true | Contenedor no privilegiado (seguro) |
| `net0` | name=eth0,bridge=vmbr0,ip=dhcp | Red |
| `password` | — | Contraseña root |
| `ssh_public_keys` | — | Claves SSH |

### Privileged vs Unprivileged

| Característica | Unprivileged | Privileged |
|---|---|---|
| **Seguridad** | Alta (UID mapping) | Baja (root en CT = root en host) |
| **Mount points** | Requiere ACLs | Directo |
| **Nesting** | Soporte completo | Soporte completo |
| **Dispositivos** | Limitado | Completo |
| **Recomendado** | Sí (default) | Solo cuando es necesario |

---

## 4. Recursos

### RootFS

| Operación | Descripción |
|---|---|
| `resize_rootfs(node, vmid, size)` | Redimensionar el filesystem root del contenedor |
| `update_memory(node, vmid, memory, swap)` | Cambiar asignación de memoria |
| `update_cpu(node, vmid, cores)` | Cambiar número de cores |

### Consideraciones

- Redimensionar rootfs solo puede **aumentar** el tamaño, no reducirlo.
- La memoria se puede cambiar en caliente (sin reiniciar el contenedor).
- Los cores se pueden cambiar en caliente.

---

## 5. Configuración

### Hostname y DNS

| Operación | API Proxmox |
|---|---|
| `update_hostname` | `PUT /nodes/{node}/lxc/{vmid}/config` con `hostname` |
| `update_dns` | `PUT .../config` con `nameserver` y `searchdomain` |

### Contraseña y SSH

| Operación | Descripción |
|---|---|
| `set_password` | Establece contraseña del usuario root |
| `set_ssh_keys` | Inyecta claves SSH públicas en `/root/.ssh/authorized_keys` |

### Config General

Soporta cualquier parámetro de la API via `set_config(node, vmid, **params)`, incluyendo:
- `onboot`: Iniciar al arrancar el nodo.
- `startup`: Orden de inicio.
- `protection`: Protección contra borrado.
- `tags`: Tags semánticos.
- `description`: Descripción en texto libre.
- `apparmor`: Perfil AppArmor (default, unconfined).
- `cmode`: Modo de consola (shell, tty, etc.)

---

## 6. Mount Points

### Bind Mounts

Los bind mounts permiten montar directorios del host dentro del contenedor.

```
Formato: mp0: /ruta/en/host,mp=/ruta/en/container,shared=1,backup=0
```

### Parámetros de Mount Point

| Parámetro | Descripción |
|---|---|
| `host_path` | Ruta absoluta en el host |
| `mp` | Ruta absoluta dentro del contenedor |
| `shared` | Compartido entre nodos del cluster |
| `backup` | Incluir en backups |
| `ro` | Solo lectura |

### Permisos en Contenedores No Privilegiados

Para contenedores unprivileged, los bind mounts requieren configuración adicional de permisos:
- El UID/GID dentro del contenedor está desplazado +100000 en el host.
- Se deben usar ACLs (`setfacl`) en el directorio del host.
- Alternativa: usar monturas CIFS/NFS con opciones de permisos abiertos.

### Operaciones

| Operación | Confirmación | Descripción |
|---|---|---|
| `add_bind_mount` | No | Agregar bind mount |
| `remove_bind_mount` | Sí | Quitar bind mount |
| `list_mount_points` | No | Listar mounts activos |

---

## 7. Features

### Nesting

Habilita la ejecución de Docker dentro del contenedor LXC.

```
features: nesting=1
```

**Requerimientos para Docker-in-LXC**:
1. `nesting=1` y `keyctl=1` en features.
2. `lxc.apparmor.profile: unconfined` (opcional, recomendado para Docker).
3. Kernel del host con soporte para cgroups v2.

### Keyctl

Habilita el acceso al keyring del kernel dentro del contenedor. Necesario para Docker.

### FUSE

Habilita monturas FUSE dentro del contenedor (squashfs, etc.).

### Operaciones

| Operación | Descripción |
|---|---|
| `enable_nesting(node, vmid)` | Habilitar nesting |
| `enable_keyctl(node, vmid)` | Habilitar keyctl |
| `set_features(node, vmid, features)` | Configurar todas las features |

---

## 8. Network

### Configuración de Red

Formato típico:
```
net0: name=eth0,bridge=vmbr0,ip=dhcp,ip6=dhcp
net0: name=eth0,bridge=vmbr0,ip=10.0.1.100/24,gw=10.0.1.1,ip6=auto
```

### Parámetros

| Parámetro | Descripción |
|---|---|
| `name` | Nombre del interfaz en el contenedor |
| `bridge` | Bridge al que conectar |
| `ip` | Dirección IPv4 y máscara (CIDR) o "dhcp" |
| `gw` | Gateway IPv4 |
| `ip6` | IPv6 (CIDR), "dhcp" o "auto" |
| `gw6` | Gateway IPv6 |
| `tag` | VLAN tag |
| `rate` | Rate limit |
| `firewall` | Habilitar firewall |
| `hwaddr` | MAC address |

---

## 9. Snapshots

### Operaciones

| Operación | Confirmación | Descripción |
|---|---|---|
| `list_snapshots_lxc` | No | Listar snapshots |
| `create_snapshot_lxc` | No | Crear snapshot |
| `rollback_snapshot_lxc` | **Sí** | Revertir a snapshot |
| `delete_snapshot_lxc` | **Sí** | Eliminar snapshot |

### Consideraciones

- Los snapshots LXC no pueden incluir el estado de la RAM (no hay `vmstate`).
- El contenedor debe estar detenido para rollback.
- Los snapshots incluyen el estado completo del filesystem.

---

## 10. Templates

### Conversión a Template

Un contenedor puede convertirse en template para crear clones rápidamente.

```
POST /nodes/{node}/lxc/{vmid}/template
```

### Templates Disponibles

Proxmox mantiene un catálogo de templates descargables:
```
GET /nodes/{node}/lxc
```

Los templates tienen `template=1` en su configuración y se almacenan típicamente en `local/vztmpl`.

---

## 11. Catálogo de Tools

### Tools LXC (~26)

| Tool | Permiso | Confirmación | Descripción |
|---|---|---|---|
| `list_containers` | READ_ONLY | No | Lista contenedores |
| `container_status` | READ_ONLY | No | Estado |
| `container_config` | READ_ONLY | No | Configuración |
| `create_container` | OPERATOR | No | Crear contenedor |
| `clone_container` | OPERATOR | No | Clonar |
| `delete_container` | ADMIN | Sí | Eliminar |
| `start_container` | OPERATOR | No | Iniciar |
| `stop_container` | OPERATOR | Sí | Detener |
| `restart_container` | OPERATOR | Sí | Reiniciar |
| `shutdown_container` | OPERATOR | Sí | Apagar |
| `update_hostname_lxc` | OPERATOR | No | Cambiar hostname |
| `update_dns_lxc` | OPERATOR | No | Configurar DNS |
| `set_container_password` | OPERATOR | No | Contraseña root |
| `inject_ssh_key_lxc` | OPERATOR | No | Inyectar SSH keys |
| `resize_rootfs_lxc` | OPERATOR | No | Redimensionar rootfs |
| `update_memory_lxc` | OPERATOR | No | Actualizar RAM |
| `update_cpu_lxc` | OPERATOR | No | Actualizar CPUs |
| `add_bind_mount` | OPERATOR | No | Agregar bind mount |
| `remove_bind_mount` | OPERATOR | Sí | Quitar bind mount |
| `list_mount_points` | READ_ONLY | No | Listar mounts |
| `enable_nesting_lxc` | OPERATOR | No | Habilitar nesting |
| `enable_keyctl_lxc` | OPERATOR | No | Habilitar keyctl |
| `list_snapshots_lxc` | READ_ONLY | No | Listar snapshots |
| `create_snapshot_lxc` | OPERATOR | No | Crear snapshot |
| `rollback_snapshot_lxc` | OPERATOR | Sí | Revertir |
| `delete_snapshot_lxc` | OPERATOR | Sí | Eliminar |
| `template_container` | OPERATOR | No | Convertir a template |
| `set_container_option` | OPERATOR | No | Opciones avanzadas |

---

## 12. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`03-models.md`](03-models.md) | Modelos Pydantic LXC |
| [`02-proxmox-client.md`](02-proxmox-client.md) | Métodos LXC del cliente |
| [`07-security-audit.md`](07-security-audit.md) | Permisos y confirmación |
| [`09-workflows.md`](09-workflows.md) | Workflows que usan LxcService |
