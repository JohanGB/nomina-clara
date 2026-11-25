# Casos no modelados: qué calcula hoy el motor

**Actualización (v1.1, mismo día):** los casos **2a, 2b y 5 ya están modelados** (decisiones D-T1 a D-T4):
el día de descanso pactado (`dia_descanso`) y la retención en la fuente (veredicto «revisar»). Sus pruebas
pasaron a `tests/test_descanso_y_retencion.py`. Siguen sin modelar los casos 1, 3 y 4.

Sondeo del 2026-11-24 sobre los cinco casos de la decisión D8 ([decisiones.md](decisiones.md)). Cada uno
tiene una prueba en `tests/test_no_modelado.py` con el resultado que pide la ley, marcada
`xfail(strict=True)`: hoy falla a propósito, y cuando alguien lo modele pytest avisará para quitar la marca.
Montos de noviembre de 2026 (SMMLV 1.750.905, valor hora 8.337,64, dominical 90 %).

| # | Caso | Texto leído | Ley | Motor hoy | Diferencia y a quién afecta |
|---|---|---|---|---|---|
| 1 | Turnos sucesivos de 6 h y 36 h a la semana (martes a domingo, 00:00 a 06:00) | CST art. 161, lit. d (Senado, 2026-11-24): «no habrá lugar a recargo nocturno ni al previsto para el trabajo dominical o festivo» | 0 de recargos | **150.077,57** (nocturno 105.054,30 + dominical 45.023,27) | El motor cobra de más al empleador 150.078 por semana. La vista del trabajador le diría que le deben eso |
| 2a | Descanso pactado el miércoles; trabaja el domingo 8:00 a 15:00 | CST art. 179, par. 3 (Ley 2466, art. 14): el día pactado reemplaza al domingo | 0 | **52.527,15** | El motor cobra de más 52.527 por domingo |
| 2b | Mismo contrato; trabaja el miércoles 8:00 a 15:00 | Ídem | 7 h × 90 % = 52.527,13 | **0** | **El motor paga de menos** 52.527 por cada día de descanso pactado trabajado. Es el caso más delicado |
| 3 | Empleador acogido al 100 % dominical; domingo 15-nov-2026, 8:00 a 15:00 | CST art. 179, parágrafo transitorio: «sin perjuicio de que ... el empleador se acoja al recargo del 100%» | 58.363,50 | **52.527,15** (90 %) | Paga de menos 5.836 por domingo, frente a lo que prometió ese empleador |
| 4 | Microempresa u hogar; tiempo parcial de 21 h los 30 días del mes | Ley 2466, art. 34: «podrán realizar pagos a la seguridad social a tiempo parcial» (sin reglamentación conocida) | Sin cifra: falta el reglamento | Cotiza el mes completo con IBC de 1 SMMLV (Decreto 2616): costo 1.648.980, sin aviso | Ninguna cifra es incorrecta según la regla vigente. Falta avisar que puede haber otra vía |
| 5 | Vista del trabajador: 15.000.000 al mes, segunda quincena, le pagan el neto menos la retención | ET arts. 383 y 206 (tabla tomada de memoria, **no leída**) y UVT 2026 = 52.374 (verificada) | Retención ≈ 595.000 en la quincena: el pago está bien | **«Faltarían 595.000»** (veredicto «falta») | **Error visible**: la página le dice a la persona que le pagaron mal. Hoy solo hay una nota de que no se calcula la retención |

## Orden sugerido (escrito antes de modelar 2 y 5)

1. **Caso 5.** Es el único que produce un mensaje equivocado en pantalla. Arreglo mínimo: si el salario
   pasa del umbral de retención, no declarar «falta» por una diferencia menor que la retención estimada.
   El arreglo completo calcula la retención, y para eso hay que leer el art. 383 del ET en el texto
   oficial y poner sus reglas en el YAML.
2. **Caso 2b.** Paga de menos. Requiere un dato nuevo por persona (el día de descanso pactado) en la
   plantilla del cuadro y en `liquidar_turnos`.
3. **Casos 1, 2a y 3.** Son opciones del contrato (`turnos_sucesivos_36h`, `dia_descanso`,
   `recargo_dominical_pleno`). Cada una es una regla del YAML y un parámetro.
4. **Caso 4.** Basta un aviso hasta que salga el reglamento.
