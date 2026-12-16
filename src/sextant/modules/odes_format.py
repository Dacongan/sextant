"""Cómo se muestran los resultados de odes.py: la tabla de pasos de cada método numérico.

Las soluciones de solve_ode() son ecuaciones de SymPy: las muestra format.py.
"""

from types import SimpleNamespace

from sextant.format import columns, number


def _cell(value) -> str:
    return "" if value is None else number(value)


def _table(r: SimpleNamespace) -> str:
    header = ["n", f"{r.x}ₙ", "yₙ", *r.k_names]
    if r.rows[0][4] is not None:
        header.append("solve_ivp")
    if r.exact is not None:
        header.append("exacta")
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
    lines = [f"{r.method} · y' = {r.f} · y({number(r.x0)}) = {number(r.y0)} · h = {number(r.h)} · "
             f"{r.n} pasos", columns(rows, right=True)]
    summary = f"y({number(last[1])}) = {number(last[2])}"
    if r.error_against:
        summary += f"   error frente a {r.error_against} = {number(last[6])}"
    lines.append(summary)
    if r.exact is not None:
        lines.append(f"Solución exacta: y = {r.exact}")
    else:
        lines.append("Sin solución exacta (dsolve no la encuentra): se compara con solve_ivp")
    return "\n".join(lines)


def format_result(value) -> str | None:
    """Tabla de un método numérico; None si el valor no es de odes.py."""
    if isinstance(value, SimpleNamespace) and hasattr(value, "method"):
        return _table(value)
    return None
