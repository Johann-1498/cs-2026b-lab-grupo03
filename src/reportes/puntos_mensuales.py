"""Cálculo y exportación mensual de puntos vecinales (HU-15)."""
import csv
import io

PREFIJOS_CSV_PELIGROSOS = ("=", "+", "-", "@")
ESTADOS_VALIDOS = {"COMPLETADA"}


def _sanear_celda(valor: str) -> str:
    """Previene CSV Injection anteponiendo apóstrofo según guía OWASP."""
    return f"'{valor}" if valor.startswith(PREFIJOS_CSV_PELIGROSOS) else valor


def calcular_puntos_mensuales(
    entregas: list[dict],
    tarifas_distrito: dict[str, float],
    anio: int,
    mes: int,
) -> dict[str, float]:
    """Calcula puntos por vecino filtrando estado COMPLETADA y evitando IDs duplicados."""
    ids_procesados: set[str] = set()
    puntos_vecino: dict[str, float] = {}

    for e in entregas:
        if e.get("estado") not in ESTADOS_VALIDOS:
            continue
        if e.get("kg", 0) <= 0:
            continue
        fecha = e.get("fecha")
        if not fecha or fecha.year != anio or fecha.month != mes:
            continue
        entrega_id = e.get("id")
        if not entrega_id or entrega_id in ids_procesados:
            continue

        ids_procesados.add(entrega_id)
        factor = tarifas_distrito.get(e.get("distrito", ""), 1.0)
        vecino = e["vecino"]
        puntos_vecino[vecino] = puntos_vecino.get(vecino, 0.0) + (e["kg"] * factor)

    return puntos_vecino


def exportar_resumen_csv(puntos_vecino: dict[str, float]) -> str:
    """Genera reporte CSV delimitado por punto y coma con BOM UTF-8 y sanitización."""
    buffer = io.StringIO()
    buffer.write("\ufeff")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\n")
    writer.writerow(["vecino", "puntos_acumulados"])
    for vecino, pts in sorted(puntos_vecino.items(), key=lambda x: x[1], reverse=True):
        writer.writerow([_sanear_celda(vecino), f"{pts:.2f}"])
    return buffer.getvalue()
