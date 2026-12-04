# E5 · Servidor conectado a un host real

Host usado: ____ (VS Code + GitHub Copilot en modo agente · Claude Code · Gemini CLI)
Configuración: `.vscode/mcp.json` (VS Code) · `.mcp.json` o `claude mcp add ecorecicla -- python agentes/mcp/servidor_mcp/ecorecicla_mcp.py` (Claude Code) ·
`mcpServers.ecorecicla` en `.gemini/settings.json` (Gemini CLI). Verifique la documentación vigente de cada host.

Antes de conectar: `pip install "mcp>=2"` en el mismo Python que usa el host (`command: python`).

## 5 consultas (al menos 1 con prompt del servidor y 1 que invoque la escritura)

| # | Consulta en lenguaje natural (sugerida) | Herramientas / primitivas que eligió el host | ¿Pidió permiso? | ¿Resultado correcto? |
|---|---|---|---|---|
| 1 | "¿Cuántos puntos tiene Ana Quispe?" | ____ (esperado: `puntos_usuario`) | ____ | ____ (saldo 50) |
| 2 | "¿Qué paradas tiene hoy el reciclador Mario Pari?" | ____ (esperado: `rutas_del_dia`) | ____ | ____ (2 paradas, 10:00 y 14:00) |
| 3 | "Muéstrame las solicitudes pendientes en Cerro Colorado" | ____ (esperado: `buscar_solicitudes`) | ____ | ____ (1 solicitud) |
| 4 | Usar el prompt `/reporte_distrital` con distrito `Cayma` | ____ (prompt + herramientas) | ____ | ____ |
| 5 | "Registra un recojo de 4 kg de vidrio para Carlos Flores en Cayma, Calle Nueva 123, de 08:00 a 09:00" | ____ (esperado: `registrar_solicitud`) | **Debe pedirlo** | ____ (archivo en `bandeja/`) |

Captura de la aprobación de escritura: `![aprobacion](img/host-aprobacion.png)`

Observaciones (qué herramienta eligió mal, qué descripción mejorar): ____
