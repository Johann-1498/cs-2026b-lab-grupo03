# AGENTS.md - EcoRecicla AQP (Reglas para Asistentes y Agentes de Código)

## Contexto Arquitectónico
Monolito modular en Python 3.12 (ADR-001). Módulos: `solicitudes`, `rutas`, `notificaciones`, `reportes`, `compartido`.
Antes de escribir código, lee obligatoriamente `specs/hu-puntos/spec.md`, `plan.md` y `tasks.md`.

## Metodología de Trabajo (TDD Estricto)
1. Ejecuta UNA tarea de `tasks.md` a la vez.
2. Primero escribe o verifica la prueba en ROJO; luego genera el código mínimo para pasar a VERDE.
3. Reutiliza las reglas de cálculo distrital existentes en `src/solicitudes/puntos.py` sin duplicar lógica.

## Compuertas de Calidad Obligatorias
Todo código debe pasar: `python calidad/verificar.py src.reportes.puntos_mensuales`
- Cobertura de pruebas >= 85% (`pytest-cov`).
- Estilo y lint sin errores (`ruff`).
- Seguridad estática limpia (`bandit`).
- Complejidad ciclomática máxima B (<= 10) por función (`radon cc`).
- Dependencias estrictamente limitadas a `calidad/dependencias_aprobadas.txt`.

## Prohibiciones Absolutas
- Prohibido instalar o importar paquetes fuera de `dependencias_aprobadas.txt`.
- Prohibido modificar pruebas existentes para forzar su aprobación.
- Prohibido el uso de `shell=True`, `eval()`, `exec()`, o `pickle` con datos externos.
- Prohibido incluir credenciales, claves API o datos personales reales de vecinos en el código o prompts.
