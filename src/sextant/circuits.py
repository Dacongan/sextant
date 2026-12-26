"""Circuitos: un único modelo, del que salen las conexiones y el código circuitikz.

Un circuito es una lista de elementos sobre una cuadrícula de 1 cm:

- Branch: un elemento de dos terminales, entre dos puntos (cable, resistencia, fuente...).
- Device: un símbolo en un punto y con un ángulo (nudo, tierra, terminal, transistor...).

Un extremo es un punto, (3, 0), o el terminal de un Device, "Q1.C": así el cable sigue al
transistor aunque se gire. KINDS es la tabla de todos los elementos: añadir uno es añadir
una fila.

Signos: la corriente va siempre de `start` a `end`. En un elemento pasivo entra por el +,
que está en `start`; en una fuente sale por el +, que está en `end`.

    circuit = Circuit([
        Branch("voltage source", (0, 0), (0, 3), "E", "12 [V]"),
        Branch("resistor", (0, 3), (3, 3), "R_1", "10 [Ω]", voltage="U_R", current="I"),
        Branch("wire", (3, 3), (3, 0)),
        Branch("wire", (3, 0), (0, 0)),
        Device("ground", (0, 0)),
    ])
    circuit_latex(circuit)   # el fragmento, listo para \\input o para pegar

Funciones puras: aquí no se dibuja en la terminal ni se escribe ningún archivo.
"""

import math
import re
from collections.abc import Mapping, Sequence
from typing import NamedTuple

from sextant import __version__
from sextant.format import unit_label
from sextant.i18n import tr
from sextant.latex import _numbers, _quantity, _with_unit, name_latex
from sextant.modules.units import parse_unit

Point = tuple[float, float]
End = Point | str          # un punto, o el terminal de un Device: "Q1.C"


# --- El modelo ---

class Branch(NamedTuple):
    """Un elemento de dos terminales."""
    kind: str
    start: End
    end: End
    name: str = ""
    value: str = ""                   # con su unidad, como en la Hoja: "10 [Ω]", "230∠30° [V]"
    voltage: str = ""                 # el nombre de su tensión: "U_R"
    current: str = ""                 # el nombre de su corriente: "I_1"
    voltage_reversed: bool = False    # el + en el otro lado
    current_reversed: bool = False    # la flecha hacia el otro lado
    voltage_arrow: bool = False       # además del + y el −, una flecha del + al −
    label: str = "both"               # lo que se escribe a su lado: "both", "name" o "value"
    label_reversed: bool = False      # el nombre y el valor a la derecha de su sentido, no a la izquierda


class Device(NamedTuple):
    """Un símbolo en un punto. El ángulo va en grados y en sentido antihorario."""
    kind: str
    at: Point
    angle: float = 0
    name: str = ""
    value: str = ""
    mirrored: bool = False            # reflejado de izquierda a derecha, antes de girarlo


class Circuit(NamedTuple):
    elements: Sequence[Branch | Device]
    resistors: str = "european"       # o "american", en zigzag
    inductors: str = "cute"           # en espiral; o "american", en arcos, o "european", rellena


class Kind(NamedTuple):
    """Una fila de la tabla de elementos."""
    label: str
    tikz: str                         # su nombre en circuitikz
    unit: str = ""                    # la unidad de su valor
    source: str = ""                  # "voltage" o "current" si es una fuente
    symbol: str = ""                  # lo que vale, si no es el propio nombre: β en un transistor
    terminals: Mapping[str, Point] = {}   # de un Device: dónde queda cada terminal sin girar
    body: tuple[float, float, float, float] = (0, 0, 0, 0)   # de un Device: x e y, de menor a mayor
    label_at: tuple[float, float] = (90, 0.1)                # de un Device: ángulo y distancia


ONE = {"": (0, 0)}   # un solo terminal, en el propio punto

KINDS = {
    "wire": Kind(tr("cable"), "short"),
    "resistor": Kind(tr("resistencia"), "R", "ohm"),
    "impedance": Kind(tr("impedancia"), "generic", "ohm"),
    "capacitor": Kind(tr("condensador"), "C", "farad"),
    "inductor": Kind(tr("bobina"), "L", "henry"),
    "voltage source": Kind(tr("fuente de tensión continua"), "american voltage source", "volt", "voltage"),
    "ac voltage source": Kind(tr("fuente de tensión alterna"), "sinusoidal voltage source", "volt", "voltage"),
    "current source": Kind(tr("fuente de corriente continua"), "american current source", "ampere", "current"),
    "ac current source": Kind(tr("fuente de corriente alterna"), "american current source", "ampere", "current"),
    "node": Kind(tr("nudo"), "circ", terminals=ONE),
    "ground": Kind(tr("tierra"), "ground", terminals=ONE, label_at=(0, 0.35)),
    "terminal": Kind(tr("terminal"), "ocirc", terminals=ONE),
    "npn": Kind(tr("transistor NPN"), "npn", symbol="\\beta", body=(-1, -1, 0.3, 1),
                terminals={"B": (-1, 0), "C": (0, 1), "E": (0, -1)}, label_at=(0, 0.25)),
}

SIGN = 0.2            # cm del centro de una fuente a su + y a su −
STYLES = {"resistors": ("european", "american"), "inductors": ("cute", "american", "european")}
MIN_LENGTH = 1.2      # cm: con menos, el símbolo (1.12 cm) no cabe entre los dos puntos
TOLERANCE = 1e-6      # dos puntos más cerca que esto son el mismo


# --- Geometría ---

def turn(point: Point, angle: float) -> Point:
    """Gira un punto alrededor del origen, en grados: turn((1, 0), 90) → (0, 1)"""
    x, y = point
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return x * cos - y * sin, x * sin + y * cos


def _same(a: Point, b: Point) -> bool:
    return math.dist(a, b) < TOLERANCE


def inside(point: Point, start: Point, end: Point) -> bool:
    """True si el punto está en el segmento, pero no en sus extremos."""
    return not _same(point, start) and not _same(point, end) and distance(point, start, end) < TOLERANCE


def distance(point: Point, start: Point, end: Point) -> float:
    """Distancia de un punto a un segmento."""
    dx, dy = end[0] - start[0], end[1] - start[1]
    along = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / (dx * dx + dy * dy or 1)
    along = min(max(along, 0), 1)
    return math.dist(point, (start[0] + along * dx, start[1] + along * dy))


def terminals(device: Device) -> dict[str, Point]:
    """Dónde está cada terminal: {"B": (4, 2), "C": (5, 3), "E": (5, 1)}"""
    found = {}
    for name, (x, y) in KINDS[device.kind].terminals.items():
        dx, dy = turn((-x if device.mirrored else x, y), device.angle)
        found[name] = device.at[0] + dx, device.at[1] + dy
    return found


def _on_body(point: Point, device: Device) -> bool:
    """True si el punto cae dentro del símbolo."""
    x, y = turn((point[0] - device.at[0], point[1] - device.at[1]), -device.angle)
    x = -x if device.mirrored else x
    left, bottom, right, top = KINDS[device.kind].body
    return left + TOLERANCE < x < right - TOLERANCE and bottom + TOLERANCE < y < top - TOLERANCE


def position(end: End, circuit: Circuit) -> Point:
    """El punto de un extremo: (3, 0) → (3, 0); "Q1.C" → dónde está el colector de Q1"""
    if not isinstance(end, str):
        return end
    name, _, terminal = end.partition(".")
    device = next((e for e in circuit.elements if isinstance(e, Device) and e.name == name), None)
    if device is None or not name:
        raise ValueError(tr("«{}»: no hay ningún elemento con terminales que se llame {}", end, name))
    found = terminals(device)
    if terminal not in found or not terminal:
        names = ", ".join(f"{name}.{known}" for known in found if known)
        if not names:
            raise ValueError(tr("«{}»: {} no tiene terminales con nombre; usa su punto, {}",
                                end, name, _point_text(device.at)))
        raise ValueError(tr("«{}»: {} no tiene ese terminal. Tiene {}", end, name, names))
    return found[terminal]


def _ends(element: Branch | Device, circuit: Circuit) -> list[Point]:
    """Los puntos donde un elemento se puede conectar."""
    if isinstance(element, Device):
        return list(terminals(element).values())
    return [position(element.start, circuit), position(element.end, circuit)]


# --- Revisión ---

def _coordinate(value: float) -> str:
    """3.0 → '3'; 2.39590 → '2.396'"""
    return f"{round(value, 3) + 0:.3f}".rstrip("0").rstrip(".")


def _point_text(point: Point) -> str:
    return f"({_coordinate(point[0])}, {_coordinate(point[1])})"


def describe(element: Branch | Device) -> str:
    """Cómo se llama un elemento en un mensaje: 'R_1' o 'cable de (0, 0) a (3, 0)'"""
    if element.name:
        return element.name
    label = KINDS[element.kind].label
    if isinstance(element, Device):
        return tr("{} en {}", label, _point_text(element.at))
    start, end = (end if isinstance(end, str) else _point_text(end) for end in (element.start, element.end))
    return tr("{} de {} a {}", label, start, end)


def _check_element(element: Branch | Device) -> None:
    """Lo que se puede revisar de un elemento sin mirar los demás."""
    kind = KINDS.get(element.kind)
    if kind is None or bool(kind.terminals) != isinstance(element, Device):
        raise ValueError(tr("No hay ningún elemento de tipo «{}»", element.kind))
    names = [element.name]
    if isinstance(element, Branch):
        names += [element.voltage, element.current]
        if element.label not in ("both", "name", "value"):
            raise ValueError(tr("{}: la etiqueta «{}» no vale: both, name o value", describe(element), element.label))
        if element.kind == "wire" and (element.name or element.value or element.voltage):
            raise ValueError(tr("{}: un cable solo puede llevar el nombre de su corriente", describe(element)))
        if kind.source == "voltage" and element.voltage_reversed \
                or kind.source == "current" and element.current_reversed:
            raise ValueError(tr("{}: el sentido de una fuente lo da su símbolo. Para invertirla, "
                                "cambia sus extremos", describe(element)))
    for name in names:
        if name and not name.isidentifier():
            raise ValueError(tr("El nombre «{}» no vale: usa letras, números y _, como R_1", name))
    if element.value:
        value_latex(element)


def check(circuit: Circuit) -> None:
    """Lanza un ValueError que explica lo primero que está mal en el circuito."""
    if circuit.resistors not in STYLES["resistors"] or circuit.inductors not in STYLES["inductors"]:
        raise ValueError(tr("Estilo desconocido: {}, {}", circuit.resistors, circuit.inductors))
    names = set()
    for element in circuit.elements:
        _check_element(element)
        if element.name and element.name in names:
            raise ValueError(tr("Hay dos elementos que se llaman {}", element.name))
        names.add(element.name)

    for element in circuit.elements:
        if isinstance(element, Branch):
            start, end = _ends(element, circuit)
            if _same(start, end):
                raise ValueError(tr("{}: empieza y acaba en el mismo punto", describe(element)))
            if element.kind != "wire" and math.dist(start, end) < MIN_LENGTH:
                raise ValueError(tr("{}: es demasiado corto para dibujar su símbolo; sepáralo al menos {} cm",
                                    describe(element), MIN_LENGTH))
    for element in circuit.elements:
        for other in circuit.elements:
            if other is not element and other.kind != "wire":
                _check_not_on(element, other, circuit)
                _check_not_over(element, other, circuit)


def _check_not_on(element: Branch | Device, other: Branch | Device, circuit: Circuit) -> None:
    """Un extremo sobre otro elemento, y no en su terminal, no conecta: mejor decirlo."""
    for point in _ends(element, circuit):
        if any(_same(point, end) for end in _ends(other, circuit)):
            continue
        if _on_body(point, other) if isinstance(other, Device) else inside(point, *_ends(other, circuit)):
            raise ValueError(tr("{}: acaba en {}, encima de {}, y ahí no conecta. Llévalo a uno de sus "
                                "terminales: {}", describe(element), _point_text(point), describe(other),
                                ", ".join(map(_point_text, _ends(other, circuit)))))


def _check_not_over(element: Branch | Device, other: Branch | Device, circuit: Circuit) -> None:
    """Un cable u otro elemento a lo largo de `other` lo dejaría en corto o en paralelo, sin que se vea."""
    if isinstance(element, Branch) and isinstance(other, Branch):
        ends = _ends(element, circuit)
        if all(distance(point, *ends) < TOLERANCE for point in _ends(other, circuit)):
            raise ValueError(tr("{}: pasa por encima de {} y lo tapa", describe(element), describe(other)))


# --- Conexiones ---

def nodes(circuit: Circuit) -> list[list[Point]]:
    """Los nudos eléctricos: cada uno, con todos los puntos que une.

    Conectan los extremos que coinciden y un extremo sobre un cable. Dos cables que se cruzan
    sin un nudo dibujado no conectan.
    """
    check(circuit)
    groups: list[list[Point]] = []

    def join(points: list[Point]) -> None:
        """Junta en un solo nudo todos los que tocan alguno de estos puntos."""
        touched = [g for g in groups if any(_same(a, b) for a in g for b in points)]
        merged = [point for group in touched for point in group]
        merged += [p for p in points if not any(_same(p, q) for q in merged)]
        groups[:] = [g for g in groups if g not in touched] + [merged]

    ends = [point for element in circuit.elements for point in _ends(element, circuit)]
    for point in ends:
        join([point])
    for element in circuit.elements:
        if element.kind == "wire":
            start, end = _ends(element, circuit)
            join([start, end] + [point for point in ends if inside(point, start, end)])
    return groups


def junctions(circuit: Circuit) -> list[Point]:
    """Los puntos que llevan un nudo dibujado sin que nadie lo haya puesto.

    Son los de tres o más extremos, y los de un extremo sobre un cable. Donde ya hay un nudo
    o un terminal dibujado no hace falta otro.
    """
    check(circuit)
    return dots(circuit)


def dots(circuit: Circuit) -> list[Point]:
    """Lo mismo que junctions, sin revisar el circuito: el editor lo dibuja también a medias."""
    ends = [point for element in circuit.elements for point in _ends(element, circuit)]
    drawn = [element.at for element in circuit.elements
             if isinstance(element, Device) and element.kind in ("node", "terminal")]
    found: list[Point] = []
    for point in ends:
        if any(_same(point, other) for other in found + drawn):
            continue
        crossing = any(inside(point, *_ends(e, circuit)) for e in circuit.elements if e.kind == "wire")
        if crossing or sum(_same(point, other) for other in ends) >= 3:
            found.append(point)
    return found


# --- LaTeX ---

REAL = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
VALUE = re.compile(rf"\s*(?:(?P<real>{REAL})|(?P<a>{REAL})\s*(?P<sign>[-+])\s*(?P<b>\d+\.?\d*)\s*\*?\s*j|"
                   rf"(?P<b_only>{REAL})\s*\*?\s*j|(?P<size>{REAL})\s*∠\s*(?P<angle>{REAL})\s*°?)"
                   r"\s*(?:\[(?P<unit>[^\[\]]+)\])?\s*")


def value_latex(element: Branch | Device) -> str:
    """'10 [Ω]' → '\\qty{10}{\\ohm}'; vale también un complejo: '3 + 4j [Ω]', '230∠30° [V]'"""
    who, unit = describe(element), KINDS[element.kind].unit
    match = VALUE.fullmatch(element.value)
    if match is None:
        example = f"10 [{unit_label(parse_unit(unit))}]" if unit else "100"
        raise ValueError(tr("{}: no entiendo el valor «{}». Escríbelo como {}", who, element.value, example))
    written = parse_unit(match["unit"]) if match["unit"] else None
    if unit and (written is None or written.dimensionality != parse_unit(unit).dimensionality):
        raise ValueError(tr("{}: el valor «{}» tiene que llevar una unidad de [{}]", who, element.value,
                            unit_label(parse_unit(unit))))
    if written is not None and not unit:
        raise ValueError(tr("{}: el valor «{}» no lleva unidad", who, element.value))
    label = unit_label(written) if written is not None else ""
    if match["real"]:
        return _quantity(match["real"].lstrip("+"), label)
    if match["size"]:
        return _with_unit(_numbers(f"{match['size']} ∠ {match['angle']}°"), label)
    if match["b_only"]:
        return _with_unit(_numbers(match["b_only"]) + "j", label)
    return _with_unit(f"({_numbers(match['a'])} {match['sign']} {_numbers(match['b'])}j)", label)


def _label(element: Branch | Device, used: dict) -> str:
    """'$R_{1} = \\qty{10}{\\ohm}$', o solo el nombre, o solo el valor."""
    symbol = KINDS[element.kind].symbol
    shown = element.label if isinstance(element, Branch) else "both"
    name = name_latex(element.name, used) if element.name and shown != "value" else ""
    value = value_latex(element) if element.value and shown != "name" else ""
    if symbol and value:
        value = f"{symbol} = {value}"
        return f"${name},\\ {value}$" if name else f"${value}$"
    return "$" + " = ".join(part for part in (name, value) if part) + "$" if name or value else ""


def _tex_point(point: Point) -> str:
    return f"({_coordinate(point[0])},{_coordinate(point[1])})"


def _branch_latex(element: Branch, tikz_name: str, circuit: Circuit, used: dict) -> list[str]:
    points = _ends(element, circuit)
    start, end = map(_tex_point, points)
    kind = KINDS[element.kind]
    if element.kind == "wire" and not element.current:
        return [f"\\draw {start} -- {end};"]
    options, extra = [kind.tikz], []
    # El nombre y el valor van a un lado, y la tensión, al otro.
    near, away = "_^" if element.label_reversed else "^_"
    label = _label(element, used)
    if label:
        options.append(f"l{near}={{{label}}}")

    # El + está en `start`, salvo en las fuentes.
    plus_first = (not kind.source) != element.voltage_reversed
    voltage = f"${name_latex(element.voltage, used)}$" if element.voltage else ""
    if not voltage and (element.voltage_arrow or element.kind == "ac voltage source"):
        voltage = "\\ "           # la flecha, o el + y el − de la alterna, salen aunque no haya nombre
    signs_inside = element.kind == "voltage source"
    if voltage and element.voltage_arrow:     # del + al −, con los signos en sus puntas
        options += ["voltage=straight", f"v{away}{'>' if plus_first else '<'}={{{voltage}}}"]
    elif voltage:                             # con RP, < es el + en `start`
        options += ["no v symbols"] if signs_inside else []
        options.append(f"v{away}{'<' if plus_first else '>'}={{{voltage}}}")
    if element.voltage_arrow and not signs_inside:
        # Vfrom es siempre el origen de la flecha, aunque vaya invertida.
        extra += [f"\\node at ($({tikz_name}-{a})!-0.15cm!({tikz_name}-{b})$) {{${sign}$}};"
                  for a, b, sign in (("Vfrom", "Vto", "+"), ("Vto", "Vfrom", "-"))]
    if element.current:   # al lado de la tensión, donde no pisa el nombre; con flecha no cabe ahí
        side = "^" if element.kind == "wire" else near if element.voltage_arrow else away
        way = "<" if element.current_reversed else ">"
        options.append(f"i{side}{way}={{${name_latex(element.current, used)}$}}")
    if element.kind == "ac current source":   # la flecha es la de continua: la onda va aparte
        extra.append(f"\\node at ($({tikz_name}.center)!0.5!({tikz_name}.90)$) {{$\\scriptstyle\\sim$}};")
    if extra:
        options.append(f"name={tikz_name}")
    if signs_inside:      # aparte: antes de la 1.6.7, circuitikz los gira con el símbolo y el − parece una |
        middle, length = [(a + b) / 2 for a, b in zip(*points)], math.dist(*points)
        for sign, along in (("$+$", SIGN), ("$\\vphantom{+}-$", -SIGN)):
            spot = _tex_point(tuple(m + along * (b - a) / length for m, a, b in zip(middle, *points)))
            extra.append(f"\\node at {spot} {{{sign}}};")
    return [f"\\draw {start} to[{', '.join(options)}] {end};", *extra]


def _facing(x: float, y: float) -> str:
    """El lado de una etiqueta que mira al símbolo, si está hacia (x, y): (1, 0) → 'west'"""
    vertical = "south" if y > 0.3 else "north" if y < -0.3 else ""
    horizontal = "west" if x > 0.3 else "east" if x < -0.3 else ""
    return f"{vertical} {horizontal}".strip()


def _device_latex(element: Device, tikz_name: str, used: dict) -> list[str]:
    kind = KINDS[element.kind]
    options = [kind.tikz]
    if element.angle % 360 and element.kind not in ("node", "terminal"):   # un círculo no se gira
        options.append(f"rotate={_coordinate(element.angle)}")
    if element.mirrored and len(kind.terminals) > 1:
        options.append("xscale=-1")
    if element.kind == "terminal":
        options.append("fill=white")          # tapa el cable que llega a su centro
    at = _tex_point(element.at)
    lines = [f"\\node[{', '.join(options)}] ({tikz_name}) at {at} {{}};"]
    for name, point in terminals(element).items():
        if name:                              # del símbolo a su punto de la cuadrícula
            lines.append(f"\\draw ({tikz_name}.{name}) -- {_tex_point(point)};")
    label = _label(element, used)
    if label:
        angle, distance = kind.label_at
        angle = (180 - angle if element.mirrored else angle) + element.angle
        dx, dy = turn((distance, 0), angle)
        spot = _tex_point((element.at[0] + dx, element.at[1] + dy))
        lines.append(f"\\node[anchor={_facing(dx / distance, dy / distance)}] at {spot} {{{label}}};")
    return lines


# Todo lo que otro preámbulo puede haber cambiado vuelve a su valor de fábrica.
RESET = (
    "\\ctikzloadstyle{legacy}",
    "\\tikzset{every picture/.style={}, every node/.style={}, every path/.style={}}",
)
STYLE = (
    "x=1cm, y=1cm, line width=0.4pt",
    "handle active characters in code, handle active characters in nodes",
    "legacy circuit style, {resistors} resistors, {inductors} inductors",
    "american voltages, european currents, voltage dir=RP",
    "/tikz/circuitikz/.cd, label/align=smart, label distance=0pt, annotation distance=0pt",
    "bipoles/length=1.4cm, bipoles/thickness=2, tripoles/thickness=2",
    "current/distance=0.75, voltage/distance from node=0.75, voltage/distance from line=0.08",
    "voltage/shift=0, voltage/bump a=1.2, voltage/american label distance=1.4, voltage/straight label distance=1.4",
    "bipoles/generic/voltage/distance from node=0.75",
    "bipoles/resistor/height=0.3, bipoles/resistor/width=0.8",
    "bipoles/generic/height=0.3, bipoles/generic/width=0.8",
    "bipoles/capacitor/height=0.6, bipoles/capacitor/width=0.2, monopoles/ground/width=0.25",
    "bipoles/cuteinductor/coils=5, bipoles/cuteinductor/width=0.6",
    "bipoles/americaninductor/coils=4, bipoles/americaninductor/width=0.8",
    "sources/symbol/thickness=1, sources/symbol/rotate=auto, sources/symbol/sign rotation/.try=default",
    "bipoles/vsourceam/inner plus={{}}, bipoles/vsourceam/inner minus={{}}",
)

PACKAGES = "\\usepackage{amsmath, siunitx, circuitikz}"

DOCUMENT = r"""\documentclass[border=5mm]{standalone}
\usepackage{iftex}
\ifpdftex\usepackage[T1]{fontenc}\fi
\usepackage{lmodern}
<packages>

\begin{document}
<body>\end{document}
"""


def picture_latex(circuit: Circuit) -> str:
    """El dibujo, con todo su estilo dentro: sale igual en cualquier documento."""
    check(circuit)
    used: dict[str, str] = {}
    lines, devices = [], []
    for number, element in enumerate(circuit.elements, 1):
        # n-3 no puede ser el nombre de otro elemento: lleva guion.
        tikz_name = element.name if element.name.isascii() and element.name else f"n-{number}"
        if isinstance(element, Branch):
            lines += _branch_latex(element, tikz_name, circuit, used)
        else:
            devices += _device_latex(element, tikz_name, used)
    marks = [f"\\node[circ] at {_tex_point(point)} {{}};" for point in junctions(circuit)]
    style = ",\n".join("    " + line.format(resistors=circuit.resistors, inductors=circuit.inductors)
                       for line in STYLE)
    body = "".join(f"  {line}\n" for line in lines + marks + devices)
    return ("\\begingroup\n" + "".join(f"{line}\n" for line in RESET)
            + f"\\begin{{circuitikz}}[\n{style}]\n{body}\\end{{circuitikz}}\n\\endgroup\n")


def circuit_latex(circuit: Circuit, document: bool = False) -> str:
    """El código circuitikz: un fragmento para pegar o, con document, un documento completo."""
    heading = "% " + tr("Circuito generado por Sextant {}", __version__) + "\n"
    picture = picture_latex(circuit)
    if document:
        return heading + DOCUMENT.replace("<packages>", PACKAGES).replace("<body>", picture)
    return (heading + "% " + tr("Tu preámbulo necesita (circuitikz 1.4.6 o posterior, de 2022):")
            + f"\n%     {PACKAGES}\n" + picture)
