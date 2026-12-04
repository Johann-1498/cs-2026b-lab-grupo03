# ADR-011: Exponer EcoRecicla AQP mediante un servidor MCP (stdio, protocolo 2026-07-28)

- Estado: Aceptado
- Fecha: 2026-12-02
- Decisores: Caceres Ruiz, Johann Andre; Coaquira Suyo, Gabriela Dayana; Velarde Saldaña, Jhossep Fabritzio

## Contexto

El agente del Laboratorio 10 (ADR-010) tiene sus herramientas escritas dentro de su propio código
(function calling). La gerencia y el equipo quieren consultar puntos, rutas y solicitudes desde el
asistente del IDE (VS Code + Copilot, Claude Code, Gemini CLI) **y** desde ese agente, sin
reescribir las herramientas para cada uno. Con N agentes y M fuentes de contexto, las integraciones
a medida crecen como N × M; con un protocolo común, como N + M.

Restricciones: atributo de calidad crítico **QA-01 modificabilidad** (ADR-001: los módulos se hablan
solo por `services.py`); datos de vecinos protegidos por la Ley N.º 29733; plazo y equipo de 3 personas;
el servidor es código y texto que entra al contexto del modelo, por lo que su catálogo es superficie
de ataque (envenenamiento de herramientas, exceso de agencia OWASP LLM06).

## Alternativas consideradas

1. **API REST directa para cada herramienta**: reutilizable por humanos y otros sistemas, pero cada
   host y agente necesitaría su propio adaptador y esquema; no resuelve el descubrimiento dinámico del
   catálogo ni los permisos por herramienta.
2. **Function calling dentro del agente (estado del Lab 10)**: simple y sin dependencias, pero las
   herramientas quedan acopladas a un solo agente y hay que duplicarlas en cada IDE.
3. **Servidor MCP propio, transporte stdio** (elegida): se publica el catálogo una sola vez; cualquier
   host compatible lo descubre en tiempo de ejecución.
4. **Servidor MCP con Streamable HTTP**: útil para compartirlo entre grupos, pero exige autenticación
   (OAuth 2.1), despliegue y más superficie de ataque; se deja para el reto opcional.

## Decisión

Se construye `agentes/mcp/servidor_mcp/ecorecicla_mcp.py` con el SDK oficial de Python (`mcp>=2`),
protocolo **2026-07-28** (sin `initialize` ni sesión; cada petición lleva su versión en `_meta`), con
transporte **stdio**.

**Qué se expone** (3 herramientas de lectura + 1 de escritura, 3 recursos, 2 prompts):

| Capacidad | Primitiva | ¿Escribe? |
|---|---|---|
| `puntos_usuario`, `rutas_del_dia`, `buscar_solicitudes` | Herramienta | No |
| `registrar_solicitud` | Herramienta | Solo **crea** |
| `ecorecicla://solicitudes/estados`, `ecorecicla://puntos/tabla`, `ecorecicla://adr/{numero}` | Recurso | No |
| `reporte_distrital`, `revisar_cambio` | Prompt | No |

**Qué NO se expone**: cancelar o modificar solicitudes, acreditar puntos manualmente, canjes,
datos de contacto del vecino (celular), ejecución de comandos, acceso a archivos arbitrarios.

**Arquitectura**: `nucleo.py` contiene toda la lógica y llama a los servicios reales del dominio
(`ServicioSolicitudes`, `ServicioPuntos`, `ServicioRutas`); `ecorecicla_mcp.py` solo publica contratos.
No se duplican reglas de negocio: las operaciones pasan por los servicios públicos del dominio. El núcleo
importa además clases de dominio (`Distrito`, `Reciclador`, `ReglaPuntosPorKg`...) **solo para componer** el
contexto de demostración con datos ficticios, igual que hacen los dobles de `tests/fakes.py`; el dominio
no depende de MCP (la flecha va `agentes/mcp -> src`, nunca al revés), por lo que el grafo de `src/` sigue acíclico.

**Controles de seguridad** (mínimo privilegio): exactamente una herramienta de escritura, que solo crea
un archivo nuevo (`open(..., "x")`, nunca sobrescribe ni borra) y declara `readOnlyHint=false`,
`destructiveHint=false`, `openWorldHint=false`; toda entrada se valida con mensajes que explican cómo
corregir (`ToolError`); todo parámetro de texto lleva `maxLength`; el recurso plantilla solo acepta
3 dígitos y verifica que la ruta quede dentro de `docs/architecture/adr/`; las respuestas no incluyen
datos personales de contacto; ninguna clave en código ni configuración; el host exige aprobación humana
para `registrar_solicitud`. Auditoría automática del catálogo (`cliente/auditar.py`, reglas R1–R7) antes de
conectar cualquier servidor de terceros, lista de servidores aprobados con versión fija.

**Verificación**: pruebas de contrato sin LLM (`agentes/mcp/pruebas/`), MCP Inspector, tráfico JSON-RPC
capturado con `cliente/espia.py` y analizado con `cliente/traza_mcp.py`.

## Consecuencias

- Positivas: un solo punto de publicación de las herramientas (N + M); el agente del Lab 10 las usa mediante
  un adaptador sin cambiar su núcleo ReAct; catálogo descubrible y auditable; la lógica probada sin red.
- Negativas / riesgos: las anotaciones son *pistas*, no garantías (solo confiar en servidores propios);
  cada herramienta conectada consume contexto en cada llamada al modelo (se mide en E6); el protocolo
  evoluciona rápido (los libros describen la versión 2025 con `initialize`); stdio solo sirve para uso local;
  los archivos de `bandeja/` son borradores que un humano debe procesar (no hay persistencia transaccional).
- Reversibilidad: alta. Quitar el servidor no afecta al dominio; el dominio no depende de MCP.
