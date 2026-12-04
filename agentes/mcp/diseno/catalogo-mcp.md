# E1 · Catálogo MCP de EcoRecicla AQP (caso 10 de la Tabla 14)

Servidor `ecorecicla`. Se parte de la sugerencia del caso (`puntos_usuario`, `rutas_del_dia`, ★`registrar_solicitud`)
y del código real de `src/` (`ServicioPuntos`, `ServicioRutas`, `ServicioSolicitudes`). Se añade una consulta
de solo lectura (`buscar_solicitudes`) porque el reporte distrital la necesita.

## Tabla del catálogo

| Capacidad | Primitiva | ¿Escribe? | Justificación |
|---|---|---|---|
| Saldo de puntos de un vecino — `puntos_usuario` | Herramienta | No | Consulta con un parámetro que el modelo debe elegir (nombre); llama a `ServicioPuntos.consultar_saldo` |
| Ruta del día de un reciclador — `rutas_del_dia` | Herramienta | No | Cálculo con parámetros (reciclador, fecha); llama a `ServicioRutas.generar_ruta_del_dia` |
| Solicitudes por estado/distrito — `buscar_solicitudes` | Herramienta | No | Consulta filtrada; máximo 20 resultados para no saturar el contexto; sin datos del vecino |
| Registrar solicitud de recojo — `registrar_solicitud` | Herramienta | **Sí, solo crea** | Única escritura: crea una solicitud (dominio) y un archivo **nuevo** `bandeja/SOL-NN.json`; nunca edita ni borra |
| Estados de la solicitud — `ecorecicla://solicitudes/estados` | Recurso | No | Contexto estable; lo decide el host, no el modelo |
| Tabla de puntos — `ecorecicla://puntos/tabla` | Recurso | No | Contexto estable derivado de las reglas reales de puntos |
| ADR — `ecorecicla://adr/{numero}` | Recurso (plantilla) | No | Decisiones de arquitectura por número de 3 dígitos; rechaza rutas |
| Reporte distrital — `reporte_distrital(distrito)` | Prompt | No | Plantilla del Lab 09 que el usuario invoca |
| Revisar un cambio — `revisar_cambio(diff)` | Prompt | No | Plantilla de revisión contra ADR-001 y ADR-004 |

## Descripciones escritas ANTES de programar (qué hace · formato · valores válidos · qué devuelve)

- **puntos_usuario(vecino)**: saldo de puntos y solicitudes acreditadas de un vecino. `vecino`: nombre o apellido, mínimo 3 letras, máx. 80. Si coinciden varios pide más detalle. Devuelve `{vecino, saldo, solicitudes_acreditadas}`.
- **rutas_del_dia(reciclador, fecha)**: paradas ASIGNADAS ordenadas por franja. `reciclador`: nombre (≥3 letras). `fecha`: `AAAA-MM-DD`. Devuelve `{reciclador, fecha, paradas[]}`. (El dominio actual no filtra por fecha; se documenta.)
- **buscar_solicitudes(estado, distrito?)**: `estado` ∈ PENDIENTE, ASIGNADA, RECOGIDA, PESADA, PUNTOS_ACREDITADOS, CANCELADA; `distrito` opcional (parte del nombre). Máximo 20 resultados; sin datos personales.
- **registrar_solicitud(vecino, distrito, direccion, franja, material, peso_kg)**: `direccion` 5–120 caracteres en una línea; `franja` `HH:MM-HH:MM` con inicio < fin; `material` ∈ PLASTICO, PAPEL_CARTON, VIDRIO, METAL; `peso_kg` en (0, 500]. El distrito debe tener cobertura. Devuelve `{id, estado, reciclador, archivo}`.

## ¿Por qué la escritura no puede causar daño irreversible?

1. **Solo crea**: el archivo se abre con modo exclusivo (`"x"`); si existiera, falla y se prueba el siguiente número. Nunca sobrescribe ni borra.
2. **Nombre no controlado por el modelo**: `SOL-NN.json` lo genera el servidor; ningún texto del modelo llega a una ruta (sin *path traversal*).
3. **Es un borrador**: no acredita puntos ni notifica al vecino (el notificador del servidor es nulo); un humano procesa la bandeja.
4. **Entradas acotadas**: longitud, formato, enumeraciones y rango de peso validados; el distrito sin cobertura se rechaza sin crear nada.
5. **Aprobación humana** del host antes de ejecutarla y **anotaciones** explícitas (`destructiveHint=false`).
6. **Reversible**: borrar un archivo de `bandeja/` deshace el efecto.
