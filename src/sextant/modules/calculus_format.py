"""Cómo se muestran los resultados de calculus.py: integrales definidas y tablas de las reglas.

Las primitivas, derivadas y límites son expresiones de SymPy: las muestra format.py.
"""

from types import SimpleNamespace

from sextant.format import cell, columns, number


NO_VALUE = "No tiene valor: la integral no converge en ese intervalo"


def _bound(value) -> str:
    """Extremo de la integral: 0, pi, ∞, -∞..."""
    return str(value).replace("oo", "∞")


def _definite(r: SimpleNamespace) -> str:
    from sextant.format import format_result

    lines = [f"∫ {r.integrand} d{r.var} de {_bound(r.a)} a {_bound(r.b)}"]
    if r.exact is not None and r.exact.is_infinite:
        lines.append(f"{_bound(r.exact)}  (la integral diverge)")
    elif r.exact is not None and str(r.exact) == "nan":
        lines.append(NO_VALUE)
    elif r.exact is not None:
        lines.append(format_result(r.exact))
    else:
        lines.append(f"≈ {number(r.value)}  (error estimado de quad: {number(r.quad_error)})")
        lines.append(f"Aviso: {r.warning}")
    return "\n".join(lines)


def _rule(r: SimpleNamespace) -> str:
    rows = [["i", "xᵢ", "f(xᵢ)", "mult.", "producto"]]
    rows += [[str(i), number(x), cell(y), str(m), cell(p)] for i, x, y, m, p in r.rows]
    lines = [f"{r.rule} · n = {r.n} · h = {number(r.h)}", columns(rows, right=True),
             f"Σ = {number(r.sum)}   resultado = {r.factor} · Σ = {number(r.value)}"]
    if r.reference is None:
        lines.append("Sin función: no hay valor de referencia")
    else:
        lines.append(f"quad = {number(r.reference)}   error = {number(r.error)}")
    return "\n".join(lines)


def format_result(value) -> str | None:
    """Texto de una integral definida o de una regla; None si el valor no es de calculus.py."""
    if not isinstance(value, SimpleNamespace):
        return None
    if hasattr(value, "integrand"):
        return _definite(value)
    if hasattr(value, "rule"):
        return _rule(value)
    return None
