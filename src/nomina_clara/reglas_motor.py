"""Carga de reglas versionadas por fecha de vigencia.

Cada consulta devuelve el valor y la regla completa (fuente, estado y campos de
trazabilidad: norma, artículo, URL del texto oficial, fecha de consulta y cita
textual), para que cada peso calculado pueda citar de dónde salió.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import holidays
import yaml

RUTA = Path(__file__).parent / "reglas" / "parametros.yaml"

ESTADOS_VALIDOS = {"verificado", "por_verificar"}


@dataclass(frozen=True)
class Regla:
    nombre: str
    valor: Any
    desde: dt.date
    fuente: str
    estado: str
    # Campos de trazabilidad (v0.2). Opcionales para no romper la API de v0.1.
    norma: str | None = None
    articulo: str | None = None
    url: str | None = None
    consultado: dt.date | None = None
    cita_textual: str | None = None
    nota: str | None = None

    @property
    def verificada(self) -> bool:
        return self.estado == "verificado"

    def cita(self) -> str:
        """Cita corta: valor, vigencia, fuente y estado (con fecha de consulta si se verificó)."""
        v = "tabla" if isinstance(self.valor, (dict, list)) else self.valor
        estado = self.estado
        if self.verificada and self.consultado:
            estado = f"verificado {self.consultado}"
        return f"{self.nombre}={v} (desde {self.desde}; {self.fuente}; {estado})"

    def cita_completa(self) -> str:
        """Cita larga con URL del texto oficial y fragmento literal, para informes."""
        partes = [self.cita()]
        if self.url:
            partes.append(f"texto oficial: {self.url}")
        if self.cita_textual:
            partes.append(f'"{self.cita_textual}"')
        return " | ".join(partes)


@lru_cache(maxsize=1)
def _cargar() -> dict:
    with open(RUTA, encoding="utf-8") as f:
        datos = yaml.safe_load(f)
    for nombre, versiones in datos.items():
        for r in versiones:
            if r.get("estado") not in ESTADOS_VALIDOS:
                raise ValueError(f"Regla '{nombre}' desde {r.get('desde')}: estado inválido {r.get('estado')!r}")
            if r["estado"] == "verificado" and not (r.get("url") and r.get("consultado")):
                raise ValueError(f"Regla '{nombre}' desde {r['desde']}: 'verificado' exige url y consultado")
    return datos


def nombres_reglas() -> list[str]:
    return sorted(_cargar())


def versiones(nombre: str) -> list[Regla]:
    """Todas las versiones de una regla, ordenadas por fecha de vigencia."""
    return list(_versiones(nombre))


@lru_cache(maxsize=128)
def _versiones(nombre: str) -> tuple[Regla, ...]:
    if nombre not in _cargar():
        raise KeyError(f"No existe la regla '{nombre}' en {RUTA.name}")
    return tuple(_a_regla(nombre, r) for r in sorted(_cargar()[nombre], key=lambda r: r["desde"]))


def _a_regla(nombre: str, r: dict) -> Regla:
    return Regla(
        nombre, r["valor"], r["desde"], r["fuente"], r["estado"],
        norma=r.get("norma"), articulo=r.get("articulo"), url=r.get("url"),
        consultado=r.get("consultado"), cita_textual=r.get("cita_textual"), nota=r.get("nota"),
    )


def campo_extra(nombre: str, fecha: dt.date, clave: str, defecto: Any = None) -> Any:
    """Campo adicional de la versión vigente (p. ej. `fuentes_por_rubro`), leído tal cual del YAML."""
    vigente = regla(nombre, fecha)
    for r in _cargar()[nombre]:
        if r["desde"] == vigente.desde:
            return r.get(clave, defecto)
    return defecto


def regla(nombre: str, fecha: dt.date) -> Regla:
    """Devuelve la regla vigente para `nombre` en `fecha`."""
    if isinstance(fecha, dt.datetime):
        fecha = fecha.date()
    return _regla(nombre, fecha)


@lru_cache(maxsize=8192)
def _regla(nombre: str, fecha: dt.date) -> Regla:
    vigente = None
    for r in _versiones(nombre):
        if r.desde <= fecha:
            vigente = r
    if vigente is None:
        raise ValueError(f"No hay regla '{nombre}' vigente en {fecha}")
    return vigente


def aviso_valores_anuales(fecha: dt.date) -> list[str]:
    """Avisa si el salario mínimo o el auxilio de transporte del año de `fecha` aún no están en las reglas.

    Se fijan por decreto cada año. Sin este aviso, el 1 de enero el motor seguiría con los del año
    anterior, citados como verificados. Lista vacía si todo está al día.
    """
    viejas = [(texto, regla(nombre, fecha).desde.year)
              for nombre, texto in (("salario_minimo", "el salario mínimo"),
                                    ("auxilio_transporte", "el auxilio de transporte"))
              if regla(nombre, fecha).desde.year < fecha.year]
    if not viejas:
        return []
    cuales = " y ".join(texto for texto, _ in viejas)
    return [f"ATENCIÓN: las reglas aún no tienen {cuales} de {fecha.year}. Se usó el valor de {viejas[0][1]}, así que "
            "este resultado no es definitivo: compárelo con el decreto del año."]


@lru_cache(maxsize=32)
def _festivos(anio: int) -> dict[dt.date, str]:
    """Festivos de Colombia (Ley 51 de 1983, traslado a lunes) según la librería `holidays`,
    ajustados por las reglas del YAML (p. ej. excluir la Virgen de Chiquinquirá)."""
    base = dict(holidays.CO(years=anio, language="es").items())   # nombres en español en todo sistema
    try:
        incluir_chiq = regla("festivo_virgen_chiquinquira", dt.date(anio, 12, 31)).valor
    except ValueError:
        incluir_chiq = True  # años anteriores a la regla: la librería no lo incluye
    if not incluir_chiq:
        base = {d: n for d, n in base.items() if "Chiquinquir" not in n}
    return base


def es_festivo(fecha: dt.date) -> bool:
    return fecha in _festivos(fecha.year)


def nombre_festivo(fecha: dt.date) -> str | None:
    return _festivos(fecha.year).get(fecha)


def es_dominical_o_festivo(fecha: dt.date) -> bool:
    return fecha.weekday() == 6 or es_festivo(fecha)


DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")


def validar_dia_descanso(dia_descanso: int | None, fecha: dt.date) -> None:
    """Error si `dia_descanso` (0 = lunes ... 6 = domingo) no se podía pactar en `fecha`
    (regla `dia_descanso_pactado`: sábado o domingo desde la Ley 789 de 2002; cualquiera desde la
    Ley 2466 de 2025). None = no pactado (descansa el domingo)."""
    if dia_descanso is None:
        return
    if dia_descanso not in range(7):
        raise ValueError("dia_descanso va de 0 (lunes) a 6 (domingo)")
    try:
        r = regla("dia_descanso_pactado", fecha)
    except ValueError:
        raise ValueError(f"En {fecha} la ley no permitía pactar un día de descanso distinto al domingo") from None
    if dia_descanso not in r.valor:
        permitidos = " o ".join(DIAS_SEMANA[d] for d in r.valor)
        raise ValueError(f"En {fecha} solo se podía pactar como descanso el {permitidos}, no el "
                         f"{DIAS_SEMANA[dia_descanso]} [{r.cita()}]")


def es_dia_descanso_obligatorio(fecha: dt.date, dia_descanso: int | None = None) -> bool:
    """Festivo, o el día de descanso semanal: el domingo, o el día pactado por escrito (CST art. 179,
    par. 3). Con día pactado, el domingo que no es festivo es un día ordinario."""
    return es_festivo(fecha) or fecha.weekday() == (6 if dia_descanso is None else dia_descanso)
