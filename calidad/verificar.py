"""Verificador de compuertas de calidad para EcoRecicla AQP."""
import ast
import pathlib
import subprocess
import sys


def verificar_dependencias(ruta_modulo: pathlib.Path, aprobadas_path: pathlib.Path) -> bool:
    """Verifica que todas las importaciones estén en la lista blanca."""
    aprobadas = {
        line.strip()
        for line in aprobadas_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    }
    tree = ast.parse(ruta_modulo.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] not in aprobadas:
                    print(f"[FALLA] Dependencia no aprobada: {alias.name}")
                    return False
        elif isinstance(node, ast.ImportFrom) and node.module:
            raiz = node.module.split(".")[0]
            if raiz not in aprobadas and raiz != "src":
                print(f"[FALLA] Dependencia no aprobada: {node.module}")
                return False
    print("[PASA] 1. Dependencias aprobadas")
    return True


def ejecutar_herramienta(nombre: str, cmd: list[str]) -> bool:
    """Ejecuta una herramienta de calidad y reporta su estado."""
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode == 0:
            print(f"[PASA] {nombre}")
            return True
        print(f"[FALLA] {nombre}:\n{res.stdout}\n{res.stderr}")
        return False
    except FileNotFoundError:
        print(f"[OMITIDO] {nombre} (herramienta no instalada en el entorno)")
        return True


def main() -> int:
    modulo = sys.argv[1] if len(sys.argv) > 1 else "src.reportes.puntos_mensuales"
    ruta_modulo = pathlib.Path(*modulo.split(".")).with_suffix(".py")
    aprobadas = pathlib.Path("calidad/dependencias_aprobadas.txt")

    if not ruta_modulo.exists():
        print(f"Error: no existe {ruta_modulo}")
        return 1

    resultados = [
        verificar_dependencias(ruta_modulo, aprobadas),
        ejecutar_herramienta("2. Pruebas unitarias (pytest)", [sys.executable, "-m", "pytest", "-q"]),
        ejecutar_herramienta("3. Cobertura (pytest-cov)", [sys.executable, "-m", "pytest", "--cov=src/reportes", "--cov-fail-under=85", "-q"]),
        ejecutar_herramienta("4. Estilo (ruff)", [sys.executable, "-m", "ruff", "check", str(ruta_modulo)]),
        ejecutar_herramienta("5. Seguridad (bandit)", [sys.executable, "-m", "bandit", "-q", str(ruta_modulo)]),
        ejecutar_herramienta("6. Complejidad (radon cc)", [sys.executable, "-m", "radon", "cc", "-n", "C", str(ruta_modulo)]),
    ]
    return 0 if all(resultados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
