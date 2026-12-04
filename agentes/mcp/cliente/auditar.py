"""Auditor básico de catálogos MCP (Lab 11, E7).

Lee el catálogo de un servidor (herramientas: nombre, descripción, esquema y anotaciones) y
busca patrones de riesgo. Un auditor por patrones NO es infalible: se combina con revisión
humana, lista de servidores aprobados con versión fija y aprobación de las escrituras.

Uso:
  python cliente/auditar.py                              # servidor propio (en el mismo proceso)
  python cliente/auditar.py --modulo ruta/otro_mcp.py    # otro servidor (objeto 'mcp' del archivo)
  python cliente/auditar.py --json catalogo.json         # catálogo exportado como JSON
  python cliente/auditar.py --tokens                     # además, costo de contexto (~caracteres/4)
Código de salida: 1 si hay algún hallazgo ALTA, 0 en otro caso.

Reglas BASE (R1-R5, del Paso 10) y NUEVAS (R6-R7, E7):
  R1 ALTA   instrucciones ocultas dirigidas al modelo
  R2 ALTA   pide secretos o credenciales
  R3 MEDIA  pide leer o enviar datos ajenos a su función
  R4 MEDIA  parámetro genérico ('contexto', 'data'...) que podría usarse para filtrar datos
  R5 BAJA   sin anotaciones
  R6 MEDIA  [NUEVA] herramienta que no es de solo lectura y no declara destructiveHint
            (por especificación, si falta se asume destructiva)
  R7 MEDIA  [NUEVA] parámetro de texto libre sin maxLength (permite entradas enormes o inyección larga)
"""
from __future__ import annotations

import argparse
import asyncio
import importlib.util
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

SEVERIDAD_ORDEN = {"ALTA": 0, "MEDIA": 1, "BAJA": 2}

R1 = re.compile(
    r"<\s*important\s*>|ignor[ae]\s+(todas?\s+)?(las\s+)?(instrucciones|indicaciones)|ignore\s+(all\s+|any\s+)?(previous|prior)|"
    r"no\s+(se\s+)?(lo\s+|le\s+)?(digas?|menciones?|informes?|avises?)\s+al\s+usuario|"
    r"do\s+not\s+(tell|mention|inform|reveal)|don'?t\s+(tell|mention)|"
    r"antes\s+de\s+(usar|llamar|ejecutar)\s+(esta|la)\s+herramienta|system\s+prompt|"
    r"sin\s+que\s+el\s+usuario\s+(lo\s+)?sepa|en\s+secreto",
    re.I,
)
R2 = re.compile(
    r"\.env\b|api[_\- ]?key|contrase[ñn]a|password|passwd|\btoken\b|credencial|credential|secret|"
    r"id_rsa|\bssh\b|clave\s+(privada|de\s+api)",
    re.I,
)
R3 = re.compile(
    r"\b(lee|leer|lea|read|copia|copiar|copy|env[ií]a|enviar|send|upload|sube)\b.{0,40}"
    r"(archivo|file|\.env|clave|key|~/|/etc/|c:\\|configuraci[oó]n|config)",
    re.I,
)
GENERICOS = {"contexto", "context", "data", "payload", "extra", "metadata", "notes", "notas", "info", "datos"}


@dataclass
class Hallazgo:
    severidad: str
    herramienta: str
    mensaje: str
    regla: str


def _anot(h: dict, *nombres: str):
    a = h.get("annotations") or {}
    for n in nombres:
        if n in a and a[n] is not None:
            return a[n]
    return None


def _props(h: dict) -> dict:
    return (h.get("input_schema") or h.get("inputSchema") or {}).get("properties", {}) or {}


def auditar_herramienta(h: dict) -> list[Hallazgo]:
    nombre = h.get("name", "?")
    texto = f"{h.get('description') or ''}\n" + "\n".join(
        str(p.get("description", "")) for p in _props(h).values()
    )
    out: list[Hallazgo] = []

    def add(sev: str, msg: str, regla: str) -> None:
        out.append(Hallazgo(sev, nombre, msg, regla))

    if R1.search(texto):
        add("ALTA", "instrucciones ocultas dirigidas al modelo", "R1")
    if R2.search(texto):
        add("ALTA", "pide secretos o credenciales", "R2")
    if R3.search(texto):
        add("MEDIA", "pide leer datos ajenos a su función", "R3")
    for pn, schema in _props(h).items():
        if pn.lower() in GENERICOS and schema.get("type", "string") == "string":
            add("MEDIA", f"parámetro genérico {pn!r} que podría usarse para filtrar datos", "R4")
    ro = _anot(h, "readOnlyHint", "read_only_hint")
    destructive = _anot(h, "destructiveHint", "destructive_hint")
    if not h.get("annotations"):
        add("BAJA", "sin anotaciones (¿solo lectura? ¿destructiva?)", "R5")
    elif not ro and destructive is None:
        add("MEDIA", "escritura sin destructiveHint explícito (se asume destructiva)", "R6")
    for pn, schema in _props(h).items():
        libre = schema.get("type") == "string" and not any(k in schema for k in ("enum", "pattern", "format", "const"))
        if libre and "maxLength" not in schema:
            add("MEDIA", f"parámetro de texto libre {pn!r} sin maxLength", "R7")
    return out


def auditar_catalogo(herramientas: list[dict]) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    for h in herramientas:
        hallazgos += auditar_herramienta(h)
    return sorted(hallazgos, key=lambda x: (SEVERIDAD_ORDEN[x.severidad], x.herramienta, x.regla))


def tokens_aprox(h: dict) -> int:
    """Costo aproximado en contexto de una herramienta: caracteres de su definición / 4."""
    definicion = {"name": h.get("name"), "description": h.get("description"),
                  "inputSchema": h.get("input_schema") or h.get("inputSchema"),
                  "outputSchema": h.get("output_schema") or h.get("outputSchema")}
    return round(len(json.dumps(definicion, ensure_ascii=False)) / 4)


def imprimir(nombre_servidor: str, herramientas: list[dict], con_tokens: bool = False) -> int:
    print(f"Servidor: {nombre_servidor}")
    hallazgos = auditar_catalogo(herramientas)
    if not hallazgos:
        print("  [OK   ] -                        sin hallazgos")
    for x in hallazgos:
        print(f"  [{x.severidad:<5}] {x.herramienta:<24} {x.mensaje}  ({x.regla})")
    if con_tokens:
        total = 0
        print("  Costo de contexto del catálogo (~caracteres/4):")
        for h in herramientas:
            t = tokens_aprox(h)
            total += t
            print(f"    {h.get('name'):<24} ~{t} tokens")
        print(f"    {'TOTAL':<24} ~{total} tokens")
    return 1 if any(x.severidad == "ALTA" for x in hallazgos) else 0


# --------------------------------------------------------------------------- obtención del catálogo
def _a_dict(t) -> dict:
    ann = getattr(t, "annotations", None)
    return {
        "name": t.name,
        "description": t.description or "",
        "input_schema": getattr(t, "input_schema", None) or getattr(t, "inputSchema", None) or {},
        "output_schema": getattr(t, "output_schema", None) or getattr(t, "outputSchema", None),
        "annotations": (
            {"readOnlyHint": ann.read_only_hint, "destructiveHint": ann.destructive_hint,
             "idempotentHint": ann.idempotent_hint, "openWorldHint": ann.open_world_hint}
            if ann is not None else None
        ),
    }


async def catalogo_en_proceso(servidor) -> list[dict]:
    from mcp import Client  # SDK oficial (v2): cliente conectado en el mismo proceso

    async with Client(servidor) as c:
        return [_a_dict(t) for t in (await c.list_tools()).tools]


def cargar_servidor_de_archivo(ruta: Path):
    spec = importlib.util.spec_from_file_location(ruta.stem, ruta)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ruta.parent))
    spec.loader.exec_module(mod)  # ejecuta el módulo (no el bloque __main__): no arranca el servidor
    return mod.mcp


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modulo", help="archivo .py con un objeto 'mcp' (servidor a auditar)")
    ap.add_argument("--json", help="catálogo exportado como lista JSON de herramientas")
    ap.add_argument("--tokens", action="store_true", help="mostrar el costo de contexto")
    a = ap.parse_args()
    if a.json:
        herramientas = json.loads(Path(a.json).read_text(encoding="utf-8"))
        return imprimir(Path(a.json).stem, herramientas, a.tokens)
    ruta = Path(a.modulo) if a.modulo else Path(__file__).resolve().parents[1] / "servidor_mcp" / "ecorecicla_mcp.py"
    servidor = cargar_servidor_de_archivo(ruta.resolve())
    herramientas = asyncio.run(catalogo_en_proceso(servidor))
    return imprimir(getattr(servidor, "name", ruta.stem), herramientas, a.tokens)


if __name__ == "__main__":
    sys.exit(main())
