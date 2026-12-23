"""Funciones para la página web (Pyodide): entra un dict o bytes, sale un dict listo para JSON.

No agrega reglas: arma lo que ya calcula el motor y devuelve cada peso con su cita. Tres flujos:
- `analizar_cuadro`: empleador carga un cuadro → recargos, alertas y costo total por persona.
- `revisar_quincena`: trabajador → «¿me pagaron bien esta quincena?» con pocos datos.
- `liquidar_contrato`: liquidación al terminar el contrato.

Errores de entrada → `{"error": "mensaje"}` (nunca una excepción hacia la página).
"""
from __future__ import annotations

import calendar
import datetime as dt
import re

from .compensatorio import descanso_compensatorio
from .costo_empleador import costo_mensual, total
from .lector_cuadros import leer_bytes
from .liquidacion import Contrato, FueraDeAlcance, liquidar
from .reglas_motor import DIAS_SEMANA, aviso_valores_anuales, es_dominical_o_festivo, regla, versiones
from .retencion import retencion_mensual
from .tiempo_parcial import costo_mensual_tiempo_parcial, dias_laborados_en_mes
from .turnos import Linea, Turno, alertas_descanso_semanal, alertas_legales, liquidar_turnos, total_recargos

AVISO = ("Nómina Clara es una herramienta educativa: no es asesoría jurídica ni contable. Cada valor cita la "
         "norma de la que sale; ante una duda, consulte el texto oficial o a un abogado laboral.")
NORMA_URL = "http://www.secretariasenado.gov.co/senado/basedoc/codigo_sustantivo_trabajo.html"   # CST, Senado


def _f(x: float) -> float:
    return round(float(x), 2)


def _rubro(r) -> dict:
    return {"concepto": r.concepto, "base": _f(r.base), "tasa": r.tasa, "valor": _f(r.valor), "cita": r.cita}


def _linea(l: Linea) -> dict:
    return {"concepto": l.concepto, "horas": round(l.minutos / 60, 2), "recargo": round(l.recargo, 4),
            "hora_base": l.hora_base, "valor_hora": _f(l.valor_hora), "valor": _f(l.valor), "citas": l.reglas}


_CITA = re.compile(r"\b([a-z][a-z0-9_]+)=[^;\[\]]*?\(desde (\d{4}-\d{2}-\d{2});")


def _textos(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _textos(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _textos(v)


def fuentes(salida) -> list[dict]:
    """Reglas citadas en la salida, con su texto oficial (url) y estado, para enlazarlas."""
    vistas: dict[tuple[str, str], dict] = {}
    for t in _textos(salida):
        for nombre, desde in _CITA.findall(t):
            if (nombre, desde) in vistas:
                continue
            try:
                v = next(r for r in versiones(nombre) if r.desde.isoformat() == desde)
            except (StopIteration, KeyError, ValueError):
                continue
            vistas[nombre, desde] = {"regla": nombre, "desde": desde, "fuente": v.fuente, "estado": v.estado,
                                     "url": v.url, "consultado": v.consultado.isoformat() if v.consultado else None}
    return sorted(vistas.values(), key=lambda f: f["regla"])


_MILES = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?:\.\d+)?(?!\d)(?!,\d)")


def formato_colombiano(texto: str) -> str:
    """1,750,905.50 → 1.750.905,50 en los textos para la persona (el motor usa el formato de Python)."""
    return _MILES.sub(lambda m: m.group(0).replace(",", "_").replace(".", ",").replace("_", "."), texto)


def _localizar(x, clave=None):
    if isinstance(x, str):
        return x if clave in ("url", "norma_url") else formato_colombiano(x)
    if isinstance(x, dict):
        return {k: _localizar(v, k) for k, v in x.items()}
    if isinstance(x, list):
        return [_localizar(v) for v in x]
    return x


def _seguro(fn):
    def envuelto(*a, **k):
        try:
            out = fn(*a, **k)
        except (ValueError, FueraDeAlcance, KeyError, TypeError) as e:
            return _localizar({"error": str(e), "aviso": AVISO, "norma_url": NORMA_URL})
        out["fuentes"] = fuentes(out)
        out.setdefault("aviso", AVISO)
        out.setdefault("norma_url", NORMA_URL)
        return _localizar(out)
    envuelto.__name__ = fn.__name__
    envuelto.__doc__ = fn.__doc__
    return envuelto


def _fecha(v) -> dt.date:
    return v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))


# ================================================================== empleador

@_seguro
def analizar_cuadro(contenido: bytes, nombre: str, salario_por_defecto: float | None = None,
                    clase_riesgo_arl: str = "I", exonerado_art_114_1: bool = True) -> dict:
    """Lee el cuadro y, por persona: recargos (con cita), alertas legales y costo total del mes."""
    c = leer_bytes(bytes(contenido), nombre)
    problemas = [{"fila": p.fila, "celda": p.celda, "mensaje": p.mensaje, "grave": p.grave, "texto": str(p)}
                 for p in c.problemas]
    personas = []
    meses_cuadro = sorted({(t.inicio.year, t.inicio.month) for ts in c.turnos.values() for t in ts})
    for emp, ts in c.turnos.items():
        if not ts:
            continue
        d = c.empleados.get(emp)
        salario = (d.salario_mensual if d and d.salario_mensual else None) or salario_por_defecto
        jornada = d.jornada_semanal if d else None
        sector = d.sector if d else None
        dia_descanso = d.dia_descanso if d else None
        if not salario:
            personas.append({"empleado": emp, "error": "Falta el salario mensual (columna salario_mensual o "
                                                       "salario por defecto)"})
            continue
        try:
            personas.append(_persona(emp, ts, float(salario), jornada, sector, clase_riesgo_arl, exonerado_art_114_1,
                                     dia_descanso))
        except ValueError as e:
            personas.append({"empleado": emp, "error": str(e)})
    avisos_generales = []
    if len(meses_cuadro) > 1:
        avisos_generales.append("El cuadro abarca más de un mes: los recargos se suman y el costo se calcula como un "
                                "solo mes, con las reglas vigentes en el último día del cuadro.")
    ok = [p for p in personas if "error" not in p]
    if ok:
        avisos_generales += aviso_valores_anuales(dt.date.fromisoformat(max(p["fecha_reglas"] for p in ok)))
    return {
        "formato": c.formato,
        "problemas": problemas,
        "personas": personas,
        "avisos_generales": avisos_generales,
        "total_recargos": _f(sum(p["total_recargos"] for p in ok)),
        "total_costo": _f(sum(p["costo_total"] for p in ok)),
    }


def _persona(emp, ts, salario, jornada, sector, clase, exon, dia_descanso=None) -> dict:
    lineas = liquidar_turnos(ts, salario, jornada, valor_hora_jornada_pactada=jornada is not None,
                             dia_descanso=dia_descanso)
    rec = total_recargos(lineas)
    noct_ord = sum(l.componentes.get("nocturno", 0.0) for l in lineas if l.hora_base == 0)
    alertas = list(alertas_legales(ts, jornada, sector_exceptuado=sector))
    alertas += alertas_descanso_semanal(ts)
    if dia_descanso is not None:
        r_dp = regla("dia_descanso_pactado", max(t.inicio for t in ts).date())
        alertas.append(f"Día de descanso pactado: {DIAS_SEMANA[dia_descanso]}. Ese día lleva el recargo de descanso "
                       f"obligatorio y el domingo que no es festivo es un día ordinario. El pacto debe constar por "
                       f"escrito [{r_dp.cita()}].")
    ultimo = max(t.fin for t in ts) - dt.timedelta(minutes=1)
    fecha = ultimo.date()
    for anio, mes in sorted({(t.inicio.year, t.inicio.month) for t in ts}):
        r = descanso_compensatorio(ts, anio, mes, salario, dia_descanso=dia_descanso)
        alertas += r.alertas
    if jornada is not None:
        dias = dias_laborados_en_mes(ts, fecha.year, fecha.month)
        rubros, resumen = costo_mensual_tiempo_parcial(fecha, salario, jornada, dias, rec, clase, exon, noct_ord)
        alertas.append(f"Tiempo parcial ({jornada:g} h/semana): {resumen.modalidad_cotizacion}; IBC {resumen.ibc:,.0f}")
    else:
        rubros = costo_mensual(fecha, salario, rec, clase, exon, noct_ord)
    return {
        "empleado": emp,
        "salario": _f(salario),
        "jornada_semanal": jornada,
        "sector": sector,
        "dia_descanso": DIAS_SEMANA[dia_descanso] if dia_descanso is not None else None,
        "turnos": len(ts),
        "horas": round(sum(t.minutos for t in ts) / 60, 2),
        "lineas": [_linea(l) for l in lineas],
        "total_recargos": _f(rec),
        "alertas": alertas,
        "rubros": [_rubro(r) for r in rubros],
        "costo_total": _f(total(rubros)),
        "fecha_reglas": fecha.isoformat(),
    }


# ================================================================== trabajador

CATEGORIAS = {
    # clave: (texto para la persona, ¿extra?, ¿domingo o festivo?, hora representativa)
    "nocturnas": ("horas de noche (ordinarias)", False, False, 23),
    "dominicales_diurnas": ("horas de día en domingo o festivo", False, True, 10),
    "dominicales_nocturnas": ("horas de noche en domingo o festivo", False, True, 23),
    "extra_diurnas": ("horas extra de día", True, False, 10),
    "extra_nocturnas": ("horas extra de noche", True, False, 23),
}


def _dia_representativo(inicio: dt.date, fin: dt.date, dominical: bool) -> dt.date:
    d = inicio
    while d <= fin:
        if es_dominical_o_festivo(d) == dominical:
            return d
        d += dt.timedelta(days=1)
    raise ValueError("La quincena no tiene días " + ("de domingo o festivo" if dominical else "hábiles"))


@_seguro
def revisar_quincena(datos: dict) -> dict:
    """«¿Me pagaron bien esta quincena?» Entradas: salario_mensual, anio, mes, quincena (1 o 2),
    horas por categoría (ver CATEGORIAS), dias_trabajados (por defecto los de la quincena con
    meses de 30 días: 15) y, opcional, pagado (neto recibido)."""
    salario = float(datos["salario_mensual"])
    if salario <= 0:
        raise ValueError("El salario mensual debe ser positivo")
    anio, mes, q = int(datos["anio"]), int(datos["mes"]), int(datos["quincena"])
    if q not in (1, 2):
        raise ValueError("quincena debe ser 1 (del 1 al 15) o 2 (del 16 al fin de mes)")
    ini = dt.date(anio, mes, 1 if q == 1 else 16)
    fin = dt.date(anio, mes, 15 if q == 1 else calendar.monthrange(anio, mes)[1])
    conv = regla("convencion_dias_comerciales", fin)
    dias = float(datos.get("dias_trabajados") or conv.valor["dias_mes"] / 2)
    if not 0 < dias <= conv.valor["dias_mes"] / 2:
        raise ValueError(f"dias_trabajados debe estar entre 1 y {conv.valor['dias_mes'] // 2}")
    horas = {k: float(datos.get("horas", {}).get(k) or 0) for k in CATEGORIAS}
    if any(h < 0 for h in horas.values()):
        raise ValueError("Las horas no pueden ser negativas")

    smmlv = regla("salario_minimo", fin)
    aux = regla("auxilio_transporte", fin)
    tope = regla("auxilio_transporte_tope_smmlv", fin)
    fraccion = dias / conv.valor["dias_mes"]
    alertas: list[str] = aviso_valores_anuales(fin)
    if salario + 0.005 < smmlv.valor:
        alertas.append(f"El salario mensual {salario:,.0f} es menor que el mínimo {smmlv.valor:,.0f} a tiempo completo "
                       f"[{smmlv.cita()}]. Si trabaja tiempo parcial, el mínimo es proporcional (CST art. 147).")

    pagos = [{"concepto": f"Salario ({dias:g} días)", "valor": _f(salario * fraccion),
              "cita": f"salario mensual × {dias:g}/{conv.valor['dias_mes']} [{conv.cita()}]"}]
    tiene_aux = salario <= tope.valor * smmlv.valor
    pagos.append({"concepto": "Auxilio de transporte", "valor": _f(aux.valor * fraccion if tiene_aux else 0),
                  "cita": (f"{aux.valor:,.0f} al mes × {dias:g}/{conv.valor['dias_mes']} [{aux.cita()}]" if tiene_aux
                           else f"no aplica: gana más de {tope.valor:g} SMMLV [{tope.cita()}]")})
    recargos = 0.0
    for k, (texto, extra, dom, hora) in CATEGORIAS.items():
        if not horas[k]:
            continue
        d = _dia_representativo(ini, fin, dom)
        h0 = dt.datetime.combine(d, dt.time(hora))
        lin = liquidar_turnos([Turno(h0, h0 + dt.timedelta(hours=1))], salario, limite_semanal=False,
                              todo_extra=extra)[0]
        v = lin.valor * horas[k]
        recargos += v
        pct = (lin.hora_base + lin.recargo) * 100
        pagos.append({"concepto": f"{horas[k]:g} {texto}", "valor": _f(v),
                      "cita": f"{horas[k]:g} h × {lin.valor_hora:,.2f} × {pct:g} % [{'; '.join(lin.reglas)}]"})
    devengado = sum(p["valor"] for p in pagos)

    # Descuentos de ley: salud y pensión sobre lo salarial (sin auxilio), con IBC mínimo de 1 SMMLV al mes.
    st = regla("cotizacion_salud_total", fin)
    at = regla("aportes_trabajador", fin)
    ibc_max = regla("ibc_maximo_smmlv", fin)
    salarial = salario * fraccion + recargos
    ibc = min(max(salarial, smmlv.valor * fraccion * st.valor["base_minima_smmlv"]),
              ibc_max.valor * smmlv.valor * fraccion)
    desc = [
        {"concepto": "Salud (4 %)", "valor": _f(ibc * st.valor["trabajador"]),
         "cita": f"{st.valor['trabajador']:.0%} de {ibc:,.0f} [{st.cita()}]"},
        {"concepto": "Pensión (4 %)", "valor": _f(ibc * at.valor["pension"]),
         "cita": f"{at.valor['pension']:.0%} de {ibc:,.0f} [{at.cita()}]"},
    ]
    ibc_mes = ibc / fraccion
    tasa_fsp = 0.0
    for fila in at.valor["fondo_solidaridad"]:
        lim = fila["desde_smmlv"] * smmlv.valor
        if ibc_mes >= lim - 0.005 if fila["incluye_limite"] else ibc_mes > lim + 0.005:
            tasa_fsp = fila["tasa"]
    if tasa_fsp:
        desc.append({"concepto": f"Fondo de solidaridad pensional ({tasa_fsp:.1%})", "valor": _f(ibc * tasa_fsp),
                     "cita": f"IBC mensual {ibc_mes:,.0f} [{at.cita()}]"})
    descuentos = sum(x["valor"] for x in desc)
    neto = devengado - descuentos

    # Retención en la fuente: tope del mes (sin deducciones personales). El empleador puede retenerla
    # entera en una quincena o repartirla, así que en esta quincena va de 0 a ese tope.
    pago_mes = salario + recargos
    aportes_mes = descuentos * pago_mes / salarial if salarial else 0.0
    try:
        ret = retencion_mensual(fin, pago_mes, aportes_mes)
    except ValueError:
        ret = None
        alertas.append("No se estimó la retención en la fuente: para esa fecha no hay UVT verificada en las reglas.")
    tope_ret = ret.valor if ret else 0.0
    if ret and tope_ret > 0:
        alertas.append(f"Con su salario puede haber retención en la fuente: hasta {tope_ret:,.0f} en el mes, según la "
                       "tabla del Estatuto Tributario y sin deducciones. Si usted reportó dependientes, intereses de "
                       "vivienda, medicina prepagada o aportes voluntarios, la retención es menor. La empresa puede "
                       "descontarla toda en una quincena o repartirla.")
    alertas.append("No se calculan libranzas, embargos ni otros descuentos que usted haya autorizado: si aparecen en "
                   "el desprendible, revíselos aparte.")
    out = {"periodo": f"{ini:%d/%m/%Y} a {fin:%d/%m/%Y}", "pagos": pagos, "devengado": _f(devengado),
           "descuentos": desc, "total_descuentos": _f(descuentos), "neto_esperado": _f(neto), "alertas": alertas}
    if ret:
        out["retencion"] = {"tope_mes": _f(tope_ret), "base_uvt": round(ret.base_uvt, 2), "detalle": ret.detalle,
                            "cita": "; ".join(ret.citas)}
    if datos.get("pagado") not in (None, ""):
        pagado = float(datos["pagado"])
        dif = pagado - neto
        out["pagado"] = _f(pagado)
        out["diferencia"] = _f(dif)
        if dif >= -1:
            out["veredicto"] = "bien"
            out["mensaje"] = (f"Le pagaron {pagado:,.0f}. Según lo que usted contó, lo mínimo era {neto:,.0f}: "
                              "le pagaron al menos lo que dice la ley.")
        elif dif >= -tope_ret - 1:
            out["veredicto"] = "revisar"
            out["mensaje"] = (f"Le pagaron {pagado:,.0f}; sin retención en la fuente serían {neto:,.0f}. La diferencia "
                              f"({-dif:,.0f}) cabe en la retención que la empresa puede hacer (hasta {tope_ret:,.0f} en "
                              "el mes). Busque la retención en el desprendible: si aparece por ese valor, el pago "
                              "está bien.")
        else:
            out["veredicto"] = "falta"
            sobra = (f" Aun descontando la retención más alta posible ({tope_ret:,.0f}), faltarían "
                     f"{-dif - tope_ret:,.0f}." if tope_ret > 0 else "")
            out["mensaje"] = (f"Le pagaron {pagado:,.0f}, pero según lo que usted contó debían ser al menos {neto:,.0f}. "
                              f"Faltarían {-dif:,.0f}.{sobra} Pida el desprendible y compare línea por línea.")
    return out


# ================================================================== liquidación

@_seguro
def liquidar_contrato(datos: dict) -> dict:
    """Entradas: fecha_ingreso, fecha_retiro, tipo, motivo, salario_mensual; opcionales
    fecha_fin_pactada, dias_vacaciones_disfrutados, salario_integral."""
    c = Contrato(
        fecha_ingreso=_fecha(datos["fecha_ingreso"]),
        fecha_retiro=_fecha(datos["fecha_retiro"]),
        tipo=datos["tipo"],
        motivo=datos["motivo"],
        salario_mensual=float(datos["salario_mensual"]),
        fecha_fin_pactada=_fecha(datos["fecha_fin_pactada"]) if datos.get("fecha_fin_pactada") else None,
        dias_vacaciones_disfrutados=float(datos.get("dias_vacaciones_disfrutados") or 0),
        salario_integral=bool(datos.get("salario_integral")),
    )
    liq = liquidar(c)
    return {"rubros": [_rubro(r) for r in liq.rubros], "total": liq.total, "dias_servicio": liq.dias_servicio,
            "alertas": liq.alertas, "supuestos": liq.supuestos}
