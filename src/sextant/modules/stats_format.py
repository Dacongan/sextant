"""Cómo se muestran los resultados de stats.py: colas de las distribuciones, descriptiva,
intervalos y contrastes. La primera línea es el resumen que sale en la columna de la Hoja.

Las inversas (zq, tq, chi2q, fq) devuelven un float: lo muestra format.py.
"""

from types import SimpleNamespace

from sextant.format import columns, number


def _probability(r: SimpleNamespace) -> str:
    x, X = number(r.x), r.symbol
    rows = [[f"P({X} ≤ {x})", number(r.left)],
            [f"P({X} > {x})", number(r.right)],
            ["dos colas (2·mín)", number(r.both)],
            [f"densidad f({x})", number(r.density)]]
    return f"P({X} ≤ {x}) = {number(r.left)}\n{r.name}\n" + columns(rows)


def _describe(r: SimpleNamespace) -> str:
    rows = [["n", str(r.n)], ["media", number(r.mean)], ["desv. típica s", number(r.s)],
            ["varianza s²", number(r.var)], ["error típico s/√n", number(r.se)],
            ["mínimo", number(r.min)], ["Q1", number(r.q1)], ["mediana", number(r.median)],
            ["Q3", number(r.q3)], ["máximo", number(r.max)]]
    return f"x̄ = {number(r.mean)}, s = {number(r.s)} (n = {r.n})\n" + columns(rows)


def _percent(conf: float) -> str:
    return f"{number(conf * 100)} %"


def _interval(r: SimpleNamespace) -> str:
    symbol = "x̄" if r.what == "μ" else "p̂"
    lines = [f"{r.what} ∈ [{number(r.low)}, {number(r.high)}]  ({_percent(r.conf)})",
             columns([["estimación", f"{symbol} = {number(r.estimate)}"],
                      ["margen", f"± {number(r.margin)}"],
                      ["valor crítico", f"{r.crit_name} = {number(r.crit)}"],
                      ["error típico", number(r.se)]])]
    if r.note:
        lines.append(f"⚠ {r.note}")
    return "\n".join(lines)


def _variance_interval(r: SimpleNamespace) -> str:
    alpha = 1 - r.conf
    rows = [["estimación", f"s² = {number(r.estimate)}"],
            ["σ ∈", f"[{number(r.sigma_low)}, {number(r.sigma_high)}]"],
            ["valores críticos", f"χ²({number(alpha / 2)}; {r.df}) = {number(r.crit_low)},  "
                                 f"χ²({number(1 - alpha / 2)}; {r.df}) = {number(r.crit_high)}"]]
    return (f"σ² ∈ [{number(r.low)}, {number(r.high)}]  ({_percent(r.conf)})\n"
            + columns(rows))


def _region(r: SimpleNamespace) -> str:
    """Región crítica: |t| > 2.262, z < -1.645, χ² < 2.7 o χ² > 19.02…"""
    low, high = r.crit
    if low is None:
        return f"{r.symbol} > {number(high)}"
    if high is None:
        return f"{r.symbol} < {number(low)}"
    if abs(low + high) <= 1e-9 * abs(high):
        return f"|{r.symbol}| > {number(high)}"
    return f"{r.symbol} < {number(low)} o {r.symbol} > {number(high)}"


def _test(r: SimpleNamespace) -> str:
    decision = "se rechaza H₀" if r.reject else "no se rechaza H₀"
    sign = "<" if r.reject else "≥"
    rows = [["H₀", r.h0], ["H₁", r.h1],
            ["estadístico", f"{r.symbol} = {number(r.value)}  ({r.dist})"],
            ["región crítica", _region(r)],
            ["p-valor", number(r.p)]]
    return (f"{r.symbol} = {number(r.value)}, p = {number(r.p)}: {decision}\n"
            + columns(rows) + f"\n\np = {number(r.p)} {sign} α = {number(r.alpha)}: {decision}")


FORMATS = {"probability": _probability, "describe": _describe, "interval": _interval,
           "variance_interval": _variance_interval, "test": _test}


def format_result(value) -> str | None:
    """Texto de un resultado de stats.py; None si el valor no es de este módulo."""
    if isinstance(value, SimpleNamespace) and getattr(value, "stat", None) in FORMATS:
        return FORMATS[value.stat](value)
    return None
