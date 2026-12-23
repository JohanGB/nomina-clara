"""Servicio doméstico: interno, externo y por días.

Reglas (parametros.yaml):
- Contrato escrito y registro en la PILA (Ley 2466 de 2025, art. 33; verificado): se alerta.
- Prima de servicios desde la Ley 1788 de 2016 (CST art. 306, parágrafo; verificado).
- Interno (reside en la casa): excluido de la jornada máxima (CST art. 162), pero nunca más de
  10 horas diarias; lo que exceda se paga como extra (C-372 de 1998; verificado). Sin auxilio de
  transporte (Corte Suprema, 30-jun-1989: no lo causa quien reside en el sitio de trabajo; verificado).
- Externo: jornada general y auxilio de transporte si gana hasta 2 SMMLV.
- Por días: tiempo parcial (`tiempo_parcial.py`): mínimo proporcional, cotización por semanas.
- Salario en especie (alimentación, habitación): máximo 30 % si devenga el mínimo, 50 % en otro
  caso (CST art. 129; verificado). Es salario: entra en el IBC y en las prestaciones.
- Hogar: caja de compensación sí (Decreto 721 de 2013); SENA e ICBF no (práctica; regla
  `domestico_aportes_hogar`, por verificar porque ningún texto leído los excluye).
  La exoneración de salud del art. 114-1 ET solo si la persona natural emplea dos o más trabajadores.
- Dotación: tres entregas al año si gana hasta 2 SMMLV y lleva más de 3 meses (CST arts. 230 y 232;
  verificado). El valor de cada entrega lo informa el usuario; se provisiona por mes.
"""
from __future__ import annotations

import datetime as dt

from .costo_empleador import (Rubro, exonerado, redondear, rubros_aportes, rubros_provisiones)
from .reglas_motor import aviso_valores_anuales, regla
from .tiempo_parcial import costo_mensual_tiempo_parcial
from .turnos import Linea, Turno, alertas_legales, liquidar_turnos, validar_turnos

MODALIDADES = {"interno", "externo", "por_dias"}


def validar_especie(fecha: dt.date, salario_efectivo: float, salario_especie: float) -> str:
    """CST art. 129: tope del salario en especie sobre el salario total."""
    if salario_especie < 0 or salario_efectivo < 0:
        raise ValueError("Los salarios no pueden ser negativos")
    total = salario_efectivo + salario_especie
    if total <= 0:
        raise ValueError("El salario total debe ser positivo")
    smmlv = regla("salario_minimo", fecha)
    t = regla("salario_en_especie_tope", fecha)
    tope = t.valor["si_devenga_minimo"] if total <= smmlv.valor + 0.005 else t.valor["general"]
    if salario_especie > tope * total + 0.005:
        raise ValueError(f"Salario en especie {salario_especie:,.0f} supera el {tope:.0%} del salario total "
                         f"{total:,.0f} [{t.cita()}]")
    return t.cita()


def _ajustes_hogar(fecha: dt.date, rubros: list[Rubro]) -> list[Rubro]:
    """El hogar no aporta a SENA ni ICBF (regla por verificar)."""
    h = regla("domestico_aportes_hogar", fecha)
    for x in rubros:
        if x.concepto in ("ICBF", "SENA") and not h.valor[x.concepto.lower()]:
            x.tasa, x.valor = 0.0, 0.0
            x.cita = f"El hogar no aporta a {x.concepto} [{h.cita()}]"
    return rubros


def _dotacion(fecha: dt.date, salario_total: float, valor_entrega: float, meses_servicio: int) -> Rubro:
    d = regla("dotacion", fecha)
    smmlv = regla("salario_minimo", fecha)
    v = d.valor
    if salario_total > v["tope_smmlv"] * smmlv.valor:
        return Rubro("Provisión dotación", 0, None, 0.0, f"no aplica: gana más de {v['tope_smmlv']} SMMLV [{d.cita()}]")
    if meses_servicio <= v["antiguedad_minima_meses"]:
        return Rubro("Provisión dotación", 0, None, 0.0,
                     f"aún no: exige más de {v['antiguedad_minima_meses']} meses en la fecha de entrega [{d.cita()}]")
    mensual = valor_entrega * v["entregas_por_anio"] / 12
    return Rubro("Provisión dotación", valor_entrega, v["entregas_por_anio"] / 12, mensual,
                 f"{v['entregas_por_anio']} entregas al año ({', '.join(v['fechas'])}) de {valor_entrega:,.0f} "
                 f"[{d.cita()}]")


def costo_mensual_domestico(
    fecha: dt.date,
    modalidad: str,
    salario_efectivo: float,
    salario_especie: float = 0.0,
    horas_semanales: float | None = None,
    dias_laborados: int = 30,
    recargos_y_extras: float = 0.0,
    recargo_nocturno_ordinario: float = 0.0,
    valor_dotacion_entrega: float = 0.0,
    meses_servicio: int = 12,
    clase_riesgo_arl: str = "I",
    empleador_con_dos_o_mas_trabajadores: bool = False,
) -> tuple[list[Rubro], list[str]]:
    """Costo mensual para el hogar empleador. Devuelve (rubros, alertas)."""
    if modalidad not in MODALIDADES:
        raise ValueError(f"modalidad debe ser una de {sorted(MODALIDADES)}")
    cita_especie = validar_especie(fecha, salario_efectivo, salario_especie)
    total = salario_efectivo + salario_especie
    ce = regla("domestico_contrato_escrito", fecha)
    alertas = [*aviso_valores_anuales(fecha),
               f"El contrato debe constar por escrito y registrarse en la PILA [{ce.cita()}]"]

    if modalidad == "por_dias":
        if horas_semanales is None:
            raise ValueError("Para el trabajo por días indique horas_semanales (días por semana × horas por día)")
        rubros, resumen = costo_mensual_tiempo_parcial(
            fecha, total, horas_semanales, dias_laborados, recargos_y_extras, clase_riesgo_arl,
            empleador_con_dos_o_mas_trabajadores, recargo_nocturno_ordinario)
        alertas.append(f"Cotización {resumen.modalidad_cotizacion}; IBC {resumen.ibc:,.0f}")
    else:
        smmlv = regla("salario_minimo", fecha)
        if total + 0.005 < smmlv.valor:
            raise ValueError(f"Salario total {total:,.0f} inferior al mínimo {smmlv.valor:,.0f} a tiempo completo; "
                             "para menos horas use modalidad='por_dias'")
        aux = regla("auxilio_transporte", fecha)
        tope = regla("auxilio_transporte_tope_smmlv", fecha)
        ibc_max = regla("ibc_maximo_smmlv", fecha)
        devengado = total + recargos_y_extras
        if modalidad == "interno":
            ai = regla("domestico_auxilio_interno", fecha)
            auxilio = float(aux.valor) if ai.valor and total <= tope.valor * smmlv.valor else 0.0
            cita_aux = f"interno: sin auxilio [{ai.cita()}]" if not auxilio else aux.cita()
        else:
            auxilio = float(aux.valor) if total <= tope.valor * smmlv.valor else 0.0
            cita_aux = aux.cita() if auxilio else f"no aplica [{tope.cita()}]"
        ibc = min(max(devengado, smmlv.valor), ibc_max.valor * smmlv.valor)
        exon, cita_exon = exonerado(fecha, devengado, empleador_con_dos_o_mas_trabajadores)
        rubros = [
            Rubro("Salario en efectivo", salario_efectivo, None, salario_efectivo, "Contrato"),
            Rubro("Salario en especie (valorado)", salario_especie, None, salario_especie,
                  f"alimentación o habitación valoradas en el contrato: es salario (entra en IBC y "
                  f"prestaciones) aunque no se pague en dinero [{cita_especie}]"),
            Rubro("Recargos y horas extra", recargos_y_extras, None, recargos_y_extras, "Ver detalle de turnos"),
            Rubro("Auxilio de transporte", 0, None, auxilio, cita_aux),
        ]
        rubros += rubros_aportes(fecha, ibc, clase_riesgo_arl, exon, cita_exon)
        rubros += [Rubro(n, ibc, 0.0, 0.0, "") for n in ("ICBF", "SENA")]
        rubros += rubros_provisiones(fecha, devengado, auxilio, total + recargo_nocturno_ordinario)
        if not empleador_con_dos_o_mas_trabajadores:
            alertas.append("Persona natural con menos de dos trabajadores: no aplica la exoneración de salud "
                           f"del art. 114-1 ET [{cita_exon}]")

    pr = regla("prima_servicio_domestico", fecha)
    for x in rubros:
        if x.concepto == "Provisión prima":
            x.cita += f"; incluye al servicio doméstico [{pr.cita()}]"
    rubros = _ajustes_hogar(fecha, rubros)
    rubros.append(_dotacion(fecha, total, valor_dotacion_entrega, meses_servicio))
    if salario_especie and modalidad == "por_dias":
        alertas.append("Salario en especie en trabajo por días: revise que esté valorado en el contrato")
    return redondear(rubros), alertas


def liquidar_turnos_domestico(turnos: list[Turno], salario_mensual: float, modalidad: str) -> list[Linea]:
    """Recargos del doméstico. Interno: extra solo lo que pase de 10 h en el día (C-372 de 1998)."""
    if modalidad not in MODALIDADES:
        raise ValueError(f"modalidad debe ser una de {sorted(MODALIDADES)}")
    if modalidad == "interno":
        j = regla("domestico_jornada_interno", min(t.inicio.date() for t in turnos))
        return liquidar_turnos(turnos, salario_mensual, tope_diario_horas=j.valor["max_horas_diarias"],
                               limite_semanal=False)
    return liquidar_turnos(turnos, salario_mensual)


def alertas_domestico(turnos: list[Turno], modalidad: str) -> list[str]:
    if modalidad != "interno":
        return alertas_legales(turnos)
    orden = validar_turnos(turnos)
    por_dia: dict[dt.date, int] = {}
    for t in orden:
        m = t.inicio
        while m < t.fin:
            fin_dia = min(t.fin, dt.datetime.combine(m.date() + dt.timedelta(days=1), dt.time()))
            por_dia[m.date()] = por_dia.get(m.date(), 0) + int((fin_dia - m).total_seconds() // 60)
            m = fin_dia
    out = []
    for dia, mins in sorted(por_dia.items()):
        j = regla("domestico_jornada_interno", dia)
        if mins > j.valor["max_horas_diarias"] * 60:
            out.append(f"Día {dia}: {mins / 60:.1f} h; la trabajadora interna no puede laborar más de "
                       f"{j.valor['max_horas_diarias']} h diarias; el exceso se paga como extra [{j.cita()}]")
    return out
