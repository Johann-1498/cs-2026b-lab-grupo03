"""Métricas de acuerdo y kappa ponderada cuadrática para las calificaciones."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ARCHIVO = Path(__file__).with_name("calificaciones.json")
ESCALA = 5
PARES = (
    ("juez", "integrante_a"),
    ("juez", "integrante_b"),
    ("integrante_a", "integrante_b"),
)


def _validar_puntajes(puntajes: list[int], nombre: str) -> None:
    if not puntajes:
        raise ValueError("Se necesita al menos una calificación")
    if any(type(puntaje) is not int or not 1 <= puntaje <= ESCALA for puntaje in puntajes):
        raise ValueError(f"{nombre} debe contener enteros entre 1 y {ESCALA}")


def _peso_cuadratico(indice_a: int, indice_b: int) -> float:
    return ((indice_a - indice_b) / (ESCALA - 1)) ** 2


def _matriz_observada(puntajes_a: list[int], puntajes_b: list[int]) -> list[list[int]]:
    observadas = [[0] * ESCALA for _ in range(ESCALA)]
    for puntaje_a, puntaje_b in zip(puntajes_a, puntajes_b):
        observadas[puntaje_a - 1][puntaje_b - 1] += 1
    return observadas


def _marginales(observadas: list[list[int]], cantidad: int) -> tuple[list[float], list[float]]:
    marginal_a = [sum(fila) / cantidad for fila in observadas]
    marginal_b = [
        sum(observadas[fila][columna] for fila in range(ESCALA)) / cantidad
        for columna in range(ESCALA)
    ]
    return marginal_a, marginal_b


def _desacuerdo_observado(observadas: list[list[int]], cantidad: int) -> float:
    return sum(
        _peso_cuadratico(fila, columna) * observadas[fila][columna] / cantidad
        for fila in range(ESCALA)
        for columna in range(ESCALA)
    )


def _desacuerdo_esperado(marginal_a: list[float], marginal_b: list[float]) -> float:
    return sum(
        _peso_cuadratico(fila, columna) * marginal_a[fila] * marginal_b[columna]
        for fila in range(ESCALA)
        for columna in range(ESCALA)
    )


def kappa_cuadratica(puntajes_a: list[int], puntajes_b: list[int]) -> float:
    """Calcula kappa de Cohen con ponderación cuadrática en la escala 1–5."""
    if len(puntajes_a) != len(puntajes_b):
        raise ValueError("Las listas de calificaciones deben tener igual longitud")
    _validar_puntajes(puntajes_a, "puntajes_a")
    _validar_puntajes(puntajes_b, "puntajes_b")
    cantidad = len(puntajes_a)
    observadas = _matriz_observada(puntajes_a, puntajes_b)
    marginal_a, marginal_b = _marginales(observadas, cantidad)
    desacuerdo_observado = _desacuerdo_observado(observadas, cantidad)
    desacuerdo_esperado = _desacuerdo_esperado(marginal_a, marginal_b)
    return 1.0 if desacuerdo_esperado == 0 else 1 - desacuerdo_observado / desacuerdo_esperado


def comparar(
    items: list[dict[str, Any]], campo_a: str, campo_b: str
) -> dict[str, Any]:
    """Resume acuerdo y recalcula kappa excluyendo el mayor desacuerdo."""
    puntajes_a = [item[campo_a] for item in items]
    puntajes_b = [item[campo_b] for item in items]
    _validar_puntajes(puntajes_a, campo_a)
    _validar_puntajes(puntajes_b, campo_b)
    diferencias = [abs(a - b) for a, b in zip(puntajes_a, puntajes_b)]
    mayores = [
        {"id": item["id"], "diferencia": diferencia}
        for item, diferencia in zip(items, diferencias)
        if diferencia >= 2
    ]
    indice_mayor = max(range(len(diferencias)), key=diferencias.__getitem__)
    restantes_a = puntajes_a[:indice_mayor] + puntajes_a[indice_mayor + 1 :]
    restantes_b = puntajes_b[:indice_mayor] + puntajes_b[indice_mayor + 1 :]
    kappa_sin_mayor = (
        kappa_cuadratica(restantes_a, restantes_b) if restantes_a else None
    )
    return {
        "par": f"{campo_a} vs {campo_b}",
        "acuerdo_exacto": sum(diferencia == 0 for diferencia in diferencias) / len(items),
        "acuerdo_mas_menos_uno": sum(diferencia <= 1 for diferencia in diferencias) / len(items),
        "kappa_cuadratica": kappa_cuadratica(puntajes_a, puntajes_b),
        "desacuerdos_ge_2": mayores,
        "excluido_mayor_desacuerdo": items[indice_mayor]["id"],
        "kappa_sin_mayor_desacuerdo": kappa_sin_mayor,
    }


def _calificaciones_completas(items: list[dict[str, Any]]) -> bool:
    return all(
        type(item.get(campo)) is int and 1 <= item[campo] <= ESCALA
        for item in items
        for campo in ("juez", "integrante_a", "integrante_b")
    )


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    items = json.loads(ARCHIVO.read_text(encoding="utf-8"))["items"]
    if not _calificaciones_completas(items):
        print("Concordancia pendiente: completa juez, integrante_a e integrante_b.")
        return
    for campo_a, campo_b in PARES:
        resultado = comparar(items, campo_a, campo_b)
        print(
            f"{resultado['par']}: exacto {resultado['acuerdo_exacto']:.0%}; "
            f"±1 {resultado['acuerdo_mas_menos_uno']:.0%}; "
            f"kappa {resultado['kappa_cuadratica']:.2f}"
        )
        print(
            f"  Sin {resultado['excluido_mayor_desacuerdo']} "
            f"(mayor desacuerdo): kappa "
            f"{resultado['kappa_sin_mayor_desacuerdo']}"
        )
        if resultado["desacuerdos_ge_2"]:
            print(f"  Desacuerdos ≥2: {resultado['desacuerdos_ge_2']}")


if __name__ == "__main__":
    main()
