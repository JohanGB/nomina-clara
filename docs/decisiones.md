# Registro de decisiones

Cada decisión dice qué se hizo, por qué y qué tiene que decidir el autor (si aplica).

## Correcciones de errores (con prueba que las fija)

| # | Error en v0.1 | Corrección | Prueba |
|---|---|---|---|
| C1 | Provisiones con tasas redondeadas: cesantías y prima 0,0833, vacaciones 0,0417. Con base de 2.000.000, la cesantía quedaba en 166.600 en lugar de 166.666,67 (66,67 pesos menos al mes por trabajador) | Días por año / 360 (30, 30 y 15), tomados de los arts. 249, 306 y 186 CST | `test_costo_tiempo_completo_resuelto_a_mano`, `test_provisiones_exactas_no_redondeadas` |
| C2 | La base de vacaciones excluía **todos** los recargos | El art. 192 CST excluye solo el trabajo en días de descanso obligatorio y las horas extra; el recargo nocturno ordinario entra. Nuevo parámetro `recargo_nocturno_ordinario` y `recargos_por_componente()` | `test_vacaciones_incluyen_recargo_nocturno_ordinario_y_excluyen_extras` |
| C3 | `jornada_semanal_pactada=0` se convertía en silencio en la jornada máxima legal (`0 or ...`) | Error explícito (`ValueError`); `None` sigue significando "usar la máxima legal" | `test_jornada_pactada_cero_es_error_y_no_cae_a_la_legal` |
| C4 | Turnos solapados contaban dos veces los mismos minutos | `validar_turnos()` rechaza los solapes; los turnos contiguos son válidos | `test_turnos_solapados_se_rechazan_y_contiguos_se_aceptan` |
| C5 | En una semana con cambio de jornada (15-jul), las alertas usaban el límite del lunes y la liquidación el de cada minuto: eran incoherentes | Ambas usan `limite_semanal_legal()` (ver D2) | `test_semana_que_cruza_cambio_de_jornada_usa_el_menor_limite` |
| C6 | No había alerta del tope de **2 h extra diarias** ni excepción de los sectores de seguridad y salud (Ley 2466, art. 13) | Alerta diaria y parámetro `sector_exceptuado`. El vigilante del ejemplo pertenece al sector de seguridad y ya no recibe una alerta de tope que no le aplica | `test_alerta_tope_diario_y_excepcion_sector_seguridad` |
| C7 | El IBC no tenía tope | Tope de 25 SMMLV (regla `ibc_maximo_smmlv`, por verificar) | `test_ibc_tope_25_smmlv` |
| C8 | Las alertas asignaban todo un turno que cruza medianoche al día y la semana en que empieza (un turno de domingo 23:00 a lunes 07:00 sumaba 8 h a la semana anterior) | Se reparten por día calendario real | `test_alerta_reparte_turno_que_cruza_a_la_semana_siguiente` |
| C9 | El ejemplo no corría sin instalar el paquete, y el símbolo "⚠" falla en una consola cp1252 de Windows | `sys.path` con `pathlib` y `sys.stdout.reconfigure(encoding="utf-8")` | se ejecutó con `PYTHONIOENCODING=cp1252` |
| C10 | Fuentes vagas ("Decreto dic-2025") | Se identificaron los números de decreto (1469 y 1470 de 2025, 0159 de 2026). Siguen `por_verificar` porque no se leyó su texto | — |
| C11 | **La hora extra se pagaba solo con su recargo** (25 % o 75 %), como si la hora ya estuviera en el salario. El salario mensual remunera solo la jornada ordinaria (CST art. 159), así que la hora extra se paga completa: 125 % diurna, 175 % nocturna (más el dominical si aplica). En la semana del vigilante del ejemplo faltaban 12 h × 8.337,64 = 100.052 pesos | Regla `hora_extra_incluye_trabajo_ordinario` (1,0) y `Linea.hora_base` | `test_hora_extra_paga_hora_ordinaria_mas_recargo`, `test_propiedad_cada_minuto_extra_vale_al_menos_un_minuto_ordinario` |

Ningún valor legal **verificado** resultó distinto del que tenía v0.1: 19 h desde el 25-dic-2025,
80/90/100 % cada 1 de julio, 35/25/75 %, 2 h/12 h y SMMLV 2025 coinciden con el texto oficial.
(El 2026-11-24 el autor movió el inicio de las 19 h al 26-dic-2025: decisión A2.)

## Decisiones de diseño

- **D1. Estados.** Solo hay dos estados: `verificado` y `por_verificar`. `verificado` exige `url` y
  `consultado` (el cargador lo valida). Cuando el valor se verificó pero la fecha de inicio de la
  serie es convencional (p. ej. 1990-01-01 para el 35 % nocturno), la `nota` lo dice. La Ley 2101
  queda `por_verificar` porque lo que falta es justamente la fecha.
- **D2. Semana con cambio de jornada máxima** (lunes 13 a domingo 19 de jul-2026, 44 → 42 h): se
  usa el **menor** límite vigente en algún día de la semana, que es lo más favorable al trabajador.
  **Confirmado por el autor el 2026-11-24 (A1).** Alternativas descartadas: el límite del lunes (44)
  o un límite proporcional por días. No se halló norma ni concepto que lo resuelva.
  Ejemplo: con 55,5 h esa semana, la regla elegida da 13,5 h extra; con la del lunes, 11,5 h.
- **D3. Recargos.** Los del art. 168 se excluyen entre sí (verificado: la extra nocturna paga 75 %,
  no 35 % + 75 %). El dominical/festivo se **suma** (S3, por verificar).
- **D4. Descanso compensatorio.** Se cuenta un día de descanso obligatorio "trabajado" con al menos
  1 minuto de trabajo (S9). Los festivos cuentan para la habitualidad (verificado) y, por defecto,
  también generan compensatorio (S10, regla `compensatorio_incluye_festivos`, verificada con la
  Corte Suprema, SL3567-2019). El valor de un
  compensatorio es un día de salario (salario / 30, S11). Si el cuadro no lo otorga, se reporta un
  pasivo igual a ese valor (S12). Si no se pasa la lista de compensatorios, se *infiere* que el
  primer día laborable libre de la semana siguiente lo es (S15). Esta inferencia es generosa para
  quien trabaja a tiempo parcial y ya tiene días libres: para auditar, use `descansos_otorgados`.
- **D5. Tiempo parcial.** El salario mínimo es proporcional a las horas pactadas (art. 147). El
  valor hora usa la jornada pactada: salario / (horas × 5). El auxilio de transporte es
  proporcional a los días laborados (S16; verificado: Decreto 1258 de 1959, art. 5). La cotización es por semanas
  solo si se cumplen **las dos** condiciones: menos de 30 días laborados **y** salario menor a
  1 SMMLV. Si no, se cotiza el mes completo con IBC mínimo de 1 SMMLV (S13). La base de la ARL por
  semanas es 1 SMMLV (S12b), según el texto de la guía de la UGPP, cuyo ejemplo se contradice.
- **D6. Salto del auxilio.** Al pasar de 2 SMMLV se pierden el auxilio y su efecto en las
  prestaciones, así que el costo total **baja** aunque el salario suba un peso. No es un error del
  motor: la prueba `test_salto_del_auxilio_existe` lo documenta.
- **D7. Festivos.** Vienen de la librería `holidays` (≥ 0.108), que ya incluye la Virgen de
  Chiquinquirá desde 2026, trasladada a lunes. Si la Corte la tumba, basta con poner
  `valor: false` en `festivo_virgen_chiquinquira`, sin tocar el código.
- **D8. No modelado (se documenta):** el empleador que se acoge al 100 % dominical antes de 2027;
  la jornada de 36 h en turnos sucesivos (excepción en los arts. 168, 180 y 181); la cotización a tiempo parcial de
  microempresas y hogares (Ley 2466, art. 34, «Medidas de formalización y aportes a la Seguridad
  Social en Microempresas y hogares», releído el 2026-11-24; para el servicio doméstico, art. 33,
  par. 1, con remisión a la Ley 2381 de 2024; no se halló decreto que lo reglamente); el Piso de Protección
  Social (inexequible desde el 20-jun-2023, C-276 de 2021); el redondeo del IBC al peso o al
  múltiplo que exija la planilla PILA.
  Qué calcula hoy el motor en cinco de estos casos, frente a lo que pide la ley: [no_modelado.md](no_modelado.md)
  (sondeo del 2026-11-24, con pruebas `xfail` en `tests/test_no_modelado.py`).
- **D9. Rendimiento.** `regla()` usa caché; un mes de turnos de un trabajador se liquida en
  milisegundos. La suite completa (v1.0, con el optimizador) corre en unos 25 s en el portátil de
  referencia (8 GB, i3-1115G4); el grueso es el optimizador, que se verifica minuto a minuto con el motor.

## v0.3 · Liquidación del contrato (11-nov-2026)

- **D-L1. Alcance.** Contrato ordinario (indefinido, fijo, obra o labor) y siete motivos de terminación.
  Lo que la ley prevé pero el motor no calcula falla con `FueraDeAlcance` y un mensaje claro, en vez de
  dar un número equivocado: régimen transitorio del art. 64 (10 años al 1-ene-1991). El salario integral
  se liquida desde v1.0 (sin cesantías, intereses ni prima; vacaciones e indemnización sobre el salario
  integral completo).
- **D-L2. Base de cesantías (art. 253).** Si hay historial y los 3 últimos meses son iguales, se usa ese
  valor; si varió, el promedio de 12 meses. Si al historial le faltan meses, se promedia lo que hay y se
  emite una alerta (no se rellena nada).
- **D-L3. Terminación por incumplimiento del empleador.** Se calcula la misma indemnización del art. 64,
  con alerta de que procede solo si se prueba (art. 47, parágrafo, Ley 2466 de 2025).
- **D-L4. Vacaciones anticipadas.** Si se disfrutaron más días de los causados, no se descuentan: el
  art. 149 del CST exige autorización escrita para cualquier descuento. Se alerta.
- **D-L5. Moratoria (art. 65).** Se calcula aparte, por días de retardo. Desde el mes 25 corren intereses
  a una tasa que cambia cada mes: no se calculan y se avisa.
- **D-L6. Verificación sin el Gestor Normativo para dos leyes.** La Ley 1 de 1963 y la Ley 995 de 2005 se
  leyeron en el normograma de Colpensiones (entidad pública) y quedan `verificado` con esa URL. El
  2026-11-24 la Ley 995 se releyó en Función Pública (coincide; pasa a esa URL). La Ley 1 de 1963 no tiene
  ficha propia en Función Pública y se queda con Colpensiones.

## v1.0 · Regímenes especiales y optimizador (24-nov-2026)

- **D-R1. Un módulo por régimen, mismos bloques.** `salario_integral.py`, `aprendiz.py` y `domestico.py`
  arman sus rubros con `rubros_aportes`, `rubros_parafiscales_icbf_sena` y `rubros_provisiones` de
  `costo_empleador.py`; solo cambian bases y exclusiones, y esas diferencias son reglas del YAML.
- **D-R2. Doméstico interno: extra solo por día.** Excluido de la jornada máxima (CST art. 162) pero con
  10 h diarias como límite (C-372 de 1998): `liquidar_turnos(tope_diario_horas=10, limite_semanal=False)`.
- **D-O1. Optimizador con el costo exacto del motor.** El motor marca como extra los últimos minutos de
  la semana que pasan del límite; el costo se descompone en valor ordinario por hora más la prima de
  la «cola extra», ambas calculadas con `turnos.valor_tramo` (que llama al motor). No hay tarifas
  copiadas en el modelo; el costo del modelo y el del motor coinciden al centavo en todas las pruebas.
- **D-O2. PuLP + CBC, no OR-Tools.** PuLP ya estaba instalado y trae CBC; OR-Tools no y pesa más. Con
  los tamaños de una tienda o un turno de vigilancia (hasta 16 personas, 4 semanas) CBC resuelve en
  segundos.
- **D-O3. Descanso semanal conservador.** El modelo exige un día calendario libre por semana (siempre da
  24 h continuas o más). La ley pide 24 h continuas, que también se pueden lograr a caballo entre dos
  días (salir el martes a las 14:00 y entrar el miércoles a las 14:00). El cuadro nunca viola la regla,
  pero en casos así puede costar algo más que el óptimo legal estricto. El verificador usa la regla exacta.
- **D-O4. Compensatorio dentro del horizonte.** Por cada domingo o festivo trabajado, un día laborable
  libre en la semana siguiente; los de la última semana vencen fuera del cuadro y no se exigen (el
  motor los reporta como «no verificables»). El modelo trata todo trabajo dominical como si diera
  compensatorio (habitual, u ocasional con compensatorio elegido): es lo más exigente.
- **D-O5. Objetivo: lo que se paga además del salario.** Recargos y horas extra. Los salarios son fijos;
  los aportes y prestaciones sobre los recargos crecen con ellos y no cambian el orden de los cuadros.

- **D-W1. Pyodide sí, con paquete recortado.** Medido el 2026-11-24 (transferencia comprimida): núcleo
  de Pyodide 0.29.5 unos 5,3 MB (wasm 2,7 + biblioteca estándar 2,4 + js 0,2), pyyaml, dateutil y six
  unos 0,4 MB, motor 65 KB y `holidays` recortado a Colombia 190 KB (la librería completa pesa 1,7 MB);
  openpyxl 250 KB solo si se sube un .xlsx. Primera visita: unos 6 MB, que el navegador guarda en caché.
  En Chromium sin caché el motor queda listo en 6 a 12 s. Se juzgó aceptable porque la descarga empieza
  al abrir la página y corre mientras la persona responde la primera pregunta. Alternativa descartada:
  reescribir el motor en JavaScript, porque duplicaría las reglas, que es justo lo que el proyecto
  prohíbe.
- **D-W2. El motor corre en un Web Worker.** La interfaz no se congela mientras carga Pyodide. La página
  tiene una CSP estricta (`script-src 'self'`, `connect-src 'self'`): el documento no puede enviar datos
  a ningún sitio. El worker solo descarga código de jsDelivr. Una prueba de extremo a extremo comprueba
  que todas las peticiones son GET a la propia página o a jsDelivr.
- **D-W3. Textos con formato colombiano.** `web_api` convierte 1,750,905.50 en 1.750.905,50 en todo
  texto dirigido a la persona, sin tocar las URL ni los valores numéricos.
- **D-W4. Vista del trabajador con pocos datos.** Salario, quincena, horas por categoría y lo recibido.
  Cada categoría se valora con el motor en una hora representativa de la quincena (día hábil o domingo,
  a las 10:00 o a las 23:00). Descuentos: salud, pensión y fondo de solidaridad (regla
  `aportes_trabajador`, verificada). No se calculan retención en la fuente ni libranzas, y se avisa.

## v1.1 · Retención en la fuente y día de descanso pactado (24-nov-2026)

- **D-T1. Retención: se estima el tope, no la cifra.** Procedimiento 1 (ET arts. 383, 388 y 206 num. 10,
  leídos en el Senado): pago laboral − aportes obligatorios − renta exenta del 25 % (tope de 790 UVT al
  año), y tabla del art. 383. No se restan las deducciones personales (dependientes, vivienda, medicina
  prepagada, aportes voluntarios), que el motor no conoce y que solo bajan la retención. Por eso el
  resultado es el **máximo** que se le puede retener a quien no las reporta.
- **D-T2. Veredicto «revisar».** La empresa puede retener todo el mes en una quincena o repartirlo, así
  que en una quincena la retención va de 0 al tope del mes. Si lo pagado está por debajo del neto sin
  retención pero la diferencia cabe en el tope, la vista dice «revisar» (busque la retención en el
  desprendible) en vez de «falta». Si la diferencia pasa del tope, dice «falta» y cuánto faltaría aun con
  la retención más alta. El neto esperado sigue sin restar la retención. Costo: una diferencia que cabe
  en el tope no se señala como faltante aunque lo sea; se prefirió no acusar en falso.
- **D-T3. Mes para la retención.** Se toma el salario mensual más los recargos de la quincena (los de la
  otra quincena no se conocen) y los aportes en la misma proporción. Antes de 2026 no hay UVT verificada:
  no se estima y se avisa.
- **D-T4. Día de descanso pactado** (`dia_descanso`, 0 = lunes … 6 = domingo). Reemplaza al domingo en
  recargos (`liquidar_turnos`), habitualidad y compensatorio (`descanso_compensatorio`) y en el cuadro
  (columna `dia_descanso`). Los festivos siguen siendo descanso obligatorio. La regla
  `dia_descanso_pactado` limita los días: sábado o domingo desde la Ley 789 de 2002, cualquiera desde la
  Ley 2466 de 2025. El optimizador sigue suponiendo el domingo (no modelado allí).

## v1.2 · Fotos de cuadros de turnos (25-nov-2026)

- **D-T5. OCR como borrador, no como entrada** (`ocr_cuadros.py`, `docs/ocr.md`). La foto produce un CSV
  para revisar y la lista de celdas dudosas; nada se calcula directo desde la foto. Se optimiza el
  **error silencioso** (celda mal leída y no marcada), no la tasa de aciertos: se prefiere marcar de más.
  Por eso hay doble lectura de los turnos, cotejo de las fechas con la secuencia de días y conteo de
  trazos. Tesseract se llama como programa (sin `pytesseract`) y las pruebas de imagen se saltan si no
  está. No va en la página: tesseract.js pesa unos 10 MB más y la medición no cubre letra a mano.

## Decisiones del autor (2026-11-24)

Planteadas y cerradas el 2026-11-24: A1 y A2 las decidió el autor; A3 y A4 las resolvió el texto
leído tras la consulta a Gemini ([consulta_gemini.md](consulta_gemini.md)); A5 y A6, el Decreto 2616 de
2013. Ya no hay decisiones abiertas. Montos de
noviembre de 2026: SMMLV 1.750.905, jornada 42 h, valor hora 8.337,64.

| # | Decisión | Propuesta | Por qué | Ejemplo: cómo cambia el resultado |
|---|---|---|---|---|
| A1 (D2, S17) · **decidida: menor límite** | Semana que cruza el cambio de jornada (13 al 19-jul-2026: 44 → 42 h) | **Menor límite** (42 h), como hoy | Favorabilidad (CST art. 21): ante dos lecturas, la más favorable al trabajador. Solo afecta una semana | 55,5 h esa semana: 13,5 h extra (menor) vs 11,5 h (lunes) vs 12,93 h (proporcional). Son 2 h que pasan de ordinarias a extra: **+20.844** frente a «lunes»; +5.955 frente a «proporcional» |
| A2 (S18) · **decidida: 26-dic-2025** | Inicio nocturno a las 7 p. m.: ¿25 o 26-dic-2025? | **25-dic-2025**, como hoy | «Seis meses después de la sanción» (25-jun) contados de fecha a fecha (Ley 4 de 1913, art. 59) dan el 25-dic; es además lo más favorable | Turno del 25-dic-2025 de 7 a 9 p. m.: 2 h × 6.470,45 × 35 % = **4.529** de recargo con la propuesta; 0 si rige el 26 |
| A3 (S10) · **resuelta: sí** | ¿Los festivos generan compensatorio en el trabajo habitual? | **Sí**, como hoy | Los arts. 180–181 están en el capítulo «Remuneración del trabajo en días de descanso obligatorio», que cubre domingos y festivos; el texto no los distingue. Hay quien lee el art. 183 («descanso semanal») como solo domingos: por eso es decisión | Nov-2026 trabajando 5 domingos y 2 festivos (2 y 16): 7 compensatorios = 408.544,50 con la propuesta; 5 = 291.817,50 sin ella (**116.727** de diferencia) |
| A4 (S16) · **resuelta: proporcional** | Auxilio de transporte a tiempo parcial | **Proporcional a los días laborados**, como hoy | El auxilio paga el desplazamiento; los decretos no lo dividen, pero no hay desplazamiento los días que no se trabaja. Es la práctica general | 18 h/sem, 13 días en el mes: auxilio 107.941 (propuesta) vs 249.095 (completo). Con el efecto en cesantías, intereses y prima, el costo baja **≈ 166.000** al mes |
| A5 (S13) · **resuelta: sí** | Tiempo parcial que trabaja los 30 días (o gana ≥ 1 SMMLV): ¿IBC mínimo de 1 SMMLV? | **Sí**, como hoy | Ley 100, art. 18: el IBC no puede ser inferior a 1 SMMLV; la cotización por semanas exige trabajar **menos** de 30 días. La Ley 2466, art. 34, abre otra vía para micro y hogares, aún sin reglamentar | 21 h/sem todos los días, salario 875.453: pensión 210.109 + caja 70.036 + ARL 9.140 (propuesta) vs la mitad sobre el salario real: **+144.643** al mes |
| A6 (S12b) · **resuelta** | Base de la ARL en la cotización por semanas | **1 SMMLV**, como hoy. Resuelta en la Tarea 1: el Decreto 2616 de 2013, art. 5, dice «Para el Sistema de Riesgos Laborales, el ingreso base de cotización será el salario mínimo legal mensual vigente» | Es lo que dice el texto de la guía de la UGPP; su ejemplo usa el IBC por días y se contradice. Se intenta leer el Decreto 2616 en la Tarea 1 | 13 días (2 semanas), riesgo I: 9.139,72 (propuesta) vs 4.569,86 sobre 2 semanas: **4.570** al mes |
| A7 | Cuatro fechas que la sesión del 16-nov marcó como `discrepante` (`docs/estado.md`) | **Adoptar la fecha de la fuente** (aplicado en la Tarea 1) | Son fechas leídas en el texto oficial; las del YAML eran convencionales | **Ningún efecto** en cálculos de 2025 en adelante. El 75 % dominical tiene dos fechas (27-dic-2002 para contratos nuevos, 1-abr-2003 para los anteriores): se usa la primera y queda `por_verificar` porque depende del contrato |

### Cómo se cerraron (2026-11-24)

- **A1.** El autor confirma el menor límite. Gemini no halló norma ni concepto (punto 7).
- **A2.** El autor elige el **26-dic-2025**. La Ley 4 de 1913 (leída en Función Pública) dice que los
  plazos terminan «a la medianoche del último día del plazo» (art. 59) y que los derechos que esperan un
  plazo nacen «a la medianoche del día en que termine» (art. 60): seis meses desde el 25-jun vencen al
  terminar el 25-dic y la regla rige el 26. Cambia el YAML (`inicio_nocturno` desde 2025-12-26). Efecto:
  el turno del 25-dic-2025 de 7 a 9 p. m. ya no lleva recargo nocturno (4.529 pesos menos).
- **A3.** Corte Suprema, SL3567-2019 (ficha de relatoría): los compensatorios «proceden cuando se labora
  un día de descanso obligatorio, esto es, un domingo o un festivo». Gemini la citó al revés. Sin cambio
  en el motor.
- **A4.** Decreto 1258 de 1959, art. 5: el auxilio «se pagará únicamente en los días en que el
  trabajador preste sus servicios». Sin cambio en el motor.
- **A5.** Ley 100, art. 18 (IBC no inferior a 1 SMMLV), y Decreto 2616 de 2013 (cotización por semanas
  solo con menos de 30 días y salario menor a 1 SMMLV), ya leído en la Tarea 1. Sin cambio en el motor.
