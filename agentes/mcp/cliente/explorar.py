"""Explorador: se conecta al servidor como lo haría un host y muestra lo que descubre (Paso 3).

Uso: python cliente/explorar.py
Conecta en el mismo proceso (Client(servidor)), sin red. El host descubre el catálogo en tiempo
de ejecución: no conoce las herramientas de antemano.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "servidor_mcp"))

from mcp import Client  # noqa: E402

import ecorecicla_mcp as srv  # noqa: E402


async def main() -> None:
    async with Client(srv.mcp) as c:
        print("Servidor: ecorecicla\n")
        print("HERRAMIENTAS (las elige el modelo):")
        for t in (await c.list_tools()).tools:
            ro = t.annotations is not None and t.annotations.read_only_hint
            params = ", ".join((t.input_schema or {}).get("properties", {}))
            print(f"  - {t.name}({params})  [{'solo lectura' if ro else 'ESCRITURA'}]")

        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri}  {r.title or r.name}")
        for r in (await c.list_resource_templates()).resource_templates:
            print(f"  - {r.uri_template}  {r.title or r.name} (plantilla)")

        print("\nPROMPTS (los elige el usuario):")
        for p in (await c.list_prompts()).prompts:
            args = ", ".join(a.name for a in (p.arguments or []))
            print(f"  - {p.name}({args})")

        print("\nPRUEBAS DE USO:")
        r = await c.call_tool("puntos_usuario", {"vecino": "Ana Quispe"})
        print("  puntos_usuario ->", json.dumps(r.structured_content, ensure_ascii=False))
        r = await c.call_tool("buscar_solicitudes", {"estado": "ENVIADO"})
        print(f"  buscar_solicitudes(ENVIADO) -> is_error = {r.is_error} | {r.content[0].text[:110]}")
        r = await c.read_resource("ecorecicla://adr/001")
        print("  read_resource(adr/001) ->", r.contents[0].text.splitlines()[0])
        p = await c.get_prompt("reporte_distrital", {"distrito": "Cayma"})
        print("  get_prompt(reporte_distrital) ->", p.messages[0].content.text[:70], "…")


if __name__ == "__main__":
    asyncio.run(main())
