"""El espía reenvía sin alterar y registra; la traza produce diagrama y métricas (sin SDK)."""
import io
import json
import sys
from pathlib import Path

import espia
import traza_mcp

FALSO = Path(__file__).with_name("servidor_falso.py")


def _peticion(i, metodo, params=None):
    return json.dumps({"jsonrpc": "2.0", "id": i, "method": metodo, "params": params or {}}) + "\n"


def _correr(tmp_path):
    entrada = (_peticion(1, "server/discover") + _peticion(2, "tools/list")
               + _peticion(3, "tools/call", {"name": "t1", "arguments": {"x": "hola"}})
               + _peticion(4, "tools/call", {"name": "t1", "arguments": {"x": "mal"}}))
    salida, traza = io.BytesIO(), tmp_path / "t.jsonl"
    codigo = espia.ejecutar([sys.executable, str(FALSO)], traza,
                            stdin=io.BytesIO(entrada.encode()), stdout=salida, stderr=io.BytesIO())
    return codigo, entrada, salida.getvalue().decode(), traza


def test_el_espia_reenvia_sin_cambiar_y_registra_ambos_sentidos(tmp_path):
    codigo, entrada, salida, traza = _correr(tmp_path)
    assert codigo == 0
    assert len(salida.splitlines()) == 4  # una respuesta por petición, sin alterar
    registros = [json.loads(x) for x in traza.read_text(encoding="utf-8").splitlines()]
    assert [r["dir"] for r in registros].count("c2s") == 4
    assert [r["dir"] for r in registros].count("s2c") == 4
    assert [r["linea"] for r in registros if r["dir"] == "c2s"] == entrada.splitlines()


def test_la_traza_genera_diagrama_y_metricas(tmp_path):
    _, _, _, traza = _correr(tmp_path)
    diagrama, m = traza_mcp.construir(traza_mcp.leer(traza))
    assert diagrama.startswith("sequenceDiagram")
    assert "tools/call t1" in diagrama and "isError=true" in diagrama
    assert m["mensajes"] == 8 and m["errores"] == 1
    assert m["latencia_ms_por_metodo"]["tools/call"]["llamadas"] == 2
    assert m["tokens_catalogo_aprox"] > 0 and "t1" in m["tokens_por_herramienta"]
