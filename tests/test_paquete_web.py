"""El paquete del navegador (web/construir.py) debe comportarse como el motor instalado."""
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import holidays
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "web"))
import construir  # noqa: E402

PRUEBA = r'''
import json, sys
sys.path[:0] = [sys.argv[1]]
import holidays, nomina_clara, os
assert os.path.normcase(holidays.__file__).startswith(os.path.normcase(sys.argv[1])), holidays.__file__
assert os.path.normcase(nomina_clara.__file__).startswith(os.path.normcase(sys.argv[1]))
from nomina_clara.web_api import revisar_quincena
fest = {str(a): sorted([d.isoformat(), n] for d, n in holidays.CO(years=a, language="es").items()) for a in range(2000, 2041)}
q = revisar_quincena({"salario_mensual": 1750905, "anio": 2026, "mes": 11, "quincena": 2,
                      "horas": {"dominicales_diurnas": 8}})
print(json.dumps({"festivos": fest, "neto": q["neto_esperado"]}))
'''


@pytest.fixture(scope="module")
def paquete(tmp_path_factory):
    salida = tmp_path_factory.mktemp("paquete")
    man = construir.construir(salida)
    destino = salida / "fs"                       # como hace Pyodide: se descomprimen en el disco virtual
    for n in ("nomina_clara.zip", "holidays_co.zip"):
        with zipfile.ZipFile(salida / n) as z:
            z.extractall(destino)
    return salida, destino, man


def test_holidays_recortado_da_los_mismos_festivos_y_el_motor_el_mismo_resultado(paquete, tmp_path):
    _, destino, _ = paquete
    script = tmp_path / "p.py"
    script.write_text(PRUEBA, encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(script), str(destino)], capture_output=True, text=True,
                       encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout)
    completo = {str(a): sorted([d.isoformat(), n] for d, n in holidays.CO(years=a, language="es").items()) for a in range(2000, 2041)}
    assert out["festivos"] == completo
    from nomina_clara.web_api import revisar_quincena
    q = revisar_quincena({"salario_mensual": 1750905, "anio": 2026, "mes": 11, "quincena": 2,
                          "horas": {"dominicales_diurnas": 8}})
    assert out["neto"] == q["neto_esperado"]


def test_paquetes_livianos_y_sin_datos(paquete):
    salida, _, man = paquete
    kb = {n: a["bytes"] / 1024 for n, a in man["archivos"].items()}
    assert kb["holidays_co.zip"] < 400 and kb["nomina_clara.zip"] < 300
    with zipfile.ZipFile(salida / "nomina_clara.zip") as z:
        nombres = z.namelist()
    assert "nomina_clara/reglas/parametros.yaml" in nombres
    assert all(n.endswith((".py", ".yaml")) for n in nombres)
    with zipfile.ZipFile(salida / "holidays_co.zip") as z:
        paises = [n for n in z.namelist() if n.startswith("holidays/countries/")]
    assert sorted(paises) == ["holidays/countries/__init__.py", "holidays/countries/colombia.py"]
    with zipfile.ZipFile(salida / "holidays_co.zip") as z:      # importlib.metadata.version("holidays") en Pyodide
        assert any(n.startswith("holidays-") and n.endswith(".dist-info/METADATA") for n in z.namelist())


def test_construccion_reproducible(paquete, tmp_path):
    _, _, man = paquete
    otro = construir.construir(tmp_path / "otra")
    assert otro["archivos"] == man["archivos"]
