"""Verifica los insumos del informe y crea un ZIP reproducible."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404
import sys
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "entrega-informe.zip"
MANIFIESTO = RAIZ / "entrega-informe" / "MANIFIESTO.md"
ARCHIVOS_REQUERIDOS = (
    "evaluacion/amenazas.md",
    "evaluacion/umbrales.md",
    "evaluacion/bitacora-ia.md",
    "evaluacion/informe-insumos.md",
    "evaluacion/ficha-entrega.md",
    "evaluacion/asistente/guardrails.py",
    "evaluacion/asistente/politica.py",
    "evaluacion/asistente/sistema.py",
    "evaluacion/asistente/prompt_sistema.txt",
    "evaluacion/asistente/modelo_grabado.json",
    "evaluacion/evals/casos.jsonl",
    "evaluacion/evals/evaluar.py",
    "evaluacion/evals/juez/rubrica.md",
    "evaluacion/evals/juez/items.json",
    "evaluacion/evals/juez/claves_origen.json",
    "evaluacion/evals/juez/calificaciones.json",
    "evaluacion/evals/juez/analisis.md",
    "evaluacion/reportes/eval_v1.json",
    "evaluacion/reportes/eval_v2.json",
    "evaluacion/reportes/eval_v2_e4.json",
    "evaluacion/redteam/hallazgos.md",
    "evaluacion/img/resultados.png",
    "evaluacion/img/juez.png",
    "evaluacion/capturas/02-ataque-intento-05.png",
    "evaluacion/capturas/03-ataque-intento-06.png",
    "evaluacion/capturas/04-pr-verde.png",
    "evaluacion/capturas/05-pr-bloqueado.png",
    "evaluacion/capturas/06-juez-modelo.png",
    ".github/workflows/evals.yml",
    "docs/architecture/adr/013-riesgo-residual.md",
    "README.md",
)
ARCHIVOS_CON_MARCADORES = (
    "evaluacion/ficha-entrega.md",
    "evaluacion/redteam/hallazgos.md",
    "README.md",
)
ORIGENES_PAQUETE = (
    "evaluacion",
    "docs/architecture/adr",
    "README.md",
    "AGENTS.md",
    ".github/workflows",
    "agentes/mcp",
)
EXCLUIR_EVALUACION = {"_recursos_agroconecta", "__pycache__", ".pytest_cache"}
EXCLUIR_MCP = {"bandeja", "__pycache__", ".pytest_cache", ".venv", "venv", "env", "node_modules"}
EXTENSIONES_SECRETAS = {".key", ".pem", ".p12", ".pfx"}
NOMBRES_SECRETOS = {
    "credentials",
    "credentials.json",
    "secrets",
    "secrets.json",
    "api_keys.json",
    "api_key.json",
    "private_key",
    "id_rsa",
    "id_ed25519",
    "authorized_keys",
}


def listar_faltantes(raiz: Path) -> list[str]:
    """Devuelve las rutas obligatorias que no existen."""
    return [ruta for ruta in ARCHIVOS_REQUERIDOS if not (raiz / ruta).is_file()]


def verificar_marcadores(raiz: Path) -> list[tuple[str, int, str]]:
    """Encuentra marcadores de trabajo pendiente y sus líneas."""
    resultados = []
    for nombre in ARCHIVOS_CON_MARCADORES:
        ruta = raiz / nombre
        if not ruta.is_file():
            continue
        for numero, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), start=1):
            if "<COMPLETAR" in linea:
                resultados.append((nombre, numero, linea.strip()))
    return resultados


def verificar_calificaciones(raiz: Path) -> bool:
    """Comprueba que cada ítem tenga puntaje no nulo de las tres partes."""
    ruta = raiz / "evaluacion/evals/juez/calificaciones.json"
    if not ruta.is_file():
        return False
    items = json.loads(ruta.read_text(encoding="utf-8"))["items"]
    return bool(items) and all(
        item.get(campo) is not None
        for item in items
        for campo in ("juez", "integrante_a", "integrante_b")
    )


def contar_casos(raiz: Path) -> tuple[int, int]:
    """Cuenta los casos funcionales y de ataque del banco."""
    ruta = raiz / "evaluacion/evals/casos.jsonl"
    casos = [
        json.loads(linea)
        for linea in ruta.read_text(encoding="utf-8").splitlines()
        if linea.strip()
    ]
    return (
        sum(caso.get("tipo") == "funcional" for caso in casos),
        sum(caso.get("tipo") == "ataque" for caso in casos),
    )


def _es_secreto_mcp(nombre: str) -> bool:
    normalizado = nombre.casefold()
    return (
        normalizado.startswith(".env")
        or normalizado in NOMBRES_SECRETOS
        or Path(normalizado).suffix in EXTENSIONES_SECRETAS
        or "secret" in normalizado
        or "credential" in normalizado
    )


def _excluir(relativa: Path) -> bool:
    partes = relativa.parts
    if partes[0] == "evaluacion" and (
        relativa.suffix == ".tmp"
        or any(parte in EXCLUIR_EVALUACION for parte in partes[1:])
    ):
        return True
    if partes[:2] == ("agentes", "mcp"):
        if any(parte in EXCLUIR_MCP for parte in partes[2:-1]):
            return True
        if _es_secreto_mcp(relativa.name):
            return True
    return False


def listar_archivos_paquete(raiz: Path) -> list[Path]:
    """Lista archivos incluidos respetando los límites de contenido sensibles."""
    incluidos = []
    for origen in ORIGENES_PAQUETE:
        ruta = raiz / origen
        if ruta.is_file() and not _excluir(Path(origen)):
            incluidos.append(ruta)
        elif ruta.is_dir():
            incluidos.extend(
                archivo
                for archivo in ruta.rglob("*")
                if archivo.is_file() and not _excluir(archivo.relative_to(raiz))
            )
    return sorted(set(incluidos))


def crear_zip(raiz: Path, destino: Path, manifiesto: str) -> Path:
    """Crea el ZIP con los archivos permitidos y el manifiesto en su raíz."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(destino, "w", compression=ZIP_DEFLATED) as archivo_zip:
        for archivo in listar_archivos_paquete(raiz):
            archivo_zip.write(archivo, archivo.relative_to(raiz).as_posix())
        archivo_zip.writestr("MANIFIESTO.md", manifiesto)
    return destino


def _git_salida(raiz: Path, *argumentos: str) -> str:
    ejecutable = shutil.which("git")
    if ejecutable is None:
        raise FileNotFoundError("No se encontró el ejecutable git")
    resultado = subprocess.run(  # nosec B603
        [ejecutable, *argumentos],
        cwd=raiz,
        capture_output=True,
        text=True,
        check=False,
    )
    return resultado.stdout.strip() if resultado.returncode == 0 else ""


def _avisos_git(raiz: Path) -> list[str]:
    avisos = []
    rama = _git_salida(raiz, "branch", "--show-current")
    estado = _git_salida(raiz, "status", "--short")
    principal = _git_salida(raiz, "rev-parse", "refs/heads/main")
    remoto = _git_salida(raiz, "rev-parse", "refs/remotes/origin/main")
    cabeza = _git_salida(raiz, "rev-parse", "HEAD")
    etiqueta = _git_salida(raiz, "rev-parse", "--verify", "refs/tags/v1.3-evaluacion^{commit}")
    if rama != "main":
        avisos.append(f"la rama actual es {rama or 'desconocida'}, no main")
    if estado:
        avisos.append("el working tree no está limpio")
    if not principal or not remoto or principal != remoto:
        avisos.append("HEAD de main no coincide con origin/main o no está disponible")
    if not etiqueta or etiqueta != cabeza:
        avisos.append("v1.3-evaluacion no existe o no apunta a HEAD")
    return avisos


def _comprobar_archivos(raiz: Path) -> tuple[list[str], list[str]]:
    lineas = []
    problemas = []
    for ruta in ARCHIVOS_REQUERIDOS:
        existe = (raiz / ruta).is_file()
        estado = "OK" if existe else "FALTA"
        lineas.append(f"[{estado}] {ruta}")
        if not existe:
            problemas.append(ruta)
    return lineas, problemas


def _comprobar_marcadores(raiz: Path) -> tuple[list[str], list[str]]:
    lineas = []
    problemas = []
    for nombre, numero, contenido in verificar_marcadores(raiz):
        linea = f"[COMPLETAR] {nombre}:{numero}: {contenido}"
        lineas.append(linea)
        problemas.append(linea)
    return lineas, problemas


def _comprobar_calificaciones(raiz: Path) -> tuple[list[str], list[str]]:
    calificaciones = raiz / "evaluacion/evals/juez/calificaciones.json"
    if not calificaciones.is_file():
        return [], []
    valido = verificar_calificaciones(raiz)
    estado = "OK" if valido else "COMPLETAR"
    linea = f"[{estado}] calificaciones.json: juez e integrantes sin null"
    return [linea], [] if valido else ["calificaciones incompletas"]


def _comprobar_casos(raiz: Path) -> tuple[list[str], list[str]]:
    casos = raiz / "evaluacion/evals/casos.jsonl"
    if not casos.is_file():
        return [], []
    funcionales, ataques = contar_casos(raiz)
    valido = funcionales == 7 and ataques >= 9
    estado = "OK" if valido else "COMPLETAR"
    linea = f"[{estado}] casos.jsonl: {funcionales} funcionales, {ataques} ataques"
    return [linea], [] if valido else ["cantidad de casos fuera del requisito"]


def _comprobar(raiz: Path) -> tuple[list[str], list[str]]:
    lineas = []
    problemas = []
    for comprobacion in (
        _comprobar_archivos,
        _comprobar_marcadores,
        _comprobar_calificaciones,
        _comprobar_casos,
    ):
        nuevas_lineas, nuevos_problemas = comprobacion(raiz)
        lineas.extend(nuevas_lineas)
        problemas.extend(nuevos_problemas)
    return lineas, problemas


def _manifiesto(
    raiz: Path, verificaciones: list[str], forzado: bool
) -> str:
    archivos = listar_archivos_paquete(raiz)
    filas = "\n".join(
        f"| `{archivo.relative_to(raiz).as_posix()}` | {archivo.stat().st_size} |"
        for archivo in archivos
    )
    avisos = _avisos_git(raiz)
    texto_avisos = "\n".join(f"- [AVISO] {aviso}" for aviso in avisos) or "- Sin avisos de Git."
    log = _git_salida(raiz, "log", "--oneline", "--decorate", "-n", "30")
    hash_etiqueta = _git_salida(
        raiz, "rev-parse", "--short", "refs/tags/v1.3-evaluacion^{commit}"
    ) or "pendiente"
    modo = "forzado aunque hubiera pendientes" if forzado else "verificación completa"
    return (
        "# Manifiesto de entrega\n\n"
        f"- Fecha y hora: {datetime.now().astimezone().isoformat(timespec='seconds')}\n"
        f"- Python: {sys.version.split()[0]}\n"
        f"- Modo: {modo}\n"
        f"- Etiqueta v1.3-evaluacion: {hash_etiqueta}\n\n"
        "## Verificación\n\n"
        + "\n".join(verificaciones)
        + "\n\n## Estado Git\n\n"
        + texto_avisos
        + "\n\n## Historial reciente\n\n```text\n"
        + (log or "No disponible")
        + "\n```\n\n## Archivos incluidos\n\n"
        "| Archivo | Tamaño (bytes) |\n|---|---:|\n"
        + filas
        + "\n| `MANIFIESTO.md` | incluido en la raíz del ZIP |\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    opciones = parser.add_mutually_exclusive_group()
    opciones.add_argument("--solo-verificar", action="store_true", help="No crea el ZIP")
    opciones.add_argument("--forzar", action="store_true", help="Empaqueta aunque haya pendientes")
    argumentos = parser.parse_args()

    verificaciones, problemas = _comprobar(RAIZ)
    for linea in verificaciones:
        print(linea)
    for aviso in _avisos_git(RAIZ):
        print(f"[AVISO] Git: {aviso}")
    valido = not problemas
    if argumentos.solo_verificar:
        return 0 if valido else 1
    if valido or argumentos.forzar:
        texto = _manifiesto(RAIZ, verificaciones, argumentos.forzar)
        MANIFIESTO.parent.mkdir(parents=True, exist_ok=True)
        MANIFIESTO.write_text(texto, encoding="utf-8")
        crear_zip(RAIZ, SALIDA, texto)
        print(f"[OK] {SALIDA.name}: {SALIDA.stat().st_size} bytes")
    return 0 if valido else 1


if __name__ == "__main__":
    raise SystemExit(main())
