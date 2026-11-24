"""Pruebas del lector tolerante de cuadros de turnos (Tarea 4)."""
import csv
import datetime as dt
import io
from pathlib import Path

import pytest
from hypothesis import given, settings, strategies as st

from nomina_clara.lector_cuadros import (col_letra, escribir_plantilla_csv, escribir_plantilla_xlsx, leer_archivo,
                                         leer_bytes, leer_filas, leer_hora)
from nomina_clara.turnos import Turno, alertas_legales, liquidar_turnos

DT = dt.datetime
RAIZ = Path(__file__).resolve().parents[1]
CAB = ["Empleado", "Fecha", "Entrada", "Salida"]


def mensajes(c):
    return [str(p) for p in c.problemas]


def test_plantillas_publicadas_se_leen_sin_errores():
    for nombre in ("cuadro_turnos.csv", "cuadro_turnos.xlsx"):
        c = leer_archivo(RAIZ / "web" / "plantillas" / nombre)
        assert c.errores == [], nombre
        assert c.total_turnos() == 5
        assert c.empleados["Cajera 1"].jornada_semanal == 24
        assert c.empleados["Vigilante 1"].sector == "seguridad"


def test_plantillas_publicadas_son_las_que_genera_el_codigo(tmp_path):
    escribir_plantilla_csv(tmp_path / "p.csv")
    assert (tmp_path / "p.csv").read_bytes() == (RAIZ / "web" / "plantillas" / "cuadro_turnos.csv").read_bytes()
    escribir_plantilla_xlsx(tmp_path / "p.xlsx")
    a, b = leer_archivo(tmp_path / "p.xlsx"), leer_archivo(RAIZ / "web" / "plantillas" / "cuadro_turnos.xlsx")
    assert a.turnos == b.turnos


@pytest.mark.parametrize("texto,esperado", [
    ("6", (6, 0)), ("06:00", (6, 0)), ("6:30", (6, 30)), ("6am", (6, 0)), ("6 p. m.", (18, 0)),
    ("6 PM", (18, 0)), ("18h", (18, 0)), ("22.30", (22, 30)), ("24:00", (24, 0)), ("12 a.m.", (0, 0)),
    ("12m", (12, 0)), ("12 m.", (12, 0)), ("3 m.", None), ("25:00", None), ("13pm", None), ("6:75", None), ("seis", None),
])
def test_horas_tolerantes(texto, esperado):
    if esperado is None:
        with pytest.raises(ValueError):
            leer_hora(texto)
    else:
        assert leer_hora(texto) == esperado


def test_horas_de_excel():
    assert leer_hora(dt.time(22, 15)) == (22, 15)
    assert leer_hora(0.25) == (6, 0)                    # fracción de día
    assert leer_hora(dt.timedelta(hours=7, minutes=30)) == (7, 30)


def test_cruce_de_medianoche_y_24_00():
    c = leer_filas([CAB, ["A", "2026-11-09", "22:00", "06:00"], ["A", "10/11/2026", "18:00", "24:00"]])
    assert c.turnos["A"] == [Turno(DT(2026, 11, 9, 22), DT(2026, 11, 10, 6)),
                             Turno(DT(2026, 11, 10, 18), DT(2026, 11, 11, 0))]
    assert any("cruza la medianoche" in m and "fila 2" in m for m in mensajes(c))
    assert c.errores == []


def test_errores_con_fila_y_celda():
    c = leer_filas([
        CAB + ["Salario"],
        ["A", "2026-11-09", "25:00", "06:00", ""],          # fila 2: hora inválida en C2
        ["A", "31/02/2026", "06:00", "14:00", ""],          # fila 3: fecha inválida en B3
        ["", "2026-11-09", "06:00", "14:00", ""],           # fila 4: falta empleado en A4
        ["B", "2026-11-09", "", "14:00", ""],               # fila 5: falta entrada en C5
        ["B", "2026-11-10", "08:00", "08:00", ""],          # fila 6: entrada = salida, D6
        ["B", "2026-11-11", "06:00", "23:30", ""],          # fila 7: 17,5 h
        ["C", "2026-11-11", "06:00", "14:00", "mil"],       # fila 8: salario no numérico en E8
    ])
    m = mensajes(c)
    assert any("fila 2, celda C2" in x and "'25:00'" in x for x in m)
    assert any("fila 3, celda B3" in x and "fecha" in x for x in m)
    assert any("fila 4, celda A4" in x for x in m)
    assert any("fila 5, celda C5" in x and "entrada" in x for x in m)
    assert any("fila 6, celda D6" in x for x in m)
    assert any("fila 7" in x and "17.5 h" in x for x in m)
    assert any("fila 8, celda E8" in x for x in m)
    assert c.total_turnos() == 1                          # solo la fila 8 (el salario malo no anula el turno)


def test_empleados_repetidos_con_otra_escritura_se_unifican():
    c = leer_filas([CAB, ["José Pérez", "2026-11-09", "6", "14"], ["jose  perez", "2026-11-10", "6", "14"],
                    ["JOSÉ PÉREZ ", "2026-11-11", "6", "14"]])
    assert list(c.turnos) == ["José Pérez"] and len(c.turnos["José Pérez"]) == 3
    assert sum("misma persona" in x for x in mensajes(c)) == 2
    assert c.errores == []


def test_fila_repetida_cuenta_una_vez_y_solape_es_error():
    c = leer_filas([CAB, ["A", "2026-11-09", "6", "14"], ["A", "2026-11-09", "6", "14"],
                    ["A", "2026-11-09", "12", "20"], ["B", "2026-11-09", "12", "20"]])
    m = mensajes(c)
    assert any("fila 3" in x and "repetida" in x and "fila 2" in x for x in m)
    assert any(x.startswith("Error (fila 4") and "se cruza con el de la fila 2" in x for x in m)
    assert c.turnos["A"] == [Turno(DT(2026, 11, 9, 6), DT(2026, 11, 9, 14))]
    assert len(c.turnos["B"]) == 1                      # otra persona en el mismo horario: no hay cruce


def test_solape_entre_un_turno_nocturno_y_el_del_dia_siguiente():
    c = leer_filas([CAB, ["A", "2026-11-09", "22:00", "06:00"], ["A", "2026-11-10", "05:00", "13:00"]])
    assert any("se cruza" in str(p) for p in c.errores)


def test_csv_con_punto_y_coma_latin1_y_encabezados_con_sinonimos():
    texto = "Trabajador;Día;Hora de entrada;Hora de salida;Sueldo\nNiño 1;09/11/2026;6 a. m.;2 p. m.;1.750.905\n"
    c = leer_bytes(texto.encode("latin-1"), "turnos.csv")
    assert c.errores == []
    assert c.turnos["Niño 1"] == [Turno(DT(2026, 11, 9, 6), DT(2026, 11, 9, 14))]
    assert c.empleados["Niño 1"].salario_mensual == 1_750_905


def test_formato_cuadro_una_fila_por_persona():
    c = leer_filas([
        ["Trabajador", "2026-11-09", "2026-11-10", "2026-11-11", "Salario"],
        ["A", "6-14", "D", "22:00-06:00", "1750905"],
        ["B", "6am-2pm / 6pm-10pm", "", "xx", ""],
    ])
    assert c.formato == "cuadro"
    assert c.turnos["A"] == [Turno(DT(2026, 11, 9, 6), DT(2026, 11, 9, 14)),
                             Turno(DT(2026, 11, 11, 22), DT(2026, 11, 12, 6))]
    assert len(c.turnos["B"]) == 2
    assert any("celda D3" in x and "'xx'" in x for x in mensajes(c))
    assert c.empleados["A"].salario_mensual == 1_750_905


def test_xlsx_con_tipos_de_excel(tmp_path):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.append(CAB)
    ws.append(["A", dt.datetime(2026, 11, 9), dt.time(22, 0), dt.time(6, 0)])
    ws.append(["A", dt.datetime(2026, 11, 10), dt.time(25 % 24, 0), "x"])
    wb.save(tmp_path / "c.xlsx")
    c = leer_archivo(tmp_path / "c.xlsx")
    assert c.turnos["A"] == [Turno(DT(2026, 11, 9, 22), DT(2026, 11, 10, 6))]
    assert any("celda D3" in x for x in mensajes(c))


def test_archivos_no_soportados_o_vacios():
    with pytest.raises(ValueError, match="xlsx"):
        leer_bytes(b"", "viejo.xls")
    with pytest.raises(ValueError, match="no reconocido"):
        leer_bytes(b"", "foto.jpg")
    assert "vacío" in str(leer_filas([]).errores[0])
    assert "faltan las columnas" in str(leer_filas([["nombre", "turno"], ["A", "6-14"]]).errores[0])


def test_col_letra():
    assert [col_letra(i) for i in (0, 25, 26, 27, 701)] == ["A", "Z", "AA", "AB", "ZZ"]


def test_lo_leido_va_directo_al_motor():
    c = leer_archivo(RAIZ / "web" / "plantillas" / "cuadro_turnos.csv")
    v = c.empleados["Vigilante 1"]
    lineas = liquidar_turnos(c.turnos["Vigilante 1"], v.salario_mensual)
    assert sum(l.minutos for l in lineas) == 24 * 60
    assert alertas_legales(c.turnos["Vigilante 1"], sector_exceptuado=v.sector) == []


turno_st = st.tuples(st.integers(0, 13), st.integers(0, 23), st.sampled_from([0, 15, 30, 45]),
                     st.integers(1, 16 * 4))


@settings(max_examples=60, deadline=None)
@given(st.lists(turno_st, min_size=1, max_size=12), st.sampled_from([",", ";", "\t"]),
       st.sampled_from(["%Y-%m-%d", "%d/%m/%Y"]))
def test_propiedad_ida_y_vuelta_csv(turnos, sep, fmt):
    """Escribir turnos válidos a CSV y leerlos devuelve los mismos turnos (los solapados se
    reportan como error y se descartan, nunca se pierden en silencio)."""
    base = dt.date(2026, 11, 9)
    esperados = []
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=sep)
    w.writerow(CAB)
    for dia, h, m, cuartos in turnos:
        ini = DT.combine(base + dt.timedelta(days=dia), dt.time(h, m))
        fin = ini + dt.timedelta(minutes=15 * cuartos)
        w.writerow(["P", ini.strftime(fmt), ini.strftime("%H:%M"), fin.strftime("%H:%M")])
        esperados.append(Turno(ini, fin))
    c = leer_bytes(buf.getvalue().encode("utf-8"), "x.csv")
    leidos = c.turnos.get("P", [])
    unicos = sorted(set(esperados), key=lambda t: t.inicio)
    assert all(t in unicos for t in leidos)
    descartados = len(unicos) - len(leidos)
    assert descartados == sum("se cruza" in str(p) for p in c.errores)
    for a, b in zip(leidos, leidos[1:]):
        assert a.fin <= b.inicio
