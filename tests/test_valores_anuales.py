"""El 1 de enero, si el decreto del año aún no está en las reglas, el motor lo dice.

El año se calcula desde el YAML para que las pruebas sigan sirviendo al agregar 2027, 2028...
"""
import datetime as dt

import pytest

from nomina_clara.domestico import costo_mensual_domestico
from nomina_clara.liquidacion import Contrato, liquidar
from nomina_clara.reglas_motor import aviso_valores_anuales, versiones
from nomina_clara.retencion import retencion_mensual
from nomina_clara.web_api import analizar_cuadro, revisar_quincena

ULTIMO = max(versiones(n)[-1].desde.year for n in ("salario_minimo", "auxilio_transporte"))
SIN_REGLAS = max(ULTIMO, versiones("uvt")[-1].desde.year) + 1
AL_DIA = min(versiones(n)[-1].desde.year for n in ("salario_minimo", "auxilio_transporte"))


def _avisa(alertas):
    return any(a.startswith("ATENCIÓN") and str(SIN_REGLAS) in a and str(ULTIMO) in a for a in alertas)


def test_solo_avisa_cuando_falta_el_ano():
    assert aviso_valores_anuales(dt.date(AL_DIA, 12, 31)) == []
    assert aviso_valores_anuales(dt.date(2025, 6, 1)) == []
    assert _avisa(aviso_valores_anuales(dt.date(SIN_REGLAS, 1, 1)))


def test_quincena_del_ano_sin_reglas():
    datos = {"salario_mensual": 5_000_000, "mes": 1, "quincena": 1}
    r = revisar_quincena({**datos, "anio": SIN_REGLAS})
    assert _avisa(r["alertas"]) and "retencion" not in r       # tampoco estima con la UVT vieja
    assert any("no hay UVT" in a for a in r["alertas"])
    assert not any(a.startswith("ATENCIÓN") for a in revisar_quincena({**datos, "anio": AL_DIA})["alertas"])


def test_cuadro_del_ano_sin_reglas():
    csv = f"empleado,fecha,hora_inicio,hora_fin,salario_mensual\nAna,{{}}-01-12,08:00,15:00,2500000\n"
    assert _avisa(analizar_cuadro(csv.format(SIN_REGLAS).encode(), "c.csv")["avisos_generales"])
    assert analizar_cuadro(csv.format(AL_DIA).encode(), "c.csv")["avisos_generales"] == []


def test_liquidacion_y_domestico_del_ano_sin_reglas():
    c = Contrato(dt.date(ULTIMO, 3, 1), dt.date(SIN_REGLAS, 1, 15), "indefinido", "renuncia", 2_000_000)
    assert _avisa(liquidar(c).alertas)
    _, alertas = costo_mensual_domestico(dt.date(SIN_REGLAS, 1, 31), "externo", 2_500_000)
    assert _avisa(alertas)


def test_la_uvt_solo_sirve_para_su_ano():
    with pytest.raises(ValueError, match="UVT"):
        retencion_mensual(dt.date(SIN_REGLAS, 1, 31), 8_000_000, 640_000)
