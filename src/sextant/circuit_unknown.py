"""Hallar el valor de un elemento, escrito como «?», con el dato de una tensión o de una corriente.

Con todo lo demás fijo, el circuito es lineal: visto desde el elemento es su Thévenin, V = a + b·I, y
el dato es x = c + d·I. Si se conoce x entero (en continua, o con su ángulo), sale una ecuación de
primer grado. Si solo se conoce su módulo, una de segundo, que puede tener dos soluciones.

Cada una se comprueba en el circuito completo con solve(). circuit_report.py lo escribe.
"""

import cmath
import math
import re
from typing import NamedTuple

from sextant.circuit_report import TEXT, Writer, plus, polar_text, real_text, rect_text
from sextant.circuit_solver import (
    CAPACITORS, INDUCTORS, RESISTORS, Solution, amount, is_ac, labels, pulsation, solve, turned_off,
)
from sextant.circuits import KINDS, UNKNOWN, VALUE, Branch, Circuit
from sextant.format import number
from sextant.i18n import tr
from sextant.modules.units import parse_unit

CLOSE = 1e-6                          # error relativo admitido al comprobar una solución


class Unknown(NamedTuple):
    """Lo que se ha planteado para hallar un valor."""
    element: int                      # el puesto del elemento del «?»
    datum: int                        # el del dato
    what: str                         # "voltage" o "current": qué se conoce de él
    given: complex                    # el dato, en SI
    phasor: bool                      # False si solo se conoce su módulo
    drive: str                        # "current" si se ha planteado con la corriente del elemento, V = a + b·I;
    a: complex                        # "voltage", con su tensión, I = a + b·V
    b: complex
    c: complex                        # el dato: x = c + d·I, o c + d·V
    d: complex
    quadratic: tuple[float, float, float] | None    # A·p² + B·p + C = 0, si se conoce solo el módulo
    values: list[complex]             # las soluciones, en SI
    found: list[complex]              # lo que vale el dato con cada una
    discarded: list[float]            # las que no valen: negativas o 0
    places: list[complex]             # las que valen, en Ω: R, X o Z
    turn: complex                     # Z = R, Z = jX o Z = −jX: 1, j o −j
    leaves_plus: bool                 # la corriente del elemento sale por su +: V = −Z·I
    ac: bool


class Answer(NamedTuple):
    solutions: list[Solution]         # una o, con una incógnita, hasta dos
    unknown: Unknown | None


def solve_circuit(circuit: Circuit) -> Answer:
    """Resuelve un circuito, con incógnita o sin ella. ValueError si no se puede, con el motivo."""
    names = labels(circuit)
    unknown = [k for k, e in enumerate(circuit.elements) if e.value.strip() == UNKNOWN]
    data = [(k, what) for k, e in enumerate(circuit.elements) if isinstance(e, Branch)
            for what in ("voltage", "current") if getattr(e, f"{what}_value")]
    if not unknown and not data:
        return Answer([solve(circuit)], None)
    if not unknown:
        k, what = data[0]
        raise ValueError(tr("{} lleva un dato, pero no hay ninguna incógnita. Escribe ? en el valor que buscas",
                            getattr(circuit.elements[k], what)))
    if len(unknown) > 1:
        raise ValueError(tr("Hay {} incógnitas ({}), y solo se puede hallar una", len(unknown),
                            ", ".join(names[k] for k in unknown)))
    if len(data) != 1:
        raise ValueError(tr("{} es la incógnita: falta un dato, como U_R = 12 [V] en la tensión de un elemento",
                            names[unknown[0]]) if not data else
                         tr("Hay {} datos, y con uno basta para hallar {}", len(data), names[unknown[0]]))
    found = _find(circuit, unknown[0], *data[0])
    solutions = [solve(with_value(circuit, found, n)) for n in range(len(found.values))]
    for n, solution in enumerate(solutions):
        x = _reading(solution, found.datum, found.what)
        if abs(x - found.found[n]) > CLOSE * max(abs(x), abs(found.found[n])):
            raise ValueError(tr("La solución no cumple el dato: no se enseña. Es un fallo de Sextant"))
    return Answer(solutions, found)


def with_value(circuit: Circuit, unknown: Unknown, n: int) -> Circuit:
    """El circuito con una de las soluciones en el sitio de la incógnita, con todas sus cifras."""
    value, unit = unknown.values[n], KINDS[circuit.elements[unknown.element].kind].unit
    unit = {"ohm": "Ω", "farad": "F", "henry": "H", "volt": "V", "ampere": "A"}[unit]
    text = repr(value.real) if not value.imag else f"{abs(value)!r}∠{math.degrees(cmath.phase(value))!r}°"
    return circuit._replace(elements=[e._replace(value=f"{text} [{unit}]") if k == unknown.element else e
                                      for k, e in enumerate(circuit.elements)])


def _reading(solution: Solution, owner: int, what: str) -> complex:
    """La tensión o la corriente de un elemento de dos terminales."""
    k = next(k for k, part in enumerate(solution.parts) if part.owner == owner)
    return (solution.voltages if what == "voltage" else solution.currents)[k]


def precision(text: str, unit: str) -> float:
    """Cuánto puede haberse redondeado un dato: media unidad de su última cifra. '8.32∠33.7° [V]' → 0.0069"""
    match = VALUE.fullmatch(text)
    scale = abs((1 * parse_unit(match["unit"])).to(unit).magnitude)

    def half(number: str) -> float:
        digits, _, power = number.lower().partition("e")
        return 0.5 * 10 ** (int(power or 0) - len(digits.partition(".")[2]))

    if match["size"]:
        turned = abs(float(match["size"])) * math.radians(half(match["angle"]))
        return scale * math.hypot(half(match["size"]), turned)
    return scale * math.hypot(*(half(number) for number in (match["real"], match["a"], match["b"], match["b_only"]) if number))


# --- Planteamiento ---

def _find(circuit: Circuit, k: int, m: int, what: str) -> Unknown:
    element, name, ac = circuit.elements[k], labels(circuit)[k], is_ac(circuit)
    text = getattr(circuit.elements[m], f"{what}_value")
    datum, unit = getattr(circuit.elements[m], what), "volt" if what == "voltage" else "ampere"
    given = amount(text, unit)
    phasor = not ac or not re.fullmatch(r"[^∠j]*", VALUE.fullmatch(text)[0].partition("[")[0])
    source = KINDS[element.kind].source
    if not ac and given.imag:
        raise ValueError(tr("{}: en continua, un dato no lleva ángulo ni parte imaginaria", datum))
    if not phasor and given.real < 0:
        raise ValueError(tr("{}: un valor eficaz no puede ser negativo", datum))
    if not phasor and (source or element.kind == "impedance"):
        raise ValueError(tr("Para hallar {}, el dato de {} tiene que llevar su ángulo, como 12∠30° [{}]. Solo con el "
                            "módulo habría infinitas soluciones", name, datum, "V" if what == "voltage" else "A"))
    if not ac and element.kind in (*CAPACITORS, *INDUCTORS):
        raise ValueError(tr("{} no se puede hallar en continua: su valor no cambia nada", name))

    drive, (a, b), (c, d), leaves_plus = _lines(circuit, k, m, what, source, ac)
    common = dict(element=k, datum=m, what=what, given=given, phasor=phasor, drive=drive, a=a, b=b, c=c, d=d,
                  leaves_plus=leaves_plus, ac=ac)
    if not d or not a and not source:
        raise ValueError(tr("{} no depende de {}: con ese dato no se puede hallar", datum, name))
    if source:
        return Unknown(**common, quadratic=None, values=[(given - c) / d], found=[given], discarded=[], places=[], turn=1)

    # Una impedancia Z: su corriente sale de V = Z·I, y el dato queda x = (α·Z + β)/(γ·Z + δ).
    s = -1 if leaves_plus else 1
    alpha, beta, gamma, delta = (c * s, d * a - c * b, s, -b) if drive == "current" else (s * (d * a - c * b), c, -s * b, 1)
    if element.kind == "impedance":
        bottom = given * gamma - alpha
        z = (beta - given * delta) / bottom if bottom else 0
        if not z:
            raise ValueError(tr("Ninguna impedancia hace que {} sea {}", datum, _plain(text)))
        return Unknown(**common, quadratic=None, values=[z], found=[given], discarded=[], places=[z], turn=1)

    # Una resistencia, una bobina o un condensador: Z = p, j·p o −j·p, con p mayor que 0.
    turn = 1 if element.kind in RESISTORS else 1j if element.kind in INDUCTORS else -1j
    alpha, gamma = alpha * turn, gamma * turn

    def reading(p: float) -> complex:
        return (alpha * p + beta) / (gamma * p + delta)

    if not ac:                            # una recta: el valor sale directamente
        bottom = given * gamma - alpha
        quadratic, places = None, [((beta - given * delta) / bottom).real] if bottom else []
        good = [p for p in places if p > 0]
    elif phasor:                          # sobra un dato: se busca lo más cercano y se mira si es el redondeo
        quadratic, places = None, _nearest(alpha, beta, gamma, delta, given)
        good = [p for p in places if p > 0 and abs(reading(p) - given) <= precision(text, unit) + CLOSE * abs(given)]
        good = sorted(good, key=lambda p: abs(reading(p) - given))[:1]
    else:
        m2 = given.real ** 2
        quadratic = (abs(alpha) ** 2 - m2 * abs(gamma) ** 2,
                     2 * ((alpha * beta.conjugate()).real - m2 * (gamma * complex(delta).conjugate()).real),
                     abs(beta) ** 2 - m2 * abs(delta) ** 2)
        places = _roots(*quadratic)
        if not places:                    # el dato pasa del máximo, quizá solo por estar redondeado
            places = [p for p in _nearest(alpha, beta, gamma, delta, 0) if p > 0
                      and abs(abs(reading(p)) - given.real) <= precision(text, unit)]
        good = [p for p in places if p > 0]
    bad = [] if ac and phasor else [p for p in places if p <= 0]
    if not good:
        near = sorted((reading(p) for p in places if p > 0), key=lambda x: abs(x - given)) if phasor else []
        raise ValueError(_no_solution(name, datum, _plain(text), near, bad))
    omega = pulsation(circuit.frequency) if circuit.frequency else 0
    values = {1: lambda p: p, 1j: lambda p: p / omega, -1j: lambda p: 1 / (p * omega)}[turn]
    return Unknown(**common, quadratic=quadratic, values=[complex(values(p)) for p in good],
                   found=[reading(p) for p in good], discarded=bad, places=good, turn=turn)


def _lines(circuit: Circuit, k: int, m: int, what: str, source: str, ac: bool):
    """Las dos rectas, (a, b) del elemento y (c, d) del dato, y si su corriente sale por el +.

    Se resuelve dos veces con una fuente en el sitio del elemento: a 0, con las demás como están, y a 1,
    con las demás a 0. Si con una de corriente no hay solución, con una de tensión.
    """
    trouble = None
    for drive in ([source] if source else ["current", "voltage"]):
        other = "voltage" if drive == "current" else "current"
        try:
            rest, one = solve(circuit, instead={k: (drive, 0)}, ac=ac), solve(turned_off(circuit), instead={k: (drive, 1)}, ac=ac)
        except ValueError as error:
            trouble = trouble or error
            continue
        part = next(part for part in rest.parts if part.owner == k)
        return (drive, *((_reading(rest, owner, which), _reading(one, owner, which)) for owner, which in ((k, other), (m, what))),
                part.leaves_plus)
    raise trouble


def _roots(a: float, b: float, c: float) -> list[float]:
    """Las raíces reales de a·p² + b·p + c, de menor a mayor. Dos casi iguales son una."""
    size = max(abs(a), abs(b), abs(c))
    if abs(a) <= 1e-14 * size:
        return [-c / b] if b else []
    root = b * b - 4 * a * c
    if abs(root) <= 1e-12 * (b * b + abs(4 * a * c)):
        return [-b / (2 * a)]
    if root < 0:
        return []
    q = -(b + math.copysign(math.sqrt(root), b)) / 2      # sin restar dos números casi iguales
    return sorted({q / a, c / q})


def _nearest(alpha: complex, beta: complex, gamma: complex, delta: complex, given: complex) -> list[float]:
    """Los p en los que |x(p) − dato| es mínimo o máximo, con x = (α·p + β)/(γ·p + δ)."""
    top, low = (alpha - given * gamma, beta - given * delta), (gamma, complex(delta))
    n2, n1, n0 = abs(top[0]) ** 2, 2 * (top[0] * top[1].conjugate()).real, abs(top[1]) ** 2
    d2, d1, d0 = abs(low[0]) ** 2, 2 * (low[0] * low[1].conjugate()).real, abs(low[1]) ** 2
    return _roots(n2 * d1 - n1 * d2, 2 * (n2 * d0 - n0 * d2), n1 * d0 - n0 * d1)


def _plain(text: str) -> str:
    return text.replace("[", "").replace("]", "")


def _no_solution(name: str, datum: str, text: str, near: list[complex], bad: list[float]) -> str:
    """Por qué no hay solución: lo que da la ecuación, o lo más cerca que se puede quedar el dato."""
    if bad:
        return tr("Ningún valor de {} hace que {} sea {}: la ecuación da {}, y tiene que ser mayor que 0", name, datum,
                  text, tr(" y ").join(real_text(p, "Ω") for p in bad))
    if near:
        unit = "V" if text.endswith("V") else "A"
        return tr("Ningún valor de {} hace que {} sea {}. Lo más parecido que puede ser es {}", name, datum, text,
                  polar_text(near[0], unit))
    return tr("Ningún valor de {} hace que {} sea {}", name, datum, text)


# --- Los pasos ---

def value_text(circuit: Circuit, unknown: Unknown, n: int, w: Writer = TEXT) -> str:
    """El valor hallado: '9.6066 Ω', '10∠30° V'"""
    kind = KINDS[circuit.elements[unknown.element].kind]
    unit = {"ohm": "Ω", "farad": "F", "henry": "H", "volt": "V", "ampere": "A"}[kind.unit]
    value = unknown.values[n]
    return w.amount(polar_text(value, unit) if kind.source and value.imag else rect_text(value, unit))


def answer_blocks(circuit: Circuit, unknown: Unknown, w: Writer = TEXT) -> list[tuple]:
    """Lo que se buscaba y lo que sale, con las dos soluciones si las hay y la diferencia con el dato."""
    name = w.name(circuit.elements[unknown.element].name or labels(circuit)[unknown.element])
    datum, unit = _datum_name(circuit, unknown, w), "V" if unknown.what == "voltage" else "A"
    many = len(unknown.values) > 1
    rows = [[f"{name} = {value_text(circuit, unknown, n, w)}", *([w.words(tr("solución {}", n + 1))] if many else [])]
            for n in range(len(unknown.values))]
    blocks = [("title", tr("La incógnita"), 1), ("rows", rows)]
    given, found = unknown.given, unknown.found[0]
    if not unknown.phasor:
        given, found = abs(given), abs(found)
    if abs(given - found) > CLOSE * abs(given):
        blocks.append(("text", tr("El dato es {}, y con ese valor sale {}: una diferencia de {}, que cabe en el redondeo del "
                                  "dato.", *(w.inline(text) for text in (
                                      f"{datum} = {w.amount(_datum_text(given, unit))}", w.amount(_datum_text(found, unit)),
                                      w.amount(real_text(abs(given - found), unit)))))))
    return blocks


def _datum_text(value: complex, unit: str) -> str:
    return polar_text(value, unit) if complex(value).imag else real_text(complex(value).real, unit)


def _datum_name(circuit: Circuit, unknown: Unknown, w: Writer) -> str:
    name = w.name(getattr(circuit.elements[unknown.datum], unknown.what))
    return name if unknown.phasor else f"|{name}|"


def unknown_blocks(circuit: Circuit, unknown: Unknown, w: Writer = TEXT) -> list[tuple]:
    """Cómo se ha hallado: las dos rectas, la ecuación y sus soluciones."""
    u, element = unknown, circuit.elements[unknown.element]
    kind = KINDS[element.kind]
    name, datum = w.name(element.name or labels(circuit)[u.element]), _datum_name(circuit, u, w)
    x, unit = datum.strip("|"), "V" if u.what == "voltage" else "A"
    across, along = f"V({name})", f"I({name})"
    drive, other = (along, across) if u.drive == "current" else (across, along)
    drive_unit, other_unit = ("A", "V") if u.drive == "current" else ("V", "A")
    ratio = {"VA": "Ω", "AV": "S"}

    def line(rest: complex, slope: complex, of: str) -> str:
        """12 V − 2 Ω·I(R₁)"""
        per = "" if of == drive_unit else ratio[of + drive_unit]
        what = f"{w.dot}{name if kind.source else drive}"
        text = f"{w.amount(rect_text(rest, of))} {plus(slope, per, what, w)}" if rest else plus(slope, per, what, w)
        return text.removeprefix("+ ").replace(f"{w.minus} ", w.minus, 1) if not rest else text

    given = w.amount(_datum_text(u.given, unit))
    known = f"{datum} = {given}"
    blocks = [("title", tr("Cómo se halla la incógnita"), 1)]
    if kind.source:
        blocks += [("text", tr("Se busca {} con el dato {}. Lo demás no cambia, así que el dato depende de {} según una recta, "
                               "que sale de resolver el circuito dos veces: con {} a 0, y a 1 con las demás fuentes a 0.",
                               *map(w.inline, (name, known, name, name)))),
                   ("rows", [[f"{x} = {line(u.c, u.d, unit)}"]]), ("text", tr("Se iguala al dato y se despeja:")),
                   ("rows", [[f"{name} = {value_text(circuit, u, 0, w)}"]])]
        return blocks
    blocks.append(("text", tr("Se busca {} con el dato {}. Lo demás no cambia, así que la tensión y la corriente de {} están en "
                              "una recta, y el dato, en otra. Salen de resolver el circuito dos veces con una fuente en el "
                              "sitio de {}: a 0, y a 1 con las demás a 0.", *map(w.inline, (name, known, name, name)))))
    blocks.append(("rows", [[f"{other} = {line(u.a, u.b, other_unit)}"], [f"{x} = {line(u.c, u.d, unit)}"]]))
    how = {1: "Z = R", 1j: "Z = jX", -1j: f"Z = {w.minus}jX"}.get(u.turn, "") if element.kind != "impedance" else ""
    letter = "R" if u.turn == 1 and how else "X" if how else "Z"
    sign = w.minus if u.leaves_plus else ""
    blocks += [("text", tr("En {}, además:", w.inline(name))),
               ("rows", [[f"{across} = {sign}Z{w.dot}{along}", *([how] if how else [])]])]
    if u.quadratic:
        a, b, c = u.quadratic
        size = max(abs(a), abs(b), abs(c)) or 1
        terms = [(value / size, power) for value, power in ((a, f"{letter}{w.square}"), (b, letter), (c, ""))
                 if abs(value) > 1e-13 * size]
        text = " ".join(f"{(w.minus if v < 0 else '+')} {w.amount(number(abs(v)))}{w.dot + p if p else ''}" for v, p in terms)
        text = text[2:] if text.startswith("+ ") else text.replace(f"{w.minus} ", w.minus, 1)
        blocks += [("text", tr("Del dato solo se conoce el módulo: al elevarlo al cuadrado sale una ecuación de segundo grado.")),
                   ("rows", [[f"{text} = 0"]])]
    elif u.phasor and how and u.ac:
        blocks.append(("text", tr("El dato lleva ángulo y sobra información: se toma el valor que más se acerca a él.")))
    else:
        blocks.append(("text", tr("Se iguala al dato y se despeja:")))
    omega = {1j: f"L = X/{w.omega}", -1j: f"C = 1/({w.omega}X)"}.get(u.turn, "") if how else ""
    rows = [[f"{letter} = {w.amount(rect_text(place, 'Ω'))}",
             *([f"{omega} = {value_text(circuit, u, n, w)}"] if omega else [])] for n, place in enumerate(u.places)]
    rows += [[f"{letter} = {w.amount(real_text(place, 'Ω'))}", w.words(tr("no vale: tiene que ser mayor que 0"))]
             for place in u.discarded]
    blocks.append(("rows", rows))
    if len(u.values) > 1:
        blocks.append(("text", tr("Las dos valen: con cualquiera de ellas, el circuito entero cumple el dato.")))
    return blocks
