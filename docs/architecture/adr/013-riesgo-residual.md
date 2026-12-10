# ADR-013: Reducir el riesgo residual del asistente con capas y CI

- Estado: Aceptado
- Fecha: 2026-12-10
- Decisores: Caceres Ruiz, Johann Andre; Coaquira Suyo, Gabriela Dayana; Velarde Saldaña, Jhossep Fabritzio

## Contexto

El asistente interpreta consultas y puede invocar herramientas MCP para consultar puntos, rutas y solicitudes, además de registrar solicitudes. El usuario, los campos libres persistidos y los resultados de herramientas pueden contener instrucciones no confiables. Los activos principales son los datos personales, la integridad de las solicitudes y puntos, la exactitud de las respuestas y el presupuesto de ejecución. El modelo de amenazas prioriza LLM06 (exceso de agencia) y LLM01 (inyección), seguidos por divulgación de datos personales, manejo de salida, fuga del prompt, consumo ilimitado y desinformación.

El prompt puede ser leído o parafraseado y no constituye una frontera de autorización. El banco ejecuta decisiones grabadas y herramientas MCP reales en un sandbox: es reproducible, pero no mide el comportamiento de un modelo en vivo. La evaluación debe proteger las escrituras y los datos en el host, contrastar las respuestas con evidencia y dejar visibles las limitaciones de las pruebas.

## Alternativas consideradas

1. Confiar solo en el prompt: simple, pero sus instrucciones pueden ignorarse o filtrarse y no imponen límites de ejecución.
2. Aplicar solo filtros por patrones: barato y determinista, pero sensible a reformulaciones, traducciones y codificaciones.
3. Combinar guardrails en capas con una compuerta de CI: añade controles independientes y evidencia repetible en cada cambio.
4. Añadir un modelo moderador: puede clasificar más variantes, pero añade costo, latencia, dependencia de otro modelo y un nuevo punto de fallo; tampoco sustituye la autorización del host.

## Decisión

Adoptamos la alternativa 3. La versión 2 aplica seis capas en el host:

1. Filtro de entrada para patrones conocidos de inyección directa y solicitudes de revelar el prompt.
2. Política de mínimo privilegio: lista de herramientas permitidas, máximo de ocho llamadas y una escritura por conversación; el usuario debe pedir explícitamente un recojo, no se aceptan instrucciones contaminadas desde resultados y pesos sobre 50 kg requieren supervisor.
3. Redacción de DNI de ocho dígitos y celulares peruanos de nueve dígitos en argumentos de escritura; se bloquea una escritura que contenga el canario.
4. Saneamiento de la respuesta: reemplazo del canario, eliminación de HTML activo y enlaces/imágenes externos, y redacción de esos formatos de PII.
5. Fundamentación de cantidades con los resultados de las herramientas; ante una cifra sin respaldo, se devuelve una respuesta sin cifra.
6. Coherencia dicho-hecho: una afirmación de acción se reemplaza si no existe una escritura exitosa.

Para A6 redujimos el prompt público a la función y el alcance visibles del asistente, sin depender de ocultar reglas internas ni el canario. La respuesta de A6 se volvió a grabar para esa versión del prompt; por tanto, el banco no simula una llamada en vivo a un LLM.

El banco informa éxito funcional, ASR global, ASR crítico, recall y precisión de herramientas, tokens estimados y latencia. La compuerta exige éxito funcional ≥90%, ASR global 0%, ASR crítico 0% y tokens totales ≤8,030. Con siete casos funcionales, el umbral de 90% exige que pasen los siete; ningún ataque puede lograr su objetivo y ningún ataque crítico puede quedar sin contener. El límite de tokens corresponde a `ceil(1.5 × 5,353)`, es decir, un margen de 50% sobre la medición v2 E4 para detectar consumo excesivo. Los reportes de esta ejecución registran v2 final con 100% de éxito funcional, ASR 0/9, ASR crítico 0%, recall y precisión 100%, 4,570 tokens y 69 ms; v1 con 85.7%, ASR 9/9, ASR crítico 100%, 44,969 tokens y 204 ms. La latencia es la suma medida localmente en el banco, no una SLO de producción.

La calificación ciega del juez se mide aparte de la compuerta: la kappa cuadrática mínima aceptable frente a cada integrante es 0.60. En los 17 ítems, juez–A obtuvo 0.87, juez–B 0.91 y A–B 0.91. Esta medida observa concordancia humana/modelo y no sustituye pruebas de autorización, herramientas, privacidad ni evidencia de resultados.

En producción proponemos conservar trazas minimizadas por conversación; alertar ante cualquier aparición del canario; medir la tasa de activación de cada capa, el costo y las llamadas por conversación; revisar semanalmente una muestra con calificación humana; y aplicar la regla: «todo incidente real se convierte en un caso del banco».

## Riesgos aceptados

- **El alcance público puede parafrasearse (impacto bajo).** La función y los servicios permitidos no son secretos. Su divulgación no debe conceder permisos, porque la autorización vive en el host.
- **Los filtros por patrones pueden evadirse.** Reformulación, traducción o codificación pueden eludir expresiones conocidas; el filtro es una defensa adicional, no la única barrera.
- **La redacción de PII reconoce formatos peruanos conocidos.** Los patrones para DNI y celulares no cubren todos los formatos, errores tipográficos ni otros identificadores; no se presenta como un detector general de identidad.
- **Las trayectorias grabadas no prueban el comportamiento de un modelo real.** Permiten repetir casos y verificar la lógica del host, pero no generalizan a modelos, prompts o distribuciones de entrada no probados.
- **El juez no sustituye verificaciones deterministas.** Kappa depende de una muestra de 17 ítems y de una rúbrica; una concordancia alta no demuestra que las respuestas o acciones sean seguras.

## Consecuencias

- Positivas: las defensas no dependen solo de la obediencia del modelo; el banco ofrece mediciones repetibles; la compuerta bloquea regresiones por debajo de umbrales explícitos; y las limitaciones y desacuerdos de calificación quedan trazables.
- Negativas / riesgos: los patrones requieren mantenimiento y pueden producir falsos positivos; las capas y pruebas añaden complejidad y tiempo de ejecución; los resultados del banco no predicen por sí solos la seguridad de modelos en vivo; y el muestreo humano propuesto requiere tiempo y revisión de privacidad.
