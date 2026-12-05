# Plan Técnico: HU-15 Cálculo y Exportación Mensual de Puntos

- **Módulo:** Crear `src/reportes/puntos_mensuales.py` respetando los límites arquitectónicos de `.importlinter` (puede leer de `solicitudes`, pero no importar adaptadores externos).
- **Reutilización:** Emplear la constante `ESTADOS_VALIDOS = {"COMPLETADA"}` y las tarifas por `distrito_id`.
- **Seguridad:** Sanitización OWASP CSV Injection y uso exclusivo de librería estándar `csv` e `io`.
