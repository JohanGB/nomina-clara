# Supuestos y pendientes

Estado al 2026-11-24 (cierre hacia v1.0). El detalle de cada verificación está en [verificacion_reglas.md](verificacion_reglas.md)
y las decisiones en [decisiones.md](decisiones.md).

## Supuestos de v0.1

| # | Supuesto | Estado v0.2 | Comentario |
|---|---|---|---|
| S1 | Valor hora = salario / (jornada semanal × 5); con 42 h → divisor 210 | por verificar | Ninguna ley fija un divisor; el factor está en el YAML (`factor_divisor_hora_mensual`) |
| S2 | Horas extra = minutos que superan la jornada semanal, en orden cronológico (semana lunes–domingo) | por verificar | |
| S3 | Recargo dominical/festivo se suma al nocturno o a la extra | parcialmente verificado | Los recargos del art. 168 se excluyen entre sí (verificado); la suma con el dominical sigue como supuesto |
| S4 | El recargo dominical cambia el 1 de julio | **verificado** | Ley 2466, art. 14 |
| S5 | SMMLV 2026 = $1.750.905; auxilio = $249.095 | **verificado** | Decretos 1469 y 1470 de 2025 leídos en copia del Diario Oficial (Rama Judicial) el 2026-11-24 |
| S6 | Festivo de la Virgen de Chiquinquirá incluido | **verificado** | Ley 2578 de 2026 (Senado). Hay una demanda en estudio; se apaga con `valor: false` |
| S7 | Exoneración de salud, ICBF y SENA para devengados < 10 SMMLV | **verificado** | ET art. 114-1 leído en el Senado (2026-11-16) |
| S8 | Tope de horas extra | **verificado** | 2 h diarias y 12 h semanales; seguridad y salud exceptuados |

## Supuestos nuevos (v0.2)

| # | Supuesto | Dónde |
|---|---|---|
| S9 | Un día de descanso obligatorio cuenta como trabajado con 1 minuto de trabajo | `compensatorio.py` |
| S10 | ~~Los festivos que no caen en domingo también generan compensatorio~~ **Verificado**: Corte Suprema, SL3567-2019 (2026-11-24) | YAML `compensatorio_incluye_festivos` |
| S11 | Un compensatorio vale un día de salario = salario mensual / 30 | `compensatorio.py` |
| S12 | El compensatorio no otorgado se cuenta como pasivo de un día de salario | `compensatorio.py` |
| S12b | ~~En la cotización por semanas, la ARL se liquida sobre 1 SMMLV~~ **Verificado**: Decreto 2616 de 2013, art. 5 (2026-11-24) | YAML `cotizacion_por_semanas.arl_base` |
| S13 | Tiempo parcial con 30 días laborados o salario ≥ 1 SMMLV: IBC mensual mínimo de 1 SMMLV | `tiempo_parcial.py` |
| S14 | En la cotización por semanas, ICBF y SENA (si no hay exoneración) se liquidan sobre la nómina real | `tiempo_parcial.py` |
| S15 | Sin lista de compensatorios, se infiere que el primer día laborable libre de la semana siguiente lo es | `compensatorio.py` |
| S16 | ~~Auxilio de transporte a tiempo parcial proporcional a los días laborados~~ **Verificado**: Decreto 1258 de 1959, art. 5 (2026-11-24) | YAML `auxilio_transporte_tiempo_parcial` |
| S17 | Semana que cruza un cambio de jornada máxima: se usa el menor límite (**confirmado por el autor**, A1) | `turnos.py` (D2) |
| S18 | ~~El inicio nocturno a las 7 p. m. rige el 25-dic-2025~~ **Decisión del autor (A2)**: rige el 26-dic-2025 (Ley 4 de 1913, arts. 59 y 60) | YAML `inicio_nocturno` |

## Supuestos nuevos (v0.3, liquidación)
| # | Supuesto | Dónde |
|---|---|---|
| S19 | Si el salario es variable, la prima se liquida con el promedio de lo devengado en el semestre (el art. 306 dice "30 días de salario"; la ley no define la base variable) | `liquidacion.base_prima` |
| S20 | Los días se cuentan con meses de 30 y años de 360 (último día del mes = día 30). Es la práctica general; ninguna norma la fija | YAML `convencion_dias_comerciales` |
| S21 | La indemnización del art. 64 se calcula con el último salario ordinario, sin promediar horas extra ocasionales | `liquidacion._indemnizacion` |
| S22 | Las cesantías de años anteriores ya se consignaron al fondo, y la prima del semestre en curso no se ha pagado (se pueden cambiar con `cesantias_pendientes_desde` y `prima_pendiente_desde`) | `liquidacion.liquidar` |
| S23 | El salario del último periodo, los recargos pendientes y los descuentos se liquidan en la nómina, no aquí | alcance |

## Supuestos nuevos (v1.0, regímenes especiales)
| # | Supuesto | Dónde |
|---|---|---|
| S24 | ~~El aprendiz no causa parafiscales~~ **Verificado y corregido**: en fase práctica o dual sí los causa, con la exoneración del art. 114-1 (Decreto 1072, art. 2.2.6.3.3.6, par. 1) | YAML `aprendiz_parafiscales` |
| S25 | ~~La trabajadora doméstica interna no recibe auxilio de transporte~~ **Verificado**: Corte Suprema, 30-jun-1989, citada por Función Pública (2026-11-24) | YAML `domestico_auxilio_interno` |
| S26 | El hogar empleador aporta a caja (verificado, Decreto 721 de 2013) pero no a SENA ni ICBF (sigue por verificar: ningún texto leído lo excluye) | YAML `domestico_aportes_hogar` |
| S27 | El salario en especie del doméstico se suma al costo del hogar con el valor pactado en el contrato | `domestico.py` |
| S28 | La base de caja, ICBF y SENA del aprendiz es el apoyo pagado (nómina); la de seguridad social, 1 SMMLV | `aprendiz.py` |

## Supuestos nuevos (v1.1, retención y día de descanso)
| # | Supuesto | Dónde |
|---|---|---|
| S29 | El aporte al fondo de solidaridad pensional es aporte obligatorio a pensiones y no entra en la base de retención (ET art. 55; Ley 100, art. 27) | YAML `retencion_salarios` |
| S30 | La retención se estima sin deducciones personales: es el tope, no la cifra (D-T1) | `retencion.py` |
| S31 | En una quincena la retención puede ir de 0 al tope del mes (D-T2) | `web_api.revisar_quincena` |
| S32 | Con día de descanso pactado, la «semana siguiente» del compensatorio sigue siendo de lunes a domingo | `compensatorio.py` |

## Supuestos nuevos (v1.2, OCR)

| # | Supuesto | Dónde |
|---|---|---|
| S33 | En una foto, una celda de turno con un solo trazo es un descanso «D» (se marca dudosa) | `ocr_cuadros.py` |
| S34 | Las columnas del encabezado son días seguidos; una fecha ilegible se completa con la secuencia (y se marca) | `ocr_cuadros.py` |

## Pendientes (orden previsto)
1. Verificar a mano las reglas `por_verificar` (lista en verificacion_reglas.md).
2. ~~Trabajo doméstico, aprendices, salario integral~~ (hecho en v1.0).
3. Jornada de 36 h en turnos sucesivos, día de descanso distinto al domingo (art. 179, par. 3) y empleador que se acoge al 100 % dominical.
4. Optimizador de turnos: cumplir la ley al menor costo (programación entera).
5. ~~Lectura de cuadros de turnos desde Excel o foto~~ (Excel y CSV en v1.0; foto como borrador para revisar en v1.2).
6. Vista simple del trabajador ("¿me pagaron bien?").
