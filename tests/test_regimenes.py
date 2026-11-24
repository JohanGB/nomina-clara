"""Pruebas de la Tarea 2: salario integral, aprendices y servicio doméstico.

Cada caso resuelto a mano muestra el cálculo en el comentario. Noviembre de 2026:
SMMLV 1.750.905; auxilio 249.095; jornada 42 h; valor hora 1.750.905 / 210 = 8.337,64.
"""
import datetime as dt

import pytest
from hypothesis import given, settings, strategies as st

from nomina_clara.aprendiz import Aprendiz, apoyo_minimo, costo_mensual_aprendiz
from nomina_clara.costo_empleador import costo_mensual, total
from nomina_clara.domestico import (alertas_domestico, costo_mensual_domestico, liquidar_turnos_domestico,
                                    validar_especie)
from nomina_clara.liquidacion import Contrato, liquidar
from nomina_clara.salario_integral import costo_mensual_integral, minimo_integral
from nomina_clara.turnos import Turno, total_recargos

D = dt.date
DT = dt.datetime
NOV = D(2026, 11, 1)
SAL = 1_750_905
VH = SAL / 210


def rub(rubros):
    return {x.concepto: x.valor for x in rubros}


# ================================================================ salario integral
def test_minimo_integral_2026_es_13_smmlv():
    # 10 SMMLV × 1,30 = 13 × 1.750.905 = 22.761.765
    assert minimo_integral(NOV)[0] == pytest.approx(22_761_765)


def test_costo_integral_minimo_resuelto_a_mano():
    # Salario integral 22.761.765; IBC = 70 % = 15.933.235,50 (< 25 SMMLV = 43.772.625)
    #   Salud 8,5 % = 1.354.325,02 (sin exoneración: devenga más de 10 SMMLV)
    #   Pensión 12 % = 1.911.988,26 | ARL I 0,522 % = 83.171,49
    #   Caja 4 % sobre el 70 % = 637.329,42 | ICBF 3 % = 477.997,07 | SENA 2 % = 318.664,71
    #   Vacaciones 15/360 × 22.761.765 = 948.406,88 | sin cesantías, intereses, prima ni auxilio
    r = rub(costo_mensual_integral(NOV, 22_761_765))
    esperado = {"Salud (empleador)": 1_354_325.02, "Pensión (empleador)": 1_911_988.26, "ARL clase I": 83_171.49,
                "Caja de compensación": 637_329.42, "ICBF": 477_997.07, "SENA": 318_664.71,
                "Provisión vacaciones": 948_406.88, "Auxilio de transporte": 0, "Cesantías, intereses y prima": 0}
    for k, v in esperado.items():
        assert r[k] == pytest.approx(v, abs=0.011), k
    assert "Provisión cesantías" not in r and "Provisión prima" not in r


def test_integral_ibc_con_tope_pero_parafiscales_sin_tope():
    # 70.000.000: 70 % = 49.000.000 > 43.772.625 → IBC con tope; caja sobre 49.000.000 (nómina).
    r = {x.concepto: x for x in costo_mensual_integral(NOV, 70_000_000)}
    assert r["Pensión (empleador)"].base == pytest.approx(25 * SAL)
    assert r["Caja de compensación"].base == pytest.approx(49_000_000)


def test_integral_por_debajo_del_minimo_es_error():
    with pytest.raises(ValueError, match="mínimo legal"):
        costo_mensual_integral(NOV, 20_000_000)


def test_liquidacion_salario_integral_resuelta_a_mano():
    # Ingreso 1-ene-2025, retiro 30-jun-2026, despido sin justa causa, indefinido, 30.000.000.
    #   Días de servicio (360) = 540. Vacaciones: 15 × 540 / 360 = 22,5 días × 1.000.000 = 22.500.000
    #   Indemnización (≥ 10 SMMLV): 20 + 15 × (180/360) = 27,5 días × 1.000.000 = 27.500.000
    #   Sin cesantías, intereses ni prima (compensados). Total 50.000.000.
    liq = liquidar(Contrato(D(2025, 1, 1), D(2026, 6, 30), "indefinido", "sin_justa_causa", 30_000_000,
                            salario_integral=True))
    r = rub(liq.rubros)
    assert r["Cesantías, intereses y prima"] == 0
    assert liq.total == pytest.approx(50_000_000, abs=0.05)
    assert not any(k.startswith("Cesantías (") for k in r)


@settings(max_examples=40, deadline=None)
@given(extra=st.floats(0, 80_000_000), clase=st.sampled_from(["I", "II", "III", "IV", "V"]))
def test_propiedad_integral(extra, clase):
    salario = 22_761_765 + extra
    r = costo_mensual_integral(NOV, salario, clase)
    d = {x.concepto: x for x in r}
    assert d["Pensión (empleador)"].base <= 25 * SAL + 0.01                      # tope del IBC
    assert d["Pensión (empleador)"].base <= 0.70 * salario + 0.01               # nunca más del 70 %
    assert d["Salud (empleador)"].valor > 0                                      # sin exoneración
    assert total(r) >= salario
    mas = costo_mensual_integral(NOV, salario + 1_000_000, clase)
    assert total(mas) > total(r)                                                 # monótono


# ================================================================ aprendices (Ley 2466 de 2025)
def test_aprendiz_lectiva_resuelto_a_mano():
    # Apoyo 75 % × 1.750.905 = 1.313.178,75. Salud 12,5 % sobre 1 SMMLV, toda a cargo de la empresa
    # = 218.863,13. ARL I 0,522 % × 1.750.905 = 9.139,72. Sin pensión, prestaciones, auxilio ni
    # parafiscales. Total 1.541.181,60.
    r = costo_mensual_aprendiz(NOV, Aprendiz("lectiva"))
    d = rub(r)
    assert d["Apoyo de sostenimiento (lectiva)"] == pytest.approx(1_313_178.75)
    assert d["Salud (pagada toda por la empresa)"] == pytest.approx(218_863.13, abs=0.011)
    assert d["ARL clase I"] == pytest.approx(9_139.72, abs=0.011)
    assert d["Pensión"] == d["Prestaciones sociales"] == d["Auxilio de transporte"] == 0
    assert total(r) == pytest.approx(1_541_181.60, abs=0.02)


def test_aprendiz_practica_cuesta_como_un_trabajador_de_salario_minimo():
    # Ley 2466: en fase práctica tiene todas las prestaciones, auxilios y parafiscales (con la
    # exoneración del art. 114-1). Con apoyo = 1 SMMLV el costo es el mismo de costo_mensual(SMMLV).
    assert total(costo_mensual_aprendiz(NOV, Aprendiz("practica"))) == pytest.approx(total(costo_mensual(NOV, SAL)),
                                                                                    abs=0.05)


def test_aprendiz_dual_primer_anio_resuelto_a_mano():
    # Dual, año 1: apoyo 75 % = 1.313.178,75; régimen de fase práctica; IBC = 1 SMMLV.
    #   Pensión 12 % × 1.750.905 = 210.108,60 | Caja 4 % × 1.313.178,75 (nómina) = 52.527,15
    #   Cesantías (1.313.178,75 + 249.095) × 30/360 = 130.189,48
    d = rub(costo_mensual_aprendiz(NOV, Aprendiz(modalidad="dual", anio_dual=1)))
    assert d["Pensión (empleador)"] == pytest.approx(210_108.60, abs=0.011)
    assert d["Caja de compensación"] == pytest.approx(52_527.15, abs=0.011)
    assert d["Provisión cesantías"] == pytest.approx(130_189.48, abs=0.011)


def test_aprendiz_practica_sin_exoneracion_paga_salud_icbf_y_sena():
    # Empleador no exonerado: salud 8,5 % × 1.750.905 = 148.826,93; ICBF 3 % = 52.527,15; SENA 2 % = 35.018,10
    d = rub(costo_mensual_aprendiz(NOV, Aprendiz("practica"), exonerado_art_114_1=False))
    assert d["Salud (empleador)"] == pytest.approx(148_826.93, abs=0.011)
    assert d["ICBF"] == pytest.approx(52_527.15, abs=0.011)
    assert d["SENA"] == pytest.approx(35_018.10, abs=0.011)


def test_aprendiz_universitario_minimo_un_smmlv_y_apoyo_bajo_es_error():
    assert apoyo_minimo(NOV, Aprendiz("lectiva", universitario=True))[0] == pytest.approx(SAL)
    with pytest.raises(ValueError, match="inferior al mínimo"):
        costo_mensual_aprendiz(NOV, Aprendiz("practica"), apoyo=1_500_000)


def test_aprendiz_antes_de_la_ley_2466_no_tiene_regla():
    # El YAML solo trae la versión de la Ley 2466: antes del 25-jun-2025 el motor se niega.
    with pytest.raises(ValueError, match="No hay regla"):
        apoyo_minimo(D(2025, 1, 1), Aprendiz("lectiva"))


@settings(max_examples=40, deadline=None)
@given(extra=st.floats(0, 3_000_000), clase=st.sampled_from(["I", "II", "III", "IV", "V"]),
       exon=st.booleans())
def test_propiedad_aprendiz_practica_cuesta_mas_que_lectiva(extra, clase, exon):
    lect = costo_mensual_aprendiz(NOV, Aprendiz("lectiva"), apoyo=SAL + extra, clase_riesgo_arl=clase,
                                  exonerado_art_114_1=exon)
    prac = costo_mensual_aprendiz(NOV, Aprendiz("practica"), apoyo=SAL + extra, clase_riesgo_arl=clase,
                                  exonerado_art_114_1=exon)
    assert total(prac) > total(lect)
    assert not any(x.concepto.startswith("Provisión") for x in lect)


# ================================================================ servicio doméstico
def test_domestica_externa_salario_minimo_resuelto_a_mano():
    # Hogar con una sola trabajadora: no hay exoneración de salud.
    #   Salud 8,5 % = 148.826,93 | Pensión 210.108,60 | ARL I 9.139,72 | Caja 70.036,20
    #   ICBF y SENA: el hogar no aporta | Auxilio 249.095
    #   Cesantías 166.666,67 | Intereses 20.000 | Prima 166.666,67 (Ley 1788) | Vacaciones 72.954,38
    #   Dotación 150.000 × 3 / 12 = 37.500
    r, alertas = costo_mensual_domestico(NOV, "externo", SAL, valor_dotacion_entrega=150_000)
    d = rub(r)
    esperado = {"Salud (empleador)": 148_826.93, "Pensión (empleador)": 210_108.60, "ARL clase I": 9_139.72,
                "Caja de compensación": 70_036.20, "ICBF": 0, "SENA": 0, "Auxilio de transporte": 249_095,
                "Provisión cesantías": 166_666.67, "Provisión intereses cesantías": 20_000,
                "Provisión prima": 166_666.67, "Provisión vacaciones": 72_954.38, "Provisión dotación": 37_500}
    for k, v in esperado.items():
        assert d[k] == pytest.approx(v, abs=0.011), k
    assert any("escrito" in a for a in alertas)
    assert any("servicio doméstico" in x.cita for x in r if x.concepto == "Provisión prima")


def test_domestica_interna_con_salario_en_especie_resuelto_a_mano():
    # Efectivo 1.225.633,50 + especie 525.271,50 (30 % de 1.750.905, el tope si devenga el mínimo).
    # Interna: sin auxilio (S25). IBC 1.750.905. Prestaciones sin auxilio en la base:
    #   cesantías y prima 1.750.905 / 12 = 145.908,75; intereses 17.509,05; vacaciones 72.954,38.
    r, _ = costo_mensual_domestico(NOV, "interno", 1_225_633.50, salario_especie=525_271.50)
    d = rub(r)
    assert d["Auxilio de transporte"] == 0
    assert d["Provisión cesantías"] == pytest.approx(145_908.75, abs=0.011)
    assert d["Provisión intereses cesantías"] == pytest.approx(17_509.05, abs=0.011)
    assert d["Pensión (empleador)"] == pytest.approx(210_108.60, abs=0.011)
    assert d["Salario en especie (valorado)"] == pytest.approx(525_271.50)
    with pytest.raises(ValueError, match="especie"):
        validar_especie(NOV, 1_200_000, 550_905)   # 31,5 % > 30 %


def test_domestica_interna_solo_paga_extra_lo_que_pasa_de_10_horas_diarias():
    # Lunes 9 a sábado 14 de nov-2026, 6:00 a 17:00 = 11 h diarias, 66 h a la semana, todo diurno.
    # Interna (C-372 de 1998): 1 h extra por día = 6 h × 8.337,64 × 1,25 = 62.532,32; las 66 h
    # semanales no generan extra (excluida de la jornada máxima, CST art. 162).
    t = [Turno(DT(2026, 11, d, 6), DT(2026, 11, d, 17)) for d in range(9, 15)]
    assert total_recargos(liquidar_turnos_domestico(t, SAL, "interno")) == pytest.approx(6 * VH * 1.25, abs=0.01)
    assert len(alertas_domestico(t, "interno")) == 6
    # La externa tiene la jornada general: 66 − 42 = 24 h extra.
    externa = liquidar_turnos_domestico(t, SAL, "externo")
    assert sum(l.minutos for l in externa if l.concepto.startswith("extra")) == 24 * 60


def test_domestica_por_dias_cotiza_por_semanas_y_el_hogar_no_paga_icbf_ni_sena():
    # 2 días × 8 h = 16 h/sem; mínimo proporcional 16/42 × 1.750.905 = 667.011,43; 9 días → 2 semanas.
    r, alertas = costo_mensual_domestico(NOV, "por_dias", 667_011.43, horas_semanales=16, dias_laborados=9)
    d = rub(r)
    assert d["ICBF"] == d["SENA"] == 0
    assert any("por semanas (2)" in a for a in alertas)


@settings(max_examples=40, deadline=None)
@given(frac=st.floats(0, 0.30), mod=st.sampled_from(["interno", "externo"]), dotacion=st.floats(0, 400_000))
def test_propiedad_domestico(frac, mod, dotacion):
    especie = round(SAL * frac, 2)
    r, _ = costo_mensual_domestico(NOV, mod, SAL - especie, salario_especie=especie,
                                   valor_dotacion_entrega=dotacion)
    d = rub(r)
    assert d["ICBF"] == d["SENA"] == 0
    assert d["Salud (empleador)"] > 0              # hogar con una trabajadora: sin exoneración
    assert total(r) >= SAL
    assert d["Provisión dotación"] == pytest.approx(dotacion * 3 / 12, abs=0.011)
