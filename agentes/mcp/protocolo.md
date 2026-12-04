# E6 · Análisis del protocolo y del costo de contexto

## 1. Generar la traza, el diagrama y las métricas

```bash
# 1) ejecute la consulta de E4 con el servidor detrás de cliente/espia.py  -> trazas/mcp_trafico.jsonl
python agentes/mcp/cliente/traza_mcp.py            # -> trazas/secuencia.mmd + trazas/metricas.json
mmdc -i agentes/mcp/trazas/secuencia.mmd -o agentes/mcp/trazas/secuencia.png    # mermaid-cli
```

Diagrama de secuencia generado: `![secuencia](trazas/secuencia.png)`

## 2. Lectura de la traza (completar con `metricas.json`)

| Pregunta | Respuesta según la traza |
|---|---|
| ¿Cuántos mensajes JSON-RPC y cuántos bytes? | ____ |
| ¿Dónde se va el tiempo? (latencia por método) | ____ (esperado: el arranque del servidor domina; cada llamada posterior, pocos ms por stdio) |
| ¿Cuánto contexto cuesta el catálogo? | ____ tokens (~caracteres/4 de la respuesta `tools/list`) en **cada** llamada al modelo |
| ¿Hubo errores? ¿Cuáles? | ____ (de negocio `isError` vs error de protocolo JSON-RPC) |
| ¿El cliente envió `initialize` o `server/discover`? | ____ (protocolo 2026-07-28: sin sesión; versión en `_meta` de cada petición) |

## 3. Optimización del catálogo con efecto medido

La versión entregada **repite información entre el docstring y la descripción de cada parámetro** (el esquema ya lleva las descripciones de
parámetros, y el docstring las vuelve a escribir). Es el candidato natural. Opciones:

1. Dejar en el docstring solo *qué hace y qué devuelve*; los formatos y valores válidos solo en `Field(description=...)`.
2. Acortar las descripciones de parámetros a lo imprescindible (formato y valores válidos).
3. Fusionar herramientas redundantes (p. ej. evaluar si `rutas_del_dia` justifica existir aparte de `buscar_solicitudes(ASIGNADA)`).

Medición (mismo criterio antes y después):

```bash
python agentes/mcp/cliente/auditar.py --tokens      # costo por herramienta (~caracteres/4)
```

| Versión | Tokens del catálogo | Cambio |
|---|---|---|
| v1 (entregada) | ____ | — |
| v2 (optimizada) | ____ | ____ % |

**¿Siguió el agente eligiendo bien las herramientas?** Repita la consulta de E4 con la v2 y compare las herramientas elegidas: ____
(no dé por buena una reducción si las pruebas de contrato o la elección de herramientas empeoran).
