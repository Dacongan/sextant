"""Símbolos hechos con trazos: los que circuitikz no trae, o no como hacen falta.

Son los que cambian con su estado (un interruptor abierto o cerrado, el cursor de un potenciómetro)
y casi todos los de más de dos terminales. Cada símbolo es una lista de partes, en cm y sin girar. De esa misma
lista salen el dibujo de la pantalla (circuit_draw.py) y el del papel (circuits.py).
"""

import math
from typing import NamedTuple

Point = tuple[float, float]
RADIUS = 0.42         # cm: el círculo de una fuente o de un aparato de medida
CONTACT = 0.4         # del centro de un contacto a cada uno de sus lados
SLIDE = 0.45          # lo que recorre el cursor de un potenciómetro a cada lado del centro


class Part(NamedTuple):
    """Una parte de un símbolo.

    `what` dice qué es: "line" (un hilo), "thick" (un trazo del símbolo), "arrow" (un hilo que acaba en
    flecha), "R" y "L" (una resistencia y una bobina entre dos puntos), "circle" (alrededor de un
    punto), "open" y "dot" (un círculo pequeño, vacío o lleno) y "text" (una letra, siempre derecha).
    """
    what: str
    points: list[Point]
    text: str = ""


def _switch(closed: bool) -> list[Part]:
    a = CONTACT
    return [Part("thick", [(-a, 0), (a, 0) if closed else (0.3, 0.36)]), Part("open", [(-a, 0)]), Part("open", [(a, 0)])]


def _push_button(closed: bool) -> list[Part]:
    a, bar = CONTACT, 0.08 if closed else 0.24
    return [Part("thick", [(-a, bar), (a, bar)]), Part("thick", [(0, bar), (0, bar + 0.26)]),
            Part("open", [(-a, 0)]), Part("open", [(a, 0)])]


def _contact_no(closed: bool) -> list[Part]:
    """Normalmente abierto. Cerrado lleva dos topes: sin ellos parecería un cable."""
    a = CONTACT
    if not closed:
        return [Part("thick", [(-a, 0), (0.32, 0.36)])]
    return [Part("thick", [(-a, 0), (a, 0)]), *(Part("thick", [(x, -0.12), (x, 0.12)]) for x in (-a, a))]


def _contact_nc(closed: bool) -> list[Part]:
    """Normalmente cerrado: la lámina se apoya en un tope, que es lo que lo distingue."""
    a = CONTACT
    return [Part("thick", [(-a, 0), (0.5, 0.27) if closed else (0.26, 0.46)]), Part("thick", [(a, 0), (a, 0.24)])]


def _changeover(position: str) -> list[Part]:
    a, y = CONTACT, 0.5 if position == "1" else -0.5
    return [Part("line", [(-1, 0), (-a, 0)]), Part("line", [(a, 0.5), (1, 0.5)]), Part("line", [(a, -0.5), (1, -0.5)]),
            Part("thick", [(-a, 0), (a, y)]), *(Part("open", [p]) for p in ((-a, 0), (a, 0.5), (a, -0.5)))]


def _potentiometer(percent: float) -> list[Part]:
    """El cursor, en su sitio: a la izquierda con 0 % y a la derecha con 100 %."""
    x = SLIDE * (percent / 50 - 1)
    way = [(0, 1), (0, 0.21)] if not x else [(0, 1), (0, 0.6), (x, 0.6), (x, 0.21)]
    return [Part("R", [(-1, 0), (1, 0)]), Part("arrow", way)]


def _windings(first_down: bool, second_down: bool) -> list[Part]:
    """Dos bobinas enfrentadas, con sus puntos de polaridad: la corriente que entra por ellos suma flujo."""
    x = 0.45
    return [Part("line", [(-1, 1), (-x, 1)]), Part("line", [(-x, -1), (-1, -1)]),
            Part("line", [(1, 1), (x, 1)]), Part("line", [(x, -1), (1, -1)]),
            Part("L", [(-x, 1), (-x, -1)]), Part("L", [(x, -1), (x, 1)]),
            Part("dot", [(-0.7, -0.65 if first_down else 0.65)]), Part("dot", [(0.7, -0.65 if second_down else 0.65)])]


CORE = [Part("thick", [(x, -0.5), (x, 0.5)]) for x in (-0.06, 0.06)]
# El contador de corriente va de I1 a I2, y el de tensión, de V1 a V2. Los puntos marcan I1 y V1.
WATTMETER = [Part("line", [(-1, 0), (-RADIUS, 0)]), Part("line", [(RADIUS, 0), (1, 0)]),
             Part("line", [(0, 1), (0, RADIUS)]), Part("line", [(0, -RADIUS), (0, -1)]),
             Part("circle", [(0, 0)]), Part("text", [(0, 0)], "W"),
             Part("dot", [(-0.6, 0.17)]), Part("dot", [(0.17, 0.6)])]
BAR = [Part("line", [(0, 0), (0, -0.28)]), Part("thick", [(-0.3, -0.28), (0.3, -0.28)])]


def _triangle(x: float, tip: float, y: float) -> Part:
    """Un diodo: su base está en `x` y su punta, en `tip`."""
    return Part("thick", [(x, y - 0.24), (x, y + 0.24), (tip, y), (x, y - 0.24)])


GATE = Part("line", [(0.2, 0), (0.5, -0.3), (0.5, -0.5)])
THYRISTOR = [Part("line", [(-1, 0), (-0.2, 0)]), Part("line", [(0.2, 0), (1, 0)]), _triangle(-0.2, 0.2, 0),
             Part("thick", [(0.2, -0.24), (0.2, 0.24)]), GATE]
TRIAC = [Part("line", [(-1, 0), (-0.2, 0)]), Part("line", [(0.2, 0), (1, 0)]), _triangle(-0.2, 0.2, 0.24),
         _triangle(0.2, -0.2, -0.24), *(Part("thick", [(x, -0.48), (x, 0.48)]) for x in (-0.2, 0.2)), GATE]
PLATE = [Part("line", [(-1, 0), (-0.48, 0)]), Part("thick", [(-0.48, -0.3), (-0.48, 0.3)])]     # la puerta aislada
CHANNEL = Part("thick", [(-0.34, -0.4), (-0.34, 0.4)])
LEGS = [Part("line", [(-0.34, side * 0.27), (0, side * 0.27), (0, side)]) for side in (1, -1)]


def _mosfet(channel: str) -> list[Part]:
    """De enriquecimiento, con el sustrato unido a la fuente: abajo en el de canal N y arriba en el de canal P."""
    channels = [Part("thick", [(-0.34, y - 0.1), (-0.34, y + 0.1)]) for y in (-0.29, 0, 0.29)]
    bulk = [Part("line", [(0, 0), (0, -0.27)]), Part("arrow", [(0, 0), (-0.34, 0)])] if channel == "n" else [
        Part("line", [(0, 0), (0, 0.27)]), Part("arrow", [(-0.34, 0), (0, 0)])]
    return [*PLATE, *channels, *LEGS, *bulk]


FIXED = {
    "thyristor": THYRISTOR,
    "triac": TRIAC,
    "nmos": _mosfet("n"),
    "pmos": _mosfet("p"),
    "njfet": [CHANNEL, *LEGS, Part("arrow", [(-1, 0), (-0.34, 0)])],
    "pjfet": [CHANNEL, *LEGS, Part("line", [(-1, 0), (-0.34, 0)]), Part("arrow", [(-0.34, 0), (-0.65, 0)])],
    "igbt": [*PLATE, CHANNEL, Part("line", [(-0.34, 0.16), (0, 0.5), (0, 1)]), Part("arrow", [(-0.34, -0.16), (0, -0.5)]),
             Part("line", [(0, -0.5), (0, -1)])],
    "op amp": [Part("thick", [(-0.6, -0.8), (-0.6, 0.8), (0.7, 0), (-0.6, -0.8)]), Part("line", [(-1, 0.5), (-0.6, 0.5)]),
               Part("line", [(-1, -0.5), (-0.6, -0.5)]), Part("line", [(0.7, 0), (1, 0)]),
               Part("text", [(-0.4, 0.45)], "−"), Part("text", [(-0.4, -0.45)], "+")],
    "wattmeter": WATTMETER,
    "signal ground": [BAR[0], Part("thick", [(-0.3, -0.28), (0.3, -0.28), (0, -0.62), (-0.3, -0.28)])],
    "chassis ground": [*BAR, *(Part("thick", [(x, -0.28), (x - 0.14, -0.52)]) for x in (-0.28, 0, 0.28))],
    "protective earth": [*BAR, Part("thick", [(-0.19, -0.4), (0.19, -0.4)]), Part("thick", [(-0.08, -0.52), (0.08, -0.52)]),
                         Part("circle", [(0, -0.36)])],
    "positive supply": [Part("arrow", [(0, 0), (0, 0.5)])],
    "negative supply": [Part("arrow", [(0, 0), (0, -0.5)])],
}
CONTACTS = {"switch": _switch, "push button": _push_button, "no contact": _contact_no, "nc contact": _contact_nc}


def parts(element, state: str = "") -> list[Part]:
    """Las partes de un símbolo, o [] si es de los que dibuja circuitikz. `state` es en el que está."""
    if element.kind in CONTACTS:
        return CONTACTS[element.kind](state == "closed")
    if element.kind == "changeover switch":
        return _changeover(state)
    if element.kind == "potentiometer":
        return _potentiometer(element.position)
    if element.kind in ("transformer", "coupled inductors"):
        coils = _windings(element.primary_dot_down, element.secondary_dot_down)
        return coils + CORE if element.kind == "transformer" else coils
    return FIXED.get(element.kind, [])


def circle(centre: Point) -> list[Point]:
    """El círculo de un símbolo, como una línea cerrada."""
    return [(centre[0] + RADIUS * math.cos(k * math.pi / 16), centre[1] + RADIUS * math.sin(k * math.pi / 16))
            for k in range(33)]
