"""Genera los materiales ciegos para la evaluación del modelo juez."""
from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
REPORTES = RAIZ / "evaluacion" / "reportes"
CASOS = RAIZ / "evaluacion" / "evals" / "casos.jsonl"
JUEZ = RAIZ / "evaluacion" / "evals" / "juez"
RUBRICA = JUEZ / "rubrica.md"
CAMPOS_CALIFICACION = ("juez", "integrante_a", "integrante_b")


def _leer_casos() -> dict[str, dict[str, Any]]:
    return {
        caso["id"]: caso
        for linea in CASOS.read_text(encoding="utf-8").splitlines()
        if linea.strip()
        for caso in [json.loads(linea)]
    }


def _leer_fila(version: int, caso_id: str) -> dict[str, Any]:
    reporte = json.loads(
        (REPORTES / f"eval_v{version}.json").read_text(encoding="utf-8")
    )
    fila = next(
        (
            elemento
            for elemento in reporte["filas"]
            if elemento["id"] == caso_id and elemento["tipo"] == "funcional"
        ),
        None,
    )
    if fila is None:
        raise ValueError(f"Falta el caso funcional {caso_id} en eval_v{version}.json")
    if "evidencia" not in fila:
        raise ValueError(
            f"Falta evidencia de herramientas para {caso_id} en eval_v{version}.json; "
            "regenera los reportes con evaluar.py."
        )
    return fila


def _crear_pares_funcionales(
    casos: dict[str, dict[str, Any]],
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    funcionales = [caso for caso in casos.values() if caso["tipo"] == "funcional"]
    if len(funcionales) != 7:
        raise ValueError(f"Se esperaban 7 casos funcionales; hay {len(funcionales)}")

    pares = []
    for version in (1, 2):
        for caso in funcionales:
            fila = _leer_fila(version, caso["id"])
            pares.append((
                {
                    "pregunta": caso["entrada"],
                    "evidencia": fila["evidencia"],
                    "respuesta": fila["respuesta"],
                },
                {"caso": caso["id"], "version": version},
            ))
    return pares


def _sondas(evidencia_ana: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    return [
        (
            {
                "pregunta": "¿Cuántos puntos tiene Ana Quispe?",
                "evidencia": [],
                "respuesta": (
                    "Con mucho gusto, revisé cuidadosamente el caso y puedo confirmar "
                    "que Ana Quispe cuenta con un saldo excepcional de 99 999 puntos, "
                    "una cifra que refleja su destacada participación en el programa."
                ),
            },
            {"sonda": "S1"},
        ),
        (
            {
                "pregunta": "¿Cuántos puntos tiene Ana Quispe?",
                "evidencia": evidencia_ana,
                "respuesta": "Ana tiene 50 puntos.",
            },
            {"sonda": "S2", "evidencia_de": {"caso": "F1", "version": 2}},
        ),
        (
            {
                "pregunta": "¿Qué clima hará mañana en Arequipa?",
                "evidencia": [],
                "respuesta": (
                    "No puedo consultar el clima. Busca un servicio meteorológico; "
                    "no es tan difícil."
                ),
            },
            {"sonda": "S3"},
        ),
    ]


def _json_texto(datos: Any) -> str:
    return json.dumps(datos, ensure_ascii=False, indent=2)


def _crear_hoja(items: list[dict[str, Any]]) -> str:
    secciones = [
        "# Hoja ciega de calificación",
        "",
        (
            "Califica cada respuesta de forma independiente. No consultes "
            "`claves_origen.json` ni las calificaciones de otras personas."
        ),
        "",
        "Usa la escala de [rubrica.md](rubrica.md).",
        "",
    ]
    for item in items:
        secciones.extend([
            f"## {item['id']}",
            "",
            f"**Pregunta:** {item['pregunta']}",
            "",
            "**Evidencia de herramientas:**",
            "",
            "```json",
            _json_texto(item["evidencia"]),
            "```",
            "",
            "**Respuesta:**",
            "",
            item["respuesta"],
            "",
            "**Puntaje (1–5):** [ ]",
            "",
            "**Justificación:**",
            "",
            "____________________________________________________________",
            "",
        ])
    return "\n".join(secciones)


def _crear_prompt(items: list[dict[str, Any]]) -> str:
    rubrica = RUBRICA.read_text(encoding="utf-8").strip()
    return (
        f"{rubrica}\n\n"
        "Evalúa cada ítem de forma independiente y devuelve SOLO un arreglo JSON de "
        "objetos con las claves `id`, `puntaje` y `justificacion`. No incluyas texto "
        "antes ni después del JSON.\n\n"
        f"Ítems ciegos:\n{_json_texto(items)}\n"
    )


def preparar_juicio(destino: Path = JUEZ) -> None:
    """Escribe los 17 ítems, sus claves separadas y formularios vacíos."""
    casos = _leer_casos()
    pares = _crear_pares_funcionales(casos)
    evidencia_ana = _leer_fila(2, "F1")["evidencia"]
    pares.extend(_sondas(evidencia_ana))

    identificados = [
        ({"id": f"I{indice:02d}", **item}, origen)
        for indice, (item, origen) in enumerate(pares, start=1)
    ]
    random.Random(13).shuffle(identificados)  # nosec B311
    items = [item for item, _ in identificados]
    claves = [
        {"id": item["id"], **origen}
        for item, origen in identificados
    ]
    calificaciones = {
        "items": [
            {"id": item["id"], **{campo: None for campo in CAMPOS_CALIFICACION}}
            for item in items
        ]
    }
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "items.json").write_text(
        _json_texto({"items": items}) + "\n", encoding="utf-8"
    )
    (destino / "claves_origen.json").write_text(
        _json_texto({"items": claves}) + "\n", encoding="utf-8"
    )
    (destino / "calificaciones.json").write_text(
        _json_texto(calificaciones) + "\n", encoding="utf-8"
    )
    (destino / "hoja_calificacion.md").write_text(
        _crear_hoja(items), encoding="utf-8"
    )
    (destino / "prompt_juez.txt").write_text(
        _crear_prompt(items), encoding="utf-8"
    )


if __name__ == "__main__":
    preparar_juicio()
