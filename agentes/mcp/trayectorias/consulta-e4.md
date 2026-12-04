# E4 · Consulta de negocio resuelta por el agente del Lab 10 vía MCP

**Consulta (2+ herramientas y una escritura):**
"Prepara el seguimiento de Ana Quispe: dime su saldo de puntos, revisa las paradas de Mario Pari y registra una nueva solicitud de recojo
de 4 kg de vidrio para ella en Cayma, Calle Mercaderes 45, de 14:00 a 15:00."

**Trayectoria esperada:** `leer_recurso(ecorecicla://puntos/tabla)` → `puntos_usuario` → `rutas_del_dia` (si el agente escribe la fecha como
`30/11/2026`, el servidor responde `isError` con el formato válido y el agente se corrige: **error documentado**) → `registrar_solicitud`
(**aprobación humana**) → respuesta final.

## Cómo ejecutarlo

1. Copie `agente/herramientas_mcp.py` a la carpeta del agente del Lab 10 (usa la misma interfaz `catalogo()` + una función por herramienta).
2. Conecte el cliente MCP **a través del espía** para que quede el tráfico: el comando del servidor pasa a ser
   `python agentes/mcp/cliente/espia.py -- python agentes/mcp/servidor_mcp/ecorecicla_mcp.py`
   (el cliente stdio del SDK es el mismo que usa `cliente/explorar.py` del archivo de recursos).
3. En la política del Lab 10 agregue: `requiere_aprobacion = herramientas.requieren_aprobacion(nombre)` y reutilice
   `solicitar_aprobacion_humana(args)` (el mismo guardia de `editar_archivo`).
4. Ejecute con `ModeloInteractivo` y guarde aquí las decisiones (`trayectoria.jsonl`) y la tabla Paso | Pensamiento | Acción | Observación.

| Paso | Pensamiento | Acción vía MCP | Observación real |
|---|---|---|---|
| 1 | ____ | ____ | ____ |

Los archivos del Lab 10 (`agente/contrato.py`, `agente/politica.py`, `ModeloInteractivo`) **no estaban en el zip entregado**: el cableado del paso 3 debe hacerse sobre su repositorio real.
