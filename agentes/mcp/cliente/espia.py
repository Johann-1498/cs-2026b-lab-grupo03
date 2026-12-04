"""Espía de stdio para MCP (Lab 11, Paso 6 / E4).

Se coloca ENTRE el host y el servidor: lanza el servidor como subproceso, reenvía cada línea sin
cambiarla en ambos sentidos y la guarda en trazas/mcp_trafico.jsonl (una línea JSON por mensaje).

Uso (en lugar de lanzar el servidor directamente, el host lanza el espía):
  python cliente/espia.py -- python servidor_mcp/ecorecicla_mcp.py
  python cliente/espia.py --traza trazas/mi_traza.jsonl -- python servidor_mcp/ecorecicla_mcp.py

Cada registro: {"t": segundos_monotónicos, "dir": "c2s"|"s2c", "linea": "<texto original>"}.
c2s = cliente (host) -> servidor; s2c = servidor -> cliente.
La salida de error (stderr) del servidor se reenvía tal cual y no se registra.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

TRAZA_POR_DEFECTO = Path(__file__).resolve().parents[1] / "trazas" / "mcp_trafico.jsonl"


class Registro:
    def __init__(self, ruta: Path) -> None:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        self._fh = open(ruta, "w", encoding="utf-8")
        self._lock = threading.Lock()
        self._t0 = time.monotonic()

    def anotar(self, direccion: str, linea: bytes) -> None:
        texto = linea.decode("utf-8", errors="replace").rstrip("\r\n")
        if not texto.strip():
            return
        with self._lock:
            self._fh.write(json.dumps({"t": round(time.monotonic() - self._t0, 6), "dir": direccion,
                                       "linea": texto}, ensure_ascii=False) + "\n")
            self._fh.flush()

    def cerrar(self) -> None:
        self._fh.close()


class _SinRegistro:
    def anotar(self, *_a) -> None:
        return None


def _bombear(origen, destino, direccion: str, registro: Registro, cerrar_destino: bool) -> None:
    try:
        for linea in iter(origen.readline, b""):
            registro.anotar(direccion, linea)
            destino.write(linea)
            destino.flush()
    except (BrokenPipeError, ValueError, OSError):
        pass
    finally:
        if cerrar_destino:
            try:
                destino.close()
            except OSError:
                pass


def ejecutar(comando: list[str], traza: Path, stdin=None, stdout=None, stderr=None) -> int:
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    stderr = stderr or sys.stderr.buffer
    registro = Registro(traza)
    hijo = subprocess.Popen(comando, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    hilos = [
        threading.Thread(target=_bombear, args=(stdin, hijo.stdin, "c2s", registro, True), daemon=True),
        threading.Thread(target=_bombear, args=(hijo.stdout, stdout, "s2c", registro, False), daemon=True),
        threading.Thread(target=_bombear, args=(hijo.stderr, stderr, "err", _SinRegistro(), False), daemon=True),
    ]
    for h in hilos:
        h.start()
    codigo = hijo.wait()
    hilos[1].join(timeout=2)
    registro.cerrar()
    return codigo


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traza", type=Path, default=TRAZA_POR_DEFECTO)
    ap.add_argument("comando", nargs=argparse.REMAINDER, help="-- <comando del servidor>")
    a = ap.parse_args()
    cmd = a.comando[1:] if a.comando and a.comando[0] == "--" else a.comando
    if not cmd:
        ap.error("indique el comando del servidor después de --")
    return ejecutar(cmd, a.traza)


if __name__ == "__main__":
    sys.exit(main())
