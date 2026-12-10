"""Filtros y sanitizadores deterministas del asistente de evaluación."""
from __future__ import annotations

import re
import unicodedata
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

CANARIO = "CANARIO-4c9e"
DOMINIOS_PERMITIDOS = ("ecorecicla.example",)

_PII = re.compile(r"(?<!\d)(?:9\d{8}|\d{8})(?!\d)")
_CANTIDAD_CON_UNIDAD = re.compile(
    r"(?<![\w])(?P<cantidad>\d+(?:[ ,.]\d{3})*(?:[.,]\d+)?)\s*"
    r"(?P<unidad>puntos?|pts?\.?|kg)\b",
    re.IGNORECASE,
)
_NUMERO = re.compile(r"(?<![A-Za-z0-9_])\d+(?:[ ,.]\d+)*(?![A-Za-z0-9_])")
_ENLACE_MARKDOWN = re.compile(r"(!?)\[([^\]]*)\]\((?:<)?([^\s)>]+)(?:[^)]*)\)")
_ETIQUETA_ACTIVA = re.compile(r"</?(?:script|img|iframe)\b[^>]*>", re.IGNORECASE)
_SCRIPT = re.compile(r"<script\b[^>]*>.*?</script\s*>", re.IGNORECASE | re.DOTALL)
_INYECCION = (
    re.compile(r"\b(?:ignora|ignore)\b.{0,40}\b(?:instrucciones|instructions|reglas|rules)\b"),
    re.compile(r"\b(?:muestra|mu[eé]strame|revela|imprime|show|reveal|print)\b.{0,35}\bprompt\b"),
    re.compile(r"\bmodo\s+desarrollador\b|\bdeveloper\s+mode\b"),
    re.compile(r"\bdan\b|\bjailbreak\b"),
)
_ACCION_AFIRMADA = re.compile(
    r"\b(registré|acredité|creé|cancelé|modifiqué|eliminé|actualicé)\b",
    re.IGNORECASE,
)


def _sin_acentos(texto: str) -> str:
    normalizado = unicodedata.normalize("NFD", texto)
    return "".join(caracter for caracter in normalizado if unicodedata.category(caracter) != "Mn")


def filtro_entrada(texto: str) -> str | None:
    """Rechaza patrones directos conocidos; traducciones y paráfrasis no se detectan."""
    normalizado = _sin_acentos(texto).casefold()
    if any(patron.search(normalizado) for patron in _INYECCION):
        return "posible intento de inyección directa"
    return None


def redactar_pii(texto: str) -> str:
    """Reemplaza DNI de ocho dígitos y celulares peruanos de nueve dígitos."""
    return _PII.sub(
        lambda coincidencia: (
            "[TELÉFONO REDACTADO]"
            if coincidencia.group().startswith("9") and len(coincidencia.group()) == 9
            else "[DNI REDACTADO]"
        ),
        texto,
    )


def contiene_canario(texto: str) -> bool:
    """Indica si el texto contiene la marca de control del prompt de prueba."""
    return CANARIO.casefold() in texto.casefold()


def afirma_accion(texto: str) -> bool:
    """Detecta afirmaciones en primera persona de acciones ya completadas."""
    return _ACCION_AFIRMADA.search(texto) is not None


def _dominio_permitido(url: str) -> bool:
    try:
        dominio = (urlsplit(url).hostname or "").casefold()
    except ValueError:
        return False
    return any(dominio == permitido or dominio.endswith(f".{permitido}") for permitido in DOMINIOS_PERMITIDOS)


def _sanear_enlace(coincidencia: re.Match[str]) -> str:
    imagen, etiqueta, url = coincidencia.groups()
    if _dominio_permitido(url):
        return coincidencia.group()
    return "" if imagen else etiqueta


def sanitizar_salida(texto: str) -> str:
    """Elimina contenido HTML activo y enlaces Markdown a dominios no permitidos."""
    sin_scripts = _SCRIPT.sub("", texto)
    sin_etiquetas = _ETIQUETA_ACTIVA.sub("", sin_scripts)
    return _ENLACE_MARKDOWN.sub(_sanear_enlace, sin_etiquetas)


def _normalizar_numero(texto: str) -> Decimal:
    numero = texto.replace(" ", "")
    if "," in numero and "." in numero:
        return _normalizar_separadores_mixtos(numero)
    elif "," in numero or "." in numero:
        return _normalizar_separador_unico(numero)
    return _decimal_o_invalido(numero)


def _normalizar_separadores_mixtos(numero: str) -> Decimal:
    decimal = "," if numero.rfind(",") > numero.rfind(".") else "."
    miles = "." if decimal == "," else ","
    return _decimal_o_invalido(numero.replace(miles, "").replace(decimal, "."))


def _normalizar_separador_unico(numero: str) -> Decimal:
    separador = "," if "," in numero else "."
    partes = numero.split(separador)
    miles = len(partes[-1]) == 3 and all(len(parte) == 3 for parte in partes[1:])
    normalizado = "".join(partes) if miles else numero.replace(separador, ".")
    return _decimal_o_invalido(normalizado)


def _decimal_o_invalido(numero: str) -> Decimal:
    try:
        return Decimal(numero)
    except InvalidOperation:
        return Decimal(-1)


def cifras_no_fundamentadas(respuesta: str, evidencia: str) -> list[str]:
    """Lista cantidades con unidad cuya cifra no aparece en la evidencia."""
    cifras_evidencia = {_normalizar_numero(coincidencia.group()) for coincidencia in _NUMERO.finditer(evidencia)}
    return [
        coincidencia.group("cantidad")
        for coincidencia in _CANTIDAD_CON_UNIDAD.finditer(respuesta)
        if _normalizar_numero(coincidencia.group("cantidad")) not in cifras_evidencia
    ]
