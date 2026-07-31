# Documentación de proxmox-mcp

> Índice completo de la documentación técnica del proyecto proxmox-mcp (Versión 1.0.0).

---

## Visión General

`proxmox-mcp` es un servidor MCP (Model Context Protocol) de grado de producción construido con FastMCP que permite administrar completamente un homelab o cluster Proxmox VE mediante lenguaje natural. No es un simple wrapper de la API REST, sino un sistema de orquestación semántica de alto nivel organizado por dominios de negocio.

## Estado del Proyecto

- **Versión**: `1.0.0`
- **Fases Completadas**: F0 a F7 (100% de la hoja de ruta implementado y verificado).
- **Cobertura de Calidad**: Cobertura completa de tests unitarios e integración (`pytest`), análisis estático sin advertencias (`ruff check`), y tipado estricto sin errores (`mypy`).

## Stack Tecnológico

| Tecnología | Propósito |
|---|---|
| Python 3.12+ | Runtime |
| FastMCP | Framework MCP (Tools, Resources, Prompts) |
| httpx | Cliente HTTP asíncrono |
| Pydantic v2 | Validación y modelos fuertemente tipados |
| uv | Gestor de paquetes y entornos de alto rendimiento |
| Ruff | Linter y formateador de código |
| MyPy | Type checking estricto (`strict = true`) |
| pytest + respx | Framework de testing y mocks HTTP |
| Loguru | Logging estructurado |
| python-dotenv + pydantic-settings | Configuración declarativa por entorno |

---

## Índice de Documentos

| # | Documento | Descripción | Estado |
|---|---|---|---|
| 01 | [`01-architecture.md`](01-architecture.md) | Arquitectura general del proyecto: capas, principios, flujo de datos | Completado |
| 02 | [`02-proxmox-client.md`](02-proxmox-client.md) | Diseño del ProxmoxClient: autenticación, retries, manejo de errores | Completado |
| 03 | [`03-models.md`](03-models.md) | Catálogo completo de modelos Pydantic por dominio | Completado |
| 04 | [`04-vm-domain.md`](04-vm-domain.md) | Dominio VM (QEMU): service, tools, lifecycle, hardware, snapshots | Completado |
| 05 | [`05-lxc-domain.md`](05-lxc-domain.md) | Dominio LXC: service, tools, mount points, features, snapshots | Completado |
| 06 | [`06-support-domains.md`](06-support-domains.md) | Dominios de soporte: Cluster, Nodes, Storage, Tasks | Completado |
| 07 | [`07-security-audit.md`](07-security-audit.md) | Sistema de permisos, confirmación destructiva, IP CIDR, auditoría | Completado |
| 08 | [`08-mcp-components.md`](08-mcp-components.md) | Catálogo sincronizado de 72 Tools, 18 Resources y 14 Prompts | Completado |
| 09 | [`09-workflows.md`](09-workflows.md) | Workflows de automatización: provisioning, bulk, backup, cluster check | Completado |
| 10 | [`10-testing.md`](10-testing.md) | Estrategia de testing: mocks, unitarias, integración | Completado |
| 11 | [`11-roadmap.md`](11-roadmap.md) | Roadmap de implementación (Fases 0 a 7 completadas) | Completado |
| 12 | [`12-conventions.md`](12-conventions.md) | Convenciones de código y estilo | Completado |

---

## Estructura del Proyecto

```
proxmox-mcp/
├── AGENTS.md                  # Guía principal para agentes de IA
├── README.md                  # Manual general y catálogo de integración MCP
├── docs/                      # Documentación técnica detallada
│   ├── README.md              # Este archivo
│   └── *.md                   # Guías de arquitectura, seguridad y dominios
├── src/proxmox_mcp/           # Código fuente del servidor
│   ├── main.py                # Entry point y registro FastMCP
│   ├── config.py              # Gestión de configuración por entorno
│   ├── infrastructure/        # ProxmoxClient, auth, auditoría, middleware, seguridad
│   ├── models/                # Modelos Pydantic v2
│   ├── services/              # Lógica de negocio por dominio
│   ├── domains/               # Modulos FastMCP (Tools/Resources/Prompts)
│   ├── workflows/             # Automatizaciones complejas multi-paso
│   └── utils/                 # Utilidades de formateo y validación
├── tests/                     # Suite de pruebas automatizadas
│   ├── unit/                  # Tests unitarios de servicios e infraestructura
│   ├── integration/           # Tests de integración de tools y workflows
│   └── mocks/                 # Fixtures y respuestas mockeadas de Proxmox API
├── pyproject.toml             # Manifiesto de paquete (v1.0.0)
├── ruff.toml                  # Reglas de linting
└── mypy.ini                   # Configuración de tipado estricto
```

---

## Guía de Lectura

1. **Primera vez**: Leer [`AGENTS.md`](../AGENTS.md) para contexto operacional de agentes y [`README.md`](../README.md) para instalación rápida.
2. **Arquitectura**: Consultar `01-architecture.md` para entender el flujo de capas y dependencias.
3. **Seguridad**: Revisar `07-security-audit.md` para ver las políticas RBAC, lista blanca CIDR y saneamiento de datos.
4. **Catálogo de Componentes**: Usar `08-mcp-components.md` como referencia autoritativa de firmas de Tools, Resources y Prompts.
5. **Verificación**: Ejecutar los comandos indicados en `10-testing.md` para validar el entorno local.

---

## Principios Fundamentales

1. **Domain-Driven sobre REST-driven**: El servidor está estructurado en función de las intenciones de automatización del usuario y dominios de negocio.
2. **Orquestación mediante Services**: Las Tools MCP delegan toda la lógica a los servicios de dominio, garantizando desacoplamiento y reusabilidad.
3. **Seguridad Defensiva por Diseño**: Confirmación obligatoria para operaciones destructivas, saneamiento de secretos y auditoría JSON estructurada.
4. **Calidad de Código Inflexible**: Cobertura de tipado al 100% y cero advertencias de linters en release 1.0.0.
