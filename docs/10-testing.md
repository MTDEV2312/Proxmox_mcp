# 10 — Estrategia de Testing

> **Propósito**: Documentar la estrategia, herramientas y convenciones para testing del proyecto Proxmox MCP Server.

---

## Índice

1. [Visión General](#1-visión-general)
2. [Herramientas](#2-herramientas)
3. [Pirámide de Testing](#3-pirámide-de-testing)
4. [Tests Unitarios](#4-tests-unitarios)
5. [Tests de Integración](#5-tests-de-integración)
6. [Tests End-to-End](#6-tests-end-to-end)
7. [Mocks y Fixtures](#7-mocks-y-fixtures)
8. [Estructura de Tests](#8-estructura-de-tests)
9. [Ejecución y CI](#9-ejecución-y-ci)
10. [Documentos Relacionados](#10-documentos-relacionados)

---

## 1. Visión General

El proyecto adopta una estrategia de testing de tres capas: unitario, integración y end-to-end. El objetivo es:

1. **Cobertura alta** en la capa de lógica de negocio (Services).
2. **Validación de integración** para la comunicación con la API real.
3. **Verificación de contrato** para tools MCP.
4. **Sin mocking de ProxmoxClient** en tests de integración — usamos `respx` para mockear HTTP.

### Principios

- **Todo Service debe tener tests unitarios** con mocks de ProxmoxClient.
- **Toda Tool debe tener tests de integración** con respx.
- **No usar fixtures de red** en tests unitarios.
- **Los tests deben ser deterministas** — no depender del entorno.
- **Named mocks** para escenarios repetibles.

---

## 2. Herramientas

| Herramienta | Uso |
|---|---|
| **pytest** | Framework de testing |
| **pytest-asyncio** | Soporte para tests asíncronos |
| **respx** | Mock HTTP para httpx |
| **pytest-cov** | Cobertura de código |
| **pytest-xdist** | Ejecución paralela (opcional) |
| **freezegun / time-machine** | Congelar tiempo en tests |
| **pytest-mock** | Mocking general (autospec) |

### Configuración

En `pyproject.toml`:

```toml
[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
pythonpath = ["src"]
asyncio_mode = "auto"
markers = [
    "unit: Tests unitarios sin red",
    "integration: Tests de integración con respx",
    "e2e: Tests end-to-end contra Proxmox real",
    "slow: Tests que toman más de 5 segundos",
]
```

---

## 3. Pirámide de Testing

```
        ╱╲
       ╱ E2E ╲          ← Tests contra Proxmox real (opcionales)
      ╱────────╲
     ╱ Integra- ╲       ← Tests con respx (mock HTTP)
    ╱   ción     ╲
   ╱───────────────╲
  ╱   Unitarios     ╲    ← Tests de Services con mocks
 ╱───────────────────╲
╱  Static Analysis    ╲  ← MyPy, Ruff (pasan en CI)
╱───────────────────────╲
```

### Distribución Objetivo

| Capa | Cantidad | Velocidad | Cobertura |
|---|---|---|---|
| Static Analysis | — | Instantáneo | — |
| Unitarios | ~80% | Milisegundos | Services, modelos, validación |
| Integración | ~18% | Segundos | Tools, ProxmoxClient |
| E2E | ~2% | Minutos | Flujos completos (opcional) |

---

## 4. Tests Unitarios

### Ubicación

```
tests/unit/
├── services/
│   ├── test_vm_service.py
│   ├── test_lxc_service.py
│   ├── test_cluster_service.py
│   └── test_auth_manager.py
├── models/
│   ├── test_vm_models.py
│   ├── test_lxc_models.py
│   └── test_common_models.py
├── config/
│   └── test_config.py
└── utils/
    └── test_audit.py
```

### Qué Testear

- **Services**: Cada método público, con mock de ProxmoxClient.
- **Models**: Validación de campos, defaults, tipos, errores de validación.
- **Config**: Carga de configuración desde entorno.
- **AuthManager**: Login, refresh, token management.
- **AuditLogger**: Formato de entradas, persistencia.

### Patrón de Test para Services

```python
class TestVmService:
    """Test VmService with mocked ProxmoxClient."""

    async def test_get_status_success(self, vm_service, mock_vm_status):
        """Should return VmStatus when API responds 200."""
        mock_vm_status.return_value = {"status": "running", ...}
        
        result = await vm_service.get_status("pve1", 100)
        
        assert result.status == "running"

    async def test_get_status_vm_not_found(self, vm_service, mock_vm_status):
        """Should raise VmNotFoundError when 404."""
        mock_vm_status.side_effect = ProxmoxNotFoundError(...)
        
        with pytest.raises(VmNotFoundError):
            await vm_service.get_status("pve1", 999)
```

### Fábrica de Fakes

Para simplificar tests:

```python
class VmStatusFactory:
    """Factory para crear VmStatus de prueba."""

    @staticmethod
    def build(**overrides) -> dict:
        defaults = {
            "status": "running",
            "mem": 2048,
            "maxmem": 4096,
            "cpu": 0.15,
            "maxcpu": 4,
            "uptime": 3600,
            "name": "test-vm",
        }
        return {**defaults, **overrides}
```

---

## 5. Tests de Integración

### Ubicación

```
tests/integration/
├── client/
│   └── test_proxmox_client.py
├── tools/
│   ├── vm/
│   │   ├── test_vm_lifecycle.py
│   │   ├── test_vm_config.py
│   │   └── test_vm_snapshots.py
│   ├── lxc/
│   │   ├── test_lxc_lifecycle.py
│   │   └── test_lxc_config.py
│   ├── cluster/
│   │   └── test_cluster_tools.py
│   └── nodes/
│       └── test_nodes_tools.py
└── workflows/
    └── test_full_provision.py
```

### Qué Testear

- **Tools**: Cada tool MCP, mockeando HTTP con respx.
- **ProxmoxClient**: Cada método del client, verificando construcción de URLs, headers, manejo de errores.
- **Workflows**: Flujos completos con respx.

### Patrón de Test con respx

```python
class TestCreateVmTool:
    """Integration tests for create_vm tool."""

    async def test_create_vm_success(self, client, fastmoc_context):
        """Should create VM and return OperationResult success."""
        post_route = respx.post(
            "https://pve1:8006/api2/json/nodes/pve1/qemu"
        ).mock(
            return_value=Response(200, json={"data": "UPID:..."})
        )

        result = await fastmicro_context.call_tool(
            "creat_vm",
            {"node": "pve1", "vmid": 100, "name": "test-vm", "memory": 2048, "cores": 2}
        )

        assert result[0].text
        assert "100" in result[0].text
        assert post_route.called

    async def test_create_vm_duplicate(self, client, fastmicro_context):
        """Should raise ToolError when VM ID already exists."""
        respx.post(...).mock(
            return_value=Response(400, json={"errors": {"vmid": "already exists"}})
        )

        with pytest.raises(ToolError):
            await fastmicro_context.call_tool("create_vm", {...})
```

### Fixture de respx Router

```python
@pytest.fixture
def proxmox_routes():
    """RespX router for Proxmox API."""
    router = respx.Router()

    # Auth
    router.post("https://pve1:8006/api2/json/access/ticket").respond(
        200, json={"data": {"ticket": "PVE:ticket", "CSRFPreventionToken": "csrf"}}
    )

    # VM status
    router.get("https://pve1:8006/api2/json/nodes/pve1/qemu/100/status/current").respond(
        200, json={"data": {"status": "running", "mem": 2048, "maxmem": 4096}}
    )

    return router
```

---

## 6. Tests End-to-End

### Ubicación

```
tests/e2e/
├── conftest.py          # Conexión a Proxmox real
├── test_create_vm.py
└── test_workflows.py
```

### Cuándo Ejecutar

- **Solo en CI manual** o con `--run-e2e`.
- **Nunca en CI automático** por defecto.
- Requiere variables de entorno `PROXMOX_HOST`, `PROXMOX_TOKEN_NAME`, `PROXMOX_TOKEN_VALUE`.

### Marcador

```python
@pytest.mark.e2e
async def test_create_and_delete_vm(e2e_client):
    """E2E: Create VM, verify it's running, delete it."""
    ...
```

---

## 7. Mocks y Fixtures

### Fixtures Globales

En `tests/conftest.py`:

| Fixture | Propósito |
|---|---|
| `event_loop` | Loop asyncio para tests asíncronos |
| `proxmo_mock_client` | Mock del ProxmoClient |
| `vm_service` | VmService con mock del client |
| `lx_service` | LxcService con mock del client |
| `cluster_service` | ClusterService con mock del client |
| `fastmoc_context` | Contexto MCP para invocar tools |

### Subcarpeta de Mocks

```
tests/mocks/
├── __init__.py
├── proxmox_api.py     # Fixtures de respuestas HTTP
├── vm_data.py         # Datos de ejemplo para VM
├── lxc_data.py        # Datos de ejemplo para LXC
├── cluster_data.py    # Datos de ejemplo para cluster
└── errors.py          # Fixtures de errores HTTP
```

### Patrón: Datos Compartidos

```python
# tests/mocks/vm_data.py

VM_STATUS_RUNNING = {
    "status": "running",
    "mem": 2048000000,
    "maxmem": 4294967296,
    "cpu": 0.05,
    "maxcpu": 4,
    "uptime": 86400,
    "name": "test-vm",
    "vmid": 100,
    "node": "pve1",
    "net": {"net0": "virtio=..."},
}

VM_CONFIG_MINIMAL = {
    "vmid": 100,
    "name": "test-vm",
    "cores": 2,
    "memory": 2048,
    "boot": "order=scsi0",
}
```

---

## 8. Estructura de Tests

### Convenciones

| Regla | Ejemplo |
|---|---|
| Archivo: `test_<module>.py` | `test_vm_service.py` |
| Clase: `Test<Name>` | `TestVmService` |
| Método: `test_<scenario>` | `test_get_status_success` |
| Nombre descriptivo | `test_create_vm_duplicate_vmid_raises_error` |

### Estilo

- Usar `given/when/then` o `arrange/act/assert`.
- Un assertion principal por test.
- Usar parametrización de pytest para variantes.

```python
@pytest.mark.parametrize("status,expected", [
    ("running", VmPowerState.RUNNING),
    ("stopped", VmPowerState.STOPPED),
    ("paused", VmPowerState.PAUSED),
])
async def test_parse_vm_status(vm_service, status, expected):
    """Should parse Proxmox status string to VmPowerState."""
    assert vm_service._parse_status(status) == expected
```

---

## 9. Ejecución y CI

### Comandos

```bash
# Todos los tests (sin e2e)
uv run pytest

# Solo unitarios
uv run pytest -m unit

# Solo integración
uv run pytest -m integration

# Con cobertura
uv run pytest --cov=src/proxmox_mcp --cov-report=term-missing

# Tests rápidos (sin slow)
uv run pytest -m "not slow"

# Tests específicos
uv run pytest tests/unit/services/test_vm_service.py
```

### CI Pipeline (GitHub Actions)

```yaml
test:
  runs-on: ubuntu-latest
  steps:
    - uses: actions/checkout@v4
    - uses: astral-sh/setup-uv@v3
    - run: uv sync --group dev
    - run: ruff check src tests
    - run: mypy src
    - run: pytest --cov=src --cov-report=xml -m "not slow"
    - run: pytest --cov=src --cov-report=xml -m "slow"
```

---

## 10. Documentos Relacionados

| Documento | Descripción |
|---|---|
| [`01-architecture.md`](01-architecture.md) | Arquitectura general |
| [`02-proxmox-client.md`](02-proxmox-client.md) | Diseño del client y manejo de errores |
| [`12-conventions.md`](12-conventions.md) | Convenciones de desarrollo |
| [`04-vm-domain.md`](04-vm-domain.md) | Tools de VM testeadas |
| [`05-lxc-domain.md`](05-lxc-domain.md) | Tools de LXC testeadas |
