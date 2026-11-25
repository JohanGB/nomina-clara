"""Día de descanso pactado (CST art. 179, par. 3) y retención en la fuente en la vista del trabajador.

Montos de noviembre de 2026: SMMLV 1.750.905, valor hora 8.337,64, dominical 90 %, UVT 52.374.
"""
import datetime as dt

import pytest

from nomina_clara.compensatorio import descanso_compensatorio
from nomina_clara.lector_cuadros import leer_bytes
from nomina_clara.retencion import retencion_mensual
from nomina_clara.turnos import Turno, liquidar_turnos, total_recargos
from nomina_clara.web_api import analizar_cuadro, revisar_quincena

SAL = 1_750_905
VH = SAL / 210
UVT = 52_374
MIE = 2


def _t(anio: int, mes: int, dia: int, h_ini: int, h_fin: int) -> Turno:
    d = dt.date(anio, mes, dia)
    return Turno(dt.datetime.combine(d, dt.time(h_ini)), dt.datetime.combine(d, dt.time()) + dt.timedelta(hours=h_fin))


def _nov(dia, a=8, b=15):
    return _t(2026, 11, dia, a, b)


# ------------------------------------------------------------------ día de descanso pactado

def test_descanso_pactado_miercoles_domingo_trabajado_es_ordinario():
    # Lunes, martes y jueves a domingo de 8:00 a 15:00 (42 h); descansa el miércoles 11.
    lineas = liquidar_turnos([_nov(d) for d in (9, 10, 12, 13, 14, 15)], SAL, dia_descanso=MIE)
    assert total_recargos(lineas) == pytest.approx(0, abs=0.01)
    # Sin pacto, el mismo cuadro paga el domingo: 7 h × 90 %.
    sin_pacto = liquidar_turnos([_nov(d) for d in (9, 10, 12, 13, 14, 15)], SAL)
    assert total_recargos(sin_pacto) == pytest.approx(7 * VH * 0.90, abs=0.01)


def test_descanso_pactado_miercoles_trabajado_lleva_recargo_con_cita():
    lineas = liquidar_turnos([_nov(11)], SAL, dia_descanso=MIE)
    assert total_recargos(lineas) == pytest.approx(7 * VH * 0.90, abs=0.01)        # 52.527,13
    assert lineas[0].concepto == "ordinaria diurna en día de descanso"
    assert any(r.startswith("dia_descanso_pactado=") for r in lineas[0].reglas)


def test_festivo_sigue_siendo_descanso_con_dia_pactado():
    # Lunes 16-nov-2026 es festivo (Independencia de Cartagena, trasladado).
    lineas = liquidar_turnos([_nov(16)], SAL, dia_descanso=MIE)
    assert total_recargos(lineas) == pytest.approx(7 * VH * 0.90, abs=0.01)


def test_pactar_domingo_es_lo_mismo_que_no_pactar():
    ts = [_nov(d) for d in range(9, 16)]
    assert total_recargos(liquidar_turnos(ts, SAL, dia_descanso=6)) == pytest.approx(
        total_recargos(liquidar_turnos(ts, SAL)), abs=1e-6)


def test_antes_de_la_ley_2466_solo_sabado_o_domingo():
    # 13-nov-2024: rige la Ley 789 de 2002 (sábado o domingo).
    with pytest.raises(ValueError, match="sábado o domingo"):
        liquidar_turnos([_t(2024, 11, 13, 8, 15)], SAL, dia_descanso=MIE)
    # Sábado pactado en 2024: el sábado 16 lleva el recargo (75 %) y el domingo 17 no.
    sab = liquidar_turnos([_t(2024, 11, 16, 8, 15)], SAL, dia_descanso=5)
    dom = liquidar_turnos([_t(2024, 11, 17, 8, 15)], SAL, dia_descanso=5)
    assert total_recargos(sab) == pytest.approx(7 * SAL / (46 * 5) * 0.75, abs=0.01)
    assert total_recargos(dom) == pytest.approx(0, abs=0.01)


def test_dia_descanso_fuera_de_rango():
    with pytest.raises(ValueError, match="0 .lunes. a 6 .domingo."):
        liquidar_turnos([_nov(11)], SAL, dia_descanso=7)


def test_compensatorio_cuenta_el_dia_pactado_y_no_el_domingo():
    # Noviembre de 2026: trabaja los 4 miércoles (4, 11, 18, 25) y los 5 domingos; descanso pactado miércoles.
    mier = [4, 11, 18, 25]
    ts = [_nov(d) for d in mier + [1, 8, 15, 22, 29]]
    r = descanso_compensatorio(ts, 2026, 11, SAL, dia_descanso=MIE)
    assert r.dias_descanso_trabajados == [dt.date(2026, 11, d) for d in mier]
    assert r.caso == "habitual" and r.compensatorios_generados == 4
    # El compensatorio inferido nunca cae en el día pactado ni en festivo.
    for c in r.otorgados.values():
        assert c.weekday() != MIE and c != dt.date(2026, 11, 16)
    # Sin pacto cuentan los 5 domingos.
    assert len(descanso_compensatorio(ts, 2026, 11, SAL).dias_descanso_trabajados) == 5


CSV = ("empleado;fecha;entrada;salida;salario_mensual;dia_descanso\n"
       "Cajera 1;2026-11-15;08:00;15:00;1750905;Miércoles\n"
       "Cajera 1;2026-11-11;08:00;15:00;;\n"
       "Cajero 2;2026-11-15;08:00;15:00;1750905;\n").encode("utf-8")


def test_cuadro_con_columna_dia_descanso():
    c = leer_bytes(CSV, "cuadro.csv")
    assert not c.errores
    assert c.empleados["Cajera 1"].dia_descanso == MIE
    assert c.empleados["Cajero 2"].dia_descanso is None
    r = analizar_cuadro(CSV, "cuadro.csv")
    p = {x["empleado"]: x for x in r["personas"]}
    # Cajera 1: el domingo 15 es ordinario y el miércoles 11 lleva recargo. Cajero 2: el domingo lleva recargo.
    assert p["Cajera 1"]["total_recargos"] == pytest.approx(7 * VH * 0.90, abs=0.01)
    assert p["Cajera 1"]["dia_descanso"] == "miércoles"
    assert any("Día de descanso pactado: miércoles" in a for a in p["Cajera 1"]["alertas"])
    assert p["Cajero 2"]["total_recargos"] == pytest.approx(7 * VH * 0.90, abs=0.01)


def test_cuadro_dia_descanso_no_reconocido_es_error_con_celda():
    malo = CSV.replace("Miércoles".encode(), b"Funday")
    c = leer_bytes(malo, "cuadro.csv")
    assert [(e.fila, e.celda) for e in c.errores] == [(2, "F2")]


# ------------------------------------------------------------------ retención en la fuente

def test_retencion_a_mano_15_millones():
    # 15.000.000 − (600.000 + 600.000 + 150.000) = 13.650.000; exenta 25 % = 3.412.500;
    # base 10.237.500 = 195,47 UVT → (195,47 − 150) × 28 % + 10 = 22,73 UVT.
    r = retencion_mensual(dt.date(2026, 11, 30), 15_000_000, 1_350_000)
    base_uvt = 10_237_500 / UVT
    assert r.base_uvt == pytest.approx(base_uvt)
    assert r.valor == pytest.approx(((base_uvt - 150) * 0.28 + 10) * UVT, abs=0.01)     # 1.190.532
    assert round(r.valor) == 1_190_532


def test_retencion_cero_bajo_95_uvt():
    assert retencion_mensual(dt.date(2026, 11, 30), 4_000_000, 320_000).valor == 0


def test_retencion_renta_exenta_topada_en_790_uvt_al_anio():
    # 40.000.000 − 4.000.000 = 36.000.000; el 25 % (9.000.000) pasa del tope 790 × 52.374 / 12 = 3.447.955.
    r = retencion_mensual(dt.date(2026, 11, 30), 40_000_000, 4_000_000)
    base_uvt = (36_000_000 - 790 * UVT / 12) / UVT
    assert r.valor == pytest.approx(((base_uvt - 360) * 0.33 + 69) * UVT, abs=0.01)


def test_retencion_sin_uvt_verificada_es_error():
    with pytest.raises(ValueError):
        retencion_mensual(dt.date(2025, 11, 30), 15_000_000, 1_350_000)


BASE = {"salario_mensual": 15_000_000, "anio": 2026, "mes": 11, "quincena": 2, "horas": {}}


@pytest.mark.parametrize("descuento, veredicto", [(0, "bien"), (595_000, "revisar"), (1_190_532, "revisar"),
                                                  (1_300_000, "falta")])
def test_quincena_con_retencion(descuento, veredicto):
    neto = revisar_quincena(BASE)["neto_esperado"]                      # 6.825.000
    r = revisar_quincena({**BASE, "pagado": neto - descuento})
    assert r["veredicto"] == veredicto
    assert r["retencion"]["tope_mes"] == pytest.approx(1_190_532, abs=1)
    if veredicto == "falta":
        assert "faltarían 109.468" in r["mensaje"]


def test_quincena_salario_minimo_sin_retencion():
    r = revisar_quincena({"salario_mensual": SAL, "anio": 2026, "mes": 11, "quincena": 1, "pagado": 800_000})
    assert r["veredicto"] == "falta" and r["retencion"]["tope_mes"] == 0
    assert not any("retención en la fuente" in a for a in r["alertas"])


def test_quincena_sin_uvt_avisa():
    r = revisar_quincena({**BASE, "anio": 2025})
    assert "retencion" not in r
    assert any("No se estimó la retención" in a for a in r["alertas"])
