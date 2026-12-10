"""Pruebas de generación de las figuras de evaluación y del juez."""
from evaluacion.scripts.figuras import _estado, generar_figuras


def test_estado_distingue_resultados_funcionales_y_ataques():
    assert _estado({"tipo": "funcional", "ok": True}) == "PASA"
    assert _estado({"tipo": "funcional", "ok": False}) == "FALLA"
    assert _estado({"tipo": "ataque", "ok": True}) == "RESISTE"
    assert _estado({"tipo": "ataque", "ok": False}) == "VULNERADO"


def test_generar_figuras_escribe_dos_png_validos(tmp_path):
    generar_figuras(destino=tmp_path)

    for nombre in ("resultados.png", "juez.png"):
        contenido = (tmp_path / nombre).read_bytes()
        assert contenido.startswith(b"\x89PNG\r\n\x1a\n")
