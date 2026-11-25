# Consulta para Gemini: verificar con fuentes oficiales (Nómina Clara)

Pega todo lo de abajo en Gemini (con búsqueda web activada). Luego lleva la respuesta a la sesión de
Claude Code de `nomina-clara` para que actualice `reglas/parametros.yaml`.

```
Eres un verificador jurídico. Necesito que contrastes con FUENTES PRIMARIAS OFICIALES de Colombia
los puntos de abajo. Fuentes aceptables: Secretaría del Senado (secretariasenado.gov.co), Función Pública
(funcionpublica.gov.co/eva/gestornormativo), Ministerio del Trabajo (conceptos y circulares), Consejo de
Estado, Corte Suprema de Justicia, Corte Constitucional, UGPP, Diario Oficial, Presidencia (decretos).
NO uses blogs, firmas de abogados, noticias ni resúmenes. Si solo encuentras una fuente secundaria, dilo y no
la uses como prueba.

Para CADA punto responde exactamente con esta ficha:
- Veredicto: CONFIRMA / CONTRADICE / NO CONCLUYENTE / NO ENCONTRADO
- Norma o concepto (número, fecha y entidad)
- URL exacta del texto oficial (que yo pueda abrir) y fecha en la que lo consultaste
- Cita textual corta (máximo 25 palabras) del pasaje que decide, entre comillas
- Si la norma tiene alguna modificación, derogatoria o suspensión posterior, dilo
Si no lo encuentras, escribe NO ENCONTRADO: no inventes números de concepto, de artículo ni enlaces.
Al final, lista los enlaces que no pudiste abrir, para que yo los descargue a mano.

PUNTOS

1. Divisor de la hora ordinaria mensual. Tras la Ley 2101 de 2021 (jornada máxima de 42 h semanales desde
   el 15-jul-2026), ¿hay algún concepto del Ministerio del Trabajo o norma que fije cómo se obtiene el valor de
   la hora (por ejemplo salario mensual / 210 h, es decir 42 h × 5)? Busco el texto que lo diga.

2. Compensatorio por festivos en trabajo habitual. En el trabajo habitual en días de descanso obligatorio
   (CST arts. 179 a 183 y Ley 2466 de 2025, art. 14), ¿el trabajador que labora un FESTIVO (no solo un
   domingo) tiene derecho a un día de descanso compensatorio remunerado, además del recargo? ¿Hay
   concepto del Ministerio del Trabajo o sentencia de la Corte Suprema que lo diga expresamente?

3. Auxilio de transporte a tiempo parcial. ¿Existe norma o concepto del Ministerio del Trabajo sobre si el
   auxilio de transporte se paga completo, proporcional a los días laborados, o proporcional a la jornada
   cuando el trabajador tiene contrato a tiempo parcial o por horas? Incluye el decreto que fijó el auxilio
   de 2026.

4. Servicio doméstico: aportes del empleador. Confirma, con el texto de la ley, si el empleador de trabajador
   doméstico está o no obligado a aportar SENA e ICBF (Ley 21 de 1982, Ley 89 de 1988, Decreto 1072 de
   2015 art. 2.2.7.3.1.2) y si sí está obligado a la caja de compensación.

5. Servicio doméstico interno y auxilio de transporte. ¿El trabajador doméstico interno (que vive en la casa)
   tiene derecho al auxilio de transporte? Busca el concepto del Ministerio del Trabajo o la norma que lo
   excluya o lo incluya expresamente.

6. Recargo dominical y festivo del 75 %. La Ley 789 de 2002, art. 26, ¿desde qué fecha exacta rige el 75 %
   (Diario Oficial 45.046 del 27-dic-2002) y qué dice sobre los contratos vigentes antes de esa ley
   (fecha de transición, 1-abr-2003)? Cita el texto.

7. Semana que cruza el cambio de jornada (Ley 2101 de 2021, art. 3). La jornada baja de 44 a 42 h el
   15-jul-2026. Para la semana del 13 al 19 de julio de 2026, ¿hay norma o concepto que diga con qué límite
   semanal se calculan las horas extra? (el menor, el vigente el lunes, o proporcional por días).

8. Inicio del trabajo nocturno a las 7 p. m. (Ley 2466 de 2025, art. 10). La ley fue sancionada el
   25-jun-2025. ¿Desde qué día exacto rige el nuevo horario: 25 o 26 de diciembre de 2025? Busca cómo cuenta
   «seis meses» la Ley 4 de 1913, art. 59, y cualquier concepto del Ministerio que fije la fecha.

9. IBC mínimo a tiempo parcial. (a) Ley 100 de 1993 art. 18: el ingreso base de cotización no puede ser
   inferior a 1 SMMLV. (b) El Decreto 2616 de 2013 y la guía de la UGPP: ¿qué pasa si el trabajador a tiempo
   parcial labora los 30 días del mes o gana 1 SMMLV o más? (c) Ley 2466 de 2025, art. 34: ¿se reglamentó ya
   la cotización especial para micro y hogares? Dame el decreto o dime que sigue sin reglamentar.

10. Lecturas pendientes:
   a. Ley 1 de 1963, art. 7, en Función Pública (no la sentencia que la cita) y Ley 995 de 2005. Dame las URL.
   b. Decreto 1469 de 2025 (salario mínimo): el Consejo de Estado suspendió provisionalmente el decreto y
      el 9-jul-2026 se levantó la suspensión (exp. 11001-03-25-000-2026-00004-00). Dame el texto de la
      providencia y qué valor rige para 2026 (Decreto 0159 de 2026).
   c. Ley 2578 de 2026 (festivo de la Virgen de Chiquinquirá, desde el 2-jun-2026): estado de la demanda de
      constitucionalidad en la Corte Constitucional. ¿Vigente, suspendida o declarada inexequible?

Entrega al final una tabla resumen: punto, veredicto, URL.
```

## Resultado (2026-11-24)

Gemini respondió el mismo día. Su respuesta se tomó como **pista, no como prueba**: cada cita que cambia
un estado del YAML se releyó en la fuente oficial (lector web y navegador). En tres puntos Gemini se
equivocó (2, 4 y 6) y se dejó constancia.

| Punto | Gemini dijo | Lo que dice la fuente oficial (releída) | Efecto |
|---|---|---|---|
| 1. Divisor 210 h | No concluyente | Ley 2101, art. 4 (Función Pública): la reducción no baja «el valor de la hora ordinaria de trabajo»; no fija divisor. El Concepto 16177 de 2023 solo está en fuentes secundarias | `factor_divisor_hora_mensual` sigue por verificar (convención S1) |
| 2. Compensatorio por festivos | **Contradice** (el festivo no daría compensatorio) | **Error de Gemini.** Ficha de la Corte Suprema, SL3567-2019: los compensatorios «proceden cuando se labora un día de descanso obligatorio, esto es, un domingo o un festivo, sin importar si la labor en esos días era habitual o excepcional» | `compensatorio_incluye_festivos` **verificado** (sí, como ya hacía el motor). A3 resuelta |
| 3. Auxilio a tiempo parcial | Confirma (por días) | Decreto 1258 de 1959, art. 5, transcrito en los Conceptos 005171 y 033171 de 2026 de Función Pública: «se pagará únicamente en los días en que el trabajador preste sus servicios». Ninguna norma trata el tiempo parcial aparte. El 005171 trae además el Decreto 1470 de 2025 ($249.095) | `auxilio_transporte_tiempo_parcial` **verificado** (por días). A4 resuelta |
| 4. Doméstico: SENA, ICBF, caja | Confirma | **A medias.** La caja sí: Decreto 721 de 2013, arts. 1 y 2. SENA e ICBF: ningún texto leído excluye al hogar. La Ley 21 de 1982, art. 7, num. 4, obliga a quienes «ocupen uno o más trabajadores permanentes». La «unidad de explotación económica» que mencionó Gemini no aparece en los textos | `domestico_aportes_hogar` sigue **por verificar** (se mantiene la práctica) |
| 5. Interno y auxilio | «Contradice» (el interno no tiene auxilio) | Coincide con el motor: Corte Suprema, 30-jun-1989, citada en los Conceptos 066621 de 2023 y 005941 de 2024: «no hay lugar al auxilio si el empleado no lo necesita realmente, como por ejemplo cuando reside en el mismo sitio de trabajo» | `domestico_auxilio_interno` **verificado** (sin auxilio) |
| 6. 75 % dominical | Confirma, «sin régimen de excepción» | **Error de Gemini en la transición.** Ley 789, art. 26, par. 1 (Senado): el aplazamiento «hasta el 1o. de abril del año 2003» es solo «frente a los contratos celebrados antes de la vigencia de la presente ley» | Sigue por verificar (el motor no distingue la fecha del contrato); cita actualizada |
| 7. Semana 13 al 19-jul-2026 | No encontrado | — | A1: **el autor confirma el menor límite** |
| 8. Nocturno 7 p. m. | 26-dic-2025 | Ley 4 de 1913 (Función Pública): art. 59 (los plazos terminan a la medianoche del último día) y art. 60 (los derechos nacen a esa medianoche). «Mismo número» no está en el art. 59 (es del Código Civil, art. 67) | A2: **el autor elige el 26-dic-2025**. `inicio_nocturno` desde 2025-12-26 |
| 9. IBC tiempo parcial | Confirma; decía que el art. 34 de la Ley 2466 era de aprendices | El art. 34 **sí** es «Medidas de formalización y aportes a la Seguridad Social en Microempresas y hogares» (releído). Para el servicio doméstico, art. 33, par. 1. No se halló decreto que los reglamente | A5 resuelta (Decreto 2616 de 2013, ya leído). D8 sigue sin modelar |
| 10a. Ley 1 de 1963 y Ley 995 de 2005 | URL de la Ley 995 | Ley 995 releída en Función Pública (`norma.php?i=18192`), coincide. La Ley 1 de 1963 no tiene ficha propia | URL de `vacaciones_compensacion_proporcional` cambiada a Función Pública |
| 10b. Decreto 1469 y Decreto 0159 | No concluyente | La Cancillería responde 403 al lector; no se leyó | Sin cambio (el valor de 2026 es el mismo) |
| 10c. Ley 2578 (festivo) | Vigente, demandas en trámite | Secretaría de la Corte: D0017691, rechazo de la demanda (A-1437/26) y súplica con ponencia aprobada el 14-oct-2026; D0017692, sin sentencia | Sigue vigente; nota actualizada |

**Resultado:** 59 de 63 versiones de reglas verificadas (eran 56). No hay decisiones del autor abiertas.
