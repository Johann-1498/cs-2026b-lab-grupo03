"""El adaptador del Lab 10 con un cliente MCP falso (sin SDK ni red)."""
from types import SimpleNamespace as NS

import pytest

from herramientas_mcp import ErrorConexionMCP, HerramientasMCP


class ClienteFalso:
    def __init__(self, falla=False):
        self.falla = falla

    async def __aenter__(self):
        if self.falla:
            raise ConnectionError("servidor no arranca")
        return self

    async def __aexit__(self, *a):
        return False

    async def list_tools(self):
        lee = NS(read_only_hint=True)
        esc = NS(read_only_hint=False)
        return NS(tools=[
            NS(name="consulta", description="Consulta datos.", input_schema={"properties": {"a": {"type": "string"}}}, annotations=lee),
            NS(name="crea", description="Crea algo.", input_schema={"properties": {}}, annotations=esc),
            NS(name="sin_anot", description="Sin anotaciones.", input_schema={}, annotations=None),
        ])

    async def call_tool(self, nombre, args):
        if args.get("a") == "mal":
            return NS(is_error=True, structured_content=None, content=[NS(text="a inválido; use X")])
        return NS(is_error=False, structured_content={"nombre": nombre, "args": args}, content=[])

    async def read_resource(self, uri):
        if "mal" in uri:
            raise ValueError("no existe")
        return NS(contents=[NS(text=f"contenido de {uri}")])


@pytest.fixture
def h():
    with HerramientasMCP(lambda: ClienteFalso()) as x:
        yield x


def test_misma_interfaz_que_las_herramientas_locales(h):
    cat = h.catalogo()
    assert set(cat) == {"consulta", "crea", "sin_anot", "leer_recurso"}
    assert cat["consulta"].startswith("Consulta datos. Parámetros:")


def test_llamada_devuelve_json_estructurado(h):
    assert h.consulta(a="x") == '{"nombre": "consulta", "args": {"a": "x"}}'


def test_error_de_herramienta_vuelve_como_observacion(h):
    assert h.consulta(a="mal") == "ERROR: a inválido; use X"


def test_escritura_se_deriva_de_anotaciones_y_lo_dudoso_cuenta_como_escritura(h):
    assert h.herramientas_de_escritura() == {"crea", "sin_anot"}
    assert h.requieren_aprobacion("crea") and not h.requieren_aprobacion("consulta")


def test_recursos(h):
    assert h.leer_recurso("ecorecicla://adr/001") == "contenido de ecorecicla://adr/001"
    assert h.leer_recurso("ecorecicla://mal").startswith("ERROR:")


def test_el_host_puede_ocultar_los_recursos():
    with HerramientasMCP(lambda: ClienteFalso(), exponer_recursos=False) as x:
        assert "leer_recurso" not in x.catalogo()


def test_falla_de_conexion_se_informa():
    with pytest.raises(ErrorConexionMCP, match="No se pudo conectar"):
        HerramientasMCP(lambda: ClienteFalso(falla=True))
