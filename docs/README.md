# Documentación de proxmox-mcp

> Índice completo de la documentación del proyecto.

---

## Visión General

`proxmox-mcp` es un servidor MCP (Model Context Protocol) construido con FastMCP que permite administrar completamente un homelab Proxmox VE mediante lenguaje natural. No es un wrapper de la API REST, sino un agente de automatización de alto nivel organizado por dominios de negocio.

## Stack Tecnológico

| Tecnología | Propósito |
|---|---|
| Python 3.12+ | Runtime |
| FastMCP | Framework MCP |
| httpx | Cliente HTTP async |
| Pydantic v2 | Validación y modelos |
| uv | Package manager |
| Ruff | Linting |
| MyPy | Type checking (strict) |
| pytest + respx | Testing |
| Loguru | Logging estructurado |
| python-dotenv + pydantic-settings | Configuración |

## Documentos

| # | Documento | Descripción |
|---|---|---|
| 01 | [`01-architecture.md`](01-architecture.md) | Arquitectura general del proyecto: capas, principios, flujo de datos |
| 02 | [`02-proxmox-client.md`](02-proxmox-client.md) | Diseño del ProxmoxClient: autenticación, retries, manejo de errores |
| 03 | [`03-models.md`](03-models.md) | Catálogo completo de modelos Pydantic por dominio |
| 04 | [`04-vm-domain.md`](04-vm-domain.md) | Dominio VM (QEMU): service, tools, lifecycle, hardware, snapshots |
| 05 | [`05-lxc-domain.md`](05-lxc-domain.md) | Dominio LXC: service, tools, mount points, features, snapshots |
| 06 | [`06-support-domains.md`](06-support-domains.md) | Dominios de soporte: Cluster, Nodes, Storage, Tasks |
| 07 | [`07-security-audit.md`](07-security-audit.md) | Sistema de permisos, confirmación destructiva, auditoría |
| 08 | [`08-mcp-components.md`](08-mcp-components.md) | Catálogo completo de Tools, Resources y Prompts |
| 09 | [`09-workflows.md`](09-workflows.md) | Workflows de automatización: deploy, template, clone |
| 10 | [`10-testing.md`](10-testing.md) | Estrategia de testing: mocks, unitarias, integración |
| 11 | [`11-roadmap.md`](11-roadmap.md) | Roadmap de implementación por fases |
| 12 | [`12-conventions.md`](12-conventions.md) | Convenciones de código y estilo |

## Estructura del Proyecto

```
proxmox-mcp/
├── AGENTS.md                  # Guía principal para agentes de IA
├── docs/                      # Esta carpeta
│   ├── README.md              # Este archivo
│   └── *.md                   # Documentación del proyecto
├── src/proxmox_mcp/           # Código fuente
│   ├── main.py                # Entry point
│   ├── config.py              # Configuración
│   ├── infrastructure/        # ProxmoxClient, auth, audit
│   ├── models/                # Modelos Pydantic
│   ├── services/              # Lógica de negocio
│   ├── domains/               # Tools/Resources/Prompts por dominio
│   ├── workflows/             # Automatizaciones complejas
│   └── utils/                 # Utilidades
├── tests/                     # Tests
├── pyproject.toml
├── ruff.toml
└── mypy.ini
```

## Cómo usar esta documentación

1. **Primera vez**: Leer [`AGENTS.md`](../AGENTS.md) para contexto general, luego `01-architecture.md` para entender el diseño.
2. **Antes de implementar**: Leer el documento del dominio afectado y `12-conventions.md`.
3. **Durante implementación**: Consultar `03-models.md` para modelos existentes y `07-security-audit.md` para reglas de seguridad.
4. **Antes de hacer commit**: Verificar con `10-testing.md` qué tests deben existir.
5. **Referencia**: Usar `08-mcp-components.md` como catálogo de lo que ya está registrado.

## Principios Fundamentales

1. **Domain-Driven sobre REST-driven**: El proyecto se organiza por dominios de negocio, no por endpoints de la API.
2. **Tools como orquestadoras**: Las Tools MCP llaman a Services, nunca directamente al cliente HTTP.
3. **Seguridad por defecto**: Toda operación destructiva requiere confirmación explícita y registro de auditoría.
4. **Una sola fuente de verdad**: Cada concepto se documenta en un único lugar y se referencia desde los demás.
