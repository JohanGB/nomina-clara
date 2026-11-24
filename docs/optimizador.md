# Optimizador de turnos

`nomina_clara.optimizador` arma un cuadro de turnos que **cubre la demanda, cumple la ley y paga lo
menos posible en recargos y horas extra**. Programación entera con PuLP 3.3 y el solucionador CBC
(gratuitos, CPU). Las decisiones de diseño están en `decisiones.md` (D-O1 a D-O5).

## Uso

```python
import datetime as dt
from nomina_clara.optimizador import Plantilla, Problema, Trabajador, demanda_por_horas, optimizar

lunes = dt.date(2026, 11, 9)
plantillas = [Plantilla("M", 6, 8), Plantilla("T", 14, 8), Plantilla("N", 22, 8)]
trabajadores = [Trabajador("Persona 1", 1_750_905), Trabajador("Persona 2", 1_750_905, no_disponible={lunes}),
                Trabajador("Persona 3", 1_000_518, jornada_semanal_pactada=24)]   # tiempo parcial
demanda = demanda_por_horas(lunes, 2, {h: 1 for h in range(6, 22)},             # entre semana
                            {h: 1 for h in range(8, 20)})                         # fin de semana y festivos
pr = Problema(lunes, 2, plantillas, trabajadores, demanda)
s = optimizar(pr)
print(s.estado, s.costo_motor, s.alertas)    # alertas vacías = el motor no encontró fallas
print(s.cuadro(pr.dias))
```

Demostración y medición: `python -m nomina_clara.optimizador 16 4` (16 trabajadores, 4 semanas).

## Qué garantiza y cómo se comprueba

| Garantía | Regla (YAML) | Comprobación con el motor |
|---|---|---|
| Un turno por día, sin solapes | — | `validar_turnos` |
| Máximo 8 + 2 h por día calendario | `jornada_maxima_diaria`, `tope_horas_extra` | `alertas_legales` |
| Máximo límite semanal + 12 h extra | `jornada_maxima_semanal`, `tope_horas_extra` | `alertas_legales` |
| Sectores de seguridad y salud sin topes | `tope_horas_extra.sectores_exceptuados` | `alertas_legales` (nota) |
| 24 h de descanso continuo por semana | `descanso_semanal_minimo_horas` | `alertas_descanso_semanal` |
| Compensatorio en la semana siguiente | `compensatorio_plazo`, `compensatorio_incluye_festivos` | `descanso_compensatorio` |
| Costo = recargos y extras del motor | todas las de `liquidar_turnos` | `costo_con_motor` = `costo_modelo` |

Pruebas (`tests/test_optimizador.py`):
- seis casos aleatorios con semilla fija (1 o 2 semanas, 5 a 7 personas, tiempo parcial y sector salud):
  el motor no encuentra ninguna falla y el costo del modelo es el del motor;
- un caso pequeño (viernes a domingo, dos personas, una de 8 h semanales, horas nocturnas, dominicales y
  extra) en el que el optimizador llega al mismo costo que la **fuerza bruta** (enumera todos los cuadros
  de cada persona, los valida y valora con el motor y combina los que cubren la demanda);
- casos sin solución por tope diario, tope semanal y compensatorio, y el sector exceptuado que sí la tiene.

## Tiempo de cómputo

Portátil de referencia: Intel Core i3-1115G4, **7,8 GB de RAM**, Windows 11, Python 3.11.9, PuLP 3.3.0
(CBC incluido). Caso `ejemplo()`: tres turnos de 8 h, demanda de 6:00 a 22:00 entre semana (2 personas
de 10 a 14) y de 8:00 a 20:00 en fin de semana y festivos; desde el lunes 9-nov-2026 (incluye el
domingo 15 y el festivo 16).

| Trabajadores | Semanas | Variables | Restricciones | Solución (CBC) | De punta a punta* |
|---:|---:|---:|---:|---:|---:|
| 6 | 2 | 2.646 | 1.734 | 0,8 s | 10,3 s |
| 8 | 4 | 7.136 | 4.612 | 1,7 s | — |
| 12 | 4 | 10.704 | 6.712 | 2,3 s | — |
| 16 | 4 | 14.272 | 8.812 | 4,3 s | 12,1 s |

\* Incluye arrancar Python, calcular las tablas de costo con el motor (minuto a minuto) y verificar el
cuadro con el motor. Medido el 2026-11-24.

## Límites

- Plantillas de horas enteras (inicio y duración); la demanda va por franjas de una hora.
- Descanso semanal conservador (un día calendario libre; D-O3).
- No modela la jornada de 36 h del art. 20 lit. c) de la Ley 50, la jornada flexible por acuerdo ni
  preferencias de los trabajadores (equidad, turnos seguidos). Se pueden agregar como restricciones.
- El costo no incluye aportes ni prestaciones sobre los recargos (no cambian el óptimo; D-O5).
