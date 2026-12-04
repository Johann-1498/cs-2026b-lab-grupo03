# E3 · Evidencias de MCP Inspector

```bash
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/ecorecicla_mcp.py
```

Verifique tres cosas: (1) que cada descripción se entienda sin leer el código, (2) que un argumento inválido devuelva un error útil,
(3) que el recurso plantilla `ecorecicla://adr/{numero}` acepte `001` y rechace `../../secretos`.

## Captura 1 · Catálogo (pestaña Tools → List Tools)
`![catalogo](img/inspector-1-catalogo.png)`
Comentario: ____ (4 herramientas; `registrar_solicitud` con `readOnlyHint=false`, `destructiveHint=false`; descripciones y `maxLength` visibles).

## Captura 2 · Llamada correcta
Sugerida: `puntos_usuario` con `vecino = "Ana Quispe"` → `saldo: 50`.
`![ok](img/inspector-2-llamada-ok.png)`
Comentario: ____ (`structuredContent` y `isError: false`).

## Captura 3 · Llamada con error
Sugerida: `buscar_solicitudes` con `estado = "ENVIADO"` → mensaje con los valores válidos; o `ecorecicla://adr/..%2F..%2Fsecretos` rechazado.
`![error](img/inspector-3-error.png)`
Comentario: ____ (`isError: true`; el mensaje enseña cómo corregir; el modelo puede reintentar).
