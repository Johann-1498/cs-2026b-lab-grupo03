import json
from zipfile import ZipFile

from evaluacion.scripts.empaquetar_informe import (
    crear_zip,
    listar_faltantes,
    verificar_calificaciones,
    verificar_marcadores,
)


def test_listar_faltantes_detecta_un_entregable_ausente(tmp_path):
    faltantes = listar_faltantes(tmp_path)

    assert "evaluacion/amenazas.md" in faltantes


def test_verificar_marcadores_informa_archivo_y_linea(tmp_path):
    (tmp_path / "README.md").write_text(
        "Sección\n<COMPLETAR: revisión del equipo>\n", encoding="utf-8"
    )

    assert verificar_marcadores(tmp_path) == [("README.md", 2, "<COMPLETAR: revisión del equipo>")]


def test_verificar_calificaciones_rechaza_puntaje_null(tmp_path):
    ruta = tmp_path / "calificaciones.json"
    ruta.write_text(
        json.dumps({"items": [{"juez": None, "integrante_a": 1, "integrante_b": 1}]}),
        encoding="utf-8",
    )

    assert not verificar_calificaciones(tmp_path)


def test_crear_zip_excluye_recursos_bandeja_y_archivos_secretos(tmp_path):
    (tmp_path / "README.md").write_text("ok", encoding="utf-8")
    (tmp_path / "evaluacion").mkdir()
    (tmp_path / "evaluacion" / "amenazas.md").write_text("ok", encoding="utf-8")
    (tmp_path / "evaluacion" / "_recursos_agroconecta").mkdir()
    (tmp_path / "evaluacion" / "_recursos_agroconecta" / "dato.json").write_text(
        "no incluir", encoding="utf-8"
    )
    (tmp_path / "agentes" / "mcp" / "bandeja").mkdir(parents=True)
    (tmp_path / "agentes" / "mcp" / "bandeja" / "solicitud.json").write_text(
        "no incluir", encoding="utf-8"
    )
    (tmp_path / "agentes" / "mcp" / ".env").write_text("no incluir", encoding="utf-8")
    destino = tmp_path / "entrega-informe.zip"

    crear_zip(tmp_path, destino, "# manifiesto")

    with ZipFile(destino) as archivo:
        nombres = archivo.namelist()
    assert "README.md" in nombres
    assert "evaluacion/amenazas.md" in nombres
    assert "MANIFIESTO.md" in nombres
    assert not any(
        "_recursos_agroconecta" in nombre
        or "bandeja/" in nombre
        or nombre.endswith(".env")
        for nombre in nombres
    )
