"""OCR de fotos de cuadros. Las pruebas de texto corren siempre; las de imagen necesitan OpenCV y el
programa Tesseract y se saltan si faltan (p. ej. en CI)."""
import random

import pytest

from nomina_clara.ocr_cuadros import (_componentes_esperados, _fechas_encabezado, canonica_turno, corregir_fecha,
                                      corregir_turno)


# ------------------------------------------------------------------ corrección de texto (sin Tesseract)

@pytest.mark.parametrize("leido, esperado", [
    ("6-14", "6-14"),
    ("O6:OO-14:OO", "06:00-14:00"),        # O por 0
    ("l4-22", "14-22"),                    # l por 1
    ("6.30-14.30", "6:30-14:30"),          # punto por dos puntos
    ("6 - 14", "6-14"),
    ("8-12/14-18", "8-12 / 14-18"),
    ("D", "D"),
    ("", ""),
])
def test_corregir_turno_valido(leido, esperado):
    texto, ok = corregir_turno(leido)
    assert ok and texto == esperado


@pytest.mark.parametrize("leido", ["0", "O"])
def test_cero_solo_se_propone_como_descanso_pero_queda_dudoso(leido):
    assert corregir_turno(leido) == ("D", False)


@pytest.mark.parametrize("leido", ["7515", "22-46", "9-1x", "eo |"])
def test_turno_ilegible_no_es_valido(leido):
    assert corregir_turno(leido)[1] is False


def test_canonica_iguala_formas_de_escribir_el_mismo_turno():
    assert canonica_turno("6-14") == canonica_turno("06:00-14:00")
    assert canonica_turno("d") == "D"
    assert canonica_turno("nada") is None


def test_corregir_fecha():
    assert corregir_fecha("2O26-11-O9") == ("2026-11-09", True)
    assert corregir_fecha("04.11.2026") == ("04/11/2026", True)
    assert corregir_fecha("11/2026")[1] is False


def test_componentes_esperados():
    assert _componentes_esperados("14-22") == 5
    assert _componentes_esperados("06:00-14:00") == 13      # cada «:» son dos puntos
    assert _componentes_esperados("8-12 / 14-18") == 10


def test_secuencia_de_fechas_completa_y_corrige_el_encabezado():
    cab = {1: ("2026-11-02", 90), 2: ("2026-11-03", 90), 3: ("2O26-11-,", 40), 4: ("2026-11-05", 90),
           5: ("2026-11-89", 60), 6: ("2026-11-07", 90)}
    f = _fechas_encabezado(cab)
    assert f[1] == ("2026-11-02", "")
    assert f[3][0] == "2026-11-04" and "ilegible" in f[3][1]
    assert f[5][0] == "2026-11-06" and f[5][1]            # leída pero inválida: se corrige y se marca
    assert f[6] == ("2026-11-07", "")


def test_columna_sin_fecha_no_se_toma_como_dia():
    f = _fechas_encabezado({1: ("2026-11-02", 90), 2: ("2026-11-03", 90), 3: ("2026-11-04", 90),
                            4: ("Total", 90)})
    assert f[4] is None


# ------------------------------------------------------------------ fotos (necesitan Tesseract)

from nomina_clara.ocr_cuadros import encontrar_tesseract, leer_foto  # noqa: E402
from nomina_clara.ocr_sintetico import comparar, dibujar, fuentes_disponibles, generar  # noqa: E402

try:
    import cv2
    import numpy  # noqa: F401
    import PIL  # noqa: F401
except ImportError:
    cv2 = None
necesita_tesseract = pytest.mark.skipif(cv2 is None or encontrar_tesseract() is None,
                                        reason="falta OpenCV/NumPy/Pillow o el programa Tesseract")
FUENTES = fuentes_disponibles()


@necesita_tesseract
@pytest.mark.skipif(not FUENTES, reason="sin fuentes TrueType")
@pytest.mark.parametrize("nivel", ["escaneo", "foto"])
def test_foto_sintetica_sin_errores_silenciosos(nivel):
    """Ninguna celda de turno o fecha mal leída puede quedar sin marcar como dudosa."""
    for semilla in (11, 12, 13):
        img, verdad, desc = generar(semilla, nivel, FUENTES)
        lec = leer_foto(img)
        r = comparar(verdad, lec)
        assert r["forma_ok"], desc
        assert r["turno"]["silenciosos"] == 0 and r["fecha"]["silenciosos"] == 0, (desc, r["ejemplos"])


@necesita_tesseract
@pytest.mark.skipif(not FUENTES, reason="sin fuentes TrueType")
def test_csv_de_revision_vuelve_a_cargar_como_cuadro():
    from nomina_clara.lector_cuadros import leer_bytes, leer_filas
    rng = random.Random(3)
    verdad = [["Trabajador", "2026-11-02", "2026-11-03", "2026-11-04"],
              ["Vigilante 1", "6-14", "14-22", "D"],
              ["Vigilante 2", "22-6", "D", "06:00-14:00"]]
    import io
    img = dibujar(verdad, FUENTES[0], 26, rng)
    b = io.BytesIO(); img.convert("RGB").save(b, "PNG")
    lec = leer_foto(b.getvalue())
    assert lec.filas == verdad
    esperado = leer_filas(verdad)
    vuelta = leer_bytes(lec.a_csv(), "revisar.csv")
    assert vuelta.turnos == esperado.turnos
    assert any("leído de una foto" in p.mensaje for p in lec.cuadro.problemas)


@necesita_tesseract
def test_imagen_sin_tabla_da_error_claro():
    import numpy as np
    blanca = cv2.imencode(".png", np.full((800, 1200), 255, np.uint8))[1].tobytes()
    with pytest.raises(ValueError, match="cuadrícula"):
        leer_foto(blanca)


@pytest.mark.skipif(cv2 is None, reason="falta OpenCV")
def test_imagen_corrupta_da_error_claro():
    with pytest.raises(Exception, match="imagen|Tesseract"):
        leer_foto(b"esto no es una imagen", tesseract=encontrar_tesseract() or "no-existe")


@pytest.mark.skipif(cv2 is None, reason="falta OpenCV")
def test_texto_fundido_en_un_trazo_no_se_toma_por_celda_vacia():
    """Con letra pequeña y desenfoque, «22:00-06:00» puede quedar como un solo trazo casi tan ancho como
    la celda. Antes se descartaba como resto de línea y la celda salía vacía sin marcar (docs/ocr.md)."""
    import numpy as np
    from nomina_clara.ocr_cuadros import _tinta
    celda = np.full((46, 187), 255, np.uint8)
    celda[12:42, 8:178] = 40          # trazo grueso: 170 de 187 px de ancho y 30 de alto
    assert _tinta(celda, 0, 46, 0, 187) is not None
    linea = np.full((46, 187), 255, np.uint8)
    linea[20:24, 2:185] = 40          # resto de línea: largo y delgado
    assert _tinta(linea, 0, 46, 0, 187) is None
