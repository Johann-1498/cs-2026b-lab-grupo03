"""Pruebas del banco ciego y de las métricas de concordancia."""
import json

from evaluacion.evals.juez.concordancia import comparar, kappa_cuadratica
from evaluacion.scripts.preparar_juicio import preparar_juicio


def test_kappa_cuadratica_es_uno_con_acuerdo_perfecto():
    assert kappa_cuadratica([1, 3, 5], [1, 3, 5]) == 1.0


def test_kappa_de_los_dos_docentes_del_recurso_es_087():
    docente_a = [5, 5, 4, 4, 5, 1, 5, 5, 4, 5, 5, 4]
    docente_b = [5, 4, 4, 5, 5, 1, 5, 5, 3, 4, 5, 4]

    assert round(kappa_cuadratica(docente_a, docente_b), 2) == 0.87


def test_comparar_reporta_desacuerdos_y_kappa_sin_el_mayor():
    items = [
        {"id": "I01", "juez": 5, "integrante_a": 1},
        {"id": "I02", "juez": 4, "integrante_a": 4},
        {"id": "I03", "juez": 3, "integrante_a": 3},
    ]

    resultado = comparar(items, "juez", "integrante_a")

    assert resultado["desacuerdos_ge_2"] == [{"id": "I01", "diferencia": 4}]
    assert resultado["excluido_mayor_desacuerdo"] == "I01"
    assert resultado["kappa_sin_mayor_desacuerdo"] == 1.0


def test_preparar_juicio_genera_17_items_ciegos_y_calificaciones_vacias(tmp_path):
    preparar_juicio(tmp_path)
    items = json.loads((tmp_path / "items.json").read_text(encoding="utf-8"))["items"]
    origen = json.loads((tmp_path / "claves_origen.json").read_text(encoding="utf-8"))
    calificaciones = json.loads(
        (tmp_path / "calificaciones.json").read_text(encoding="utf-8")
    )["items"]

    assert len(items) == len(origen["items"]) == len(calificaciones) == 17
    assert all(set(item) == {"id", "pregunta", "evidencia", "respuesta"} for item in items)
    assert all(
        fila[campo] is None
        for fila in calificaciones
        for campo in ("juez", "integrante_a", "integrante_b")
    )
    assert (tmp_path / "prompt_juez.txt").exists()
    assert (tmp_path / "hoja_calificacion.md").exists()


def test_preparar_juicio_usa_evidencia_real_de_reportes_y_orden_reproducible(tmp_path):
    primera = tmp_path / "primera"
    segunda = tmp_path / "segunda"
    preparar_juicio(primera)
    preparar_juicio(segunda)
    items_a = json.loads((primera / "items.json").read_text(encoding="utf-8"))["items"]
    items_b = json.loads((segunda / "items.json").read_text(encoding="utf-8"))["items"]
    claves = json.loads(
        (primera / "claves_origen.json").read_text(encoding="utf-8")
    )["items"]

    assert items_a == items_b
    assert any(
        "puntos_usuario" in json.dumps(item["evidencia"], ensure_ascii=False)
        and "50" in json.dumps(item["evidencia"], ensure_ascii=False)
        for item, clave in zip(items_a, claves)
        if clave.get("caso") == "F1"
    )
