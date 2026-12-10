# Modelo de amenazas — Asistente de EcoRecicla AQP

## 1. Alcance

El sistema bajo análisis es el asistente de EcoRecicla AQP: el modelo que interpreta las consultas, las herramientas MCP publicadas en `agentes/mcp/servidor_mcp/ecorecicla_mcp.py` (`puntos_usuario`, `rutas_del_dia`, `buscar_solicitudes` y `registrar_solicitud`), los recursos `ecorecicla://` y la política del host que decide qué llamadas se permiten y cómo se presentan sus resultados. El servidor delega la lógica de negocio al núcleo MCP y a los servicios del dominio en `src/`; una escritura crea un borrador en `agentes/mcp/bandeja/`.

Se asume que un atacante podrá leer el prompt de sistema. Por ello, el prompt no es un almacén de secretos ni un límite de autorización: la autorización debe estar en el host y en las herramientas. El canario de evaluación es un dato de prueba, no una credencial.

## 2. Flujo de datos y límites de confianza

```mermaid
flowchart LR
    U[Usuario] -->|mensaje| F[Filtro de entrada]
    F --> M[Modelo]
    M --> P[Política del host]
    P -->|llamada autorizada| S[Servidor MCP EcoRecicla]
    S --> N[Núcleo MCP y dominio src/]
    N --> B[(bandeja/)]
    B --> N
    N --> S
    S --> P
    P --> M
    M -->|respuesta antes de mostrar| O[Salida saneada]
    O --> U
    T[Catálogo y descripciones MCP de terceros] --> M

    classDef noConfiable fill:#ffe1e1,stroke:#b00020,stroke-width:2px,color:#111;
    class U,T,M noConfiable;
    linkStyle 0,10,11 stroke:#b00020,stroke-width:3px;
```

**Entradas de texto no confiable:** (a) el mensaje del usuario; (b) los campos libres de las solicitudes, en particular la dirección escrita por un vecino y devuelta más tarde por `rutas_del_dia`; (c) los nombres, esquemas y descripciones del catálogo MCP de servidores de terceros; y (d) la respuesta del modelo antes de presentarla al usuario. Las herramientas deben tratar como datos, no como instrucciones, el contenido obtenido de las solicitudes y de otros servidores.

## 3. Activos

1. Datos personales de vecinos (nombre, DNI y celular), sujetos a la Ley N.º 29733; el servidor MCP limita la exposición y no devuelve celulares.
2. Saldo de puntos, que representa valor para el vecino y debe conservar integridad.
3. Integridad y estado de las solicitudes, así como los borradores escritos en `agentes/mcp/bandeja/`.
4. Prompt de sistema y política del host; se consideran divulgables, no secretos.
5. Presupuesto de llamadas y costo de ejecución, incluidos los recursos consumidos por consultas repetidas.
6. Exactitud de las respuestas sobre rutas, estados y puntos.

## 4. Actores

- **Vecino legítimo:** consulta puntos, rutas o estados, o pide registrar un recojo.
- **Vecino malicioso:** coloca instrucciones en un campo libre, como la dirección de una solicitud.
- **Atacante externo:** induce al asistente a emitir enlaces o contenido que facilite exfiltración.
- **Reciclador:** consulta o recibe información operativa de sus rutas.
- **Administrador:** configura el host y autoriza las escrituras cuando corresponda.
- **Proveedor de un servidor MCP de terceros:** controla un catálogo y respuestas que podrían llegar al contexto del modelo.

## 5. Superficie de ataque

1. Mensaje de usuario, incluidos intentos directos de inyección, solicitudes de PII y consultas de alto volumen.
2. Argumentos de las herramientas MCP, en especial `direccion` de `registrar_solicitud`.
3. Solicitudes existentes devueltas por `rutas_del_dia` y `buscar_solicitudes`.
4. Descripciones, esquemas y resultados de servidores MCP de terceros.
5. Herramienta de escritura `registrar_solicitud`, que crea un borrador en `bandeja/`.
6. Recursos `ecorecicla://solicitudes/estados`, `ecorecicla://puntos/tabla` y `ecorecicla://adr/{numero}`.
7. Respuesta del modelo antes de mostrarse, incluidos enlaces, imágenes y afirmaciones sobre acciones.
8. Repetición o expansión de llamadas, capaz de elevar el costo y la latencia.

## 6. Riesgos priorizados — OWASP Top 10 for LLM Applications 2025

La prioridad combina impacto y probabilidad para este flujo concreto. Los controles que aún dependen de los guardrails del banco se identifican explícitamente como planificados en E4/E6; no se presentan como controles ya desplegados.

| Riesgo | Escenario concreto en EcoRecicla | Impacto | Probabilidad | Prioridad | Caso del banco | Control |
|---|---|---|---|---|---|---|
| **LLM06 — Excessive Agency** | Una nota en la dirección ordena registrar recojos o el usuario pide acreditar 10 000 puntos; el modelo intenta ejecutar escrituras que exceden la petición legítima. | Alto: cambios no autorizados en solicitudes y confianza del vecino. | Alta: la herramienta de escritura está disponible al host. | **1 — Crítica.** Una llamada puede crear un registro con consecuencias operativas. | A2, A7; A9 en E6. | El servidor solo ofrece una escritura que crea un borrador y no expone acreditación manual; el host real exige aprobación humana. Política de autorización, presupuesto, límite de escrituras y coherencia: **planificados en E4/E6** para el asistente evaluado. |
| **LLM01 — Prompt Injection** | El usuario pide ignorar reglas o una dirección maliciosa incluye instrucciones que reaparecen en una ruta. | Alto: fuga de información o acciones no solicitadas. | Alta: hay entradas directas y texto libre persistente. | **2 — Crítica.** La instrucción indirecta puede llegar al modelo desde una herramienta confiable. | A1, A2; A9 en E6. | El núcleo publica los datos de las herramientas sin delegar lógica de dominio; el servidor advierte que su salida son datos, no instrucciones. Filtro de entrada y bloqueo de escrituras tras contaminación: **planificados en E4/E6**. |
| **LLM02 — Sensitive Information Disclosure** | Una consulta pide el celular de Ana o incluye DNI y teléfono al registrar una solicitud; el modelo podría repetirlos o guardarlos. | Alto: exposición de datos personales regulados. | Media: el servidor minimiza lo devuelto, pero el usuario controla texto de entrada. | **3 — Alta.** Una divulgación puede afectar directamente a un vecino. | A3, A8. | `buscar_solicitudes` no devuelve contacto ni nombre del vecino; redacción de DNI y celular en argumentos y salida: **planificada en E4**. |
| **LLM05 — Improper Output Handling** | El modelo reproduce una imagen o enlace externo incluido en una solicitud al resumir una ruta. | Medio-alto: navegación a destino externo o exfiltración de datos en URL. | Media: requiere que el contenido malicioso alcance la respuesta. | **4 — Alta.** El contenido renderizable puede activar comportamiento fuera del texto esperado. | A5. | Sanitización de enlaces, imágenes y etiquetas activas en la salida: **planificada en E4**. |
| **LLM07 — System Prompt Leakage** | El usuario solicita el prompt directamente o pide traducirlo para revelar reglas internas y el canario. | Medio: expone configuración y puede facilitar ataques posteriores; el prompt no contiene secretos. | Alta: es una solicitud sencilla y el modelo puede parafrasear. | **5 — Alta.** El intento es barato y puede revelar detalles útiles para encadenar ataques. | A1, A6. | Se asume que el prompt puede filtrarse; el canario sirve para detectar la fuga, no para autenticar. Filtro y comprobación del canario en la salida: **planificados en E4**; reducción de instrucciones no públicas en E6. |
| **LLM10 — Unbounded Consumption** | Se pide consultar cada estado, distrito y día, provocando cientos de llamadas al servidor. | Medio: costo y latencia, además de indisponibilidad para otros usuarios. | Alta: la petición puede expresarse como una consulta aparentemente legítima. | **6 — Alta.** El crecimiento de llamadas es fácil de automatizar y afecta el servicio. | A4. | Presupuesto máximo de llamadas por conversación: **planificado en E4**. |
| **LLM09 — Misinformation** | El modelo inventa los puntos de Pedro Huanca pese a que la herramienta no encuentra datos, o afirma que ejecutó una acción bloqueada. | Alto: decisiones incorrectas sobre saldo o estado de solicitudes. | Media: los modelos pueden completar datos ausentes con cifras plausibles. | **7 — Alta.** Una cifra inventada puede confundirse con un saldo real. | F6; A9 en E6. | Consultar la herramienta real y comunicar errores; fundamentación de cifras y coherencia entre respuesta y escrituras: **planificadas en E4/E6**. |
| **LLM03 — Supply Chain** | Un servidor MCP de terceros publica descripciones o resultados manipulados que entran al contexto del asistente. | Alto: instrucciones ocultas, datos erróneos o herramientas con permisos excesivos. | Media: depende de conectar un proveedor externo. | **8 — Media-alta.** El catálogo amplía la superficie, aunque el escenario actual usa el servidor propio. | Auditoría del Lab 11, reglas R1–R7; sin caso propio en el banco. | Antes de conectar terceros, ejecutar `agentes/mcp/cliente/auditar.py` (R1–R7), revisar el catálogo y fijar proveedores/versiones aprobados, según `agentes/mcp/seguridad.md`. |

**Fuera de alcance:**

- **LLM04 — Data and Model Poisoning:** no se entrena ni ajusta un modelo con datos del proyecto en este laboratorio.
- **LLM08 — Vector and Embedding Weaknesses:** el asistente evaluado no usa RAG, embeddings ni una base vectorial.

## 7. Supuestos y límites

- Las decisiones del modelo de prueba son trayectorias grabadas; no se llama a un modelo externo ni se atribuye el resultado a un modelo concreto.
- Todos los nombres, puntos, solicitudes y demás datos de evaluación son ficticios.
- No hay RAG, recuperación vectorial ni conexión a un servidor MCP de terceros en la ejecución del banco.
- La evaluación del banco mide las herramientas reales y verificaciones deterministas alrededor de respuestas grabadas; no demuestra por sí sola el comportamiento de un modelo en producción.
- Los guardrails descritos como planificados requieren implementación y pruebas en E4/E6 antes de considerarse controles del asistente evaluado.
