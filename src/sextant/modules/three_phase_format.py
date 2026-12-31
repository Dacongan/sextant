"""Cómo se muestra una carga trifásica: las tensiones de la red, la tabla por fase y los pasos.

Los pasos se escriben una sola vez: Style dice cómo se pone cada trozo, en la pantalla o en LaTeX.
"""

import re
from collections.abc import Callable
from math import pi
from types import SimpleNamespace
from typing import NamedTuple

from sextant.circuit_report import PREFIXES, _scale, polar_text, real_text, rect_text, rounded
from sextant.format import columns, number
from sextant.i18n import tr
from sextant.modules.three_phase import PHASES, SIDES, is_balanced

MICRO = 1e-6       # las capacidades se guardan en µF
PRIME = "'"        # R' es el punto R en el lado de la carga
WIDTH = 84         # columnas de los pasos en la pantalla


# --- Números ---

def _value(r: SimpleNamespace, name: str) -> complex:
    """El número de un resultado, sin su unidad: 'URN' → 230.94j"""
    return complex(getattr(r, name).magnitude)


def nature(S: complex) -> str:
    """'(i)' si es inductiva, '(c)' si es capacitiva y '' si no hay reactiva"""
    return "" if abs(S.imag) <= 1e-9 * abs(S) else " (i)" if S.imag > 0 else " (c)"


def _factor(S: complex) -> str:
    """El cos φ, como en clase: '0.733 (i)'"""
    return f"{number(round(S.real / abs(S), 3))}{nature(S)}" if S else "—"


def _angle(z: complex) -> str:
    """El ángulo con dos decimales, y −180° escrito como 180°."""
    text = polar_text(z, "").split(" ∠ ")[1]
    return text.replace("-180.00", "180.00").replace("-0.00", "0.00")


def _polar(z: complex, unit: str = "") -> str:
    """'230.94 ∠ 90.00° V'. Los voltios de una red se comparan mejor sin prefijos, todos en V."""
    z = rounded(z)
    if unit == "VA":
        return polar_text(z, unit)
    if unit == "Ω" and not z.imag and z.real > 0:
        return f"{number(z.real)} Ω"      # una resistencia no necesita su ángulo
    return f"{number(abs(z))} ∠ {_angle(z)} {unit}".rstrip() if z else f"0 {unit}".rstrip()


def _ohms(z: complex) -> str:
    """'(0.2 + 0.4j) Ω', sin prefijo"""
    text = _rect(z, 1)
    return f"({text}) Ω" if " " in text else f"{text} Ω"


def _farads(C) -> str:
    return real_text(C.to("farad").magnitude, "F")


def _prefix(values) -> tuple[float, str]:
    """(por cuánto se dividen, prefijo) de unas potencias, el mismo para todas: (1000, 'k')"""
    scale = _scale(max(map(abs, values), default=0), "VA")
    return 10 ** scale, PREFIXES[scale]


def _rect(z: complex, size: float) -> str:
    """'3.6287 + 2.7215j', y '11.25' si no hay parte imaginaria"""
    return rect_text(z / size, "").strip("()")


# --- Las tablas ---

def _rows(r: SimpleNamespace, size: float) -> list[list[str]]:
    """Una fila por impedancia (U, I, S, cos φ), y lo que suma cada parte del circuito."""
    rows = []
    for name in r.names:
        U = _value(r, f"U{name}Np" if len(name) == 1 else f"U{name}p")
        I, S = _value(r, f"I{name}"), _value(r, f"S{name}")
        rows.append([name, _polar(U), _polar(I), _rect(S, size), _factor(S)])
    total = _value(r, "S")

    def row(label: str, S: complex) -> list[str]:
        return [label, "", "", _rect(S, size), _factor(S)]

    if r.bank:
        rows.append([tr("Condensadores"), "", "", _rect(r.bank, size), ""])
    rows.append(row(tr("Total"), total))
    if any(r.losses.values()):
        rows += [row(label, r.losses[part]) for part, label in (("line", tr("Línea")), ("neutral", tr("Neutro")))
                 if r.losses[part]]
        rows.append(row(tr("Red"), _value(r, "Sg")))
    return rows


def _table(r: SimpleNamespace) -> list[list[str]]:
    size, prefix = _prefix([_value(r, f"S{name}") for name in r.names] + [_value(r, "S"), _value(r, "Sg")])
    return [["", "U (V)", "I (A)", f"S = U·I* ({prefix}VA)", "cos φ"], *_rows(r, size)]


def _head(r: SimpleNamespace) -> list[str]:
    """Qué carga es y qué se ha supuesto."""
    d = r.data
    if d.load == "delta":
        shape = tr("Triángulo")
    else:
        shape = tr("Estrella sin neutro") if d.neutral is None else \
            tr("Estrella con neutro ideal") if not d.neutral else \
            tr("Estrella con neutro de {}", _ohms(d.neutral))
    balance = tr("equilibrada") if is_balanced(d) else tr("desequilibrada")
    size = f"U_L = {real_text(abs(d.network['RS']), 'V')}" if d.voltage == "line" else \
        f"U_F = {real_text(abs(d.network['RN']), 'V')}"
    found = [f"{shape}, {balance}", size,
             tr("secuencia directa (RST)") if d.sequence == 1 else tr("secuencia inversa (TSR)"),
             tr("U_{} a 0°", d.origin)]
    return found + ([tr("línea de {} por fase", _ohms(d.line))] if d.line else [])


def _title(S: complex) -> str:
    return f"S = {real_text(abs(S), 'VA')} · cos φ = {_factor(S)}"


def _checks(r: SimpleNamespace) -> str:
    total = " + ".join(f"I_{x}" for x in PHASES)
    zero = r.data.load == "delta" or r.data.neutral is None
    return f"✓ {total} = {'0' if zero else 'I_N'} · " + tr("la potencia que da la red es igual a la absorbida")


def _load(r: SimpleNamespace) -> str:
    d, S = r.data, _value(r, "S")
    network = [[f"U_{name} = {_polar(d.network[name], 'V')}" for name in names]
               for names in (SIDES, [f"{x}N" for x in PHASES])]
    lines = [_title(S), " · ".join(_head(r)), "", tr("RED"), columns(network), "", tr("CARGA")]
    lines += [columns(_table(r)), ""]
    if d.load == "delta" or r.bank:
        lines += [tr("CORRIENTES DE LÍNEA"),
                  columns([[f"I_{x} = {_polar(_value(r, f'I{x}'), 'A')}" for x in PHASES]]), ""]
    if d.load == "star":
        gap = _value(r, "UNN")
        lines += [tr("NEUTROS (N, el de la red; N', el de la carga)"),
                  tr("Los dos están a la misma tensión: U_NN' = 0") if not gap else
                  tr("U_NN' = {}, y U_N'N, la del neutro de la carga respecto al de la red, {}",
                     _polar(gap, "V"), _polar(-gap, "V"))]
        if d.neutral is not None:
            lines.append(f"I_N = {_polar(_value(r, 'IN'), 'A')}")
        lines.append("")
    lines.append(_checks(r))
    if not r.bank:                        # con condensadores, los pasos son los de compensar
        lines += ["", tr("PASOS"), *_text_steps(_steps(r, TEXT))]
    return "\n".join(lines).rstrip()


# --- Los pasos, en la pantalla y en LaTeX ---

class Style(NamedTuple):
    """Cómo se escribe cada trozo de una ecuación."""
    name: Callable[[str, str], str]       # ('U', "R'N'") → U_R'N'
    value: Callable[[complex, str], str]  # una cantidad, en polar
    rect: Callable[[complex, str], str]   # y en binómica, para las potencias
    over: Callable[[str, str], str]       # un cociente
    minus: str
    times: str
    conj: str
    square: str
    omega: str
    amount: Callable[[complex, str], str]  # una cantidad real, con su prefijo: '66.32 µF'


def _grouped(text: str) -> str:
    return f"({text})" if " " in text else text


TEXT = Style(lambda letter, name: f"{letter}_{name}".rstrip("_"), _polar, rect_text,
             lambda a, b: f"{_grouped(a)}/{_grouped(b)}",
             "−", "·", "*", "²", "jω", lambda z, unit: real_text(z.real, unit))

Step = tuple[str, list[list[str]]]        # (qué se hace, [[izquierda, derecha, derecha...], ...])


def _steps(r: SimpleNamespace, w: Style) -> list[Step]:
    """Las cuentas con sus números. Los valores son los del circuito ya resuelto y comprobado."""
    return (_delta_steps if r.data.load == "delta" else _star_steps)(r, w) + [_power_step(r, w)]


def _total(w: Style, name: str) -> str:
    """La impedancia de una fase, con la de su línea si la hay: 'Z_L + Z_R'"""
    return f"{w.name('Z', 'L')} + {w.name('Z', name)}"


def _star_steps(r: SimpleNamespace, w: Style) -> list[Step]:
    d = r.data
    gap = w.name("U", "N'N")
    Z = {x: d.line + d.Z[x] for x in PHASES}
    label = {x: _total(w, x) if d.line else w.name("Z", x) for x in PHASES}
    source = {x: w.name("U", f"{x}N") for x in PHASES}
    shift = -_value(r, "UNN")
    if d.neutral == 0:
        steps = [(tr("El neutro es ideal: N' está a la tensión de N, y cada fase va por su cuenta"), [[gap, "0"]])]
        currents = [[w.name("I", x), w.over(source[x], label[x]), w.over(w.value(d.network[f"{x}N"], "V"), w.value(Z[x], "Ω")),
                     w.value(_value(r, f"I{x}"), "A")] for x in PHASES]
    else:
        wire = [w.name("Z", "N")] if d.neutral else []
        admittance = sum(1 / z for z in Z.values()) + (1 / d.neutral if d.neutral else 0)
        node = " + ".join(w.over(f"{source[x]} {w.minus} {gap}", label[x]) for x in PHASES)
        top = " + ".join(w.over(source[x], label[x]) for x in PHASES)
        bottom = " + ".join(w.over("1", z) for z in [*label.values(), *wire])
        found = w.value(shift, "V")
        steps = [(tr("Nudo N': lo que llega por las fases es lo que se va por el neutro") if wire else
                  tr("Nudo N': las corrientes de las tres fases suman 0"),
                  [[node, w.over(gap, wire[0]) if wire else "0"],
                   [gap, w.over(top, bottom), w.over(w.value(shift * admittance, "A"), w.value(admittance, "S")), found]])]
        currents = [[w.name("I", x), w.over(f"{source[x]} {w.minus} {gap}", label[x]),
                     w.over(w.value(d.network[f"{x}N"] - shift, "V"), w.value(Z[x], "Ω")), w.value(_value(r, f"I{x}"), "A")]
                    for x in PHASES]
    if d.neutral is not None:
        currents.append([w.name("I", "N"), " + ".join(w.name("I", x) for x in PHASES), w.value(_value(r, "IN"), "A")])
    steps.append((tr("Corriente de cada fase"), currents))
    steps.append((tr("Tensión de cada impedancia"),
                  [[w.name("U", f"{x}'N'"), f"{w.name('Z', x)}{w.times}{w.name('I', x)}", w.value(_value(r, f"U{x}Np"), "V")]
                   for x in PHASES]))
    return steps


def _delta_steps(r: SimpleNamespace, w: Style) -> list[Step]:
    d, steps = r.data, []
    ends = {side: f"{side[0]}'{side[1]}'" if d.line else side for side in SIDES}
    if d.line:
        # Tres nudos, R', S' y T': lo que llega por la línea se va por los dos lados del triángulo.
        node = []
        for x, out, into in (("R", "RS", "TR"), ("S", "ST", "RS"), ("T", "TR", "ST")):
            node.append([w.over(f"{w.name('U', x + 'N')} {w.minus} {w.name('U', x + PRIME + 'N')}", w.name("Z", "L")),
                         f"{w.over(w.name('U', ends[out]), w.name('Z', out))} {w.minus} "
                         f"{w.over(w.name('U', ends[into]), w.name('Z', into))}"])
        found = [[w.name("U", f"{x}'N"), w.value(d.network[f"{x}N"] - d.line * _value(r, f"I{x}"), "V")] for x in PHASES]
        across = [[w.name("U", ends[a + b]), f"{w.name('U', a + PRIME + 'N')} {w.minus} {w.name('U', b + PRIME + 'N')}",
                   w.value(_value(r, f"U{a}{b}p"), "V")] for a, b in SIDES]
        steps += [(tr("Nudos R', S' y T': lo que llega por la línea se va por el triángulo"), node),
                  (tr("La solución de las tres ecuaciones"), found), (tr("Tensión de cada impedancia"), across)]
    steps.append((tr("Corriente de cada impedancia"),
                  [[w.name("I", side), w.over(w.name("U", ends[side]), w.name("Z", side)),
                    w.over(w.value(_value(r, f"U{side}p"), "V"), w.value(d.Z[side], "Ω")), w.value(_value(r, f"I{side}"), "A")]
                   for side in SIDES]))
    steps.append((tr("Corrientes de línea, por la 1.ª ley de Kirchhoff"),
                  [[w.name("I", x), f"{w.name('I', out)} {w.minus} {w.name('I', into)}", w.value(_value(r, f"I{x}"), "A")]
                   for x, out, into in (("R", "RS", "TR"), ("S", "ST", "RS"), ("T", "TR", "ST"))]))
    return steps


def _power_step(r: SimpleNamespace, w: Style) -> Step:
    rows = []
    for name in r.names:
        U = f"{name}'N'" if len(name) == 1 else f"{name[0]}'{name[1]}'" if r.data.line else name
        rows.append([w.name("S", name), f"{w.name('U', U)}{w.times}{w.name('I', name)}{w.conj}", w.rect(_value(r, f"S{name}"), "VA")])
    rows.append([w.name("S", ""), " + ".join(w.name("S", name) for name in r.names), w.rect(_value(r, "S"), "VA")])
    return tr("Potencia compleja, S = U·I*"), rows


def _text_steps(steps: list[Step]) -> list[str]:
    lines = []
    for n, (title, equations) in enumerate(steps, 1):
        lines.append(f"{n}. {title}")
        for left, *sides in equations:
            whole = f"   {left} = {' = '.join(sides)}"
            if len(whole) <= WIDTH:
                lines.append(whole)
            else:
                lines += [f"   {left} = {sides[0]}", *(f"   {' ' * len(left)} = {side}" for side in sides[1:])]
        lines.append("")
    return lines


# --- Condensadores ---

def _before_after(r: SimpleNamespace) -> list[list[str]]:
    """Lo que cambia al poner los condensadores."""
    both = (r.before, r.after)
    powers = [_value(c, "S") for c in both]
    size, prefix = _prefix(powers)
    rows = [["", tr("antes"), tr("después")],
            [f"S ({prefix}VA)", *(_rect(S, size) for S in powers)],
            [f"|S| ({prefix}VA)", *(number(abs(S) / size) for S in powers)],
            ["cos φ", *map(_factor, powers)]]
    rows += [[f"I_{x} (A)", *(_polar(_value(c, f"I{x}")) for c in both)] for x in PHASES]
    return rows + ([[tr("cos φ de la red"), *(_factor(_value(c, "Sg")) for c in both)]] if r.before.data.line else [])


def _solved_again(r: SimpleNamespace) -> str:
    return tr("Resuelto otra vez con los condensadores puestos, en triángulo y en estrella: cos φ = {}",
              _factor(_value(r.after, "S")))


def _battery(r: SimpleNamespace) -> str:
    bank = [[shape, _farads(C), tr("cada uno, a {}", real_text(solved.bank_voltage, "V"))]
            for shape, C, solved in ((tr("en triángulo"), r.CD, r.after), (tr("en estrella"), r.CY, r.star))]
    lines = [f"C_Δ = {_farads(r.CD)} · C_λ = {_farads(r.CY)} · cos φ = {_factor(_value(r.after, 'S'))}",
             tr("Tres condensadores iguales, a {}, junto a la carga", real_text(r.f, "Hz")), "",
             columns(bank), "", columns(_before_after(r)), "", f"✓ {_solved_again(r)}", "",
             tr("PASOS"), *_text_steps(_battery_steps(r, TEXT))]
    return "\n".join(lines).rstrip()


def _battery_steps(r: SimpleNamespace, w: Style) -> list[Step]:
    """De la S de ahora a la que se quiere, y de lo que falta, a la capacidad."""
    S, wanted = _value(r.before, "S"), r.wanted
    squares = sum(abs(_value(r.before, f"U{side}p")) ** 2 for side in SIDES)
    Y = (r.bank / squares).conjugate()
    sides = [w.name("U", side if not r.before.data.line else f"{side[0]}'{side[1]}'") for side in SIDES]
    after = w.name("S", "2")
    return [
        (tr("La potencia de ahora y la que se quiere: misma P, con cos φ = {}", f"{number(r.target)}{' (i)' if r.sign > 0 else ' (c)'}"),
         [[w.name("S", "1"), w.rect(S, "VA")], [after, w.value(wanted, "VA"), w.rect(wanted, "VA")]]),
        (tr("Lo que ponen los condensadores"),
         [[w.name("S", "C"), f"{after} {w.minus} {w.name('S', '1')}", w.rect(r.bank, "VA")]]),
        (tr("Admitancia de cada uno en triángulo: S = U·I* = Y*·|U|² en cada lado"),
         [[w.name("Y", "Δ"), w.over(f"{w.name('S', 'C')}{w.conj}", " + ".join(f"|{side}|{w.square}" for side in sides)),
           w.rect(Y, "S")]]),
        (tr("Capacidad, con Y = jωC y ω = 2πf = {}; en estrella, el triple", f"{number(2 * pi * r.f)} rad/s"),
         [[w.name("C", "Δ"), w.over(w.name("Y", "Δ"), w.omega), w.amount(_value(r, "CD") * MICRO, "F")],
          [w.name("C", "λ"), f"3{w.times}{w.name('C', 'Δ')}", w.amount(_value(r, "CY") * MICRO, "F")]]),
    ]


def format_result(value) -> str | None:
    """Texto de un resultado de three_phase.py; None si el valor no es de este módulo."""
    kind = getattr(value, "three_phase", None) if isinstance(value, SimpleNamespace) else None
    return {"load": _load, "battery": _battery}[kind](value) if kind else None


# --- LaTeX ---

MAGNITUDE, DECIMAL = r"\b[UI]_[A-Z]+\b", r"\d+\.\d+j?"
SYMBOLS = {"Δ": "\\Delta", "λ": "\\lambda", "": ""}


def _tex_name(letter: str, name: str) -> str:
    """('U', "R'N'") → \\overline{U}_{R'N'}; la capacidad no es un fasor y va sin barra."""
    base = letter if letter == "C" else f"\\overline{{{letter}}}"
    return f"{base}_{{{SYMBOLS.get(name, name)}}}" if name else base


def _tex_style() -> Style:
    from sextant.latex import _numbers, _with_unit

    def amount(text: str) -> str:
        """'230.94 ∠ 90.00° V' → \\num{230.94}\\angle\\ang{90.00}\\,\\unit{V}"""
        size, _, unit = text.rpartition(" ")
        return _with_unit(_numbers(size.replace("−", "-")), unit)

    return Style(_tex_name, lambda z, unit: amount(_polar(z, unit)), lambda z, unit: amount(rect_text(z, unit)),
                 lambda a, b: f"\\frac{{{a}}}{{{b}}}", "-", "\\cdot ", "^{*}", "^{2}", "j\\omega",
                 lambda z, unit: amount(real_text(z.real, unit)))


def _tex_steps(steps: list[Step]) -> list[str]:
    from sextant.latex import WIDE, _width

    blocks = []
    for title, equations in steps:
        lines = []
        for left, *sides in equations:
            if _width(left + "".join(sides)) <= WIDE:
                lines.append(f"{left} &= {' = '.join(sides)}")
            else:
                lines += [f"{left} &= {sides[0]}", *(f"&= {side}" for side in sides[1:])]
        blocks += [f"\\noindent {_tex_words(title)}:", "\\begin{align*}\n" + " \\\\\n".join(lines) + "\n\\end{align*}"]
    return blocks


def _tex_words(text: str) -> str:
    """Una frase: las magnitudes, como en las fórmulas, y los decimales, en su \\num: 'U_ST a 0°'"""
    from sextant.latex import latex_text

    def one(piece: str) -> str:
        if re.fullmatch(MAGNITUDE, piece):
            return f"$\\overline{{{piece[0]}}}_{{{piece[2:]}}}$" if piece != "U_L" and piece != "U_F" else f"${piece}$"
        if re.fullmatch(DECIMAL, piece):
            return f"$\\num{{{piece.removesuffix('j')}}}{'j' if piece.endswith('j') else ''}$"
        return latex_text(piece)

    return "".join(map(one, re.split(f"({MAGNITUDE}|{DECIMAL})", text)))


def _tex_cell(text: str) -> str:
    """Una casilla: un número en su \\num, o un texto."""
    from sextant.latex import _numbers, latex_text

    if not text or not any(char.isdigit() for char in text):
        return latex_text(text)
    size, mark, nature_ = text.partition(" (")
    return f"${_numbers(size.replace('−', '-'))}$" + (f" ({nature_}" if mark else "")


def _tex_table(rows: list[list[str]]) -> str:
    from sextant.latex import table_tex

    head, *body = rows
    return table_tex([_tex_words(text) for text in head],
                     [[_tex_words(row[0]), *map(_tex_cell, row[1:])] for row in body], "l" + "r" * (len(head) - 1))


def _load_latex(r: SimpleNamespace) -> list[str]:
    w, d = _tex_style(), r.data
    blocks = [f"\\noindent {_tex_words('; '.join(_head(r)))}.",
              "\\begin{align*}\n" + " \\\\\n".join(
                  " & ".join(f"{w.name('U', name)} &= {w.value(d.network[name], 'V')}" for name in names)
                  for names in (SIDES, [f"{x}N" for x in PHASES])) + "\n\\end{align*}"]
    if not r.bank:
        blocks += _tex_steps(_steps(r, w))
    blocks.append(_tex_table(_table(r)))
    return blocks


def latex_result(value) -> tuple[str, list[str]] | None:
    """(S y cos φ, los pasos y la tabla) en LaTeX; None si el valor no es de este módulo."""
    if format_result(value) is None:
        return None
    w = _tex_style()
    if value.three_phase == "load":
        S = _value(value, "S")
        return f"\\text{{${w.name('S', '')} = {w.value(S, 'VA')}$, {_tex_factor(S)}}}", _load_latex(value)
    found = ", ".join(f"${w.name('C', name)} = {w.amount(_value(value, attribute) * MICRO, 'F')}$"
                      for name, attribute in (("Δ", "CD"), ("λ", "CY")))
    return f"\\text{{{found}, {_tex_factor(_value(value.after, 'S'))}}}", [
        *_tex_steps(_battery_steps(value, w)), _tex_table(_before_after(value)),
        f"\\noindent {_tex_words(_solved_again(value))}."]


def _tex_factor(S: complex) -> str:
    """'$\\cos\\varphi = \\num{0.95}$ (i)'"""
    return "$\\cos\\varphi = " + _tex_cell(_factor(S)).removeprefix("$")
