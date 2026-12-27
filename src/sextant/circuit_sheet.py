"""Un circuito, escrito en la Hoja: sus datos y sus ecuaciones de nudos, para resolverlas allí con Ctrl+R.

Van las ecuaciones y no solo los resultados: así se puede cambiar un dato y volver a resolver. Son las
mismas de los pasos (circuit_report.py), con las impedancias en líneas aparte.
"""

import math
import re

from sextant.circuit_solver import CAPACITORS, INDUCTORS, RESISTORS, SHORTS, Part, Solution, has_unknown_current, leaving
from sextant.circuit_unknown import Answer, value_text
from sextant.circuits import KINDS, UNKNOWN, VALUE, Branch
from sextant.evaluator import reserved_names
from sextant.i18n import tr
from sextant.sheet import assigned_names
from sextant.solver import SYMBOLS

START = 5                             # cifras de un valor inicial: se lee mejor, y la Hoja lo afina
UNITS = {"ohm": "Ω", "siemens": "S", "": "", "ratio": ""}


class _Names:
    """Da nombres que no están en la hoja ni en Sextant."""

    def __init__(self, sheet: str, circuit) -> None:
        # Una incógnita de la hoja no está asignada, pero también es suya.
        self.used = assigned_names(sheet) | set(re.findall(r"[^\W\d]\w*", sheet)) | (reserved_names() - SYMBOLS)
        self.own = {name for e in circuit.elements for name in (e.name, getattr(e, "voltage", ""), getattr(e, "current", ""))}

    def new(self, name: str, mine: bool = False) -> str:
        """`name`, si está libre; si no, name_2, name_3... `mine` si es un nombre del circuito."""
        n, free = 1, name
        while free in self.used or free in self.own and not (mine and n == 1):
            n += 1
            free = f"{name}_{n}"
        self.used.add(free)
        return free

    def series(self, prefixes: tuple[str, ...], count: int) -> list[str]:
        """Nombres numerados, U_1, U_2..., con el primer prefijo que los tenga todos libres."""
        for prefix in prefixes:
            found = [f"{prefix}{k}" for k in range(1, count + 1)]
            if not (self.used | self.own) & set(found):
                self.used.update(found)
                return found
        return [self.new(name) for name in found]


def code(text: str) -> str:
    """Un valor del circuito, como se escribe en la Hoja: '230∠30° [V]' → 'rect(230 [V], 30)'"""
    match = VALUE.fullmatch(text)
    unit = f" [{match['unit']}]" if match["unit"] else ""
    if match["size"]:
        return f"rect({match['size']}{unit}, {match['angle']})"
    if match["real"]:
        return match["real"].lstrip("+") + unit
    return f"({text.partition('[')[0].strip().replace(' ', '').replace('*', '')}){unit}".replace("j", "*j")


def _si(value: complex, unit: str, digits: int = 12) -> str:
    """Un valor calculado por el resolvedor, en SI."""
    tail = f" [{unit}]" if unit else ""
    if not value.imag:
        return f"{value.real:.{digits}g}{tail}"
    return f"({value.real:.{digits}g} {'-' if value.imag < 0 else '+'} {abs(value.imag):.{digits}g}*j){tail}"


def sheet_lines(circuit, answer: Answer, n: int = 0, sheet: str = "") -> str:
    """Las líneas que se añaden a la hoja `sheet`, con la solución `n` como valor inicial si hay incógnita."""
    solution, unknown = answer.solutions[n], answer.unknown
    names, parts = _Names(sheet, circuit), solution.parts
    data: list[str] = []                  # los datos
    guesses: list[str] = []               # el valor inicial y los límites de la incógnita
    impedances: list[str] = []
    equations: list[str] = []
    nodes = ["", *names.series(("U_", "V_n", "U_n"), len(solution.nodes) - 1)]

    def across(plus: int, minus: int) -> str:
        """U_1 - U_2; la tierra no se escribe."""
        if plus == minus:
            return "0 [V]"
        return " - ".join(filter(None, (nodes[plus], nodes[minus]))) if plus else f"-{nodes[minus]}"

    omega = _omega(circuit, solution, names, data)
    values = [_value(circuit, solution, k, unknown, n, names, omega, data, guesses, impedances) for k in range(len(parts))]
    currents: list[str] = []              # lo que vale la corriente de cada rama, en una expresión
    for k, part in enumerate(parts):
        element = circuit.elements[part.owner]
        named = getattr(element, "current", "")
        if part.law == "impedance":
            ends = (part.minus, part.plus) if part.leaves_plus else (part.plus, part.minus)
            currents.append(f"{_wrapped(across(*ends))}/{values[k]}")
        elif part.law == "open":
            currents.append("0 [A]")
        elif has_unknown_current(parts, k):
            currents.append(names.new(named or f"I_{_plain(part.label)}", bool(named)))
        else:
            currents.append(values[k])    # una fuente de corriente, o una dependiente que se completa abajo

    def driven(part: Part, k: int) -> str:
        control = parts[part.control]
        what = across(control.plus, control.minus) if part.controlled_by == "voltage" else currents[part.control]
        return f"{values[k]}*{_wrapped(what)}"

    for k, part in enumerate(parts):
        if part.law == "current of" and not has_unknown_current(parts, k):
            currents[k] = driven(part, k)
    for node in range(1, len(nodes)):
        equations.append(_node(parts, node, across, currents, values, f'  "{tr("nudo")} {node}"'))
    for k, part in enumerate(parts):
        if not has_unknown_current(parts, k):
            continue
        left = across(part.plus, part.minus)
        if part.law == "voltage":
            equations.append(f"{left} = {values[k]}")
        elif part.law == "voltage of":
            equations.append(f"{left} = {driven(part, k)}")
        elif part.law == "current of":
            equations.append(f"{currents[k]} = {driven(part, k)}")
        elif part.law == "coupled":
            own, mutual = values[k]
            equations.append(f"{left} = {own}*{currents[k]} {'+' if _same_way(parts, k) else '-'} {mutual}*{currents[part.mate]}")
        else:                             # transformador: V1 = n·V2, I2 = −n·I1
            mate, ratio = parts[part.mate], values[k]
            sign = "-" if part.value.real < 0 else ""
            if k < part.mate:
                equations.append(f"{left} = {sign}{ratio}*{_wrapped(across(mate.plus, mate.minus))}")
            else:
                equations.append(f"{currents[k]} = {'' if sign else '-'}{ratio}*{currents[part.mate]}")
    equations += _named(circuit, solution, across, currents, names)
    if guesses:
        name = guesses[0].partition(" ~")[0]
        equations.append(_datum(circuit, solution, unknown, across, currents, name))
    # De dónde parte la Hoja: le dice la unidad de cada incógnita y, si hay dos soluciones, cuál se quiere.
    guesses += [f"{node} ~ {_si(v, 'V', START)}" for node, v in zip(nodes[1:], solution.potentials[1:])]
    guesses += [f"{currents[k]} ~ {_si(solution.currents[k], 'A', START)}" for k in range(len(parts)) if has_unknown_current(parts, k)]
    title = tr("Circuito: datos y ecuaciones de los nudos. Se resuelve con Ctrl+R")
    lines = [f'"{title}"', *data, *impedances, *guesses, *equations]
    if unknown and len(unknown.values) > 1:
        lines.append("// " + tr("La otra solución es {} = {}", circuit.elements[unknown.element].name or "?",
                                value_text(circuit, unknown, 1 - n)))
    return "\n".join(lines) + "\n"


def _wrapped(text: str) -> str:
    return f"({text})" if " " in text and "[" not in text or text.startswith("-") else text


def _plain(label: str) -> str:
    """'T_1, primario' → 'T_1_primario'"""
    return re.sub(r"\W+", "_", label).strip("_")


def _omega(circuit, solution: Solution, names: _Names, data: list[str]) -> str:
    """Escribe la frecuencia, si algún elemento la usa, y devuelve el nombre de ω."""
    kinds = {circuit.elements[p.owner].kind for p in solution.parts}
    if not solution.ac or not kinds & {*CAPACITORS, *INDUCTORS, "coupled inductors"}:
        return ""
    w = names.new("w")
    if "rad" in circuit.frequency:
        data.append(f"{w} = {circuit.frequency}")
    else:
        f = names.new("f")
        data += [f"{f} = {circuit.frequency}", f"{w} = 2*pi*{f} [rad/s]"]
    return w


def _value(circuit, solution: Solution, k: int, unknown, n: int, names: _Names, omega: str, data: list[str],
           guesses: list[str], impedances: list[str]):
    """Escribe el dato de una rama y devuelve con qué nombre entra en las ecuaciones."""
    part = solution.parts[k]
    element = circuit.elements[part.owner]
    kind = KINDS[element.kind]
    if part.law == "open":
        return ""
    reactive = solution.ac and element.kind in (*CAPACITORS, *INDUCTORS)
    if part.law == "coupled":
        first = k < part.mate
        text = element.primary if first else element.secondary
        own = names.new(f"{_plain(element.name) or 'L'}_{1 if first else 2}")
        data.append(f"{own} = {code(text)}")
        z = names.new(f"Z_{own}")
        impedances.append(f"{z} = j*{omega}*{own}")
        if first:
            m = names.new(element.name or "M", bool(element.name))
            data.append(f"{m} = {code(element.value)}")
            z_m = names.new(f"Z_{m}")
            impedances.append(f"{z_m} = j*{omega}*{m}")
        else:
            z_m = impedances[-2].partition(" =")[0]
        return z, z_m
    if part.law == "voltage" and element.kind in SHORTS or part.law == "voltage" and not part.value:
        return "0 [V]"
    if part.owner == getattr(unknown, "element", None):
        name = names.new(element.name or "X_1", bool(element.name))
        unit = {"ohm": "Ω", "farad": "F", "henry": "H", "volt": "V", "ampere": "A"}[kind.unit]
        if _overdetermined(circuit, unknown):     # con más datos que incógnitas, la Hoja no lo resolvería
            data.append(f'{name} = {_si(unknown.values[n], unit)}  "{tr("hallado por el editor de circuitos")}"')
        else:
            guesses.append(f"{name} ~ {_si(unknown.values[n], unit, START)}")
            if not unknown.ac and element.kind in RESISTORS:
                guesses.append(f"{name} >= 0 [{unit}]")
    elif part.law == "transformer":
        if k > part.mate:
            return data[-1].partition(" =")[0]
        name = names.new(element.name or "n", bool(element.name))
        data.append(f"{name} = {abs(part.value):.12g}")
        return name
    elif element.value and _direct(solution, part, element):
        name = names.new(element.name or f"X_{part.owner + 1}", bool(element.name))
        data.append(f"{name} = {code(element.value)}")
    else:                                 # un trozo de un potenciómetro, por ejemplo
        name = names.new(_plain(part.label) if part.label.split(",")[0].isidentifier() else f"X_{part.owner + 1}")
        unit = {"impedance": "Ω", "voltage": "V", "current": "A"}.get(part.law, UNITS.get(kind.unit, ""))
        data.append(f"{name} = {_si(part.value, unit)}")
    if not reactive:
        return name
    z = names.new(f"Z_{name}")
    impedances.append(f"{z} = 1/(j*{omega}*{name})" if element.kind in CAPACITORS else f"{z} = j*{omega}*{name}")
    return z


def _direct(solution: Solution, part: Part, element) -> bool:
    """True si el valor escrito en el elemento es, tal cual, el de la rama."""
    return isinstance(element, Branch) and bool(VALUE.fullmatch(element.value)) and element.value.strip() != UNKNOWN \
        and element.kind != "fuse"


def _node(parts: list[Part], node: int, across, currents: list[str], values: list, comment: str) -> str:
    """La ecuación de un nudo: lo que sale = lo que entra."""
    leave, enter = [], []
    for k, part in enumerate(parts):
        sign = leaving(part, node)
        if not sign or part.law == "open":
            continue
        if part.law == "impedance":
            other = part.minus if part.plus == node else part.plus
            leave.append(f"{_wrapped(across(node, other))}/{values[k]}")
        else:
            (leave if sign > 0 else enter).append(currents[k])
    return f"{' + '.join(leave) or '0 [A]'} = {' + '.join(enter) or '0 [A]'}{comment}"


def _same_way(parts: list[Part], k: int) -> bool:
    return (parts[k].mutual / 1j).real >= 0


def _named(circuit, solution: Solution, across, currents: list[str], names: _Names) -> list[str]:
    """Las tensiones y corrientes con nombre del circuito, que no estén ya."""
    lines = []
    for k, part in enumerate(solution.parts):
        element = circuit.elements[part.owner]
        if not isinstance(element, Branch) or solution.voltages[k] is None:
            continue
        if element.voltage:
            lines.append(f"{names.new(element.voltage, True)} = {across(part.plus, part.minus)}")
        if element.current and part.law != "open" and not has_unknown_current(solution.parts, k):
            lines.append(f"{names.new(element.current, True)} = {currents[k]}")
    return lines


def _overdetermined(circuit, unknown) -> bool:
    element = circuit.elements[unknown.element]
    return unknown.ac and unknown.phasor and not KINDS[element.kind].source and element.kind != "impedance"


def _datum(circuit, solution: Solution, unknown, across, currents: list[str], name: str) -> str:
    """La ecuación del dato: U_2 = 4 [V]

    Si solo se conoce el módulo, la incógnita es un número real, pero la Hoja resuelve el bloque con complejos.
    Por eso la ecuación lleva una parte imaginaria, que solo es 0 si la incógnita es real.
    """
    k = next(k for k, part in enumerate(solution.parts) if part.owner == unknown.datum)
    part, element = solution.parts[k], circuit.elements[unknown.datum]
    what = across(part.plus, part.minus) if unknown.what == "voltage" else currents[k]
    given = code(getattr(element, f"{unknown.what}_value"))
    if unknown.phasor:
        return f'{what} = {given}  "{tr("el dato")}"'
    return f'abs({what}) + j*({given})*im({name})/re({name}) = {given}  "{tr("el dato; la parte con j obliga a que {} sea real", name)}"'
