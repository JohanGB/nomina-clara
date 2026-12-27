# Estado del cierre v0.3 → v1.0

Lista viva. Si la sesión se corta, la siguiente retoma desde la primera casilla sin marcar.
Un commit por tarea (sin push). Última actualización: 2026-12-22.

## Tareas

- [x] **0. Base**
  - [x] `git init` (no había repositorio) con `.gitignore` (cachés, datos y los dos PROMPT, que traen datos personales)
  - [x] `pytest -q` en Windows (PowerShell, Python 3.11.9): 72 de 72 pasan; los 3 ejemplos corren con `PYTHONIOENCODING=cp1252`
  - [x] Corregir: la hora extra se pagaba solo con su recargo, sin la hora ordinaria (ver decisiones.md, C11); 74 pruebas
  - [x] Mensaje único al autor con las decisiones abiertas, cada una con propuesta, porqué y ejemplo numérico (A1–A7 en decisiones.md; enviado el 2026-11-24 y cerrado ese día, Tarea 7)
- [x] **1. Reglas `por_verificar`** → **43 de 48** verificadas (eran 39 de 48). Quedan 5, con motivo en
  `verificacion_reglas.md` (2 convenciones, 2 decisiones del autor, 1 histórica). Decreto 2616 leído: resuelve A6.
  `verificacion_reglas.md` se genera desde el YAML (`python -m nomina_clara.tabla_reglas`) y una prueba vigila que coincidan.
- [x] **2. Doméstico, aprendices y salario integral**: `domestico.py`, `aprendiz.py`, `salario_integral.py`;
  13 reglas nuevas (11 verificadas); la liquidación ya acepta salario integral; 93 pruebas (18 nuevas, 4 por propiedades).
  Ley 2466 verificada: el aprendiz en fase práctica tiene todas las prestaciones y parafiscales (Decreto 1072 compilado).
- [x] **3. Optimizador de turnos**: `optimizador.py` (PuLP + CBC), costo exacto del motor vía `turnos.valor_tramo`;
  regla nueva `descanso_semanal_minimo_horas` (verificada) y `turnos.alertas_descanso_semanal`. Verificado con el
  motor en 6 casos aleatorios; coincide con la fuerza bruta. 16 personas × 4 semanas: 4,3 s (CBC), 12 s de punta
  a punta en 7,8 GB. Detalle en `docs/optimizador.md`.
- [x] **4. Lectura de cuadros de turnos**: `lector_cuadros.py` (CSV y .xlsx, formato por filas y formato cuadro),
  plantillas en `web/plantillas/`, documentación en `docs/plantilla_cuadro.md`. Errores con fila y celda; cruces de
  medianoche, repetidos, nombres con otra escritura y solapes. 32 pruebas (1 por propiedades).
  OCR de fotos: hecho aparte en la Tarea 9 (v1.2, solo consola).
- [x] **5. Interfaz**: página estática en `web/` (Pyodide 0.29.5 en un Web Worker; primero celular; una pregunta
  por pantalla; aviso «no es asesoría» con enlace al CST). Tres flujos: empleador (cuadro → recargos, alertas, costo
  con citas), trabajador («¿me pagaron bien?») y liquidación. `web_api.py`, `web/construir.py` (holidays recortado
  a Colombia: 190 KB). Regla nueva `aportes_trabajador` (verificada). 8 pruebas Playwright (Chromium, 390×844) que
  comparan cada cifra con el motor y revisan que ningún dato salga del equipo. Primera carga unos 6 MB (D-W1).
- [x] **6. Cierre**:
  - `docs/casos_validados.md`: 10 casos construidos (rotativo, por horas, doméstico interno y externo, aprendiz
    lectivo y práctico, integral, liquidación integral y ordinaria, quincena); **10 de 10** coinciden con el motor
    (`tests/test_casos_validados.py`). La comparación encontró tres deslices en el cálculo a mano, ninguno en el motor.
  - README bilingüe (español primero), arquitectura en Mermaid, un comando (`pip install -e ".[dev]" && python
    web/servir.py`) y la tabla de reglas con su estado.
  - `.github/workflows/pruebas.yml`: Ubuntu con navegador (Playwright), Ubuntu 3.13 y Windows sin navegador.
  - Revisión de datos sensibles (2026-11-24) sobre `git ls-files` (48 archivos) y el historial: sin correos, sin
    nombres de personas, sin números tipo cédula, sin PDF, `.env` ni archivos de cuentas; salarios solo construidos
    (múltiplos del SMMLV o cifras redondas); metadatos del .xlsx sin autor. `PROMPT_MAESTRO.md` y
    `PROMPT_CIERRE_NOMINA.md` siguen fuera de git. Los commits llevan el nombre del autor y su correo noreply de
    GitHub (decisión del autor al publicar).
  - 159 pruebas en PowerShell (Windows 11), 80 s. Etiqueta `v1.0.0`. **Sin push.**

- [x] **7. Consulta a Gemini y decisiones del autor** (2026-11-24, tarde): diez puntos contrastados en la
  fuente oficial (detalle en `consulta_gemini.md`). Gemini se equivocó en tres (compensatorio por festivos,
  aportes del hogar, transición del 75 %). **59 de 63** verificadas (eran 56). Decisiones A1 (menor límite) y
  A2 (nocturno desde el **26-dic-2025**) tomadas por el autor; A3 a A5, resueltas por el texto. Ya no quedan
  decisiones abiertas. Sigue por verificar: el divisor de 210 h, los días comerciales, SENA e ICBF del
  hogar y el 75 % de 2002. **Sin push.**

- [x] **8. Casos no modelados y v1.1** (2026-11-24): sondeo de cinco casos de D8 con pruebas `xfail`
  (`no_modelado.md`). Modelados dos: **retención en la fuente** en la vista del trabajador (`retencion.py`,
  veredicto «revisar»; la vista decía «faltarían 595.000» a quien solo tenía retención) y **día de descanso
  pactado** (`dia_descanso` en motor, compensatorio, cuadro y página del empleador). 3 reglas nuevas
  (4 versiones, verificadas): **63 de 67**. Corregido de paso: el lector procesaba los datos de cada
  persona una vez por columna opcional (avisos repetidos). Siguen sin modelar: 36 h sucesivas, 100 %
  dominical voluntario y cotización del art. 34.
- [x] **9. OCR de fotos de cuadros (v1.2)** (2026-11-25): `ocr_cuadros.py` lee la foto de un cuadro
  impreso **con bordes** (OpenCV + Tesseract 5.4) y deja un CSV para revisar a mano, con la lista de
  celdas dudosas; nada se calcula directo de la foto (D-T5). Se midió con cuadros sintéticos
  (`ocr_sintetico.py`), 50 fotos por nivel, en semillas que no se usaron para ajustar el método. La
  primera medición (5000–5049) encontró 11 turnos mal leídos sin marcar en `foto_dificil`. 5 eran
  celdas `22:00-06:00` leídas como vacías: se corrigió el filtro de restos de línea y se añadió una
  prueba. Los otros 6 eran un 5 leído como 6, con las dos lecturas de acuerdo: no se corrigió. En la
  medición final (7000–7049, semillas nuevas) hubo **0** turnos y **0** fechas mal sin marcar en
  `escaneo` y en `foto`, y **3 de 2811** turnos en `foto_dificil` (0,1 %, un 5 leído como 6 u 8).
  Las 150 cuadrículas salieron bien. Son fotos sintéticas: una cota superior. **No se midió** la letra
  a mano, las fotos reales ni las tablas sin bordes (estas últimas no se leen). **No está en la página
  web.** Detalle en `ocr.md`. 195 pruebas sin navegador + 3 xfail; 204 + 3 xfail con navegador.
  Etiqueta `v1.2.0`. **Sin push.**

- [x] **10. Publicación en GitHub** (2026-12-19): se unió este historial con el de la v0.3 publicada, sin
  reescribir ninguno de los dos. Se conservan la licencia MIT, las insignias y el enlace al portafolio. Los
  «sin push» de arriba describen el estado de cada tarea en su fecha.

- [x] **11. Cambio de año** (2026-12-22): el 1 de enero el motor habría seguido con el salario mínimo, el
  auxilio y la UVT de 2026, citados como «verificados» y sin decir nada. Ahora avisa en los tres flujos (y en
  doméstico) cuando faltan los valores del año, y no estima la retención con una UVT de otro año.
  5 pruebas nuevas (`test_valores_anuales.py`).

- [x] **12. Salario mínimo y auxilio de 2027** (2026-12-26): $1.927.746 y $294.254, Decretos 1985 y 1986 de 2026.
  **65 de 69** versiones verificadas.

## Pendiente con fecha

- **UVT de 2027:** al 26-dic-2026 la DIAN solo tiene el proyecto de resolución ($55.673). Se carga al salir la
  definitiva, en `uvt` de `parametros.yaml`; mientras tanto el motor no estima la retención de 2027 y lo dice.
- **Decretos 1985 y 1986 de 2026:** releerlos en un normograma y anotar el número del Diario Oficial.
- **1-jul-2027:** el recargo dominical pasa a 100 %; ya está en las reglas.
- Las 4 reglas `por_verificar` no se cierran buscando más: dos son convenciones sin norma, una es
  histórica (anterior a julio de 2025) y en la cuarta los textos leídos no resuelven la duda.

## Hallazgos de la sesión del 2026-11-16 (no documentada hasta hoy)

Esa sesión verificó en el YAML varias reglas con el navegador (Senado, normograma de Colpensiones,
SISJUR) y marcó cuatro fechas como `revision: discrepante`, pero no actualizó
`verificacion_reglas.md` ni creó este archivo. Se recoge aquí:

| Regla | YAML | Fuente dice |
|---|---|---|
| `inicio_nocturno` (21 h) | 2017-07-13 | 2017-07-18 (Ley 1846, D. O. 50.298) |
| `recargo_dominical_festivo` (75 %) | 2003-01-01 | 2002-12-27; contratos anteriores: 2003-04-01 |
| `tope_horas_extra` (texto original) | 1990-12-28 | 1991-01-01 (Ley 50, D. O. 39.618) |
| `festivo_virgen_chiquinquira` | 2026-01-01 | 2026-06-02 (Ley 2578, D. O. 53.510) |

## Decisiones del autor

Ver la sección «Decisiones del autor (2026-11-24)» de [decisiones.md](decisiones.md): todas cerradas.
