# Nómina Clara

**Español** · [English below](#english) · [Ficha en el portafolio](https://johangb.github.io/proyectos/nomina-clara.html)

![pruebas](https://github.com/JohanGB/nomina-clara/actions/workflows/pruebas.yml/badge.svg) ![Python](https://img.shields.io/badge/python-3.10%2B-3776AB) ![Licencia](https://img.shields.io/badge/licencia-MIT-green)

[![La historia del proyecto: qué es, cómo funciona y a qué se llegó](docs/historia.png)](https://johangb.github.io/proyectos/nomina-clara.html)

Calcula recargos, horas extra, descansos compensatorios, el costo laboral total, la quincena del
trabajador y la liquidación del contrato en Colombia, **con cada peso explicado**: qué regla se aplicó,
desde cuándo rige, de qué norma sale y si esa regla ya se contrastó con el texto oficial.

> **No es asesoría jurídica.** Es una herramienta educativa. Cada valor cita su norma; antes de un caso
> real, lea el texto oficial ([Código Sustantivo del Trabajo](http://www.secretariasenado.gov.co/senado/basedoc/codigo_sustantivo_trabajo.html))
> o consulte a un abogado laboral.

Versión **1.2.0** (25-nov-2026). **63 de 67** versiones de reglas verificadas contra la fuente primaria.

## Cómo correrlo

Requiere Python 3.10 o más reciente. Probado en Windows 11 (PowerShell) con Python 3.11, en un portátil de 8 GB.

```bash
pip install -e ".[dev]" && python web/servir.py
```

Ese comando instala, arma los paquetes del navegador y abre la página en `http://127.0.0.1:8000`. Los
datos no salen del equipo: el cálculo corre en el navegador con Pyodide. Desde internet solo se
descarga el código de Pyodide, desde jsDelivr.

- Pruebas: `python -m pytest -q` (las de navegador necesitan `python -m playwright install chromium`
  y red; para saltarlas: `-m "not e2e"`).
- Ejemplos de consola: `python ejemplos/rotativo_noviembre.py`, `ejemplos/tiempo_parcial_dominicales.py`,
  `ejemplos/liquidacion_despido.py`.
- Optimizador de turnos: `python -m nomina_clara.optimizador 16 4` (16 personas, 4 semanas).
- Foto de un cuadro → CSV para revisar: `pip install -e ".[ocr]"`, instalar Tesseract 5 y
  `python -m nomina_clara.ocr_cuadros foto.jpg` ([ocr.md](docs/ocr.md)).

## Qué hace

| Para | Qué | Dónde |
|---|---|---|
| Empleador | Carga un cuadro de turnos (Excel o CSV) → recargos, alertas legales y costo total por persona, cada peso con su cita. Acepta un día de descanso pactado distinto al domingo (CST art. 179, par. 3) | página, `lector_cuadros.py`, `turnos.py`, `costo_empleador.py` |
| Empleador | Lee la foto de un cuadro impreso con bordes y deja un CSV para revisar, con las celdas dudosas marcadas (no se calcula directo de la foto) | `ocr_cuadros.py` (Tesseract) |
| Empleador | Arma el cuadro más barato que cubre la demanda y cumple jornada, topes de extras, descanso y compensatorios | `optimizador.py` (PuLP + CBC) |
| Trabajador | «¿Me pagaron bien esta quincena?» con salario, quincena, horas especiales y lo recibido; estima el tope de la retención en la fuente para no confundirla con un faltante | página, `web_api.revisar_quincena`, `retencion.py` |
| Ambos | Liquidación: cesantías, intereses, prima, vacaciones e indemnización | página, `liquidacion.py` |
| Regímenes | Tiempo parcial y por horas, servicio doméstico (interno, externo, por días), aprendices (Ley 2466) y salario integral | `tiempo_parcial.py`, `domestico.py`, `aprendiz.py`, `salario_integral.py` |

La Ley 2466 de 2025 y la Ley 2101 de 2021 cambian las reglas en fechas escalonadas: el trabajo
nocturno empieza a las 7 p. m. desde el 26-dic-2025; el recargo dominical sube de 75 % a 100 % entre 2025
y 2027; la jornada baja a 42 h el 15-jul-2026. El motor evalúa **cada minuto con la regla vigente ese día**.

## Arquitectura

```mermaid
flowchart LR
  Y["reglas/parametros.yaml<br/>valor · vigencia · fuente · URL · estado"] --> M["reglas_motor.py<br/>regla vigente en una fecha"]
  H["holidays (Colombia)<br/>+ ajustes del YAML"] --> M
  X["Excel / CSV"] --> LC["lector_cuadros.py<br/>errores con fila y celda"]
  LC --> T["turnos.py<br/>minuto a minuto"]
  M --> T
  T --> K["compensatorio.py"]
  T --> CE["costo_empleador.py"]
  CE --> R["tiempo_parcial · domestico<br/>aprendiz · salario_integral"]
  M --> LQ["liquidacion.py"]
  T --> O["optimizador.py<br/>PuLP + CBC"]
  O -. "verifica con" .-> T
  T & CE & LQ & K --> W["web_api.py<br/>JSON + citas + fuentes"]
  W --> PY["Pyodide en un Web Worker"]
  PY --> UI["web/: una pregunta por pantalla<br/>empleador · trabajador · liquidación"]
```

**Reglas como datos.** Ningún valor legal está escrito en Python: todo está en
`src/nomina_clara/reglas/parametros.yaml`, con vigencia (`desde`), fuente y estado. `verificado` exige
la URL del texto oficial, la fecha de consulta y una cita textual. El cargador rechaza lo que no cumpla.
Algunas se leyeron en compilaciones institucionales (Senado, Función Pública, Colpensiones), no en el
Diario Oficial; el detalle está en [docs/verificacion_reglas.md](docs/verificacion_reglas.md).

## Tabla de reglas

Generada con `python -m nomina_clara.tabla_reglas --resumen` (la columna «Vigente hoy» es del 24-nov-2026).
Detalle, motivos de lo pendiente y enlaces en [docs/verificacion_reglas.md](docs/verificacion_reglas.md).

| Regla | Versiones | Verificadas | Vigente hoy |
|---|---|---|---|
| `aportes_empleador` | 1 | 1 | salud: 0.085; pension: 0.12; caja_compensacion: 0.04; icbf: 0.03; s… (verificado) |
| `aportes_trabajador` | 1 | 1 | pension: 0.04; fondo_solidaridad: … (verificado) |
| `aprendiz_apoyo_sostenimiento` | 1 | 1 | tradicional: …; dual: …; universitario_minimo: 1.0; duracion_maxima… (verificado) |
| `aprendiz_derechos_por_fase` | 1 | 1 | lectiva: …; practica: … (verificado) |
| `aprendiz_parafiscales` | 1 | 1 | lectiva: …; practica: …; base_cotizacion_smmlv: 1; prestaciones_cue… (verificado) |
| `auxilio_transporte` | 2 | 2 | 249095 (verificado) |
| `auxilio_transporte_en_base_prestaciones` | 1 | 1 | cesantias: True; prima: True; vacaciones: False; ibc: False (verificado) |
| `auxilio_transporte_tiempo_parcial` | 1 | 1 | proporcional_dias_laborados (verificado) |
| `auxilio_transporte_tope_smmlv` | 1 | 1 | 2 (verificado) |
| `cesantias_base_salario` | 1 | 1 | meses_sin_variacion: 3; meses_promedio: 12 (verificado) |
| `compensatorio_incluye_festivos` | 1 | 1 | True (verificado) |
| `compensatorio_plazo` | 1 | 1 | semana_siguiente (verificado) |
| `convencion_dias_comerciales` | 1 | 0 | dias_mes: 30; dias_anio: 360 (por verificar) |
| `cotizacion_por_semanas` | 1 | 1 | dias_menos_de: 30; salario_menor_a_smmlv: 1; tabla: …; valor_semana… (verificado) |
| `cotizacion_salud_total` | 1 | 1 | total: 0.125; empleador: 0.085; trabajador: 0.04; base_minima_smmlv: 1 (verificado) |
| `derechos_trabajo_dominical` | 1 | 1 | ocasional: eleccion_trabajador; habitual: recargo_y_compensatorio (verificado) |
| `descanso_semanal_minimo_horas` | 1 | 1 | 24 (verificado) |
| `dia_descanso_pactado` | 2 | 2 | 0, 1, 2, 3, 4, 5, 6 (verificado) |
| `domestico_aportes_hogar` | 1 | 0 | caja_compensacion: True; icbf: False; sena: False (por verificar) |
| `domestico_auxilio_interno` | 1 | 1 | False (verificado) |
| `domestico_contrato_escrito` | 1 | 1 | contrato_escrito: True; registro_pila: True; prestaciones_ley_1788:… (verificado) |
| `domestico_jornada_interno` | 1 | 1 | max_horas_diarias: 10; exceso_es_extra: True (verificado) |
| `dominical_habitual_desde_dias` | 1 | 1 | 3 (verificado) |
| `dominical_proporcional_jornada_incompleta` | 1 | 1 | True (verificado) |
| `dotacion` | 1 | 1 | entregas_por_anio: 3; tope_smmlv: 2; antiguedad_minima_meses: 3; fe… (verificado) |
| `exoneracion_art_114_1` | 1 | 1 | tope_smmlv: 10; rubros: … (verificado) |
| `extra_diurna` | 1 | 1 | 0.25 (verificado) |
| `extra_nocturna` | 1 | 1 | 0.75 (verificado) |
| `factor_divisor_hora_mensual` | 1 | 0 | 5 (por verificar) |
| `festivo_virgen_chiquinquira` | 1 | 1 | True (verificado) |
| `hora_extra_incluye_trabajo_ordinario` | 1 | 1 | 1.0 (verificado) |
| `ibc_maximo_smmlv` | 1 | 1 | 25 (verificado) |
| `indemnizacion_despido` | 1 | 1 | umbral_smmlv: 10; menos_de_umbral: …; umbral_o_mas: …; obra_labor_m… (verificado) |
| `indemnizacion_moratoria` | 1 | 1 | tope_meses: 24; tope_aplica_si_salario_mayor_a_smmlv: 1 (verificado) |
| `inicio_nocturno` | 2 | 2 | 19 (verificado) |
| `intereses_cesantias` | 1 | 1 | 0.12 (verificado) |
| `jornada_maxima_diaria` | 1 | 1 | ordinaria: 8; flexible_minima: 4; flexible_maxima: 9 (verificado) |
| `jornada_maxima_semanal` | 5 | 5 | 42 (verificado) |
| `piso_proteccion_social` | 1 | 1 | inexequible (verificado) |
| `prestaciones_dias_por_anio` | 1 | 1 | cesantias: 30; prima: 30; vacaciones: 15; base_dias_anio: 360 (verificado) |
| `prima_servicio_domestico` | 1 | 1 | True (verificado) |
| `prima_servicios` | 1 | 1 | dias_por_anio: 30; pago_primer_semestre: 06-30; pago_segundo_semest… (verificado) |
| `recargo_dominical_festivo` | 4 | 3 | 1.0 (verificado) |
| `recargo_nocturno` | 1 | 1 | 0.35 (verificado) |
| `recargos_168_excluyentes` | 1 | 1 | True (verificado) |
| `retencion_salarios` | 1 | 1 | tabla: …; no_constitutivos: …; renta_exenta_tasa: 0.25; renta_exent… (verificado) |
| `salario_en_especie_tope` | 1 | 1 | general: 0.5; si_devenga_minimo: 0.3 (verificado) |
| `salario_integral` | 1 | 1 | minimo_smmlv: 10; factor_prestacional_minimo: 0.3; parafiscales_dis… (verificado) |
| `salario_integral_base_aportes` | 1 | 1 | salud: 0.7; pension: 0.7; arl: 0.7 (verificado) |
| `salario_minimo` | 2 | 2 | 1750905 (verificado) |
| `salario_minimo_proporcional` | 1 | 1 | horas_efectivamente_trabajadas (verificado) |
| `tope_horas_extra` | 2 | 2 | diario: 2; semanal: 12; sectores_exceptuados: … (verificado) |
| `uvt` | 1 | 1 | 52374 (verificado) |
| `vacaciones_base_excluye` | 1 | 1 | trabajo_dominical_festivo, horas_extra (verificado) |
| `vacaciones_compensacion_proporcional` | 1 | 1 | True (verificado) |

## Documentos

[Estado del cierre](docs/estado.md) · [Verificación de reglas](docs/verificacion_reglas.md) ·
[Casos validados a mano](docs/casos_validados.md) · [Supuestos](docs/supuestos.md) ·
[Decisiones](docs/decisiones.md) · [Optimizador](docs/optimizador.md) ·
[Plantilla del cuadro](docs/plantilla_cuadro.md) · [Fotos del cuadro (OCR)](docs/ocr.md) ·
[Uso de IA](docs/uso_de_ia.md)

**Privacidad.** Los casos de prueba son construidos (no hay desprendibles reales). Use códigos en vez de
nombres en los cuadros. La página no envía datos a ningún servidor; una prueba lo comprueba.

---

<a id="english"></a>
## English

**Nómina Clara** computes Colombian payroll items (night, Sunday and holiday surcharges, overtime,
compensatory rest, the employer's total cost, a worker's fortnight pay and the end-of-contract
settlement) **explaining every peso**: which rule applied, since when it is in force, which law it comes
from and whether it was checked against the official text.

> **This is not legal advice.** It is an educational tool. Every value cites its legal source; read the
> official text or ask a labor lawyer before relying on it.

Version **1.2.0**. **63 of 67** rule versions verified against primary sources.

### Run it

```bash
pip install -e ".[dev]" && python web/servir.py
```

That command builds the browser bundles and opens the page at `http://127.0.0.1:8000`. The engine runs in
the browser (Pyodide), so data never leaves the computer. The only network download is the Pyodide runtime
from jsDelivr. Tests: `python -m pytest -q` (browser tests need `python -m playwright install chromium`
and network access; skip them with `-m "not e2e"`).

### What it does

- **Employer:** upload a shift roster (Excel/CSV, tolerant reader with row and cell errors) to get
  surcharges, legal alerts and total cost per person, each peso with its citation. An integer-programming
  optimizer (PuLP + CBC) builds the cheapest roster that covers demand and meets hours, overtime caps,
  weekly rest and compensatory rest. Every roster it returns is re-checked by the engine. A command-line
  OCR tool (Tesseract) turns a photo of a printed roster with gridlines into a CSV to review by hand, with
  doubtful cells flagged; nothing is computed straight from the photo (`docs/ocr.md`).
- **Worker:** "Was I paid correctly this fortnight?" with a few inputs. It estimates the maximum income-tax
  withholding so that a withheld amount is not reported as underpayment.
- **Settlement:** severance (cesantías), interest, service bonus, vacation pay and dismissal indemnity.
- **Special regimes:** part-time and hourly work, domestic workers, apprentices (Law 2466 of 2025) and
  integral salary.

### Design

Legal values live only in `reglas/parametros.yaml` as versioned data with a validity date and source.
Python code holds no legal constants. The web UI is static, mobile-first and asks one question per screen.
The rules table above (in Spanish) lists every rule and whether it is `verificado` (checked against the
official text) or `por_verificar` (with the reason). See `docs/` for assumptions, decisions and
hand-validated cases.

Data: test cases are synthetic. Use codes instead of real names in rosters.

---
Proyecto personal de portafolio de **Johan Esteban García Bautista** · Licencia [MIT](LICENSE)
