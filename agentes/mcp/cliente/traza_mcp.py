"""Traza JSON-RPC -> diagrama de secuencia Mermaid + métricas (Lab 11, E6).

Lee trazas/mcp_trafico.jsonl (generado por espia.py) y produce:
  - trazas/secuencia.mmd     diagrama de secuencia (renderice con mermaid-cli: mmdc -i ... -o ...png)
  - trazas/metricas.json     mensajes, bytes, latencia por método y tokens del catálogo
  - una tabla de métricas en pantalla

Uso:
  python cliente/traza_mcp.py
  python cliente/traza_mcp.py --traza trazas/mcp_trafico.jsonl --salida trazas
Tokens del catálogo: aproximación caracteres/4 sobre la respuesta de tools/list (mismo criterio en
todas las mediciones, de modo que el antes/después de la optimización sea comparable).
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "trazas"


def leer(ruta: Path) -> list[dict]:
    mensajes = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        reg = json.loads(linea)
        try:
            msg = json.loads(reg["linea"])
        except json.JSONDecodeError:
            continue  # línea que no es JSON-RPC (ruido): se ignora
        reg["msg"] = msg
        reg["bytes"] = len(reg["linea"].encode("utf-8")) + 1
        mensajes.append(reg)
    return mensajes


def _resumen_resultado(msg: dict) -> str:
    if "error" in msg:
        return f"error JSON-RPC {msg['error'].get('code', '')}"
    r = msg.get("result") or {}
    if r.get("isError"):
        return "isError=true"
    return f"resultado (resultType={r['resultType']})" if "resultType" in r else "resultado"


def _detalle_peticion(msg: dict) -> str:
    m = msg.get("method", "?")
    p = msg.get("params") or {}
    if m == "tools/call":
        return f"tools/call {p.get('name', '')}"
    if m == "resources/read":
        return f"resources/read {p.get('uri', '')}"
    if m == "prompts/get":
        return f"prompts/get {p.get('name', '')}"
    return m


def construir(mensajes: list[dict]) -> tuple[str, dict]:
    lineas = ["sequenceDiagram", "    participant H as Agente (host MCP)", "    participant S as Servidor MCP"]
    pendientes: dict = {}
    lat: dict[str, list[float]] = defaultdict(list)
    tokens_catalogo = None
    errores = 0
    por_tool: dict[str, int] = {}
    for r in mensajes:
        m = r["msg"]
        if "method" in m and "id" in m and r["dir"] == "c2s":
            pendientes[m["id"]] = (m["method"], r["t"])
            lineas.append(f"    H->>S: {_detalle_peticion(m).replace(':', ' ')}")
        elif "method" in m and r["dir"] == "c2s":
            lineas.append(f"    H-)S: {m['method']}")
        elif "id" in m and ("result" in m or "error" in m):
            metodo, t0 = pendientes.pop(m["id"], ("?", r["t"]))
            lat[metodo].append((r["t"] - t0) * 1000)
            res = m.get("result") or {}
            if "error" in m or res.get("isError"):
                errores += 1
                lineas.append(f"    S--xH: {_resumen_resultado(m)}")
            else:
                lineas.append(f"    S-->>H: {_resumen_resultado(m)}")
            if metodo == "tools/list":
                herramientas = res.get("tools", [])
                tokens_catalogo = round(len(json.dumps(herramientas, ensure_ascii=False)) / 4)
                for h in herramientas:
                    por_tool[h.get("name", "?")] = round(len(json.dumps(h, ensure_ascii=False)) / 4)
    metricas = {
        "mensajes": len(mensajes),
        "bytes": sum(r["bytes"] for r in mensajes),
        "errores": errores,
        "latencia_ms_por_metodo": {
            k: {"llamadas": len(v), "media": round(statistics.mean(v), 2), "max": round(max(v), 2)}
            for k, v in sorted(lat.items())
        },
        "tokens_catalogo_aprox": tokens_catalogo,
        "tokens_por_herramienta": por_tool,
    }
    return "\n".join(lineas) + "\n", metricas


def imprimir(m: dict) -> None:
    print(f"Mensajes JSON-RPC : {m['mensajes']} ({m['bytes']} bytes)")
    print(f"Errores           : {m['errores']}")
    print("Latencia por método:")
    for k, v in m["latencia_ms_por_metodo"].items():
        print(f"  {k:<22} {v['llamadas']} llamada(s)  media {v['media']} ms  máx {v['max']} ms")
    print(f"Catálogo (tokens ~): {m['tokens_catalogo_aprox']}")
    for k, v in m["tokens_por_herramienta"].items():
        print(f"  {k:<24} ~{v}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traza", type=Path, default=BASE / "mcp_trafico.jsonl")
    ap.add_argument("--salida", type=Path, default=BASE)
    a = ap.parse_args()
    if not a.traza.exists():
        print(f"No existe {a.traza}. Genere la traza ejecutando al agente a través de cliente/espia.py", file=sys.stderr)
        return 1
    diagrama, metricas = construir(leer(a.traza))
    a.salida.mkdir(parents=True, exist_ok=True)
    (a.salida / "secuencia.mmd").write_text(diagrama, encoding="utf-8")
    (a.salida / "metricas.json").write_text(json.dumps(metricas, ensure_ascii=False, indent=2), encoding="utf-8")
    imprimir(metricas)
    print(f"\nEscrito: {a.salida / 'secuencia.mmd'} y {a.salida / 'metricas.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
