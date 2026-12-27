# Verificación de reglas contra el texto oficial

Última revisión: **2026-11-24**. La tabla de abajo se genera desde `reglas/parametros.yaml` con
`python -m nomina_clara.tabla_reglas` (no se edita a mano).

## Método

Una regla queda `verificado` solo si su **valor** y su **vigencia** se leyeron en el texto oficial y
coinciden; el YAML guarda la URL, la fecha de consulta y una cita textual corta (o se indica
«paráfrasis»). Lecturas en cuatro tandas:

| Fecha | Herramienta | Fuentes |
|---|---|---|
| 2026-11-11 | lector web automático | Función Pública (`norma_pdf.php`), Corte Constitucional, UGPP, DIAN, Rama Judicial |
| 2026-11-16 | navegador (Playwright) | Secretaría del Senado, normograma de Colpensiones, SISJUR, Ministerio del Trabajo |
| 2026-11-24 | navegador (Playwright) y descarga de PDF con extracción de texto | Función Pública (Ley 50 de 1990, CST, Decreto 2616 de 2013, Ley 2466 de 2025, Decreto 1072 de 2015 compilado), UGPP (guía de salario integral), Corte Constitucional (C-372 de 1998), Senado (Ley 1122 de 2007), Senado (Leyes 1846 de 2017 y 2578 de 2026), Rama Judicial (Decretos 1469 y 1470 de 2025 en copia del Diario Oficial, auto del Consejo de Estado de 12-feb-2026) |
| 2026-11-24 (tarde) | lector web y navegador, a partir de la consulta a Gemini (`consulta_gemini.md`) | Función Pública (Leyes 2101 de 2021, 21 de 1982, 89 de 1988, 995 de 2005 y 4 de 1913; Decreto 721 de 2013; Conceptos 066621 de 2023, 005941 de 2024, 005171 y 033171 de 2026), Corte Suprema (ficha de la SL3567-2019), Senado (Ley 789 de 2002), Secretaría de la Corte Constitucional (expedientes D0017691 y D0017692) |

**Fuentes de la lista principal** (Función Pública, Senado, Corte Constitucional, Ministerio del
Trabajo, UGPP) y, cuando no abrieron, **otras fuentes públicas oficiales**: el Sistema de Información
Normativa de la Rama Judicial (SIDN), el normograma de Colpensiones y SISJUR (Alcaldía de Bogotá). La
columna «Norma» y la URL de cada fila dicen cuál se usó. Las reglas leídas solo en Colpensiones son
`auxilio_transporte` 2025, `auxilio_transporte_en_base_prestaciones` (Ley 1 de 1963),
y parte de `aportes_empleador`. La Ley 995 de 2005 (`vacaciones_compensacion_proporcional`) se releyó
en Función Pública el 2026-11-24 y coincide; la Ley 1 de 1963 no tiene ficha propia allí.

## Resultado

**65 de 69 versiones de reglas verificadas** (eran 20 de 41 en v0.2, 39 de 48 al empezar el cierre,
56 de 63 en v1.0.0, 59 de 63 tras la consulta a Gemini y 63 de 67 en v1.1). De
las 63 de entonces, 13 son de la Tarea 2 (salario integral, aprendices, servicio doméstico y dotación; 11 verificadas) y
1 de la Tarea 3 (descanso semanal de 24 h) y 1 de la Tarea 5 (descuentos al trabajador, Ley 100 arts. 20 y 27), ambas verificadas.
En esta revisión pasaron a `verificado`: el inicio nocturno de 2017 y el tope original de horas extra
(con la fecha corregida), el festivo de la Virgen de Chiquinquirá (fecha corregida; la demanda sigue en
estudio) y la regla nueva de la hora extra completa (C11). Se reforzaron con el texto del Diario Oficial
el salario mínimo y el auxilio de 2026, y la cotización por semanas pasó de la guía de la UGPP al texto
del Decreto 2616 de 2013, que resuelve la duda de la base de la ARL (1 SMMLV, art. 5).

**Consulta a Gemini (2026-11-24, tarde).** Gemini buscó fuentes para diez puntos; cada cita que sirvió
para cambiar un estado se releyó en la fuente oficial (detalle punto por punto en
[consulta_gemini.md](consulta_gemini.md)). Pasaron a `verificado`:

- `compensatorio_incluye_festivos` (sí): la ficha de la Corte Suprema (SL3567-2019) dice que el
  compensatorio procede por «un domingo o un festivo». Gemini la presentó como contraria; no lo es.
- `auxilio_transporte_tiempo_parcial` (proporcional a los días): Decreto 1258 de 1959, art. 5, «se
  pagará únicamente en los días en que el trabajador preste sus servicios», transcrito por Función Pública.
- `domestico_auxilio_interno` (sin auxilio): Corte Suprema, 30-jun-1989, «cuando reside en el mismo
  sitio de trabajo», transcrita por Función Pública.

Y cambió una fecha por decisión del autor: el inicio nocturno a las 7 p. m. rige desde el
**26-dic-2025** (Ley 4 de 1913, arts. 59 y 60; antes, 25-dic).

**v1.1 (2026-11-24).** Cuatro versiones nuevas, todas verificadas: `uvt` 2026 (Resolución DIAN 000238 de
2025, compilación de la DIAN en la CREG), `retencion_salarios` (ET arts. 383, 388, 206 num. 10, 55 y 56 en
el Senado; la tabla del art. 383 es una imagen y se leyó como tal) y `dia_descanso_pactado` (Ley 789 de
2002, art. 26, par. 1, y CST art. 179, par. 3). Total: **63 de 67**.

**Valores de 2027 (2026-12-26).** Entraron `salario_minimo` ($1.927.746, Decreto 1985 de 2026) y
`auxilio_transporte` ($294.254, Decreto 1986 de 2026). Los PDF de Presidencia son escaneados y el lector no los
abrió: el texto se leyó por medio de un buscador. En el auxilio, el extracto del artículo 1 se corta antes de la
cifra, que se tomó de los considerandos. Al publicarse en un normograma conviene releerlos y anotar el Diario
Oficial. La UVT de 2027 sigue sin resolución definitiva. Total: **65 de 69**.

La **fecha de publicación de la Ley 2101 de 2021** quedó verificada el 2026-11-16 en el Senado: Diario
Oficial 51.736 de 15-jul-2021, y la ley «empezará a regir a partir de la fecha de su publicación»
(art. 8). Por eso los escalones de la jornada caen cada 15 de julio.

## Lo que sigue `por_verificar` (4) y por qué

| Regla | Motivo | Qué haría falta |
|---|---|---|
| `factor_divisor_hora_mensual` (× 5 → 210 h) | Ninguna norma fija el divisor; es una convención de liquidación (S1). La Ley 2101, art. 4, solo impide que baje el valor de la hora; el Concepto 16177 de 2023 que se cita para el divisor solo aparece en fuentes secundarias | El texto oficial de ese concepto u otro del Ministerio |
| `convencion_dias_comerciales` (meses de 30, años de 360) | Convención; la ley dice «proporcionalmente» sin fijar cómo contar (S20) | — (seguirá siendo convención) |
| `domestico_aportes_hogar` (caja sí; SENA e ICBF no) | La caja está leída (Decreto 721 de 2013, art. 2). Ningún texto leído excluye al hogar del SENA ni del ICBF, y la Ley 21 de 1982, art. 7, num. 4, leída a la letra, podría incluirlo | Concepto del SENA, del ICBF o de la UGPP, o la norma de la planilla PILA para servicio doméstico |
| `recargo_dominical_festivo` 75 % (2002) | La vigencia depende de la fecha del contrato (Ley 789, art. 26, par. 1, releído: el aplazamiento al 1-abr-2003 es solo para contratos anteriores) y el motor no la distingue | Solo afecta fechas anteriores al 1-jul-2025: no se modelará |

## Para que el autor lo revise a mano

1. **Decreto 0159 de 2026** (salario mínimo transitorio) y **auto del Consejo de Estado de 9-jul-2026**
   que levantó la suspensión del Decreto 1469 (exp. 11001-03-25-000-2026-00004-00): la Cancillería
   responde 403 al lector automático y el auto no se abrió. El valor de 2026 no cambia.
2. **Demandas contra la Ley 2578 de 2026**: D0017691 con rechazo y súplica en trámite (ponencia
   aprobada el 14-oct-2026); D0017692 sin sentencia. Volver a mirar los expedientes; si la Corte
   declara inexequible el art. 6, poner `valor: false` en `festivo_virgen_chiquinquira`.
3. **SENA e ICBF en el servicio doméstico** (fila de arriba).

## Tabla por regla

**65 de 69** versiones de reglas verificadas contra el texto oficial.

| Regla | Desde | Valor | Norma | Estado | Consulta | Cita o motivo |
|---|---|---|---|---|---|---|
| `aportes_empleador` | 2017-01-01 | salud: 0.085; pension: 0.12; caja_compensacion: 0.04; icbf: 0.03; s… | Ley 1122 de 2007, Ley 100 de 1993, Decreto 4982 de 2007, Ley 21 de 1982, Ley 89 de 1988 y Decreto 1772 de 1994 | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_0100_1993.html) «Los empleadores pagarán el 75% de la cotización total» |
| `aportes_trabajador` | 2008-01-01 | pension: 0.04; fondo_solidaridad: … | Ley 100 de 1993 | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_0100_1993.html) «Los empleadores pagarán el 75% de la cotización total y los trabajadores el 25% restante. [...] Los afiliados que tengan un ingreso mensual igual o superior a cuatro (4) salarios mínimos mensuales legales vigentes, tendrán a su cargo un aporte adicional de un uno por ciento (1%) [...] de 16 a 17 smlmv de un 0.2%, de 17 a 18 smlmv de un 0.4%, de 18 a 19 smlmv, de un 0.6%, de 19 a 20 smlmv, de un 0.8% y superiores a 20 smlmv de 1%» |
| `aprendiz_apoyo_sostenimiento` | 2025-06-25 | tradicional: …; dual: …; universitario_minimo: 1.0; duracion_maxima… | Ley 2466 de 2025 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «en la fase lectiva el equivalente al setenta y cinco por ciento (75%) de un (1) salario mínimo mensual vigente y en la parte práctica, el apoyo del sostenimiento será equivalente al cien por ciento (100%)» |
| `aprendiz_derechos_por_fase` | 2025-06-25 | lectiva: …; practica: … | Ley 2466 de 2025 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «tendrá derecho al reconocimiento y pago de todas las prestaciones, auxilios y demás derechos propios del contrato laboral» |
| `aprendiz_parafiscales` | 2025-06-25 | lectiva: …; practica: …; base_cotizacion_smmlv: 1; prestaciones_cue… | Decreto 1072 de 2015 (Sección 3, Contrato de aprendizaje, reglamentaria de la Ley 2466 de 2025) | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=72173) «El empleador tiene la obligación de realizar los aportes parafiscales durante la fase práctica o durante toda la formación dual, y se le aplicara la exoneración de dichos aportes en los términos del artículo 114-1 del Estatuto Tributario.» |
| `auxilio_transporte` | 2025-01-01 | 200000 | Decreto 1573 de 2024 | **verificado** | 2026-11-16 | [texto](https://normativa.colpensiones.gov.co/compilacion/docs/decreto_1573_2024.htm) «en la suma de doscientos mil ($200.000) pesos» |
| `auxilio_transporte` | 2026-01-01 | 249095 | Decreto 1470 de 2025 | **verificado** | 2026-11-24 | [texto](https://sidn.ramajudicial.gov.co/SIDN//NORMATIVA/TEXTOS_COMPLETOS/5_DECRETOS/DECRETOS%202025/Decreto%201470%20de%202025.pdf) «que devengan hasta dos (2) veces el Salario Mínimo Legal Mensual Vigente, en la suma de doscientos cuarenta y nueve mil noventa y cinco pesos ($249.095)» |
| `auxilio_transporte` | 2027-01-01 | 294254 | Decreto 1986 de 2026 | **verificado** | 2026-12-26 | [texto](https://dapre.presidencia.gov.co/normativa/normativa/DECRETO%20No.%201986%20DEL%2023%20DE%20DICIEMBRE%20DE%202026.pdf) «Fijar a partir del primero (1.°) de enero de 2027 el auxilio de transporte de los trabajadores particulares y de los servidores públicos que tengan derecho a él conforme al régimen aplicable y devenguen hasta dos (2) veces» |
| `auxilio_transporte_en_base_prestaciones` | 1963-01-01 | cesantias: True; prima: True; vacaciones: False; ibc: False | Ley 1 de 1963 | **verificado** | 2026-11-11 | [texto](https://normativa.colpensiones.gov.co/compilacion/docs/ley_0001_1963.htm) «Considérase incorporado al salario, para todos los efectos de liquidación de prestaciones sociales, el auxilio de transporte» |
| `auxilio_transporte_tiempo_parcial` | 1990-01-01 | proporcional_dias_laborados | Decreto 1258 de 1959 (transcrito en el Concepto 005171 de 2026 de Función Pública) | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=274217) «El auxilio de transporte se pagará únicamente en los días en que el trabajador preste sus servicios al respectivo patrono» |
| `auxilio_transporte_tope_smmlv` | 1990-01-01 | 2 | Decreto 1470 de 2025 y Decreto 1573 de 2024 | **verificado** | 2026-11-16 | [texto](https://normativa.colpensiones.gov.co/compilacion/docs/decreto_1470_2025.htm) «que devengan hasta dos (2) veces el Salario Mínimo Legal Mensual Vigente» |
| `cesantias_base_salario` | 1965-09-04 | meses_sin_variacion: 3; meses_promedio: 12 | Código Sustantivo del Trabajo | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «el último salario mensual devengado por el trabajador, siempre que no haya tenido variación» |
| `compensatorio_incluye_festivos` | 1990-01-01 | True | Corte Suprema de Justicia, Sala de Casación Laboral, sentencia SL3567-2019 | **verificado** | 2026-11-24 | [texto](https://cortesuprema.gov.co/corte/index.php/2019/12/10/rd_sl3567-2019/) «los descansos compensatorios remunerados proceden cuando se labora un día de descanso obligatorio, esto es, un domingo o un festivo, sin importar si la labor en esos días era habitual o excepcional» |
| `compensatorio_plazo` | 1951-01-01 | semana_siguiente | Código Sustantivo del Trabajo (Decreto 2663 de 1950) | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) (paráfrasis) |
| `convencion_dias_comerciales` | 1950-01-01 | dias_mes: 30; dias_anio: 360 | Convención de año comercial usada en liquidaciones laborales | por verificar | — | Pendiente: Convención: ninguna norma fija cómo contar los días (supuesto S20). |
| `cotizacion_por_semanas` | 2013-11-20 | dias_menos_de: 30; salario_menor_a_smmlv: 1; tabla: …; valor_semana… | Decreto 2616 de 2013 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=65326) «Para el Sistema de Riesgos Laborales, el ingreso base de cotización será el salario mínimo legal mensual vigente.» |
| `cotizacion_salud_total` | 2007-01-01 | total: 0.125; empleador: 0.085; trabajador: 0.04; base_minima_smmlv: 1 | Ley 1122 de 2007 | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_1122_2007.html) «del 12,5% del ingreso o salario base de cotización, el cual no podrá ser inferior al salario mínimo. La cotización a cargo del empleador será del 8.5% y a cargo del empleado del 4%» |
| `derechos_trabajo_dominical` | 1990-01-01 | ocasional: eleccion_trabajador; habitual: recargo_y_compensatorio | Ley 50 de 1990 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «tiene derecho a un descanso compensatorio remunerado, o a una retribución en dinero» |
| `descanso_semanal_minimo_horas` | 1991-01-01 | 24 | Ley 50 de 1990 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «el empleador está obligado a dar descanso dominical remunerado a todos sus trabajadores. Este descanso tiene una duración mínima de veinticuatro (24) horas.» |
| `dia_descanso_pactado` | 2002-12-27 | 5, 6 | Ley 789 de 2002 | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_0789_2002.html) «El trabajador podrá convenir con el empleador su día de descanso obligatorio el día sábado o domingo, que será reconocido en todos sus aspectos como descanso dominical obligatorio institucionalizado.» |
| `dia_descanso_pactado` | 2025-06-25 | 0, 1, 2, 3, 4, 5, 6 | Ley 2466 de 2025 | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/codigo_sustantivo_trabajo_pr006.html) «Las partes del contrato de trabajo podrán convenir por escrito que su día de descanso sea distinto al domingo. En caso de que las partes no lo hagan expreso en el contrato u otro sí, se presumirá como día de descanso obligatorio el domingo.» |
| `domestico_aportes_hogar` | 1990-01-01 | caja_compensacion: True; icbf: False; sena: False | Decreto 721 de 2013, arts. 1 y 2 (caja); práctica sobre SENA e ICBF | por verificar | — | Pendiente: La caja está leída (Decreto 721 de 2013). Ningún texto leído excluye al hogar del SENA ni del ICBF; la Ley 21 de 1982, art. 7, num. 4, leída a la letra, podría incluirlo. |
| `domestico_auxilio_interno` | 1990-01-01 | False | Corte Suprema de Justicia, Sala de Casación Laboral, sentencia de 30-jun-1989; Decreto 1258 de 1959, art. 4 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=210595) «no hay lugar al auxilio si el empleado no lo necesita realmente, como por ejemplo cuando reside en el mismo sitio de trabajo» |
| `domestico_contrato_escrito` | 2025-06-25 | contrato_escrito: True; registro_pila: True; prestaciones_ley_1788:… | Ley 2466 de 2025 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «los trabajadores y las trabajadoras del servicio doméstico deben ser vinculadas mediante contrato de trabajo escrito» |
| `domestico_jornada_interno` | 1998-07-21 | max_horas_diarias: 10; exceso_es_extra: True | Sentencia C-372 de 1998 | **verificado** | 2026-11-24 | [texto](https://www.corteconstitucional.gov.co/relatoria/1998/C-372-98.htm) «los trabajadores domésticos que residen en la casa del patrono, no podrán tener una jornada superior a 10 horas diarias» |
| `dominical_habitual_desde_dias` | 2025-06-25 | 3 | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «ocasional ... labora hasta dos (2) días de descanso obligatorio, durante el mes calendario ... habitual ... tres (3) o más» |
| `dominical_proporcional_jornada_incompleta` | 1990-12-28 | True | Ley 50 de 1990 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «el trabajador tendrá derecho a la remuneración del descanso dominical en proporción al tiempo laborado.» |
| `dotacion` | 1984-01-01 | entregas_por_anio: 3; tope_smmlv: 2; antiguedad_minima_meses: 3; fe… | Código Sustantivo del Trabajo | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «deberá suministrar cada cuatro (4) meses, en forma gratuita, un (1) par de zapatos y un (1) vestido de labor al trabajador, cuya remuneración mensual sea hasta dos (2) meses el salario mínimo» |
| `exoneracion_art_114_1` | 2017-01-01 | tope_smmlv: 10; rubros: … | Estatuto Tributario (Decreto 624 de 1989) | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/estatuto_tributario_pr004.html) «menos de diez (10) salarios mínimos mensuales legales vigentes» |
| `extra_diurna` | 1990-01-01 | 0.25 | Ley 50 de 1990 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «El trabajo extra diurno se remunera con un recargo del veinticinco por ciento (25%)» |
| `extra_nocturna` | 1990-01-01 | 0.75 | Ley 50 de 1990 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «El trabajo extra nocturno se remunera con un recargo del setenta y cinco por ciento (75%)» |
| `factor_divisor_hora_mensual` | 1990-01-01 | 5 | Práctica de liquidación (48 h × 5 = 240) y conceptos del Ministerio del Trabajo sobre la Ley 2101 | por verificar | — | Pendiente: Convención de liquidación: ninguna norma fija el divisor (supuesto S1). |
| `festivo_virgen_chiquinquira` | 2026-06-02 | True | Ley 2578 de 2026 | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_2578_2026.html) «el 9 de julio de cada año, como día festivo de carácter nacional» |
| `hora_extra_incluye_trabajo_ordinario` | 1990-01-01 | 1.0 | Ley 50 de 1990 (art. 24, subroga el art. 168 CST); CST art. 159 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «El trabajo extra diurno se remunera con un recargo del veinticinco por ciento (25%) sobre el valor del trabajo ordinario diurno.» |
| `ibc_maximo_smmlv` | 2003-01-29 | 25 | Ley 100 de 1993 | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_0100_1993.html) «El límite de la base de cotización será de veinticinco (25) salarios mínimos» |
| `indemnizacion_despido` | 2002-12-27 | umbral_smmlv: 10; menos_de_umbral: …; umbral_o_mas: …; obra_labor_m… | Código Sustantivo del Trabajo | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «veinte (20) días adicionales de salario sobre los treinta (30) básicos ... y proporcionalmente por fracción» |
| `indemnizacion_moratoria` | 2002-12-27 | tope_meses: 24; tope_aplica_si_salario_mayor_a_smmlv: 1 | Código Sustantivo del Trabajo | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «una suma igual al último salario diario por cada día de retardo, hasta por veinticuatro (24) meses» |
| `inicio_nocturno` | 2017-07-18 | 21 | Ley 1846 de 2017 | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_1846_2017.html) «entre las veintiún horas (9:00 p. m.) y las seis horas (6:00 a. m.)» |
| `inicio_nocturno` | 2025-12-26 | 19 | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «Trabajo nocturno es el que se realiza en el período comprendido entre las diecinueve horas (7:00 p. m.) y las seis horas del día siguiente» |
| `intereses_cesantias` | 1975-01-01 | 0.12 | Decreto 116 de 1976 (reglamentario de la Ley 52 de 1975) | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=3285) «12% anual sobre los saldos» |
| `jornada_maxima_diaria` | 2025-06-25 | ordinaria: 8; flexible_minima: 4; flexible_maxima: 9 | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «La duración máxima de la jornada ordinaria de trabajo es de ocho (8) horas al día ... como mínimo cuatro (4) horas continuas y máximo hasta nueve (9) horas diarias» |
| `jornada_maxima_semanal` | 1990-01-01 | 48 | Ley 50 de 1990 | **verificado** | 2026-11-16 | [texto](https://normativa.colpensiones.gov.co/compilacion/docs/ley_0050_1990.htm) «ocho (8) horas al día y cuarenta y ocho (48) a la semana» |
| `jornada_maxima_semanal` | 2023-07-15 | 47 | Ley 2101 de 2021 | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_2101_2021.html) «quedando en 47 horas semanales» |
| `jornada_maxima_semanal` | 2024-07-15 | 46 | Ley 2101 de 2021 | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_2101_2021.html) «quedando en 46 horas semanales» |
| `jornada_maxima_semanal` | 2025-07-15 | 44 | Ley 2101 de 2021 | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_2101_2021.html) «dos (2) horas cada año hasta llegar a las cuarenta y dos (42)» |
| `jornada_maxima_semanal` | 2026-07-15 | 42 | Ley 2101 de 2021 | **verificado** | 2026-11-16 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/ley_2101_2021.html) «dos (2) horas cada año hasta llegar a las cuarenta y dos (42)» |
| `piso_proteccion_social` | 2023-06-20 | inexequible | Sentencia C-276 de 2021 | **verificado** | 2026-11-11 | [texto](https://www.corteconstitucional.gov.co/relatoria/2021/c-276-21.htm) «INEXEQUIBLE el artículo 193 de la Ley 1955 de 2019 ... surtirá efectos a partir del 20 de junio de 2023» |
| `prestaciones_dias_por_anio` | 1951-01-01 | cesantias: 30; prima: 30; vacaciones: 15; base_dias_anio: 360 | Código Sustantivo del Trabajo (Decreto 2663 de 1950) | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «un mes de salario por cada año de servicios» |
| `prima_servicio_domestico` | 2016-07-07 | True | Código Sustantivo del Trabajo | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «Se incluye en esta prestación económica a los trabajadores del servicio doméstico, choferes de servicio familiar, trabajadores por días o trabajadores de fincas» |
| `prima_servicios` | 2016-07-07 | dias_por_anio: 30; pago_primer_semestre: 06-30; pago_segundo_semest… | Código Sustantivo del Trabajo | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «la mitad máximo el 30 de junio y la otra mitad a más tardar los primeros veinte días de diciembre» |
| `recargo_dominical_festivo` | 2002-12-27 | 0.75 | Ley 789 de 2002 | por verificar | 2026-11-24 | Pendiente: La vigencia depende de la fecha del contrato (27-dic-2002 o 1-abr-2003) y el motor no la distingue. Solo afecta fechas anteriores al 1-jul-2025. |
| `recargo_dominical_festivo` | 2025-07-01 | 0.8 | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «A partir del primero de julio de 2025, se incrementará el recargo por laborar en día de descanso obligatorio a 80%.» |
| `recargo_dominical_festivo` | 2026-07-01 | 0.9 | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «A partir del primero de julio de 2026, se incrementará el recargo por laborar en día de descanso obligatorio a 90%.» |
| `recargo_dominical_festivo` | 2027-07-01 | 1.0 | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «A partir del primero de julio de 2027, se dará plena aplicación al recargo por laborar día de descanso obligatorio» |
| `recargo_nocturno` | 1990-01-01 | 0.35 | Ley 50 de 1990 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «El trabajo nocturno, por el solo hecho de ser nocturno se remunera con un recargo del treinta y cinco por ciento (35%)» |
| `recargos_168_excluyentes` | 1990-01-01 | True | Ley 50 de 1990 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=281) «Cada uno de los recargos antedichos se produce de manera exclusiva, es decir, sin acumularlo con alguno otro.» |
| `retencion_salarios` | 2023-01-01 | tabla: …; no_constitutivos: …; renta_exenta_tasa: 0.25; renta_exent… | Estatuto Tributario (Decreto 624 de 1989) | **verificado** | 2026-11-24 | [texto](http://www.secretariasenado.gov.co/senado/basedoc/estatuto_tributario_pr015.html) «El veinticinco por ciento (25%) del valor total de los pagos laborales limitada anualmente a setecientos noventa (790) UVT» |
| `salario_en_especie_tope` | 1991-01-01 | general: 0.5; si_devenga_minimo: 0.3 | Código Sustantivo del Trabajo | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «cuando un trabajador devengue el salario mínimo legal, el valor por el concepto de salario en especie no podrá exceder del treinta por ciento (30%)» |
| `salario_integral` | 1991-01-01 | minimo_smmlv: 10; factor_prestacional_minimo: 0.3; parafiscales_dis… | Código Sustantivo del Trabajo | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «En ningún caso el salario integral podrá ser inferior al monto de diez (10) salarios mínimos legales mensuales, más el factor prestacional correspondiente a la empresa que no podrá ser inferior al treinta por ciento (30%) de dicha cuantía» |
| `salario_integral_base_aportes` | 2003-01-01 | salud: 0.7; pension: 0.7; arl: 0.7 | UGPP, ABC Trabajadores dependientes que devengan salario integral (2026) | **verificado** | 2026-11-24 | [texto](https://www.ugpp.gov.co/wp-content/uploads/2026/02/ABC-Trabajadores-dependientes-que-devengan-salario-integral.pdf) «para el sistema de salud, pensión y riesgos laborales, el Ingreso Base de Cotización (IBC) debe ser sobre el 70% de ese salario» |
| `salario_minimo` | 2025-01-01 | 1423500 | Decreto 1572 de 2024 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=257156) «Fijar a partir del primero (1) de enero de 2025 como Salario Mínimo Legal Mensual ... ($1.423.500)» |
| `salario_minimo` | 2026-01-01 | 1750905 | Decreto 1469 de 2025 | **verificado** | 2026-11-24 | [texto](https://sidn.ramajudicial.gov.co/SIDN//NORMATIVA/TEXTOS_COMPLETOS/5_DECRETOS/DECRETOS%202025/Decreto%201469%20de%202025.pdf) «Fijar a partir del primero (1º) de enero de 2026 como Salario Mínimo Legal Mensual, la suma de un millón setecientos cincuenta mil novecientos cinco pesos ($1.750.905)» |
| `salario_minimo` | 2027-01-01 | 1927746 | Decreto 1985 de 2026 | **verificado** | 2026-12-26 | [texto](https://dapre.presidencia.gov.co/normativa/normativa/DECRETO%20No.%201985%20DEL%2023%20DE%20DICIEMBRE%20DE%202026.pdf) «Fijar a partir del primero (1.°) de enero de 2027 el salario mínimo mensual legal en la suma de UN MILLÓN NOVECIENTOS VEINTISIETE MIL SETECIENTOS CUARENTA Y SEIS PESOS ($1.927.746)» |
| `salario_minimo_proporcional` | 1990-12-28 | horas_efectivamente_trabajadas | Código Sustantivo del Trabajo | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) «en proporción al número de horas efectivamente trabajadas» |
| `tope_horas_extra` | 1991-01-01 | diario: 2; semanal: 12; sectores_exceptuados: … | Ley 50 de 1990 | **verificado** | 2026-11-16 | [texto](https://normativa.colpensiones.gov.co/compilacion/docs/ley_0050_1990.htm) «podrán exceder de dos (2) horas diarias y doce (12) semanales» |
| `tope_horas_extra` | 2025-06-25 | diario: 2; semanal: 12; sectores_exceptuados: … | Ley 2466 de 2025 | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=260676) «En ningún caso las horas extras de trabajo, diurnas o nocturnas, podrán exceder de dos (2) horas diarias y doce (12) semanales.» |
| `uvt` | 2026-01-01 | 52374 | Resolución DIAN 000238 de 2025 | **verificado** | 2026-11-24 | [texto](https://gestornormativo.creg.gov.co/gestor/entorno/docs/resolucion_dian_0238_2025.htm) «Fijar en cincuenta y dos mil trescientos setenta y cuatro pesos ($52.374) el valor de la Unidad de Valor Tributario -UVT que regirá durante el año 2026» |
| `vacaciones_base_excluye` | 1954-01-01 | trabajo_dominical_festivo, horas_extra | Código Sustantivo del Trabajo | **verificado** | 2026-11-11 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma_pdf.php?i=199983) (paráfrasis) |
| `vacaciones_compensacion_proporcional` | 2005-11-10 | True | Ley 995 de 2005 | **verificado** | 2026-11-24 | [texto](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=18192) «tendrán derecho a que estas se les reconozcan y compensen en dinero proporcionalmente por el tiempo efectivamente trabajado» |
