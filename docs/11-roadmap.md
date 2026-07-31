# 11 — Roadmap de Implementación

> **Propósito**: Definir el orden de implementación del proyecto, priorizando el core funcional y minimizando riesgos.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Fase 0: Fundación](#2-fase-0-fundación)
3. [Fase 1: Core de VM](#3-fase-1-core-de-vm)
4. [Fase 2: Core de LXC](#4-fase-2-core-de-lxc)
5. [Fase 3: Cloud-Init y Snapshots](#5-fase-3-cloud-init-y-snapshots)
6. [Fase 4: Dominios de Soporte](#6-fase-4-dominios-de-soporte)
7. [Fase 5: Workflows](#7-fase-5-workflows)
8. [Fase 6: Features Avanzados](#8-fase-6-features-avanzados)
9. [Fase 7: Polaco y Documentación](#9-fase-7-polaco-y-documentación)
10. [Estimación y Dependencias](#10-estimación-y-dependencias)
11. [Documentos Relacionados](#11-documentos-relacionados)

---

## 1. Visión General

### Principios de Priorización

1. **Core funcional primero**: VM lifecycle > LXC lifecycle > soporte.
2. **Datos antes de acciones**: tools READ_ONLY antes que WRITE.
3. **Seguridad desde el día 1**: auth, permisos y auditoría en Fase 0.
4. **Tests antes de features**: cada fase incluye tests.
5. **MVP entregable**: Fase 1 debe producir un servidor MCP funcional.

### Hitos Clave

| Hito | Fase | Descripción | Estado |
|---|---|---|---|
| M0 | 0 | Servidor MCP arranca, se conecta a Proxmox | **Completado** (100%) |
| M1 | 1 | Se puede crear y gestionar VMs | **Completado** (100%) |
| M2 | 2 | Se puede crear y gestionar contenedores | **Completado** (100%) |
| M3 | 3 | Cloud-init y snapshots funcionales | **Completado** (100%) |
| M4 | 4 | Cluster, nodes, storage, tasks disponibles | **Completado** (100%) |
| M5 | 5 | Workflows de provisioning completos | **Completado** (100%) |
| M6 | 6 | Migración, backup, templates avanzados y Hardening de Seguridad | **Completado** (100%) |
| M7 | 7 | Documentación y polaco final (Release v1.0.0) | **Completado** (100%) |

---

## 2. Fase 0: Fundación

**Objetivo**: Tener el servidor MCP funcional con autenticación, configuración y estructura base.

### Tareas

| # | Tarea | Dependencias | Esfuerzo |
|---|---|---|---|
| 0.1 | Inicializar proyecto con uv | — | Pequeño |
| 0.2 | Configurar Ruff, MyPy strict, pre-commit | — | Pequeño |
| 0.3 | Crear estructura de directorios | — | Pequeño |
| 0.4 | Implementar Config (pydantic-settings) | — | Pequeño |
| 0.5 | Implementar ProxmoxClient (auth + GET) | — | Mediano |
| 0.6 | Implementar AuthManager (token+cookie) | 0.5 | Pequeño |
| 0.7 | Implementar excepciones tipadas | — | Pequeño |
| 0.8 | Implementar AuditLogger | — | Pequeño |
| 0.9 | Implementar middleware de permisos | — | Mediano |
| 0.10 | Crear main.py con FastMCP | 0.4, 0.5 | Pequeño |
| 0.11 | Tests de Fase 0 | 0.4-0.10 | Mediano |

### Output

- Servidor MCP arranca, se conecta a Proxmox.
- `ProxmoxClient` lista VMs, nodos, storage (GET básico).
- AuditLogger registra cada llamada.
- Middleware de permisos bloquea tools sin permiso suficiente.

### Tests Clave

- `test_proxmox_client_auth` — Login exitoso y fallido.
- `test_proxmox_client_get` — GET request y parseo.
- `test_middleware_permissions` — Bloqueo de tools sin permiso.
- `test_audit_logger` — Formato y persistencia.

---

## 3. Fase 1: Core de VM

**Objetivo**: Implementar el lifecycle completo de VMs y sus tools MCP.

### Tareas

| # | Tarea | Dependencias | Esfuerzo |
|---|---|---|---|
| 1.1 | Modelos Pydantic de VM | 0.3 | Pequeño |
| 1.2 | VmService: status + config | 0.5, 1.1 | Pequeño |
| 1.3 | VmService: create + delete | 0.5, 1.1 | Mediano |
| 1.4 | VmService: start/stop/shutdown/reboot | 0.5, 1.1 | Mediano |
| 1.5 | VmService: pause/resume/suspend | 0.5, 1.1 | Pequeño |
| 1.6 | VmService: template + clone | 0.5, 1.1 | Mediano |
| 1.7 | VmService: CPU, RAM, resize | 0.5, 1.1 | Mediano |
| 1.8 | VmService: disks (add/remove/move) | 0.5, 1.1 | Mediano |
| 1.9 | VmService: network | 0.5, 1.1 | Pequeño |
| 1.10 | Tools MCP de VM (catálogo completo) | 1.2-1.9 | Mediano |
| 1.11 | Tests de Fase 1 | 1.1-1.10 | Grande |

### Output

- Herramientas MCP completas para VMs.
- Creación, clonación, ciclo de vida, hardware.

---

## 4. Fase 2: Core de LXC

**Objetivo**: Implementar el lifecycle completo de contenedores LXC.

### Tareas

| # | Tarea | Dependencias | Esfuerzo |
|---|---|---|---|
| 2.1 | Modelos Pydantic de LXC | 0.3 | Pequeño |
| 2.2 | LxcService: status + config | 0.5, 2.1 | Pequeño |
| 2.3 | LxcService: create + delete | 0.5, 2.1 | Mediano |
| 2.4 | LxcService: start/stop/shutdown/restart | 0.5, 2.1 | Mediano |
| 2.5 | LxcService: recursos (CPU, RAM, rootfs) | 0.5, 2.1 | Mediano |
| 2.6 | LxcService: red + DNS + hostname | 0.5, 2.1 | Pequeño |
| 2.7 | LxcService: features (nesting, keyctl, FUSE) | 0.5, 2.1 | Pequeño |
| 2.8 | LxcService: mount points | 0.5, 2.1 | Mediano |
| 2.9 | Tools MCP de LXC (catálogo completo) | 2.2-2.8 | Mediano |
| 2.10 | Tests de Fase 2 | 2.1-2.9 | Grande |

### Output

- Herramientas MCP completas para contenedores.
- Features de LXC: nesting, FUSE, mount points.

---

## 5. Fase 3: Cloud-Init y Snapshots

**Objetivo**: Implementar cloud-init y snapshots para VM y LXC.

### Tareas

| # | Tarea | Dependencias | Esfuerzo |
|---|---|---|---|
| 3.1 | Modelos de CloudInit | 1.1 | Pequeño |
| 3.2 | VmService: configure_cloudinit | 0.5, 3.1 | Mediano |
| 3.3 | VmService: regenerate_cloudinit | 0.5 | Pequeño |
| 3.4 | VmService: snapshots (CRUD) | 0.5 | Mediano |
| 3.5 | LxcService: snapshots (CRUD) | 2.1 | Mediano |
| 3.6 | VmService: rollback snapshot | 0.5 | Mediano |
| 3.7 | LxcService: rollback snapshot | 0.5 | Mediano |
| 3.8 | Tools MCP de cloud-init + snapshots | 3.2-3.7 | Pequeño |
| 3.9 | Tests de Fase 3 | 3.1-3.8 | Mediano |

### Output

- Cloud-init funcional para VMs.
- Snapshots y rollback para VM y LXC.

---

## 6. Fase 4: Dominios de Soporte

**Objetivo**: Implementar cluster, nodes, storage y tasks.

### Tareas

| # | Tarea | Dependencias | Esfuerzo |
|---|---|---|---|
| 4.1 | Modelos de soporte | 0.3 | Pequeño |
| 4.2 | ClusterService | 0.5 | Mediano |
| 4.3 | NodesService | 0.5 | Pequeño |
| 4.4 | StorageService | 0.5 | Mediano |
| 4.5 | TasksService | 0.5 | Pequeño |
| 4.6 | Resources MCP (cluster://, node://, etc.) | 4.2-4.5 | Mediano |
| 4.7 | Prompts MCP | — | Pequeño |
| 4.8 | Tests de Fase 4 | 4.1-4.7 | Mediano |

### Output

- Resources MCP para datos contextuales.
- Cluster health, storage content, tasks.

---

## 7. Fase 5: Workflows

**Objetivo**: Implementar los workflows de automatización multi-paso.

### Tareas

| # | Tarea | Dependencias | Esfuerzo |
|---|---|---|---|
| 5.1 | WorkflowResult + StepResult | — | Pequeño |
| 5.2 | Full VM provisioning | 1.x, 4.x | Grande |
| 5.3 | Safe VM shutdown | 1.x | Mediano |
| 5.4 | VM migration plan | 1.x, 4.x | Mediano |
| 5.5 | Full container provisioning | 2.x, 4.x | Grande |
| 5.6 | Container template prep | 2.x | Mediano |
| 5.7 | Cluster readiness check | 4.x | Pequeño |
| 5.8 | Tests de Fase 5 | 5.1-5.7 | Grande |

### Output

- Workflows de provisioning completos.
- Rollback automático en fallos.

---

## 8. Fase 6: Features Avanzados y Hardening de Seguridad

**Objetivo**: Implementar migración, backup, templates y hardening de seguridad (IP CIDR whitelisting, enmascaramiento recursivo y dominio FastMCP de seguridad).

### Tareas

| # | Tarea | Dependencias | Esfuerzo | Estado |
|---|---|---|---|---|
| 6.1 | VmService: migrate | 1.x | Mediano | Completado |
| 6.2 | LxcService: migrate | 2.x | Mediano (futuro) | Pendiente |
| 6.3 | Full offsite backup workflow | 5.x | Mediano | Completado |
| 6.4 | VmService: VNC/console | 1.x | Pequeño | Completado |
| 6.5 | Security Policy Engine & CIDR Whitelist | 0.8, 0.9 | Mediano | Completado |
| 6.6 | Recursive Payload Data Scrubbing & FastMCP Security Domain | 6.5 | Mediano | Completado |


---

## 9. Fase 7: Polaco y Documentación

**Objetivo**: Finalizar y pulir el proyecto.

### Tareas

| # | Tarea | Dependencias | Esfuerzo | Estado |
|---|---|---|---|---|
| 7.1 | Documentación técnica completa | Todas | Mediano | **Completado** |
| 7.2 | Ejemplos de uso (Claude Desktop, Cursor, Gemini CLI) | Todas | Pequeño | **Completado** |
| 7.3 | Performance audit & optimizaciones | Todas | Mediano | **Completado** |
| 7.4 | Security audit & saneamiento | Todas | Mediano | **Completado** |
| 7.5 | README.md final | — | Pequeño | **Completado** |
| 7.6 | Release v1.0.0 | Todas | Pequeño | **Completado** |

---

## 10. Estimación y Dependencias

### Diagrama de Dependencias

```
F0 ─┬→ F1 ─┬→ F3 ─┬→ F5 ─┬→ F6 ─┬→ F7
    │       │       │       │       │
    │       └──→ F4 ┘       │       │
    │                       │       │
    └──→ F2 ─┬→ F3 ────────┘       │
             │                       │
             └→ F4 ─→ F5 ───────────┘
```

### Estimación de Esfuerzo

| Fase | Pequeño | Mediano | Grande | Total Estimado |
|---|---|---|---|---|
| F0 | 7 | 3 | 0 | 10 tareas |
| F1 | 4 | 6 | 1 | 11 tareas |
| F2 | 4 | 5 | 1 | 10 tareas |
| F3 | 1 | 6 | 0 | 7 tareas |
| F4 | 3 | 4 | 0 | 7 tareas |
| F5 | 1 | 3 | 3 | 7 tareas |
| F6 | 2 | 4 | 0 | 6 tareas |
| F7 | 4 | 2 | 0 | 6 tareas |

**Total: ~64 tareas**

---

## 11. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`02-proxmox-client.md`](02-proxmox-client.md) | Diseño del client |
| [`04-vm-domain.md`](04-vm-domain.md) | VM domain: Fase 1 + 3 |
| [`05-lxc-domain.md`](05-lxc-domain.md) | LXC domain: Fase 2 + 3 |
| [`09-workflows.md`](09-workflows.md) | Workflows: Fase 5 + 6 |
