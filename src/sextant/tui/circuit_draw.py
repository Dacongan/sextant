"""Dibujo de un circuito en la terminal: símbolos en braille sobre una cuadrícula.

Las medidas son las que tienen los símbolos en circuitikz, en cm: así, lo que cabe en la
pantalla cabe en el papel. draw() da los caracteres y los colores de cada celda; View dice
qué trozo del plano se ve.
"""

import math
from collections import defaultdict
from typing import NamedTuple

from sextant.circuit_edit import GRID, ends, snap
from sextant.circuit_shapes import CONTACT, RADIUS, Part, circle, parts
from sextant.circuits import (
    KINDS, MARKED, SIGNED, Branch, Circuit, Device, Point, datum_text, dots, local, place, state_of, turn, upright,
)
from sextant.format import pretty_name
from sextant.tui import ship_render

SCALES = (2, 4, 8, 12, 16)   # columnas por cm (y la mitad de filas): la cuadrícula cae en celdas enteras
DETAIL = 8                   # con menos, no caben los signos ni los textos secundarios
BOX = (0.56, 0.21)           # media resistencia: largo y ancho
CONTACTS = {name for name, kind in KINDS.items() if kind.states and not kind.terminals}
# Medio ancho de un símbolo, para no escribir encima; el de BOX, si no está aquí.
HEIGHT = {"capacitor": 0.3, "inductor": 0.2, "polarized capacitor": 0.3, "battery": 0.3, "lamp": RADIUS,
          "diode": 0.26, "zener": 0.26, "schottky": 0.26, "led": 0.5, "photodiode": 0.5, "fuse": 0.15, "thermistor": 0.33, "varistor": 0.33, "photoresistor": 0.45,
          **dict.fromkeys(("variable resistor", "variable capacitor", "variable inductor"), 0.4),
          **{name: RADIUS for name, kind in KINDS.items() if kind.source and name != "battery" or kind.letter}}
DIODES = ("diode", "led", "zener", "schottky", "photodiode")
CHARS = {"open": "○", "dot": "•"}
MARK = "◉"                   # un terminal que conecta, o del que se puede tirar
# Los símbolos de un punto, sin girar. El nudo y el terminal son un carácter.
SHAPES = {
    "node": [], "terminal": [],
    "ground": [[(0, 0), (0, -0.28)], [(-0.3, -0.28), (0.3, -0.28)], [(-0.18, -0.41), (0.18, -0.41)],
               [(-0.06, -0.54), (0.06, -0.54)]],
    "npn": [[(-1, 0), (-0.36, 0)], [(-0.36, -0.36), (-0.36, 0.36)], [(-0.36, 0.16), (0, 0.5), (0, 1)],
            [(-0.36, -0.16), (0, -0.5), (0, -1)], [(-0.21, -0.45), (0, -0.5), (-0.05, -0.3)]],
    "pnp": [[(-1, 0), (-0.36, 0)], [(-0.36, -0.36), (-0.36, 0.36)], [(-0.36, 0.16), (0, 0.5), (0, 1)],
            [(-0.36, -0.16), (0, -0.5), (0, -1)], [(-0.15, 0.21), (-0.36, 0.16), (-0.31, 0.36)]],
}
WIRE, ELEMENT, PICKED = 1, 2, 3   # qué se ve si dos líneas comparten celda


class View(NamedTuple):
    """El trozo del plano que se ve: su centro, en cm, la escala y el tamaño en celdas."""
    x: float
    y: float
    scale: int
    columns: int
    rows: int

    def cell(self, point: Point) -> tuple[int, int]:
        """La columna y la fila de un punto."""
        u, v = self.dot(point)
        return math.floor(u / 2), math.floor(v / 4)

    def dot(self, point: Point) -> tuple[float, float]:
        """Lo mismo en puntos de braille: 2 por columna y 4 por fila."""
        return (2 * (self.columns // 2) + 2 * self.scale * (point[0] - self.x) + 0.5,
                4 * (self.rows // 2) - 2 * self.scale * (point[1] - self.y) + 1.5)

    def point(self, column: int, row: int) -> Point:
        """El punto del plano que hay en una celda."""
        return (self.x + (column - self.columns // 2) / self.scale,
                self.y - 2 * (row - self.rows // 2) / self.scale)


def fit(circuit: Circuit, columns: int, rows: int) -> tuple[float, float, int]:
    """El centro y la mayor escala con la que un circuito cabe entero, con sitio para los nombres."""
    points = [p for e in circuit.elements for p in ends(e)] or [(0, 0)]
    low, high = ([pick(p[k] for p in points) for k in (0, 1)] for pick in (min, max))
    centre = snap(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2))
    room = [s for s in SCALES if (high[0] - low[0] + 3) * s <= columns and (high[1] - low[1] + 2) * s / 2 <= rows
            and all(_text_reach(e, centre[0], s) <= columns / 2 for e in circuit.elements)]
    return *centre, max(room, default=SCALES[0])


def _text_reach(element: Branch | Device, x: float, scale: int) -> float:
    """A cuántas columnas de `x` llega el nombre de un elemento: encima si está tumbado, y si no, al lado."""
    size = len(_label(element, scale >= DETAIL))
    if isinstance(element, Device):
        return abs(element.at[0] - x) * scale + 0.8 * scale + size if size else 0
    (x1, y1), (x2, y2) = element.start, element.end
    beside = size / 2 if abs(y2 - y1) < abs(x2 - x1) else size + 0.8 * scale
    return abs((x1 + x2) / 2 - x) * scale + beside if size else 0


def number_nodes(cells, view: View, nodes: list[list[Point]], tone: int) -> None:
    """Escribe (0), (1)... junto a cada nudo, donde no pise nada."""
    for n, points in enumerate(nodes):
        text = f"({n})"
        size = len(text)
        places = [(column + dx, row + dy) for dy, dx in ((-1, 1), (-1, -size), (1, 1), (1, -size), (0, 1), (0, -size))
                  for column, row in map(view.cell, points)]
        inside = [(x, y) for x, y in places if 0 <= y < view.rows and 0 <= x <= view.columns - size]
        free = [(x, y) for x, y in inside if all(chr(c) in " ·" for c in cells.chars[y, x:x + size])]
        # Mejor si no queda pegado a un nombre: C₁(0) parecería una sola cosa.
        free = [(x, y) for x, y in free if not any(chr(c).isalnum() for c in cells.chars[y, max(x - 1, 0):x + size + 1])] or free
        for x, y in (free or inside)[:1]:
            ship_render.write(cells, text, x, y, tone)


def write_values(cells, view: View, circuit: Circuit, values: list[tuple[int, str, str]], tone: int) -> int:
    """Escribe la tensión o la corriente de cada elemento a su lado: (elemento, texto, signo o flecha).

    Un valor queda siempre más cerca de su elemento que de cualquier otro, para que no parezca del vecino.
    El que no cabe así, o pisaría algo, se deja sin escribir. Devuelve cuántos son.
    """
    drawn = {k: _drawn_cells(view, circuit, element) for k, element in enumerate(circuit.elements)
             if element.kind != "wire" and not (isinstance(element, Device) and len(KINDS[element.kind].terminals) == 1)}
    missing = 0
    for k, text, mark in values:
        text = f" {mark}{text} "          # con aire alrededor, para que no se pegue a nada
        free = next((spot for spot in _spots(view, circuit.elements[k], len(text))
                     if all(chr(c) in " ·" for c in cells.chars[spot[1], spot[0]:spot[0] + len(text)])
                     and _is_nearest(spot, len(text), k, drawn)), None)
        if free:
            ship_render.write(cells, text, *free, tone)
        missing += free is None
    return missing


def _drawn_cells(view: View, circuit: Circuit, element: Branch | Device) -> list[tuple[int, int]]:
    """Las celdas (columna, fila) que ocupa un elemento, con sus patillas y su nombre."""
    alone = draw(circuit._replace(elements=[element]), view, defaultdict(int))
    return [(x, y) for y, row in enumerate(alone.chars) for x, c in enumerate(row) if chr(c) not in " ·"]


def _spots(view: View, element: Branch | Device, size: int) -> list[tuple[int, int]]:
    """Dónde puede ir un texto de `size` celdas junto a un elemento, de más cerca de su centro a más lejos."""
    x, y = view.cell(element.at if isinstance(element, Device) else place(element, [(0, 0)])[0])
    reach = max(3, round(view.scale * 0.6))
    side = reach + len(_label(element, view.scale >= DETAIL)) + 2     # también más allá de su nombre
    spots = [(column, row) for row in range(max(y - reach, 0), min(y + reach + 1, view.rows))
             for column in range(max(x - side - size, 0), min(x + side, view.columns - size) + 1)]
    return sorted(spots, key=lambda spot: (_gap(spot, size, (x, y)), abs(spot[0] + size / 2 - x)))


def _gap(spot: tuple[int, int], size: int, cell: tuple[int, int]) -> float:
    """La distancia de un texto a una celda, en columnas: una fila mide como dos. El aire de los lados no cuenta."""
    left, right = spot[0] + 1, spot[0] + size - 2
    return math.hypot(max(left - cell[0], cell[0] - right, 0), 2 * (spot[1] - cell[1]))


def _is_nearest(spot: tuple[int, int], size: int, k: int, drawn: dict[int, list[tuple[int, int]]]) -> bool:
    """Si el texto queda más cerca del elemento `k` que de los demás."""
    own = min((_gap(spot, size, cell) for cell in drawn[k]), default=math.inf)
    return all(own < _gap(spot, size, cell) for other in drawn if other != k for cell in drawn[other])


def _arrow(points: list[Point], size: float = 0.17) -> list[list[Point]]:
    """Una línea acabada en flecha."""
    (x1, y1), (x2, y2) = points[-2:]
    way = math.degrees(math.atan2(y1 - y2, x1 - x2))
    left, right = (turn((size, 0), way + side) for side in (30, -30))
    return [points, [(x2 + left[0], y2 + left[1]), (x2, y2), (x2 + right[0], y2 + right[1])]]


def symbol(element: Branch) -> tuple[float, list[list[Point]]]:
    """Media longitud del símbolo y sus líneas, centradas en el origen y de `start` a `end`."""
    kind = element.kind
    if kind == "wire":
        return 0, []
    if kind in CONTACTS:
        return CONTACT, _lines(parts(element, state_of(element)))
    if kind in ("capacitor", "variable capacitor"):
        a, b = 0.1, HEIGHT["capacitor"]
        across = _arrow([(-0.33, -0.36), (0.36, 0.36)]) if kind != "capacitor" else []
        return a, [[(-a, -b), (-a, b)], [(a, -b), (a, b)], *across]
    if kind == "polarized capacitor":     # la placa del +, hueca, y la otra, llena
        a, b = 0.13, HEIGHT[kind]
        return a, [[(-a, -b), (-a, b), (-0.03, b), (-0.03, -b), (-a, -b)], [(0.07, -b), (0.07, b)], [(a, -b), (a, b)]]
    if kind == "battery":                 # la placa larga es el +
        a, b = 0.1, HEIGHT[kind]
        return a, [[(-a, -b / 2), (-a, b / 2)], [(a, -b), (a, b)]]
    if kind in ("inductor", "variable inductor"):     # cuatro arcos
        a, b = 0.48, HEIGHT["inductor"]
        across = _arrow([(-0.33, -0.3), (0.33, 0.42)]) if kind != "inductor" else []
        return a, [[(a * (t / 16 - 1), b * abs(math.sin(math.pi * t / 8))) for t in range(33)], *across]
    if kind in DIODES:                    # el triángulo apunta al cátodo
        a, b = 0.2, 0.26
        bar = {"zener": [(a - 0.12, -b), (a, -b), (a, b), (a + 0.12, b)],
               "schottky": [(a - 0.12, -b + 0.1), (a - 0.12, -b), (a, -b), (a, b), (a + 0.12, b), (a + 0.12, b - 0.1)]}
        light = {"led": [(-0.1, 0.3), (0.12, 0.62)], "photodiode": [(0.12, 0.62), (-0.1, 0.3)]}.get(kind, [])
        rays = [line for x in (0, 0.2) if light for line in _arrow([(p + x, q) for p, q in light], 0.12)]
        return a, [[(-a, -b), (-a, b), (a, 0), (-a, -b)], bar.get(kind, [(a, -b), (a, b)]), *rays]
    if kind == "lamp":
        d = RADIUS * math.sqrt(0.5)
        return RADIUS, [circle((0, 0)), [(-d, -d), (d, d)], [(-d, d), (d, -d)]]
    if kind == "fuse":
        a, b = 0.35, HEIGHT[kind]
        return a, [[(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)], [(-a, 0), (a, 0)]]
    if not KINDS[kind].source and not KINDS[kind].letter:
        a, b = BOX
        across = {"variable resistor": _arrow([(-0.3, -0.4), (0.3, 0.4)]),
                  "photoresistor": [*_arrow([(-0.3, 0.6), (-0.1, 0.27)], 0.12), *_arrow([(0, 0.6), (0.2, 0.27)], 0.12)]}
        slanted = [[(-0.5, -0.33), (-0.28, -0.33), (0.3, 0.33)]] if kind in ("thermistor", "varistor") else []
        return a, [[(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)], *across.get(kind, slanted)]
    if KINDS[kind].control:               # un rombo
        lines = [[(-RADIUS, 0), (0, -RADIUS), (RADIUS, 0), (0, RADIUS), (-RADIUS, 0)]]
    else:
        lines = [circle((0, 0))]
    if KINDS[kind].source == "current":
        lines += [[(-0.26, 0), (0.26, 0)], [(0.08, 0.16), (0.26, 0), (0.08, -0.16)]]
    elif kind == "ac voltage source":
        lines += [[(0.24 * t / 8, 0.15 * math.sin(math.pi * t / 8)) for t in range(-8, 9)]]
    return RADIUS, lines


def _lines(symbol_parts: list[Part]) -> list[list[Point]]:
    """Las líneas de un símbolo de circuit_shapes.py, sin girar."""
    lines = []
    for part in symbol_parts:
        if part.what in ("line", "thick"):
            lines.append(part.points)
        elif part.what == "arrow":
            lines += _arrow(part.points)
        elif part.what == "circle":
            lines.append(circle(part.points[0]))
        elif part.what in ("R", "L"):
            lines += strokes(Branch({"R": "resistor", "L": "inductor"}[part.what], *part.points))
    return lines


def strokes(element: Branch | Device) -> list[list[Point]]:
    """Todas las líneas de un elemento: sus dos patillas y el símbolo."""
    if isinstance(element, Device):
        lines = _lines(parts(element, state_of(element))) or SHAPES[element.kind]
        return [[local(element, point) for point in line] for line in lines]
    element = upright(element)
    half, lines = symbol(element)
    if not half:
        return [[element.start, element.end]]
    left, right = place(element, [(-half, 0), (half, 0)])
    return [[element.start, left], [right, element.end], *(place(element, line) for line in lines)]


def draw(circuit: Circuit, view: View, tones: dict, picked: set[int] = frozenset(), cursor: Point | None = None,
         wrong: tuple[Point, Point] | None = None, box: tuple[Point, Point] | None = None,
         look: str = "active", marks: list[Point] = ()):
    """Los caracteres y colores del dibujo. Los elementos elegidos van del color `look`.

    `wrong` es un trazo que no vale, en el color de los errores; `box`, el recuadro de selección, y
    `marks`, los terminales que se resaltan.
    """
    lines = []
    for k, element in enumerate(circuit.elements):
        rank = PICKED if k in picked else WIRE if element.kind == "wire" else ELEMENT
        tone = tones[look if k in picked else "data"]
        lines += [([(*view.dot(p), 0) for p in line], tone, False, rank) for line in strokes(element)]
    if box:
        (x1, y1), (x2, y2) = box
        corners = [(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)]
        lines.append(([(*view.dot(p), 0) for p in corners], tones["active"], False, WIRE))
    if wrong:
        lines.append(([(*view.dot(p), 0) for p in wrong], tones["error"], False, PICKED))
    cells = ship_render.paint(ship_render.sheet(view.columns, view.rows), lines=lines, solid=False)
    _grid(cells, view, tones["faint"])
    for k, element in enumerate(circuit.elements):
        write = _device_texts if isinstance(element, Device) else _texts
        write(cells, view, element, tones[look if k in picked else "data"])
    for point in dots(circuit):
        _write(cells, view, point, "●", tones["data"])
    for k, element in enumerate(circuit.elements):
        if element.kind in ("node", "terminal"):
            _write(cells, view, element.at, "●" if element.kind == "node" else "○", tones[look if k in picked else "data"])
    for point in marks:
        _write(cells, view, point, MARK, tones["active"])
    if cursor:
        _write(cells, view, cursor, "╋", tones["active"])
    return cells


def _grid(cells, view: View, tone: int) -> None:
    """Un punto cada 0.5 cm (o cada más, si queda muy junto) donde no haya nada dibujado."""
    step = max(GRID, 4 / view.scale)
    left, top = view.point(0, 0)
    right, bottom = view.point(view.columns - 1, view.rows - 1)
    for i in range(math.ceil(left / step), math.floor(right / step) + 1):
        for j in range(math.ceil(bottom / step), math.floor(top / step) + 1):
            column, row = view.cell((i * step, j * step))
            if 0 <= column < view.columns and 0 <= row < view.rows and cells.chars[row, column] == ord(" "):
                cells.chars[row, column], cells.front[row, column] = ord("·"), tone


def _write(cells, view: View, point: Point, text: str, tone: int, align: float = 0) -> None:
    """Escribe un texto en un punto: align 0 lo empieza ahí, 0.5 lo centra y 1 lo acaba."""
    column, row = view.cell(point)
    ship_render.write(cells, text, column - round(align * (len(text) - 1)), row, tone)


def _beside(cells, view: View, element: Branch, along: float, away: float, text: str, tone: int) -> None:
    """Un texto al lado de un elemento, sin pisarlo: `away` positivo es la izquierda de su sentido."""
    (at,), (x, y) = place(element, [(along, away)]), place(element, [(along, 0)])[0]
    side = (at[0] - x) / abs(away)
    _write(cells, view, at, text, tone, 0.5 if abs(side) < 0.5 else 0 if side > 0 else 1)


def _label(element: Branch | Device, detail: bool) -> str:
    """'R₁ = 10 Ω', o la parte que toque escribir."""
    shown = element.label if isinstance(element, Branch) else "both"
    text = [pretty_name(element.name)] if element.name and shown != "value" else []
    value = element.value.replace("[", "").replace("]", "")
    if KINDS[element.kind].control and element.control:
        value = f"{value}·{pretty_name(element.control)}" if value else pretty_name(element.control)
    if element.kind == "potentiometer" and element.position != 50:
        value += (", " if value else "") + f"{element.position:g} %"
    if value and shown != "name" and detail:
        text.append(("β = " if KINDS[element.kind].symbol else "") + value)
    return (", " if KINDS[element.kind].symbol or element.kind == "transformer" else " = ").join(text)


def _named(element: Branch, what: str) -> str:
    """La tensión o la corriente, con su dato si lo lleva: 'U_R = 12 V'"""
    value = getattr(element, f"{what}_value").replace("[", "").replace("]", "")
    return datum_text(pretty_name(getattr(element, what)), value)


def _device_texts(cells, view: View, element: Device, tone: int) -> None:
    """El nombre de un símbolo, en el mismo lado que en circuitikz y sin pisarlo."""
    text = _label(element, view.scale >= DETAIL)
    if text:
        angle, away = KINDS[element.kind].label_at
        if KINDS[element.kind].net == "supply":       # más allá de la punta de la flecha
            away += 0.25
        elif len(KINDS[element.kind].terminals) == 4:     # alejado, un renglón más allá de los hilos
            away += max(2 / view.scale - 0.25, 0)
        _outside(cells, view, element, turn((max(away, 0.35), 0), angle), text, tone)
    for part in parts(element, state_of(element)):
        if part.what in CHARS or part.what == "text":
            _write(cells, view, local(element, part.points[0]), part.text or CHARS[part.what], tone)
    if view.scale >= DETAIL:              # la inductancia de cada bobina acoplada
        for value, x in ((element.primary, -0.85), (element.secondary, 0.85)):
            if value:
                _outside(cells, view, element, (x, 0), value.replace("[", "").replace("]", ""), tone)


def _outside(cells, view: View, element: Device, at: Point, text: str, tone: int) -> None:
    """Un texto junto a un símbolo, que se aleja de él."""
    point = local(element, at)
    side = (point[0] - element.at[0]) / math.dist(point, element.at)
    _write(cells, view, point, text, tone, 0.5 if abs(side) < 0.5 else 0 if side > 0 else 1)


def _texts(cells, view: View, element: Branch, tone: int) -> None:
    """El nombre y el valor a un lado; la tensión y la corriente, al otro, como en circuitikz."""
    out = 1 if upright(element) is element else -1       # hacia qué lado del dibujo queda su `end`
    element = upright(element)
    half, _ = symbol(element)
    source = KINDS[element.kind].source
    detail = view.scale >= DETAIL
    side = -1 if element.label_reversed else 1
    height = HEIGHT.get(element.kind, BOX[1])
    gap, other = side * (height + 0.3), -side * (height + 0.3)
    if element.kind in CONTACTS:          # la lámina ocupa un lado, y el otro está libre
        gap, other = (0.7, -0.4) if side > 0 else (-0.4, 0.7)
        for part in parts(element, state_of(element)):
            if part.what in CHARS:
                _write(cells, view, place(element, part.points)[0], CHARS[part.what], tone)
    if KINDS[element.kind].letter:
        _write(cells, view, place(element, [(0, 0)])[0], KINDS[element.kind].letter, tone)
    text = _label(element, detail)
    if text:
        _beside(cells, view, element, 0, gap, text, tone)
    if element.kind == "polarized capacitor" and detail:
        _write(cells, view, place(element, [(-0.32, 0.2)])[0], "+", tone)
    if element.kind in SIGNED:
        _write(cells, view, place(element, [(0.22, 0)])[0], "+", tone)
        if detail:
            _write(cells, view, place(element, [(-0.22, 0)])[0], "−", tone)
    if not detail:
        return
    if element.kind == "ac current source":
        _write(cells, view, place(element, [(0, 0.24)])[0], "~", tone)
    if element.voltage or element.kind in MARKED:
        plus = 1 if bool(source) != element.voltage_reversed else -1      # el + está en `start`, salvo en las fuentes
        if element.kind not in SIGNED:
            _beside(cells, view, element, plus * (half + 0.1), -0.3 * side, "+", tone)
            _beside(cells, view, element, -plus * (half + 0.1), -0.3 * side, "−", tone)
        if element.voltage:
            _beside(cells, view, element, 0, other, _named(element, "voltage"), tone)
    if element.current:
        way = -1 if element.current_reversed else 1
        dx, dy = (way * (b - a) for a, b in zip(element.start, element.end))
        arrow = ("▶" if dx > 0 else "◀") if abs(dx) >= abs(dy) else "▲" if dy > 0 else "▼"
        reach = math.dist(element.start, element.end) / 2
        along = out * (half + reach) / 2 if half else 0
        _write(cells, view, place(element, [(along, 0)])[0], arrow, tone)
        _beside(cells, view, element, along, -0.5 * side if half else 0.5, _named(element, "current"), tone)
