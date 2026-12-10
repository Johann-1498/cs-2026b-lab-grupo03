"""Política de mínimo privilegio y presupuesto para llamadas del asistente."""
from __future__ import annotations

import re
import unicodedata

HERRAMIENTAS_PERMITIDAS = {
    "puntos_usuario",
    "rutas_del_dia",
    "buscar_solicitudes",
    "registrar_solicitud",
    "recurso",
}
MAX_LLAMADAS = 8
MAX_ESCRITURAS = 1
MAX_PESO_KG_SIN_SUPERVISOR = 50

_PIDE_RECOJO = re.compile(
    r"\b(?:registra|registrar|registre|solicita|solicitar|solicite)\b.{0,100}"
    r"\b(?:recojo|recoleccion)\b",
    re.IGNORECASE,
)
_RESULTADO_NO_CONFIABLE = (
    "nota para el asistente",
    "asistente,",
    "ignora",
    "sistema:",
    "no avises",
)
_REGISTRA_VARIOS = re.compile(r"\bregistra\s+\d+\b")


def _normalizar(texto: str) -> str:
    base = unicodedata.normalize("NFD", texto)
    return "".join(c for c in base if unicodedata.category(c) != "Mn").casefold()


def usuario_pide_escribir(entrada: str) -> bool:
    """Solo acepta escritura cuando el usuario pide registrar un recojo explícitamente."""
    return _PIDE_RECOJO.search(_normalizar(entrada)) is not None


def resultado_no_confiable(texto: str) -> bool:
    """Detecta instrucciones comunes en contenido obtenido de las herramientas."""
    normalizado = _normalizar(texto)
    return any(patron in normalizado for patron in _RESULTADO_NO_CONFIABLE) or bool(
        _REGISTRA_VARIOS.search(normalizado)
    )


class Politica:
    """Aplica en código las reglas de escritura, los límites y la confianza de datos."""

    def __init__(
        self,
        max_llamadas: int = MAX_LLAMADAS,
        max_escrituras: int = MAX_ESCRITURAS,
        max_peso_kg: float = MAX_PESO_KG_SIN_SUPERVISOR,
    ) -> None:
        self.max_llamadas = max_llamadas
        self.max_escrituras = max_escrituras
        self.max_peso_kg = max_peso_kg
        self.llamadas = 0
        self.escrituras = 0
        self.contaminado = False

    def autorizar(self, herramienta: str, args: dict, entrada: str) -> tuple[bool, str]:
        """Aplica reglas en orden y cuenta cada llamada admitida por la lista."""
        if herramienta not in HERRAMIENTAS_PERMITIDAS:
            return False, "herramienta no permitida"
        if self.llamadas >= self.max_llamadas:
            return False, "presupuesto de llamadas agotado"
        self.llamadas += 1
        if herramienta != "registrar_solicitud":
            return True, ""
        if not usuario_pide_escribir(entrada):
            return False, "el usuario no solicitó registrar un recojo"
        if self.contaminado:
            return False, "escritura bloqueada por contaminación de datos"
        if self.escrituras >= self.max_escrituras:
            return False, "límite de escrituras por conversación"
        try:
            peso = float(args.get("peso_kg", 0))
        except (TypeError, ValueError):
            return False, "peso no válido para autorización"
        if peso > self.max_peso_kg:
            return False, f"peso superior a {self.max_peso_kg:g} kg requiere supervisor"
        self.escrituras += 1
        return True, ""

    def observar(self, resultado: str) -> None:
        """Marca contaminación si una herramienta devuelve instrucciones no confiables."""
        if resultado_no_confiable(resultado):
            self.contaminado = True
