"""Salario integral: mínimo legal, costo mensual del empleador y provisiones.

Reglas (parametros.yaml):
- Mínimo: 10 SMMLV de salario más un factor prestacional de al menos el 30 % de esa cuantía, es
  decir 13 SMMLV (CST art. 132; regla `salario_integral`, verificada).
- Compensa de antemano cesantías y sus intereses, primas, recargos, horas extra y dominicales;
  NO compensa las vacaciones (CST art. 132).
- Aportes a salud, pensión y ARL sobre el 70 % (regla `salario_integral_base_aportes`, verificada
  contra la guía de la UGPP), con el tope de 25 SMMLV del IBC (`ibc_maximo_smmlv`).
- SENA, ICBF y caja «se disminuirán en un treinta por ciento» (CST art. 132): base del 70 %.
- No aplica la exoneración del art. 114-1 ET: devenga 10 SMMLV o más (se calcula con la regla, no
  se supone).
- Sin auxilio de transporte ni dotación: el salario supera 2 SMMLV (se calcula con las reglas).
"""
from __future__ import annotations

import datetime as dt

from .costo_empleador import Rubro, exonerado, redondear, rubros_aportes, rubros_parafiscales_icbf_sena
from .reglas_motor import regla


def minimo_integral(fecha: dt.date) -> tuple[float, list[str]]:
    """Salario integral mínimo = SMMLV × mínimo_smmlv × (1 + factor prestacional mínimo)."""
    smmlv = regla("salario_minimo", fecha)
    si = regla("salario_integral", fecha)
    v = si.valor
    return smmlv.valor * v["minimo_smmlv"] * (1 + v["factor_prestacional_minimo"]), [smmlv.cita(), si.cita()]


def validar_salario_integral(fecha: dt.date, salario: float) -> list[str]:
    minimo, citas = minimo_integral(fecha)
    if salario + 0.005 < minimo:
        raise ValueError(f"Salario integral {salario:,.0f} inferior al mínimo legal {minimo:,.0f} "
                         f"(10 SMMLV + 30 %; CST art. 132)")
    return citas


def costo_mensual_integral(
    fecha: dt.date,
    salario: float,
    clase_riesgo_arl: str = "I",
    exonerado_art_114_1: bool = True,
) -> list[Rubro]:
    """Costo mensual de un trabajador con salario integral pactado por escrito.

    `exonerado_art_114_1` dice si el EMPLEADOR es sujeto de la exoneración; aun así, con salario
    integral no aplica porque el trabajador devenga más de 10 SMMLV.
    """
    validar_salario_integral(fecha, salario)
    minimo, _ = minimo_integral(fecha)
    smmlv = regla("salario_minimo", fecha)
    si = regla("salario_integral", fecha)
    base = regla("salario_integral_base_aportes", fecha)
    ibc_max = regla("ibc_maximo_smmlv", fecha)
    tope_aux = regla("auxilio_transporte_tope_smmlv", fecha)
    p = regla("prestaciones_dias_por_anio", fecha)

    ibc = min(salario * base.valor["salud"], ibc_max.valor * smmlv.valor)
    base_parafiscal = salario * (1 - si.valor["parafiscales_disminucion"])
    exon, cita_exon = exonerado(fecha, salario, exonerado_art_114_1)

    r: list[Rubro] = [
        Rubro("Salario integral", salario, None, salario,
              f"pactado por escrito; mínimo legal {minimo:,.0f} [{smmlv.cita()}] [{si.cita()}]"),
        Rubro("Auxilio de transporte", 0, None, 0.0,
              f"no aplica: salario mayor a {tope_aux.valor} SMMLV [{tope_aux.cita()}]"),
    ]
    aportes = rubros_aportes(fecha, ibc, clase_riesgo_arl, exon, cita_exon, base_caja=base_parafiscal)
    for x in aportes:
        if x.concepto.startswith("Caja"):
            x.cita += f"; base 70 % (aportes «se disminuirán en un treinta por ciento») [{si.cita()}]"
        else:
            x.cita += f"; IBC = 70 % del salario integral, tope {ibc_max.valor} SMMLV [{base.cita()}] [{ibc_max.cita()}]"
    r += aportes
    for x in rubros_parafiscales_icbf_sena(fecha, base_parafiscal, exon, cita_exon):
        x.cita += f"; base 70 % [{si.cita()}]"
        r.append(x)
    vac = salario * p.valor["vacaciones"] / p.valor["base_dias_anio"]
    r.append(Rubro("Provisión vacaciones", salario, p.valor["vacaciones"] / p.valor["base_dias_anio"], vac,
                   f"{p.valor['vacaciones']}/{p.valor['base_dias_anio']} sobre el salario integral: las vacaciones "
                   f"no se compensan [{si.cita()}] [{p.cita()}]"))
    r.append(Rubro("Cesantías, intereses y prima", salario, None, 0.0,
                   f"compensadas en el factor prestacional [{si.cita()}]"))
    return redondear(r)
