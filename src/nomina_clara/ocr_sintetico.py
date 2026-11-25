"""Cuadros de turnos sintéticos con respuesta conocida, para medir el OCR (docs/ocr.md).

Dibuja un cuadro (formato 2 de la plantilla: una fila por persona, una columna por día) con Pillow y
lo daña en tres niveles:

- `escaneo`: limpio, apenas suavizado (como un PDF impreso y escaneado).
- `foto`: giro de hasta 2°, algo de perspectiva, sombra suave, ruido y JPEG 75, sobre una mesa.
- `foto_dificil`: giro de hasta 4°, más perspectiva, sombra marcada, desenfoque, ruido y JPEG 55.

    python -m nomina_clara.ocr_sintetico --medir 20      # mide y escribe la tabla de docs/ocr.md

No representa letra a mano ni fotos reales: es una cota de lo que el método puede hacer.
"""
from __future__ import annotations

import datetime as dt
import io
import random
import re
import sys
import time
from pathlib import Path

NOMBRES = ["Vigilante 1", "Vigilante 2", "Cajera 1", "Cajero 2", "C-014", "C-027", "Aux. 3", "Mesero 4",
           "Turno A", "Enfermera 5", "Bodega 2", "Portero 1", "Ana R.", "Luis M.", "Operario 7", "Cocina 1"]
TURNOS = ["6-14", "14-22", "22-6", "06:00-14:00", "14:00-22:00", "22:00-06:00", "7-15", "9-17", "18-6",
          "8-12 / 14-18", "6-18", "7:30-15:30", "D", "D", "D", "", ""]
FUENTES_WIN = ["arial.ttf", "calibri.ttf", "verdana.ttf", "tahoma.ttf", "segoeui.ttf", "times.ttf", "consola.ttf"]
FUENTES_LINUX = ["DejaVuSans.ttf", "DejaVuSerif.ttf", "DejaVuSansMono.ttf", "LiberationSans-Regular.ttf"]
NIVELES = ("escaneo", "foto", "foto_dificil")


def fuentes_disponibles() -> list[str]:
    cands = [Path(r"C:\Windows\Fonts") / f for f in FUENTES_WIN]
    for base in (Path("/usr/share/fonts"), Path("/Library/Fonts"), Path("/System/Library/Fonts")):
        if base.exists():
            cands += [p for f in FUENTES_LINUX for p in base.rglob(f)]
    return [str(p) for p in cands if p.exists()]


def cuadro_aleatorio(rng: random.Random, personas: int, dias: int, inicio: dt.date) -> list[list[str]]:
    fmt = rng.choice(["%Y-%m-%d", "%d/%m/%Y"])
    cab = ["Trabajador"] + [(inicio + dt.timedelta(days=k)).strftime(fmt) for k in range(dias)]
    filas = [cab]
    for n in rng.sample(NOMBRES, personas):
        filas.append([n] + [rng.choice(TURNOS) for _ in range(dias)])
    return filas


def dibujar(filas, fuente: str, tam: int, rng: random.Random):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(fuente, tam)
    fb = f
    pad = int(tam * 0.6)
    anchos = [max(int(f.getlength(str(fila[j]))) for fila in filas) + 2 * pad for j in range(len(filas[0]))]
    alto = int(tam * 1.9)
    W, H = sum(anchos) + 1, alto * len(filas) + 1
    m = int(tam * 2)
    img = Image.new("L", (W + 2 * m, H + 2 * m), 255)
    d = ImageDraw.Draw(img)
    grosor = rng.choice([1, 2, 2, 3])
    y = m
    for i, fila in enumerate(filas):
        x = m
        for j, txt in enumerate(fila):
            if i == 0:
                d.rectangle([x, y, x + anchos[j], y + alto], fill=rng.choice([225, 235, 245]))
            if txt:
                ancho_txt = f.getlength(txt)
                tx = x + pad if j == 0 else x + (anchos[j] - ancho_txt) / 2
                d.text((tx, y + (alto - tam) / 2 - tam * 0.1), txt, fill=0, font=fb)
            x += anchos[j]
        y += alto
    xs = [m]
    for a in anchos:
        xs.append(xs[-1] + a)
    for k in range(len(filas) + 1):
        d.line([(m, m + k * alto), (xs[-1], m + k * alto)], fill=0, width=grosor)
    for x in xs:
        d.line([(x, m), (x, m + H - 1)], fill=0, width=grosor)
    return img


def degradar(img, nivel: str, rng: random.Random) -> bytes:
    import numpy as np
    from PIL import Image, ImageFilter
    if nivel == "escaneo":
        out = img.filter(ImageFilter.GaussianBlur(0.4)).convert("RGB")
        b = io.BytesIO(); out.save(b, "PNG"); return b.getvalue()
    duro = nivel == "foto_dificil"
    # Hoja sobre una mesa: margen de color.
    W, H = img.size
    mx, my = int(W * 0.12), int(H * 0.15)
    mesa = Image.new("RGB", (W + 2 * mx, H + 2 * my), tuple(rng.randint(70, 140) for _ in range(3)))
    papel = Image.merge("RGB", [img.point(lambda v, c=c: int(v * c)) for c in (1.0, 0.98, 0.94)])
    mesa.paste(papel, (mx, my))
    # Perspectiva: desplaza las cuatro esquinas.
    w2, h2 = mesa.size
    k = 0.06 if duro else 0.03
    def j(v): return rng.uniform(-k, k) * v
    src = [(j(w2), j(h2)), (w2 + j(w2), j(h2)), (w2 + j(w2), h2 + j(h2)), (j(w2), h2 + j(h2))]
    dst = [(0, 0), (w2, 0), (w2, h2), (0, h2)]
    coefs = _coef_perspectiva(dst, src)
    mesa = mesa.transform((w2, h2), Image.PERSPECTIVE, coefs, Image.BICUBIC, fillcolor=(90, 80, 70))
    mesa = mesa.rotate(rng.uniform(-4, 4) if duro else rng.uniform(-2, 2), Image.BICUBIC, expand=True,
                       fillcolor=(90, 80, 70))
    a = np.asarray(mesa).astype(np.float32)
    # Sombra: gradiente de luz.
    hh, ww = a.shape[:2]
    gx = np.linspace(0, 1, ww)[None, :, None]
    gy = np.linspace(0, 1, hh)[:, None, None]
    fuerza = 0.45 if duro else 0.25
    luz = 1 - fuerza * (rng.random() * gx + rng.random() * gy) / 2
    a = a * luz
    a += np.random.default_rng(rng.randint(0, 10**9)).normal(0, 10 if duro else 6, a.shape)
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    out = out.filter(ImageFilter.GaussianBlur(1.2 if duro else 0.7))
    escala = (1500 if duro else 2000) / max(out.size)
    if escala < 1:
        out = out.resize((int(out.width * escala), int(out.height * escala)), Image.LANCZOS)
    b = io.BytesIO()
    out.save(b, "JPEG", quality=55 if duro else 75)
    return b.getvalue()


def _coef_perspectiva(pa, pb):
    import numpy as np
    m = []
    for (x, y), (u, v) in zip(pa, pb):
        m.append([x, y, 1, 0, 0, 0, -u * x, -u * y])
        m.append([0, 0, 0, x, y, 1, -v * x, -v * y])
    A = np.array(m, dtype=float)
    B = np.array(pb, dtype=float).reshape(8)
    return np.linalg.solve(A, B).tolist()


def generar(semilla: int, nivel: str, fuentes: list[str]):
    """(bytes de la imagen, filas verdaderas, descripción)."""
    rng = random.Random(semilla)
    personas, dias = rng.randint(3, 10), rng.randint(5, 14)
    filas = cuadro_aleatorio(rng, personas, dias, dt.date(2026, 11, 2) + dt.timedelta(days=rng.randint(0, 20)))
    fuente = rng.choice(fuentes)
    tam = rng.choice([18, 22, 26, 30])
    img = dibujar(filas, fuente, tam, rng)
    return degradar(img, nivel, rng), filas, f"{Path(fuente).stem} {tam}px {personas}×{dias}"


# ------------------------------------------------------------------ medición

def canonica_turno(s: str):
    from .ocr_cuadros import canonica_turno as c
    r = c(s)
    return ("inválido", s) if r is None else r


def comparar(verdad, lectura) -> dict:
    """Por tipo de celda (turno, fecha, nombre): celdas, aciertos, marcadas dudosas y errores
    silenciosos (equivocadas y NO marcadas dudosas)."""
    from .lector_cuadros import col_letra, leer_fecha
    dudosas = {d.celda for d in lectura.dudosas}
    r = {"forma_ok": lectura.forma == (len(verdad), len(verdad[0])), "ejemplos": []}
    for tipo in TIPOS:
        r[tipo] = dict.fromkeys(("celdas", "aciertos", "dudosas", "silenciosos"), 0)
    for i, fila in enumerate(verdad):
        for j, v in enumerate(fila):
            if i == 0 and j == 0:
                continue                                  # «Trabajador»: no se usa
            leido = lectura.filas[i][j] if i < len(lectura.filas) and j < len(lectura.filas[i]) else None
            ref = f"{col_letra(j)}{i + 1}"
            if i == 0:
                tipo = "fecha"
                try:
                    ok = leido is not None and leer_fecha(leido) == leer_fecha(v)
                except ValueError:
                    ok = False
            elif j == 0:
                tipo = "nombre"
                ok = leido is not None and re.sub(r"\s+", " ", leido).strip() == v
            else:
                tipo = "turno"
                ok = leido is not None and canonica_turno(leido) == canonica_turno(v)
            a = r[tipo]
            a["celdas"] += 1
            a["aciertos"] += ok
            a["dudosas"] += ref in dudosas
            if not ok and ref not in dudosas:
                a["silenciosos"] += 1
            if not ok:
                r["ejemplos"].append((tipo, ref, v, leido, "marcada" if ref in dudosas else "SILENCIOSA"))
    return r


TIPOS = ("turno", "fecha", "nombre")


def medir(n: int, semilla0: int = 1000) -> dict:
    from .ocr_cuadros import leer_foto
    fuentes = fuentes_disponibles()
    tot = {}
    for nivel in NIVELES:
        acc = {"fotos": 0, "forma_ok": 0, "fallos": 0, "segundos": 0.0, "fotos_turnos_sin_silencioso": 0,
               "ejemplos": [], **{t: dict.fromkeys(("celdas", "aciertos", "dudosas", "silenciosos"), 0) for t in TIPOS}}
        for k in range(n):
            img, verdad, desc = generar(semilla0 + k, nivel, fuentes)
            acc["fotos"] += 1
            t0 = time.perf_counter()
            try:
                lec = leer_foto(img)
            except ValueError as e:
                acc["fallos"] += 1
                acc["ejemplos"].append((desc, "no se leyó", str(e)[:60]))
                continue
            acc["segundos"] += time.perf_counter() - t0
            c = comparar(verdad, lec)
            acc["forma_ok"] += c["forma_ok"]
            for t in TIPOS:
                for x in c[t]:
                    acc[t][x] += c[t][x]
            acc["fotos_turnos_sin_silencioso"] += c["turno"]["silenciosos"] == 0 and c["fecha"]["silenciosos"] == 0
            acc["ejemplos"] += [(desc, *e) for e in c["ejemplos"]]
        tot[nivel] = acc
    return tot


def _pct(x, t):
    return f"{100 * x / t:.1f} %" if t else "—"


def tabla(res: dict) -> str:
    filas = ["| Nivel | Fotos leídas | Cuadrícula bien | Turnos bien | Turnos marcados dudosos | Turnos mal sin marcar | "
             "Fechas bien | Fechas mal sin marcar | Nombres bien | Fotos sin ningún turno ni fecha mal sin marcar | "
             "Segundos por foto |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for nivel, a in res.items():
        leidas = a["fotos"] - a["fallos"]
        tu, fe, no = a["turno"], a["fecha"], a["nombre"]
        filas.append(
            f"| {nivel} | {leidas} de {a['fotos']} | {a['forma_ok']} de {a['fotos']} | "
            f"{_pct(tu['aciertos'], tu['celdas'])} ({tu['celdas']}) | "
            f"{_pct(tu['dudosas'], tu['celdas'])} | **{tu['silenciosos']}** ({_pct(tu['silenciosos'], tu['celdas'])}) | "
            f"{_pct(fe['aciertos'], fe['celdas'])} | **{fe['silenciosos']}** | {_pct(no['aciertos'], no['celdas'])} | "
            f"{a['fotos_turnos_sin_silencioso']} de {a['fotos']} | {a['segundos'] / leidas if leidas else 0:.1f} |")
    return "\n".join(filas)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--medir", type=int, default=10)
    ap.add_argument("--semilla", type=int, default=1000)
    ap.add_argument("--ejemplos", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    res = medir(a.medir, a.semilla)
    print(tabla(res))
    if a.ejemplos:
        for nivel, r in res.items():
            print(f"\n{nivel}:")
            for e in r["ejemplos"]:
                if e[1] != "nombre":
                    print("  ", e)
