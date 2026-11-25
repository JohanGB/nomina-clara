# Plantilla del cuadro de turnos

Archivos listos: [`web/plantillas/cuadro_turnos.xlsx`](../web/plantillas/cuadro_turnos.xlsx) (hoja
«Turnos» e «Instrucciones») y [`web/plantillas/cuadro_turnos.csv`](../web/plantillas/cuadro_turnos.csv)
(separador `;`, UTF-8). Se regeneran con `escribir_plantilla_xlsx` y `escribir_plantilla_csv` de
`nomina_clara.lector_cuadros`; una prueba comprueba que los publicados son los que genera el código.

**No ponga nombres reales ni cédulas**: use un código o alias («Vigilante 1», «C-014»). Los datos no
salen de su equipo: la página web lee el archivo en el navegador.

## Formato 1: una fila por turno (recomendado)

| Columna | Obligatoria | Qué va | Ejemplo |
|---|---|---|---|
| `empleado` | sí | código o alias | `Vigilante 1` |
| `fecha` | sí | día en que **empieza** el turno: `AAAA-MM-DD` o `DD/MM/AAAA` | `2026-11-09` |
| `entrada` | sí | hora de 24 h `HH:MM`; también `6am`, `6 p. m.`, `12 m.`, `18h` | `22:00` |
| `salida` | sí | igual; si es igual o anterior a la entrada, termina **al día siguiente** | `06:00` |
| `salario_mensual` | no | salario básico mensual, en la primera fila de la persona | `1750905` o `1.750.905` |
| `jornada_semanal` | no | horas pactadas si es tiempo parcial; vacío = jornada máxima legal | `24` |
| `sector` | no | `seguridad` o `salud` (exceptuados de los topes de extras); vacío = general | `seguridad` |
| `dia_descanso` | no | día de descanso pactado **por escrito** si no es el domingo (CST art. 179, par. 3): `lunes` a `domingo` o `lun`…`dom`; vacío = domingo. Ese día lleva el recargo y el domingo no festivo es ordinario | `miércoles` |
| `nota` | no | texto libre; no se usa | |

Los encabezados se reconocen sin importar mayúsculas, tildes ni espacios, y con sinónimos:
`trabajador`, `nombre`, `código`; `día`; `inicio`, `hora de entrada`; `fin`, `hora de salida`; `sueldo`.

## Formato 2: cuadro (una fila por persona, una columna por día)

| Trabajador | 2026-11-09 | 2026-11-10 | 2026-11-11 |
|---|---|---|---|
| Vigilante 1 | 6-18 | D | 18:00-06:00 |
| Cajera 1 | 8-12 / 14-18 | 8am-2pm | |

Celda vacía, `D`, `descanso`, `libre`, `L`, `-` o `X` = no trabaja. Dos turnos en un día se separan con
`/`. También pueden ir las columnas `salario`, `jornada`, `sector` y `día de descanso`.

## Qué revisa el lector

Cada problema dice **fila y celda** como en Excel (`fila 5, celda C5`).

| Situación | Tipo | Qué pasa |
|---|---|---|
| Hora o fecha que no se entiende (`25:00`, `31/02/2026`) | error | la fila no se cuenta |
| Falta empleado, fecha, entrada o salida | error | la fila no se cuenta |
| Entrada igual a la salida | error | ¿0 o 24 h? la fila no se cuenta |
| Turno de más de 16 h | error | casi siempre es un error de digitación |
| Turnos solapados de la misma persona | error | se conserva el primero y se dice con qué fila choca |
| Turno que cruza la medianoche | aviso | termina al día siguiente; se informa la hora de salida |
| Fila repetida | aviso | se cuenta una vez |
| Mismo nombre con otra escritura (`José Pérez`, `jose  perez`) | aviso | se tratan como la misma persona |
| Salario distinto en dos filas de la misma persona | aviso | se usa el primero |
| Día de descanso que no es un día de la semana (`Funday`) | error | la persona descansa el domingo |
| Fecha repetida en el encabezado del cuadro | aviso | se suman los turnos de las dos columnas |
| Archivo `.xls` (Excel 97-2003) | error | guárdelo como `.xlsx` o `.csv` |

Lo leído (`Cuadro.turnos`) va directo al motor: `liquidar_turnos`, `alertas_legales`,
`descanso_compensatorio`. Los topes legales (2 h diarias, 12 h semanales, descanso) los revisa el motor,
no el lector.

## Fotos del cuadro (OCR): borrador para revisar

Desde v1.2, `python -m nomina_clara.ocr_cuadros foto.jpg` lee la foto de un cuadro **con bordes** en
el formato 2 (una fila por persona, una columna por día). Deja un CSV para corregir contra la foto y
la lista de celdas dudosas. El CSV corregido se carga como cualquier cuadro. No lee letra a mano de
forma confiable ni tablas sin líneas, y no está en la página web. Cómo funciona, cuánto acierta y qué
no se midió: [ocr.md](ocr.md).
