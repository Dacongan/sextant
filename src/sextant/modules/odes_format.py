"""Cómo se muestran los resultados de odes.py: la tabla de pasos de cada método numérico.

Las soluciones de solve_ode() son ecuaciones de SymPy: las muestra format.py.
"""

from types import SimpleNamespace

from sextant.format import columns, number
from sextant.i18n import tr


def _cell(value) -> str:
    return "" if value is None else number(value)


def _table(r: SimpleNamespace) -> str:
    header = ["n", f"{r.x}ₙ", "yₙ", *r.k_names]
    if r.rows[0][4] is not None:
        header.append("solve_ivp")
    if r.exact is not None:
        header.append(tr("exacta"))
    if r.error_against:
        header.append("error")
    rows = [header]
    for n, x, y, ks, ivp, exact, error in r.rows:
        row = [str(n), number(x), number(y)]
        row += [_cell(k) for k in ks] + [""] * (len(r.k_names) - len(ks))
        if ivp is not None:
            row.append(number(ivp))
        if r.exact is not None:
            row.append(number(exact))
        if r.error_against:
            row.append(number(error))
        rows.append(row)

    last = r.rows[-1]
    lines = [tr("{} · y' = {} · y({}) = {} · h = {} · {} pasos",
                r.method, r.f, number(r.x0), number(r.y0), number(r.h), r.n), columns(rows, right=True)]
    summary = f"y({number(last[1])}) = {number(last[2])}"
    if r.error_against:
        summary += tr("   error frente a {} = {}", r.error_against, number(last[6]))
    lines.append(summary)
    if r.exact is not None:
        lines.append(tr("Solución exacta: y = {}", r.exact))
    else:
        lines.append(tr("Sin solución exacta (dsolve no la encuentra): se compara con solve_ivp"))
    return "\n".join(lines)


def _system_table(r: SimpleNamespace) -> str:
    """Tabla de un sistema: una fila por incógnita en cada paso, con sus k."""
    header = ["n", f"{r.x}ₙ", "", tr("valor"), *r.k_names]
    if r.rows[0][4] is not None:
        header.append("solve_ivp")
    if r.exact is not None:
        header.append(tr("exacta"))
    if r.error_against:
        header.append("error")
    rows = [header]
    for n, x, ys, ks, ivp, exact, error in r.rows:
        for i, name in enumerate(r.names):
            row = [str(n), number(x)] if i == 0 else ["", ""]
            row += [name, number(ys[i])]
            row += [number(k[i]) for k in ks] + [""] * (len(r.k_names) - len(ks))
            if ivp is not None:
                row.append(number(ivp[i]))
            if r.exact is not None:
                row.append(number(exact[i]))
            if r.error_against:
                row.append(number(error[i]))
            rows.append(row)

    start = ", ".join(f"{name}({number(r.x0)}) = {number(v)}" for name, v in zip(r.names, r.y0))
    lines = [tr("{} · sistema de {} ecuaciones · h = {} · {} pasos",
                r.method, len(r.names), number(r.h), r.n)]
    if r.change:
        lines.append(tr("Paso a sistema: {}", r.change))
    lines += [f"  {name}' = {f}" for name, f in zip(r.names, r.functions)]
    lines += [start, columns(rows, right=True)]
    last = r.rows[-1]
    for i, name in enumerate(r.names):
        summary = f"{name}({number(last[1])}) = {number(last[2][i])}"
        if r.error_against:
            summary += tr("   error frente a {} = {}", r.error_against, number(last[6][i]))
        lines.append(summary)
    if r.exact is not None:
        lines.append(tr("Solución exacta: ") + ", ".join(
            f"{name} = {e}" for name, e in zip(r.names, r.exact)))
    else:
        lines.append(tr("Sin solución exacta (solo se busca si el sistema es lineal de "
                        "coeficientes constantes): se compara con solve_ivp"))
    return "\n".join(lines)


def format_result(value) -> str | None:
    """Tabla de un método numérico; None si el valor no es de odes.py."""
    if isinstance(value, SimpleNamespace) and hasattr(value, "method"):
        return _system_table(value) if getattr(value, "system", False) else _table(value)
    return None
