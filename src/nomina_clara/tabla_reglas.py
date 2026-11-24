"""Tabla de reglas en Markdown, generada desde reglas/parametros.yaml.

    python -m nomina_clara.tabla_reglas            # tabla completa (docs/verificacion_reglas.md)
    python -m nomina_clara.tabla_reglas --resumen  # conteo y una fila por regla (README)

Así la documentación no se desfasa del YAML: el YAML es la única fuente.
"""
from __future__ import annotations

import sys

from .reglas_motor import _cargar, nombres_reglas, versiones


def _valor(v) -> str:
    if isinstance(v, dict):
        partes = []
        for k, x in v.items():
            if isinstance(x, (dict, list)):
                partes.append(f"{k}: …")
            else:
                partes.append(f"{k}: {x}")
        texto = "; ".join(partes)
        return texto if len(texto) <= 70 else texto[:67] + "…"
    if isinstance(v, list):
        return ", ".join(str(x) for x in v)
    return str(v)


def _celda(t) -> str:
    return str(t or "").replace("|", "/").replace("\n", " ").strip()


def conteo() -> tuple[int, int]:
    tot = ver = 0
    for n in nombres_reglas():
        for r in versiones(n):
            tot += 1
            ver += r.verificada
    return ver, tot


def tabla_completa() -> str:
    crudo = _cargar()
    filas = ["| Regla | Desde | Valor | Norma | Estado | Consulta | Cita o motivo |",
             "|---|---|---|---|---|---|---|"]
    for n in nombres_reglas():
        por_desde = {r["desde"]: r for r in crudo[n]}
        for r in versiones(n):
            extra = por_desde[r.desde]
            if r.verificada:
                cita = f"[texto]({r.url}) «{_celda(r.cita_textual)}»" if r.cita_textual else f"[texto]({r.url}) (paráfrasis)"
            else:
                cita = "Pendiente: " + _celda(extra.get("motivo_pendiente") or r.nota)
            estado = "**verificado**" if r.verificada else "por verificar"
            filas.append(f"| `{n}` | {r.desde} | {_celda(_valor(r.valor))} | {_celda(r.norma or r.fuente)} | "
                         f"{estado} | {r.consultado or '—'} | {cita} |")
    return "\n".join(filas)


def tabla_resumen() -> str:
    filas = ["| Regla | Versiones | Verificadas | Vigente hoy |", "|---|---|---|---|"]
    for n in nombres_reglas():
        vs = versiones(n)
        ult = vs[-1]
        filas.append(f"| `{n}` | {len(vs)} | {sum(v.verificada for v in vs)} | "
                     f"{_celda(_valor(ult.valor))} ({'verificado' if ult.verificada else 'por verificar'}) |")
    return "\n".join(filas)


def main(argv: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ver, tot = conteo()
    print(f"**{ver} de {tot}** versiones de reglas verificadas contra el texto oficial.\n")
    print(tabla_resumen() if "--resumen" in argv else tabla_completa())


if __name__ == "__main__":
    main(sys.argv[1:])
