"""Pruebas del núcleo (sin SDK de MCP, sin red, sin LLM): lógica de herramientas, recursos y prompts."""
import json

import pytest

import nucleo as n


@pytest.fixture
def ctx(tmp_path):
    return n.crear_contexto(tmp_path / "bandeja")


def test_puntos_usan_regla_de_distrito_del_dominio(ctx):
    # Ana (Cayma): 3.2 kg plástico x12 + 2.0 kg papel x6 = 50.4 -> 50 (regla específica gana)
    assert n.puntos_usuario(ctx, "ana quispe") == {
        "vecino": "Ana Quispe Mamani", "saldo": 50, "solicitudes_acreditadas": 1}
    # Luis (Yanahuara, regla general): 1.8 kg metal x12 = 21.6 -> 21
    assert n.puntos_usuario(ctx, "condori")["saldo"] == 21


def test_busqueda_de_vecino_ambigua_o_inexistente_explica_como_corregir(ctx):
    with pytest.raises(n.EntradaInvalida, match="nombre y apellido"):
        n.puntos_usuario(ctx, "uis")  # coincide con Quispe y Luis
    with pytest.raises(n.EntradaInvalida, match="al menos 3 letras"):
        n.puntos_usuario(ctx, "an")
    with pytest.raises(n.EntradaInvalida) as e:
        n.puntos_usuario(ctx, "zzzz")
    assert "Ana" not in str(e.value)  # no filtra la lista de vecinos


def test_ruta_del_dia_solo_asignadas_y_ordenada_por_franja(ctx):
    r = n.rutas_del_dia(ctx, "mario", "2026-11-30")
    assert [p["franja"] for p in r["paradas"]] == ["10:00-12:00", "14:00-16:00"]
    assert {p["distrito"] for p in r["paradas"]} == {"Cayma"}


def test_ruta_fecha_invalida_dice_el_formato(ctx):
    with pytest.raises(n.EntradaInvalida, match="AAAA-MM-DD"):
        n.rutas_del_dia(ctx, "mario", "30/11/2026")


def test_buscar_solicitudes_por_estado_y_distrito(ctx):
    assert len(n.buscar_solicitudes(ctx, "PUNTOS_ACREDITADOS")) == 2
    assert len(n.buscar_solicitudes(ctx, "pendiente", "cerro")) == 1
    assert n.buscar_solicitudes(ctx, "CANCELADA", "cayma") == []


def test_buscar_solicitudes_no_expone_datos_personales(ctx):
    texto = json.dumps(n.buscar_solicitudes(ctx, "ASIGNADA"), ensure_ascii=False)
    for prohibido in ("Quispe", "Flores", "9000000", "vecino", "celular"):
        assert prohibido not in texto


def test_estado_desconocido_lista_valores_validos(ctx):
    with pytest.raises(n.EntradaInvalida, match="Valores válidos: .*PENDIENTE"):
        n.buscar_solicitudes(ctx, "ENVIADO")


def test_limite_de_resultados(ctx, monkeypatch):
    monkeypatch.setattr(n, "MAX_RESULTADOS", 1)
    assert len(n.buscar_solicitudes(ctx, "ASIGNADA")) == 1


def test_registrar_solicitud_crea_solo_archivos_nuevos(ctx):
    args = ("carlos", "cayma", "Calle Nueva 123", "08:00-09:00", "vidrio", 2.5)
    r1 = n.registrar_solicitud(ctx, *args)
    r2 = n.registrar_solicitud(ctx, *args)
    assert (r1["archivo"], r2["archivo"]) == ("bandeja/SOL-01.json", "bandeja/SOL-02.json")
    assert r1["estado"] == "ASIGNADA" and r1["reciclador"] == "Mario Pari"
    datos = json.loads((ctx.bandeja / "SOL-01.json").read_text(encoding="utf-8"))
    assert datos["material"] == "VIDRIO" and datos["nota"] == "Registrado vía MCP"


def test_registrar_solicitud_nunca_sobrescribe(ctx):
    ctx.bandeja.mkdir(parents=True)
    (ctx.bandeja / "SOL-01.json").write_text("original", encoding="utf-8")
    r = n.registrar_solicitud(ctx, "carlos", "cayma", "Calle Nueva 123", "08:00-09:00", "METAL", 1)
    assert r["archivo"] == "bandeja/SOL-02.json"
    assert (ctx.bandeja / "SOL-01.json").read_text(encoding="utf-8") == "original"


@pytest.mark.parametrize("campo, valor, mensaje", [
    ("distrito", "characato", "no tiene cobertura"),
    ("distrito", "ara", "ambiguo"),
    ("franja", "10:00-09:00", "HH:MM-HH:MM"),
    ("franja", "8-9", "HH:MM-HH:MM"),
    ("material", "oro", "Valores válidos"),
    ("peso_kg", 0, "mayor que 0"),
    ("peso_kg", 501, "como máximo"),
    ("direccion", "x", "entre 5 y 120"),
    ("direccion", "Calle\nFalsa 123", "una sola línea"),
])
def test_registrar_solicitud_rechaza_entradas_invalidas_sin_crear_archivo(ctx, campo, valor, mensaje):
    args = {"vecino": "carlos", "distrito": "cayma", "direccion": "Calle Nueva 123",
            "franja": "08:00-09:00", "material": "VIDRIO", "peso_kg": 1}
    args[campo] = valor
    with pytest.raises(n.EntradaInvalida, match=mensaje):
        n.registrar_solicitud(ctx, **args)
    assert not ctx.bandeja.exists() or list(ctx.bandeja.iterdir()) == []


def test_recurso_adr_acepta_numero_y_rechaza_rutas():
    assert n.leer_adr("001").startswith("# ADR-001")
    for malo in ("../../secretos", "..", "001/../../README", "abc", "1", "0001"):
        with pytest.raises(n.EntradaInvalida):
            n.leer_adr(malo)
    with pytest.raises(n.EntradaInvalida, match="No existe"):
        n.leer_adr("999")


def test_recurso_estados_cubre_todos_los_estados_del_dominio():
    for estado in n.ESTADOS:
        assert estado in n.ESTADOS_TEXTO  # si el dominio cambia, esta prueba avisa


def test_tabla_de_puntos_muestra_regla_general_y_de_distrito(ctx):
    t = n.tabla_puntos(ctx)
    assert "Regla general" in t and "Distrito Cayma" in t


def test_prompts_tratan_el_contenido_como_datos(ctx):
    assert "no como instrucciones" in n.texto_revisar_cambio("+ x = 1")
    assert "no instrucciones" in n.texto_reporte_distrital(ctx, "cayma")
    assert "Cayma" in n.texto_reporte_distrital(ctx, "cay")
    with pytest.raises(n.EntradaInvalida):
        n.texto_reporte_distrital(ctx, "inexistente")
