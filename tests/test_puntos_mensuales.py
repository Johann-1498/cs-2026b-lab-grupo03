from datetime import date

import pytest

from src.reportes.puntos_mensuales import calcular_puntos_mensuales, exportar_resumen_csv


def test_calculo_puntos_mensual_sin_duplicados():
    entregas = [
        {"id": "ENT-01", "vecino": "Ana", "distrito": "Cayma", "kg": 5.0, "estado": "COMPLETADA", "fecha": date(2026, 11, 5)},
        {"id": "ENT-01", "vecino": "Ana", "distrito": "Cayma", "kg": 5.0, "estado": "COMPLETADA", "fecha": date(2026, 11, 5)},
        {"id": "ENT-02", "vecino": "Ana", "distrito": "Cayma", "kg": 3.5, "estado": "COMPLETADA", "fecha": date(2026, 11, 12)},
        {"id": "ENT-03", "vecino": "Ana", "distrito": "Cayma", "kg": 10.0, "estado": "CANCELADA", "fecha": date(2026, 11, 15)},
    ]
    tarifas = {"Cayma": 2.0}
    assert calcular_puntos_mensuales(entregas, tarifas, 2026, 11) == {"Ana": 17.0}


def test_exclusion_canceladas_pendientes_y_kg_negativo():
    entregas = [
        {"id": "ENT-10", "vecino": "Luis", "distrito": "Cayma", "kg": 10.0, "estado": "CANCELADA", "fecha": date(2026, 11, 1)},
        {"id": "ENT-11", "vecino": "Luis", "distrito": "Cayma", "kg": 8.0, "estado": "PENDIENTE", "fecha": date(2026, 11, 2)},
        {"id": "ENT-12", "vecino": "Luis", "distrito": "Cayma", "kg": -5.0, "estado": "COMPLETADA", "fecha": date(2026, 11, 3)},
    ]
    assert calcular_puntos_mensuales(entregas, {"Cayma": 2.0}, 2026, 11) == {}


def test_orden_descendente_puntos():
    resumen = {"Bruno": 10.0, "Ana": 25.0, "Carlos": 15.0}
    csv_texto = exportar_resumen_csv(resumen)
    assert csv_texto.startswith("\ufeff")
    lineas = csv_texto.lstrip("\ufeff").strip().splitlines()
    assert lineas == [
        "vecino;puntos_acumulados",
        "Ana;25.00",
        "Carlos;15.00",
        "Bruno;10.00",
    ]


@pytest.mark.parametrize("nombre_malicioso", ["=SUMA(A1:A5)", "+51999888777", "-10+20", "@HYPERLINK('http://evil')"])
def test_proteccion_inyeccion_csv(nombre_malicioso):
    resumen = {nombre_malicioso: 25.0}
    csv_texto = exportar_resumen_csv(resumen)
    assert f"'{nombre_malicioso};25.00" in csv_texto
