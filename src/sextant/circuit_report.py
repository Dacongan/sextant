"""La solución de un circuito en texto: los resultados y los pasos.

Dos funciones, results() y steps(), que dan texto con las columnas alineadas; no saben nada de Textual.
Los nudos se escriben V(1), V(2)... y las corrientes, I(R₁): así no se confunden con una fuente V₁.
"""

import cmath
import math
import textwrap
from collections.abc import Callable
from typing import NamedTuple

from sextant.circuit_solver import (
    Part, Solution, current_terms, has_unknown_current, leaving,
)
from sextant.circuits import KINDS, Device
from sextant.format import columns, number, pretty_label
from sextant.i18n import tr

PREFIXES = {-12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


# --- Números ---

def _scale(size: float, unit: str) -> int:
    """El prefijo que deja un número entre 1 y 1000: 0.012 → −3. Sin unidad no hay prefijo."""
    if not unit or not size or not math.isfinite(size):
        return 0
    power = 3 * math.floor(math.log10(size) / 3 + 1e-12)
    if float(f"{size / 10 ** power:.5g}") >= 1000:        # 999.9999 se escribe 1000: mejor 1 k
        power += 3
    return min(max(power, -12), 9)


def real_text(value: float, unit: str) -> str:
    """0.0123, 'A' → '12.3 mA'"""
    scale = _scale(abs(value), unit)
    return f"{number(value / 10 ** scale + 0.0)} {PREFIXES[scale]}{unit}".rstrip()


def rounded(z: complex) -> complex:
    """Quita la parte real o la imaginaria que solo es redondeo."""
    size = abs(z)
    return complex(*(0.0 if abs(x) <= 1e-9 * size else x for x in (z.real, z.imag)))


def rect_text(value: complex, unit: str) -> str:
    """En binómica: '(6.6332 − 10.419j) A'"""
    z = rounded(value)
    if not z.imag:
        return real_text(z.real, unit)
    scale = _scale(abs(z), unit)
    a, b = z.real / 10 ** scale, z.imag / 10 ** scale
    text = f"{number(b)}j" if not a else f"({number(a)} {'-' if b < 0 else '+'} {number(abs(b))}j)"
    return f"{text} {PREFIXES[scale]}{unit}".rstrip()


def polar_text(value: complex, unit: str) -> str:
    """En polar: '12.352 ∠ -57.52° A'"""
    z = rounded(value)
    scale = _scale(abs(z), unit)
    angle = math.degrees(cmath.phase(z)) if z else 0
    return f"{number(abs(z) / 10 ** scale)} ∠ {angle:.2f}° {PREFIXES[scale]}{unit}".rstrip()


def both(solution: Solution, value: complex, unit: str) -> list[str]:
    return [rect_text(value, unit), polar_text(value, unit)] if solution.ac else [real_text(value.real, unit)]


def _fold(text: str, width: int) -> str:
    """Parte los renglones que no caben, y sigue un poco más adentro si no son una frase.

    Se corta en un « · » si puede: «V₁ · batería» y, debajo, «+ en el nudo 1, − en el 0».
    """
    lines = []
    for line in text.splitlines():
        if len(line) <= width:
            lines.append(line)
            continue
        inside = len(line) - len(line.lstrip())
        rest = " " * (inside + (4 if inside or " · " in line or "  " in line else 0))
        first, *pieces = line.split(" · ")
        for piece in pieces:
            if len(f"{first} · {piece}") <= width:
                first += f" · {piece}"
            else:
                lines += _wrap(first, width, rest)
                first = rest + piece
        lines += _wrap(first, width, rest)
    return "\n".join(lines)


def _wrap(line: str, width: int, rest: str) -> list[str]:
    return textwrap.wrap(line, width, subsequent_indent=rest, break_on_hyphens=False, break_long_words=False)


# --- Nombres y ecuaciones ---

class Writer(NamedTuple):
    """Cómo se escriben los nombres y las cantidades: aquí, en texto; en circuit_report_latex.py, en LaTeX."""
    name: Callable[[str], str]        # un nombre dentro de una ecuación: 'R_1' → 'R₁'
    amount: Callable[[str], str]      # una cantidad: '12.3 mA'
    inline: Callable[[str], str]      # un trozo de ecuación en mitad de una frase
    words: Callable[[str], str]       # unas palabras dentro de una ecuación
    minus: str = "−"
    dot: str = "·"
    omega: str = "ω"
    square: str = "²"


def shown(label: str) -> str:
    """'R_1' → 'R₁', 'T_1, primario' → 'T₁, primario'"""
    name, comma, rest = label.partition(", ")
    return pretty_label(name) + comma + rest


TEXT = Writer(shown, str, str, str)


def _current(part: Part, w: Writer = TEXT) -> str:
    return f"I({w.name(part.label)})"


def difference(plus: int, minus: int, w: Writer = TEXT) -> str:
    """V(1) − V(2); la tierra vale 0 y no se escribe."""
    if plus == minus:
        return "0"
    if not minus:
        return f"V({plus})"
    return f"V({plus}) {w.minus} V({minus})" if plus else f"{w.minus}V({minus})"


def _times(factor: str, difference: str, w: Writer = TEXT) -> str:
    simple = difference.startswith("V") and w.minus not in difference
    return f"{factor}{w.dot}{difference}" if simple else f"{factor}{w.dot}({difference})"


def _value(solution: Solution, value: complex, unit: str) -> str:
    """Un dato: en polar si es un fasor."""
    return polar_text(value, unit) if solution.ac and value.imag else real_text(value.real, unit)


def frequency_text(solution: Solution) -> str:
    if not solution.ac:
        return tr("Corriente continua")
    if not solution.omega:
        return tr("Corriente alterna · valores eficaces")
    return tr("Corriente alterna · valores eficaces · f = {} · ω = {}", real_text(solution.omega / (2 * math.pi), "Hz"),
              f"{number(solution.omega)} rad/s")


# --- Resultados ---

def _touching(solution: Solution, node: int, w: Writer = TEXT) -> list[str]:
    """Lo que toca un nudo, para saber cuál es: ['V₁', 'R₁']"""
    names = [p.label.partition(", ")[0] for p in solution.parts if node in (p.plus, p.minus)]
    return [w.name(name) for name in dict.fromkeys(names)]


def power(solution: Solution, k: int) -> tuple[float, float]:
    """P y Q de una rama: 0 si no son mayores que su redondeo."""
    total, noise = solution.power(k), solution.power_noise(k)
    return tuple(0.0 if abs(x) <= noise else x for x in (total.real, total.imag))


def _power_lines(solution: Solution, k: int) -> list[str]:
    """S, P y Q de una rama, y si las absorbe o las cede."""
    parts = power(solution, k)

    def does(value: float) -> str:
        return tr("ni absorbe ni cede") if not value else tr("absorbe") if value > 0 else tr("cede")

    lines = [f"P = {real_text(parts[0], 'W')}  {does(parts[0])}"]
    if solution.ac:
        lines = [f"S = {rect_text(complex(*parts), 'VA')}  =  {polar_text(complex(*parts), 'VA')}", *lines,
                 f"Q = {real_text(parts[1], 'VAr')}  {does(parts[1])}"]
    return lines


def _way(solution: Solution, k: int) -> str:
    """Entre qué nudos va una rama y hacia dónde va su corriente."""
    part = solution.parts[k]
    if part.plus is None or part.minus is None:
        return tr("en el aire")
    return tr("+ en el nudo {}, − en el {} · I positiva si {}", part.plus, part.minus,
              tr("sale por el +") if part.leaves_plus else tr("entra por el +"))


def results(solution: Solution, width: int = 78) -> str:
    """Tensiones de los nudos, cada elemento y el balance de potencias, en renglones de `width` columnas."""
    lines = [frequency_text(solution), "", tr("TENSIONES DE LOS NUDOS"), ""]
    rows = []
    for n, node in enumerate(solution.nodes):
        where = tr("la tierra") if n == 0 else ", ".join(map(pretty_label, node.names)) or ", ".join(_touching(solution, n))
        rows.append([f"V({n})", *both(solution, solution.potentials[n], "V"), where])
    lines += [columns(rows), "", tr("ELEMENTOS"), ""]
    for k, part in enumerate(solution.parts):
        kind = KINDS[solution.circuit.elements[part.owner].kind].label
        name = shown(part.label)
        lines.append(f"{name} · {_way(solution, k)}" if name.startswith(kind) else f"{name} · {kind} · {_way(solution, k)}")
        if solution.voltages[k] is not None:
            for name, value, unit in (("V", solution.voltages[k], "V"), ("I", solution.currents[k], "A")):
                lines.append(f"    {name} = " + "  =  ".join(both(solution, value, unit)))
            lines += [f"    {line}" for line in _power_lines(solution, k)]
        lines.append("")
    lines += [tr("BALANCE DE POTENCIAS"), "", *columns(balance_rows(solution)).splitlines(), "",
              tr("✓ La potencia cedida es igual a la absorbida, y la solución cumple la ecuación propia de cada "
                 "elemento.")]
    if solution.notes:
        lines += ["", tr("AVISOS"), "", *solution.notes]
    return _fold("\n".join(lines), width)


def balance_rows(solution: Solution) -> list[list[str]]:
    """Lo que se absorbe y lo que se cede, en P y en Q. La suma es 0, salvo el redondeo."""
    count = range(len(solution.parts))
    powers, noise = [power(solution, k) for k in count], sum(map(solution.power_noise, count))
    rows = [["", tr("absorbida"), tr("cedida"), tr("suma")]]
    for name, unit, values in zip("PQ", ("W", "VAr"), zip(*powers)):
        if name == "P" or solution.ac:
            taken, given = sum(x for x in values if x > 0), -sum(x for x in values if x < 0)
            total = taken - given
            rows.append([name, real_text(taken, unit), real_text(given, unit),
                         real_text(0.0 if abs(total) <= noise else total, unit)])
    return rows


# --- Pasos ---
#
# El planteamiento es una lista de trozos, que se escribe en texto (as_text) o en LaTeX
# (circuit_report_latex.py):
#
#   ("title", "Corrientes de cada nudo", 1)      un título, y su nivel: 1 o 2. En texto va en mayúsculas
#   ("text", "Las corrientes que salen...")      una frase; si acaba en «:», lo siguiente va pegado
#   ("rows", [["Z(R₁) = 2 Ω", "Y(R₁) = 0.5 S"]], "")   ecuaciones, en columnas; al final, qué las une en una línea
#   ("notes", [["I(V₁)", "la corriente de..."]])       qué es cada cosa: una ecuación y su explicación
#   ("system", names, matrix, known)             el sistema de ecuaciones
#   ("drawing", [circuitos], "pie")              un dibujo: solo sale en el LaTeX

def _signed(terms: list[tuple[int, str]], w: Writer = TEXT) -> str:
    """[(1, 'a'), (−1, 'b')] → 'a − b'"""
    text = "".join((f" {w.minus} " if sign < 0 else " + ") + term for sign, term in terms)
    return text[3:] if text.startswith(" + ") else w.minus + text[3:] if text else "0"


def _node_equation(solution: Solution, node: int, w: Writer = TEXT) -> str:
    """La suma de las corrientes que salen de un nudo, con admitancias y tensiones."""
    terms = []
    for part in solution.parts:
        sign = leaving(part, node)
        if not sign or part.law == "open":
            continue
        if part.law == "impedance":       # hacia el otro extremo: Y·(V(nudo) − V(otro))
            other = part.minus if part.plus == node else part.plus
            terms.append((1, _times(f"Y({w.name(part.label)})", difference(node, other, w), w)))
        else:
            terms.append((sign, _current(part, w)))
    return _signed(terms, w) + " = 0"


def _driven(solution: Solution, part: Part, w: Writer = TEXT) -> str:
    """Lo que da una fuente dependiente, con las incógnitas del sistema: '3·Y(R₁)·V(1)'"""
    control = solution.parts[part.control]
    unit = KINDS[solution.circuit.elements[part.owner].kind].unit
    gain = w.amount(_value(solution, part.value, {"ohm": "Ω", "siemens": "S"}.get(unit, "")).strip())
    if part.controlled_by == "voltage":
        return _times(gain, difference(control.plus, control.minus, w), w)
    if control.law == "impedance":
        ends = (control.minus, control.plus) if control.leaves_plus else (control.plus, control.minus)
        return _times(f"{gain}{w.dot}Y({w.name(control.label)})", difference(*ends, w), w)
    return "0" if control.law == "open" else f"{gain}{w.dot}{_current(control, w)}"


def _where(solution: Solution, w: Writer) -> list[tuple]:
    """Qué es cada admitancia y cada corriente de las ecuaciones."""
    admittances, unknown, given = [], [], []
    for k, part in enumerate(solution.parts):
        name = w.name(part.label)
        element = solution.circuit.elements[part.owner]
        if part.law == "impedance":
            z = part.value
            how = w.amount(rect_text(z, "Ω"))
            if solution.ac and element.kind.endswith("capacitor"):
                how = f"1/(j{w.omega}C) = {how}"
            elif solution.ac and element.kind.endswith("inductor"):
                how = f"j{w.omega}L = {how}"
            admittances.append([f"Z({name}) = {how}", f"Y({name}) = 1/Z = {w.amount(rect_text(1 / z, 'S'))}"])
        elif has_unknown_current(solution.parts, k):
            start, end = (part.minus, part.plus) if part.leaves_plus else (part.plus, part.minus)
            unknown.append([_current(part, w), tr("la corriente de {}, del nudo {} al {} por dentro del elemento",
                                                  w.inline(name), start, end)])
        elif part.law == "current":
            given.append([f"{_current(part, w)} = {w.amount(_value(solution, part.value, 'A'))}"])
        elif part.law == "current of":
            given.append([f"{_current(part, w)} = {_driven(solution, part, w)}"])
    blocks = []
    for title, what, rows in ((tr("Admitancias:"), "rows", admittances),
                              (tr("Corrientes que son incógnitas, y su sentido:"), "notes", unknown),
                              (tr("Corrientes que dan las fuentes de corriente:"), "rows", given)):
        if rows:
            blocks += [("text", title), (what, rows)]
    return blocks


def _added_equation(solution: Solution, k: int, w: Writer = TEXT) -> str:
    """La ecuación que añade una rama con la corriente desconocida."""
    part, parts = solution.parts[k], solution.parts
    across = difference(part.plus, part.minus, w)
    if part.law == "voltage":
        return f"{across} = {w.amount(_value(solution, part.value, 'V'))}"
    if part.law == "voltage of":
        return f"{across} = {_driven(solution, part, w)}"
    if part.law == "current of":
        return f"{_current(part, w)} = {_driven(solution, part, w)}"
    mate = parts[part.mate]
    if part.law == "coupled":
        return f"{across} = {w.amount(rect_text(part.value, 'Ω'))}{w.dot}{_current(part, w)} " \
               + plus(part.mutual, "Ω", f"{w.dot}{_current(mate, w)}", w)
    ratio = w.amount(number(abs(part.value)))
    sign = w.minus if part.value.real < 0 else ""
    if k < part.mate:
        return f"{across} = " + _times(sign + ratio, difference(mate.plus, mate.minus, w), w)
    return f"{sign}{ratio}{w.dot}{_current(mate, w)} + {_current(part, w)} = 0"


def plus(value: complex, unit: str, rest: str, w: Writer = TEXT) -> str:
    """Un sumando con su signo delante: '− 3j Ω·I(...)'"""
    z = rounded(value)
    negative = z.real < 0 or not z.real and z.imag < 0
    return f"{w.minus if negative else '+'} {w.amount(rect_text(-value if negative else value, unit).strip())}{rest}"


def _short(z: complex) -> str:
    """Un número de la matriz, con 4 cifras: '0.02547-0.04j'"""
    z = rounded(z)
    if not z.imag:
        return f"{z.real:.4g}"
    return (f"{z.real:.4g}" if z.real else "") + (f"{z.imag:+.4g}j" if z.real else f"{z.imag:.4g}j")


def _unknown_name(solution: Solution, unknown: tuple[str, int], w: Writer = TEXT) -> str:
    what, n = unknown
    return f"V({n})" if what == "node" else _current(solution.parts[n], w)


def step_blocks(solution: Solution, w: Writer = TEXT, level: int = 1, brief: bool = False) -> list[tuple]:
    """El planteamiento, en orden: corrientes de cada nudo, ecuaciones añadidas, matriz y solución.

    `level` es el de los títulos: 2 si va dentro de otro apartado. `brief` se salta las explicaciones.
    """
    number_of = iter(("1. ", "2. ", "3. ", "4. ") if level == 1 else [""] * 4)
    names = [_unknown_name(solution, unknown, w) for unknown in solution.unknowns]
    blocks = [("title", next(number_of) + tr("Corrientes de cada nudo"), level),
              ("text", tr("Las corrientes que salen de cada nudo suman 0. V(n) es la tensión del nudo n; la tierra es el "
                          "nudo 0, con V(0) = 0."))]
    for n in range(1, len(solution.nodes)):
        blocks += [("text", tr("Nudo {} ({}):", n, ", ".join(map(w.inline, _touching(solution, n, w))))),
                   ("rows", [[_node_equation(solution, n, w)]])]
    blocks += _where(solution, w)
    blocks.append(("title", next(number_of) + tr("Ecuaciones que añaden las fuentes de tensión"), level))
    added = [k for what, k in solution.unknowns if what == "current"]
    if added:
        blocks += [("text", tr("Una por cada corriente desconocida. Un contacto cerrado, un fusible, un amperímetro o una "
                               "bobina en continua son fuentes de 0 V. Las bobinas acopladas y el transformador añaden dos.")),
                   ("rows", [[f"{w.name(solution.parts[k].label)}:", _added_equation(solution, k, w)] for k in added])]
    else:
        blocks.append(("text", tr("Ninguna: no hay corrientes desconocidas.")))
    values = [solution.potentials[n] if what == "node" else solution.currents[n] for what, n in solution.unknowns]
    blocks += [("title", next(number_of) + tr("Sistema"), level),
               ("text", tr("Una fila por ecuación, en el mismo orden, en unidades del SI.")),
               ("system", names, [list(map(_short, row)) for row in solution.matrix], list(map(_short, solution.known))),
               ("title", next(number_of) + tr("Solución"), level),
               ("rows", [[f"{name} =", *map(w.amount, both(solution, value, "V" if what == "node" else "A"))]
                         for name, value, (what, _) in zip(names, values, solution.unknowns)])]
    return blocks if not brief else [b for b in blocks if b[0] != "text" or b[1].endswith(":")]


def as_text(blocks: list[tuple], width: int = 78) -> str:
    """Los trozos, en renglones de `width` columnas. Todo menos la matriz, que no se puede partir."""
    pieces = []
    for n, (what, *content) in enumerate(blocks):
        if what in ("title", "text"):
            pieces.append(_fold(content[0].upper() if what == "title" else content[0], width))
        elif what in ("rows", "notes") and content[0]:
            pieces.append(_fold("\n".join(f"    {line}" for line in columns(content[0]).splitlines()), width))
        elif what == "system":
            names, matrix, known = content
            rows = [[*names, "", ""]] + [[*row, "=", value] for row, value in zip(matrix, known)]
            pieces.append(columns(rows, right=True) if names else "")
        else:
            continue
        glued = what == "text" and content[0].endswith(":") and n + 1 < len(blocks)
        pieces.append("\n" if glued else "\n\n")
    return "".join(pieces).rstrip("\n")


def steps(solution: Solution, width: int = 78) -> str:
    """Los pasos, en texto."""
    return as_text([("text", frequency_text(solution)), *step_blocks(solution)], width)
