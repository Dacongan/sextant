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
from sextant.circuit_shapes import CONTACT, RADIUS, Part, parts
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
    state: str = ""                   # de un contacto: "open" o "closed"; vacío, el suyo en reposo
    control: str = ""                 # de una fuente dependiente: el nombre de la tensión o corriente que la controla
    voltage_value: str = ""           # un dato para hallar una incógnita: "12 [V]" en U_R = 12 [V]
    current_value: str = ""


class Device(NamedTuple):
    """Un símbolo en un punto. El ángulo va en grados y en sentido antihorario."""
    kind: str
    at: Point
    angle: float = 0
    name: str = ""
    value: str = ""
    mirrored: bool = False            # reflejado de izquierda a derecha, antes de girarlo
    state: str = ""                   # de un conmutador: "1" o "2", el contacto al que va
    position: float = 50              # de un potenciómetro: % de su resistencia entre A y el cursor, W
    primary: str = ""                 # de unas bobinas acopladas: la inductancia de cada una. `value` es M
    secondary: str = ""
    primary_dot_down: bool = False    # los puntos de polaridad: arriba, en A1 y B1, o abajo, en A2 y B2
    secondary_dot_down: bool = False


class Circuit(NamedTuple):
    elements: Sequence[Branch | Device]
    resistors: str = "european"       # o "american", en zigzag
    inductors: str = "cute"           # en espiral; o "american", en arcos, o "european", rellena
    frequency: str = ""               # la de todo el circuito, como se escribió: "50 [Hz]" o "314 [rad/s]"


class Kind(NamedTuple):
    """Una fila de la tabla de elementos."""
    label: str
    tikz: str = ""                    # su nombre en circuitikz; vacío si lo dibuja circuit_shapes.py
    unit: str = ""                    # la unidad de su valor; "ratio" si es una relación, como 10:1
    source: str = ""                  # "voltage" o "current" si es una fuente
    symbol: str = ""                  # lo que vale, si no es el propio nombre: β en un transistor
    terminals: Mapping[str, Point] = {}   # de un Device: dónde queda cada terminal sin girar
    body: tuple[float, float, float, float] = (0, 0, 0, 0)   # de un Device: x e y, de menor a mayor
    label_at: tuple[float, float] = (90, 0.1)                # de un Device: ángulo y distancia
    solved: bool = True               # False si solo se dibuja: el resolvedor no sabe calcularlo
    value_name: str = tr("Valor")     # cómo se llama su valor; vacío si no lleva
    letter: str = ""                  # la que va dentro de su círculo, siempre derecha: la V de un voltímetro
    states: tuple[str, ...] = ()      # en los que puede estar; el primero, en reposo
    control: str = ""                 # "voltage" o "current" si es una fuente dependiente: qué la controla
    net: str = ""                     # "ground" o "supply": los que son el mismo nudo sin cable que los una


ONE = {"": (0, 0)}   # un solo terminal, en el propio punto
FOUR = {"A1": (-1, 1), "A2": (-1, -1), "B1": (1, 1), "B2": (1, -1)}   # primario a la izquierda, secundario a la derecha
SQUARE = (-1, -1, 1, 1)
OPEN, CLOSED = ("open", "closed"), ("closed", "open")

KINDS = {
    "wire": Kind(tr("cable"), "short", value_name=""),
    "resistor": Kind(tr("resistencia"), "R", "ohm"),
    "impedance": Kind(tr("impedancia"), "generic", "ohm"),
    "capacitor": Kind(tr("condensador"), "C", "farad"),
    "inductor": Kind(tr("bobina"), "L", "henry"),
    "voltage source": Kind(tr("fuente de tensión continua"), "american voltage source", "volt", "voltage"),
    "ac voltage source": Kind(tr("fuente de tensión alterna"), "sinusoidal voltage source", "volt", "voltage"),
    "current source": Kind(tr("fuente de corriente continua"), "american current source", "ampere", "current"),
    "ac current source": Kind(tr("fuente de corriente alterna"), "american current source", "ampere", "current"),
    "node": Kind(tr("nudo"), "circ", terminals=ONE, value_name=""),
    "ground": Kind(tr("tierra"), "ground", terminals=ONE, label_at=(0, 0.35), value_name="", net="ground"),
    "terminal": Kind(tr("terminal"), "ocirc", terminals=ONE, value_name=""),
    "npn": Kind(tr("transistor NPN"), "npn", symbol="\\beta", body=(-1, -1, 0.3, 1), solved=False,
                terminals={"B": (-1, 0), "C": (0, 1), "E": (0, -1)}, label_at=(0, 0.25)),
    # Conexiones: todas las tierras son el mismo nudo, y las alimentaciones del mismo nombre, también.
    "signal ground": Kind(tr("tierra de señal"), terminals=ONE, label_at=(0, 0.4), value_name="", net="ground"),
    "chassis ground": Kind(tr("masa del chasis"), terminals=ONE, label_at=(0, 0.4), value_name="", net="ground"),
    "protective earth": Kind(tr("tierra de protección"), terminals=ONE, label_at=(0, 0.5), value_name="", net="ground"),
    "positive supply": Kind(tr("alimentación positiva"), unit="volt", terminals=ONE, label_at=(90, 0.5), net="supply"),
    "negative supply": Kind(tr("alimentación negativa"), unit="volt", terminals=ONE, label_at=(270, 0.5), net="supply"),
    # Pasivos.
    "variable resistor": Kind(tr("resistencia variable"), "vR", "ohm"),
    "potentiometer": Kind(tr("potenciómetro"), unit="ohm", terminals={"A": (-1, 0), "B": (1, 0), "W": (0, 1)},
                          body=(-1, -0.5, 1, 1), label_at=(270, 0.35)),
    "thermistor": Kind(tr("termistor"), "thR", "ohm"),
    "photoresistor": Kind(tr("fotorresistencia (LDR)"), "phR", "ohm"),
    "varistor": Kind(tr("varistor"), "varistor", "volt", solved=False),
    "polarized capacitor": Kind(tr("condensador electrolítico"), "eC", "farad"),
    "variable capacitor": Kind(tr("condensador variable"), "vC", "farad"),
    "variable inductor": Kind(tr("bobina variable"), "vL", "henry"),
    "coupled inductors": Kind(tr("bobinas acopladas"), unit="henry", terminals=FOUR, body=SQUARE,
                              label_at=(90, 1.15), value_name="M"),
    "transformer": Kind(tr("transformador"), unit="ratio", terminals=FOUR, body=SQUARE, label_at=(90, 1.15),
                        value_name=tr("Relación")),
    # Fuentes: el + de una batería es su placa larga.
    "battery": Kind(tr("batería"), "battery1", "volt", "voltage"),
    "generator": Kind(tr("generador"), "esource", "volt", "voltage", letter="G"),
    "voltage-controlled voltage source": Kind(tr("fuente de tensión controlada por tensión"), "ecsource", "",
                                              "voltage", value_name=tr("Ganancia"), control="voltage"),
    "current-controlled voltage source": Kind(tr("fuente de tensión controlada por corriente"), "ecsource", "ohm",
                                              "voltage", value_name=tr("Ganancia"), control="current"),
    "voltage-controlled current source": Kind(
        tr("fuente de corriente controlada por tensión"), "american controlled current source", "siemens",
        "current", value_name=tr("Ganancia"), control="voltage"),
    "current-controlled current source": Kind(
        tr("fuente de corriente controlada por corriente"), "american controlled current source", "",
        "current", value_name=tr("Ganancia"), control="current"),
    # Interruptores y protección.
    "switch": Kind(tr("interruptor"), value_name="", states=OPEN),
    "push button": Kind(tr("pulsador"), value_name="", states=OPEN),
    "no contact": Kind(tr("contacto normalmente abierto"), value_name="", states=OPEN),
    "nc contact": Kind(tr("contacto normalmente cerrado"), value_name="", states=CLOSED),
    "changeover switch": Kind(tr("conmutador"), terminals={"C": (-1, 0), "1": (1, 0.5), "2": (1, -0.5)},
                              body=(-1, -0.5, 1, 0.5), label_at=(90, 0.6), value_name="", states=("1", "2")),
    "fuse": Kind(tr("fusible"), "fuse", "ampere"),
    # Medida: un amperímetro ideal es un cable, y un voltímetro ideal, un circuito abierto.
    "ammeter": Kind(tr("amperímetro"), "esource", value_name="", letter="A"),
    "voltmeter": Kind(tr("voltímetro"), "esource", value_name="", letter="V"),
    "ohmmeter": Kind(tr("óhmetro"), "esource", value_name="", letter="Ω", solved=False),
    "wattmeter": Kind(tr("vatímetro"), terminals={"I1": (-1, 0), "I2": (1, 0), "V1": (0, 1), "V2": (0, -1)},
                      body=SQUARE, label_at=(315, 0.6), value_name=""),
    # Lámparas y motores.
    "lamp": Kind(tr("lámpara"), "lamp", "ohm"),
    "motor": Kind(tr("motor"), "esource", "watt", letter="M", solved=False),
    # Electrónicos: solo se dibujan. La corriente de un diodo va de `start`, el ánodo, a `end`, el cátodo.
    "diode": Kind(tr("diodo"), "empty diode", value_name="", solved=False),
    "led": Kind(tr("LED"), "empty led", value_name="", solved=False),
    "zener": Kind(tr("diodo zener"), "empty Zener diode", "volt", solved=False),
    "schottky": Kind(tr("diodo Schottky"), "empty Schottky diode", value_name="", solved=False),
    "photodiode": Kind(tr("fotodiodo"), "empty photodiode", value_name="", solved=False),
    "thyristor": Kind(tr("tiristor"), terminals={"A": (-1, 0), "K": (1, 0), "G": (0.5, -0.5)}, body=(-1, -0.5, 1, 0.5),
                      label_at=(90, 0.4), value_name="", solved=False),
    "triac": Kind(tr("triac"), terminals={"MT2": (-1, 0), "MT1": (1, 0), "G": (0.5, -0.5)}, body=(-1, -0.5, 1, 0.5),
                  label_at=(90, 0.45), value_name="", solved=False),
    "pnp": Kind(tr("transistor PNP"), "pnp", symbol="\\beta", body=(-1, -1, 0.3, 1), solved=False,
                terminals={"B": (-1, 0), "E": (0, 1), "C": (0, -1)}, label_at=(0, 0.25)),
    "nmos": Kind(tr("MOSFET de canal N"), terminals={"G": (-1, 0), "D": (0, 1), "S": (0, -1)}, body=(-1, -1, 0.3, 1),
                 label_at=(0, 0.25), value_name="", solved=False),
    "pmos": Kind(tr("MOSFET de canal P"), terminals={"G": (-1, 0), "S": (0, 1), "D": (0, -1)}, body=(-1, -1, 0.3, 1),
                 label_at=(0, 0.25), value_name="", solved=False),
    "njfet": Kind(tr("JFET de canal N"), terminals={"G": (-1, 0), "D": (0, 1), "S": (0, -1)}, body=(-1, -1, 0.3, 1),
                  label_at=(0, 0.25), value_name="", solved=False),
    "pjfet": Kind(tr("JFET de canal P"), terminals={"G": (-1, 0), "S": (0, 1), "D": (0, -1)}, body=(-1, -1, 0.3, 1),
                  label_at=(0, 0.25), value_name="", solved=False),
    "igbt": Kind(tr("IGBT"), terminals={"G": (-1, 0), "C": (0, 1), "E": (0, -1)}, body=(-1, -1, 0.3, 1),
                 label_at=(0, 0.25), value_name="", solved=False),
    "op amp": Kind(tr("amplificador operacional"), terminals={"N": (-1, 0.5), "P": (-1, -0.5), "OUT": (1, 0)},
                   body=(-1, -0.8, 1, 0.8), label_at=(60, 0.7), value_name="", solved=False),
}
SIGNED = ("voltage source", "voltage-controlled voltage source", "current-controlled voltage source")   # + y − dentro
MARKED = ("ac voltage source", "generator")    # + y − fuera, aunque no se nombre su tensión

UNKNOWN = "?"         # el valor que hay que hallar, con el dato de una tensión o de una corriente
CAN_BE_UNKNOWN = ("resistor", "variable resistor", "thermistor", "photoresistor", "lamp", "impedance", "capacitor",
                  "polarized capacitor", "variable capacitor", "inductor", "variable inductor", "voltage source",
                  "ac voltage source", "current source", "ac current source", "battery", "generator")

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


def local(device: Device, point: Point) -> Point:
    """Un punto de un símbolo, dado respecto a su sitio y sin girar, en el plano."""
    dx, dy = turn((-point[0] if device.mirrored else point[0], point[1]), device.angle)
    return device.at[0] + dx, device.at[1] + dy


def terminals(device: Device) -> dict[str, Point]:
    """Dónde está cada terminal: {"B": (4, 2), "C": (5, 3), "E": (5, 1)}"""
    return {name: local(device, point) for name, point in KINDS[device.kind].terminals.items()}


def state_of(element: Branch | Device) -> str:
    """En qué está un contacto o un conmutador: "open", "closed", "1" o "2"; "" si no tiene estados."""
    return element.state or next(iter(KINDS[element.kind].states), "")


def upright(element: Branch) -> Branch:
    """El mismo contacto, puesto de izquierda a derecha o de abajo arriba, para que se lea derecho.

    Lo que lleva escrito, y los sentidos de su tensión y su corriente, se quedan donde estaban.
    """
    dx, dy = element.end[0] - element.start[0], element.end[1] - element.start[1]
    if not KINDS[element.kind].states or dx > TOLERANCE or abs(dx) <= TOLERANCE and dy > 0:
        return element
    return element._replace(
        start=element.end, end=element.start, label_reversed=not element.label_reversed,
        voltage_reversed=not element.voltage_reversed, current_reversed=not element.current_reversed)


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
        if element.control:
            if not kind.control:
                raise ValueError(tr("{}: solo una fuente dependiente lleva una tensión o corriente de control",
                                    describe(element)))
            names.append(element.control)
        _check_data(element)
    for name in names:
        if name and not name.isidentifier():
            raise ValueError(tr("El nombre «{}» no vale: usa letras, números y _, como R_1", name))
    if element.state and element.state not in kind.states:
        raise ValueError(tr("{}: no tiene ningún estado «{}»", describe(element), element.state))
    if element.value:
        value_latex(element)
    if isinstance(element, Device):
        _check_device(element)


def _check_data(element: Branch) -> None:
    """Los datos de una tensión o de una corriente: U_R = 12 [V]."""
    for name, text, unit in ((element.voltage, element.voltage_value, "volt"),
                             (element.current, element.current_value, "ampere")):
        if text and element.kind == "wire":
            raise ValueError(tr("{}: un cable no lleva datos. Pon un amperímetro", describe(element)))
        if text and not name:
            raise ValueError(tr("{}: al dato {} le falta el nombre, como en {}", describe(element), text,
                                "U_R = 12 [V]" if unit == "volt" else "I_1 = 2 [A]"))
        if text:
            _text_latex(describe(element), text, unit)


def read_datum(text: str) -> tuple[str, str]:
    """'U_R = 12 [V]' → ('U_R', '12 [V]'); 'U_R' → ('U_R', '')"""
    name, _, value = text.partition("=")
    return name.strip(), value.strip()


def datum_text(name: str, value: str) -> str:
    """Al revés: ('U_R', '12 [V]') → 'U_R = 12 [V]'"""
    return f"{name} = {value}" if value else name


def _check_device(element: Device) -> None:
    if not 0 <= element.position <= 100:
        raise ValueError(tr("{}: la posición del cursor va de 0 a 100 %", describe(element)))
    windings = [text for text in (element.primary, element.secondary) if text]
    if windings and element.kind != "coupled inductors":
        raise ValueError(tr("{}: solo unas bobinas acopladas llevan la inductancia de cada una", describe(element)))
    for text in windings:
        _text_latex(describe(element), text, "henry")
    if len(windings) == 2 and element.value:
        first, second, mutual = map(_henries, (*windings, element.value))
        if mutual ** 2 > first * second * (1 + TOLERANCE):
            raise ValueError(tr("{}: M no puede ser mayor que √(L₁·L₂), que aquí es {} H", describe(element),
                                f"{math.sqrt(first * second):.4g}"))


def _henries(text: str) -> float:
    """'50 [mH]' → 0.05. El texto ya está revisado."""
    match = VALUE.fullmatch(text)
    return (float(match["real"] or "nan") * parse_unit(match["unit"])).to("henry").magnitude


def _check_controls(circuit: Circuit) -> None:
    """Lo que controla una fuente dependiente tiene que ser la tensión o la corriente de un elemento, y de uno solo."""
    for element in circuit.elements:
        what = KINDS[element.kind].control
        if not what or not element.control:
            continue
        found = sum(getattr(e, what) == element.control for e in circuit.elements if isinstance(e, Branch))
        if not found:
            raise ValueError(
                tr("{}: ningún elemento tiene una tensión que se llame {}", describe(element), element.control)
                if what == "voltage" else
                tr("{}: ningún elemento tiene una corriente que se llame {}", describe(element), element.control))
        if found > 1:
            raise ValueError(tr("{}: hay {} elementos con {}, y no se sabe cuál la controla", describe(element),
                                found, element.control))


def _check_supplies(circuit: Circuit) -> None:
    """Dos alimentaciones con el mismo nombre son el mismo nudo: no pueden dar tensiones distintas."""
    values = {}
    for element in circuit.elements:
        if KINDS[element.kind].net == "supply" and element.name and element.value:
            if values.setdefault(element.name, element.value) != element.value:
                raise ValueError(tr("{} vale {} en un sitio y {} en otro, y es el mismo nudo", element.name,
                                    values[element.name], element.value))


def check(circuit: Circuit) -> None:
    """Lanza un ValueError que explica lo primero que está mal en el circuito."""
    if circuit.resistors not in STYLES["resistors"] or circuit.inductors not in STYLES["inductors"]:
        raise ValueError(tr("Estilo desconocido: {}, {}", circuit.resistors, circuit.inductors))
    names, supplies = set(), {e.name for e in circuit.elements if KINDS.get(e.kind, KINDS["wire"]).net == "supply"}
    for element in circuit.elements:
        _check_element(element)
        supply = KINDS[element.kind].net == "supply"      # varias pueden llamarse igual: son el mismo nudo
        if element.name and not supply and (element.name in names or element.name in supplies):
            raise ValueError(tr("Hay dos elementos que se llaman {}", element.name))
        names.add(element.name)
    _check_controls(circuit)
    _check_supplies(circuit)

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
    elif isinstance(element, Branch):         # de un terminal a otro de un símbolo, por dentro
        ends = _ends(element, circuit)
        on = [p for p in _ends(other, circuit) if distance(p, *ends) < TOLERANCE]
        if any(_on_body(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), other) for a in on for b in on if a != b):
            raise ValueError(tr("{}: pasa por encima de {} y lo tapa", describe(element), describe(other)))


def place(element: Branch, points: list[Point]) -> list[Point]:
    """Lleva unos puntos, dados respecto al centro del elemento y en su dirección, al plano."""
    (x1, y1), (x2, y2) = element.start, element.end
    length = math.dist(element.start, element.end) or 1
    cos, sin = (x2 - x1) / length, (y2 - y1) / length
    return [((x1 + x2) / 2 + x * cos - y * sin, (y1 + y2) / 2 + x * sin + y * cos) for x, y in points]


# --- Conexiones ---

def nodes(circuit: Circuit) -> list[list[Point]]:
    """Los nudos eléctricos: cada uno, con todos los puntos que une.

    Conectan los extremos que coinciden y un extremo sobre un cable. Dos cables que se cruzan
    sin un nudo dibujado no conectan. Todas las tierras son el mismo nudo, y las alimentaciones
    que se llaman igual, también.
    """
    check(circuit)
    return nets(circuit)


def nets(circuit: Circuit) -> list[list[Point]]:
    """Lo mismo que nodes, sin revisar el circuito: el editor lo mira también a medias."""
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
    same: dict[str, list[Point]] = {}
    for element in circuit.elements:
        net = KINDS[element.kind].net
        if net == "ground" or net == "supply" and element.name:
            same.setdefault("" if net == "ground" else element.name, []).append(element.at)
    for points in same.values():
        join(points)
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


RATIO = re.compile(r"\s*(\d+\.?\d*)\s*:\s*(\d+\.?\d*)\s*")


def value_latex(element: Branch | Device) -> str:
    """'10 [Ω]' → '\\qty{10}{\\ohm}'; vale también un complejo: '3 + 4j [Ω]', '230∠30° [V]'"""
    who, kind = describe(element), KINDS[element.kind]
    if not kind.value_name:
        raise ValueError(tr("{}: no lleva ningún valor", who))
    if element.value.strip() == UNKNOWN:
        if element.kind not in CAN_BE_UNKNOWN:
            raise ValueError(tr("{}: su valor no puede ser la incógnita", who))
        return "{?}"                      # entre llaves, para que no se pegue al igual
    if kind.unit != "ratio":
        return _text_latex(who, element.value, kind.unit)
    match = RATIO.fullmatch(element.value)
    if match is None or not float(match[1]) or not float(match[2]):
        raise ValueError(tr("{}: no entiendo la relación «{}». Escríbela como 10:1", who, element.value))
    return f"{match[1]}{{:}}{match[2]}"


def _text_latex(who: str, text: str, unit: str) -> str:
    """El LaTeX de un valor escrito como en la Hoja, si su unidad es de las de `unit`."""
    match = VALUE.fullmatch(text)
    if match is None:
        example = f"10 [{unit_label(parse_unit(unit))}]" if unit else "100"
        raise ValueError(tr("{}: no entiendo el valor «{}». Escríbelo como {}", who, text, example))
    written = parse_unit(match["unit"]) if match["unit"] else None
    if unit and (written is None or written.dimensionality != parse_unit(unit).dimensionality):
        raise ValueError(tr("{}: el valor «{}» tiene que llevar una unidad de [{}]", who, text,
                            unit_label(parse_unit(unit))))
    if written is not None and not unit:
        raise ValueError(tr("{}: el valor «{}» no lleva unidad", who, text))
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
    if KINDS[element.kind].control and element.control and shown != "name":      # 2 U_x
        value += ("\\," if value else "") + name_latex(element.control, used)
    if element.kind == "potentiometer" and element.position != 50:
        value += (",\\ " if value else "") + f"\\qty{{{element.position:g}}}{{\\percent}}"
    if symbol and value or element.kind == "transformer":
        value = f"{symbol} = {value}" if symbol else value
        return "$" + ",\\ ".join(part for part in (name, value) if part) + "$" if name or value else ""
    return "$" + " = ".join(part for part in (name, value) if part) + "$" if name or value else ""


def _datum_latex(element: Branch, what: str, used: dict) -> str:
    """El nombre de la tensión ("voltage") o de la corriente ("current"), con su dato si lo lleva."""
    name, text = getattr(element, what), getattr(element, f"{what}_value")
    value = " = " + _text_latex(describe(element), text, "volt" if what == "voltage" else "ampere") if text else ""
    return f"${name_latex(name, used)}{value}$"


def _tex_point(point: Point) -> str:
    return f"({_coordinate(point[0])},{_coordinate(point[1])})"


def _parts_latex(symbol: list[Part], place) -> list[str]:
    """Los trazos de un símbolo de circuit_shapes.py; `place` lleva cada punto a su sitio."""
    def path(points: list[Point], join: str = " -- ") -> str:
        return join.join(_tex_point(place(point)) for point in points)

    (x, y), right, up = place((0, 0)), place((1, 0)), place((0, 1))
    reflected = (right[0] - x) * (up[1] - y) < (right[1] - y) * (up[0] - x)
    lines = []
    for what, options in (("line", ""), ("arrow", "[-latex]"), ("thick", "[line width=0.8pt]")):
        drawn = [path(part.points) for part in symbol if part.what == what]
        lines += [f"\\draw{options} {' '.join(drawn)};"] if drawn else []
    for part in symbol:
        if part.what in ("R", "L"):
            # circuitikz pone las espiras siempre al mismo lado del sentido: reflejada, se recorre al revés.
            points = part.points[::-1] if reflected else part.points
            lines.append(f"\\draw {path(points, f' to[{part.what}] ')};")
        elif part.what == "circle":
            lines.append(f"\\draw[line width=0.8pt] {path(part.points)} circle[radius={RADIUS}];")
        elif part.what in ("open", "dot"):
            options = "ocirc, fill=white" if part.what == "open" else "circ"
            lines.append(f"\\node[{options}] at {path(part.points)} {{}};")
        elif part.what == "text":
            text = f"${part.text}$".replace("−", "-") if part.text in "+−" else part.text
            lines.append(f"\\node at {path(part.points)} {{{text}}};")
    return lines


def _along(points: list[Point]):
    """Lleva un punto, dado respecto al centro de un elemento y en su dirección, al plano."""
    (x1, y1), (x2, y2) = points
    length = math.dist(*points)
    cos, sin = (x2 - x1) / length, (y2 - y1) / length
    return lambda p: ((x1 + x2) / 2 + p[0] * cos - p[1] * sin, (y1 + y2) / 2 + p[0] * sin + p[1] * cos)


def _contact_latex(element: Branch, used: dict) -> list[str]:
    """Un contacto: sus trazos y, alrededor, lo que lleva escrito. Va siempre derecho."""
    out = 1 if upright(element) is element else -1       # hacia qué lado del dibujo queda su `end`
    element = upright(element)
    place, reach = _along([element.start, element.end]), math.dist(element.start, element.end) / 2
    side = -1 if element.label_reversed else 1           # el del nombre; la tensión y la corriente, al otro

    def beside(x: float, side: int, text: str) -> str:
        away = 0.52 if side > 0 else 0.15                 # la lámina queda siempre a la izquierda
        (x0, y0), (x1, y1) = place((x, 0)), place((x, side))
        return f"\\node[anchor={_facing(x1 - x0, y1 - y0)}] at {_tex_point(place((x, side * away)))} {{{text}}};"

    leads = [Part("line", [(-reach, 0), (-CONTACT, 0)]), Part("line", [(CONTACT, 0), (reach, 0)])]
    lines = _parts_latex(leads + parts(element, state_of(element)), place)
    label = _label(element, used)
    if label:
        lines.append(beside(0, side, label))
    if element.voltage or element.voltage_arrow:
        plus = 0.65 if element.voltage_reversed else -0.65
        lines += [f"\\node at {_tex_point(place((x, -side * 0.25)))} {{${sign}$}};" for x, sign in ((plus, "+"), (-plus, "-"))]
        if element.voltage_arrow:
            way = [place((x, -side * 0.25)) for x in (plus * 0.7, -plus * 0.7)]
            lines.append(f"\\draw[-latex] {_tex_point(way[0])} -- {_tex_point(way[1])};")
        if element.voltage:
            lines.append(beside(0, -side, _datum_latex(element, "voltage", used)))
    if element.current:
        way, where = "<" if element.current_reversed == (out > 0) else ">", "_" if side * out > 0 else "^"
        arrow = f"i{where}{way}={{{_datum_latex(element, 'current', used)}}}"
        lines.append(f"\\draw {_tex_point(place((out * CONTACT, 0)))} to[short, {arrow}] "
                     f"{_tex_point(place((out * reach, 0)))};")
    return lines


def _branch_latex(element: Branch, tikz_name: str, circuit: Circuit, used: dict) -> list[str]:
    points = _ends(element, circuit)
    if KINDS[element.kind].states:
        return _contact_latex(element._replace(start=points[0], end=points[1]), used)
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
    voltage = _datum_latex(element, "voltage", used) if element.voltage else ""
    if not voltage and (element.voltage_arrow or element.kind in MARKED):
        voltage = "\\ "           # la flecha, o el + y el − de la alterna, salen aunque no haya nombre
    signs_inside = element.kind in SIGNED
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
        options.append(f"i{side}{way}={{{_datum_latex(element, 'current', used)}}}")
    if element.kind == "ac current source":   # la flecha es la de continua: la onda va aparte
        extra.append(f"\\node at ($({tikz_name}.center)!0.5!({tikz_name}.90)$) {{$\\scriptstyle\\sim$}};")
    if extra:
        options.append(f"name={tikz_name}")
    if signs_inside:      # aparte: antes de la 1.6.7, circuitikz los gira con el símbolo y el − parece una |
        for sign, along in (("$+$", SIGN), ("$\\vphantom{+}-$", -SIGN)):
            extra.append(f"\\node at {_tex_point(_along(points)((along, 0)))} {{{sign}}};")
    if kind.letter:       # también aparte: así no se tumba con el símbolo
        letter = "$\\Omega$" if kind.letter == "Ω" else kind.letter
        extra.append(f"\\node at {_tex_point(_along(points)((0, 0)))} {{{letter}}};")
    return [f"\\draw {start} to[{', '.join(options)}] {end};", *extra]


def _facing(x: float, y: float) -> str:
    """El lado de una etiqueta que mira al símbolo, si está hacia (x, y): (1, 0) → 'west'"""
    vertical = "south" if y > 0.3 else "north" if y < -0.3 else ""
    horizontal = "west" if x > 0.3 else "east" if x < -0.3 else ""
    return f"{vertical} {horizontal}".strip()


def _device_latex(element: Device, tikz_name: str, used: dict) -> list[str]:
    kind = KINDS[element.kind]
    symbol = parts(element, state_of(element))
    options = [kind.tikz]
    if element.angle % 360 and element.kind not in ("node", "terminal"):   # un círculo no se gira
        options.append(f"rotate={_coordinate(element.angle)}")
    if element.mirrored and len(kind.terminals) > 1:
        options.append("xscale=-1")
    if element.kind == "terminal":
        options.append("fill=white")          # tapa el cable que llega a su centro
    at = _tex_point(element.at)
    lines = _parts_latex(symbol, lambda p: local(element, p)) if symbol else [
        f"\\node[{', '.join(options)}] ({tikz_name}) at {at} {{}};"]
    for name, point in terminals(element).items():
        if name and not symbol:               # del símbolo a su punto de la cuadrícula
            lines.append(f"\\draw ({tikz_name}.{name}) -- {_tex_point(point)};")
    for text, x in ((element.primary, -0.8), (element.secondary, 0.8)):
        if text:                              # la inductancia de cada bobina, por fuera
            spot, (ax, ay) = local(element, (x, 0)), local(element._replace(at=(0, 0)), (math.copysign(1, x), 0))
            value = _text_latex(describe(element), text, "henry")
            lines.append(f"\\node[anchor={_facing(ax, ay)}] at {_tex_point(spot)} {{${value}$}};")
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

# Las medidas de fábrica de los símbolos menos comunes: solo se escriben si el circuito los lleva.
KIND_STYLE = {
    "variable resistor": "bipoles/tgeneric/height=0.7, bipoles/tgeneric/width=0.8, "
                         "bipoles/vresistor/height=0.6, bipoles/vresistor/width=0.8",
    "photoresistor": "bipoles/photoresistor/height=0.6, bipoles/photoresistor/height 2=0.3, "
                     "bipoles/photoresistor/width=0.8",
    "thermistor": "bipoles/thermistor/main=0.7, bipoles/thermistor/height=0.428, bipoles/thermistor/width=0.8",
    "varistor": "bipoles/varistor/main=0.7, bipoles/varistor/height=0.428, bipoles/varistor/width=0.8",
    **dict.fromkeys(("diode", "led", "zener", "schottky", "photodiode"),
                    "bipoles/diode/height=0.5, bipoles/diode/width=0.4"),
    "polarized capacitor": "bipoles/ecapacitor/height=0.5, bipoles/ecapacitor/width=0.2",
    "variable capacitor": "bipoles/vcapacitor/height=0.6, bipoles/vcapacitor/width=0.2",
    "variable inductor": "bipoles/vcuteinductor/coils=5, bipoles/vcuteinductor/width=0.6, "
                         "bipoles/vamericaninductor/coils=4, bipoles/vamericaninductor/width=0.8, "
                         "bipoles/tfullgeneric/height=0.7, bipoles/tfullgeneric/width=0.8",
}

PACKAGES = "\\usepackage{amsmath, siunitx, circuitikz}"

DOCUMENT = r"""\documentclass[border=5mm]{standalone}
\usepackage{iftex}
\ifpdftex\usepackage[T1]{fontenc}\fi
\usepackage{lmodern}
<packages>

\begin{document}
<body>\end{document}
"""


def picture_latex(circuit: Circuit, notes: Sequence[tuple[Point, str, str]] = ()) -> str:
    """El dibujo, con todo su estilo dentro: sale igual en cualquier documento.

    `notes` son textos pequeños: su punto, la esquina del texto que lo toca y el texto.
    """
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
    marks += [f"\\node[anchor={anchor}, inner sep=2pt] at {_tex_point(point)} {{\\scriptsize {text}}};"
              for point, anchor, text in notes]
    kinds = {element.kind for element in circuit.elements}
    style = ",\n".join("    " + line.format(resistors=circuit.resistors, inductors=circuit.inductors)
                       for line in (*STYLE, *dict.fromkeys(KIND_STYLE[kind] for kind in KIND_STYLE if kind in kinds)))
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
