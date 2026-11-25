# Fotos del cuadro de turnos (OCR)

`ocr_cuadros.py` lee la foto de un cuadro de turnos **con bordes** (impreso o en pantalla) y deja un
**CSV para revisar a mano** más la lista de celdas dudosas. El resultado no va directo al motor:
la persona corrige el CSV contra la foto y lo carga como cualquier cuadro. Por ahora es solo de consola.
La página web no lo tiene (necesitaría tesseract.js y no se hizo).

```bash
pip install -e ".[ocr]"          # OpenCV, NumPy, Pillow
# y el programa Tesseract 5: Windows: winget install UB-Mannheim.TesseractOCR · Debian/Ubuntu: apt install tesseract-ocr
python -m nomina_clara.ocr_cuadros foto.jpg -o cuadro_para_revisar.csv
```

Si Tesseract no está en el PATH, defina `NOMINA_TESSERACT` con la ruta al ejecutable.

## Qué hace

1. **Geometría.** Aplana la iluminación y binariza. Encuentra las líneas de la tabla y corrige la
   perspectiva con las esquinas de la cuadrícula. Ubica filas y columnas por la proyección de las
   líneas. Si las filas quedan bajas (tabla pequeña en la foto), amplía la imagen y repite.
2. **Lectura.** Recorta la tinta de cada celda (sin los restos de línea, que son trazos largos y
   delgados) y la lleva a la misma altura. Arma un mosaico por tipo de
   celda (encabezado, nombres, turnos) y lo pasa a Tesseract una vez por mosaico. Las celdas de turno
   se leen **dos veces** (gris y binarizada) con los caracteres limitados a dígitos, `: - / .`, `a p m h`
   y `D L X`.
3. **Corrección.** Corrige confusiones típicas (O→0, l→1, `6.30`→`6:30`). Una celda con un solo trazo
   se toma como descanso «D». Las fechas del encabezado se cotejan con la secuencia de días
   (fecha = base + columna): una fecha ilegible o que no encaja se reemplaza por la de la secuencia y
   se marca.
4. **Dudas.** Se marca dudosa toda celda que se corrigió, que no se entiende, cuyas dos lecturas no
   coinciden, en la que hay más trazos que caracteres leídos (puede faltar uno) o con confianza baja.
   La confianza baja se tolera (umbral 50 % en lugar de 85 %) cuando las dos lecturas coinciden y los
   trazos cuadran con los caracteres.
5. **Validación.** El CSV pasa por el mismo lector de los archivos (`lector_cuadros.leer_filas`). El
   cuadro lleva el aviso «Cuadro leído de una foto (N filas × M columnas, compruebe que son las de la
   foto)» y una entrada por celda dudosa.

## Medición

Cuadros sintéticos con respuesta conocida (`ocr_sintetico.py`):

- **Contenido.** Entre 3 y 10 personas y entre 5 y 14 días. Los turnos se escriben de 12 formas
  (`6-14`, `22:00-06:00`, `8-12 / 14-18`, `D`, vacío…). Las fechas van en `AAAA-MM-DD` o `DD/MM/AAAA`.
- **Formato.** 7 fuentes de Windows, de 18 a 30 px, con líneas de 1 a 3 px.
- **Daño, en tres niveles:**
  - **escaneo:** limpio, apenas suavizado.
  - **foto:** hoja sobre una mesa, giro de hasta 2°, algo de perspectiva, sombra suave, ruido,
    desenfoque leve, JPEG 75 y unos 2000 px de ancho.
  - **foto_dificil:** giro de hasta 4°, perspectiva del doble, sombra marcada, más ruido y desenfoque,
    JPEG 55 y 1500 px.

Lo que importa es el **error silencioso**: una celda mal leída que **no** se marcó como dudosa. Una
celda marcada solo cuesta tiempo de revisión; una silenciosa puede llegar al cálculo.

Las mediciones usan semillas que no sirvieron para ajustar el método (el ajuste se hizo con
1000–1019 y 2000–2029): 50 fotos por nivel, 150 por corrida. Se hicieron el 2026-11-25 con
Tesseract 5.4.0, Windows 11 y 4 núcleos.

### Medición final: semillas 7000–7049 (método corregido, semillas sin usar)

| Nivel | Fotos leídas | Cuadrícula bien | Turnos bien | Turnos marcados dudosos | Turnos mal sin marcar | Fechas bien | Fechas mal sin marcar | Nombres bien | Fotos sin ningún turno ni fecha mal sin marcar | Segundos por foto |
|---|---|---|---|---|---|---|---|---|---|---|
| escaneo | 50 de 50 | 50 de 50 | 100.0 % (2811) | 2.8 % | **0** (0.0 %) | 100.0 % | **0** | 95.0 % | 50 de 50 | 3.3 |
| foto | 50 de 50 | 50 de 50 | 100.0 % (2811) | 5.2 % | **0** (0.0 %) | 100.0 % | **0** | 93.4 % | 50 de 50 | 1.6 |
| foto_dificil | 50 de 50 | 50 de 50 | 98.0 % (2811) | 31.7 % | **3** (0.1 %) | 99.8 % | **0** | 83.0 % | 47 de 50 | 1.0 |

`python -m nomina_clara.ocr_sintetico --medir 50 --semilla 7000 --ejemplos` reproduce la tabla y lista
cada celda mal leída. Los segundos por foto dependen de la carga del equipo: en las corridas variaron
entre 1 y 4.

Quedan **3 turnos mal leídos sin marcar**. Están todos en `foto_dificil`, en 3 fotos distintas
(verdana 18 px, arial 18 px y calibri 26 px), y son del mismo tipo: un 5 leído como 6 u 8 (`7-15` →
`7-16` o `7-18`). Ninguna fecha quedó mal sin marcar y ninguna cuadrícula salió mal.

### Primera medición: semillas 5000–5049 (método tal como quedó tras el ajuste)

| Nivel | Fotos leídas | Cuadrícula bien | Turnos bien | Turnos marcados dudosos | Turnos mal sin marcar | Fechas bien | Fechas mal sin marcar | Nombres bien | Fotos sin ningún turno ni fecha mal sin marcar | Segundos por foto |
|---|---|---|---|---|---|---|---|---|---|---|
| escaneo | 50 de 50 | 50 de 50 | 100.0 % (2992) | 3.2 % | **0** (0.0 %) | 100.0 % | **0** | 95.4 % | 50 de 50 | 1.9 |
| foto | 50 de 50 | 50 de 50 | 99.7 % (2992) | 7.0 % | **0** (0.0 %) | 100.0 % | **0** | 94.1 % | 50 de 50 | 1.6 |
| foto_dificil | 50 de 50 | 50 de 50 | 94.7 % (2992) | 37.5 % | **11** (0.4 %) | 99.4 % | **0** | 88.3 % | 47 de 50 | 1.4 |

Hubo **11 turnos mal leídos sin marcar**. Están todos en `foto_dificil`, en 3 fotos, y son de dos tipos:

- **Celda con texto leída como vacía (5 celdas, 2 fotos de 18 px).** Todas decían `22:00-06:00`. Con
  letra pequeña y desenfoque, el texto se funde en un solo trazo casi tan ancho como la celda (170 de
  187 px). El filtro de restos de línea descartaba todo trazo de más del 90 % del ancho o del alto de
  la celda. Sin tinta, la celda se tomaba por vacía y no se marcaba: un turno nocturno desaparecía
  sin aviso.
- **Un dígito confundido con otro parecido (6 celdas, 2 fotos).** Por ejemplo, `7-15` → `7-16` y
  `7:30-15:30` → `7:30-16:30`. Las dos lecturas (gris y binarizada) coinciden y la confianza de
  Tesseract es alta (entre 70 y 95 %), así que nada permite marcarlas.

**Qué se corrigió y por qué.** Solo el primer tipo, porque su causa es clara y no depende de las
semillas: un resto de línea es largo **y delgado**. Ahora un trazo se descarta solo si mide más del 90 %
del ancho de la celda y menos del 30 % de su alto (o al revés, en las líneas verticales). Si un trazo
grueso fuera una línea pegada al texto, la lectura sale rara y se marca, que es el lado seguro. Una
prueba cubre este caso (`test_texto_fundido_en_un_trazo_no_se_toma_por_celda_vacia`).

El segundo tipo no se corrigió. Subir el umbral de confianza no lo separa: una de esas celdas tenía 85
y 89 %. Además, ajustar el método a esas fotos sería ajustarlo con las semillas de medición.

El diagnóstico se hizo con la foto de la semilla 5015, así que las semillas 5000–5049 dejaron de ser
independientes; por eso la medición final es la de 7000–7049. Con el método corregido, 5000–5049 da
6 turnos sin marcar, todos del segundo tipo (un 5 o un 8 leídos como 6), y ninguna celda leída como
vacía.

**Qué cambió durante el ajuste (antes de medir).** Con las semillas 2000–2029 aparecieron fotos de
tablas anchas y bajas (3 a 7 personas, 13 a 14 días) en las que la cuadrícula salía con filas o columnas de menos. La causa
era que la tolerancia de `approxPolyDP` (2 % del perímetro) superaba media altura de la tabla. Ahora las
esquinas son los puntos extremos de la envolvente convexa. Así se ve por qué hay que medir con
semillas distintas de las de ajuste.

## Lo que esto no dice

- **Un dígito parecido (5, 6, 8) puede pasar sin marca.** Pasa en fotos malas con letra pequeña: fueron
  3 de 2811 turnos en `foto_dificil` (0,1 %) y ninguno en `escaneo` ni en `foto`. El turno queda con
  horas de más o de menos, y eso sí cambia el cálculo. Por eso hay que revisar **todas** las celdas
  contra la foto, no solo las marcadas.
- **Letra a mano: no se midió.** Es probablemente el caso más común en un negocio pequeño, y Tesseract
  lee mal la letra manuscrita. No se promete nada para ella.
- **Fotos reales: no se midieron.** Las sintéticas imitan giro, perspectiva, sombra, ruido y JPEG, pero
  no reflejos, hojas dobladas, dedos, tachones, celdas combinadas ni colores de fondo. Las cifras de
  arriba son una **cota superior**.
- **Tablas sin bordes** (solo espacios) no se leen: la cuadrícula se ubica por sus líneas.
- **Nombres.** Se leen sin restricción de caracteres y fallan más (puntos, espacios, «C-0» por «C-@»).
  Un nombre mal leído no cambia el cálculo, pero sí a quién se le atribuye: también hay que revisarlo.
- **Cuadrícula equivocada.** En las 300 fotos medidas salió bien, pero si se detectan filas o columnas de menos, todo el CSV queda corrido. Por eso
  el primer aviso dice cuántas filas y columnas se encontraron, para compararlas con la foto.

Por todo esto el resultado es un **borrador para revisar**, nunca una entrada directa al cálculo (D-T5
en `decisiones.md`).
