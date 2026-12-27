"""Cómo se muestran los resultados de stats.py: colas de las distribuciones, descriptiva,
intervalos, contrastes, ajustes y columnas de un CSV. La primera línea es el resumen que sale en la columna de la Hoja.

Las inversas (zq, tq, chi2q, fq) devuelven un float: lo muestra format.py.
"""

from types import SimpleNamespace

from sextant.format import columns, is_quantity, number, quantity_text
from sextant.i18n import tr


def _probability(r: SimpleNamespace) -> str:
    x, X = number(r.x), r.symbol
    rows = [[f"P({X} ≤ {x})", number(r.left)],
            [f"P({X} > {x})", number(r.right)],
            [tr("dos colas (2·mín)"), number(r.both)],
            [tr("densidad f({})", x), number(r.density)]]
    return f"P({X} ≤ {x}) = {number(r.left)}\n{r.name}\n" + columns(rows)


def _value(x) -> str:
    """Un número, con su unidad si la lleva."""
    return quantity_text(x) if is_quantity(x) else number(x)


def _describe(r: SimpleNamespace) -> str:
    rows = [["n", str(r.n)], [tr("media"), _value(r.mean)], [tr("desv. típica s"), _value(r.s)],
            [tr("varianza s²"), _value(r.var)], [tr("error típico s/√n"), _value(r.se)],
            [tr("mínimo"), _value(r.min)], ["Q1", _value(r.q1)], [tr("mediana"), _value(r.median)],
            ["Q3", _value(r.q3)], [tr("máximo"), _value(r.max)]]
    return f"x̄ = {_value(r.mean)}, s = {_value(r.s)} (n = {r.n})\n" + columns(rows)


def _percent(conf: float) -> str:
    return f"{number(conf * 100)} %"


def _interval(r: SimpleNamespace) -> str:
    symbol = "x̄" if r.what == "μ" else "p̂"
    lines = [f"{r.what} ∈ [{number(r.low)}, {number(r.high)}]  ({_percent(r.conf)})",
             columns([[tr("estimación"), f"{symbol} = {number(r.estimate)}"],
                      [tr("margen"), f"± {number(r.margin)}"],
                      [tr("valor crítico"), f"{r.crit_name} = {number(r.crit)}"],
                      [tr("error típico"), number(r.se)]])]
    if r.note:
        lines.append(f"⚠ {r.note}")
    return "\n".join(lines)


def _variance_interval(r: SimpleNamespace) -> str:
    alpha = 1 - r.conf
    rows = [[tr("estimación"), f"s² = {number(r.estimate)}"],
            ["σ ∈", f"[{number(r.sigma_low)}, {number(r.sigma_high)}]"],
            [tr("valores críticos"), f"χ²({number(alpha / 2)}; {r.df}) = {number(r.crit_low)},  "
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
    return tr("{} < {} o {} > {}", r.symbol, number(low), r.symbol, number(high))


def _test(r: SimpleNamespace) -> str:
    decision = tr("se rechaza H₀") if r.reject else tr("no se rechaza H₀")
    sign = "<" if r.reject else "≥"
    rows = [["H₀", r.h0], ["H₁", r.h1],
            [tr("estadístico"), f"{r.symbol} = {number(r.value)}  ({r.dist})"],
            [tr("región crítica"), _region(r)],
            [tr("p-valor"), number(r.p)]]
    return (f"{r.symbol} = {number(r.value)}, p = {number(r.p)}: {decision}\n"
            + columns(rows) + f"\n\np = {number(r.p)} {sign} α = {number(r.alpha)}: {decision}")


def _fit(r: SimpleNamespace) -> str:
    rows = [[tr("parámetro"), tr("valor"), tr("± error típico"), tr("IC {}", _percent(r.conf))]]
    rows += [[name, number(value), number(se), f"[{number(low)}, {number(high)}]"]
             for name, value, se, low, high in r.params]
    quality = [f"n = {r.n}"] + ([f"r = {number(r.r)}"] if r.r is not None else [])
    quality += [f"r² = {number(r.r2)}", f"s = {number(r.s)}"]
    lines = [f"{r.equation}   (r² = {number(r.r2)})", tr("Ajuste {}", r.model), columns(rows),
             "   ".join(quality)]
    if r.note:
        lines.append(f"⚠ {r.note}")
    if r.skipped:
        lines.append("⚠ " + tr("Filas sin usar, porque les falta x o y: {}", r.skipped))
    return "\n".join(lines)


def _some(rows: list[int], most: int = 20) -> str:
    """'2, 5, 7', o las primeras y cuántas más hay"""
    text = ", ".join(map(str, rows[:most]))
    return text + (tr(" y {} más", len(rows) - most) if len(rows) > most else "")


def _columns(r: SimpleNamespace) -> str:
    rows = [[tr("columna"), tr("también"), tr("cabecera"), tr("datos"), tr("primeros")]]
    for name, alias, header in r.names:
        values = getattr(r, alias)
        values = getattr(values, "written", values)       # con unidad, los números tal como están en el archivo
        first = ", ".join(number(v) if v == v else "—" for v in values[:3]) + (", …" if len(values) > 3 else "")
        rows.append([name, alias if alias != name else "", header, str(sum(v == v for v in values)), first])
    missing = [tr("⚠ A {} le faltan celdas en las filas del archivo: {}", name, _some(gaps))
               for (name, *_), gaps in zip(r.names, r.gaps) if gaps]
    if missing:
        missing.append(tr("En su sitio queda nan. Los ajustes y sus gráficas usan solo las filas completas."))
    if getattr(r, "uncertain", None):
        missing.append(tr("Con incertidumbre: {}", ", ".join(r.uncertain)))
    if getattr(r, "no_unit", None):
        missing.append(tr("Sin unidad, porque no se entiende o falta: {}", ", ".join(r.no_unit)))
    summary = tr("{} columnas, {} filas · {}\n", len(r.names), r.rows, r.file)
    return ("⚠ " if any(r.gaps) else "") + summary + "\n".join([columns(rows), *missing])


FORMATS = {"probability": _probability, "describe": _describe, "interval": _interval,
           "variance_interval": _variance_interval, "test": _test, "fit": _fit,
           "columns": _columns}


def format_result(value) -> str | None:
    """Texto de un resultado de stats.py; None si el valor no es de este módulo."""
    if isinstance(value, SimpleNamespace) and getattr(value, "stat", None) in FORMATS:
        return FORMATS[value.stat](value)
    return None
