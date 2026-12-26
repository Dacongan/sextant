"""Transformada de Laplace directa e inversa, con sus pasos.

laplace(f) separa f(t) en sumandos y dice qué propiedad da la transformada de cada uno.
laplace_inversa(F) descompone F(s) en fracciones simples y busca la función de t de cada una.

Las transformadas y las fracciones simples las calcula SymPy. Al final se comprueba que la
función encontrada vuelve a dar F(s).

La función se escribe tal cual, exp(-2*t)*sin(3*t), o entre comillas. Entre comillas valen
también u(t - 1), el escalón, y delta(t), el impulso, y parámetros con letra: "exp(-a*t)".
Los parámetros se suponen positivos. SymPy se importa en diferido.
"""

import re
from types import SimpleNamespace
from typing import TYPE_CHECKING

from sextant.i18n import tr

if TYPE_CHECKING:
    from sympy import Expr

CATEGORY = tr("Laplace")
CATEGORY_ORDER = 65


# --- Leer la función ---

def _read(value, var: str) -> tuple:
    """(expresión con fracciones exactas, ¿llevaba decimales?). `var` es "t" o "s"."""
    import sympy as sp
    from sympy.parsing.sympy_parser import parse_expr

    value = getattr(value, "F" if var == "s" else "f", value)      # el resultado de la otra función
    if hasattr(value, "magnitude"):
        raise ValueError(tr("La transformada de Laplace va sin unidades: quita el corchete"))
    text = value if isinstance(value, str) else None
    if text is not None:
        if "__" in text or "import" in text:
            raise ValueError(tr("Expresión no permitida"))
        names = {"t": sp.Symbol("t"), "s": sp.Symbol("s"), "u": sp.Heaviside, "delta": sp.DiracDelta, "e": sp.E,
                 "j": sp.I}
        try:
            value = parse_expr(text.replace("^", "**"), local_dict=names)
        except (SyntaxError, TypeError, ValueError, AttributeError) as error:
            raise ValueError(tr("No se entiende «{}»: {}", text, error)) from None
    try:
        value = sp.sympify(value)
    except (sp.SympifyError, TypeError):
        raise ValueError(tr("Escribe una función de {}, como {}", var, _example(var))) from None
    if not isinstance(value, sp.Expr) or value.has(sp.oo, sp.nan, sp.zoo):
        raise ValueError(tr("Escribe una función de {}, como {}", var, _example(var)))
    others = value.free_symbols - {sp.Symbol(var)}
    if text is None and others or sp.Symbol("s" if var == "t" else "t") in others:
        raise ValueError(tr("Tiene que ser una función de {}, y aparece {}. Con parámetros, escríbela entre comillas",
                            var, ", ".join(sorted(map(str, others)))))
    value = value.subs({p: sp.Symbol(p.name, positive=True) for p in others})
    decimals = value.has(sp.Float)
    return (sp.nsimplify(value, rational=True) if decimals else value), decimals


def _example(var: str) -> str:
    return "exp(-2*t)*sin(3*t)" if var == "t" else "1/(s^2 + 2*s + 5)"


# --- Directa ---

def _table(g: "Expr", t) -> str:
    """La transformada de las tablas que da la de g(t), o "" si no es ninguna de ellas."""
    import sympy as sp

    a = sp.Wild("a", exclude=[t, 0])
    if g == 1:
        return "one"
    base, power = g.as_base_exp()
    if base == t and power.is_Integer and power > 0:
        return "power"
    for name in ("exp", "sin", "cos", "sinh", "cosh"):
        if g.match(getattr(sp, name)(a * t)):
            return name
    return ""


def _rule(g: "Expr", t, s) -> tuple[str, "Expr | None", "Expr | None"]:
    """(propiedad, G(s), F(s)): si g(t) sale de una función más sencilla, su transformada es G(s).

    F(s) solo se da en los retardos; en lo demás la halla _transform.
    """
    import sympy as sp

    rule = _table(g, t)
    if rule:
        return rule, None, None
    factors = sp.Mul.make_args(g)
    for factor in factors:
        if factor.func == sp.DiracDelta:
            return "impulse", None, None
        if factor.func == sp.Heaviside:       # g(t)·u(t − a): se transforma g(t + a)
            delay = t - factor.args[0]
            if not delay.has(t):
                base = _transform(sp.expand((g / factor).subs(t, t + delay)), t, s)[0]
                return "delay", base, sp.exp(-delay * s) * base
    a = sp.Wild("a", exclude=[t, 0])
    for factor in factors:
        if factor.func == sp.exp and factor.match(sp.exp(a * t)):
            return "shift", _transform(g / factor, t, s)[0], None
    for factor in factors:
        if _table(factor, t) == "power":
            return "times t", _transform(g / factor, t, s)[0], None
    return "definition", None, None


def _terms(f: "Expr", t) -> list["Expr"]:
    """Los sumandos de f(t), cada uno lo más parecido posible a los de las tablas."""
    import sympy as sp

    found = []
    for term in sp.Add.make_args(f):
        constant, g = term.as_independent(t, as_Add=False)      # 1/(b − a) no se desarrolla
        found += [constant * part for part in _expanded(g, t)]
    return found


def _expanded(f: "Expr", t) -> list["Expr"]:
    """Los sumandos de una función ya desarrollada, con los escalones al final."""
    import sympy as sp
    from sympy.simplify.fu import TR8

    # sin(3t + 1) y sin(t)·cos(2t) pasan a sumas de senos y cosenos sueltos; sin(3t) se queda como está.
    f = f.replace(lambda e: e.func in (sp.sin, sp.cos) and e.args[0].is_Add, sp.expand_trig)
    f = TR8(sp.expand(f)) if f.has(sp.sin, sp.cos) else f
    # Un escalón que empieza antes de t = 0 ya vale 1.
    f = f.replace(lambda e: e.func == sp.Heaviside and (e.args[0] - t).is_nonnegative, lambda e: sp.S.One)
    f = sp.expand(f)
    found = sp.collect(f, list(f.atoms(sp.Heaviside)), evaluate=False)      # {u(t − 1): t − 1, 1: 3*t}
    rest = sp.expand(found.pop(sp.S.One, sp.S.Zero))
    terms = [term for term in rest.as_ordered_terms() if term != 0]
    return terms + [sp.factor(found[step]) * step for step in sorted(found, key=sp.default_sort_key)]


def _transform(f: "Expr", t, s) -> tuple["Expr", "Expr"]:
    """(F(s), a): la transformada de f(t), que converge si Re(s) > a."""
    import sympy as sp

    time, frequency = sp.Symbol("t", positive=True), sp.Symbol("s")
    try:
        found = sp.laplace_transform(f, t, frequency)
    except Exception:         # SymPy falla de muchas formas con lo que no sabe hacer
        found = None
    if not isinstance(found, tuple) or found[0].has(sp.LaplaceTransform, sp.Integral, sp.oo, sp.nan, sp.zoo):
        raise ValueError(tr("{} no tiene transformada de Laplace, o SymPy no la sabe hallar", f.subs(time, t)))
    return sp.simplify(found[0]).subs(frequency, s), found[1]


def laplace(f: "Expr") -> SimpleNamespace:
    """Transformada de Laplace de f(t), con sus pasos; el resultado es .F"""
    import sympy as sp

    t, s = sp.symbols("t s")
    f, decimals = _read(f, "t")
    rows, limits = [], [-sp.oo]
    for term in _terms(f, t):
        factor, g = term.as_independent(t, as_Add=False)
        rule, base, F = _rule(g, t, s)
        found, limit = _transform(g, t, s)
        rows.append(SimpleNamespace(term=term, rule=rule, base=base, F=factor * (found if F is None else F)))
        limits.append(limit)
    F = sp.Add(*(row.F for row in rows))
    if not F.has(sp.exp):
        F = sp.factor(sp.together(F))
    return SimpleNamespace(laplace="direct", f=f, F=F, rows=rows, limit=sp.Max(*limits), decimals=decimals)


# --- Inversa ---

def _delays(F: "Expr", s) -> dict:
    """F(s) = Σ e^(−a·s)·G(s) → {a: G(s)}, de menos a más retardo."""
    import sympy as sp

    top, bottom = sp.fraction(sp.together(sp.powsimp(sp.expand(F))))
    if bottom.has(sp.exp):                    # 1/e^(2s) queda abajo
        shift = [e for e in sp.Mul.make_args(bottom) if e.func == sp.exp]
        top, bottom = sp.expand(top / sp.Mul(*shift)), bottom / sp.Mul(*shift)
    found: dict = {}
    for term in sp.Add.make_args(sp.expand(sp.powsimp(sp.expand(top)))):
        term = sp.powsimp(term)
        delay = sp.S.Zero
        for factor in sp.Mul.make_args(term):
            if factor.func == sp.exp and factor.has(s):
                delay = -sp.expand(factor.args[0]).coeff(s, 1)
                term = term / sp.exp(-delay * s)
        found[delay] = found.get(delay, 0) + sp.simplify(term)
    pieces = {delay: sp.cancel(sp.together(value / bottom)) for delay, value in found.items()}
    if any(delay.is_negative for delay in pieces):
        raise ValueError(tr("F(s) lleva e^(a·s) con a positiva: sería una función que empieza antes de t = 0"))
    return dict(sorted(pieces.items(), key=lambda item: sp.default_sort_key(item[0])))


def _numeric(fraction: "Expr", s) -> list["Expr"]:
    """Una fracción cuyo denominador no se factoriza de forma exacta, partida con sus raíces aproximadas."""
    import sympy as sp

    top, bottom = sp.fraction(sp.together(fraction))
    slope, parts = bottom.diff(s), []
    for root in sp.Poly(bottom, s).nroots(n=20):
        x, w = sp.re(root), sp.im(root)
        residue = sp.N((top / slope).subs(s, root), 20)
        if abs(w) < 1e-12:
            parts.append(sp.re(residue) / (s - x))
        elif w > 0:                           # con su conjugada
            parts.append((2 * sp.re(residue) * (s - x) - 2 * sp.im(residue) * w) / ((s - x)**2 + w**2))
    return parts


def _simple(G: "Expr", s) -> list["Expr"]:
    """Las fracciones simples de G(s)."""
    import sympy as sp

    top, bottom = sp.fraction(sp.together(G))
    if not (top.is_polynomial(s) and bottom.is_polynomial(s)):
        raise ValueError(tr("F(s) tiene que ser un cociente de polinomios en s, quizá con retardos e^(−a·s)"))
    if sp.degree(top, s) > sp.degree(bottom, s):
        raise ValueError(tr("El numerador es de mayor grado que el denominador: no es la transformada de una función"))
    parts = []
    for part in sp.Add.make_args(sp.apart(G, s)):
        base, power = sp.fraction(part)[1].as_independent(s, as_Add=False)[1].as_base_exp()
        size = sp.degree(base, s) if base.has(s) else 0
        if size == 2 and power == 1 and (sp.discriminant(base, s).is_positive):       # dos raíces reales con √
            parts += sp.Add.make_args(sp.apart(part, s, extension=sp.sqrt(sp.discriminant(base, s))))
        elif size > 2:
            if power != 1 or part.free_symbols != {s}:
                raise ValueError(tr("No se pueden hallar las raíces de {}", base**power))
            parts += _numeric(part, s)
        else:
            parts.append(part)
    return [part for part in parts if part != 0]


def _original(part: "Expr", s, t) -> tuple["Expr", str, "Expr"]:
    """(la fracción como se mira en la tabla, la propiedad, su función de t)."""
    import sympy as sp

    top, bottom = sp.fraction(part)
    if not bottom.has(s):
        return part, "constant", part * sp.DiracDelta(t)
    factor, bottom = bottom.as_independent(s, as_Add=False)
    base, n = bottom.as_base_exp()
    top = sp.expand(top / factor)
    if sp.degree(base, s) == 1:               # A/(s − a)ⁿ
        lead = base.coeff(s, 1)
        a, top = sp.simplify(-base.coeff(s, 0) / lead), sp.simplify(top / lead**n)
        rule = ("first" if a else "one") if n == 1 else "repeated" if a else "power"
        return top / (s - a)**n, rule, top * t**(n - 1) / sp.factorial(n - 1) * sp.exp(a * t)
    if n != 1:
        found = sp.inverse_laplace_transform(part, s, sp.Symbol("t", positive=True))
        if found.has(sp.InverseLaplaceTransform, sp.Integral):
            raise ValueError(tr("SymPy no sabe hallar la función de {}", part))
        return part, "repeated pair", sp.expand(found).subs(sp.Symbol("t", positive=True), t)
    lead = sp.Poly(base, s).LC()              # (B·s + C)/((s + x)² + ω²)
    base, top = sp.expand(base / lead), sp.expand(top / lead)
    x = base.coeff(s, 1) / 2
    w2 = sp.simplify(base.coeff(s, 0) - x**2)
    if not w2.is_positive:
        raise ValueError(tr("No se sabe si las raíces de {} son reales o complejas: da un valor a los parámetros", base))
    w, b = sp.sqrt(w2), top.coeff(s, 1)
    c = sp.simplify(top.coeff(s, 0) - b * x)
    shape = (b * (s + x) + c) / ((s + x)**2 + w2) if x else top / (s**2 + w2)
    return shape, "pair" if x else "sine and cosine", sp.exp(-x * t) * (b * sp.cos(w * t) + sp.simplify(c / w) * sp.sin(w * t))


def _check(f_parts: list, F: "Expr", s, t) -> None:
    """La función hallada tiene que volver a dar F(s): se comprueba en tres puntos, integrando."""
    import sympy as sp

    back = sp.Add(*(sp.exp(-delay * s) * _transform(g, t, s)[0] for delay, g in f_parts))
    values = {symbol: sp.Rational(7 + 2 * k, 5) for k, symbol in enumerate(sorted(F.free_symbols - {s}, key=str))}
    for point in (sp.Rational(37, 3), sp.Integer(20), sp.Rational(101, 2)):
        a, b = (complex(sp.N(value.subs(values).subs(s, point), 25)) for value in (back, F))
        if abs(a - b) > 1e-9 * max(abs(a), abs(b)):
            raise ValueError(tr("La función hallada no vuelve a dar F(s): no se enseña. Es un fallo de Sextant"))


def inverse(F: "Expr") -> SimpleNamespace:
    """Transformada inversa de F(s) por fracciones simples; el resultado es .f"""
    import sympy as sp

    t, s = sp.symbols("t s")
    F, decimals = _read(F, "s")
    rows, total, pieces = [], sp.S.Zero, []
    for delay, G in _delays(F, s).items():
        whole = sp.S.Zero
        for part in _simple(G, s):
            shape, rule, g = _original(part, s, t)
            rows.append(SimpleNamespace(delay=delay, part=shape, rule=rule, f=g))
            whole += g
            decimals = decimals or part.has(sp.Float)
        pieces.append((delay, whole))
        total += whole if delay == 0 else whole.subs(t, t - delay) * sp.Heaviside(t - delay)
    _check([piece for piece in pieces if piece[1] != 0], F, s, t)
    return SimpleNamespace(laplace="inverse", F=F, f=total, rows=rows, decimals=decimals,
                           delayed=any(row.delay != 0 for row in rows))
