## Servidor MCP (Lab 11)

**Laboratorio 11 – Protocolos y conectividad de contexto (MCP)** · Grupo 03 · Caso EcoRecicla AQP.
El proyecto se publica **una sola vez** como servidor MCP (`agentes/mcp/servidor_mcp/ecorecicla_mcp.py`, SDK oficial `mcp>=2`,
protocolo 2026-07-28, transporte stdio) y lo consumen VS Code/Copilot, Claude Code, Gemini CLI y el agente del Lab 10.
Decisión: [ADR-011](docs/architecture/adr/011-servidor-mcp.md).

### Catálogo

| Capacidad | Primitiva | ¿Escribe? |
|---|---|---|
| `puntos_usuario(vecino)` | Herramienta | No |
| `rutas_del_dia(reciclador, fecha)` | Herramienta | No |
| `buscar_solicitudes(estado, distrito?)` | Herramienta | No |
| `registrar_solicitud(...)` | Herramienta | Solo crea (`bandeja/SOL-NN.json`) |
| `ecorecicla://solicitudes/estados`, `ecorecicla://puntos/tabla`, `ecorecicla://adr/{numero}` | Recurso | No |
| `reporte_distrital`, `revisar_cambio` | Prompt | No |

Detalle y justificación: [catalogo-mcp.md](agentes/mcp/diseno/catalogo-mcp.md).

### Cómo conectarlo a un host

```bash
pip install -r agentes/mcp/requirements-mcp.txt
python agentes/mcp/cliente/explorar.py                       # el servidor como lo ve un host
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/ecorecicla_mcp.py
```

- **VS Code + Copilot (modo agente)**: `.vscode/mcp.json` (incluido).
- **Claude Code**: `.mcp.json` (incluido) o `claude mcp add ecorecicla -- python agentes/mcp/servidor_mcp/ecorecicla_mcp.py`.
- **Gemini CLI**: entrada `mcpServers.ecorecicla` en `.gemini/settings.json` con el mismo `command` y `args`.

La herramienta de escritura pide aprobación humana. Evidencias: [uso-en-host.md](agentes/mcp/uso-en-host.md).

### Pruebas, protocolo y seguridad

```bash
python -m pytest -q agentes/mcp/pruebas      # contrato sin LLM ni red
python agentes/mcp/cliente/auditar.py        # auditoría del catálogo (reglas R1–R7)
python agentes/mcp/cliente/traza_mcp.py      # diagrama de secuencia + métricas desde el tráfico real
```

### Diagrama de secuencia (generado desde el tráfico JSON-RPC real)

`![secuencia](agentes/mcp/trazas/secuencia.png)` ← reemplazar con el diagrama generado en E6 ([protocolo.md](agentes/mcp/protocolo.md)).
