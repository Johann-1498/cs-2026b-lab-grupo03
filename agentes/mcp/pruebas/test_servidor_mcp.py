"""Pruebas de CONTRATO del servidor MCP (E3). Sin LLM ni red: el cliente de pruebas se conecta
al servidor en el mismo proceso. Fijan el catálogo, el mínimo privilegio, la salida estructurada
y los errores que explican cómo corregir. Requieren el SDK: pip install "mcp>=2"."""
import asyncio
import re
from pathlib import Path

import pytest

pytest.importorskip("mcp")
from mcp import Client  # noqa: E402

import ecorecicla_mcp as srv  # noqa: E402
import nucleo  # noqa: E402

HERRAMIENTAS = ["puntos_usuario", "rutas_del_dia", "buscar_solicitudes", "registrar_solicitud"]


def correr(coro_fn):
    async def _run():
        async with Client(srv.mcp) as c:
            return await coro_fn(c)

    return asyncio.run(_run())


@pytest.fixture(autouse=True)
def contexto_aislado(tmp_path, monkeypatch):
    """Cada prueba usa un contexto nuevo y una bandeja temporal: nunca toca el repositorio."""
    monkeypatch.setattr(srv, "CTX", nucleo.crear_contexto(tmp_path / "bandeja"))


def test_catalogo_estable_y_documentado():
    tools = correr(lambda c: c.list_tools()).tools
    assert [t.name for t in tools] == HERRAMIENTAS
    for t in tools:
        assert t.description and len(t.description) > 30, f"{t.name} sin descripción útil"
        assert t.input_schema["type"] == "object"


def test_minimo_privilegio_una_sola_herramienta_de_escritura():
    tools = correr(lambda c: c.list_tools()).tools
    escritura = [t.name for t in tools if not (t.annotations and t.annotations.read_only_hint)]
    assert escritura == ["registrar_solicitud"]


def test_la_escritura_declara_que_no_es_destructiva_ni_abierta():
    t = next(t for t in correr(lambda c: c.list_tools()).tools if t.name == "registrar_solicitud")
    assert t.annotations.destructive_hint is False and t.annotations.open_world_hint is False


def test_todo_texto_libre_tiene_limite_de_longitud():
    for t in correr(lambda c: c.list_tools()).tools:
        for nombre, esquema in t.input_schema["properties"].items():
            if esquema.get("type") == "string":
                assert "maxLength" in esquema, f"{t.name}.{nombre} sin maxLength"


def test_salida_estructurada_con_valores_del_dominio():
    r = correr(lambda c: c.call_tool("puntos_usuario", {"vecino": "Ana Quispe"}))
    assert not r.is_error
    assert r.structured_content == {"vecino": "Ana Quispe Mamani", "saldo": 50, "solicitudes_acreditadas": 1}
    t = next(t for t in correr(lambda c: c.list_tools()).tools if t.name == "puntos_usuario")
    assert t.output_schema is not None  # el tipo de retorno publicó un outputSchema


def test_ruta_del_dia_estructurada_y_ordenada():
    r = correr(lambda c: c.call_tool("rutas_del_dia", {"reciclador": "Mario", "fecha": "2026-11-30"}))
    assert [p["franja"] for p in r.structured_content["paradas"]] == ["10:00-12:00", "14:00-16:00"]


def test_error_de_entrada_explica_como_corregir():
    r = correr(lambda c: c.call_tool("buscar_solicitudes", {"estado": "ENVIADO"}))
    assert r.is_error
    assert "Valores válidos" in r.content[0].text and "PENDIENTE" in r.content[0].text
    r = correr(lambda c: c.call_tool("rutas_del_dia", {"reciclador": "Mario", "fecha": "30/11/2026"}))
    assert r.is_error and "AAAA-MM-DD" in r.content[0].text


def test_registrar_solicitud_solo_crea_archivos_nuevos(tmp_path):
    args = {"vecino": "Carlos", "distrito": "Cayma", "direccion": "Calle Nueva 123",
            "franja": "08:00-09:00", "material": "VIDRIO", "peso_kg": 2.5}
    for _ in range(2):
        r = correr(lambda c: c.call_tool("registrar_solicitud", args))
        assert not r.is_error
    assert sorted(f.name for f in (tmp_path / "bandeja").iterdir()) == ["SOL-01.json", "SOL-02.json"]


def test_registrar_solicitud_invalida_no_crea_nada(tmp_path):
    args = {"vecino": "Carlos", "distrito": "Characato", "direccion": "Calle Nueva 123",
            "franja": "08:00-09:00", "material": "VIDRIO", "peso_kg": 2.5}
    r = correr(lambda c: c.call_tool("registrar_solicitud", args))
    assert r.is_error and "cobertura" in r.content[0].text
    assert not (tmp_path / "bandeja").exists()


def test_recurso_plantilla_acepta_numero_y_rechaza_rutas():
    ok = correr(lambda c: c.read_resource("ecorecicla://adr/001"))
    assert ok.contents[0].text.startswith("# ADR-001")
    for malo in ("ecorecicla://adr/..%2F..%2Fsecretos", "ecorecicla://adr/abc", "ecorecicla://adr/999"):
        with pytest.raises(Exception):
            correr(lambda c, u=malo: c.read_resource(u))


def test_recursos_estaticos_y_prompts_publicados():
    recursos = {str(r.uri) for r in correr(lambda c: c.list_resources()).resources}
    assert {"ecorecicla://solicitudes/estados", "ecorecicla://puntos/tabla"} <= recursos
    prompts = {p.name for p in correr(lambda c: c.list_prompts()).prompts}
    assert {"reporte_distrital", "revisar_cambio"} <= prompts
    p = correr(lambda c: c.get_prompt("reporte_distrital", {"distrito": "Cayma"}))
    assert "Cayma" in p.messages[0].content.text


def test_el_servidor_propio_pasa_el_auditor_sin_hallazgos():
    import auditar

    async def catalogo(c):
        return [auditar._a_dict(t) for t in (await c.list_tools()).tools]

    assert auditar.auditar_catalogo(correr(catalogo)) == []


def test_sin_secretos_ni_claves_en_el_codigo_del_servidor():
    base = Path(__file__).resolve().parents[1]
    patron = re.compile(r"(api[_-]?key|secret|password|sk-[A-Za-z0-9]{10,})\s*[=:]", re.I)
    for archivo in list((base / "servidor_mcp").glob("*.py")) + list((base / "cliente").glob("*.py")):
        assert not patron.search(archivo.read_text(encoding="utf-8")), f"posible secreto en {archivo.name}"
