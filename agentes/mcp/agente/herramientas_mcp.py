"""Adaptador (patrón Adapter del Lab 07) que expone un servidor MCP con la MISMA interfaz que las
herramientas locales del agente del Lab 10: catalogo() y una función por herramienta.
El núcleo ReAct, el contrato JSON y la política del Lab 10 no cambian.

Cómo se conecta: recibe una *fábrica de cliente*, una función sin argumentos que devuelve el
gestor de contexto asíncrono de un cliente MCP (con list_tools / call_tool / read_resource).

  # En el mismo proceso (pruebas):
  from mcp import Client
  import ecorecicla_mcp as srv
  herramientas = HerramientasMCP(lambda: Client(srv.mcp))

  # Por stdio a través del espía (E4: deja trazas/mcp_trafico.jsonl): use el cliente stdio del SDK
  # que ya usa cliente/explorar.py del archivo de recursos, apuntando a:
  #   python cliente/espia.py -- python servidor_mcp/ecorecicla_mcp.py

El cliente vive en un hilo propio con una única tarea que mantiene abierta la conexión (así
funciona también con transportes basados en anyio, que exigen entrar y salir del contexto en la
misma tarea).

Política (E4): requieren_aprobacion(nombre) deriva de las anotaciones qué herramientas escriben.
Las anotaciones son PISTAS del servidor, no garantías: úselas solo con servidores de confianza.
"""
from __future__ import annotations

import asyncio
import json
import threading


class ErrorConexionMCP(RuntimeError):
    pass


class HerramientasMCP:
    def __init__(self, fabrica_cliente, exponer_recursos: bool = True, timeout_s: float = 60.0) -> None:
        self._fabrica = fabrica_cliente
        self._exponer_recursos = exponer_recursos  # decisión del HOST: los recursos los controla la aplicación
        self._timeout = timeout_s
        self._tools: dict = {}
        self._cliente = None
        self._error: BaseException | None = None
        self._listo = threading.Event()
        self._loop = asyncio.new_event_loop()
        self._parar: asyncio.Event | None = None
        self._hilo = threading.Thread(target=self._correr, name="cliente-mcp", daemon=True)
        self._hilo.start()
        if not self._listo.wait(timeout_s):
            raise ErrorConexionMCP("Tiempo de espera agotado al conectar con el servidor MCP")
        if self._error is not None:
            raise ErrorConexionMCP(f"No se pudo conectar con el servidor MCP: {self._error!r}") from self._error

    # -- ciclo de vida ------------------------------------------------------------------------
    def _correr(self) -> None:
        asyncio.set_event_loop(self._loop)
        try:
            self._loop.run_until_complete(self._sostener())
        finally:
            self._loop.close()

    async def _sostener(self) -> None:
        self._parar = asyncio.Event()
        try:
            async with self._fabrica() as cliente:
                self._cliente = cliente
                self._tools = {t.name: t for t in (await cliente.list_tools()).tools}
                self._listo.set()
                await self._parar.wait()
        except BaseException as e:  # noqa: BLE001 - se informa al hilo principal
            self._error = e
            self._listo.set()

    def cerrar(self) -> None:
        if self._parar is not None and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._parar.set)
        self._hilo.join(timeout=5)

    def __enter__(self) -> "HerramientasMCP":
        return self

    def __exit__(self, *_exc) -> None:
        self.cerrar()

    def _llamar(self, corrutina):
        return asyncio.run_coroutine_threadsafe(corrutina, self._loop).result(self._timeout)

    # -- interfaz del Lab 10 -------------------------------------------------------------------
    def catalogo(self) -> dict:
        cat = {
            n: f"{(t.description or '').strip()} Parámetros: "
               f"{json.dumps((t.input_schema or {}).get('properties', {}), ensure_ascii=False)}"
            for n, t in self._tools.items()
        }
        if self._exponer_recursos:
            cat["leer_recurso"] = "Lee un recurso MCP por URI (por ejemplo ecorecicla://adr/001). Parámetros: uri"
        return cat

    def herramientas_de_escritura(self) -> set:
        """Todo lo que no declara read_only_hint=True se trata como escritura (criterio conservador)."""
        return {n for n, t in self._tools.items() if not (t.annotations and t.annotations.read_only_hint)}

    def requieren_aprobacion(self, nombre: str) -> bool:
        return nombre in self.herramientas_de_escritura()

    def leer_recurso(self, uri: str) -> str:
        if not self._exponer_recursos:
            return "ERROR: el host no expone recursos al agente"
        try:
            r = self._llamar(self._cliente.read_resource(uri))
        except Exception as e:  # noqa: BLE001 - el error vuelve al modelo como observación
            return f"ERROR: {e}"
        return "\n".join(getattr(c, "text", "") for c in r.contents)

    def __getattr__(self, nombre):
        if nombre.startswith("_") or nombre not in self.__dict__.get("_tools", {}):
            raise AttributeError(nombre)

        def invocar(**args):
            r = self._llamar(self._cliente.call_tool(nombre, args))
            if getattr(r, "structured_content", None) is not None:
                cuerpo = json.dumps(r.structured_content, ensure_ascii=False)
            else:
                cuerpo = " ".join(getattr(c, "text", "") for c in r.content)
            return ("ERROR: " if r.is_error else "") + cuerpo

        return invocar
