"""Pruebas del optimizador de turnos (Tarea 3).

Las garantías se comprueban con el MOTOR (`liquidar_turnos`, `alertas_legales`,
`alertas_descanso_semanal`, `descanso_compensatorio`), no con el modelo.
"""
import datetime as dt
import random

import pytest

from nomina_clara.optimizador import (Plantilla, Problema, Trabajador, costo_con_motor, demanda_por_horas,
                                      fuerza_bruta, optimizar, verificar_con_motor)
from nomina_clara.turnos import Turno, alertas_descanso_semanal

SAL = 1_750_905
L9 = dt.date(2026, 11, 9)      # lunes; el domingo 15 y el lunes festivo 16 están en el horizonte
DT = dt.datetime


def test_cuadro_optimo_cumple_y_su_costo_es_el_del_motor():
    pl = [Plantilla("M", 6, 8), Plantilla("T", 14, 8), Plantilla("N", 22, 8)]
    dem = demanda_por_horas(L9, 2, {h: 1 for h in range(6, 22)}, {h: 1 for h in range(8, 20)})
    pr = Problema(L9, 2, pl, [Trabajador(f"T{i}", SAL) for i in range(5)], dem)
    s = optimizar(pr)
    assert s.estado == "Optimal"
    assert verificar_con_motor(pr, s.turnos) == []
    assert s.costo_motor == pytest.approx(s.costo_modelo, abs=0.05)
    # Nadie trabaja de noche si la demanda no lo pide: el turno N cuesta recargo nocturno.
    assert all(t.inicio.hour != 22 for ts in s.turnos.values() for t in ts)


@pytest.mark.parametrize("semilla", range(6))
def test_propiedad_casos_aleatorios_nunca_violan_una_regla(semilla):
    """Casos aleatorios (semilla fija, todos con solución): el motor no encuentra ninguna falla en
    el cuadro y el costo del modelo es el del motor."""
    rnd = random.Random(semilla)
    pl = [Plantilla("A", rnd.choice([5, 6, 7]), rnd.choice([6, 8, 10])),
          Plantilla("B", rnd.choice([13, 14, 15]), rnd.choice([6, 8])),
          Plantilla("C", rnd.choice([18, 20, 22]), rnd.choice([4, 8, 10]))]
    semanas = rnd.choice([1, 2])
    cubiertas = {(p.hora_inicio + k) % 24 for p in pl for k in range(p.horas)}
    ws = []
    for i in range(rnd.randint(5, 7)):
        jornada = rnd.choice([None, None, 24, 36])
        sal = SAL if jornada is None else SAL * jornada / 42
        nd = {L9 + dt.timedelta(days=rnd.randrange(7 * semanas)) for _ in range(rnd.randint(0, 2))}
        ws.append(Trabajador(f"W{i}", sal, jornada, rnd.choice([None, None, "salud"]), nd))
    # Demanda solo en horas que alguna plantilla cubre (si no, no hay solución por construcción).
    entre = {h: rnd.choice([0, 1, 1]) for h in sorted(cubiertas) if 6 <= h}
    fds = {h: rnd.choice([0, 1]) for h in sorted(cubiertas) if 8 <= h < 22}
    pr = Problema(L9, semanas, pl, ws, demanda_por_horas(L9, semanas, entre, fds))
    s = optimizar(pr, limite_segundos=30)
    assert s.estado in ("Optimal", "Factible (límite de tiempo)"), s.estado
    assert verificar_con_motor(pr, s.turnos) == []
    assert s.costo_motor == pytest.approx(s.costo_modelo, abs=0.05)


def test_coincide_con_la_fuerza_bruta_en_un_caso_pequenio():
    """Viernes 13 a domingo 15 de noviembre de 2026. Un trabajador de tiempo parcial (8 h a la
    semana: desde la hora 9 todo es extra) y uno de tiempo completo; turnos con horas nocturnas,
    dominicales y extra. Cada día hace falta alguien de 9 a 13 y alguien de 20 a 24. La fuerza bruta enumera todos los cuadros, los valida y los valora con el
    motor; el optimizador debe llegar al mismo costo mínimo."""
    pl = [Plantilla("D", 8, 6), Plantilla("V", 16, 6), Plantilla("N", 20, 4)]
    fuera = {L9 + dt.timedelta(days=i) for i in range(4)}          # lunes a jueves: no disponibles
    ws = [Trabajador("Parcial", SAL * 8 / 42, 8, no_disponible=fuera),
          Trabajador("Completo", SAL, no_disponible=fuera)]
    dem = {}
    for d in (13, 14, 15):
        for h in range(9, 13):
            dem[DT(2026, 11, d, h)] = 1
        for h in range(20, 24):
            dem[DT(2026, 11, d, h)] = 1
    pr = Problema(L9, 1, pl, ws, dem)
    bruto = fuerza_bruta(pr)
    s = optimizar(pr)
    assert bruto is not None and s.estado == "Optimal"
    assert s.costo_motor == pytest.approx(bruto[0], abs=0.05)
    assert verificar_con_motor(pr, s.turnos) == []
    # Hay horas extra en el óptimo: el caso ejercita la cola extra del modelo.
    assert s.costo_motor > costo_con_motor(pr, {k: [] for k in s.turnos})


def test_compensatorio_exigido_en_la_semana_siguiente():
    """Una sola trabajadora y demanda todos los días de dos semanas: es imposible darle el
    compensatorio del domingo 15 y del festivo 16 y el descanso semanal → sin solución. Con dos
    trabajadoras sí hay cuadro, y el motor confirma los compensatorios."""
    pl = [Plantilla("D", 8, 6)]
    dem = demanda_por_horas(L9, 2, {h: 1 for h in range(8, 14)})
    uno = Problema(L9, 2, pl, [Trabajador("A", SAL)], dem)
    assert optimizar(uno).estado != "Optimal"
    dos = Problema(L9, 2, pl, [Trabajador("A", SAL), Trabajador("B", SAL)], dem)
    s = optimizar(dos)
    assert s.estado == "Optimal" and verificar_con_motor(dos, s.turnos) == []
    for ts in s.turnos.values():
        assert alertas_descanso_semanal(ts, [L9, L9 + dt.timedelta(days=7)]) == []


def test_tope_de_extras_hace_infactible_y_el_sector_exceptuado_no():
    """Una persona, 10 h diarias de lunes a sábado = 60 h: 18 h extra > 12 → sin solución.
    En el sector salud (exceptuado del tope) sí hay cuadro."""
    pl = [Plantilla("L", 7, 10)]
    dem = {DT(2026, 11, d, h): 1 for d in range(9, 15) for h in range(7, 17)}
    assert optimizar(Problema(L9, 1, pl, [Trabajador("A", SAL)], dem)).estado != "Optimal"
    pr = Problema(L9, 1, pl, [Trabajador("A", SAL, sector_exceptuado="salud")], dem)
    s = optimizar(pr)
    assert s.estado == "Optimal"
    assert verificar_con_motor(pr, s.turnos) == []      # el motor anota la excepción, no la falla


def test_tope_diario_de_10_horas():
    # Un turno de 12 h supera 8 + 2 h: no puede usarse; con turnos de 12 h no hay solución.
    pl = [Plantilla("X", 6, 12)]
    dem = {DT(2026, 11, 10, h): 1 for h in range(6, 18)}
    assert optimizar(Problema(L9, 1, pl, [Trabajador("A", SAL)], dem)).estado != "Optimal"


def test_entradas_invalidas():
    with pytest.raises(ValueError, match="lunes"):
        Problema(dt.date(2026, 11, 10), 1, [Plantilla("D", 8, 6)], [], {})
    with pytest.raises(ValueError, match="mismo nombre"):
        Problema(L9, 1, [Plantilla("D", 8, 6)], [Trabajador("A", SAL), Trabajador("A", SAL)], {})
    with pytest.raises(ValueError, match="1 a 12"):
        Plantilla("Z", 8, 13)


def test_verificador_detecta_fallas():
    """El verificador (motor) no es un adorno: detecta descanso, demanda y día no disponible."""
    pr = Problema(L9, 1, [Plantilla("D", 8, 8)], [Trabajador("A", SAL, no_disponible={L9})],
                  {DT(2026, 11, 9, 9): 2})
    ts = [Turno(DT(2026, 11, d, 8), DT(2026, 11, d, 16)) for d in range(9, 16)]
    fallas = verificar_con_motor(pr, {"A": ts})
    assert any("descanso continuo" in f for f in fallas)
    assert any("1 de 2 personas" in f for f in fallas)
    assert any("no disponible" in f for f in fallas)
