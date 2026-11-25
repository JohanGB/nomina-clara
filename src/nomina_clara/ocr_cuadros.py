"""Lectura de fotos de cuadros de turnos (OCR con Tesseract) → borrador para revisar a mano.

Para tablas con bordes (cuadrícula visible), impresas o en pantalla. El resultado NO va directo al motor:
es un CSV para que una persona lo revise (`LecturaFoto.a_csv`) y un listado de celdas dudosas. La
lectura de letra a mano no se midió y no se promete (docs/ocr.md).

Pasos:
1. Normaliza la iluminación y binariza.
2. Encuentra las líneas de la tabla y corrige la perspectiva con el contorno de la cuadrícula.
3. Ubica filas y columnas por la proyección de las líneas.
4. Recorta la tinta de cada celda y la lleva a la misma altura. Arma un mosaico por tipo de celda
   (encabezado, primera columna, turnos) y lo pasa a Tesseract una vez por mosaico.
5. Corrige confusiones típicas en las celdas de turno (O→0, l→1, punto→dos puntos) y valida con el
   mismo lector de los archivos (`lector_cuadros`).
6. Marca como dudosa toda celda con confianza baja, corregida o que no se entiende.

Necesita OpenCV, NumPy y el programa Tesseract (instalación: docs/ocr.md). Ruta de Tesseract: variable
`NOMINA_TESSERACT`, el PATH o la ruta por defecto de Windows.

    python -m nomina_clara.ocr_cuadros foto.jpg -o cuadro_para_revisar.csv
"""
from __future__ import annotations

import csv
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

from .lector_cuadros import (DESCANSO, Cuadro, Problema, _norm, _partir_rango, col_letra, leer_fecha, leer_filas,
                             leer_hora)

CONFIANZA_MINIMA = 85          # % de Tesseract por debajo del cual la celda se marca dudosa
CONFIANZA_CUADRA = 50          # umbral cuando las dos lecturas coinciden y los trazos cuadran
ALTURA_TEXTO = 34              # px de alto de la tinta en el mosaico (Tesseract lee mejor con 25-40 px)
RELLENO = 18
LISTA_TURNO = "0123456789:-/.apmhDLX "
RUTAS_WINDOWS = [r"C:\Program Files\Tesseract-OCR\tesseract.exe", r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]


class OCRNoDisponible(RuntimeError):
    pass


def encontrar_tesseract() -> str | None:
    for c in [os.environ.get("NOMINA_TESSERACT"), shutil.which("tesseract"), *RUTAS_WINDOWS]:
        if c and Path(c).exists():
            return c
    return None


@dataclass
class CeldaDudosa:
    fila: int                 # como en Excel (1 = encabezado)
    celda: str                # p. ej. "C4"
    leido: str                # texto crudo de Tesseract
    propuesto: str            # lo que va al CSV
    confianza: float
    motivo: str

    def __str__(self) -> str:
        return (f"{self.celda}: se leyó «{self.leido}», se propone «{self.propuesto}» "
                f"(confianza {self.confianza:.0f} %): {self.motivo}")


@dataclass
class LecturaFoto:
    filas: list[list[str]]
    dudosas: list[CeldaDudosa] = field(default_factory=list)
    cuadro: Cuadro | None = None
    forma: tuple[int, int] = (0, 0)          # (filas, columnas) de la cuadrícula

    def a_csv(self) -> bytes:
        """CSV (separador ;) listo para corregir y volver a cargar como cuadro normal."""
        s = io.StringIO()
        w = csv.writer(s, delimiter=";", lineterminator="\n")
        w.writerows(self.filas)
        return s.getvalue().encode("utf-8")


# ------------------------------------------------------------------ geometría

def _np():
    try:
        import cv2
        import numpy as np
    except ImportError as e:            # pragma: no cover - depende de la instalación
        raise OCRNoDisponible("Falta OpenCV o NumPy: pip install -e \".[ocr]\"") from e
    return cv2, np


def _gris_normalizado(img):
    """Gris con la iluminación aplanada (divide por el fondo estimado)."""
    cv2, np = _np()
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY) if img.ndim == 3 else img
    k = max(15, (min(g.shape) // 20) | 1)
    fondo = cv2.morphologyEx(g, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    n = cv2.divide(g, fondo, scale=255)
    return cv2.normalize(n, None, 0, 255, cv2.NORM_MINMAX)


def _binaria(gris):
    cv2, _ = _np()
    return cv2.adaptiveThreshold(gris, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 31, 12)


def _mascaras_lineas(bin_, frac=40):
    cv2, _ = _np()
    h, w = bin_.shape
    b = cv2.dilate(bin_, cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)))
    hor = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (max(10, w // frac), 1)))
    ver = cv2.morphologyEx(b, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, max(10, h // frac))))
    return hor, ver


def _ordenar_esquinas(p):
    _, np = _np()
    p = p.reshape(-1, 2).astype("float32")
    s, d = p.sum(1), np.diff(p, axis=1).ravel()
    return np.array([p[s.argmin()], p[d.argmin()], p[s.argmax()], p[d.argmax()]], dtype="float32")


def _enderezar(gris):
    """Corrige perspectiva y giro con el contorno exterior de la cuadrícula."""
    cv2, np = _np()
    hor, ver = _mascaras_lineas(_binaria(gris))
    rejilla = cv2.dilate(hor | ver, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)))
    cont, _ = cv2.findContours(rejilla, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cont:
        return gris
    c = max(cont, key=cv2.contourArea)
    if cv2.contourArea(c) < 0.1 * gris.shape[0] * gris.shape[1]:
        return gris
    # Esquinas = puntos extremos de la envolvente (x+y, y-x). No depende de la proporción de la tabla,
    # a diferencia de approxPolyDP, cuya tolerancia relativa al perímetro falla en tablas anchas y bajas.
    esq = _ordenar_esquinas(cv2.convexHull(c))
    ancho = int(max(np.linalg.norm(esq[1] - esq[0]), np.linalg.norm(esq[2] - esq[3])))
    alto = int(max(np.linalg.norm(esq[3] - esq[0]), np.linalg.norm(esq[2] - esq[1])))
    m = 6
    dst = np.array([[m, m], [ancho + m, m], [ancho + m, alto + m], [m, alto + m]], dtype="float32")
    M = cv2.getPerspectiveTransform(esq, dst)
    return cv2.warpPerspective(gris, M, (ancho + 2 * m, alto + 2 * m), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


def _centros(perfil, umbral):
    """Centros de los tramos consecutivos del perfil que pasan el umbral."""
    idx = [i for i, v in enumerate(perfil) if v >= umbral]
    grupos, ini = [], None
    for k, i in enumerate(idx):
        if ini is None:
            ini = i
        if k == len(idx) - 1 or idx[k + 1] != i + 1:
            grupos.append((ini, i))
            ini = None
    return [((a + b) / 2, b - a + 1) for a, b in grupos]


def _fusionar(centros, minimo):
    out = []
    for c, g in centros:
        if out and c - out[-1][0] < minimo:
            pc, pg = out[-1]
            out[-1] = ((pc + c) / 2, max(pg, g) + (c - pc))
        else:
            out.append((c, g))
    return out


def _rejilla(gris):
    _, np = _np()
    cv2, _ = _np()
    hor, ver = _mascaras_lineas(_binaria(gris), frac=30)
    # Engrosar un poco: una línea apenas inclinada se reparte en varias filas (o columnas) de píxeles.
    hor = cv2.dilate(hor, cv2.getStructuringElement(cv2.MORPH_RECT, (1, 5)))
    ver = cv2.dilate(ver, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 1)))
    h, w = gris.shape
    filas = _fusionar(_centros(hor.sum(1) / 255, 0.45 * w), max(8, h // 100))
    cols = _fusionar(_centros(ver.sum(0) / 255, 0.45 * h), max(8, w // 100))
    return filas, cols


# ------------------------------------------------------------------ celdas y Tesseract

def _tinta(gris, y0, y1, x0, x1):
    """Recorte ajustado a la tinta de la celda, o None si está vacía."""
    cv2, np = _np()
    if y1 - y0 < 6 or x1 - x0 < 6:
        return None
    rec = gris[y0:y1, x0:x1]
    _, b = cv2.threshold(rec, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    if rec.std() < 12:                          # celda uniforme: Otsu inventa tinta
        return None
    n, _, st, _ = cv2.connectedComponentsWithStats(b, 8)
    hh, ww = b.shape

    def resto_de_linea(c):
        # Largo y delgado. Un texto desenfocado puede fundirse en un solo trazo casi tan ancho como la
        # celda; ese es grueso y no se descarta (antes se tomaba la celda por vacía, sin marcarla).
        return ((c[2] > 0.9 * ww and c[3] < 0.3 * hh) or (c[3] > 0.9 * hh and c[2] < 0.3 * hh))

    cajas = [st[i] for i in range(1, n)
             if st[i][4] >= 6 and not resto_de_linea(st[i])
             and st[i][0] > 0 and st[i][1] > 0 and st[i][0] + st[i][2] < ww and st[i][1] + st[i][3] < hh]
    if not cajas or sum(c[4] for c in cajas) < 25:
        return None
    xa = min(c[0] for c in cajas); ya = min(c[1] for c in cajas)
    xb = max(c[0] + c[2] for c in cajas); yb = max(c[1] + c[3] for c in cajas)
    return rec[max(ya - 2, 0):yb + 2, max(xa - 2, 0):xb + 2], len(cajas)


def _mosaico(recortes):
    cv2, np = _np()
    piezas = []
    for r in recortes:
        esc = ALTURA_TEXTO / max(r.shape[0], 1)
        piezas.append(cv2.resize(r, (max(1, int(r.shape[1] * esc)), ALTURA_TEXTO),
                                 interpolation=cv2.INTER_CUBIC if esc > 1 else cv2.INTER_AREA))
    alto_slot = ALTURA_TEXTO + 2 * RELLENO
    ancho = max(p.shape[1] for p in piezas) + 2 * RELLENO
    lienzo = np.full((alto_slot * len(piezas), ancho), 255, np.uint8)
    for k, p in enumerate(piezas):
        lienzo[k * alto_slot + RELLENO:k * alto_slot + RELLENO + ALTURA_TEXTO, RELLENO:RELLENO + p.shape[1]] = p
    return lienzo, alto_slot


def _tesseract(exe, lienzo, alto_slot, n, lista=None) -> list[tuple[str, float]]:
    cv2, _ = _np()
    with tempfile.TemporaryDirectory() as d:
        ruta = Path(d) / "m.png"
        cv2.imwrite(str(ruta), lienzo)
        cmd = [exe, str(ruta), "stdout", "--psm", "6", "--dpi", "300", "-l", "eng",
               "-c", "preserve_interword_spaces=1"]
        if lista:
            cmd += ["-c", f"tessedit_char_whitelist={lista}"]
        res = subprocess.run(cmd + ["tsv"], capture_output=True, timeout=300,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if res.returncode:
        raise OCRNoDisponible("Tesseract falló: " + res.stderr.decode("utf-8", "replace")[-300:])
    palabras: list[list[tuple[int, str, float]]] = [[] for _ in range(n)]
    for linea in res.stdout.decode("utf-8", "replace").splitlines()[1:]:
        p = linea.split("\t")
        if len(p) < 12 or p[0] != "5" or not p[11].strip():
            continue
        izq, arr, alt, conf = int(p[6]), int(p[7]), int(p[9]), float(p[10])
        k = int((arr + alt / 2) // alto_slot)
        if 0 <= k < n:
            palabras[k].append((izq, p[11], conf))
    out = []
    for ws in palabras:
        ws.sort()
        out.append((" ".join(w for _, w, _ in ws), min((c for _, _, c in ws), default=0.0)))
    return out


# ------------------------------------------------------------------ corrección de texto

_DIG = r"[0-9OolIi|]"


def _digitos(s: str) -> str:
    return s.translate(str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "i": "1", "|": "1"}))


def corregir_turno(texto: str) -> tuple[str, bool]:
    """Devuelve (texto corregido, ¿es válido?). Válido = descanso o rangos que el lector entiende."""
    s = texto.strip().replace("—", "-").replace("–", "-").replace("_", "-")
    if _norm(s).rstrip(".") in DESCANSO:
        return ("D" if s else ""), True
    if re.fullmatch(r"[0Oo]", s):                       # una D leída como cero
        return "D", False
    s = re.sub(_DIG + "+", lambda m: _digitos(m.group()), s)
    s = re.sub(r"(?<=\d)[.,](?=\d{2}\b)", ":", s)          # 6.30 → 6:30
    s = re.sub(r"\s*([-:/])\s*", r"\1", s)                 # 6 - 14 → 6-14
    s = s.replace("/", " / ")
    try:
        for parte in re.split(r"\s*/\s*", s):
            m = _partir_rango(_norm(parte))
            if not m:
                return s, False
            leer_hora(m[0]), leer_hora(m[1])
    except ValueError:
        return s, False
    return s, True


def canonica_turno(s: str):
    """Forma semántica de una celda de turno: 'D' o la tupla de (entrada, salida); None si no se entiende."""
    if _norm(s).rstrip(".") in DESCANSO:
        return "D"
    try:
        return tuple((leer_hora(m[0]), leer_hora(m[1])) for m in
                     (_partir_rango(_norm(p)) for p in re.split(r"\s*/\s*", s.strip())))
    except (ValueError, TypeError):
        return None


def _componentes_esperados(texto: str) -> int:
    """Trazos separados que deja el texto impreso: cada carácter uno; «:» dos; los espacios ninguno."""
    return sum(2 if c == ":" else (0 if c == " " else 1) for c in texto)


def corregir_fecha(texto: str) -> tuple[str, bool]:
    s = re.sub(r"\s+", "", _digitos(texto.strip())).replace(".", "/")
    try:
        leer_fecha(s)
        return s, True
    except ValueError:
        return s, False


# ------------------------------------------------------------------ lectura

def _fechas_encabezado(cab: dict[int, tuple[str, float]]) -> dict[int, tuple[str, str] | None]:
    """Fecha de cada columna del encabezado: (texto, motivo de duda o "") o None si no es fecha.

    Las columnas de un cuadro suelen ser días seguidos: si la mayoría de las fechas leídas encajan en
    una secuencia (fecha = base + columna), las que no encajan, o no se leyeron, se corrigen con ella y
    se marcan dudosas."""
    import datetime as dt
    from collections import Counter
    leidas = {}
    for j, (crudo, _) in cab.items():
        s, ok = corregir_fecha(crudo)
        if ok:
            leidas[j] = (s, leer_fecha(s))
    out: dict[int, tuple[str, str] | None] = {j: ((leidas[j][0], "") if j in leidas else None) for j in cab}
    if len(leidas) < 3:
        return out
    base, n = Counter(d - dt.timedelta(days=j) for j, (_, d) in leidas.items()).most_common(1)[0]
    if n < 3 or n < 0.6 * len(leidas):
        return out
    js = [j for j, (_, d) in leidas.items() if d - dt.timedelta(days=j) == base]
    usa_barra = sum("/" in leidas[j][0] for j in js) > len(js) / 2
    for j in range(min(js), max(js) + 1):
        esperada = base + dt.timedelta(days=j)
        if j not in cab or (j in leidas and leidas[j][1] == esperada):
            continue
        texto = esperada.strftime("%d/%m/%Y" if usa_barra else "%Y-%m-%d")
        out[j] = (texto, f"fecha {'ilegible' if j not in leidas else 'fuera de la secuencia'} "
                         f"(«{cab[j][0].strip()}»): se tomó {texto}, que sigue la secuencia de días")
    # A los lados de la secuencia: un encabezado ilegible que parece fecha (tiene dígitos) se completa
    # con la secuencia; una fecha legible que no encaja se marca sin corregir.
    for paso, inicio in ((-1, min(js) - 1), (1, max(js) + 1)):
        j = inicio
        while j in cab:
            esperada = base + dt.timedelta(days=j)
            texto = esperada.strftime("%d/%m/%Y" if usa_barra else "%Y-%m-%d")
            if j in leidas:
                if leidas[j][1] != esperada:
                    out[j] = (leidas[j][0], "fecha fuera de la secuencia de días: revísela")
            elif re.search(r"\d", cab[j][0]):
                out[j] = (texto, f"fecha ilegible («{cab[j][0].strip()}»): se tomó {texto}, que sigue la "
                                 "secuencia de días")
            else:
                break
            j += paso
    return out


def leer_foto(origen: str | Path | bytes, tesseract: str | None = None) -> LecturaFoto:
    cv2, np = _np()
    exe = tesseract or encontrar_tesseract()
    if not exe:
        raise OCRNoDisponible("No se encontró Tesseract. Instálelo (docs/ocr.md) o defina NOMINA_TESSERACT.")
    datos = origen if isinstance(origen, (bytes, bytearray)) else Path(origen).read_bytes()
    img = cv2.imdecode(np.frombuffer(datos, np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("No se pudo abrir la imagen (use JPG o PNG)")
    lado = max(img.shape[:2])
    if lado > 3200 or lado < 1400:
        f = (3200 if lado > 3200 else 2000) / lado
        img = cv2.resize(img, None, fx=f, fy=f, interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC)
    gris = _enderezar(_gris_normalizado(img))
    filas_y, cols_x = _rejilla(gris)
    if len(filas_y) >= 3:
        # Filas bajas (tabla pequeña en la foto): se amplía para que cada fila tenga unos 64 px.
        paso = sorted(b[0] - a[0] for a, b in zip(filas_y, filas_y[1:]))[len(filas_y) // 2 - 1]
        if paso < 56:
            f = min(64 / paso, 3.0)
            gris = cv2.resize(gris, None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC)
            filas_y, cols_x = _rejilla(gris)
    if len(filas_y) < 3 or len(cols_x) < 3:
        raise ValueError("No se encontró la cuadrícula del cuadro. La foto debe mostrar la tabla completa, con "
                         "bordes visibles, de frente y bien iluminada.")
    nf, nc = len(filas_y) - 1, len(cols_x) - 1
    recortes: dict[tuple[int, int], object] = {}
    glifos: dict[tuple[int, int], int] = {}
    for i in range(nf):
        (ya, ga), (yb, gb) = filas_y[i], filas_y[i + 1]
        for j in range(nc):
            (xa, gxa), (xb, gxb) = cols_x[j], cols_x[j + 1]
            r = _tinta(gris, int(ya + ga / 2 + 3), int(yb - gb / 2 - 3), int(xa + gxa / 2 + 3), int(xb - gxb / 2 - 3))
            if r is not None:
                recortes[i, j], glifos[i, j] = r

    def leer(claves, lista=None, binarizar=False):
        claves = [k for k in claves if k in recortes]
        if not claves:
            return {}
        lienzo, alto = _mosaico([recortes[k] for k in claves])
        if binarizar:
            _, lienzo = cv2.threshold(lienzo, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return dict(zip(claves, _tesseract(exe, lienzo, alto, len(claves), lista)))

    cab = leer([(0, j) for j in range(nc)])
    nombres = leer([(i, 0) for i in range(1, nf)])
    fechas = _fechas_encabezado({j: cab.get((0, j), ("", 0.0)) for j in range(1, nc)})
    es_fecha = {j: fechas[j] is not None for j in range(1, nc)}
    claves_turno = [(i, j) for i in range(1, nf) for j in range(1, nc) if es_fecha[j]]
    turnos = leer(claves_turno, LISTA_TURNO)
    turnos2 = leer(claves_turno, LISTA_TURNO, binarizar=True)       # segunda opinión
    otros = leer([(i, j) for i in range(1, nf) for j in range(1, nc) if not es_fecha[j]])
    leidos = {**cab, **nombres, **otros}

    filas: list[list[str]] = []
    dudosas: list[CeldaDudosa] = []

    for i in range(nf):
        fila = []
        for j in range(nc):
            tinta = (i, j) in recortes
            motivos: list[str] = []
            if i == 0 and j >= 1 and es_fecha[j]:
                crudo, conf = cab.get((0, j), ("", 0.0))
                texto, motivo = fechas[j]
                if motivo:
                    motivos.append(motivo)
                elif conf < CONFIANZA_MINIMA:
                    motivos.append("confianza baja")
            elif i >= 1 and j >= 1 and es_fecha[j]:
                crudo, conf = turnos.get((i, j), ("", 100.0))
                crudo2, conf2 = turnos2.get((i, j), ("", 100.0))
                t1, ok1 = corregir_turno(crudo)
                t2, ok2 = corregir_turno(crudo2)
                if tinta:                       # con tinta, una lectura vacía no es un descanso
                    ok1 = ok1 and bool(crudo.strip())
                    ok2 = ok2 and bool(crudo2.strip())
                texto = t1 if ok1 or not ok2 else t2
                alto_r, ancho_r = recortes[i, j].shape if tinta else (1, 1)
                if tinta and glifos[i, j] == 1 and ancho_r <= 1.4 * alto_r and canonica_turno(texto) != "D":
                    texto = "D"
                    motivos.append("un solo carácter: se tomó como descanso (D)")
                elif tinta and (ok1 or ok2) and glifos[i, j] > _componentes_esperados(texto):
                    motivos.append(f"hay {glifos[i, j]} trazos y se leyeron menos caracteres: puede faltar uno")
                elif not ok1 and not ok2:
                    motivos.append("hay tinta pero no se leyó texto" if tinta and not crudo.strip()
                                   else "no se entiende como turno")
                elif tinta and (not ok1 or not ok2 or canonica_turno(t1) != canonica_turno(t2)):
                    motivos.append(f"las dos lecturas no coinciden («{crudo.strip()}» y «{crudo2.strip()}»)")
                else:
                    # Confianza baja pesa menos si las dos lecturas coinciden y los trazos cuadran con
                    # los caracteres leídos (sin carácter perdido ni sobrante).
                    cuadra = tinta and glifos[i, j] == _componentes_esperados(texto)
                    if tinta and min(conf, conf2) < (CONFIANZA_CUADRA if cuadra else CONFIANZA_MINIMA):
                        motivos.append("confianza baja")
                    if texto.replace(" ", "") != crudo.strip().replace(" ", ""):
                        motivos.append("se corrigió la lectura")
                conf = min(conf, conf2)
            else:
                crudo, conf = leidos.get((i, j), ("", 100.0))
                texto = re.sub(r"\s+", " ", crudo).strip()
                if tinta and not texto:
                    motivos.append("hay tinta pero no se leyó texto")
                elif tinta and conf < CONFIANZA_MINIMA and not (i == 0 and j == 0):
                    motivos.append("confianza baja")
            if motivos:
                dudosas.append(CeldaDudosa(i + 1, f"{col_letra(j)}{i + 1}", crudo.strip(), texto, conf,
                                           "; ".join(motivos)))
            fila.append(texto)
        filas.append(fila)
    while filas and not any(filas[-1]):
        filas.pop()

    cuadro = leer_filas([list(f) for f in filas])
    cuadro.problemas.insert(0, Problema(None, None, f"Cuadro leído de una foto ({nf} filas × {nc} columnas, "
                                        "compruebe que son las de la foto): revise cada celda contra la foto "
                                        "antes de calcular", False))
    for d in dudosas:
        cuadro.problemas.append(Problema(d.fila, d.celda, f"Lectura dudosa: {d}", False))
    return LecturaFoto(filas, dudosas, cuadro, (nf, nc))


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Lee la foto de un cuadro de turnos y deja un CSV para revisar.")
    ap.add_argument("foto")
    ap.add_argument("-o", "--salida", help="CSV de salida (por defecto: <foto>_revisar.csv)")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    lec = leer_foto(a.foto)
    salida = Path(a.salida or Path(a.foto).with_suffix("").as_posix() + "_revisar.csv")
    salida.write_bytes(lec.a_csv())
    print(f"Cuadrícula de {lec.forma[0]} filas × {lec.forma[1]} columnas. CSV para revisar: {salida}")
    print(f"{len(lec.dudosas)} celdas dudosas:" if lec.dudosas else "Sin celdas dudosas (igual revise contra la foto).")
    for d in lec.dudosas:
        print("  -", d)
    for p in lec.cuadro.problemas[1:]:
        if "Lectura dudosa" not in p.mensaje:
            print("  *", p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
