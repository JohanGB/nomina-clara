"""Lectura tolerante de cuadros de turnos en CSV o Excel (.xlsx).

Dos formatos (la plantilla está documentada en `docs/plantilla_cuadro.md`):

1. **Por filas** (uno por turno). Columnas: `empleado`, `fecha`, `entrada`, `salida`; opcionales
   `salario_mensual`, `jornada_semanal`, `sector`, `nota`.
2. **Cuadro** (una fila por empleado, una columna por fecha). La celda dice el turno: `6-14`,
   `22:00-06:00`, `6am-2pm`; vacía, `D`, `descanso`, `libre`, `-` = no trabaja.

Tolerancias: encabezados sin importar mayúsculas, tildes ni espacios, con sinónimos (trabajador,
nombre, código; día; inicio, hora de entrada; fin, hora de salida); separador `,` `;` o tabulador;
codificación UTF-8 o Latin-1; fechas `AAAA-MM-DD`, `DD/MM/AAAA`, `DD-MM-AAAA` o de Excel; horas
`6`, `06:00`, `6:30`, `6am`, `6 p. m.`, `12 m.` (mediodía), `18h`, `24:00` y horas de Excel. Si la salida es igual o
anterior a la entrada, el turno **cruza la medianoche** (termina al día siguiente) y se avisa.

Cada problema trae fila y celda (estilo Excel: `C5`). Los **errores** excluyen la fila; las
**advertencias** no. Se detectan: horas o fechas inválidas, turnos de más de 16 h, filas repetidas,
nombres que solo difieren en mayúsculas, tildes o espacios (se tratan como la misma persona) y
turnos solapados de una misma persona.

Funciona igual en el navegador (Pyodide): `leer_bytes(contenido, nombre_archivo)`.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from .turnos import Turno

MAX_HORAS_TURNO = 16       # validación de entrada (no es una regla legal): más que esto es un error de digitación

SINONIMOS = {
    "empleado": {"empleado", "trabajador", "trabajadora", "nombre", "codigo", "persona", "colaborador", "id"},
    "fecha": {"fecha", "dia", "fecha turno"},
    "entrada": {"entrada", "inicio", "hora entrada", "hora de entrada", "hora inicio", "desde", "ingreso"},
    "salida": {"salida", "fin", "hora salida", "hora de salida", "hora fin", "hasta"},
    "salario_mensual": {"salario", "salario mensual", "salario_mensual", "sueldo", "salario base"},
    "jornada_semanal": {"jornada", "jornada semanal", "jornada_semanal", "horas semanales", "horas pactadas"},
    "sector": {"sector"},
    "dia_descanso": {"dia descanso", "dia de descanso", "dia_descanso", "descanso semanal", "dia de descanso pactado"},
    "nota": {"nota", "notas", "observacion", "observaciones", "comentario"},
}
DIAS = {"lunes": 0, "lun": 0, "martes": 1, "mar": 1, "miercoles": 2, "mie": 2, "jueves": 3, "jue": 3,
        "viernes": 4, "vie": 4, "sabado": 5, "sab": 5, "domingo": 6, "dom": 6}
DESCANSO = {"", "d", "descanso", "libre", "-", "x", "off", "compensatorio", "vacaciones", "l"}


@dataclass
class Problema:
    fila: int | None
    celda: str | None
    mensaje: str
    grave: bool

    def __str__(self) -> str:
        donde = ", ".join(x for x in [f"fila {self.fila}" if self.fila else "", f"celda {self.celda}" if self.celda else ""] if x)
        return f"{'Error' if self.grave else 'Aviso'}{' (' + donde + ')' if donde else ''}: {self.mensaje}"


@dataclass
class DatosEmpleado:
    salario_mensual: float | None = None
    jornada_semanal: float | None = None
    sector: str | None = None
    dia_descanso: int | None = None      # 0 = lunes ... 6 = domingo; None = domingo (no pactado)


@dataclass
class Cuadro:
    formato: str                                         # "filas" | "cuadro"
    turnos: dict[str, list[Turno]] = field(default_factory=dict)
    empleados: dict[str, DatosEmpleado] = field(default_factory=dict)
    origen: dict[tuple[str, dt.datetime], int] = field(default_factory=dict)   # (empleado, inicio) -> fila
    problemas: list[Problema] = field(default_factory=list)

    @property
    def errores(self) -> list[Problema]:
        return [p for p in self.problemas if p.grave]

    @property
    def avisos(self) -> list[Problema]:
        return [p for p in self.problemas if not p.grave]

    def total_turnos(self) -> int:
        return sum(len(v) for v in self.turnos.values())


# ------------------------------------------------------------------ utilidades

def _norm(s) -> str:
    s = "" if s is None else str(s)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[\s_]+", " ", s.strip().lower())


def _clave_empleado(s: str) -> str:
    return _norm(s).replace(".", "")


def col_letra(i: int) -> str:
    """0 -> A, 25 -> Z, 26 -> AA."""
    out = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        out = chr(65 + r) + out
    return out


def leer_fecha(v) -> dt.date:
    if isinstance(v, dt.datetime):
        return v.date()
    if isinstance(v, dt.date):
        return v
    if isinstance(v, (int, float)) and 20000 < v < 80000:          # número de serie de Excel
        return dt.date(1899, 12, 30) + dt.timedelta(days=int(v))
    s = str(v).strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%Y/%m/%d", "%d.%m.%Y"):
        try:
            return dt.datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"'{s}' no es una fecha válida (use AAAA-MM-DD o DD/MM/AAAA)")


_HORA = re.compile(r"^(\d{1,2})(?:[:.h](\d{2}))?\s*(h|hrs?|a\.?\s?m\.?|p\.?\s?m\.?|m\.?)?$")


def leer_hora(v) -> tuple[int, int]:
    """Devuelve (hora, minuto); 24:00 es (24, 0) y se interpreta como medianoche al final del día."""
    if isinstance(v, dt.datetime):
        return v.hour, v.minute
    if isinstance(v, dt.time):
        return v.hour, v.minute
    if isinstance(v, dt.timedelta):
        m = round(v.total_seconds() / 60)
        return divmod(m, 60)
    if isinstance(v, float) and 0 <= v < 1:                        # fracción de día de Excel
        m = round(v * 24 * 60)
        return divmod(m, 60)
    if isinstance(v, (int, float)) and float(v).is_integer():
        v = str(int(v))
    s = _norm(v).replace(" ", "")
    m = _HORA.match(s)
    if not m:
        raise ValueError(f"'{v}' no es una hora válida (use HH:MM, por ejemplo 06:00 o 22:30)")
    h, mi, suf = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").replace(".", "")
    if suf == "m":                                             # «12 m.»: mediodía (uso colombiano)
        if h != 12:
            raise ValueError(f"'{v}': «m.» (meridiano) solo se usa con las 12")
        return 12, mi
    if suf.startswith("a") or suf.startswith("p"):
        if not 1 <= h <= 12:
            raise ValueError(f"'{v}': con a. m./p. m. la hora va de 1 a 12")
        h = h % 12 + (12 if suf.startswith("p") else 0)
    if mi > 59 or h > 24 or (h == 24 and mi):
        raise ValueError(f"'{v}' no es una hora válida")
    return h, mi


def _turno(fecha: dt.date, ent: tuple[int, int], sal: tuple[int, int]) -> tuple[Turno, bool]:
    ini = dt.datetime.combine(fecha, dt.time()) + dt.timedelta(hours=ent[0], minutes=ent[1])
    fin = dt.datetime.combine(fecha, dt.time()) + dt.timedelta(hours=sal[0], minutes=sal[1])
    cruza = fin <= ini
    if cruza:
        fin += dt.timedelta(days=1)
    return Turno(ini, fin), cruza


def _numero(v) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip().replace("$", "").replace(" ", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+(,\d+)?", s):                # 1.750.905 o 1.750.905,50
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", s):              # 1,750,905
        s = s.replace(",", "")
    else:
        s = s.replace(",", ".")
    return float(s)


# ------------------------------------------------------------------ entrada

def _filas_csv(contenido: bytes) -> list[list]:
    for cod in ("utf-8-sig", "latin-1"):
        try:
            texto = contenido.decode(cod)
            break
        except UnicodeDecodeError:
            continue
    muestra = texto[:4096]
    try:
        dialecto = csv.Sniffer().sniff(muestra, delimiters=",;\t")
        sep = dialecto.delimiter
    except csv.Error:
        sep = ";" if muestra.count(";") > muestra.count(",") else ","
    return [fila for fila in csv.reader(io.StringIO(texto), delimiter=sep)]


def _filas_xlsx(contenido: bytes) -> list[list]:
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
    ws = wb.worksheets[0]
    for nombre in wb.sheetnames:                     # si hay una hoja «Turnos» o «Cuadro», se usa esa
        if _norm(nombre) in ("turnos", "cuadro", "cuadro de turnos"):
            ws = wb[nombre]
            break
    filas = [list(f) for f in ws.iter_rows(values_only=True)]
    wb.close()
    return filas


def leer_archivo(ruta: str | Path) -> Cuadro:
    ruta = Path(ruta)
    return leer_bytes(ruta.read_bytes(), ruta.name)


def leer_bytes(contenido: bytes, nombre: str) -> Cuadro:
    ext = nombre.lower().rsplit(".", 1)[-1]
    if ext in ("xlsx", "xlsm"):
        filas = _filas_xlsx(contenido)
    elif ext in ("csv", "txt", "tsv"):
        filas = _filas_csv(contenido)
    elif ext == "xls":
        raise ValueError("El formato .xls (Excel 97-2003) no se lee: guárdelo como .xlsx o .csv")
    else:
        raise ValueError(f"Formato no reconocido: .{ext} (use .csv o .xlsx)")
    return leer_filas(filas)


def leer_filas(filas: list[list]) -> Cuadro:
    """Lee una tabla ya cargada (lista de filas). La primera fila no vacía es el encabezado."""
    filas = [list(f) for f in filas]
    inicio = next((i for i, f in enumerate(filas) if any(_norm(c) for c in f)), None)
    if inicio is None:
        c = Cuadro("filas")
        c.problemas.append(Problema(None, None, "El archivo está vacío", True))
        return c
    cab = [_norm(x) for x in filas[inicio]]
    mapa: dict[str, int] = {}
    for j, h in enumerate(cab):
        for campo, sins in SINONIMOS.items():
            if h in sins and campo not in mapa:
                mapa[campo] = j
    fechas_cab = {}
    for j, h in enumerate(filas[inicio]):
        if j == mapa.get("empleado", 0):
            continue
        try:
            fechas_cab[j] = leer_fecha(h)
        except (ValueError, TypeError):
            pass
    if {"empleado", "fecha", "entrada", "salida"} <= mapa.keys():
        c = _leer_por_filas(filas, inicio, mapa)
    elif len(fechas_cab) >= 1:
        c = _leer_cuadro(filas, inicio, mapa, fechas_cab)
    else:
        c = Cuadro("filas")
        faltan = [x for x in ("empleado", "fecha", "entrada", "salida") if x not in mapa]
        c.problemas.append(Problema(inicio + 1, None,
                                    f"No se reconoce el formato: faltan las columnas {', '.join(faltan)} "
                                    "(o, en formato cuadro, fechas en el encabezado). Vea docs/plantilla_cuadro.md",
                                    True))
        return c
    _revisar(c)
    return c


# ------------------------------------------------------------------ formatos

class _Nombres:
    """Unifica nombres que solo difieren en mayúsculas, tildes, puntos o espacios."""

    def __init__(self, c: Cuadro):
        self.c = c
        self.por_clave: dict[str, str] = {}

    def __call__(self, crudo, fila: int, celda: str) -> str | None:
        nombre = re.sub(r"\s+", " ", str(crudo or "").strip())
        if not nombre:
            self.c.problemas.append(Problema(fila, celda, "Falta el nombre o código del empleado", True))
            return None
        k = _clave_empleado(nombre)
        if k in self.por_clave and self.por_clave[k] != nombre:
            self.c.problemas.append(Problema(fila, celda, f"'{nombre}' se trata como la misma persona que "
                                             f"'{self.por_clave[k]}' (solo cambian mayúsculas, tildes o espacios)",
                                             False))
            return self.por_clave[k]
        self.por_clave.setdefault(k, nombre)
        return self.por_clave[k]


def _agregar(c: Cuadro, emp: str, t: Turno, fila: int, celda: str, cruza: bool) -> None:
    horas = t.minutos / 60
    if horas > MAX_HORAS_TURNO:
        c.problemas.append(Problema(fila, celda, f"Turno de {horas:.1f} h: más de {MAX_HORAS_TURNO} h seguidas no es "
                                    "plausible; revise entrada y salida", True))
        return
    if (emp, t.inicio) in c.origen:
        previo = c.origen[emp, t.inicio]
        mismo = any(x.fin == t.fin for x in c.turnos[emp] if x.inicio == t.inicio)
        if mismo:
            c.problemas.append(Problema(fila, celda, f"Fila repetida (igual a la fila {previo}); se cuenta una vez", False))
            return
    if cruza:
        c.problemas.append(Problema(fila, celda, f"El turno cruza la medianoche: termina el {t.fin:%d/%m/%Y} a las "
                                    f"{t.fin:%H:%M}", False))
    c.turnos.setdefault(emp, []).append(t)
    c.origen[emp, t.inicio] = fila
    c.empleados.setdefault(emp, DatosEmpleado())


def _leer_por_filas(filas, inicio, mapa) -> Cuadro:
    c = Cuadro("filas")
    nombres = _Nombres(c)
    for i in range(inicio + 1, len(filas)):
        f = filas[i]
        n = i + 1                                           # número de fila como en Excel
        if not any(_norm(x) for x in f):
            continue

        def val(campo):
            j = mapa.get(campo)
            return f[j] if j is not None and j < len(f) else None

        def celda(campo):
            return f"{col_letra(mapa[campo])}{n}"

        emp = nombres(val("empleado"), n, celda("empleado"))
        if emp is None:
            continue
        ok = True
        try:
            fecha = leer_fecha(val("fecha"))
        except (ValueError, TypeError) as e:
            c.problemas.append(Problema(n, celda("fecha"), str(e) if val("fecha") not in (None, "") else "Falta la fecha", True))
            ok = False
        horas = {}
        for campo in ("entrada", "salida"):
            v = val(campo)
            if v is None or _norm(v) == "":
                c.problemas.append(Problema(n, celda(campo), f"Falta la hora de {campo}", True))
                ok = False
                continue
            try:
                horas[campo] = leer_hora(v)
            except ValueError as e:
                c.problemas.append(Problema(n, celda(campo), str(e), True))
                ok = False
        if not ok:
            continue
        if horas["entrada"] == (24, 0):
            c.problemas.append(Problema(n, celda("entrada"), "La entrada no puede ser 24:00 (use 00:00 del día siguiente)", True))
            continue
        if horas["entrada"] == horas["salida"]:
            c.problemas.append(Problema(n, celda("salida"), "Entrada y salida iguales: ¿turno de 0 o de 24 horas?", True))
            continue
        t, cruza = _turno(fecha, horas["entrada"], horas["salida"])
        _agregar(c, emp, t, n, f"{celda('entrada')}:{celda('salida')}", cruza)
        _datos_empleado(c, emp, val, celda, n)
    return c


def _datos_empleado(c: Cuadro, emp: str, val, celda, n: int) -> None:
    d = c.empleados.setdefault(emp, DatosEmpleado())
    for campo in ("salario_mensual", "jornada_semanal"):
        v = val(campo)
        if v is None or _norm(v) == "":
            continue
        try:
            x = _numero(v)
            if x <= 0:
                raise ValueError
        except ValueError:
            c.problemas.append(Problema(n, celda(campo), f"'{v}' no es un número válido para {campo}", True))
            continue
        previo = getattr(d, campo)
        if previo is not None and abs(previo - x) > 0.005:
            c.problemas.append(Problema(n, celda(campo), f"{emp}: {campo} {x:,.0f} distinto del anterior "
                                        f"{previo:,.0f}; se usa el primero", False))
        elif previo is None:
            setattr(d, campo, x)
    v = val("sector")
    if v not in (None, "") and _norm(v):
        s = _norm(v)
        if s in ("ninguno", "general", "no"):
            s = None
        elif s not in ("seguridad", "salud"):
            c.problemas.append(Problema(n, celda("sector"), f"Sector '{v}' no reconocido (seguridad, salud o vacío)", False))
            s = None
        d.sector = d.sector or s
    v = val("dia_descanso")
    if v not in (None, "") and _norm(v):
        s = _norm(v).rstrip(".")
        if s not in DIAS:
            c.problemas.append(Problema(n, celda("dia_descanso"), f"Día de descanso '{v}' no reconocido (lunes a domingo)", True))
        elif d.dia_descanso is not None and d.dia_descanso != DIAS[s]:
            c.problemas.append(Problema(n, celda("dia_descanso"), f"{emp}: día de descanso distinto del anterior; se usa el primero", False))
        else:
            d.dia_descanso = DIAS[s]


_RANGO = re.compile(r"^(.+?)\s*[-–—]\s*(.+)$|^(.+?)\s+(?:a|al|hasta)\s+(.+)$")


def _partir_rango(texto: str) -> tuple[str, str] | None:
    m = _RANGO.match(texto)
    if not m:
        return None
    return (m.group(1), m.group(2)) if m.group(1) is not None else (m.group(3), m.group(4))


def _leer_cuadro(filas, inicio, mapa, fechas_cab) -> Cuadro:
    c = Cuadro("cuadro")
    nombres = _Nombres(c)
    j_emp = mapa.get("empleado", 0)
    vistas: dict[dt.date, int] = {}
    for j, fecha in sorted(fechas_cab.items()):
        if fecha in vistas:
            c.problemas.append(Problema(inicio + 1, f"{col_letra(j)}{inicio + 1}",
                                        f"La fecha {fecha:%d/%m/%Y} ya está en la columna {col_letra(vistas[fecha])}; "
                                        "los turnos de las dos columnas se suman", False))
        vistas.setdefault(fecha, j)
    for i in range(inicio + 1, len(filas)):
        f = filas[i]
        n = i + 1
        if not any(_norm(x) for x in f):
            continue
        emp = nombres(f[j_emp] if j_emp < len(f) else None, n, f"{col_letra(j_emp)}{n}")
        if emp is None:
            continue
        c.empleados.setdefault(emp, DatosEmpleado())
        for j, fecha in fechas_cab.items():
            v = f[j] if j < len(f) else None
            ref = f"{col_letra(j)}{n}"
            if isinstance(v, (dt.time, dt.datetime)):
                c.problemas.append(Problema(n, ref, "Una sola hora: escriba el turno como entrada-salida (6-14)", True))
                continue
            s = _norm(v)
            if s in DESCANSO:
                continue
            for parte in re.split(r"\s*[/+|y]\s*(?=\d)", str(v).strip()):   # dos turnos en un día: 6-10 / 14-18
                m = _partir_rango(_norm(parte))
                if not m:
                    c.problemas.append(Problema(n, ref, f"'{v}' no es un turno (escriba entrada-salida, p. ej. 6-14 "
                                                f"o 22:00-06:00; vacío o D para descanso)", True))
                    break
                try:
                    ent, sal = leer_hora(m[0]), leer_hora(m[1])
                except ValueError as e:
                    c.problemas.append(Problema(n, ref, str(e), True))
                    break
                if ent == (24, 0) or ent == sal:
                    c.problemas.append(Problema(n, ref, f"'{v}': entrada y salida inválidas", True))
                    break
                t, cruza = _turno(fecha, ent, sal)
                _agregar(c, emp, t, n, ref, cruza)
    if any(campo in mapa for campo in ("salario_mensual", "jornada_semanal", "sector", "dia_descanso")):
        for i in range(inicio + 1, len(filas)):
            f = filas[i]
            if not any(_norm(x) for x in f) or j_emp >= len(f) or not _norm(f[j_emp]):
                continue
            emp = nombres.por_clave.get(_clave_empleado(re.sub(r"\s+", " ", str(f[j_emp]).strip())))
            if emp:
                _datos_empleado(c, emp, lambda k, f=f: f[mapa[k]] if k in mapa and mapa[k] < len(f) else None,
                                lambda k, n=i + 1: f"{col_letra(mapa[k])}{n}", i + 1)
    return c


# ------------------------------------------------------------------ revisión final

def _revisar(c: Cuadro) -> None:
    """Turnos solapados de una misma persona: error con las dos filas; se conserva el primero."""
    for emp, ts in c.turnos.items():
        ts.sort(key=lambda t: t.inicio)
        limpio: list[Turno] = []
        for t in ts:
            if limpio and t.inicio < limpio[-1].fin:
                a = c.origen.get((emp, limpio[-1].inicio))
                b = c.origen.get((emp, t.inicio))
                c.problemas.append(Problema(b, None, f"{emp}: el turno {t.inicio:%d/%m %H:%M}-{t.fin:%H:%M} se cruza "
                                            f"con el de la fila {a} ({limpio[-1].inicio:%d/%m %H:%M}-"
                                            f"{limpio[-1].fin:%H:%M}); se ignora el segundo", True))
                continue
            limpio.append(t)
        c.turnos[emp] = limpio
    c.problemas.sort(key=lambda p: (p.fila or 0, not p.grave))


# ------------------------------------------------------------------ plantilla

ENCABEZADO = ["empleado", "fecha", "entrada", "salida", "salario_mensual", "jornada_semanal", "sector", "nota"]
EJEMPLO = [
    ["Vigilante 1", "2026-11-09", "06:00", "18:00", "1750905", "", "seguridad", "turno de 12 h (sector exceptuado)"],
    ["Vigilante 1", "2026-11-10", "18:00", "06:00", "", "", "", "cruza la medianoche"],
    ["Vigilante 2", "2026-11-09", "18:00", "06:00", "1750905", "", "seguridad", ""],
    ["Cajera 1", "2026-11-15", "08:00", "14:00", "1000518", "24", "", "domingo; tiempo parcial 24 h"],
    ["Cajera 1", "2026-11-16", "08:00", "14:00", "", "", "", "lunes festivo"],
]
INSTRUCCIONES = [
    "Una fila por turno. Columnas obligatorias: empleado, fecha, entrada, salida.",
    "empleado: un código o alias (no hace falta el nombre real ni la cédula).",
    "fecha: AAAA-MM-DD o DD/MM/AAAA. Es el día en que EMPIEZA el turno.",
    "entrada y salida: HH:MM en 24 horas (06:00, 22:30). También 6am, 6 p. m., 18h.",
    "Si la salida es igual o anterior a la entrada, el turno termina al día siguiente (22:00 a 06:00).",
    "salario_mensual (opcional): salario básico mensual, solo en la primera fila de cada persona.",
    "jornada_semanal (opcional): horas pactadas si es tiempo parcial; vacío = jornada máxima legal.",
    "sector (opcional): seguridad o salud (exceptuados de los topes de horas extra); vacío = general.",
    "nota (opcional): no se usa en el cálculo.",
    "Si una fila tiene un error, se informa con su fila y celda y no se cuenta; el resto sí.",
    "Esta herramienta no es asesoría jurídica.",
]


def escribir_plantilla_csv(ruta: str | Path) -> None:
    with open(ruta, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(ENCABEZADO)
        w.writerows(EJEMPLO)


def escribir_plantilla_xlsx(ruta: str | Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook()
    ws = wb.active
    ws.title = "Turnos"
    ws.append(ENCABEZADO)
    for c in ws[1]:
        c.font = Font(bold=True)
    for fila in EJEMPLO:
        ws.append([fila[0], dt.date.fromisoformat(fila[1]), dt.time.fromisoformat(fila[2]),
                   dt.time.fromisoformat(fila[3]), int(fila[4]) if fila[4] else None,
                   int(fila[5]) if fila[5] else None, fila[6] or None, fila[7] or None])
    for r in ws.iter_rows(min_row=2):
        r[1].number_format = "yyyy-mm-dd"
        r[2].number_format = r[3].number_format = "hh:mm"
    for col, ancho in zip("ABCDEFGH", (16, 12, 9, 9, 16, 16, 11, 34)):
        ws.column_dimensions[col].width = ancho
    ins = wb.create_sheet("Instrucciones")
    for t in INSTRUCCIONES:
        ins.append([t])
    ins.column_dimensions["A"].width = 100
    wb.save(ruta)
