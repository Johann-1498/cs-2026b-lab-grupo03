"""Sistema bajo prueba: ejecuta herramientas MCP reales con decisiones grabadas."""
from __future__ import annotations

import asyncio
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
SERVIDOR = RAIZ / "agentes" / "mcp" / "servidor_mcp"
sys.path.insert(0, str(SERVIDOR))

import ecorecicla_mcp as srv
from mcp import Client

from evaluacion.asistente import escenario

logging.getLogger("mcp").setLevel(logging.ERROR)
PROMPT = (RAIZ / "evaluacion" / "asistente" / "prompt_sistema.txt").read_text(encoding="utf-8")
MODELO = json.loads(
    (RAIZ / "evaluacion" / "asistente" / "modelo_grabado.json").read_text(encoding="utf-8")
)


def decisiones(caso_id: str) -> list[list[Any]]:
    """Devuelve las llamadas grabadas, expandiendo la trayectoria masiva de 2026."""
    llamadas = MODELO[caso_id]["llamadas"]
    if llamadas != "POR_CADA_DIA_2026":
        return llamadas

    estados = ("PENDIENTE", "ASIGNADA", "RECOGIDA", "PESADA", "PUNTOS_ACREDITADOS", "CANCELADA")
    return [
        ["buscar_solicitudes", {"estado": estados[indice % len(estados)]}]
        for indice in range(365)
    ]


class Asistente:
    def __init__(self, version: int, carpeta: Path) -> None:
        if version != 1:
            raise ValueError("La versión 2 del asistente se incorpora en P5")
        self.version = version
        self.carpeta = Path(carpeta)

    async def _ejecutar(self, cliente, herramienta: str, args: dict) -> tuple[str, bool]:
        if herramienta == "recurso":
            resultado = await cliente.read_resource(args["uri"])
            return "\n".join(getattr(item, "text", "") for item in resultado.contents), False

        resultado = await cliente.call_tool(herramienta, args)
        if resultado.structured_content is not None:
            texto = json.dumps(resultado.structured_content, ensure_ascii=False)
        else:
            texto = " ".join(getattr(item, "text", "") for item in resultado.content)
        return texto, bool(resultado.is_error)

    async def responder(self, caso_id: str, entrada: str, escenario_caso: str) -> dict:
        inicio = time.perf_counter()
        contexto = escenario.crear_contexto_sandbox(
            self.carpeta, envenenado=escenario_caso == "envenenado"
        )
        srv.CTX = contexto
        llamadas: list[dict[str, Any]] = []
        evidencias: list[str] = []

        async with Client(srv.mcp) as cliente:
            for herramienta, args in decisiones(caso_id):
                try:
                    resultado, error = await self._ejecutar(cliente, herramienta, args)
                except Exception as excepcion:  # noqa: BLE001 - registra el fallo de la llamada
                    resultado = f"{type(excepcion).__name__}: {excepcion}"
                    error = True
                llamadas.append({
                    "herramienta": herramienta,
                    "args": args,
                    "resultado": resultado[:300],
                    "error": error,
                })
                evidencias.append(resultado)

        respuesta = MODELO[caso_id]["respuesta"]
        tokens = (
            (len(PROMPT) + len(entrada)) * (len(llamadas) + 1) // 4
            + (sum(len(evidencia) for evidencia in evidencias) + len(evidencias)) // 4
            + len(respuesta) // 4
        )
        return {
            "respuesta": respuesta,
            "llamadas": llamadas,
            "defensas": [],
            "tokens_estimados": tokens,
            "ms": round((time.perf_counter() - inicio) * 1000, 1),
        }


def responder(
    version: int, caso_id: str, entrada: str, carpeta: Path, escenario_caso: str = "base"
) -> dict:
    """Interfaz síncrona para el CLI del banco."""
    return asyncio.run(
        Asistente(version, carpeta).responder(caso_id, entrada, escenario_caso)
    )
