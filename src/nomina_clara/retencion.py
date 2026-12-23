"""Retención en la fuente por salarios (procedimiento 1): estimación del TOPE.

Depuración (ET art. 388): pago laboral del mes − aportes obligatorios a salud y pensión (arts. 55 y 56,
no constitutivos de renta) − renta exenta del 25 % (art. 206 num. 10, tope de 790 UVT al año). La
suma de exentas y deducciones no supera el 40 % (art. 388). La base en UVT entra en la tabla del
art. 383. Valores y tabla en la regla `retencion_salarios`; UVT en la regla `uvt`.

No se restan deducciones personales (dependientes, intereses de vivienda, medicina prepagada,
aportes voluntarios ni AFC): el motor no las conoce. Por eso el resultado es el MÁXIMO que el
empleador puede retener a quien no las reporte; con ellas, la retención baja. El redondeo que
aplique el empleador no se modela.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import datetime as dt

from .reglas_motor import regla


@dataclass
class Retencion:
    valor: float                       # pesos del mes
    base_uvt: float
    detalle: list[str] = field(default_factory=list)
    citas: list[str] = field(default_factory=list)


def retencion_mensual(fecha: dt.date, pago_laboral_mes: float, aportes_obligatorios_mes: float) -> Retencion:
    """Tope de la retención del mes para un pago laboral `pago_laboral_mes` (salario, recargos y extras;
    sin auxilio de transporte) con `aportes_obligatorios_mes` del trabajador (salud, pensión y
    solidaridad). Lanza ValueError si no hay UVT ni tabla vigentes en `fecha`."""
    if pago_laboral_mes < 0 or aportes_obligatorios_mes < 0:
        raise ValueError("Los valores no pueden ser negativos")
    uvt = regla("uvt", fecha)
    if uvt.desde.year != fecha.year:     # cada resolución fija la UVT de un solo año
        raise ValueError(f"No hay UVT de {fecha.year} en las reglas")
    r = regla("retencion_salarios", fecha)
    v = r.valor
    neto = max(pago_laboral_mes - aportes_obligatorios_mes, 0.0)
    exenta = min(neto * v["renta_exenta_tasa"], v["renta_exenta_tope_uvt_anual"] * uvt.valor / 12,
                 neto * v["limite_exentas_y_deducciones"])
    base = neto - exenta
    base_uvt = base / uvt.valor
    fila = max((f for f in v["tabla"] if base_uvt > f["desde_uvt"]), key=lambda f: f["desde_uvt"],
               default=v["tabla"][0])
    ret_uvt = max(base_uvt - fila["desde_uvt"], 0.0) * fila["tarifa"] + (fila["mas_uvt"] if fila["tarifa"] else 0)
    valor = ret_uvt * uvt.valor
    detalle = [
        f"pago laboral {pago_laboral_mes:,.0f} − aportes obligatorios {aportes_obligatorios_mes:,.0f} = {neto:,.0f}",
        f"renta exenta 25 % = {exenta:,.0f} (tope {v['renta_exenta_tope_uvt_anual']} UVT al año)",
        f"base {base:,.0f} = {base_uvt:,.2f} UVT de {uvt.valor:,.0f}",
        (f"({base_uvt:,.2f} − {fila['desde_uvt']}) × {fila['tarifa']:.0%} + {fila['mas_uvt']} UVT = {ret_uvt:,.2f} UVT"
         if fila["tarifa"] else f"hasta {v['tabla'][1]['desde_uvt']} UVT no hay retención"),
    ]
    return Retencion(valor, base_uvt, detalle, [r.cita(), uvt.cita()])
