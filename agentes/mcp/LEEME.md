# Lab 11 · Servidor MCP de EcoRecicla AQP — guía de uso y estado

Copie esta carpeta (y `.vscode/mcp.json`, `.mcp.json`, `docs/architecture/adr/011-servidor-mcp.md`) sobre la **raíz de su repositorio real**
(`cs-2026b-lab-grupo03`), el que ya tiene `agentes/` del Lab 10. Ejecute todo **desde la raíz del repositorio**.

```bash
pip install -r agentes/mcp/requirements-mcp.txt
python -m pytest -q agentes/mcp/pruebas              # 52 pruebas esperadas (13 requieren el SDK instalado)
python agentes/mcp/cliente/explorar.py               # catálogo como lo ve un host
python agentes/mcp/cliente/auditar.py --tokens       # auditoría + costo de contexto
```

## Estado por entregable

| Código | Entregable | Estado |
|---|---|---|
| E1 | `diseno/catalogo-mcp.md` | ✅ Listo (revíselo y haga commit `E1: catálogo MCP`) |
| E2 | `servidor_mcp/` (`nucleo.py` + `ecorecicla_mcp.py`) | ✅ Escrito; **falta validar con el SDK real** (ver abajo). Commit `E2: servidor MCP` |
| E3 | `pruebas/` (13 de contrato + 39 de apoyo) | ✅ Escritas; ⚠️ capturas de Inspector: **usted** (`pruebas/inspector.md`) |
| E4 | `agente/herramientas_mcp.py` + `trayectorias/consulta-e4.md` | ⚠️ Adaptador listo y probado con cliente falso; **falta cablearlo al agente del Lab 10 y ejecutar la consulta** |
| E5 | `.vscode/mcp.json`, `.mcp.json`, `uso-en-host.md` | ⚠️ Configs listas; **falta conectar el host y registrar 5 consultas** |
| E6 | `cliente/espia.py`, `cliente/traza_mcp.py`, `protocolo.md` | ⚠️ Herramientas listas y probadas; **falta generar la traza real, medir y optimizar** |
| E7 | `cliente/auditar.py` (R1–R7), `seguridad.md`, `bitacora-ia.md` | ⚠️ Auditor y reglas listos; **falta correr sobre `terceros/clima_mcp.py` y completar la bitácora con interacciones reales** |
| E8 | ADR-011, sección de README, etiqueta | ⚠️ ADR y sección listos (`README-seccion-lab11.md`); **falta pegar en README, `git tag v1.1-mcp` y entregar** |

## Lo único que puede fallar al primer intento (SDK v2)

Los imports del SDK están en las primeras líneas de `servidor_mcp/ecorecicla_mcp.py` (con un *fallback*). Si `python agentes/mcp/cliente/explorar.py`
da `ImportError`, copie las líneas de import del `agroconecta_mcp.py` del archivo de recursos: es lo único que debe cambiar.
Si el `Client` de su versión expone nombres distintos (`input_schema`, `read_only_hint`, `structured_content`), siga los del Paso 4 de la guía.

## Etiqueta y entrega

```bash
git add -A && git commit -m "E8: ADR-011, README y entrega del Lab 11"
git tag v1.1-mcp && git push origin main --tags
```
