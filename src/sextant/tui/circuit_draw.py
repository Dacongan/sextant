"""Dibujo de un circuito en la terminal: símbolos en braille sobre una cuadrícula.

Las medidas son las que tienen los símbolos en circuitikz, en cm: así, lo que cabe en la
pantalla cabe en el papel. draw() da los caracteres y los colores de cada celda; View dice
qué trozo del plano se ve.
"""

import math
from typing import NamedTuple

from sextant.circuit_edit import GRID
from sextant.circuits import KINDS, Branch, Circuit, Device, Point, dots, turn
from sextant.format import pretty_name
from sextant.tui import ship_render

SCALES = (2, 4, 8, 12, 16)   # columnas por cm (y la mitad de filas): la cuadrícula cae en celdas enteras
DETAIL = 8                   # con menos, no caben los signos ni los textos secundarios
BOX = (0.56, 0.21)           # media resistencia: largo y ancho
RADIUS = 0.42                # de una fuente
HEIGHT = {"capacitor": 0.3, "inductor": 0.2}     # medio ancho de los demás; el de BOX, si no está aquí
MARK = "◉"                   # un terminal que conecta, o del que se puede tirar
# Los símbolos de un punto, sin girar. El nudo y el terminal son un carácter.
SHAPES = {
    "node": [], "terminal": [],
    "ground": [[(0, 0), (0, -0.28)], [(-0.3, -0.28), (0.3, -0.28)], [(-0.18, -0.41), (0.18, -0.41)],
               [(-0.06, -0.54), (0.06, -0.54)]],
    "npn": [[(-1, 0), (-0.36, 0)], [(-0.36, -0.36), (-0.36, 0.36)], [(-0.36, 0.16), (0, 0.5), (0, 1)],
            [(-0.36, -0.16), (0, -0.5), (0, -1)], [(-0.21, -0.45), (0, -0.5), (-0.05, -0.3)]],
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


def symbol(kind: str) -> tuple[float, list[list[Point]]]:
    """Media longitud del símbolo y sus líneas, centradas en el origen y de `start` a `end`."""
    if kind == "wire":
        return 0, []
    if kind == "capacitor":
        a, b = 0.1, HEIGHT[kind]
        return a, [[(-a, -b), (-a, b)], [(a, -b), (a, b)]]
    if kind == "inductor":                # cuatro arcos
        a, b = 0.48, HEIGHT[kind]
        return a, [[(a * (t / 16 - 1), b * abs(math.sin(math.pi * t / 8))) for t in range(33)]]
    if not KINDS[kind].source:
        a, b = BOX
        return a, [[(-a, -b), (a, -b), (a, b), (-a, b), (-a, -b)]]
    lines = [[(RADIUS * math.cos(t * math.pi / 16), RADIUS * math.sin(t * math.pi / 16)) for t in range(33)]]
    if KINDS[kind].source == "current":
        lines += [[(-0.26, 0), (0.26, 0)], [(0.08, 0.16), (0.26, 0), (0.08, -0.16)]]
    elif kind == "ac voltage source":
        lines += [[(0.24 * t / 8, 0.15 * math.sin(math.pi * t / 8)) for t in range(-8, 9)]]
    return RADIUS, lines


def place(element: Branch, points: list[Point]) -> list[Point]:
    """Lleva unos puntos, dados respecto al centro del elemento y en su dirección, al plano."""
    (x1, y1), (x2, y2) = element.start, element.end
    length = math.dist(element.start, element.end) or 1
    cos, sin = (x2 - x1) / length, (y2 - y1) / length
    return [((x1 + x2) / 2 + x * cos - y * sin, (y1 + y2) / 2 + x * sin + y * cos) for x, y in points]


def strokes(element: Branch | Device) -> list[list[Point]]:
    """Todas las líneas de un elemento: sus dos patillas y el símbolo."""
    if isinstance(element, Device):
        return [[_around(element, point) for point in line] for line in SHAPES[element.kind]]
    half, lines = symbol(element.kind)
    if not half:
        return [[element.start, element.end]]
    left, right = place(element, [(-half, 0), (half, 0)])
    return [[element.start, left], [right, element.end], *(place(element, line) for line in lines)]


def _around(element: Device, point: Point) -> Point:
    """Un punto de un símbolo, dado respecto a su sitio y sin girar, en el plano."""
    x, y = turn((-point[0] if element.mirrored else point[0], point[1]), element.angle)
    return element.at[0] + x, element.at[1] + y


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
    if element.value and shown != "name" and detail:
        symbol = "β = " if element.kind == "npn" else ""
        text += [symbol + element.value.replace("[", "").replace("]", "")]
    return (", " if element.kind == "npn" else " = ").join(text)


def _device_texts(cells, view: View, element: Device, tone: int) -> None:
    """El nombre de un símbolo, en el mismo lado que en circuitikz y sin pisarlo."""
    text = _label(element, view.scale >= DETAIL)
    if text:
        angle, away = KINDS[element.kind].label_at
        point = _around(element, turn((max(away, 0.35), 0), angle))
        side = (point[0] - element.at[0]) / math.dist(point, element.at)
        _write(cells, view, point, text, tone, 0.5 if abs(side) < 0.5 else 0 if side > 0 else 1)


def _texts(cells, view: View, element: Branch, tone: int) -> None:
    """El nombre y el valor a un lado; la tensión y la corriente, al otro, como en circuitikz."""
    half, _ = symbol(element.kind)
    source = KINDS[element.kind].source
    detail = view.scale >= DETAIL
    side = -1 if element.label_reversed else 1
    gap = side * ((RADIUS if source else HEIGHT.get(element.kind, BOX[1])) + 0.3)
    text = _label(element, detail)
    if text:
        _beside(cells, view, element, 0, gap, text, tone)
    if element.kind == "voltage source":
        _write(cells, view, place(element, [(0.22, 0)])[0], "+", tone)
        if detail:
            _write(cells, view, place(element, [(-0.22, 0)])[0], "−", tone)
    if not detail:
        return
    if element.kind == "ac current source":
        _write(cells, view, place(element, [(0, 0.24)])[0], "~", tone)
    if element.voltage or element.kind == "ac voltage source":
        plus = 1 if source else -1        # el + está en `start`, salvo en las fuentes
        if element.kind != "voltage source":
            _beside(cells, view, element, plus * (half + 0.1), -0.3 * side, "+", tone)
            _beside(cells, view, element, -plus * (half + 0.1), -0.3 * side, "−", tone)
        if element.voltage:
            _beside(cells, view, element, 0, -gap, pretty_name(element.voltage), tone)
    if element.current:
        dx, dy = element.end[0] - element.start[0], element.end[1] - element.start[1]
        arrow = ("▶" if dx > 0 else "◀") if abs(dx) >= abs(dy) else "▲" if dy > 0 else "▼"
        reach = math.dist(element.start, element.end) / 2
        along = (half + reach) / 2 if half else 0
        _write(cells, view, place(element, [(along, 0)])[0], arrow, tone)
        _beside(cells, view, element, along, -0.5 * side if half else 0.5, pretty_name(element.current), tone)
