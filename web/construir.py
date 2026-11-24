"""Arma los paquetes que la página carga en Pyodide (`web/paquete/`), a partir del código instalado.

    python web/construir.py

- `nomina_clara.zip`: el motor (src/nomina_clara) con reglas/parametros.yaml, sin cambios.
- `holidays_co.zip`: la librería `holidays` recortada a Colombia (de 12 MB a lo que usa
  `holidays.CO`): sin los demás países ni el calendario financiero, y solo la traducción al español. Una
  prueba comprueba que da los mismos festivos que la librería completa entre 2000 y 2040.
- `openpyxl.zip`: openpyxl y et_xmlfile (solo se cargan si se sube un .xlsx).
- `manifiesto.json`: tamaños y versiones (la página lo muestra mientras carga).

pyyaml, python-dateutil y six vienen de la distribución de Pyodide. Ningún dato de personas entra
en estos paquetes: solo código y reglas.
"""
from __future__ import annotations

import hashlib
import importlib.metadata as md
import json
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "web" / "paquete"
PYODIDE = "0.29.5"
FECHA_FIJA = (2026, 1, 1, 0, 0, 0)          # zip reproducible: mismas entradas, mismos bytes

COUNTRIES_INIT = '''"""Recorte para Nómina Clara: solo Colombia (ver web/construir.py)."""
from holidays.countries.colombia import Colombia, CO, COL
'''


def _agregar(z: zipfile.ZipFile, ruta: Path, nombre: str, contenido: bytes | None = None) -> None:
    info = zipfile.ZipInfo(nombre, FECHA_FIJA)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.external_attr = 0o644 << 16
    z.writestr(info, contenido if contenido is not None else ruta.read_bytes())


def _zip_paquete(destino: Path, carpeta: Path, raiz_zip: str, incluir=lambda rel: True, extra=None) -> None:
    archivos = sorted(p for p in carpeta.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                      and p.suffix not in (".pyc", ".pyo"))
    with zipfile.ZipFile(destino, "w") as z:
        for p in archivos:
            rel = p.relative_to(carpeta).as_posix()
            if incluir(rel):
                _agregar(z, p, f"{raiz_zip}/{rel}")
        for nombre, contenido in sorted((extra or {}).items()):
            _agregar(z, None, nombre, contenido)


def _carpeta(modulo: str) -> Path:
    m = __import__(modulo)
    return Path(m.__file__).parent


def _licencia(dist: str) -> dict[str, bytes]:
    out = {}
    for f in md.distribution(dist).files or []:
        if "LICENSE" in f.name.upper() or "LICENCE" in f.name.upper():
            out[f"licencias/{dist}/{f.name}"] = Path(f.locate()).read_bytes()
    return out


def incluir_holidays(rel: str) -> bool:
    if rel.startswith("locale/"):
        return rel == "locale/es/LC_MESSAGES/CO.mo"         # nombres en español (el motor usa language="es")
    if rel.startswith("financial/") and rel != "financial/__init__.py":
        return False
    if rel.startswith("countries/"):
        return rel == "countries/colombia.py"
    return rel.endswith(".py") or rel == "py.typed"


def construir(salida: Path = SALIDA) -> dict:
    salida.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(RAIZ / "src"))
    _zip_paquete(salida / "nomina_clara.zip", RAIZ / "src" / "nomina_clara", "nomina_clara",
                 lambda rel: rel.endswith((".py", ".yaml")))
    v = md.version("holidays")
    metadatos = f"Metadata-Version: 2.1\nName: holidays\nVersion: {v}\n".encode()   # holidays/version.py lo lee
    _zip_paquete(salida / "holidays_co.zip", _carpeta("holidays"), "holidays", incluir_holidays,
                 {"holidays/countries/__init__.py": COUNTRIES_INIT.encode(), **_licencia("holidays"),
                  f"holidays-{v}.dist-info/METADATA": metadatos})
    xl = salida / "openpyxl.zip"
    _zip_paquete(xl, _carpeta("openpyxl"), "openpyxl", lambda rel: rel.endswith(".py"),
                 {**_licencia("openpyxl"), **_licencia("et_xmlfile")})
    with zipfile.ZipFile(xl, "a") as z:
        for p in sorted(_carpeta("et_xmlfile").rglob("*.py")):
            _agregar(z, p, "et_xmlfile/" + p.relative_to(_carpeta("et_xmlfile")).as_posix())
    man = {"pyodide": PYODIDE, "paquetes_pyodide": ["pyyaml", "python-dateutil", "six"], "archivos": {}}
    for f in sorted(salida.glob("*.zip")):
        b = f.read_bytes()
        man["archivos"][f.name] = {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()[:16]}
    man["versiones"] = {d: md.version(d) for d in ("holidays", "openpyxl", "et_xmlfile")}
    (salida / "manifiesto.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    return man


if __name__ == "__main__":
    m = construir()
    for n, a in m["archivos"].items():
        print(f"{n}: {a['bytes'] / 1024:,.0f} KB")
