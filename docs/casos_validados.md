# Casos validados a mano

Casos **construidos** (no son desprendibles reales; las personas son códigos). Cada uno se calculó a
mano con la ley y se comparó con el motor en `tests/test_casos_validados.py`: **10 de 10 coinciden**
(al centavo). Tres cifras dan exactamente medio centavo; el motor las redondea en coma flotante hacia
abajo y así quedan escritas aquí (casos 5, 7 y 10).

Al comparar aparecieron **tres deslices en el cálculo a mano**, ninguno en el motor: la prima del
caso 9 se había escrito 874.648,61 y la cuenta correcta es 2.249.095 × 140 / 360 = 874.648,06; en los
casos 5 y 10 se habían redondeado hacia arriba medios centavos y sumas parciales. Se corrigieron aquí.
Ningún caso obligó a cambiar el motor.

**Datos comunes (noviembre de 2026):** SMMLV 1.750.905 (Decreto 1469 de 2025); auxilio de transporte
249.095 (Decreto 1470 de 2025); jornada máxima 42 h desde el 15-jul-2026 (Ley 2101 de 2021); valor
hora = salario / (42 × 5) = 1.750.905 / 210 = **8.337,642857**; nocturno desde las 19:00 (Ley 2466 de
2025, art. 10); recargo nocturno 35 %; extra diurna 25 % y nocturna 75 % **más la hora completa**
(C11); dominical y festivo 90 % (Ley 2466, art. 14, desde el 1-jul-2026); 15 y 16 de noviembre de
2026 son domingo y lunes festivo. Cada valor del motor sale del YAML con su cita: el motor no tiene
cifras legales escritas en Python.

## 1. Rotativo: vigilante, semana del 9 al 15 de noviembre

Turnos de 12 h: lun 6-18, mar 6-18, mié 18 a jue 6, sáb 18 a dom 6, dom 18 a lun festivo 6.

| Tramo | Horas | Acumulado semana | Clase | Factor |
|---|---:|---:|---|---:|
| lun 6-18, mar 6-18 | 24 | 24 | ordinaria diurna | 0 |
| mié 18-19 | 1 | 25 | ordinaria diurna | 0 |
| mié 19-24, jue 0-6 | 11 | 36 | ordinaria nocturna | 0,35 |
| sáb 18-19 | 1 | 37 | ordinaria diurna | 0 |
| sáb 19-24 | 5 | **42** (límite) | ordinaria nocturna | 0,35 |
| dom 0-6 | 6 | 48 | extra nocturna dominical | 1 + 0,75 + 0,90 = 2,65 |
| dom 18-19 | 1 | 49 | extra diurna dominical | 1 + 0,25 + 0,90 = 2,15 |
| dom 19-24 | 5 | 54 | extra nocturna dominical | 2,65 |
| lun 16 0-6 (semana nueva) | 6 | 6 | ordinaria nocturna festiva | 0,35 + 0,90 = 1,25 |

- Ordinaria nocturna: 16 h × 0,35 × 8.337,642857 = **46.690,80**
- Extra nocturna dominical: 11 h × 2,65 × 8.337,642857 = **243.042,29**
- Extra diurna dominical: 1 h × 2,15 × 8.337,642857 = **17.925,93**
- Ordinaria nocturna festiva: 6 h × 1,25 × 8.337,642857 = **62.532,32**
- **Total además del salario: 370.191,34.** Son 54 − 42 = 12 h extra a la semana. Vigilancia es sector
  exceptuado de los topes; en otro sector, el lunes, el martes y el domingo (12 h en el día calendario) pasarían del tope
  de 8 + 2 h diarias y el motor daría tres alertas.

## 2. Por horas: tiempo parcial de 24 h semanales

Salario 1.750.905 × 24 / 42 = 1.000.517,14 (mínimo proporcional, CST art. 147). Valor hora con la
jornada pactada: 1.000.517,14 / (24 × 5) = 8.337,642857. Turnos lun a jue de 8:00 a 16:00 = 32 h.
El límite de la semana es la jornada pactada (24 h): las 8 h del jueves son extra diurna.
8 × 1,25 × 8.337,642857 = **83.376,43**.

## 3. Servicio doméstico interno: extra solo por día

Lun 9 a sáb 14, de 6:00 a 17:00 = 11 h diarias (66 h a la semana). La interna está excluida de la
jornada máxima (CST art. 162) pero no puede pasar de 10 h al día (C-372 de 1998): 1 h extra diaria.
6 h × 1,25 × 8.337,642857 = **62.532,32**. Las 66 h semanales no generan extra adicional. (Una
externa con los mismos turnos tendría 66 − 42 = 24 h extra).

## 4. Servicio doméstico externo: costo mensual del hogar

Salario mínimo; hogar con una sola trabajadora (sin exoneración de salud); dotación 150.000 por entrega.

| Rubro | Cálculo | Valor |
|---|---|---:|
| Salario | | 1.750.905,00 |
| Auxilio de transporte | | 249.095,00 |
| Salud empleador | 8,5 % × 1.750.905 | 148.826,93 |
| Pensión empleador | 12 % × 1.750.905 | 210.108,60 |
| ARL clase I | 0,522 % × 1.750.905 | 9.139,72 |
| Caja de compensación | 4 % × 1.750.905 | 70.036,20 |
| ICBF y SENA | el hogar no aporta (por verificar) | 0 |
| Cesantías | 2.000.000 × 30 / 360 | 166.666,67 |
| Intereses de cesantías | 12 % × 166.666,67 | 20.000,00 |
| Prima (Ley 1788 de 2016) | 2.000.000 × 30 / 360 | 166.666,67 |
| Vacaciones | 1.750.905 × 15 / 360 | 72.954,38 |
| Dotación | 150.000 × 3 / 12 | 37.500,00 |
| **Total** | | **2.901.899,17** |

## 5. Aprendiz en fase lectiva (Ley 2466 de 2025)

Apoyo 75 % × 1.750.905 = 1.313.178,75. Salud 12,5 % sobre 1 SMMLV, toda a cargo de la empresa =
218.863,125 → 218.863,12. ARL I 0,522 % × 1.750.905 = 9.139,72. Sin pensión, prestaciones, auxilio ni
parafiscales. **Total 1.541.181,59.**

## 6. Aprendiz en fase práctica

Apoyo 100 % = 1.750.905; desde la Ley 2466 tiene todas las prestaciones y los parafiscales, con la
exoneración del art. 114-1 (Decreto 1072, art. 2.2.6.3.3.6). Auxilio 249.095; salud 0 (exonerado);
pensión 210.108,60; ARL 9.139,72; caja 70.036,20; ICBF y SENA 0 (exonerado); cesantías 166.666,67;
intereses 20.000; prima 166.666,67; vacaciones 72.954,38. **Total 2.715.572,24**, igual al de un
trabajador de salario mínimo.

## 7. Salario integral: costo mensual en el mínimo

Mínimo integral 13 × 1.750.905 = 22.761.765. IBC 70 % = 15.933.235,50 (menor que 25 SMMLV).

| Rubro | Cálculo | Valor |
|---|---|---:|
| Salario integral | | 22.761.765,00 |
| Salud | 8,5 % × 15.933.235,50 (sin exoneración: más de 10 SMMLV) | 1.354.325,02 |
| Pensión | 12 % × 15.933.235,50 | 1.911.988,26 |
| ARL I | 0,522 % × 15.933.235,50 | 83.171,49 |
| Caja | 4 % × 15.933.235,50 | 637.329,42 |
| ICBF | 3 % × 15.933.235,50 = 477.997,065 | 477.997,06 |
| SENA | 2 % × 15.933.235,50 | 318.664,71 |
| Vacaciones | 22.761.765 × 15 / 360 | 948.406,88 |
| Cesantías, intereses y prima | compensadas en el factor prestacional | 0 |
| **Total** | | **28.493.647,84** |

El ICBF da exactamente medio centavo (477.997,065); en coma flotante el motor lo redondea a ,06. Por
eso el total es ,84 y no ,85.

## 8. Liquidación con salario integral

Ingreso 1-ene-2025, retiro 30-jun-2026, despido sin justa causa, 30.000.000. Días (año de 360) = 540.
Vacaciones 15 × 540 / 360 = 22,5 días × 1.000.000 = 22.500.000. Indemnización (salario de 10 SMMLV o
más): 20 días el primer año + 15 × 180 / 360 = 27,5 días × 1.000.000 = 27.500.000. Sin cesantías,
intereses ni prima. **Total 50.000.000.**

## 9. Liquidación ordinaria con despido sin justa causa

Ingreso 1-feb-2025, retiro 20-nov-2026, indefinido, 2.000.000 (menos de 2 SMMLV: el auxilio entra en
la base de cesantías y prima), sin vacaciones disfrutadas. Base con auxilio = 2.249.095.

| Rubro | Cálculo | Valor |
|---|---|---:|
| Días de servicio | 360 + 9 × 30 + 19 + 1 | 650 |
| Cesantías (1-ene a 20-nov: 320 días) | 2.249.095 × 320 / 360 | 1.999.195,56 |
| Intereses | 1.999.195,56 × 12 % × 320 / 360 | 213.247,53 |
| Prima (1-jul a 20-nov: 140 días) | 2.249.095 × 140 / 360 | 874.648,06 |
| Vacaciones | 15 × 650 / 360 = 27,08 días × 66.666,67 | 1.805.555,56 |
| Indemnización (menos de 10 SMMLV) | 30 + 20 × 290 / 360 = 46,11 días × 66.666,67 | 3.074.074,07 |
| **Total** | | **7.966.720,78** |

## 10. Quincena del trabajador: «¿me pagaron bien?»

Salario 1.750.905, quincena del 1 al 15 de noviembre de 2026, 10 h nocturnas, 8 h diurnas en domingo o
festivo, 4 h extra diurnas; recibió 1.000.000.

- Salario 1.750.905 × 15 / 30 = 875.452,50; auxilio 249.095 × 15 / 30 = 124.547,50.
- Nocturnas 10 × 0,35 × 8.337,642857 = 29.181,75; dominicales 8 × 0,90 × 8.337,642857 = 60.031,03;
  extra 4 × 1,25 × 8.337,642857 = 41.688,21. Devengado (suma de los cinco renglones) 1.130.900,99.
- IBC = 875.452,50 + 130.900,99 = 1.006.353,49; salud 4 % = 40.254,14; pensión 4 % = 40.254,14.
- **Neto mínimo 1.050.392,71**: le faltarían 50.392,71 (la página muestra «Faltarían 50.393»).
