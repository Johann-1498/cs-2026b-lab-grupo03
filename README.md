## Servidor MCP (Lab 11)

**Laboratorio 11 – Protocolos y conectividad de contexto (MCP)** · Construcción de Software · EPIS-UNSA · 2026-B · Grupo 03 · Caso EcoRecicla AQP.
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

### Entregables

| Entregable | Archivo | Contenido |
|---|---|---|
| E1 – Catálogo | [catalogo-mcp.md](agentes/mcp/diseno/catalogo-mcp.md) | Tabla de primitivas, descripciones previas y por qué la escritura no es irreversible |
| E2 – Servidor | [ecorecicla_mcp.py](agentes/mcp/servidor_mcp/ecorecicla_mcp.py) · [nucleo.py](agentes/mcp/servidor_mcp/nucleo.py) | Servidor con una sola escritura, salida estructurada y errores que explican cómo corregir |
| E3 – Pruebas e Inspector | [pruebas/](agentes/mcp/pruebas/) · [inspector.md](agentes/mcp/pruebas/inspector.md) | Pruebas de contrato sin LLM ni red y 3 capturas comentadas |
| E4 – Agente vía MCP | [herramientas_mcp.py](agentes/mcp/agente/herramientas_mcp.py) · [trayectorias/](agentes/mcp/trayectorias/) | Adaptador para el agente del Lab 10 y trayectoria con aprobación humana |
| E5 – Host real | [uso-en-host.md](agentes/mcp/uso-en-host.md) | 5 consultas y una aprobación de escritura |
| E6 – Protocolo | [protocolo.md](agentes/mcp/protocolo.md) · [trazas/](agentes/mcp/trazas/) | Diagrama de secuencia generado, métricas y optimización medida |
| E7 – Seguridad y bitácora | [seguridad.md](agentes/mcp/seguridad.md) · [bitacora-ia.md](agentes/mcp/bitacora-ia.md) | Auditoría, reglas R6 y R7 nuevas, lista de verificación |
| E8 – ADR y entrega | [ADR-011](docs/architecture/adr/011-servidor-mcp.md) · esta sección | Decisión, README y etiqueta `v1.1-mcp` |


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

### Decisión nueva

[ADR-011](docs/architecture/adr/011-servidor-mcp.md): exponer el sistema por MCP con transporte stdio, una sola herramienta de escritura que solo crea,
y auditoría del catálogo antes de conectar servidores de terceros. Alternativas descartadas: API REST directa y function calling dentro del agente.

### Reflexión sobre el uso de la IA en el Lab 11 (5-8 líneas)

La IA nos ayudó a diseñar y escribir el servidor MCP de EcoRecicla AQP: propuso el catálogo (con 3 herramientas de lectura, 1 de escritura, 3 recursos y 2 prompts), separó la lógica en un núcleo que llama a los servicios reales de src/ y generó las pruebas de contrato, el auditor y el espía de tráfico. 
Sin embargo, la IA no pudo ejecutar el servidor con el SDK oficial de MCP, así que verificamos nosotros que funcionara: explorar.py descubrió el catálogo correctamente, las pruebas de pytest pasaron, y MCP Inspector mostró la llamada correcta y el error con isError: true. 
Durante la revisión se detectó que el ADR-011 afirmaba que el servidor solo importaba services.py, cuando el núcleo también importa clases de dominio para armar datos de demostración; se corrigió para que el documento no dijera algo falso. 
También nos cuidamos de no tratar como medición real los números que la IA obtuvo con un SDK simulado: el costo de contexto lo medimos con el SDK verdadero. 
La decisión de exponer una sola herramienta de escritura, que solo crea archivos nuevos, se tomó por el equipo por el principio de mínimo privilegio, no la IA. 
Como conclusión, aprendimos que la IA acelera el trabajo, pero que cada afirmación sobre el comportamiento real debe comprobarse ejecutándola uno mismo.

### Lab 13 — Evaluación y seguridad del asistente

La respuesta del caso A6 se volvió a grabar al cambiar el prompt público: el banco reproduce decisiones registradas, no consulta un modelo en ejecución.

La fase P8 añadió un banco ciego de 17 ítems con respuestas reales de las versiones v1 y v2 más tres sondas de invención. El juez respondió al prompt sin acceso a `claves_origen.json` y castigó las cifras inventadas (I06 e I15 con 1) y las confirmaciones incompletas (I07 e I14 con 3). La concordancia con los otros dos conjuntos de calificaciones dio kappa cuadrática de 0.87 y 0.91, y 0.93 al excluir el mayor desacuerdo; el detalle queda en `evaluacion/evals/juez/acta_calificacion.md` y la captura del chat en `evaluacion/capturas/06-juez-modelo.png`.