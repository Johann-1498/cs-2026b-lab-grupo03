"""Permite importar nucleo, ecorecicla_mcp, auditar, espia, traza_mcp y herramientas_mcp desde las pruebas."""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
for sub in ("servidor_mcp", "cliente", "agente"):
    sys.path.insert(0, str(BASE / sub))
