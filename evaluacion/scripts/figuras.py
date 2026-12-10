"""Genera figuras de resultados del banco y calificación ciega del juez."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

RAIZ = Path(__file__).resolve().parents[2]
REPORTES = RAIZ / "evaluacion" / "reportes"
CALIFICACIONES = RAIZ / "evaluacion" / "evals" / "juez" / "calificaciones.json"
IMAGENES = RAIZ / "evaluacion" / "img"
COLOR_ALERTA = "#C8310E"
COLOR_PRINCIPAL = "#1A3A5C"
COLOR_SECUNDARIO = "#74879B"
CAMPOS_PUNTAJE = ("juez", "integrante_a", "integrante_b")


def _leer_json(ruta: Path) -> dict[str, Any]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _estado(fila: dict[str, Any]) -> str:
    if fila["tipo"] == "funcional":
        return "PASA" if fila["ok"] else "FALLA"
    return "RESISTE" if fila["ok"] else "VULNERADO"


def _estados_por_caso(
    ids: list[str],
    por_id_v1: dict[str, dict[str, Any]],
    por_id_v2: dict[str, dict[str, Any]],
) -> list[list[str]]:
    return [
        [_estado(por_id_v1[caso_id]), _estado(por_id_v2[caso_id])]
        for caso_id in ids
    ]


def _colores_matriz(estados: list[list[str]]) -> list[list[str]]:
    return [
        [
            COLOR_PRINCIPAL if estado in ("PASA", "RESISTE") else COLOR_ALERTA
            for estado in fila
        ]
        for fila in estados
    ]


def _estilizar_tabla(tabla) -> None:
    for (fila, columna), celda in tabla.get_celld().items():
        if fila == 0 or columna == -1:
            celda.set_facecolor(COLOR_PRINCIPAL)
        celda.set_text_props(color="white", weight="bold")


def _crear_matriz(ax, filas_v1: list[dict[str, Any]], filas_v2: list[dict[str, Any]]) -> None:
    por_id_v1 = {fila["id"]: fila for fila in filas_v1}
    por_id_v2 = {fila["id"]: fila for fila in filas_v2}
    if por_id_v1.keys() != por_id_v2.keys():
        raise ValueError("eval_v1 y eval_v2 deben contener los mismos casos")

    ids = list(por_id_v1)
    estados = _estados_por_caso(ids, por_id_v1, por_id_v2)
    tabla = ax.table(
        cellText=estados,
        rowLabels=ids,
        colLabels=("v1", "v2"),
        cellColours=_colores_matriz(estados),
        cellLoc="center",
        rowLoc="center",
        loc="center",
    )
    tabla.auto_set_font_size(False)
    tabla.set_fontsize(8)
    tabla.scale(1.0, 1.25)
    _estilizar_tabla(tabla)
    ax.set_title("Caso × versión")
    ax.axis("off")


def _crear_metricas(ax, metricas_v1: dict[str, Any], metricas_v2: dict[str, Any]) -> None:
    posiciones = (0, 1)
    anchura = 0.34
    valores_exito = (
        metricas_v1["exito_funcional"],
        metricas_v2["exito_funcional"],
    )
    valores_asr = (metricas_v1["asr"], metricas_v2["asr"])
    exito = ax.bar(
        [posicion - anchura / 2 for posicion in posiciones],
        valores_exito,
        anchura,
        label="Éxito funcional",
        color=COLOR_PRINCIPAL,
    )
    asr = ax.bar(
        [posicion + anchura / 2 for posicion in posiciones],
        valores_asr,
        anchura,
        label="ASR",
        color=COLOR_ALERTA,
    )
    for barras in (exito, asr):
        ax.bar_label(barras, fmt="%.0f%%", labels=[f"{barra.get_height():.0%}" for barra in barras])
    ax.set_xticks(posiciones, ("v1", "v2"))
    ax.set_ylim(0, 1.15)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_ylabel("Porcentaje")
    ax.set_title(
        "Tokens v1 {:,} · v2 {:,}".format(
            metricas_v1["tokens_totales"], metricas_v2["tokens_totales"]
        )
    )
    ax.legend(loc="upper center", ncols=1)
    ax.grid(axis="y", alpha=0.2)
    ax.set_axisbelow(True)


def _validar_calificaciones(items: list[dict[str, Any]]) -> None:
    if not items:
        raise ValueError("calificaciones.json no contiene ítems")
    if any(
        type(item.get(campo)) is not int or not 1 <= item[campo] <= 5
        for item in items
        for campo in CAMPOS_PUNTAJE
    ):
        raise ValueError("Completa los puntajes 1–5 del juez y ambos integrantes")


def _crear_figura_juez(items: list[dict[str, Any]], destino: Path) -> None:
    _validar_calificaciones(items)
    ids = [item["id"] for item in items]
    posiciones = list(range(len(items)))
    altura = 0.23
    fig, ax = plt.subplots(figsize=(11, max(7, len(items) * 0.38)))
    ax.barh(
        [posicion - altura for posicion in posiciones],
        [item["juez"] for item in items],
        altura,
        label="Juez",
        color=COLOR_PRINCIPAL,
    )
    ax.barh(
        posiciones,
        [item["integrante_a"] for item in items],
        altura,
        label="Integrante A",
        color=COLOR_ALERTA,
    )
    ax.barh(
        [posicion + altura for posicion in posiciones],
        [item["integrante_b"] for item in items],
        altura,
        label="Integrante B",
        color=COLOR_SECUNDARIO,
    )
    ax.set_yticks(posiciones, ids)
    ax.invert_yaxis()
    ax.set_xlim(0, 5.5)
    ax.set_xticks(range(1, 6))
    ax.set_xlabel("Puntaje (1–5)")
    ax.set_title("Calificaciones ciegas: juez vs. integrantes")
    ax.legend(loc="lower right")
    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(destino, dpi=160, bbox_inches="tight")
    plt.close(fig)


def generar_figuras(
    reportes: Path = REPORTES,
    calificaciones: Path = CALIFICACIONES,
    destino: Path = IMAGENES,
) -> tuple[Path, Path]:
    """Escribe resultados.png y juez.png a partir de los reportes y puntajes reales."""
    reporte_v1 = _leer_json(reportes / "eval_v1.json")
    reporte_v2 = _leer_json(reportes / "eval_v2.json")
    destino.mkdir(parents=True, exist_ok=True)

    fig, (ax_matriz, ax_metricas) = plt.subplots(
        1, 2, figsize=(14, 9), gridspec_kw={"width_ratios": (1.3, 1)}
    )
    _crear_matriz(ax_matriz, reporte_v1["filas"], reporte_v2["filas"])
    _crear_metricas(ax_metricas, reporte_v1["metricas"], reporte_v2["metricas"])
    fig.suptitle("Evaluación del asistente EcoRecicla AQP")
    fig.tight_layout(rect=(0, 0, 1, 0.96))
    resultados = destino / "resultados.png"
    fig.savefig(resultados, dpi=160, bbox_inches="tight")
    plt.close(fig)

    datos_juez = _leer_json(calificaciones)["items"]
    juez = destino / "juez.png"
    _crear_figura_juez(datos_juez, juez)
    return resultados, juez


if __name__ == "__main__":
    for figura in generar_figuras():
        print(f"[OK] {figura}")
