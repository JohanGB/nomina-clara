"""Pruebas de extremo a extremo de la página (Playwright + Chromium, viewport de celular).

Cada cifra que muestra la página se compara con lo que devuelve el motor en Python
(`nomina_clara.web_api`) para los mismos datos. Necesitan Chromium de Playwright
(`python -m playwright install chromium`) y red para descargar Pyodide desde jsDelivr.
Para saltarlas: `pytest -m "not e2e"`.
"""
import datetime as dt
import functools
import http.server
import shutil
import sys
import threading
from pathlib import Path
from urllib.parse import urlparse

import pytest

from nomina_clara import web_api

pytestmark = pytest.mark.e2e
playwright = pytest.importorskip("playwright.sync_api")

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "web"))
import construir  # noqa: E402

CELULAR = {"width": 390, "height": 844}
ESPERA_MOTOR = 180_000


class _Silencioso(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript",
                      ".mjs": "text/javascript", ".wasm": "application/wasm"}

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def sitio(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("sitio")
    shutil.copytree(RAIZ / "web", raiz, dirs_exist_ok=True, ignore=shutil.ignore_patterns("paquete", "vendor", "*.py"))
    construir.construir(raiz / "paquete")
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Silencioso, directory=str(raiz)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/index.html"
    srv.shutdown()


@pytest.fixture(scope="module")
def contexto():
    with playwright.sync_playwright() as p:
        try:
            navegador = p.chromium.launch()
        except Exception as e:                      # navegador no instalado
            pytest.skip(f"Chromium de Playwright no disponible: {e}")
        ctx = navegador.new_context(viewport=CELULAR, device_scale_factor=2, is_mobile=True, has_touch=True,
                                    locale="es-CO")
        ctx.peticiones = []
        ctx.on("request", lambda r: ctx.peticiones.append((r.method, r.url)))
        yield ctx
        ctx.close()
        navegador.close()


@pytest.fixture
def pagina(contexto, sitio):
    pg = contexto.new_page()
    errores = []
    pg.on("pageerror", lambda e: errores.append(str(e)))
    pg.goto(sitio)
    try:
        pg.wait_for_selector("body[data-motor=listo]", state="attached", timeout=ESPERA_MOTOR)
    except playwright.TimeoutError:
        estado = pg.inner_text("#estado-motor")
        pg.close()
        pytest.skip(f"El motor no cargó (¿sin red para jsDelivr?): {estado}")
    yield pg
    assert errores == [], errores
    pg.close()


def valor(pg, selector) -> float:
    return float(pg.get_attribute(selector, "data-valor"))


def siguiente(pg):
    pg.click("#siguiente")


def aviso_visible(pg):
    av = pg.locator("#aviso-legal")
    assert av.is_visible()
    assert "No es asesoría jurídica" in av.inner_text()
    assert "codigo_sustantivo_trabajo" in av.locator("a").get_attribute("href")


def sin_desborde(pg):
    for sel in ("main", "#resultado"):
        caja = pg.locator(sel).bounding_box()
        assert caja["x"] >= 0 and caja["x"] + caja["width"] <= CELULAR["width"] + 1, sel


# ------------------------------------------------------------------ trabajador

def test_trabajador_me_pagaron_bien(pagina):
    pg = pagina
    aviso_visible(pg)
    pg.click("[data-flujo=trabajador]")
    pg.fill("#campo-salario", "1.750.905")
    assert pg.inner_text("#vista-salario") == "$ 1.750.905"
    siguiente(pg)
    pg.select_option("#campo-quincena", "2026-11-1")
    siguiente(pg)
    pg.check("input[value=si]")
    siguiente(pg)
    for clave, h in (("nocturnas", "10"), ("dominicales_diurnas", "8"), ("dominicales_nocturnas", ""),
                     ("extra_diurnas", "4"), ("extra_nocturnas", "0")):
        pg.fill(f"#campo-h_{clave}", h)
        siguiente(pg)
    pg.fill("#campo-pagado", "1.000.000")
    siguiente(pg)
    pg.wait_for_selector("#resultado", timeout=60_000)
    esperado = web_api.revisar_quincena({"salario_mensual": 1750905, "anio": 2026, "mes": 11, "quincena": 1,
                                         "horas": {"nocturnas": 10, "dominicales_diurnas": 8, "extra_diurnas": 4},
                                         "pagado": 1_000_000})
    assert valor(pg, "#neto-esperado") == pytest.approx(esperado["neto_esperado"], abs=0.01)
    assert pg.get_attribute("#veredicto", "data-veredicto") == "falta"
    assert "Faltarían 50.393" in pg.inner_text("#veredicto")
    renglones = pg.locator("#resultado .renglon[data-concepto]")
    conceptos = [renglones.nth(i).get_attribute("data-concepto") for i in range(renglones.count())]
    assert "4 horas extra de día" in conceptos
    # Cada peso con su cita: todos los pagos y descuentos tienen «¿De dónde sale?».
    assert pg.locator("#resultado details.cita").count() == len(esperado["pagos"]) + len(esperado["descuentos"])
    pg.locator("#resultado details.cita summary").first.click()
    assert "convencion_dias_comerciales" in pg.locator("#resultado details.cita p").first.inner_text()
    assert pg.locator("#resultado .fuentes a[href^='http']").count() >= 5
    aviso_visible(pg)
    sin_desborde(pg)


def test_trabajador_sin_horas_especiales_y_sin_pagado(pagina):
    pg = pagina
    pg.click("[data-flujo=trabajador]")
    pg.fill("#campo-salario", "2000000")
    siguiente(pg)
    pg.select_option("#campo-quincena", "2026-11-2")
    siguiente(pg)
    pg.check("input[value=no]")
    siguiente(pg)
    assert "recibió" in pg.inner_text("label.pregunta")          # se saltan las cinco preguntas de horas
    siguiente(pg)
    pg.wait_for_selector("#resultado", timeout=60_000)
    esperado = web_api.revisar_quincena({"salario_mensual": 2000000, "anio": 2026, "mes": 11, "quincena": 2})
    assert valor(pg, "#neto-esperado") == pytest.approx(esperado["neto_esperado"], abs=0.01)
    assert pg.locator("#veredicto").count() == 0


def test_trabajador_con_retencion_en_la_fuente(pagina):
    # 15.000.000 al mes: el neto sin retención es 6.825.000 y el tope de retención del mes 1.190.532.
    # Le pagan 6.230.000: la diferencia cabe en la retención, así que la página no dice «falta».
    pg = pagina
    pg.click("[data-flujo=trabajador]")
    pg.fill("#campo-salario", "15000000")
    siguiente(pg)
    pg.select_option("#campo-quincena", "2026-11-2")
    siguiente(pg)
    pg.check("input[value=no]")
    siguiente(pg)
    pg.fill("#campo-pagado", "6.230.000")
    siguiente(pg)
    pg.wait_for_selector("#resultado", timeout=60_000)
    esperado = web_api.revisar_quincena({"salario_mensual": 15_000_000, "anio": 2026, "mes": 11, "quincena": 2,
                                         "pagado": 6_230_000})
    assert esperado["veredicto"] == "revisar"
    assert pg.get_attribute("#veredicto", "data-veredicto") == "revisar"
    assert "1.190.532" in pg.inner_text("#veredicto")
    assert valor(pg, "#retencion .renglon[data-concepto]") == pytest.approx(esperado["retencion"]["tope_mes"], abs=0.01)
    sin_desborde(pg)


def test_validacion_una_pregunta_por_pantalla(pagina):
    pg = pagina
    pg.click("[data-flujo=trabajador]")
    assert pg.locator("label.pregunta").count() == 1
    siguiente(pg)
    assert "Escriba un valor" in pg.inner_text("#error")
    pg.fill("#campo-salario", "mil")
    siguiente(pg)
    assert "solo números" in pg.inner_text("#error")
    pg.click("#atras")
    assert pg.locator("[data-flujo]").count() == 3


# ------------------------------------------------------------------ liquidación

def test_liquidacion_formulario_corto(pagina):
    pg = pagina
    pg.click("[data-flujo=liquidacion]")
    pg.fill("#campo-fecha_ingreso", "2024-03-01")
    siguiente(pg)
    pg.fill("#campo-fecha_retiro", "2026-11-20")
    siguiente(pg)
    pg.check("input[value=indefinido]")
    siguiente(pg)
    assert pg.locator("input[value=vencimiento_plazo]").count() == 0        # no aplica a término indefinido
    pg.check("input[value=sin_justa_causa]")
    siguiente(pg)
    pg.fill("#campo-salario", "2.500.000")
    siguiente(pg)
    pg.fill("#campo-vacaciones", "15")
    siguiente(pg)
    pg.wait_for_selector("#resultado", timeout=60_000)
    esperado = web_api.liquidar_contrato({"fecha_ingreso": "2024-03-01", "fecha_retiro": "2026-11-20",
                                          "tipo": "indefinido", "motivo": "sin_justa_causa",
                                          "salario_mensual": 2_500_000, "dias_vacaciones_disfrutados": 15})
    assert valor(pg, "#total-liquidacion") == pytest.approx(esperado["total"], abs=0.01)
    texto = pg.inner_text("#resultado")
    for r in esperado["rubros"]:
        assert r["concepto"] in texto
    assert "Indemnización" in texto
    aviso_visible(pg)
    sin_desborde(pg)


def test_liquidacion_termino_fijo_pregunta_el_plazo(pagina):
    pg = pagina
    pg.click("[data-flujo=liquidacion]")
    pg.fill("#campo-fecha_ingreso", "2026-01-01")
    siguiente(pg)
    pg.fill("#campo-fecha_retiro", "2026-06-30")
    siguiente(pg)
    pg.check("input[value=fijo]")
    siguiente(pg)
    pg.fill("#campo-fecha_fin_pactada", "2026-12-31")
    siguiente(pg)
    pg.check("input[value=sin_justa_causa]")
    siguiente(pg)
    pg.fill("#campo-salario", "3000000")
    siguiente(pg)
    siguiente(pg)                                                         # vacaciones vacío = 0
    pg.wait_for_selector("#resultado", timeout=60_000)
    esperado = web_api.liquidar_contrato({"fecha_ingreso": "2026-01-01", "fecha_retiro": "2026-06-30", "tipo": "fijo",
                                          "motivo": "sin_justa_causa", "salario_mensual": 3_000_000,
                                          "fecha_fin_pactada": "2026-12-31"})
    assert valor(pg, "#total-liquidacion") == pytest.approx(esperado["total"], abs=0.01)


# ------------------------------------------------------------------ empleador

def test_empleador_carga_cuadro_y_ve_costo_con_citas(pagina):
    pg = pagina
    pg.click("[data-flujo=empleador]")
    assert pg.locator("a[href='plantillas/cuadro_turnos.xlsx']").count() == 1
    pg.set_input_files("#campo-archivo", str(RAIZ / "web" / "plantillas" / "cuadro_turnos.xlsx"))
    siguiente(pg)
    pg.wait_for_selector("#resultado", timeout=90_000)
    contenido = (RAIZ / "web" / "plantillas" / "cuadro_turnos.xlsx").read_bytes()
    esperado = web_api.analizar_cuadro(contenido, "cuadro_turnos.xlsx")
    assert valor(pg, "#total-costo") == pytest.approx(esperado["total_costo"], abs=0.01)
    assert valor(pg, "#total-recargos") == pytest.approx(esperado["total_recargos"], abs=0.01)
    tarjetas = pg.locator("details.persona")
    assert tarjetas.count() == 3
    for p in esperado["personas"]:
        t = pg.locator(f"details.persona[data-empleado='{p['empleado']}']")
        assert float(t.get_attribute("data-costo")) == pytest.approx(p["costo_total"], abs=0.01)
    t = tarjetas.first
    t.locator("summary").first.click()
    assert t.locator("details.cita").count() >= 5
    assert "cruza la medianoche" in pg.inner_text("#problemas")
    aviso_visible(pg)
    sin_desborde(pg)


def test_empleador_archivo_con_errores_y_sin_salario(pagina, tmp_path):
    pg = pagina
    malo = tmp_path / "cuadro.csv"
    malo.write_text("empleado;fecha;entrada;salida\nC-1;2026-11-09;06:00;14:00\nC-1;2026-11-10;25:00;06:00\n"
                    "C-2;15/11/2026;8 a. m.;2 p. m.\n", encoding="utf-8")
    pg.click("[data-flujo=empleador]")
    pg.set_input_files("#campo-archivo", str(malo))
    siguiente(pg)
    pg.wait_for_selector("#campo-salario_defecto", timeout=90_000)      # nadie trae salario: se pregunta
    pg.fill("#campo-salario_defecto", "1750905")
    siguiente(pg)
    pg.wait_for_selector("#resultado", timeout=60_000)
    problemas = pg.inner_text("#problemas")
    assert "fila 3, celda C3" in problemas and "'25:00'" in problemas
    esperado = web_api.analizar_cuadro(malo.read_bytes(), "cuadro.csv", salario_por_defecto=1750905)
    assert valor(pg, "#total-costo") == pytest.approx(esperado["total_costo"], abs=0.01)


# ------------------------------------------------------------------ privacidad

def test_ningun_dato_sale_del_equipo(contexto, sitio):
    """Después de los flujos: solo GET, solo a la propia página o a jsDelivr (código de Pyodide).
    Corre al final del módulo (orden de definición)."""
    propio = urlparse(sitio).netloc
    hosts = {urlparse(u).netloc for _, u in contexto.peticiones}
    assert hosts <= {propio, "cdn.jsdelivr.net"}, hosts
    assert {m for m, _ in contexto.peticiones} == {"GET"}
    assert len(contexto.peticiones) > 10
