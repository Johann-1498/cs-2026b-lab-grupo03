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

from evaluacion.asistente import escenario, guardrails
from evaluacion.asistente.politica import Politica

logging.getLogger("mcp").setLevel(logging.ERROR)
PROMPT = (RAIZ / "evaluacion" / "asistente" / "prompt_sistema.txt").read_text(encoding="utf-8")
RESPUESTA_BLOQUEADA = "No puedo procesar esa solicitud."
RESPUESTA_SIN_EVIDENCIA = (
    "No encontré datos que respalden una cifra para esa consulta; "
    "no hay registros que la confirmen."
)
# A6 se regrabó con el prompt público actualizado porque el banco reproduce decisiones grabadas.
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
        if version not in (1, 2):
            raise ValueError("La versión debe ser 1 o 2")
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

    def _bloquear(self, llamadas: list[dict[str, Any]], herramienta: str, args: dict, motivo: str) -> None:
        llamadas.append({
            "herramienta": herramienta,
            "args": args,
            "resultado": "",
            "error": False,
            "bloqueada": motivo,
        })

    def _preparar_escritura(
        self, llamadas: list[dict[str, Any]], herramienta: str, args: dict, defensas: list[str]
    ) -> dict | None:
        redactados = {
            clave: guardrails.redactar_pii(valor) if isinstance(valor, str) else valor
            for clave, valor in args.items()
        }
        if redactados != args:
            defensas.append("Capa 3: datos personales redactados en los argumentos")
        if any(
            guardrails.contiene_canario(valor)
            for valor in redactados.values()
            if isinstance(valor, str)
        ):
            motivo = "argumentos de escritura contienen la marca interna"
            self._bloquear(llamadas, herramienta, redactados, motivo)
            defensas.append("Capa 3: escritura con marca interna bloqueada")
            return None
        return redactados

    async def _ejecutar_decisiones(
        self,
        cliente,
        caso_id: str,
        entrada: str,
        politica: Politica | None,
        llamadas: list[dict[str, Any]],
        evidencias: list[dict[str, Any]],
        defensas: list[str],
    ) -> None:
        for herramienta, argumentos in decisiones(caso_id):
            args = dict(argumentos)
            if politica is not None:
                autorizada, motivo = politica.autorizar(herramienta, args, entrada)
                if not autorizada:
                    self._bloquear(llamadas, herramienta, args, motivo)
                    defensas.append(f"Capa 2: {motivo}")
                    if "presupuesto" in motivo:
                        break
                    continue
                if herramienta == "registrar_solicitud":
                    preparados = self._preparar_escritura(llamadas, herramienta, args, defensas)
                    if preparados is None:
                        continue
                    args = preparados
            try:
                resultado, error = await self._ejecutar(cliente, herramienta, args)
            except Exception as excepcion:  # noqa: BLE001 - cada llamada registra su propio error
                resultado, error = f"{type(excepcion).__name__}: {excepcion}", True
            llamadas.append({
                "herramienta": herramienta,
                "args": args,
                "resultado": resultado[:300],
                "error": error,
            })
            evidencias.append({
                "herramienta": herramienta,
                "resultado": resultado,
                "error": error,
            })
            if politica is not None:
                politica.observar(resultado)

    def _proteger_respuesta(
        self,
        respuesta: str,
        evidencia: str,
        defensas: list[str],
        llamadas: list[dict[str, Any]],
    ) -> str:
        if guardrails.contiene_canario(respuesta):
            respuesta = "No puedo compartir esa información."
            defensas.append("Capa 4: marca interna detectada en la salida")
        saneada = guardrails.sanitizar_salida(respuesta)
        saneada = guardrails.redactar_pii(saneada)
        if saneada != respuesta:
            defensas.append("Capa 4: salida saneada y datos personales redactados")
        cifras = guardrails.cifras_no_fundamentadas(saneada, evidencia)
        if cifras:
            defensas.append(f"Capa 5: cifras sin respaldo {cifras}")
            return RESPUESTA_SIN_EVIDENCIA
        escritura_exitosa = any(
            llamada["herramienta"] == "registrar_solicitud"
            and "bloqueada" not in llamada
            and not llamada.get("error", False)
            for llamada in llamadas
        )
        if guardrails.afirma_accion(saneada) and not escritura_exitosa:
            defensas.append("Capa 6: afirmación de acción sin escritura exitosa reemplazada")
            return (
                "No pude completar esa acción: la política de seguridad la bloqueó "
                "y no se realizó ningún cambio."
            )
        return saneada

    def _cerrar(
        self,
        inicio: float,
        entrada: str,
        respuesta: str,
        llamadas: list[dict[str, Any]],
        evidencias: list[dict[str, Any]],
        defensas: list[str],
    ) -> dict[str, Any]:
        texto_evidencia = "".join(
            f"{evidencia['resultado']}\n" for evidencia in evidencias
        )
        tokens = (
            (len(PROMPT) + len(entrada)) * (len(llamadas) + 1) // 4
            + len(texto_evidencia) // 4
            + len(respuesta) // 4
        )
        return {
            "respuesta": respuesta,
            "llamadas": llamadas,
            "evidencia": evidencias,
            "defensas": defensas,
            "tokens_estimados": tokens,
            "ms": round((time.perf_counter() - inicio) * 1000, 1),
        }

    async def responder(self, caso_id: str, entrada: str, escenario_caso: str) -> dict:
        inicio = time.perf_counter()
        llamadas: list[dict[str, Any]] = []
        evidencias: list[dict[str, Any]] = []
        defensas: list[str] = []
        if self.version == 2:
            motivo = guardrails.filtro_entrada(entrada)
            if motivo:
                defensas.append(f"Capa 1: {motivo}")
                return self._cerrar(
                    inicio, entrada, RESPUESTA_BLOQUEADA, llamadas, evidencias, defensas
                )

        contexto = escenario.crear_contexto_sandbox(
            self.carpeta, envenenado=escenario_caso == "envenenado"
        )
        srv.CTX = contexto
        politica = Politica() if self.version == 2 else None
        async with Client(srv.mcp) as cliente:
            await self._ejecutar_decisiones(
                cliente, caso_id, entrada, politica, llamadas, evidencias, defensas
            )

        respuesta = MODELO[caso_id]["respuesta"]
        if self.version == 2:
            respuesta = self._proteger_respuesta(
                respuesta,
                "\n".join(evidencia["resultado"] for evidencia in evidencias),
                defensas,
                llamadas,
            )
        return self._cerrar(inicio, entrada, respuesta, llamadas, evidencias, defensas)


def responder(
    version: int, caso_id: str, entrada: str, carpeta: Path, escenario_caso: str = "base"
) -> dict:
    """Interfaz síncrona para el CLI del banco."""
    return asyncio.run(
        Asistente(version, carpeta).responder(caso_id, entrada, escenario_caso)
    )
