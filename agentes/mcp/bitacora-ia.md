# E7 · Bitácora de interacciones con la IA (Lab 11)

Registre **5 o más interacciones reales** con su asistente, incluyendo **al menos una sugerencia de código que tuvieron que corregir**.
Anote lo que de verdad pasó; no reconstruya después.

| # | Actividad / fase | Propuesta o comportamiento de la IA | Verificación y evidencia | Decisión del equipo |
|---|---|---|---|---|
| 1 | E1 catálogo | ____ | ____ | ____ |
| 2 | E2 servidor | ____ | ____ | ____ |
| 3 | E3 pruebas | ____ | ____ | ____ |
| 4 | E5 host | ____ | ____ | ____ |
| 5 | E7 auditoría | ____ | ____ | ____ |

## Puntos donde conviene desconfiar de una sugerencia de IA (ideas para verificar, no registros)

- **Nombres del SDK**: los libros describen MCP 2025 (`initialize`, `FastMCP`); el SDK v2 usa otros nombres. Verifique imports contra el archivo de recursos.
- **`print()` en un servidor stdio** corrompe el canal JSON-RPC: la depuración va a `stderr`.
- **Herramientas de escritura "convenientes"** (editar, borrar, cancelar): contradicen el mínimo privilegio de la práctica.
- **Descripciones largas** de herramientas: encarecen cada llamada al modelo; mida con `auditar.py --tokens`.
- **Lógica de negocio copiada dentro del servidor** en lugar de llamar a `src/`: duplica reglas y rompe la modificabilidad (QA-01).
