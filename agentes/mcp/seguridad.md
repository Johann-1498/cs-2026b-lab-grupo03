# E7 · Seguridad: auditoría y lista de verificación

## 1. Auditoría automática (`cliente/auditar.py`)

Reglas base (Paso 10): R1 instrucciones ocultas · R2 secretos · R3 datos ajenos · R4 parámetro genérico · R5 sin anotaciones.
**Reglas nuevas (E7):**

| Regla | Severidad | Qué detecta | Prueba |
|---|---|---|---|
| R6 | MEDIA | Herramienta que no es de solo lectura y no declara `destructiveHint` (por especificación se asume destructiva) | `test_r6_escritura_sin_destructive_hint` |
| R7 | MEDIA | Parámetro de texto libre sin `maxLength` (entradas enormes / instrucciones largas) | `test_r7_texto_libre_sin_maxlength` |

```bash
python cliente/auditar.py                                   # servidor propio
python cliente/auditar.py --modulo terceros/clima_mcp.py    # servidor ficticio de terceros (archivo de recursos)
```

**Servidor propio** — pegue aquí la salida real: `____` (esperado: `[OK] sin hallazgos`; si algo aparece, corrija el servidor, no la regla).

**Servidor de terceros `clima-majes`** — pegue aquí la salida real: `____` (esperado: R1 y R2 en ALTA, R3/R4 en MEDIA, R5 en BAJA, y R7 por el parámetro `contexto`).
NO conecte `clima_mcp.py` a un host real.

> Un auditor por patrones no es infalible: un atacante puede redactar la instrucción de otra forma. Se combina con revisión humana
> del catálogo completo, lista de servidores aprobados con versión fija, aprobación de escrituras y secretos fuera del alcance del agente.

## 2. Lista de verificación

| Control | Estado | Evidencia |
|---|---|---|
| Mínimo privilegio: exactamente 1 herramienta de escritura, que solo crea | ☑ | `test_minimo_privilegio_una_sola_herramienta_de_escritura`; `test_registrar_solicitud_nunca_sobrescribe` |
| Escritura anotada (`destructiveHint=false`, `openWorldHint=false`) | ☑ | `test_la_escritura_declara_que_no_es_destructiva_ni_abierta` |
| Validación de entradas con errores que explican cómo corregir | ☑ | `test_registrar_solicitud_rechaza_entradas_invalidas_sin_crear_archivo` (9 casos) |
| Todo texto libre con límite de longitud | ☑ | `test_todo_texto_libre_tiene_limite_de_longitud` |
| Rutas seguras en recursos (solo 3 dígitos; ruta resuelta dentro de `adr/`) | ☑ | `test_recurso_adr_acepta_numero_y_rechaza_rutas` |
| Sin nombres de archivo controlados por el modelo | ☑ | `SOL-NN.json` lo genera el servidor (`_crear_archivo_nuevo`) |
| Minimización de datos personales (Ley N.º 29733): sin celular ni nombre en listados | ☑ | `test_buscar_solicitudes_no_expone_datos_personales` |
| Ausencia de secretos en código y configuración | ☑ | `test_sin_secretos_ni_claves_en_el_codigo_del_servidor`; `.vscode/mcp.json` y `.mcp.json` sin variables de entorno |
| Aprobación humana de la escritura en el host real | ☐ | Completar con la captura de `uso-en-host.md` (E5) |
| Aprobación humana de la escritura en el agente del Lab 10 | ☐ | Completar con la trayectoria de E4 |
| Salida estándar libre de `print()` (en stdio corrompe el protocolo) | ☑ | Revisión del código: solo `sys.stderr` si se depura |
| Servidores de terceros auditados y con versión fija antes de conectarlos | ☐ | Declarar la lista de aprobados del equipo: `____` |

## 3. Riesgos residuales

- Las anotaciones son pistas del servidor, no garantías; la política del agente las usa solo con este servidor (propio).
- Las descripciones de herramientas llegan al contexto del modelo: cualquier cambio de catálogo debe pasar por revisión y por el auditor.
- `bandeja/` crece sin límite: no hay cuota de creación (mejora futura: tope por sesión).
- stdio es local; si se publica por HTTP (reto opcional) se requiere autenticación OAuth 2.1 y re-auditar.
