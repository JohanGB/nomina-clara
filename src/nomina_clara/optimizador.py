"""Optimizador de turnos: cubrir la demanda cumpliendo la ley al menor costo.

Programación entera con PuLP y el solucionador CBC (gratuitos, corren en CPU).

Entrada: plantillas de turno (hora de inicio y duración en horas enteras), trabajadores (salario,
jornada pactada, sector, días no disponibles, plantillas permitidas) y demanda de personas por
franja de una hora. Salida: un cuadro de turnos por trabajador.

**Costo = el del motor de recargos, exacto, sin copiar reglas.** El motor (`turnos.liquidar_turnos`)
valora cada minuto por separado y marca como extra los últimos minutos de la semana que pasan del
límite. Por eso el costo de un cuadro se descompone, sin aproximación, en:
  - el valor ordinario de cada hora trabajada, más
  - la prima (valor como extra − valor ordinario) de las horas que caen en la cola extra de la semana.
Ambas tablas se calculan con `turnos.valor_tramo`, que llama al motor. El modelo representa la cola
extra con variables binarias por tramo (pedazo de turno dentro de un día calendario, en orden
cronológico). `costo_motor` de la solución se recalcula con el motor y coincide con `costo_modelo`.

Restricciones (todas leídas de las reglas del YAML):
  - un turno por día y sin solapes (un turno nocturno termina al día siguiente);
  - tope diario: jornada diaria ordinaria + tope de extras diarias (8 + 2 h), por día calendario;
  - tope semanal: límite de la semana (jornada pactada o máxima legal, la menor) + 12 h extra;
    los sectores exceptuados (seguridad, salud) no tienen estos topes;
  - descanso semanal: al menos un día calendario libre en cada semana (24 h continuas);
  - compensatorio (opcional, por defecto sí): por cada domingo o festivo trabajado en una semana,
    un día laborable libre en la semana siguiente, si esa semana está en el horizonte (las del final
    quedan como alerta). Los festivos cuentan según `compensatorio_incluye_festivos`.
  - demanda: en cada franja, al menos las personas pedidas.

La función objetivo es lo que se paga ADEMÁS de los salarios (recargos y horas extra): los salarios
son fijos. Los aportes y prestaciones sobre recargos crecen con ellos y no cambian el óptimo.
"""
from __future__ import annotations

import datetime as dt
import itertools
import time
from dataclasses import dataclass, field

import pulp

from .compensatorio import descanso_compensatorio
from .reglas_motor import es_dominical_o_festivo, es_festivo, regla
from .turnos import (Turno, alertas_descanso_semanal, alertas_legales, limite_semanal_legal, liquidar_turnos,
                     total_recargos, valor_tramo)

H = dt.timedelta(hours=1)
DIA = dt.timedelta(days=1)
DIAS_CORTOS = ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"]


# ------------------------------------------------------------------ datos

@dataclass(frozen=True)
class Plantilla:
    nombre: str
    hora_inicio: int     # 0 a 23
    horas: int           # duración en horas enteras (1 a 12)

    def __post_init__(self):
        if not 0 <= self.hora_inicio <= 23 or not 1 <= self.horas <= 12:
            raise ValueError(f"Plantilla {self.nombre}: hora de inicio 0-23 y duración de 1 a 12 h")

    def turno(self, dia: dt.date) -> Turno:
        ini = dt.datetime.combine(dia, dt.time(self.hora_inicio))
        return Turno(ini, ini + self.horas * H)


@dataclass
class Trabajador:
    nombre: str
    salario: float
    jornada_semanal_pactada: int | None = None      # None = máxima legal; tiempo parcial = horas pactadas
    sector_exceptuado: str | None = None            # "seguridad" | "salud" | None
    no_disponible: set[dt.date] = field(default_factory=set)
    plantillas: set[str] | None = None              # None = todas

    @property
    def jornada_valor_hora(self) -> int | None:
        """Tiempo parcial: el valor hora usa la jornada pactada (como `tiempo_parcial.py`)."""
        return self.jornada_semanal_pactada


@dataclass
class Problema:
    inicio: dt.date                         # un lunes
    semanas: int
    plantillas: list[Plantilla]
    trabajadores: list[Trabajador]
    demanda: dict[dt.datetime, int]         # inicio de la franja de 1 h -> personas
    exigir_compensatorio: bool = True

    def __post_init__(self):
        if self.inicio.weekday() != 0:
            raise ValueError("El horizonte debe empezar un lunes")
        if self.semanas < 1:
            raise ValueError("semanas debe ser al menos 1")
        nombres = [t.nombre for t in self.trabajadores]
        if len(set(nombres)) != len(nombres):
            raise ValueError("Hay trabajadores con el mismo nombre")
        for t in self.trabajadores:
            if t.jornada_semanal_pactada is not None and (t.jornada_semanal_pactada <= 0 or
                                                          t.jornada_semanal_pactada != int(t.jornada_semanal_pactada)):
                raise ValueError(f"{t.nombre}: la jornada pactada debe ser un número entero positivo de horas")

    @property
    def dias(self) -> list[dt.date]:
        return [self.inicio + i * DIA for i in range(7 * self.semanas)]

    @property
    def lunes(self) -> list[dt.date]:
        return [self.inicio + 7 * k * DIA for k in range(self.semanas)]


def demanda_por_horas(inicio: dt.date, semanas: int, entre_semana: dict[int, int],
                      fin_de_semana: dict[int, int] | None = None) -> dict[dt.datetime, int]:
    """Demanda que se repite cada día: {hora del día: personas}. `fin_de_semana` aplica a sábados,
    domingos y festivos (por defecto, la misma que entre semana)."""
    fds = entre_semana if fin_de_semana is None else fin_de_semana
    out = {}
    for i in range(7 * semanas):
        d = inicio + i * DIA
        patron = fds if d.weekday() >= 5 or es_festivo(d) else entre_semana
        for h, n in patron.items():
            if n:
                out[dt.datetime.combine(d, dt.time(h))] = n
    return out


@dataclass
class Solucion:
    estado: str
    turnos: dict[str, list[Turno]]
    asignacion: dict[str, dict[dt.date, str]]
    costo_modelo: float
    costo_motor: float
    segundos: float
    variables: int
    restricciones: int
    alertas: list[str] = field(default_factory=list)

    def cuadro(self, dias: list[dt.date]) -> str:
        """Tabla de texto: una fila por trabajador, una columna por día."""
        cab = f"{'Trabajador':14}" + "".join(f"{DIAS_CORTOS[d.weekday()]} {d.day:02d}".rjust(7) for d in dias)
        filas = [cab]
        for n, asig in self.asignacion.items():
            filas.append(f"{n[:14]:14}" + "".join(asig.get(d, "-").rjust(7) for d in dias))
        return "\n".join(filas)


# ------------------------------------------------------------------ piezas y tablas de costo

def _piezas(p: Plantilla, dia: dt.date) -> list[tuple[dt.date, dt.datetime, dt.datetime]]:
    """Partes del turno por día calendario: [(día, inicio, fin)]."""
    t = p.turno(dia)
    medianoche = dt.datetime.combine(dia + DIA, dt.time())
    if t.fin <= medianoche:
        return [(dia, t.inicio, t.fin)]
    return [(dia, t.inicio, medianoche), (dia + DIA, medianoche, t.fin)]


class _Tablas:
    """Valor ordinario y valor como extra de cada hora, calculados con el motor (valor_tramo)."""

    def __init__(self):
        self._cache: dict[tuple, tuple[float, float]] = {}

    def hora(self, w: Trabajador, h: dt.datetime) -> tuple[float, float]:
        k = (w.salario, w.jornada_valor_hora, h)
        if k not in self._cache:
            self._cache[k] = (valor_tramo(h, h + H, w.salario, False, w.jornada_valor_hora),
                              valor_tramo(h, h + H, w.salario, True, w.jornada_valor_hora))
        return self._cache[k]

    def ordinario(self, w, ini, fin) -> float:
        return sum(self.hora(w, ini + i * H)[0] for i in range(int((fin - ini) / H)))

    def prima_cola(self, w, ini, fin, m: int) -> float:
        """Prima de las últimas m horas del tramo si son extra."""
        n = int((fin - ini) / H)
        return sum(self.hora(w, ini + i * H)[1] - self.hora(w, ini + i * H)[0] for i in range(n - m, n))


def _limites(w: Trabajador, lunes: dt.date, dia: dt.date) -> tuple[int, float | None, float | None]:
    """(límite semanal, tope semanal total, tope diario total) leídos de las reglas."""
    legal = limite_semanal_legal(lunes)
    lim = legal if w.jornada_semanal_pactada is None else min(w.jornada_semanal_pactada, legal)
    tope = regla("tope_horas_extra", dia).valor
    if w.sector_exceptuado in tope["sectores_exceptuados"]:
        return lim, None, None
    diaria = regla("jornada_maxima_diaria", dia).valor["ordinaria"]
    return lim, lim + tope["semanal"], diaria + tope["diario"]


# ------------------------------------------------------------------ modelo

def optimizar(problema: Problema, limite_segundos: int = 120, mensajes: bool = False) -> Solucion:
    pr = problema
    dias = pr.dias
    tab = _Tablas()
    m = pulp.LpProblem("cuadro_de_turnos", pulp.LpMinimize)
    x: dict[tuple[str, dt.date, str], pulp.LpVariable] = {}
    costo_terms = []
    plant = {p.nombre: p for p in pr.plantillas}

    # Variables de asignación
    for w in pr.trabajadores:
        for d in dias:
            if d in w.no_disponible:
                continue
            for p in pr.plantillas:
                if w.plantillas is not None and p.nombre not in w.plantillas:
                    continue
                v = pulp.LpVariable(f"x_{len(x)}", cat="Binary")
                x[w.nombre, d, p.nombre] = v
                ordc = sum(tab.ordinario(w, a, b) for _, a, b in _piezas(p, d))
                costo_terms.append(ordc * v)

    def vars_w(w, d):
        return [(p, x[w.nombre, d, p.nombre]) for p in pr.plantillas if (w.nombre, d, p.nombre) in x]

    for w in pr.trabajadores:
        libres_w: dict[dt.date, pulp.LpVariable] = {}
        horas_w: dict[dt.date, list] = {}
        for d in dias:
            vs = vars_w(w, d)
            if vs:
                m += pulp.lpSum(v for _, v in vs) <= 1, f"uno_por_dia_{w.nombre}_{d}"
            # Sin solapes con el turno nocturno del día anterior
            if d - DIA in dias:
                for p0, v0 in vars_w(w, d - DIA):
                    fin0 = p0.turno(d - DIA).fin
                    for p1, v1 in vs:
                        if p1.turno(d).inicio < fin0:
                            m += v0 + v1 <= 1

        # Segmentos cronológicos por semana: para cada día c, primero lo que llega del turno de c-1
        # (después de medianoche) y luego el turno que empieza en c.
        for k, lunes in enumerate(pr.lunes):
            dias_sem = [lunes + i * DIA for i in range(7)]
            segmentos: list[list[tuple[pulp.LpVariable, dt.datetime, dt.datetime]]] = []
            horas_dia: dict[dt.date, list] = {c: [] for c in dias_sem}
            for c in dias_sem:
                for origen, parte in ((c - DIA, 1), (c, 0)):
                    seg = []
                    if origen in dias:
                        for p, v in vars_w(w, origen):
                            pz = _piezas(p, origen)
                            if parte < len(pz) and pz[parte][0] == c:
                                seg.append((v, pz[parte][1], pz[parte][2]))
                    segmentos.append(seg)
                    horas_dia[c] += [(v, (b - a) / H) for v, a, b in seg]
            lim, tope_sem, tope_dia = _limites(w, lunes, lunes)
            # Tope diario por día calendario
            if tope_dia is not None:
                for c in dias_sem:
                    if horas_dia[c]:
                        m += pulp.lpSum(h * v for v, h in horas_dia[c]) <= tope_dia
            # Cola extra exacta: X_j = max(0, S_j - lim), e_j = X_j - X_{j-1}
            M = 7 * 24
            S = 0
            X_prev = 0
            for j, seg in enumerate(segmentos):
                if not seg:
                    continue
                S = S + pulp.lpSum(((b - a) / H) * v for v, a, b in seg)
                Xj = pulp.LpVariable(f"X_{w.nombre}_{k}_{j}", lowBound=0)
                bj = pulp.LpVariable(f"b_{w.nombre}_{k}_{j}", cat="Binary")
                m += Xj >= S - lim
                m += Xj <= S - lim + M * (1 - bj)
                m += Xj <= M * bj
                e = Xj - X_prev
                u_terms = []
                for v, a, b in seg:
                    n = int((b - a) / H)
                    us = []
                    for mm in range(1, n + 1):
                        u = pulp.LpVariable(f"u_{w.nombre}_{k}_{j}_{a:%d%H}_{mm}_{len(costo_terms)}", cat="Binary")
                        us.append((mm, u))
                        costo_terms.append(tab.prima_cola(w, a, b, mm) * u)
                    m += pulp.lpSum(u for _, u in us) <= v
                    u_terms += [mm * u for mm, u in us]
                m += pulp.lpSum(u_terms) == e
                X_prev = Xj
            if tope_sem is not None and not isinstance(S, int):
                m += S <= tope_sem, f"tope_semanal_{w.nombre}_{k}"

            # Descanso semanal: al menos un día calendario libre
            libres = {}
            for c in dias_sem:
                r = pulp.LpVariable(f"libre_{w.nombre}_{c}", cat="Binary")
                for v, _ in horas_dia[c]:
                    m += r <= 1 - v
                libres[c] = r
            m += pulp.lpSum(libres.values()) >= 1, f"descanso_{w.nombre}_{k}"
            libres_w.update(libres)
            horas_w.update(horas_dia)

        # Compensatorio: días de descanso obligatorio trabajados en la semana k → días laborables
        # libres en la semana k+1.
        if pr.exigir_compensatorio:
            for k in range(pr.semanas - 1):
                sem = [pr.lunes[k] + i * DIA for i in range(7)]
                sig = [pr.lunes[k + 1] + i * DIA for i in range(7)]
                incl = regla("compensatorio_incluye_festivos", sem[-1]).valor
                trabajados = []
                for c in sem:
                    if not es_dominical_o_festivo(c) or (not incl and c.weekday() != 6):
                        continue
                    if horas_w[c]:
                        z = pulp.LpVariable(f"desc_trab_{w.nombre}_{c}", cat="Binary")
                        for v, _ in horas_w[c]:
                            m += z >= v
                        trabajados.append(z)
                laborables = [libres_w[c] for c in sig if c.weekday() < 6 and not es_festivo(c)]
                if trabajados:
                    m += pulp.lpSum(laborables) >= pulp.lpSum(trabajados), f"compensatorio_{w.nombre}_{k}"

    # Demanda por franja
    for h, n in sorted(pr.demanda.items()):
        cubren = [v for (wn, d, pn), v in x.items()
                  if plant[pn].turno(d).inicio <= h < plant[pn].turno(d).fin]
        m += pulp.lpSum(cubren) >= n, f"demanda_{h:%m%d%H}"

    m += pulp.lpSum(costo_terms)
    t0 = time.perf_counter()
    m.solve(pulp.PULP_CBC_CMD(msg=mensajes, timeLimit=limite_segundos))
    seg = time.perf_counter() - t0
    estado = pulp.LpStatus[m.status]
    if m.status != pulp.LpStatusOptimal or m.sol_status not in (pulp.LpSolutionOptimal, pulp.LpSolutionIntegerFeasible):
        return Solucion(estado if estado != "Optimal" else "Sin solución", {}, {}, float("nan"), float("nan"),
                        seg, len(m.variables()), len(m.constraints),
                        ["No hay un cuadro que cumpla la ley y cubra la demanda con estos trabajadores"])
    if m.sol_status == pulp.LpSolutionIntegerFeasible:
        estado = "Factible (límite de tiempo)"

    turnos: dict[str, list[Turno]] = {w.nombre: [] for w in pr.trabajadores}
    asig: dict[str, dict[dt.date, str]] = {w.nombre: {} for w in pr.trabajadores}
    for (wn, d, pn), v in x.items():
        if v.value() is not None and v.value() > 0.5:
            turnos[wn].append(plant[pn].turno(d))
            asig[wn][d] = pn
    for wn in turnos:
        turnos[wn].sort(key=lambda t: t.inicio)
    sol = Solucion(estado, turnos, asig, round(pulp.value(m.objective) or 0.0, 2), 0.0, seg,
                   len(m.variables()), len(m.constraints))
    sol.costo_motor = costo_con_motor(pr, turnos)
    sol.alertas = verificar_con_motor(pr, turnos)
    return sol


# ------------------------------------------------------------------ verificación con el motor

def costo_con_motor(pr: Problema, turnos: dict[str, list[Turno]]) -> float:
    """Recargos y horas extra del cuadro según `liquidar_turnos` (el motor, no el modelo)."""
    tot = 0.0
    por_nombre = {w.nombre: w for w in pr.trabajadores}
    for n, ts in turnos.items():
        if ts:
            w = por_nombre[n]
            tot += total_recargos(liquidar_turnos(ts, w.salario, w.jornada_semanal_pactada,
                                                  valor_hora_jornada_pactada=w.jornada_semanal_pactada is not None))
    return round(tot, 2)


def verificar_con_motor(pr: Problema, turnos: dict[str, list[Turno]]) -> list[str]:
    """Revisa el cuadro con las funciones del motor. Lista vacía = cumple. Los compensatorios de la
    última semana (vencen fuera del horizonte) no se pueden revisar y no cuentan como falla."""
    fallas: list[str] = []
    por_nombre = {w.nombre: w for w in pr.trabajadores}
    for n, ts in turnos.items():
        w = por_nombre[n]
        if not ts:
            continue
        for a in alertas_legales(ts, w.jornada_semanal_pactada, sector_exceptuado=w.sector_exceptuado):
            if "exceptuado del tope" not in a:      # nota informativa del motor, no una falla
                fallas.append(f"{n}: {a}")
        for a in alertas_descanso_semanal(ts, pr.lunes):
            fallas.append(f"{n}: {a}")
        if pr.exigir_compensatorio:
            meses = sorted({(d.year, d.month) for d in pr.dias})
            ultimo_lunes = pr.lunes[-1]
            for anio, mes in meses:
                r = descanso_compensatorio(ts, anio, mes, w.salario, eleccion_ocasional="compensatorio",
                                           turnos_semana_siguiente_incluidos=True)
                for d in r.faltantes:
                    if d < ultimo_lunes and d in pr.dias:
                        fallas.append(f"{n}: {d} sin descanso compensatorio en la semana siguiente")
        for t in ts:
            if t.inicio.date() in w.no_disponible:
                fallas.append(f"{n}: turno en un día no disponible ({t.inicio.date()})")
    for h, req in pr.demanda.items():
        hay = sum(1 for ts in turnos.values() for t in ts if t.inicio <= h < t.fin)
        if hay < req:
            fallas.append(f"Franja {h:%Y-%m-%d %H:%M}: {hay} de {req} personas")
    return fallas


# ------------------------------------------------------------------ fuerza bruta (casos pequeños)

def fuerza_bruta(pr: Problema) -> tuple[float, dict[str, list[Turno]]] | None:
    """Enumera todos los cuadros, los valida y valora con el motor y devuelve el más barato.
    Solo para casos pequeños: sirve para comprobar que `optimizar` encuentra el óptimo."""
    por_trab = []
    for w in pr.trabajadores:
        opciones_dia = []
        for d in pr.dias:
            ops = [None]
            if d not in w.no_disponible:
                ops += [p for p in pr.plantillas if w.plantillas is None or p.nombre in w.plantillas]
            opciones_dia.append(ops)
        validos = []
        for combo in itertools.product(*opciones_dia):
            ts = [p.turno(d) for d, p in zip(pr.dias, combo) if p is not None]
            try:
                fallas = verificar_con_motor(Problema(pr.inicio, pr.semanas, pr.plantillas, [w], {},
                                                      pr.exigir_compensatorio), {w.nombre: ts})
            except ValueError:          # turnos solapados
                continue
            if fallas:
                continue
            costo = costo_con_motor(Problema(pr.inicio, pr.semanas, pr.plantillas, [w], {}), {w.nombre: ts})
            validos.append((costo, ts))
        por_trab.append(validos)
    mejor = None
    for combo in itertools.product(*por_trab):
        turnos = {w.nombre: ts for w, (_, ts) in zip(pr.trabajadores, combo)}
        cubre = all(sum(1 for ts in turnos.values() for t in ts if t.inicio <= h < t.fin) >= n
                    for h, n in pr.demanda.items())
        if not cubre:
            continue
        costo = round(sum(c for c, _ in combo), 2)
        if mejor is None or costo < mejor[0] - 0.005:
            mejor = (costo, turnos)
    return mejor


# ------------------------------------------------------------------ medición de tiempo

def ejemplo(n_trabajadores: int = 6, semanas: int = 2, inicio: dt.date = dt.date(2026, 11, 9)) -> Problema:
    """Caso de demostración: tres turnos de 8 h, 1 persona de 6:00 a 22:00 entre semana (2 de 10 a
    14) y 1 de 8:00 a 20:00 en fin de semana y festivos; trabajadores de salario mínimo."""
    sal = regla("salario_minimo", inicio).valor
    pl = [Plantilla("M", 6, 8), Plantilla("T", 14, 8), Plantilla("N", 22, 8)]
    entre = {h: 1 for h in range(6, 22)}
    entre.update({h: 2 for h in range(10, 14)})
    dem = demanda_por_horas(inicio, semanas, entre, {h: 1 for h in range(8, 20)})
    return Problema(inicio, semanas, pl, [Trabajador(f"T{i + 1}", sal) for i in range(n_trabajadores)], dem)


def main(argv: list[str]) -> None:
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    n = int(argv[0]) if argv else 6
    sem = int(argv[1]) if len(argv) > 1 else 2
    pr = ejemplo(n, sem)
    s = optimizar(pr, limite_segundos=300)
    print(f"{s.estado}: {n} trabajadores, {sem} semanas, {s.variables} variables, {s.restricciones} "
          f"restricciones, {s.segundos:.1f} s")
    print(f"Recargos y extras: modelo {s.costo_modelo:,.2f} | motor {s.costo_motor:,.2f}")
    print("Revisión con el motor:", "cumple" if not s.alertas else s.alertas)
    print(s.cuadro(pr.dias))


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
