"""Cómo se muestran las transformadas de Laplace: el resultado y, debajo, la propiedad de cada sumando."""

import re
from types import SimpleNamespace

from sextant.format import columns
from sextant.i18n import tr

# {propiedad: (en la pantalla, en LaTeX)}
DIRECT = {
    "one": ("1 → 1/s", r"1 \to \frac{1}{s}"),
    "power": ("tⁿ → n!/sⁿ⁺¹", r"t^n \to \frac{n!}{s^{n+1}}"),
    "exp": ("e^(a·t) → 1/(s − a)", r"e^{at} \to \frac{1}{s-a}"),
    "sin": ("sin(ω·t) → ω/(s² + ω²)", r"\sin\omega t \to \frac{\omega}{s^2+\omega^2}"),
    "cos": ("cos(ω·t) → s/(s² + ω²)", r"\cos\omega t \to \frac{s}{s^2+\omega^2}"),
    "sinh": ("sinh(a·t) → a/(s² − a²)", r"\sinh at \to \frac{a}{s^2-a^2}"),
    "cosh": ("cosh(a·t) → s/(s² − a²)", r"\cosh at \to \frac{s}{s^2-a^2}"),
    "impulse": ("g(t)·δ(t − a) → g(a)·e^(−a·s)", r"g(t)\,\delta(t-a) \to g(a)\,e^{-as}"),
    "delay": ("g(t − a)·u(t − a) → e^(−a·s)·G(s)", r"g(t-a)\,u(t-a) \to e^{-as}\,G(s)"),
    "shift": ("e^(a·t)·g(t) → G(s − a)", r"e^{at}\,g(t) \to G(s-a)"),
    "times t": ("tⁿ·g(t) → (−1)ⁿ·dⁿG/dsⁿ", r"t^n\,g(t) \to (-1)^n\,\frac{d^nG}{ds^n}"),
    "definition": ("∫ f(t)·e^(−s·t) dt, 0…∞", r"\int_0^\infty f(t)\,e^{-st}\,dt"),
}
INVERSE = {
    "one": ("1/s → 1", r"\frac{1}{s} \to 1"),
    "constant": ("1 → δ(t)", r"1 \to \delta(t)"),
    "power": ("1/sⁿ → tⁿ⁻¹/(n−1)!", r"\frac{1}{s^n} \to \frac{t^{n-1}}{(n-1)!}"),
    "first": ("1/(s − a) → e^(a·t)", r"\frac{1}{s-a} \to e^{at}"),
    "repeated": ("1/(s − a)ⁿ → tⁿ⁻¹·e^(a·t)/(n−1)!", r"\frac{1}{(s-a)^n} \to \frac{t^{n-1}e^{at}}{(n-1)!}"),
    "sine and cosine": ("(s, ω)/(s² + ω²) → cos(ω·t), sin(ω·t)",
                        r"\frac{s,\ \omega}{s^2+\omega^2} \to \cos\omega t,\ \sin\omega t"),
    "pair": ("(s − a, ω)/((s − a)² + ω²) → e^(a·t)·(cos(ω·t), sin(ω·t))",
             r"\frac{s-a,\ \omega}{(s-a)^2+\omega^2} \to e^{at}\cos\omega t,\ e^{at}\sin\omega t"),
    "repeated pair": (tr("raíces complejas repetidas"), ""),
}
POWERS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _decimal(e):
    """La misma expresión con decimales en vez de fracciones y raíces: 3*sqrt(7)*t/4 → 1.9843*t"""
    if e.is_Integer:
        return e
    if e.is_number:
        return e.evalf(15)
    if e.is_Function:
        return e.func(_decimal(e.args[0]))    # el escalón de SymPy lleva un segundo argumento
    if e.is_Pow and e.exp.is_number:
        return _decimal(e.base)**e.exp
    if e.is_Mul or e.is_Add:                  # los números, juntos
        constant, rest = e.as_independent(*e.free_symbols)
        if constant not in (0, 1) and rest.func == e.func:
            return e.func(_decimal(constant), *(_decimal(arg) for arg in rest.args))
    return e.func(*(_decimal(arg) for arg in e.args)) if e.args else e


def _shown(value, r: SimpleNamespace):
    """Exacta, o con decimales si la función se escribió con ellos o no hay forma exacta."""
    from sextant.format import _round_floats

    return _round_floats(_decimal(value)) if r.decimals else value


def _line(value, r: SimpleNamespace) -> str:
    """Una expresión en un renglón: 3*exp(-2*s)/s**2 → 3·exp(-2·s)/s²"""
    value = _shown(value, r)
    text = str(value)
    if value.is_Pow and value.exp.is_Integer and value.exp < -1:
        text = f"1/{value.base**-value.exp}"  # 1/s², y no s⁻²
    text = re.sub(r"\*\*(\d+)(?![\d.])", lambda match: match[1].translate(POWERS), text)
    text = re.sub(r"\*\*\((-\d+)\)", lambda match: match[1].translate(POWERS), text)
    return text.replace("**", "^").replace("*", "·").replace("Heaviside(", "u(").replace("DiracDelta(", "δ(")


def _region(r: SimpleNamespace) -> str:
    return tr("Converge para cualquier s") if r.limit.is_infinite else tr("Converge si Re(s) > {}", _line(r.limit, r))


def _direct(r: SimpleNamespace) -> str:
    rows = [["f(t)", tr("propiedad"), "G(s)", "F(s)"]]
    rows += [[_line(row.term, r), DIRECT[row.rule][0], "" if row.base is None else _line(row.base, r),
              _line(row.F, r)] for row in r.rows]
    return "\n".join([f"F(s) = {_line(r.F, r)}", tr("Transformada de Laplace de {}", _line(r.f, r)), "",
                      *([columns(rows), ""] if r.rows else []), _region(r)])


def _inverse(r: SimpleNamespace) -> str:
    rows = [[*([tr("retardo")] if r.delayed else []), tr("fracción simple"), tr("propiedad"), "g(t)"]]
    for row in r.rows:
        delay = [] if not r.delayed else ["" if row.delay == 0 else f"a = {_line(row.delay, r)}"]
        rows.append([*delay, _line(row.part, r), INVERSE[row.rule][0], _line(row.f, r)])
    lines = [f"f(t) = {_line(r.f, r)}", tr("Transformada inversa de {}, para t ≥ 0", _line(r.F, r)), "",
             *([columns(rows)] if r.rows else [])]
    if r.delayed:
        lines += ["", tr("Con retardo, e^(−a·s)·G(s) → g(t − a)·u(t − a)")]
    return "\n".join([*lines, "", tr("Comprobado: su transformada vuelve a dar F(s)")])


def format_result(value) -> str | None:
    """Texto de un resultado de laplace.py; None si el valor no es de este módulo."""
    kind = getattr(value, "laplace", None) if isinstance(value, SimpleNamespace) else None
    return {"direct": _direct, "inverse": _inverse}[kind](value) if kind else None


# --- LaTeX ---

def _tex(value, r: SimpleNamespace) -> str:
    from sextant.latex import _sympy_latex

    return _sympy_latex(_shown(value, r)).replace(r"\theta\left(", r"u\left(")


def latex_result(value) -> tuple[str, list[str]] | None:
    """(la transformada, los pasos) en LaTeX; None si el valor no es de este módulo."""
    from sextant.latex import latex_text, table_tex

    if format_result(value) is None:
        return None
    r, direct = value, value.laplace == "direct"
    rows = []
    for row in r.rows:
        if direct:
            cells = [row.term, None, row.base, row.F]
        else:
            cells = [*([row.delay or None] if r.delayed else []), row.part, None, row.f]
        cells = ["" if cell is None else f"$\\displaystyle {_tex(cell, r)}$" for cell in cells]
        rule = (DIRECT if direct else INVERSE)[row.rule]
        cells[-3 if direct else -2] = f"$\\displaystyle {rule[1]}$" if rule[1] else latex_text(rule[0])
        cells[-1] += r"\rule[-3ex]{0pt}{7ex}"     # aire entre las fracciones de dos filas
        rows.append(cells)
    prop = latex_text(tr("propiedad"))
    if direct:
        head, title = ["$f(t)$", prop, "$G(s)$", "$F(s)$"], tr("Transformada de Laplace de {}", "@")
        notes = [_region(r)]
        whole = f"$f(t) = {_tex(r.f, r)}$"
    else:
        head = [*([f"{latex_text(tr('retardo'))} $a$"] if r.delayed else []),
                latex_text(tr("fracción simple")), prop, "$g(t)$"]
        title, whole = tr("Transformada inversa de {}, para t ≥ 0", "@"), f"$F(s) = {_tex(r.F, r)}$"
        notes = [tr("Comprobado: su transformada vuelve a dar F(s)")]
    blocks = [f"\\noindent {latex_text(title).replace('@', whole)}"]
    if rows:
        blocks.append(table_tex(head, rows, "l" * len(head)))
    if not direct and r.delayed:
        blocks.append(r"\noindent $e^{-as}\,G(s) \to g(t-a)\,u(t-a)$")
    return _tex(r.F if direct else r.f, r), blocks + [f"\\noindent {latex_text(note)}" for note in notes]
