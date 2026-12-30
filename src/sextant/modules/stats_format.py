"""Cómo se muestran los resultados de stats.py: colas de las distribuciones, descriptiva,
intervalos, contrastes, ajustes y columnas de un CSV. La primera línea es el resumen que sale en la columna de la Hoja.

Las inversas (zq, tq, chi2q, fq) devuelven un float: lo muestra format.py.
"""

from types import SimpleNamespace

from sextant.format import EMPTY, columns, is_quantity, number, pretty_name, quantity_text, unit_label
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


def _names(r: SimpleNamespace) -> tuple[str, str, str]:
    """(nombre, fórmula y su LaTeX) de una binomial, una Poisson o una exponencial, con sus datos."""
    x = number(r.x)
    if r.kind == "binomial":
        p, q = number(r.p), number(1 - r.p)
        return (f"Binomial(n = {r.n}, p = {p})", f"C({r.n}, {x})·{p}^{x}·{q}^{r.n - r.x}",
                rf"\binom{{{r.n}}}{{{x}}} \cdot {p}^{{{x}}} \cdot {q}^{{{r.n - r.x}}}")
    lam = number(r.lam)
    if r.kind == "poisson":
        return f"Poisson(λ = {lam})", f"e^(−{lam})·{lam}^{x}/{x}!", rf"\frac{{e^{{-{lam}}} \cdot {lam}^{{{x}}}}}{{{x}!}}"
    return (tr("Exponencial(λ = {})", lam), f"{lam}·e^(−{lam}·{x})", rf"{lam} \cdot e^{{-{lam} \cdot {x}}}")


LAST_TERMS = 12       # sumandos de P(X ≤ k) que se enseñan


def _sum(r: SimpleNamespace) -> list[list[str]]:
    """Los últimos sumandos de P(X ≤ k), con lo que se lleva acumulado."""
    rows, total = [], 0.0
    for i, p in enumerate(r.terms):
        total += p
        rows.append([str(i), number(p), number(total)])
    return rows[-LAST_TERMS:]


def _steps(r: SimpleNamespace) -> list[tuple[str, str]]:
    """[(texto, LaTeX)] de cada cuenta."""
    x, (_, formula, tex) = number(r.x), _names(r)
    if r.kind == "exponential":
        lam = number(r.lam)
        return [(f"P(X ≤ {x}) = 1 − e^(−λ·x) = 1 − e^(−{lam}·{x}) = {number(r.left)}",
                 rf"P(X \le {x}) = 1 - e^{{-\lambda x}} = 1 - e^{{-{lam} \cdot {x}}} = {number(r.left)}"),
                (f"P(X > {x}) = e^(−{lam}·{x}) = {number(r.right)}",
                 rf"P(X > {x}) = e^{{-{lam} \cdot {x}}} = {number(r.right)}"),
                (f"f({x}) = λ·e^(−λ·x) = {formula} = {number(r.density)}",
                 rf"f({x}) = \lambda e^{{-\lambda x}} = {tex} = {number(r.density)}"),
                (f"μ = 1/λ = {number(r.mean)},  σ² = 1/λ² = {number(r.var)}",
                 rf"\mu = \frac{{1}}{{\lambda}} = {number(r.mean)}, \quad \sigma^2 = \frac{{1}}{{\lambda^2}} = {number(r.var)}")]
    general, tex_general, mean, var, tex_mean, tex_var = (
        ("C(n, k)·p^k·(1−p)^(n−k)", r"\binom{n}{k} p^k (1-p)^{n-k}", "n·p", "n·p·(1−p)", "np", "np(1-p)")
        if r.kind == "binomial" else
        ("e^(−λ)·λ^k/k!", r"\frac{e^{-\lambda} \lambda^k}{k!}", "λ", "λ", r"\lambda", r"\lambda"))
    return [(f"P(X = {x}) = {general} = {formula} = {number(r.density)}",
             rf"P(X = {x}) = {tex_general} = {tex} = {number(r.density)}"),
            (f"P(X ≤ {x}) = P(0) + … + P({x}) = {number(r.left)}",
             rf"P(X \le {x}) = \sum_{{i=0}}^{{{x}}} P(X = i) = {number(r.left)}"),
            (f"P(X > {x}) = 1 − P(X ≤ {x}) = {number(r.right)}",
             rf"P(X > {x}) = 1 - P(X \le {x}) = {number(r.right)}"),
            (f"P(X < {x}) = {number(r.below)},  P(X ≥ {x}) = {number(r.at_least)}",
             rf"P(X < {x}) = {number(r.below)}, \quad P(X \ge {x}) = {number(r.at_least)}"),
            (f"μ = {mean} = {number(r.mean)},  σ² = {var} = {number(r.var)}",
             rf"\mu = {tex_mean} = {number(r.mean)}, \quad \sigma^2 = {tex_var} = {number(r.var)}")]


def _distribution(r: SimpleNamespace) -> str:
    x = number(r.x)
    first = f"P(X > {x}) = {number(r.right)}" if r.kind == "exponential" else f"P(X = {x}) = {number(r.density)}"
    lines = [f"{first}, P(X ≤ {x}) = {number(r.left)}", _names(r)[0], "", *(text for text, _ in _steps(r))]
    if r.terms:
        lines += ["", columns([["i", "P(X = i)", tr("suma")], *_sum(r)], right=True)]
        if len(r.terms) > LAST_TERMS:
            lines.append(tr("Solo los últimos {} sumandos de {}", LAST_TERMS, len(r.terms)))
    return "\n".join(lines)


ANOVA_H0 = tr("todas las medias son iguales")
ANOVA_H1 = tr("al menos una media es distinta")


def _anova_tables(r: SimpleNamespace) -> tuple[list[list[str]], list[list[str]]]:
    """(los grupos, la tabla del ANOVA), con su cabecera."""
    groups = [[tr("grupo"), "n", tr("media"), "s²"]]
    groups += [[str(i), str(g.n), number(g.mean), number(g.var)] for i, g in enumerate(r.groups, start=1)]
    table = [[tr("variación"), tr("suma de cuadrados"), tr("g.l."), tr("cuadrado medio"), "F", tr("p-valor")],
             [tr("entre grupos"), number(r.between), str(r.df1), number(r.ms1), number(r.value), number(r.p)],
             [tr("dentro de los grupos"), number(r.within), str(r.df2), number(r.ms2), "", ""],
             [tr("total"), number(r.between + r.within), str(r.df1 + r.df2), "", "", ""]]
    return groups, table


def _anova_steps(r: SimpleNamespace) -> list[tuple[str, str]]:
    return [(f"x̄ = {number(r.mean)}", rf"\bar{{x}} = {number(r.mean)}"),
            (f"SCE = Σ nᵢ·(x̄ᵢ − x̄)² = {number(r.between)}",
             rf"\mathrm{{SCE}} = \sum n_i (\bar{{x}}_i - \bar{{x}})^2 = {number(r.between)}"),
            (f"SCD = Σ (nᵢ − 1)·sᵢ² = {number(r.within)}",
             rf"\mathrm{{SCD}} = \sum (n_i - 1) s_i^2 = {number(r.within)}"),
            (f"F = (SCE/{r.df1})/(SCD/{r.df2}) = {number(r.value)}",
             rf"F = \frac{{\mathrm{{SCE}}/{r.df1}}}{{\mathrm{{SCD}}/{r.df2}}} = {number(r.value)}")]


def _anova_end(r: SimpleNamespace) -> str:
    decision = tr("se rechaza H₀") if r.reject else tr("no se rechaza H₀")
    return f"F = {number(r.value)} {'>' if r.reject else '≤'} {number(r.crit)} (α = {number(r.alpha)}): {decision}"


def _anova(r: SimpleNamespace) -> str:
    decision = tr("se rechaza H₀") if r.reject else tr("no se rechaza H₀")
    groups, table = _anova_tables(r)
    return "\n".join([f"F = {number(r.value)}, p = {number(r.p)}: {decision}", tr("ANOVA de un factor"),
                      columns([["H₀", ANOVA_H0], ["H₁", ANOVA_H1]]), "", columns(groups, right=True), "",
                      *(text for text, _ in _anova_steps(r)), "", columns(table), "", _anova_end(r)])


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


def _fit_rows(r: SimpleNamespace) -> list[list[str]]:
    """La tabla de los parámetros. Lo que sale de propagar las barras va en su columna, sin mezclarlo."""
    from sextant.uncertainty import rounded, rounded_alone     # aquí: uncertainty.py usa este paquete

    bars = r.bars if r.bars and any(r.bars) else None
    rows = [[tr("parámetro"), tr("valor ± error típico"), *([tr("± de las barras")] if bars else []),
             tr("IC {}", _percent(r.conf))]]
    for n, ((name, value, se, low, high), unit) in enumerate(zip(r.params, r.param_units)):
        unit = f" {unit_label(unit)}".rstrip() if unit is not None else ""
        rows.append([name, (rounded(value, se) if se is not None else number(value)) + unit, *([rounded_alone(bars[n]) + unit if bars[n] is not None else "—"] if bars else []),
                     f"[{number(low)}, {number(high)}]{unit}" if se is not None else EMPTY])
    return rows


def _fit_notes(r: SimpleNamespace) -> tuple[str, list[str]]:
    """(la calidad del ajuste, lo que hay que saber de él)"""
    quality = [f"n = {r.n}"] + ([f"r = {number(r.r)}"] if r.r is not None else [])
    quality.append(f"r² = {number(r.r2)}")
    if r.s is not None:
        quality.append(f"χ²/ν = {number(r.s**2)}" if r.weighted else f"s = {number(r.s)}")
    notes = []
    if r.weighted:
        notes.append(tr("Ponderado con 1/u²: u es la incertidumbre de cada lectura de y (ni la de x ni la del aparato)"))
    elif r.bars and any(r.bars):
        notes.append(tr("Sin ponderar: todos los puntos cuentan igual, lleven la barra que lleven"))
    if r.cov is None:
        notes.append(tr("Con tantos puntos como parámetros no hay dispersión, ni error típico"))
    elif r.bars and any(r.bars):
        notes.append(tr("El error típico sale de la dispersión de los puntos; «± de las barras», de propagar los ± de los datos"))
    return "   ".join(quality), notes


def _fit(r: SimpleNamespace) -> str:
    quality, notes = _fit_notes(r)
    lines = [f"{r.equation}   (r² = {number(r.r2)})", tr("Ajuste {}", r.model), columns(_fit_rows(r)), quality]
    if r.data_units != (None, None):
        lines.append(tr("En la ecuación, x va en {} e y, en {}", *(unit_label(u) or tr("sin unidad") if u is not None else tr("sin unidad")
                                                                   for u in r.data_units)))
    lines += notes
    if r.note:
        lines.append(f"⚠ {r.note}")
    if r.skipped:
        lines.append("⚠ " + tr("Filas sin usar, porque les falta x o y: {}", r.skipped))
    return "\n".join(lines)


def fit_label(r: SimpleNamespace, x: str = "x", y: str = "y", units: tuple | None = None) -> tuple[str, str]:
    """La ecuación para la leyenda de una gráfica, en la terminal y al exportar: V = 10.0·I + 0.01

    Cada coeficiente, redondeado según su ±, el mayor de los dos. units: las de los ejes; si las del ajuste
    son otras, se dicen detrás.
    """
    import re

    import sympy as sp

    from sextant.latex import name_latex
    from sextant.modules.stats import axis_label
    from sextant.uncertainty import rounded

    def name_tex(name: str) -> str:
        return "".join(name_latex(part) if part.isidentifier() else part.replace("*", r" \cdot ")
                       for part in re.split(r"([-+*/])", name))

    numbers = []
    for n, (_, value, se, *_) in enumerate(r.params):
        u = max(se or 0, (r.bars[n] if r.bars else None) or 0)
        text = number(value)
        if u > 1e-5 * abs(value):        # (1.23 ± 0.01)e6 → 1.23e6
            text = "".join(re.fullmatch(r"\(?(\S+) ± [^)]*\)?(e.*)?", rounded(value, u)).groups(""))
        numbers.append(text)
    in_tex = [re.sub(r"e([-+]?)0*(\d+)", lambda m: rf" \cdot 10^{{{m[1].strip('+')}{m[2]}}}", text) for text in numbers]
    names, names_tex = [pretty_name(x), pretty_name(y)], [name_tex(x), name_tex(y)]
    if re.search("[-+*/]", x):
        names[0], names_tex[0] = f"({names[0]})", rf"\left({names_tex[0]}\right)"

    def curve(values: list[str], x: str, dot: str) -> str:
        if r.form == "exp":
            return f"{values[0]}{dot}e^" + (f"({values[1]}{dot}{x})" if dot == "·" else f"{{{values[1]}{dot}{x}}}")
        if r.form == "power":
            return f"{values[0]}{dot}{x}^" + (values[1] if dot == "·" else f"{{{values[1]}}}")
        powers = [1, 0] if r.params[0][0] == "m" else range(len(values))
        size, limit = max(map(abs, r.y)), max(map(abs, r.x))
        text = ""
        for power, value, (_, exact, *_) in sorted(zip(powers, values, r.params), key=lambda term: -term[0]):
            if abs(exact) * limit**power <= 1e-12 * size:      # solo es redondeo, como en r.equation
                continue
            sign, value = ("-", value[1:]) if value[0] == "-" else ("+", value)
            text += f" {sign} " if text else sign.strip("+")
            text += value + {0: "", 1: f"{dot}{x}"}.get(power, f"{dot}{x}^{power}")
        return text or "0"

    if isinstance(r.form, str):
        text, tex = curve(numbers, names[0], "·"), curve(in_tex, names_tex[0], r" \cdot ")
    else:           # el modelo que se escribió, con cada parámetro en su sitio
        own = {name: value if value[0] != "-" else f"({value})" for (name, *_), value in zip(r.params, numbers)}
        own_tex = {sp.Symbol(name): value if value[0] != "-" else f"({value})" for (name, *_), value in zip(r.params, in_tex)}
        text = re.sub(r"(?<![\w.])[^\W\d]\w*", lambda m: (own | {"x": names[0]}).get(m[0], m[0]),
                      sp.sstr(r.form).replace("**", "^").replace("*", "·"))
        tex = sp.latex(r.form, mul_symbol="dot", symbol_names=own_tex | {sp.Symbol("x"): names_tex[0]})
    note = ""
    if units and units != r.data_units:
        note = " (" + ", ".join(axis_label(name, unit) for name, unit in zip((pretty_name(x), pretty_name(y)), r.data_units)) + ")"
    return f"{names[1]} = {text}{note}", f"${names_tex[1]} = {tex}${note}"


def _fit_latex(r: SimpleNamespace) -> str:
    """La ecuación, con los nombres de las columnas (los pone latex.py en r.names) y los coeficientes
    con el mismo ± que f.m y f.b, el mayor de los dos: V = (10.0 ± 0.1) Ω · I + (0.01 ± 0.03) V"""
    from sextant.latex import DECIMAL, LONG_TEXT, _quantity, _width, uncertain_latex

    x, y = getattr(r, "names", ("x", "y"))
    coefficients = []
    for n, ((_, value, se, *_), unit) in enumerate(zip(r.params, r.param_units)):
        unit = unit_label(unit) if unit is not None else ""
        u = max(se or 0, (r.bars[n] if r.bars else None) or 0)
        tex = (uncertain_latex(SimpleNamespace(value=value, u=u, unit=unit, written=False)) if u and u > 1e-12 * abs(value)
               else _quantity(number(value), unit))
        coefficients.append(f"({tex})" if tex[0] != "(" and ("\\pm" in tex or "-" in tex) else tex)
    if r.form == "exp":
        return rf"{y} = {coefficients[0]} \cdot e^{{{coefficients[1]} \cdot {x}}}"
    if r.form == "power":
        return rf"{y} = {coefficients[0]} \cdot {x}^{{{coefficients[1]}}}"
    if r.form == "poly":
        powers = [1, 0] if r.params[0][0] == "m" else range(len(coefficients))
        terms = [tex + {0: "", 1: rf" \cdot {x}"}.get(power, rf" \cdot {{{x}}}^{{{power}}}")
                 for power, tex in sorted(zip(powers, coefficients), reverse=True)]
        if _width(" + ".join(terms)) <= LONG_TEXT:
            return f"{y} = " + " + ".join(terms)
        return f"{y} = \\begin{{aligned}}[t]\n&" + " \\\\\n&\\quad + ".join(terms) + "\n\\end{aligned}"
    import sympy as sp

    # El modelo que se escribió, con cada parámetro en su sitio.
    symbols = [sp.Symbol("x"), *(sp.Symbol(name) for name, *_ in r.params)]
    tex = sp.latex(r.form, mul_symbol="dot", symbol_names={symbol: f"\\sx{'x' * (n + 1)}q" for n, symbol in enumerate(symbols)})
    tex = DECIMAL.sub(lambda match: f"\\num{{{match.group()}}}", tex)
    for n, own in enumerate([x, *coefficients]):
        tex = tex.replace(f"\\sx{'x' * (n + 1)}q", own)
    return f"{y} = {tex}"


def _fit_notes_latex(r: SimpleNamespace) -> list[str]:
    """Los estadísticos, en una línea, y las notas del ajuste."""
    from sextant.latex import latex_text

    quality, notes = _fit_notes(r)
    if r.cov is not None and r.bars and any(r.bars):
        notes.append(tr("El ± de cada coeficiente de la ecuación es el mayor de los dos"))
    model = tr("Ajuste {}", r.model.partition(":")[0])
    found = [f"{model}: {quality.replace('   ', ', ')}", *notes, *([r.note] if r.note else [])]
    found = [latex_text(note, numbers=True) for note in found]
    if r.data_units != (None, None) and all(unit is None for unit in r.param_units):
        x, y = (f"${name}$" for name in getattr(r, "names", ("x", "y")))
        units = [latex_text(unit_label(unit) if unit is not None else "") or latex_text(tr("sin unidad")) for unit in r.data_units]
        found.insert(1, tr("En la ecuación, {} va en {} y {}, en {}", x, units[0], y, units[1]))
    return found


def _data_cells(r: SimpleNamespace) -> list[list[str]]:
    """Las filas de tabla_datos: cada valor, redondeado según su incertidumbre."""
    from sextant.uncertainty import rounded

    def cell(column, n):
        x = column.values[n]
        if x != x:
            return EMPTY
        return number(x) if column.u is None else rounded(x, column.u[n], r.digits)

    return [[cell(column, n) for column in r.columns] for n in range(r.rows)]


def _data_table(r: SimpleNamespace) -> str:
    head = [f"{c.name} [{c.unit}]" if c.unit else c.name for c in r.columns]
    return tr("Tabla de datos: {} filas", r.rows) + "\n" + columns([head, *_data_cells(r)])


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
           "variance_interval": _variance_interval, "test": _test, "fit": _fit, "data_table": _data_table,
           "columns": _columns, "distribution": _distribution, "anova": _anova}


def format_result(value) -> str | None:
    """Texto de un resultado de stats.py; None si el valor no es de este módulo."""
    if isinstance(value, SimpleNamespace) and getattr(value, "stat", None) in FORMATS:
        return FORMATS[value.stat](value)
    return None


def latex_result(value) -> tuple[str, list[str]] | None:
    """(el resultado, los pasos) en LaTeX de una distribución o un ANOVA; None en lo demás."""
    from sextant.latex import DECIMAL, latex_text, table_tex

    def numbers_tex(tex):
        return DECIMAL.sub(lambda match: f"\\num{{{match.group()}}}", tex)

    def formulas(steps):
        return "\\begin{gather*}\n" + " \\\\\n".join(numbers_tex(tex) for _, tex in steps) + "\n\\end{gather*}"

    def table(rows, align):
        head, *rest = [[latex_text(cell, numbers=True) for cell in row] for row in rows]
        return table_tex(head, rest, align)

    r = value
    kind = getattr(value, "stat", None) if isinstance(value, SimpleNamespace) else None
    if kind == "fit":
        rows = _fit_rows(r)
        return _fit_latex(r), [table(rows, "l" * len(rows[0])), *(rf"\noindent {note}" for note in _fit_notes_latex(r))]
    if kind == "distribution":
        exponential = r.kind == "exponential"
        shown = f"P(X > {number(r.x)}) = {number(r.right)}" if exponential else f"P(X = {number(r.x)}) = {number(r.density)}"
        blocks = [rf"\noindent {latex_text(_names(r)[0], numbers=True)}", formulas(_steps(r))]
        if r.terms:
            blocks.append(table([["i", "P(X = i)", tr("suma")], *_sum(r)], "rrr"))
        return numbers_tex(shown), blocks
    if kind == "anova":
        groups, whole = _anova_tables(r)
        return numbers_tex(rf"F = {number(r.value)}, \quad p = {number(r.p)}"), [
            rf"\noindent {latex_text(tr('ANOVA de un factor'))}. "
            rf"$H_0$: {latex_text(ANOVA_H0)}. $H_1$: {latex_text(ANOVA_H1)}.",
            table(groups, "rrrr"), formulas(_anova_steps(r)), table(whole, "lrrrrr"),
            rf"\noindent {latex_text(_anova_end(r), numbers=True)}"]
    return None
