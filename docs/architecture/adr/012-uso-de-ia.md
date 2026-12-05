# ADR-012: Política y Gobernanza del Uso de Asistentes y Agentes de IA en EcoRecicla AQP

## Estado
Aceptado (28/11/2026)

## Contexto
La incorporación de asistentes en modo agente acelera la escritura de código, pero introduce riesgos de alucinación de paquetes, vulnerabilidades de seguridad y pérdida de comprensión del código base.

## Decisión
1. **Herramientas Autorizadas:** GitHub Copilot, Gemini CLI y Claude Code configurados con el archivo `AGENTS.md` del repositorio.
2. **Delegación Permitida vs. Prohibida:** Se delega la generación de borradores de pruebas, implementación de tareas acotadas bajo TDD y refactorización local. **No se delega** la aprobación de Pull Requests, el diseño de arquitectura ni cambios en políticas de seguridad RLS.
3. **Compuertas Obligatorias:** Ningún código asistido por IA se fusiona sin pasar las 8 compuertas en CI (`pytest`, cobertura >= 85%, `ruff`, `bandit`, `radon`, `import-linter`, lista blanca de dependencias y escaneo de secretos).
4. **Trazabilidad y Ética:** Todo commit generado con apoyo significativo de IA debe incluir el pie `Asistencia-IA: <Herramienta>`. Queda estrictamente prohibido introducir datos personales de vecinos, tokens o claves en los prompts.
5. **Regla de Comprensión:** Todo integrante que abra un PR debe ser capaz de explicar cada línea generada por la IA durante la revisión.
