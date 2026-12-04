# E3 · Evidencias de MCP Inspector

```bash
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/ecorecicla_mcp.py
```

Verifique tres cosas: (1) que cada descripción se entienda sin leer el código, (2) que un argumento inválido devuelva un error útil,
(3) que el recurso plantilla `ecorecicla://adr/{numero}` acepte `001` y rechace `../../secretos`.

## Captura 1 · Catálogo (pestaña Tools → List Tools)
El Inspector se conectó por STDIO y listó 4 herramientas: puntos_usuario, rutas_del_dia, buscar_solicitudes y registrar_solicitud. Cada una tiene una descripción que se entiende sin leer el código (qué hace, formato de los parámetros y qué devuelve). 
registrar_solicitud es la única de escritura: aparece con readOnlyHint: false y destructiveHint: false, y las otras tres con readOnlyHint: true. 
Todos los campos de texto muestran un límite de longitud (maxLength), y peso_kg tiene rango (mayor que 0, máximo 500). Esto cumple el mínimo privilegio: solo se puede crear, nunca borrar ni modificar.

## Captura 2 · Llamada correcta
Se ejecutó puntos_usuario con vecino = "Ana Quispe". 
El resultado fue isError: false y un structuredContent con vecino: "Ana Quispe Mamani", saldo: 50 y solicitudes_acreditadas: 
El saldo coincide con el cálculo del dominio (3.2 kg de plástico × 12 + 2.0 kg de papel × 6 = 50.4, que se trunca a 50 con la regla de Cayma). 
La salida es tipada, así que un host puede validarla sin interpretar texto.

## Captura 3 · Llamada con error
Se ejecutó buscar_solicitudes con estado = "ENVIADO", un valor que no existe. 
El servidor respondió isError: true con el mensaje "Estado desconocido 'ENVIADO'. Valores válidos: PENDIENTE, ASIGNADA, RECOGIDA, PESADA, PUNTOS_ACREDITADOS, CANCELADA". 
Es un error de negocio, no un error de protocolo JSON-RPC: el modelo puede leer el mensaje y reintentar con un valor correcto en el siguiente paso.

## Verificación del recurso plantilla
Se probó ecorecicla://adr/{numero}: con 001 devolvió el texto del ADR-001; con abc respondió con un error claro. 
Esto porque la plantilla solo acepta números de 3 dígitos y verifica que el archivo quede dentro de docs/architecture/adr/, para evitar path traversal.
