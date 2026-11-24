"""Los casos de docs/casos_validados.md: el motor contra el cálculo a mano (cifras literales)."""
import datetime as dt

import pytest

from nomina_clara.aprendiz import Aprendiz, costo_mensual_aprendiz
from nomina_clara.costo_empleador import total
from nomina_clara.domestico import costo_mensual_domestico, liquidar_turnos_domestico
from nomina_clara.liquidacion import Contrato, liquidar
from nomina_clara.salario_integral import costo_mensual_integral
from nomina_clara.turnos import Turno, alertas_legales, liquidar_turnos, total_recargos
from nomina_clara.web_api import revisar_quincena

D, DT = dt.date, dt.datetime
NOV = D(2026, 11, 1)
SAL = 1_750_905
CENT = 0.005


def por_concepto(lineas):
    return {l.concepto: round(l.valor, 2) for l in lineas}


def test_caso_1_rotativo():
    ts = [Turno(DT(2026, 11, 9, 6), DT(2026, 11, 9, 18)), Turno(DT(2026, 11, 10, 6), DT(2026, 11, 10, 18)),
          Turno(DT(2026, 11, 11, 18), DT(2026, 11, 12, 6)), Turno(DT(2026, 11, 14, 18), DT(2026, 11, 15, 6)),
          Turno(DT(2026, 11, 15, 18), DT(2026, 11, 16, 6))]
    l = liquidar_turnos(ts, SAL)
    assert por_concepto(l) == {"ordinaria nocturna": 46_690.80, "extra nocturna dominical/festiva": 243_042.29,
                               "extra diurna dominical/festiva": 17_925.93,
                               "ordinaria nocturna dominical/festiva": 62_532.32, "ordinaria diurna": 0.0}
    assert total_recargos(l) == pytest.approx(370_191.34, abs=CENT)
    assert alertas_legales(ts, sector_exceptuado="seguridad") == []     # vigilancia: sin topes de extras
    assert len(alertas_legales(ts)) == 3      # en sector general, los turnos de 12 h pasan del tope de 8 + 2 h diarias


def test_caso_2_por_horas():
    sal = SAL * 24 / 42
    assert sal == pytest.approx(1_000_517.14, abs=CENT)
    ts = [Turno(DT(2026, 11, d, 8), DT(2026, 11, d, 16)) for d in range(9, 13)]
    assert por_concepto(liquidar_turnos(ts, sal, 24, valor_hora_jornada_pactada=True)) == {
        "extra diurna": 83_376.43, "ordinaria diurna": 0.0}


def test_caso_3_domestica_interna():
    ts = [Turno(DT(2026, 11, d, 6), DT(2026, 11, d, 17)) for d in range(9, 15)]
    assert total_recargos(liquidar_turnos_domestico(ts, SAL, "interno")) == pytest.approx(62_532.32, abs=CENT)
    externa = liquidar_turnos_domestico(ts, SAL, "externo")
    assert sum(x.minutos for x in externa if x.concepto.startswith("extra")) == 24 * 60


def test_caso_4_domestica_externa():
    r, _ = costo_mensual_domestico(NOV, "externo", SAL, valor_dotacion_entrega=150_000)
    assert total(r) == pytest.approx(2_901_899.17, abs=CENT)


def test_caso_5_aprendiz_lectiva():
    assert total(costo_mensual_aprendiz(NOV, Aprendiz("lectiva"))) == pytest.approx(1_541_181.59, abs=CENT)


def test_caso_6_aprendiz_practica():
    assert total(costo_mensual_aprendiz(NOV, Aprendiz("practica"))) == pytest.approx(2_715_572.24, abs=CENT)


def test_caso_7_salario_integral():
    r = {x.concepto: x.valor for x in costo_mensual_integral(NOV, 22_761_765)}
    assert r["ICBF"] == pytest.approx(477_997.06, abs=CENT)
    assert sum(r.values()) == pytest.approx(28_493_647.84, abs=CENT)


def test_caso_8_liquidacion_integral():
    liq = liquidar(Contrato(D(2025, 1, 1), D(2026, 6, 30), "indefinido", "sin_justa_causa", 30_000_000,
                            salario_integral=True))
    assert liq.dias_servicio == 540
    assert liq.total == pytest.approx(50_000_000, abs=CENT)


def test_caso_9_liquidacion_ordinaria():
    liq = liquidar(Contrato(D(2025, 2, 1), D(2026, 11, 20), "indefinido", "sin_justa_causa", 2_000_000))
    v = [r.valor for r in liq.rubros]
    assert liq.dias_servicio == 650
    assert v == pytest.approx([1_999_195.56, 213_247.53, 874_648.06, 1_805_555.56, 3_074_074.07], abs=CENT)
    assert liq.total == pytest.approx(7_966_720.78, abs=CENT)


def test_caso_10_quincena():
    q = revisar_quincena({"salario_mensual": SAL, "anio": 2026, "mes": 11, "quincena": 1, "pagado": 1_000_000,
                          "horas": {"nocturnas": 10, "dominicales_diurnas": 8, "extra_diurnas": 4}})
    assert [p["valor"] for p in q["pagos"]] == pytest.approx([875_452.50, 124_547.50, 29_181.75, 60_031.03,
                                                              41_688.21], abs=CENT)
    assert [d["valor"] for d in q["descuentos"]] == pytest.approx([40_254.14, 40_254.14], abs=CENT)
    assert q["neto_esperado"] == pytest.approx(1_050_392.71, abs=CENT)
    assert q["veredicto"] == "falta"
