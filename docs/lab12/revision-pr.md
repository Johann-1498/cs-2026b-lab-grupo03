# Revisión de Pull Request #14 (HU-15)

Al abrir el Pull Request `#14` hacia `main`, se ejecutó una revisión automática con asistente IA y una revisión humana usando `calidad/revision_pr.md`:

| Aspecto Revisado | Hallazgo de la IA (Revisión Automática) | Hallazgo del Revisor Humano | Resolución Aplicada |
| ----- | ----- | ----- | ----- |
| **Caso Borde (`kg` negativo)** | Sugirió validar `e["kg"] > 0` para evitar descuentos accidentales de puntos. | Coincidió con el hallazgo de la IA. | **Aceptado:** Se agregó validación `if e.get("kg", 0) <= 0: continue`. |
| **Tipo de Retorno CSV** | Sugirió añadir BOM UTF-8 (`\ufeff`) al inicio del CSV para compatibilidad con Excel en Windows. | Coincidió y verificó contra el criterio de aceptación. | **Aceptado:** Se prepuso `\ufeff` en `exportar_resumen_csv()`. |
| **Uso de Librería `decimal`** | **Falso Positivo:** Propuso reescribir todo usando `decimal.Decimal` por precisión financiera. | El humano descartó el cambio porque los puntos son métricas referenciales y `float` redondeado a 2 decimales cumple la spec sin añadir complejidad. | **Rechazado** por sobreingeniería. |
