# Especificación: Cálculo y Exportación Mensual de Puntos Vecinales (HU-15)

## Criterios de Aceptación (Gherkin)

Escenario: Cálculo normal de puntos acumulados en el mes
  Dado un vecino del distrito de "Cayma" (factor 2.0 pts/kg)
  Y dos entregas COMPLETADAS en noviembre 2026 de 5.0 kg y 3.5 kg
  Cuando solicito el resumen mensual de puntos
  Entonces el total calculado es 17.0 puntos

Escenario: Prevención de acreditación duplicada (Caso Borde / Integridad)
  Dado una entrega con ID "ENT-901" ya procesada y acreditada
  Cuando el sistema intenta procesar nuevamente la entrega "ENT-901"
  Entonces se ignora el duplicado y el saldo de puntos no se incrementa

Escenario: Exclusión de solicitudes canceladas o pendientes
  Dado una entrega de 10.0 kg en estado "CANCELADA" y otra en "PENDIENTE"
  Cuando calculo los puntos del mes
  Entonces el total acumulado es 0.0 puntos

Escenario: Protección contra inyección de fórmulas en exportación CSV (Seguridad)
  Dado un vecino cuyo nombre registrado inicia con "=", "+", "-" o "@" (ej. "=CMD|' /C calc'!A0")
  Cuando exporto el reporte mensual a CSV
  Entonces el nombre se sanea anteponiendo un apóstrofo (') para evitar ejecución en Excel

## Fuera de Alcance
- Canje de puntos por premios o vales municipales.
- Envío automático por correo electrónico del reporte CSV.
