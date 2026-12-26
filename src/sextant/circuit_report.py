"""La solución de un circuito en texto: los resultados y los pasos.

Dos funciones, results() y steps(), que dan texto con las columnas alineadas; no saben nada de Textual.
Los nudos se escriben V(1), V(2)... y las corrientes, I(R₁): así no se confunden con una fuente V₁.
"""

import cmath
import math
import textwrap

from sextant.circuit_solver import (
    Part, Solution, current_terms, has_unknown_current, leaving,
)
from sextant.circuits import KINDS, Device
from sextant.format import columns, number, pretty_label
from sextant.i18n import tr

PREFIXES = {-12: "p", -9: "n", -6: "µ", -3: "m", 0: "", 3: "k", 6: "M", 9: "G"}


# --- Números ---

def _scale(size: float) -> int:
    """El prefijo que deja un número entre 1 y 1000: 0.012 → −3"""
    if not size or not math.isfinite(size):
        return 0
    power = 3 * math.floor(math.log10(size) / 3 + 1e-12)
    if float(f"{size / 10 ** power:.5g}") >= 1000:        # 999.9999 se escribe 1000: mejor 1 k
        power += 3
    return min(max(power, -12), 9)


def real_text(value: float, unit: str) -> str:
    """0.0123, 'A' → '12.3 mA'"""
    power = _scale(abs(value))
    return f"{number(value / 10 ** power + 0.0)} {PREFIXES[power]}{unit}"


def _rounded(z: complex) -> complex:
    """Quita la parte real o la imaginaria que solo es redondeo."""
    size = abs(z)
    return complex(*(0.0 if abs(x) <= 1e-9 * size else x for x in (z.real, z.imag)))


def rect_text(value: complex, unit: str) -> str:
    """En binómica: '(6.6332 − 10.419j) A'"""
    z = _rounded(value)
    if not z.imag:
        return real_text(z.real, unit)
    power = _scale(abs(z))
    a, b = z.real / 10 ** power, z.imag / 10 ** power
    text = f"{number(b)}j" if not a else f"({number(a)} {'-' if b < 0 else '+'} {number(abs(b))}j)"
    return f"{text} {PREFIXES[power]}{unit}"


def polar_text(value: complex, unit: str) -> str:
    """En polar: '12.352 ∠ -57.52° A'"""
    z = _rounded(value)
    power = _scale(abs(z))
    angle = math.degrees(cmath.phase(z)) if z else 0
    return f"{number(abs(z) / 10 ** power)} ∠ {angle:.2f}° {PREFIXES[power]}{unit}"


def _both(solution: Solution, value: complex, unit: str) -> list[str]:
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


# --- Nombres ---

def shown(label: str) -> str:
    """'R_1' → 'R₁', 'T_1, primario' → 'T₁, primario'"""
    name, comma, rest = label.partition(", ")
    return pretty_label(name) + comma + rest


def _current(part: Part) -> str:
    return f"I({shown(part.label)})"


def _difference(plus: int, minus: int) -> str:
    """V(1) − V(2); la tierra vale 0 y no se escribe."""
    if plus == minus:
        return "0"
    if not minus:
        return f"V({plus})"
    return f"V({plus}) − V({minus})" if plus else f"−V({minus})"


def _times(factor: str, difference: str) -> str:
    return f"{factor}·{difference}" if difference.startswith("V") and "−" not in difference else f"{factor}·({difference})"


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

def _touching(solution: Solution, node: int) -> str:
    """Lo que toca un nudo, para saber cuál es: 'V₁, R₁'"""
    names = [shown(p.label).partition(", ")[0] for p in solution.parts if node in (p.plus, p.minus)]
    return ", ".join(dict.fromkeys(names))


def _power(solution: Solution, k: int) -> tuple[float, float]:
    """P y Q de una rama: 0 si no son mayores que su redondeo."""
    power, noise = solution.power(k), solution.power_noise(k)
    return tuple(0.0 if abs(x) <= noise else x for x in (power.real, power.imag))


def _power_lines(solution: Solution, k: int) -> list[str]:
    """S, P y Q de una rama, y si las absorbe o las cede."""
    parts = _power(solution, k)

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
        where = tr("la tierra") if n == 0 else ", ".join(map(pretty_label, node.names)) or _touching(solution, n)
        rows.append([f"V({n})", *_both(solution, solution.potentials[n], "V"), where])
    lines += [columns(rows), "", tr("ELEMENTOS"), ""]
    for k, part in enumerate(solution.parts):
        kind = KINDS[solution.circuit.elements[part.owner].kind].label
        name = shown(part.label)
        lines.append(f"{name} · {_way(solution, k)}" if name.startswith(kind) else f"{name} · {kind} · {_way(solution, k)}")
        if solution.voltages[k] is not None:
            for name, value, unit in (("V", solution.voltages[k], "V"), ("I", solution.currents[k], "A")):
                lines.append(f"    {name} = " + "  =  ".join(_both(solution, value, unit)))
            lines += [f"    {line}" for line in _power_lines(solution, k)]
        lines.append("")
    lines += [tr("BALANCE DE POTENCIAS"), "", *balance(solution), "",
              tr("✓ La potencia cedida es igual a la absorbida, y la solución cumple la ecuación propia de cada "
                 "elemento.")]
    if solution.notes:
        lines += ["", tr("AVISOS"), "", *solution.notes]
    return _fold("\n".join(lines), width)


def balance(solution: Solution) -> list[str]:
    """Lo que se absorbe y lo que se cede, en P y en Q. La suma es 0, salvo el redondeo."""
    count = range(len(solution.parts))
    powers, noise = [_power(solution, k) for k in count], sum(map(solution.power_noise, count))
    rows = [["", tr("absorbida"), tr("cedida"), tr("suma")]]
    for name, unit, values in zip("PQ", ("W", "VAr"), zip(*powers)):
        if name == "P" or solution.ac:
            taken, given = sum(x for x in values if x > 0), -sum(x for x in values if x < 0)
            total = taken - given
            rows.append([name, real_text(taken, unit), real_text(given, unit),
                         real_text(0.0 if abs(total) <= noise else total, unit)])
    return columns(rows).splitlines()


# --- Pasos ---

def _signed(terms: list[tuple[int, str]]) -> str:
    """[(1, 'a'), (−1, 'b')] → 'a − b'"""
    text = "".join((" − " if sign < 0 else " + ") + term for sign, term in terms)
    return text[3:] if text.startswith(" + ") else "−" + text[3:] if text else "0"


def _node_equation(solution: Solution, node: int) -> str:
    """La suma de las corrientes que salen de un nudo, con admitancias y tensiones."""
    terms = []
    for part in solution.parts:
        sign = leaving(part, node)
        if not sign or part.law == "open":
            continue
        if part.law == "impedance":       # hacia el otro extremo: Y·(V(nudo) − V(otro))
            other = part.minus if part.plus == node else part.plus
            terms.append((1, _times(f"Y({shown(part.label)})", _difference(node, other))))
        else:
            terms.append((sign, _current(part)))
    return _signed(terms) + " = 0"


def _driven(solution: Solution, part: Part) -> str:
    """Lo que da una fuente dependiente, con las incógnitas del sistema: '3·Y(R₁)·V(1)'"""
    control = solution.parts[part.control]
    unit = KINDS[solution.circuit.elements[part.owner].kind].unit
    gain = _value(solution, part.value, {"ohm": "Ω", "siemens": "S"}.get(unit, "")).strip()
    if part.controlled_by == "voltage":
        return _times(gain, _difference(control.plus, control.minus))
    if control.law == "impedance":
        ends = (control.minus, control.plus) if control.leaves_plus else (control.plus, control.minus)
        return _times(f"{gain}·Y({shown(control.label)})", _difference(*ends))
    return "0" if control.law == "open" else f"{gain}·{_current(control)}"


def _where(solution: Solution) -> list[str]:
    """Qué es cada admitancia y cada corriente de las ecuaciones."""
    admittances, unknown, given = [], [], []
    for k, part in enumerate(solution.parts):
        name = shown(part.label)
        element = solution.circuit.elements[part.owner]
        if part.law == "impedance":
            z = part.value
            how = rect_text(z, "Ω")
            if solution.ac and element.kind.endswith("capacitor"):
                how = tr("1/(jωC) = {}", how)
            elif solution.ac and element.kind.endswith("inductor"):
                how = tr("jωL = {}", how)
            admittances.append([f"Z({name}) = {how}", f"Y({name}) = 1/Z = {rect_text(1 / z, 'S')}"])
        elif has_unknown_current(solution.parts, k):
            start, end = (part.minus, part.plus) if part.leaves_plus else (part.plus, part.minus)
            unknown.append([_current(part), tr("la corriente de {}, del nudo {} al {} por dentro del elemento", name, start, end)])
        elif part.law == "current":
            given.append(f"{_current(part)} = {_value(solution, part.value, 'A')}")
        elif part.law == "current of":
            given.append(f"{_current(part)} = {_driven(solution, part)}")
    lines = []
    for title, rows in ((tr("Admitancias:"), admittances), (tr("Corrientes que son incógnitas, y su sentido:"), unknown)):
        if rows:
            lines += [title, *(f"    {line}" for line in columns(rows).splitlines()), ""]
    if given:
        lines += [tr("Corrientes que dan las fuentes de corriente:"), *(f"    {line}" for line in given), ""]
    return lines


def _added_equation(solution: Solution, k: int) -> str:
    """La ecuación que añade una rama con la corriente desconocida."""
    part, parts = solution.parts[k], solution.parts
    across = _difference(part.plus, part.minus)
    if part.law == "voltage":
        return f"{across} = {_value(solution, part.value, 'V')}"
    if part.law == "voltage of":
        return f"{across} = {_driven(solution, part)}"
    if part.law == "current of":
        return f"{_current(part)} = {_driven(solution, part)}"
    mate = parts[part.mate]
    if part.law == "coupled":
        return f"{across} = {rect_text(part.value, 'Ω')}·{_current(part)} " \
               + _plus(part.mutual, f"·{_current(mate)}")
    ratio = number(abs(part.value))
    sign = "−" if part.value.real < 0 else ""
    if k < part.mate:
        return f"{across} = " + _times(sign + ratio, _difference(mate.plus, mate.minus))
    return f"{sign}{ratio}·{_current(mate)} + {_current(part)} = 0"


def _plus(value: complex, rest: str) -> str:
    """Un sumando con su signo delante: '− 3j Ω·I(...)'"""
    negative = value.imag < 0
    return f"{'−' if negative else '+'} {rect_text(-value if negative else value, 'Ω')}{rest}"


def _short(z: complex) -> str:
    """Un número de la matriz, con 4 cifras: '0.02547-0.04j'"""
    z = _rounded(z)
    if not z.imag:
        return f"{z.real:.4g}"
    return (f"{z.real:.4g}" if z.real else "") + (f"{z.imag:+.4g}j" if z.real else f"{z.imag:.4g}j")


def _unknown_name(solution: Solution, unknown: tuple[str, int]) -> str:
    what, n = unknown
    return f"V({n})" if what == "node" else _current(solution.parts[n])


def steps(solution: Solution, width: int = 78) -> str:
    """El planteamiento, en orden: corrientes de cada nudo, ecuaciones añadidas, matriz y solución.

    Todo va en renglones de `width` columnas menos la matriz, que no se puede partir.
    """
    names = [_unknown_name(solution, unknown) for unknown in solution.unknowns]
    lines = [frequency_text(solution), "", tr("1. CORRIENTES DE CADA NUDO"), "",
             tr("Las corrientes que salen de cada nudo suman 0. V(n) es la tensión del nudo n; la tierra es el "
                "nudo 0, con V(0) = 0."), ""]
    for n in range(1, len(solution.nodes)):
        lines.append(tr("Nudo {} ({}):", n, _touching(solution, n)))
        lines += [f"    {_node_equation(solution, n)}", ""]
    lines += _where(solution)
    lines += [tr("2. ECUACIONES QUE AÑADEN LAS FUENTES DE TENSIÓN"), ""]
    added = [k for what, k in solution.unknowns if what == "current"]
    if added:
        lines += [tr("Una por cada corriente desconocida. Un contacto cerrado, un fusible, un amperímetro o una bobina "
                     "en continua son fuentes de 0 V. Las bobinas acopladas y el transformador añaden dos."), "",
                  columns([[f"    {shown(solution.parts[k].label)}:", _added_equation(solution, k)] for k in added])]
    else:
        lines.append(tr("Ninguna: no hay corrientes desconocidas."))
    lines += ["", tr("3. SISTEMA"), "", tr("Una fila por ecuación, en el mismo orden, en unidades del SI."), ""]
    rows = [[*names, "", ""]] + [[*map(_short, row), "=", _short(known)] for row, known in zip(solution.matrix, solution.known)]
    before, lines = _fold("\n".join(lines[:-1]), width), [tr("4. SOLUCIÓN"), ""]
    values = [solution.potentials[n] if what == "node" else solution.currents[n] for what, n in solution.unknowns]
    lines.append(columns([[f"{name} =", *_both(solution, value, "V" if what == "node" else "A")]
                          for name, value, (what, _) in zip(names, values, solution.unknowns)]) if names else "")
    return "\n".join([before, "", columns(rows, right=True), "", _fold("\n".join(lines), width)])
