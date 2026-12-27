"""Resolver un circuito en continua o en alterna senoidal, por análisis nodal modificado.

Las incógnitas son la tensión de cada nudo respecto a la tierra, V(1), V(2)..., y la corriente de lo
que no se puede escribir como una admitancia: fuentes de tensión, contactos cerrados, fusibles,
amperímetros y bobinas de dos devanados. La alterna va con fasores en valor eficaz.

Cada elemento se parte en ramas (Part). Una rama tiene una tensión, de su + a su −, y una corriente
con su sentido; las dos, como están dibujadas. solve() da la solución ya comprobada: si no es única,
o si algo no cuadra, lanza un ValueError que dice qué lo causa. circuit_report.py la escribe.
"""

import math
from collections.abc import Mapping, Sequence
from typing import NamedTuple

from sextant.circuit_connections import Nets
from sextant.circuits import (
    KINDS, RATIO, UNKNOWN, VALUE, Branch, Circuit, Device, Point, check, inside, local, state_of,
)
from sextant.i18n import tr
from sextant.modules.units import parse_unit

DC = ("voltage source", "current source", "battery", "positive supply", "negative supply")
AC = ("ac voltage source", "ac current source")
RESISTORS = ("resistor", "variable resistor", "thermistor", "photoresistor", "lamp")
CAPACITORS = ("capacitor", "polarized capacitor", "variable capacitor")
INDUCTORS = ("inductor", "variable inductor")
SHORTS = ("fuse", "ammeter")          # y los contactos cerrados: 0 V, para conocer su corriente
SINGULAR = 1e-13                      # por debajo, el sistema no tiene solución única
CANCELLED = 1e-12                     # una suma más pequeña que esta parte de sus sumandos es 0
BALANCE = 1e-7                        # error relativo admitido al comprobar la solución
ROUNDING = 1e-14                      # el de redondeo de cada suma, respecto a lo que se suma en ella


class FrequencyError(ValueError):
    """Falta la frecuencia o no se entiende."""


class Part(NamedTuple):
    """Una rama: entre qué nudos va y qué ley cumple.

    `law` es "impedance" (V = value·I), "voltage" (V = value; un cortocircuito es 0 V), "current"
    (I = value), "open" (I = 0), una de las dependientes, "voltage of" y "current of" (value por la
    tensión o corriente de la rama `control`), "transformer" o "coupled" (dos devanados: el otro
    es `mate`, y `value` y `mutual` van en sus ecuaciones).
    """
    owner: int                        # el puesto de su elemento en el circuito
    label: str                        # "R_1", "T_1, primario"
    plus: int | None                  # el nudo de su +, y el de su −; None si no lleva a ningún sitio
    minus: int | None
    law: str
    value: complex = 0
    leaves_plus: bool = False         # True si su corriente sale por el +, como en una fuente
    control: int | None = None        # de una dependiente: el puesto de la rama que la controla
    controlled_by: str = ""           # y qué mira en ella: "voltage" o "current"
    mate: int | None = None
    mutual: complex = 0


class Node(NamedTuple):
    """Un nudo: sus puntos y los nombres que tiene en el dibujo. El 0 es la tierra."""
    points: list[Point]
    names: list[str]


class Solution(NamedTuple):
    circuit: Circuit
    omega: float | None               # rad/s; None en continua, y 0 en alterna si no hace falta
    nodes: list[Node]
    parts: list[Part]
    unknowns: list[tuple[str, int]]   # ("node", 1), ("current", 3): un nudo o una rama
    matrix: list[list[complex]]
    known: list[complex]              # los términos independientes
    potentials: list[complex]         # la tensión de cada nudo; la de la tierra es 0
    voltages: list[complex | None]    # de cada rama; None si está en el aire
    currents: list[complex]
    voltage_noise: list[float]        # lo que el redondeo puede haber cambiado cada tensión y cada corriente
    current_noise: list[float]
    notes: list[str]
    instead: Mapping[int, tuple[str, complex]] = {}     # los elementos que se han cambiado por una fuente

    @property
    def ac(self) -> bool:
        return self.omega is not None

    def power(self, k: int) -> complex:
        """La potencia compleja que absorbe una rama, S = V·I*. Negativa si la cede."""
        part = self.parts[k]
        absorbed = (self.voltages[k] or 0) * complex(self.currents[k]).conjugate()
        return -absorbed if part.leaves_plus else absorbed

    def power_noise(self, k: int) -> float:
        """Lo que el redondeo puede haber cambiado esa potencia."""
        v, i = abs(self.voltages[k] or 0), abs(self.currents[k])
        dv, di = self.voltage_noise[k], self.current_noise[k]
        return v * di + i * dv + dv * di + ROUNDING * v * i


# --- Datos ---

def amount(text: str, unit: str) -> complex:
    """'10 [kΩ]' → 10000; '230∠30° [V]' → 199.19 + 115j. En unidades del SI; el texto ya está revisado."""
    match = VALUE.fullmatch(text)
    if match["real"]:
        value = complex(float(match["real"]))
    elif match["size"]:
        angle = math.radians(float(match["angle"]))
        value = float(match["size"]) * complex(math.cos(angle), math.sin(angle))
    elif match["b_only"]:
        value = complex(0, float(match["b_only"]))
    else:
        value = complex(float(match["a"]), float(match["sign"] + match["b"]))
    return value * (1 * parse_unit(match["unit"])).to(unit).magnitude if unit else value


def read_frequency(text: str, unit: str) -> str:
    """Lo escrito en la casilla de f ("Hz") o de ω ("rad/s"), como se guarda: '50' → '50 [Hz]'"""
    text = text.strip().replace(",", ".")
    if not text:
        return ""
    match = VALUE.fullmatch(text)
    if match is None or not match["real"]:
        raise ValueError(tr("«{}»: escribe un número, como {}", text, "50" if unit == "Hz" else "314.16"))
    written = (match["unit"] or unit).strip()
    if ("rad" in written) != (unit == "rad/s"):
        raise ValueError(tr("«{}» es una pulsación: va en la casilla de ω", text) if unit == "Hz" else
                         tr("«{}» es una frecuencia: va en la casilla de f", text))
    if parse_unit(written).dimensionality != parse_unit("Hz").dimensionality:
        raise ValueError(tr("«{}»: esa unidad no es de frecuencia", text))
    if not 0 < float(match["real"]) < math.inf:
        raise ValueError(tr("La frecuencia tiene que ser mayor que 0"))
    return f"{match['real']} [{written}]"


def pulsation(frequency: str) -> float:
    """'50 [Hz]' → 314.159...; '314 [rad/s]' → 314. En rad/s."""
    match = VALUE.fullmatch(frequency)
    if match is None or not match["real"] or not match["unit"]:
        raise FrequencyError(tr("La frecuencia «{}» no se entiende: escríbela como 50 [Hz] o 314 [rad/s]", frequency))
    try:
        match = VALUE.fullmatch(read_frequency(frequency, "rad/s" if "rad" in match["unit"] else "Hz"))
    except ValueError as error:
        raise FrequencyError(str(error)) from None
    # Hz y rad/s son 1/s para Pint: el 2π se pone aquí, y solo aquí.
    if "rad" in match["unit"]:
        return (float(match["real"]) * parse_unit(match["unit"])).to("rad/s").magnitude
    return 2 * math.pi * float(match["real"]) * (1 * parse_unit(match["unit"])).to(parse_unit("Hz")).magnitude


def is_ac(circuit: Circuit) -> bool:
    """True si el circuito va en alterna. Un generador solo va en alterna si tiene ángulo o frecuencia."""
    kinds = {e.kind for e in circuit.elements}
    if any(kind in kinds for kind in AC):
        return True
    if any(kind in kinds for kind in DC):
        return False
    return "generator" in kinds and bool(
        circuit.frequency or any(e.kind == "generator" and VALUE.fullmatch(e.value) and amount(e.value, "volt").imag
                                 for e in circuit.elements))


def needs_frequency(circuit: Circuit) -> bool:
    """True si la frecuencia pinta algo: en alterna, o con un generador, que puede ser de las dos cosas."""
    return is_ac(circuit) or any(e.kind == "generator" for e in circuit.elements)


def labels(circuit: Circuit) -> list[str]:
    """Cómo se llama cada elemento en los resultados: su nombre o, si no tiene, 'amperímetro 2'."""
    counts: dict[str, int] = {}
    found = []
    for element in circuit.elements:
        if element.kind == "wire":
            found.append(element.current)
        elif element.name:
            found.append(element.name)
        else:
            counts[element.kind] = counts.get(element.kind, 0) + 1
            found.append(f"{KINDS[element.kind].label} {counts[element.kind]}")
    return found


def _joined(names: Sequence[str]) -> str:
    """['R_1', 'R_2', 'R_3'] → 'R_1, R_2 y R_3'"""
    names = list(dict.fromkeys(names))
    if len(names) == 1:
        return names[0]
    first, last = ", ".join(names[:-1]), names[-1]
    return tr("{} e {}", first, last) if last[0] in "Ii" else tr("{} y {}", first, last)


def _check_can_solve(circuit: Circuit, names: list[str], instead: Mapping[int, tuple[str, complex]] = {},
                     driven: bool = False) -> None:
    """Lo que se puede saber antes de plantear nada. Con `driven`, las fuentes ya se ponen aparte."""
    check(circuit)
    unknown = [name for k, (e, name) in enumerate(zip(circuit.elements, names))
               if e.value.strip() == UNKNOWN and k not in instead]
    if unknown:
        raise ValueError(tr("Falta un valor: {}", _joined(unknown)))
    elements = list(zip(circuit.elements, names))
    drawn = [name for e, name in elements if not KINDS[e.kind].solved]
    if drawn:
        raise ValueError(tr("No se resuelve: {}. Sextant solo lo dibuja", _joined(drawn)) if len(drawn) == 1 else
                         tr("No se resuelve: {}. Sextant solo los dibuja", _joined(drawn)))
    if not driven and not any(KINDS[e.kind].source and not KINDS[e.kind].control or KINDS[e.kind].net == "supply"
                              for e in circuit.elements):
        raise ValueError(tr("No hay ninguna fuente independiente: no hay nada que resolver"))
    direct = [name for e, name in elements if e.kind in DC]
    alternating = [name for e, name in elements if e.kind in AC]
    if direct and alternating:
        raise ValueError(tr("Hay fuentes de continua ({}) y de alterna ({}). Se resuelve un solo régimen cada vez: "
                            "quita unas u otras", _joined(direct), _joined(alternating)))
    if not any(KINDS[e.kind].net == "ground" for e in circuit.elements):
        raise ValueError(tr("Falta la tierra: pon una en el nudo que valga 0 V"))
    missing = [name for e, name in elements if not _has_value(circuit, e)]
    if missing:
        raise ValueError(tr("Falta un valor: {}", _joined(missing)))
    loose = [name for e, name in elements if KINDS[e.kind].control and not e.control]
    if loose:
        raise ValueError(tr("Falta de qué depende: {}", _joined(loose)))


def _has_value(circuit: Circuit, element: Branch | Device) -> bool:
    kind = KINDS[element.kind]
    if element.kind == "coupled inductors":
        return bool(element.value and element.primary and element.secondary)
    if kind.net == "supply":              # basta con que lo lleve una de las que se llaman igual
        return bool(element.value) or bool(element.name) and any(
            e.name == element.name and e.value for e in circuit.elements)
    return bool(element.value) or not kind.value_name or element.kind == "fuse"


# --- Nudos y ramas ---

def _named_wires(circuit: Circuit) -> tuple[list[int], list[str]]:
    """Los cables con el nombre de una corriente que se pueden abrir para medirla, y avisos de los que no."""
    good, notes = [], []
    for k, wire in enumerate(circuit.elements):
        if wire.kind != "wire" or not wire.current:
            continue
        others = [e for n, e in enumerate(circuit.elements) if n != k and n not in good]
        around = Nets([*others, *(Device("node", p) for p in (wire.start, wire.end))])
        tees = any(inside(p, wire.start, wire.end) for e in others for p in _ends(e))
        if tees:
            notes.append(tr("{}: su cable tiene uniones a la mitad y no se sabe de qué tramo es. Ponla en un "
                            "cable sin uniones", wire.current))
        elif around.of(wire.start) == around.of(wire.end):
            notes.append(tr("{}: hay otro cable en paralelo con el suyo, y no se sabe cómo se reparten la corriente",
                            wire.current))
        else:
            good.append(k)
    return good, notes


def _ends(element: Branch | Device) -> list[Point]:
    if isinstance(element, Branch):
        return [element.start, element.end]
    return [local(element, p) for p in KINDS[element.kind].terminals.values()]


class _Builder:
    """Va apuntando las ramas de cada elemento."""

    def __init__(self, circuit: Circuit, omega: float | None,
                 instead: Mapping[int, tuple[str, complex]] = {}) -> None:
        self.circuit, self.omega, self.instead = circuit, omega, instead
        self.labels = labels(circuit)
        self.parts: list[Part] = []
        self.split, self.notes = _named_wires(circuit)
        kept = [e for k, e in enumerate(circuit.elements) if k not in self.split]
        kept += [Device("node", p) for k in self.split for p in _ends(circuit.elements[k])]
        self.nets = Nets(kept)
        self.ground = next(self.nets.of(e.at) for e in circuit.elements if KINDS[e.kind].net == "ground")

    def add(self, k: int, start: Point, end: Point, law: str, value: complex = 0, label: str = "", **more) -> None:
        """Una rama de `start`, su +, a `end`. La corriente va en ese sentido, salvo con leaves_plus."""
        self.parts.append(Part(k, label or self.labels[k], self.nets.of(start), self.nets.of(end), law, value, **more))

    def amount(self, k: int, text: str, unit: str, kind: str = "") -> complex:
        """El valor de un elemento, revisado: 'positive' si no puede ser 0, negativo ni complejo."""
        value = amount(text, unit)
        if kind == "positive" and (value.imag or value.real <= 0):
            raise ValueError(tr("{}: su valor tiene que ser mayor que 0", self.labels[k]))
        if self.omega is None and value.imag:
            raise ValueError(tr("{}: en continua, un valor no lleva ángulo ni parte imaginaria", self.labels[k]))
        return value

    def element(self, k: int) -> None:
        element = self.circuit.elements[k]
        if isinstance(element, Device):
            self.device(k, element)
        elif element.kind != "wire" or k in self.split:
            self.branch(k, element)

    def branch(self, k: int, e: Branch) -> None:
        kind = KINDS[e.kind]
        # Con el + en `start` y la corriente hacia `end`, salvo en las fuentes, que tienen el + en `end`.
        plus_first = (not kind.source) != e.voltage_reversed
        ends = (e.start, e.end) if plus_first else (e.end, e.start)
        more = {"leaves_plus": plus_first == e.current_reversed}
        if k in self.instead:
            law, value = self.instead[k]
        elif e.kind in RESISTORS:
            law, value = "impedance", self.amount(k, e.value, "ohm", "positive")
        elif e.kind == "impedance":
            law, value = "impedance", self.amount(k, e.value, "ohm")
            if not value:
                raise ValueError(tr("{}: vale 0. Si es un cortocircuito, pon un cable", self.labels[k]))
        elif e.kind in CAPACITORS:
            value = self.amount(k, e.value, "farad", "positive")
            law, value = ("open", 0) if self.omega is None else ("impedance", 1 / (1j * self.omega * value))
        elif e.kind in INDUCTORS:
            value = self.amount(k, e.value, "henry", "positive")
            law, value = ("voltage", 0) if self.omega is None else ("impedance", 1j * self.omega * value)
        elif kind.control:
            law, value = f"{kind.source} of", self.amount(k, e.value, kind.unit)
            more["controlled_by"] = kind.control
        elif kind.source:
            law, value = kind.source, self.amount(k, e.value, kind.unit)
        elif e.kind == "wire" or e.kind in SHORTS or state_of(e) == "closed":
            law, value = "voltage", 0
        else:                             # un voltímetro o un contacto abierto
            law, value = "open", 0
        self.add(k, *ends, law, value, **more)

    def device(self, k: int, e: Device) -> None:
        at = {name: local(e, point) for name, point in KINDS[e.kind].terminals.items()}
        name = self.labels[k]
        if KINDS[e.kind].net == "supply":
            self.supply(k, e)
        elif e.kind == "potentiometer":
            total = self.amount(k, e.value, "ohm", "positive")
            for a, b, share in (("A", "W", e.position / 100), ("W", "B", 1 - e.position / 100)):
                self.add(k, at[a], at[b], "impedance" if share else "voltage", total * share, f"{name}, {a}–{b}")
        elif e.kind == "changeover switch":
            self.add(k, at["C"], at[state_of(e)], "voltage")
        elif e.kind == "wattmeter":
            self.add(k, at["I1"], at["I2"], "voltage", label=tr("{}, corriente", name))
            self.add(k, at["V1"], at["V2"], "open", label=tr("{}, tensión", name))
        elif e.kind in ("transformer", "coupled inductors"):
            self.windings(k, e, at)

    def supply(self, k: int, e: Device) -> None:
        """Una fuente de la tierra al nudo; las que se llaman igual son una sola."""
        same = [n for n, other in enumerate(self.circuit.elements)
                if n == k or e.name and KINDS[other.kind].net == "supply" and other.name == e.name]
        if same[0] != k:
            return
        text = next(self.circuit.elements[n].value for n in same if self.circuit.elements[n].value)
        value = self.amount(k, text, "volt")
        if value.real < 0 and e.kind == "positive supply":
            raise ValueError(tr("{}: una alimentación positiva no puede valer {}", self.labels[k], text))
        if value.real > 0 and e.kind == "negative supply":
            raise ValueError(tr("{}: una alimentación negativa lleva un valor negativo, como −{}", self.labels[k], text))
        self.parts.append(Part(k, self.labels[k], self.nets.of(e.at), self.ground, "voltage", value, leaves_plus=True))

    def windings(self, k: int, e: Device, at: dict[str, Point]) -> None:
        """Dos bobinas: la tensión va de 1 a 2 y la corriente entra por 1. `same` es −1 si los puntos están cruzados."""
        same = -1 if e.primary_dot_down != e.secondary_dot_down else 1
        first, second = tr("{}, primario", self.labels[k]), tr("{}, secundario", self.labels[k])
        n = len(self.parts)
        if e.kind == "transformer":
            if self.omega is None:
                raise ValueError(tr("{}: un transformador no funciona en continua", self.labels[k]))
            turns = RATIO.fullmatch(e.value)
            ratio = same * float(turns[1]) / float(turns[2])     # V primario / V secundario
            self.add(k, at["A1"], at["A2"], "transformer", ratio, first, mate=n + 1)
            self.add(k, at["B1"], at["B2"], "transformer", ratio, second, mate=n)
            return
        mutual, *own = (self.amount(k, text, "henry", "positive") for text in (e.value, e.primary, e.secondary))
        for (a, b), inductance, label, mate in ((("A1", "A2"), own[0], first, n + 1), (("B1", "B2"), own[1], second, n)):
            if self.omega is None:
                self.add(k, at[a], at[b], "voltage", 0, label)
            else:
                self.add(k, at[a], at[b], "coupled", 1j * self.omega * inductance, label, mate=mate,
                         mutual=same * 1j * self.omega * mutual)

    def connect_controls(self) -> None:
        """Busca la rama que controla cada fuente dependiente."""
        for n, part in enumerate(self.parts):
            if not part.controlled_by:
                continue
            name = self.circuit.elements[part.owner].control
            found = [m for m, other in enumerate(self.parts)
                     if getattr(self.circuit.elements[other.owner], part.controlled_by, "") == name]
            if not found:                 # la corriente de un cable que no se puede medir
                raise ValueError(tr("{} depende de {}, que no se puede calcular. {}", part.label, name,
                                    next((note for note in self.notes if note.startswith(name)), "")))
            self.parts[n] = part._replace(control=found[0])

    def number_nodes(self) -> list[Node]:
        """Numera los nudos de izquierda a derecha y de arriba abajo; la tierra es el 0.

        Los que solo tocan contactos abiertos no cuentan: no hay nada que saber de ellos.
        """
        points: dict[int, list[Point]] = {}
        for point, net in self.nets.known.items():
            if net is not None:
                points.setdefault(net, []).append(point)
        used = {net for part in self.parts for net in (part.plus, part.minus)
                if part.law != "open" or not KINDS[self.circuit.elements[part.owner].kind].states}
        order = sorted((net for net in points if net in used and net != self.ground),
                       key=lambda net: min((round(x, 6), -round(y, 6)) for x, y in points[net]))
        numbers = {net: n for n, net in enumerate([self.ground, *order])}
        self.parts = [p._replace(plus=numbers.get(p.plus), minus=numbers.get(p.minus)) for p in self.parts]
        names = {n: [] for n in numbers.values()}
        for e in self.circuit.elements:
            if e.kind in ("node", "terminal") or KINDS[e.kind].net == "supply":
                net = numbers.get(self.nets.of(e.at))
                if e.name and net is not None and e.name not in names[net]:
                    names[net].append(e.name)
        return [Node(points[net], names[n]) for net, n in numbers.items()]


# --- Ecuaciones ---

Terms = dict[tuple[str, int], complex]        # {("node", 1): 0.1, ("current", 3): -1}


def has_unknown_current(parts: list[Part], k: int) -> bool:
    """True si la corriente de una rama es una incógnita: no se puede escribir con las tensiones de los nudos."""
    part = parts[k]
    if part.law == "current of" and part.controlled_by == "current":
        return parts[part.control].law == "current of" and parts[part.control].controlled_by == "current"
    return part.law in ("voltage", "voltage of", "transformer", "coupled")


def voltage_terms(part: Part, factor: complex = 1) -> Terms:
    """La tensión de una rama con las de los nudos: V(plus) − V(minus). La de la tierra es 0."""
    if part.plus == part.minus:
        return {}
    return {("node", n): sign * factor for n, sign in ((part.plus, 1), (part.minus, -1)) if n}


def current_terms(parts: list[Part], k: int, factor: complex = 1) -> tuple[Terms, complex]:
    """La corriente de una rama, en su sentido: (con las incógnitas, lo que ya se conoce)"""
    part = parts[k]
    if has_unknown_current(parts, k):
        return {("current", k): factor}, 0
    if part.law == "impedance":
        return voltage_terms(part, (-factor if part.leaves_plus else factor) / part.value), 0
    if part.law == "current":
        return {}, factor * part.value
    if part.law == "current of":
        if part.controlled_by == "voltage":
            return voltage_terms(parts[part.control], factor * part.value), 0
        return current_terms(parts, part.control, factor * part.value)
    return {}, 0                          # abierto


def own_equation(parts: list[Part], k: int) -> list[tuple[Terms, complex]]:
    """La ecuación que añade una rama con la corriente desconocida: términos que suman 0, y lo conocido."""
    part = parts[k]
    if part.law == "voltage":
        return [(voltage_terms(part), 0), ({}, -part.value)]
    if part.law == "voltage of":
        control = parts[part.control]
        return [(voltage_terms(part), 0), (voltage_terms(control, -part.value), 0) if part.controlled_by == "voltage"
                else current_terms(parts, part.control, -part.value)]
    if part.law == "current of":
        return [({("current", k): 1}, 0), current_terms(parts, part.control, -part.value)]
    if part.law == "coupled":
        return [(voltage_terms(part), 0), ({("current", k): -part.value}, 0), ({("current", part.mate): -part.mutual}, 0)]
    if k < part.mate:                     # transformador: V₁ = n·V₂...
        return [(voltage_terms(part), 0), (voltage_terms(parts[part.mate], -part.value), 0)]
    return [({("current", part.mate): part.value}, 0), ({("current", k): 1}, 0)]     # ...y n·I₁ + I₂ = 0


def leaving(part: Part, node: int) -> int:
    """1 si la corriente de una rama sale de un nudo, −1 si entra y 0 si no lo toca o vuelve a él."""
    start, end = (part.minus, part.plus) if part.leaves_plus else (part.plus, part.minus)
    return (start == node) - (end == node)


def equations(nodes: list[Node], parts: list[Part]) -> tuple[list[tuple[str, int]], list[list[tuple[Terms, complex]]]]:
    """Las incógnitas y las ecuaciones: las corrientes que salen de cada nudo suman 0, y las que se añaden."""
    extra = [k for k in range(len(parts)) if has_unknown_current(parts, k)]
    unknowns = [("node", n) for n in range(1, len(nodes))] + [("current", k) for k in extra]
    rows = [[current_terms(parts, k, leaving(part, n)) for k, part in enumerate(parts) if leaving(part, n)]
            for n in range(1, len(nodes))]
    return unknowns, rows + [own_equation(parts, k) for k in extra]


def _assemble(unknowns: list[tuple[str, int]], rows: list[list[tuple[Terms, complex]]]):
    """La matriz y los términos independientes, y lo mismo sumando valores absolutos, que da su redondeo.

    Una suma que se anula queda en 0, sin restos de redondeo.
    """
    import numpy as np

    size = len(unknowns)
    column = {unknown: n for n, unknown in enumerate(unknowns)}
    total, seen = np.zeros((size, size + 1), complex), np.zeros((size, size + 1))
    for r, row in enumerate(rows):
        for terms, known in row:
            for place, value in [*((column[u], v) for u, v in terms.items()), (size, -known)]:
                total[r, place] += value
                seen[r, place] += abs(value)
    total[abs(total) <= CANCELLED * seen] = 0
    return total[:, :size], total[:, size], seen[:, :size], seen[:, size]


def _balanced(matrix):
    """La matriz con filas y columnas de tamaño parecido, y por cuánto se ha multiplicado cada una."""
    import numpy as np

    rows, cols, scaled = np.ones(len(matrix)), np.ones(len(matrix)), abs(matrix)
    for _ in range(8):
        for axis, factors in ((1, rows), (0, cols)):
            size = scaled.max(axis=axis)
            factors *= 1 / np.sqrt(np.where(size > 0, size, 1))
            scaled = abs(matrix) * rows[:, None] * cols[None, :]
    return matrix * rows[:, None] * cols[None, :], rows, cols


# --- Resolver ---

def turned_off(circuit: Circuit) -> Circuit:
    """El circuito con las fuentes independientes a 0; las dependientes se quedan."""
    return circuit._replace(elements=[
        e._replace(value=f"0 [{'A' if KINDS[e.kind].source == 'current' else 'V'}]")
        if KINDS[e.kind].source and not KINDS[e.kind].control or KINDS[e.kind].net == "supply" and e.value else e
        for e in circuit.elements])


def solve(circuit: Circuit, added: Sequence[Branch] = (), instead: Mapping[int, tuple[str, complex]] = {},
          ac: bool | None = None) -> Solution:
    """Resuelve el circuito y comprueba la solución. ValueError si no se puede, con lo que lo causa.

    Para un Thévenin o una incógnita: `added` son elementos que se añaden, sin mirar si tapan a
    otros en el dibujo; `instead` cambia un elemento por una fuente, {3: ("current", 1)}; y `ac`
    dice el régimen, cuando con las fuentes a 0 ya no se sabe.
    """
    import numpy as np

    names = labels(circuit)
    _check_can_solve(circuit, names, instead, driven=bool(added or instead))
    circuit = circuit._replace(elements=[*circuit.elements, *added])
    omega = None
    if is_ac(circuit) if ac is None else ac:
        needed = [name for e, name in zip(circuit.elements, names)
                  if e.kind in (*CAPACITORS, *INDUCTORS, "coupled inductors")]
        if needed and not circuit.frequency:
            raise FrequencyError(tr("Falta la frecuencia: hace falta para {}", _joined(needed)))
        omega = pulsation(circuit.frequency) if circuit.frequency else 0.0
    builder = _Builder(circuit, omega, instead)
    if omega is None and needs_frequency(circuit):
        builder.notes.append(tr("El generador se ha tomado como de continua. Si es de alterna, escribe la frecuencia"))
    for k in range(len(circuit.elements)):
        builder.element(k)
    builder.connect_controls()
    nodes = builder.number_nodes()
    parts = builder.parts
    unknowns, rows = equations(nodes, parts)
    matrix, known, matrix_seen, known_seen = _assemble(unknowns, rows)
    size = len(unknowns)
    values, inverse, doubt, rest = np.zeros(size, complex), np.zeros((size, size), complex), *np.zeros((2, size))
    if size:
        scaled, by_row, by_column = _balanced(matrix)
        _, sizes, right = np.linalg.svd(scaled)
        if sizes[-1] <= SINGULAR * sizes[0]:
            raise ValueError(_why_singular(circuit, nodes, parts, unknowns, right, sizes))
        inverse = by_column[:, None] * np.linalg.inv(scaled) * by_row[None, :]
        values = inverse @ known
        values += inverse @ (known - matrix @ values)      # un repaso quita casi todo el redondeo
        doubt = matrix_seen @ abs(values) + known_seen     # lo que se suma en cada ecuación
        # Lo que deja ese repaso: el redondeo de un redondeo, unas 1e-28 veces lo mayor del circuito.
        rest = ROUNDING ** 2 * sizes[0] / sizes[-1] * max(abs(values / by_column)) * by_column
    column = {unknown: n for n, unknown in enumerate(unknowns)}

    def measure(terms: Terms, constant: complex = 0) -> tuple[complex, float]:
        """Una tensión o una corriente y su redondeo: el de cada ecuación, según cuánto influye en ella.

        Si no es mayor que su redondeo, es 0. No hay un límite común: 1 µA se ve aunque al lado haya kA.
        """
        row = np.zeros(size, complex)
        for unknown, factor in terms.items():
            row[column[unknown]] += factor
        value = complex(row @ values + constant)
        noise = ROUNDING * float(abs(row @ inverse) @ doubt + abs(row) @ abs(values) + abs(constant)) \
            + float(abs(row) @ rest)
        return (0j if abs(value) <= noise else value), noise

    potentials = [0j] + [measure({("node", n): 1})[0] for n in range(1, len(nodes))]
    voltages = [(None, 0.0) if None in (p.plus, p.minus) else measure(voltage_terms(p)) for p in parts]
    currents = [measure(*current_terms(parts, k)) for k in range(len(parts))]
    solution = Solution(circuit, omega, nodes, parts, unknowns, matrix.tolist(), known.tolist(), potentials,
                        [v for v, _ in voltages], [i for i, _ in currents], [noise for _, noise in voltages],
                        [noise for _, noise in currents], builder.notes, instead)
    check_solution(solution)
    return solution


# --- Por qué no tiene solución única ---

def _why_singular(circuit: Circuit, nodes: list[Node], parts: list[Part], unknowns: list[tuple[str, int]],
                  right, sizes) -> str:
    return (_floating(circuit, nodes, parts) or _voltage_loop(nodes, parts)
            or _undetermined(parts, unknowns, right, sizes))


def _floating(circuit: Circuit, nodes: list[Node], parts: list[Part]) -> str:
    """Nudos sin camino hasta la tierra: las fuentes de corriente y lo abierto no lo son."""
    group = list(range(len(nodes)))
    for part in parts:
        if part.law not in ("open", "current", "current of") and None not in (part.plus, part.minus):
            a, b = group[part.plus], group[part.minus]
            group = [a if g == b else g for g in group]
    apart = [n for n in range(len(nodes)) if group[n] != group[0]]
    if not apart:
        return ""
    first = [n for n in apart if group[n] == group[apart[0]]]
    touching = [p for p in parts if p.plus in first or p.minus in first]
    where = _joined([p.label.partition(", ")[0] for p in touching])
    text = tr("El nudo {} ({}) no tiene ningún camino hasta la tierra, y su tensión no se puede saber",
              first[0], where) if len(first) == 1 else \
        tr("Los nudos {} ({}) no tienen ningún camino hasta la tierra, y sus tensiones no se pueden saber",
           _joined([str(n) for n in first]), where)
    blocked = [p.label for p in touching if circuit.elements[p.owner].kind in CAPACITORS and p.law == "open"]
    sources = [p.label for p in touching if p.law in ("current", "current of")]
    if blocked:
        text += ". " + tr("En continua, un condensador es un circuito abierto: {}", _joined(blocked))
    if any(p.law in ("transformer", "coupled") for p in touching):
        text += ". " + tr("Cada lado de un transformador o de unas bobinas acopladas necesita su tierra")
    if sources:
        text += ". " + tr("Una fuente de corriente no fija la tensión: {}", _joined(sources))
    return text


def _voltage_loop(nodes: list[Node], parts: list[Part]) -> str:
    """Un lazo solo con fuentes de tensión y cortocircuitos: o se contradicen, o no se sabe su corriente."""
    ways: dict[int, list[tuple[int, Part, int]]] = {n: [] for n in range(len(nodes))}
    for part in parts:
        if part.law not in ("voltage", "voltage of"):
            continue
        # El camino que ya hay del − al +: si existe, esta rama cierra un lazo.
        paths = {part.minus: []}
        waiting = [part.minus]
        while waiting:
            here = waiting.pop()
            for there, other, sign in ways[here]:
                if there not in paths:
                    paths[there] = [*paths[here], (other, sign)]
                    waiting.append(there)
        if part.plus in paths:
            loop = [(part, 1), *((other, -sign) for other, sign in paths[part.plus])]
            names = [p.label for p, _ in loop]
            total = sum(sign * p.value for p, sign in loop)
            fixed = all(p.law == "voltage" for p, _ in loop)
            sources = [p.label for p, _ in loop if p.value]
            if fixed and abs(total) > CANCELLED * sum(abs(p.value) for p, _ in loop):
                return tr("{} está en cortocircuito", sources[0]) if len(sources) == 1 else \
                    tr("{} son incompatibles: forman un lazo y sus tensiones no suman 0", _joined(sources))
            if len(loop) == 1:
                return tr("{} tiene los dos extremos en el mismo nudo, y su corriente no se puede saber", names[0])
            return tr("{} forman un lazo sin ninguna impedancia, y su corriente no se puede saber", _joined(names))
        ways[part.plus].append((part.minus, part, -1))
        ways[part.minus].append((part.plus, part, 1))
    return ""


def _undetermined(parts: list[Part], unknowns: list[tuple[str, int]], right, sizes) -> str:
    """Los demás casos (resonancias, fuentes dependientes): las incógnitas que pueden valer cualquier cosa."""
    free = right[-1].conj()
    moving = [unknown for unknown, size in zip(unknowns, abs(free)) if size > 1e-6 * abs(free).max()]
    touched = {n for what, n in moving if what == "node"}
    involved = [p.label for k, p in enumerate(parts)
                if ("current", k) in moving or p.law not in ("open", "voltage") and {p.plus, p.minus} & touched]
    names = [f"V({n})" if what == "node" else f"I({parts[n].label})" for what, n in moving]
    text = tr("No hay una solución única: {} puede valer cualquier cosa", names[0]) if len(names) == 1 else \
        tr("No hay una solución única: {} pueden valer cualquier cosa", _joined(names))
    return text + (". " + tr("Lo causan {}", _joined(involved)) if len(set(involved)) > 1 else
                   ". " + tr("Lo causa {}", involved[0]) if involved else "")


# --- Comprobaciones ---

def check_solution(solution: Solution) -> None:
    """Vuelve a mirar la solución con las leyes de cada elemento y con el balance de potencias.

    El balance se cumple aunque una impedancia esté mal, así que no basta. Aquí cada elemento se
    comprueba con su propia ecuación, leyendo otra vez sus datos, sin las admitancias ni la matriz.
    """
    def meets(equation: Equation) -> bool:
        """True si suma 0, con lo que pueda haber cambiado el redondeo de cada término."""
        terms, rounding = [], 0.0
        for factor, what, k in equation:
            values, noise = {"V": (solution.voltages, solution.voltage_noise),
                             "I": (solution.currents, solution.current_noise), "": ([1], [ROUNDING])}[what]
            terms.append(factor * values[k])
            rounding += abs(factor) * noise[k]
        return abs(sum(terms)) <= BALANCE * sum(map(abs, terms)) + rounding

    parts = solution.parts
    laws = [(tr("corrientes del nudo {}", n), [(leaving(p, n), "I", k) for k, p in enumerate(parts)])
            for n in range(1, len(solution.nodes))]
    laws += [(part.label, law) for k, part in enumerate(parts) if solution.voltages[k] is not None
             for law in _law(solution, k)]
    for name, law in laws:
        if not meets(law):
            raise ValueError(tr("La solución no cumple la ecuación de {}: no se enseña. Es un fallo de Sextant", name))
    powers = [solution.power(k) for k in range(len(parts))]
    if abs(sum(powers)) > BALANCE * sum(map(abs, powers)) + sum(map(solution.power_noise, range(len(parts)))):
        raise ValueError(tr("El balance de potencias no cuadra: no se enseña ningún resultado. Es un fallo de Sextant"))


Equation = list[tuple[complex, str, int]]     # (factor, "V", 3): por la tensión de la rama 3; "I", su corriente; "", solo


def _law(solution: Solution, k: int) -> list[Equation]:
    """Lo que tiene que sumar 0 en una rama, con los datos del dibujo."""
    parts, w = solution.parts, solution.omega
    part = parts[k]
    e = solution.circuit.elements[part.owner]
    kind = KINDS[e.kind]
    v, i = (1, "V", k), (1, "I", k)
    into = -1 if part.leaves_plus else 1      # la corriente que entra por el +

    def ohm(z: complex) -> list[Equation]:
        return [[v, (-z * into, "I", k)]]

    if part.owner in solution.instead:
        law, value = solution.instead[part.owner]
        return [[v if law == "voltage" else i, (-value, "", 0)]]
    if kind.control:
        # Una de tensión fija su + menos su −; una de corriente, la de su flecha, que es el sentido de su rama.
        gain = amount(e.value, kind.unit)
        return [[v if kind.source == "voltage" else i, (-gain, "V" if kind.control == "voltage" else "I", part.control)]]
    if kind.source:
        return [[v if kind.source == "voltage" else i, (-amount(e.value, kind.unit), "", 0)]]
    if kind.net == "supply":
        text = e.value or next(o.value for o in solution.circuit.elements if o.name == e.name and o.value)
        return [[v, (-amount(text, "volt"), "", 0)]]
    if e.kind in CAPACITORS:
        return [[i]] if w is None else [[(into, "I", k), (-1j * w * amount(e.value, "farad"), "V", k)]]
    if e.kind in INDUCTORS:
        return [[v]] if w is None else ohm(1j * w * amount(e.value, "henry"))
    if e.kind in RESISTORS or e.kind == "impedance":
        return ohm(amount(e.value, "ohm"))
    if e.kind == "potentiometer":
        first = parts[k - 1].owner != part.owner      # de A al cursor, y del cursor a B
        return ohm(amount(e.value, "ohm") * (e.position if first else 100 - e.position) / 100)
    if e.kind in ("transformer", "coupled inductors"):
        if w is None:
            return [[v]]
        if k > part.mate:
            return []                     # las dos se miran a la vez, en la primera
        cross = -1 if e.primary_dot_down != e.secondary_dot_down else 1
        v2, i2 = (1, "V", part.mate), (1, "I", part.mate)
        if e.kind == "transformer":
            n1, n2 = map(float, RATIO.fullmatch(e.value).groups())
            return [[(n2, *v[1:]), (-cross * n1, *v2[1:])], [(n1, *i[1:]), (cross * n2, *i2[1:])]]
        m, l1, l2 = (1j * w * amount(text, "henry") for text in (e.value, e.primary, e.secondary))
        return [[v, (-l1, *i[1:]), (-cross * m, *i2[1:])], [v2, (-l2, *i2[1:]), (-cross * m, *i[1:])]]
    # Contactos, fusibles, aparatos de medida y cables: 0 V o 0 A.
    return [[v]] if part.law == "voltage" else [[i]]
