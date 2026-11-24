"""Contrato de aprendizaje (CST art. 81, modificado por la Ley 2466 de 2025, art. 21).

Desde la Ley 2466 es un contrato laboral especial a término fijo (máximo 3 años). Reglas
(parametros.yaml, todas verificadas):
- Apoyo de sostenimiento mínimo, en fracción de 1 SMMLV (`aprendiz_apoyo_sostenimiento`):
  tradicional 75 % en fase lectiva y 100 % en fase práctica; dual 75 % el primer año y 100 % el
  segundo; universitario, no menos de 1 SMMLV.
- Fase lectiva: salud y ARL pagadas por completo por la empresa; sin pensión, prestaciones,
  auxilio de transporte ni parafiscales (`aprendiz_derechos_por_fase`, `aprendiz_parafiscales`).
- Fase práctica o formación dual: régimen de trabajador dependiente (salud, pensión, ARL), todas
  las prestaciones y auxilios, y parafiscales con la exoneración del art. 114-1 ET.
- Base de cotización: 1 SMMLV «en todo caso» (Decreto 1072 de 2015, art. 2.2.6.3.3.4, par. 2).
- Para las prestaciones solo cuenta como tiempo de servicio la fase práctica (art. 2.2.6.3.3.6,
  par. 3): la provisión mensual se causa solo en los meses de fase práctica.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from .costo_empleador import (Rubro, exonerado, redondear, rubros_aportes, rubros_parafiscales_icbf_sena,
                              rubros_provisiones)
from .reglas_motor import regla

FASES = {"lectiva", "practica"}
MODALIDADES = {"tradicional", "dual"}


@dataclass(frozen=True)
class Aprendiz:
    fase: str = "lectiva"            # lectiva | practica (en formación dual se ignora: siempre aplica práctica)
    modalidad: str = "tradicional"   # tradicional | dual
    anio_dual: int = 1               # 1 o 2 (solo formación dual)
    universitario: bool = False

    def validar(self) -> None:
        if self.modalidad not in MODALIDADES:
            raise ValueError(f"modalidad debe ser una de {sorted(MODALIDADES)}")
        if self.modalidad == "tradicional" and self.fase not in FASES:
            raise ValueError(f"fase debe ser una de {sorted(FASES)}")
        if self.modalidad == "dual" and self.anio_dual not in (1, 2):
            raise ValueError("anio_dual debe ser 1 o 2")

    @property
    def regimen(self) -> str:
        """Fase cuyas garantías aplican: la formación dual recibe las de la fase práctica."""
        return "practica" if self.modalidad == "dual" else self.fase


def apoyo_minimo(fecha: dt.date, a: Aprendiz) -> tuple[float, list[str]]:
    a.validar()
    smmlv = regla("salario_minimo", fecha)
    r = regla("aprendiz_apoyo_sostenimiento", fecha)
    v = r.valor
    if a.modalidad == "dual":
        frac = v["dual"]["primer_anio" if a.anio_dual == 1 else "segundo_anio"]
    else:
        frac = v["tradicional"][a.fase]
    if a.universitario:
        frac = max(frac, v["universitario_minimo"])
    return smmlv.valor * frac, [smmlv.cita(), r.cita()]


def costo_mensual_aprendiz(
    fecha: dt.date,
    aprendiz: Aprendiz,
    apoyo: float | None = None,
    clase_riesgo_arl: str = "I",
    exonerado_art_114_1: bool = True,
) -> list[Rubro]:
    """Costo mensual de un aprendiz. `apoyo` = apoyo de sostenimiento pactado (por defecto, el mínimo)."""
    minimo, citas = apoyo_minimo(fecha, aprendiz)
    apoyo = minimo if apoyo is None else apoyo
    if apoyo + 0.005 < minimo:
        raise ValueError(f"Apoyo de sostenimiento {apoyo:,.0f} inferior al mínimo {minimo:,.0f} [{citas[1]}]")
    smmlv = regla("salario_minimo", fecha)
    der = regla("aprendiz_derechos_por_fase", fecha)
    par = regla("aprendiz_parafiscales", fecha)
    fase = aprendiz.regimen
    d = der.valor[fase]
    pf = par.valor[fase]
    ibc = smmlv.valor * par.valor["base_cotizacion_smmlv"]
    cita_ibc = f"IBC = {par.valor['base_cotizacion_smmlv']} SMMLV en todo caso [{par.cita()}]"

    r: list[Rubro] = [Rubro(f"Apoyo de sostenimiento ({fase})", apoyo, None, apoyo,
                            f"mínimo {minimo:,.0f} [{citas[1]}]")]

    if fase == "lectiva":
        st = regla("cotizacion_salud_total", fecha)
        ap = regla("aportes_empleador", fecha)
        tasa_arl = ap.valor["arl"][clase_riesgo_arl]
        r.append(Rubro("Auxilio de transporte", 0, None, 0.0, f"no aplica en fase lectiva [{der.cita()}]"))
        r.append(Rubro("Salud (pagada toda por la empresa)", ibc, st.valor["total"], ibc * st.valor["total"],
                       f"salud={st.valor['total']:.1%} sobre {ibc:,.0f}; {cita_ibc} [{st.cita()}] [{der.cita()}]"))
        r.append(Rubro(f"ARL clase {clase_riesgo_arl}", ibc, tasa_arl, ibc * tasa_arl,
                       f"arl={tasa_arl:.3%}; {cita_ibc} [{ap.cita()}]"))
        for concepto in ("Pensión", "Caja, ICBF y SENA", "Prestaciones sociales"):
            r.append(Rubro(concepto, 0, None, 0.0, f"no se causan en fase lectiva [{der.cita()}] [{par.cita()}]"))
        return redondear(r)

    # Fase práctica o formación dual: régimen de trabajador dependiente.
    aux = regla("auxilio_transporte", fecha)
    tope = regla("auxilio_transporte_tope_smmlv", fecha)
    auxilio = float(aux.valor) if d["auxilio_transporte"] and apoyo <= tope.valor * smmlv.valor else 0.0
    exon, cita_exon = exonerado(fecha, apoyo, exonerado_art_114_1 and pf["exoneracion_art_114_1"])
    r.append(Rubro("Auxilio de transporte", 0, None, auxilio,
                   f"{aux.cita()} [{der.cita()}]" if auxilio else f"no aplica [{tope.cita()}]"))
    aportes = rubros_aportes(fecha, ibc, clase_riesgo_arl, exon, cita_exon, base_caja=apoyo)
    for x in aportes:
        x.cita += "; base = apoyo pagado (nómina)" if x.concepto.startswith("Caja") else f"; {cita_ibc}"
    if not pf["caja_compensacion"]:
        aportes = [x for x in aportes if not x.concepto.startswith("Caja")]
    r += aportes
    if pf["icbf"] and pf["sena"]:
        r += rubros_parafiscales_icbf_sena(fecha, apoyo, exon, cita_exon)  # base: nómina
    r += rubros_provisiones(fecha, apoyo, auxilio, apoyo)
    for x in r[-4:]:
        x.cita += f"; solo cuenta el tiempo de fase práctica [{par.cita()}]"
    return redondear(r)
