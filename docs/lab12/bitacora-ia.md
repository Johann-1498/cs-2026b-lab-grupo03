# Bitácora de Interacciones con el Asistente (Lab 12)

| # | Fase / Tarea | Prompt o Instrucción | Respuesta / Propuesta de la IA | Detección de Error / Verificación | Decisión |
| ----- | ----- | ----- | ----- | ----- | ----- |
| **1** | **E5 - Borrador Vago** | Generar cálculo y exportación CSV sin contexto. | Importó el paquete ficticio `fast_csv_exporter` y usó `shell=True`. | Detectado por `verificar.py` (Compuerta de dependencias y `bandit` B602). | **Rechazada** por completo. |
| **2** | **E2 - Spec Gherkin** | Generar escenarios Gherkin para HU-15. | Generó 3 escenarios funcionales básicos, omitiendo seguridad CSV. | Revisión humana contra la guía OWASP y Tabla 7 de la práctica. | **Corregida:** Se añadió escenario de inyección de fórmulas. |
| **3** | **E3 - Tarea T2** | Implementar deduplicación de entregas. | Usó una lista en memoria `ids_vistos = []` con búsqueda lineal $O(n)$. | Revisión técnica del equipo: ineficiente para miles de registros mensuales. | **Corregida:** Se cambió a estructura `set()` con búsqueda $O(1)$. |
| **4** | **E3 - Tarea T3** | Implementar `exportar_resumen_csv()`. | Ordenó los vecinos alfabéticamente en lugar de mayor a menor puntaje. | Falló la prueba TDD `test_orden_descendente_puntos` escrita en T1. | **Corregida** automáticamente en la siguiente iteración TDD. |
| **5** | **E4 - Revisión PR** | Revisar PR #14 buscando mejoras. | Sugirió migrar todos los cálculos de `float` a `decimal.Decimal`. | Evaluación humana: innecesario para puntos enteros/medios, añade ruido. | **Rechazada** (Falso positivo de complejidad). |
