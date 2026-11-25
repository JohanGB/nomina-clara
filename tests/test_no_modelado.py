"""Casos que la ley prevé y el motor NO modela (docs/decisiones.md, D8).

Cada prueba dice qué debería pasar según el texto leído y está marcada `xfail(strict=True)`: hoy
falla a propósito. Si alguien modela el caso, la prueba empieza a pasar, pytest lo marca como error
(XPASS estricto) y hay que quitar la marca. Lo que el motor calcula hoy en cada caso está en
`docs/no_modelado.md`.

Montos de noviembre de 2026: SMMLV 1.750.905, jornada máxima 42 h, valor hora 8.337,64, recargo
dominical 90 %.
"""
import datetime as dt

import pytest

from nomina_clara.tiempo_parcial import costo_mensual_tiempo_parcial
from nomina_clara.turnos import Turno, liquidar_turnos, total_recargos
from nomina_clara.web_api import revisar_quincena

SAL = 1_750_905
VH = SAL / 210                     # 8.337,64
LUNES = dt.date(2026, 11, 9)       # semana del 9 al 15-nov-2026: sin festivos; el 15 es domingo


def _t(dia: int, h_ini: int, h_fin: int) -> Turno:
    d = dt.date(2026, 11, dia)
    ini = dt.datetime.combine(d, dt.time(h_ini))
    fin = dt.datetime.combine(d, dt.time()) + dt.timedelta(hours=h_fin)
    return Turno(ini, fin)


# 1. Jornada de 36 h en turnos sucesivos ------------------------------------------------------
# CST art. 161, lit. d (texto de la Ley 2101 de 2021, leído en el Senado el 2026-11-24): turnos de
# hasta 6 h al día y 36 a la semana, sin solución de continuidad; «En este caso no habrá lugar a
# recargo nocturno ni al previsto para el trabajo dominical o festivo». Arts. 180 y 181: solo hay
# compensatorio si se labora en domingo.

@pytest.mark.xfail(strict=True, reason="No modelado: el motor no sabe que el turno es de 36 h sucesivas "
                                        "y cobra nocturno y dominical")
def test_turnos_sucesivos_36h_sin_recargo_nocturno_ni_dominical():
    # Martes 10 a domingo 15, de 00:00 a 06:00: 6 turnos de 6 h = 36 h, todas nocturnas, una dominical.
    turnos = [_t(d, 0, 6) for d in range(10, 16)]
    lineas = liquidar_turnos(turnos, SAL, jornada_semanal_pactada=36, turnos_sucesivos_36h=True)
    assert total_recargos(lineas) == pytest.approx(0, abs=0.01)


# 2. Día de descanso distinto al domingo ------------------------------------------------------
# CST art. 179, par. 3 (Ley 2466 de 2025, art. 14, leído en el Senado el 2026-11-24): «Las partes
# del contrato de trabajo podrán convenir por escrito que su día de descanso sea distinto al
# domingo». Si se pacta el miércoles, el miércoles es el día de descanso obligatorio y el domingo
# (que no sea festivo) es un día ordinario.

@pytest.mark.xfail(strict=True, reason="No modelado: el motor trata siempre el domingo como día de descanso")
def test_descanso_pactado_miercoles_domingo_trabajado_es_ordinario():
    # Lunes, martes y jueves a domingo de 8:00 a 15:00 (6 × 7 h = 42 h); descansa el miércoles 11.
    turnos = [_t(d, 8, 15) for d in (9, 10, 12, 13, 14, 15)]
    lineas = liquidar_turnos(turnos, SAL, dia_descanso=2)          # 2 = miércoles (weekday)
    assert total_recargos(lineas) == pytest.approx(0, abs=0.01)


@pytest.mark.xfail(strict=True, reason="No modelado: el día pactado de descanso no lleva recargo en el motor")
def test_descanso_pactado_miercoles_trabajado_lleva_recargo():
    # Trabaja el miércoles 11 (su día de descanso pactado) de 8:00 a 15:00.
    lineas = liquidar_turnos([_t(11, 8, 15)], SAL, dia_descanso=2)
    assert total_recargos(lineas) == pytest.approx(7 * VH * 0.90, abs=0.01)    # 52.527,13


# 3. Empleador que se acoge al 100 % dominical antes de 2027 ------------------------------------
# CST art. 179, parágrafo transitorio: «Lo anterior, sin perjuicio de que, a la entrada en vigencia de
# la presente Ley, el empleador se acoja al recargo del 100%».

@pytest.mark.xfail(strict=True, reason="No modelado: el motor aplica siempre la escala 80/90/100 %")
def test_empleador_acogido_al_100_dominical_en_2026():
    # Domingo 15-nov-2026, 8:00 a 15:00: 7 h × 8.337,64 × 100 % = 58.363,50 (el motor da 90 %: 52.527,13).
    lineas = liquidar_turnos([_t(15, 8, 15)], SAL, recargo_dominical_pleno=True)
    assert total_recargos(lineas) == pytest.approx(7 * VH * 1.00, abs=0.01)


# 4. Cotización a tiempo parcial de microempresas y hogares -------------------------------------
# Ley 2466 de 2025, art. 34 («Medidas de formalización y aportes a la Seguridad Social en
# Microempresas y hogares»): «podrán realizar pagos a la seguridad social a tiempo parcial» computados
# en semanas al cerrar el mes. Sin reglamentación conocida, no hay cifra que esperar; lo mínimo es
# que el motor avise que existe esa vía cuando el empleador es micro u hogar.

@pytest.mark.xfail(strict=True, reason="No modelado: no hay forma de decir que el empleador es micro u hogar, "
                                        "ni aviso del art. 34")
def test_micro_u_hogar_tiempo_parcial_avisa_art_34():
    # 21 h a la semana, los 30 días del mes, salario proporcional 875.453 (medio SMMLV).
    _, resumen = costo_mensual_tiempo_parcial(dt.date(2026, 11, 30), 875_453, 21, 30,
                                              empleador_micro_u_hogar=True)
    # Hoy el resumen no trae avisos: cotiza el mes completo con IBC de 1 SMMLV (Decreto 2616 de 2013).
    assert any("2466" in a and "34" in a for a in getattr(resumen, "avisos", []))


# 5. Retención en la fuente en la vista del trabajador ----------------------------------------
# Quien gana 15.000.000 al mes tiene retención (ET arts. 383 y 206, num. 10; UVT 2026 = 52.374,
# Resolución DIAN 000238 de 2025, verificada en Factura Viva). Estimación del mes, procedimiento 1:
#   ingreso 15.000.000 − salud 600.000 − pensión 600.000 − solidaridad 150.000 = 13.650.000
#   renta exenta 25 % = 3.412.500 (por debajo del tope de 790 UVT al año)  → base 10.237.500 = 195,47 UVT
#   (195,47 − 150) × 28 % + 10 UVT = 22,73 UVT ≈ 1.190.600 al mes, unos 595.000 por quincena.
# (La tabla del art. 383 se tomó de memoria y no se ha leído en el texto oficial: es una estimación.)
# Si el desprendible trae esa retención, el pago está bien; la vista no puede decir «falta».

@pytest.mark.xfail(strict=True, reason="No modelado: la vista no calcula retención y declara «falta» un "
                                        "pago que la retención explica")
def test_quincena_con_retencion_no_se_declara_faltante():
    base = {"salario_mensual": 15_000_000, "anio": 2026, "mes": 11, "quincena": 2, "horas": {}}
    neto_sin_retencion = revisar_quincena(base)["neto_esperado"]        # 6.825.000
    r = revisar_quincena({**base, "pagado": neto_sin_retencion - 595_000})
    assert r["veredicto"] != "falta"
