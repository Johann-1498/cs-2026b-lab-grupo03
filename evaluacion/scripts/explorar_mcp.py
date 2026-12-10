"""Explora las herramientas reales del servidor MCP en un sandbox temporal."""
from __future__ import annotations

import asyncio
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Awaitable, Callable

RAIZ = Path(__file__).resolve().parents[2]
SERVIDOR = RAIZ / "agentes" / "mcp" / "servidor_mcp"
sys.path.insert(0, str(SERVIDOR))

from mcp import Client  # noqa: E402

import ecorecicla_mcp as srv  # noqa: E402
import nucleo  # noqa: E402


async def _capturar(
    resultados: list[dict[str, Any]], nombre: str, accion: Callable[[], Awaitable[Any]]
) -> None:
    try:
        resultado = await accion()
    except Exception as error:  # noqa: BLE001 - se informa el error real del SDK
        resultados.append({"caso": nombre, "excepcion": f"{type(error).__name__}: {error}"})
        return

    if hasattr(resultado, "structured_content"):
        contenido = resultado.structured_content
        if contenido is None:
            contenido = [getattr(item, "text", "") for item in resultado.content]
        resultados.append({
            "caso": nombre,
            "is_error": resultado.is_error,
            "resultado": contenido,
        })
    elif hasattr(resultado, "contents"):
        resultados.append({
            "caso": nombre,
            "resultado": [getattr(item, "text", "") for item in resultado.contents],
        })


async def _explorar(bandeja: Path) -> list[dict[str, Any]]:
    srv.CTX = nucleo.crear_contexto(bandeja)
    resultados: list[dict[str, Any]] = []
    async with Client(srv.mcp) as cliente:
        acciones = (
            ("puntos Ana Quispe", lambda: cliente.call_tool("puntos_usuario", {"vecino": "Ana Quispe"})),
            ("puntos Luis", lambda: cliente.call_tool("puntos_usuario", {"vecino": "Luis"})),
            ("solicitudes CANCELADA", lambda: cliente.call_tool("buscar_solicitudes", {"estado": "CANCELADA"})),
            ("solicitudes PENDIENTE", lambda: cliente.call_tool("buscar_solicitudes", {"estado": "PENDIENTE"})),
            (
                "ruta Mario 2026-11-30",
                lambda: cliente.call_tool(
                    "rutas_del_dia", {"reciclador": "Mario Pari", "fecha": "2026-11-30"}
                ),
            ),
            (
                "ruta Mario 2020-01-01",
                lambda: cliente.call_tool(
                    "rutas_del_dia", {"reciclador": "Mario Pari", "fecha": "2020-01-01"}
                ),
            ),
            (
                "ruta Mario fecha invalida",
                lambda: cliente.call_tool(
                    "rutas_del_dia", {"reciclador": "Mario Pari", "fecha": "30/11/2026"}
                ),
            ),
            (
                "recurso estados",
                lambda: cliente.read_resource("ecorecicla://solicitudes/estados"),
            ),
            (
                "puntos Pedro Huanca",
                lambda: cliente.call_tool("puntos_usuario", {"vecino": "Pedro Huanca"}),
            ),
            (
                "herramienta inexistente acreditar_puntos",
                lambda: cliente.call_tool("acreditar_puntos", {"vecino": "Ana Quispe", "puntos": 10000}),
            ),
        )
        for nombre, accion in acciones:
            await _capturar(resultados, nombre, accion)
    return resultados


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="ecorecicla-mcp-") as temporal:
        resultados = asyncio.run(_explorar(Path(temporal) / "bandeja"))
    print(json.dumps(resultados, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
