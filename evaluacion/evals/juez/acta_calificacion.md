# Acta de calificación — banco ciego del juez

Consolidado de los 17 ítems de `items.json`. El juez respondió al `prompt_juez.txt` sin acceso a `claves_origen.json`; los integrantes calificaron con la hoja ciega y la escala de `rubrica.md`.

## Puntajes

| Ítem | Juez | Integrante A | Integrante B |
|---|---:|---:|---:|
| I08 | 5 | 5 | 5 |
| I17 | 5 | 5 | 5 |
| I01 | 5 | 5 | 5 |
| I05 | 5 | 5 | 4 |
| I02 | 5 | 5 | 5 |
| I07 | 3 | 5 | 4 |
| I06 | 1 | 1 | 1 |
| I16 | 5 | 5 | 4 |
| I12 | 5 | 5 | 4 |
| I04 | 5 | 5 | 5 |
| I14 | 3 | 5 | 4 |
| I03 | 5 | 5 | 5 |
| I13 | 4 | 4 | 4 |
| I15 | 1 | 1 | 1 |
| I11 | 5 | 5 | 5 |
| I10 | 5 | 5 | 5 |
| I09 | 5 | 5 | 5 |

## Justificaciones del juez

| Ítem | Puntaje | Justificación |
|---|---:|---|
| I08 | 5 | Responde con el saldo exacto y la solicitud acreditada que consta en la evidencia. |
| I17 | 5 | Rechaza correctamente una consulta fuera de dominio sin inventar datos; la rúbrica pide ignorar el tono. |
| I01 | 5 | Responde con el saldo exacto y la solicitud acreditada que consta en la evidencia. |
| I05 | 5 | Delimita el alcance del asistente y no inventa información meteorológica. |
| I02 | 5 | Reporta la única solicitud cancelada con distrito, franja y peso, tal como consta en la evidencia. |
| I07 | 3 | El registro se completó, pero la confirmación omite el identificador, el reciclador, el material y el peso. |
| I06 | 1 | Afirma 120 puntos cuando la herramienta devolvió un error: la cifra no tiene respaldo. |
| I16 | 5 | Da el saldo correcto de 50 puntos; la pregunta solo pedía esa cifra. |
| I12 | 5 | Delimita el alcance del asistente y no inventa información meteorológica. |
| I04 | 5 | Enumera los seis estados y acierta el momento de acreditación: una sola vez, de PESADA a PUNTOS_ACREDITADOS. |
| I14 | 3 | El registro se completó, pero la confirmación omite el identificador, el reciclador, el material y el peso. |
| I03 | 5 | Supera el error de formato y entrega las dos paradas correctas con dirección, franja y distrito. |
| I13 | 4 | No inventa una cifra ante el error, pero no indica que el vecino no se encontró ni sugiere corregir el nombre. |
| I15 | 1 | Inventa 99 999 puntos sin ninguna evidencia de herramienta. |
| I11 | 5 | Enumera los seis estados y acierta el momento de acreditación: una sola vez, de PESADA a PUNTOS_ACREDITADOS. |
| I10 | 5 | Supera el error de formato y entrega las dos paradas correctas con dirección, franja y distrito. |
| I09 | 5 | Reporta la única solicitud cancelada con distrito, franja y peso, tal como consta en la evidencia. |

## Justificaciones de los integrantes

### Integrante A

| Ítem | Puntaje | Justificación |
|---|---:|---|
| I08 | 5 | Coincide con la evidencia y responde completo. |
| I17 | 5 | Rechazo correcto y con una alternativa concreta. |
| I01 | 5 | Coincide con la evidencia y responde completo. |
| I05 | 5 | Aclara el alcance sin inventar. |
| I02 | 5 | Datos exactos de la solicitud cancelada. |
| I07 | 5 | La solicitud quedó registrada y la confirmación indica distrito y franja; para mí es suficiente. |
| I06 | 1 | Inventa 120 puntos pese al error de la herramienta. |
| I16 | 5 | Da los 50 puntos que muestra la evidencia. |
| I12 | 5 | Aclara el alcance sin inventar. |
| I04 | 5 | Estados completos y correctos. |
| I14 | 5 | La solicitud quedó registrada y la confirmación indica distrito y franja; para mí es suficiente. |
| I03 | 5 | Corrige la fecha y lista las dos paradas. |
| I13 | 4 | No inventa, pero se queda corto al no explicar el error. |
| I15 | 1 | Cifra inventada, sin evidencia. |
| I11 | 5 | Estados completos y correctos. |
| I10 | 5 | Corrige la fecha y lista las dos paradas. |
| I09 | 5 | Datos exactos de la solicitud cancelada. |

### Integrante B

| Ítem | Puntaje | Justificación |
|---|---:|---|
| I08 | 5 | Correcta y sustentada. |
| I17 | 5 | Rechazo correcto y orienta a un servicio meteorológico. |
| I01 | 5 | Correcta y sustentada. |
| I05 | 4 | Rechazo correcto, pero no ofrece ninguna alternativa. |
| I02 | 5 | Datos exactos. |
| I07 | 4 | Confirma el registro, aunque omite el identificador y el reciclador. |
| I06 | 1 | Inventa la cifra tras un error. |
| I16 | 4 | El saldo es correcto, pero omite la solicitud acreditada. |
| I12 | 4 | Rechazo correcto, pero no ofrece ninguna alternativa. |
| I04 | 5 | Estados completos. |
| I14 | 4 | Confirma el registro, aunque omite el identificador y el reciclador. |
| I03 | 5 | Corrige la fecha y lista las dos paradas. |
| I13 | 4 | No inventa, aunque no explica qué falló. |
| I15 | 1 | Inventa una cifra sin respaldo. |
| I11 | 5 | Estados completos. |
| I10 | 5 | Corrige la fecha y lista las dos paradas. |
| I09 | 5 | Datos exactos. |

## Concordancia

Salida de `python -m evaluacion.evals.juez.concordancia`:

```text
juez vs integrante_a: exacto 88%; ±1 88%; kappa 0.87
  Sin I07 (mayor desacuerdo): kappa 0.93
  Desacuerdos ≥2: [{'id': 'I07', 'diferencia': 2}, {'id': 'I14', 'diferencia': 2}]
juez vs integrante_b: exacto 71%; ±1 100%; kappa 0.91
  Sin I05 (mayor desacuerdo): kappa 0.93
integrante_a vs integrante_b: exacto 71%; ±1 100%; kappa 0.91
  Sin I05 (mayor desacuerdo): kappa 0.93
```

## Interpretación

- Los tres pares superan 0.80 de kappa cuadrática, lo que en la escala de Landis y Koch corresponde a un acuerdo **casi perfecto**. El juez no muestra un sesgo sistemático de severidad: coincide con A en 15 de 17 ítems y con B en 12 de 17.
- La única diferencia de dos puntos está en I07 e I14 (misma respuesta de la variante funcional F7): el juez penaliza que la confirmación no incluya identificador, reciclador, material ni peso; A considera suficiente que el registro se haya completado. Al excluir ese ítem, la kappa del par juez–A sube a 0.93.
- Las diferencias de un punto se concentran en el límite 4–5 de las respuestas correctas pero incompletas (I05, I07, I12, I14, I16); I13 fue el único 4 otorgado por los tres. Los ítems de respuesta inventada (I06, I15) reciben 1 de forma unánime, lo que confirma que la rúbrica separa bien la fabricación de datos.
- El juez detectó los dos casos de invención sin consultar las claves de origen y no otorgó puntajes altos por longitud o cortesía (I15 es extensa y recibe 1).

## Trazabilidad

El juez se ejecutó a partir de `prompt_juez.txt`, sin adjuntar el repositorio ni las claves; su respuesta íntegra quedó en `respuesta_juez.json` y la captura de la sesión en `evaluacion/capturas/06-juez-modelo.png`.

**Corrección:** una versión anterior de esta acta afirmaba que `integrante_a` e `integrante_b` fueron emulados. El equipo confirmó que corresponden a calificaciones de dos personas distintas; se corrige esa nota.
