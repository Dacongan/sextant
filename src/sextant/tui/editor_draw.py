"""Dibujar en la terminal lo que se edita: qué trozo del plano se ve, la cuadrícula, los trazos y los textos.

Las medidas van en cm, como en el papel. View pasa del plano a las celdas de la pantalla. Cada editor
dice qué líneas tiene cada elemento y dónde van sus textos: el de circuitos, en circuit_draw.py.
"""

import math
from typing import NamedTuple

from sextant.drawing import GRID, Point, snap, turn
from sextant.tui import ship_render

SCALES = (2, 4, 8, 12, 16)   # columnas por cm (y la mitad de filas): la cuadrícula cae en celdas enteras
DETAIL = 8                   # con menos, no caben los signos ni los textos secundarios
MARK = "◉"                   # un terminal que conecta, o del que se puede tirar
LINE, ELEMENT, PICKED = 1, 2, 3   # qué se ve si dos líneas comparten celda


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


def limits(points: list[Point]) -> tuple[Point, Point, Point]:
    """El centro de unos puntos, en la cuadrícula, y las esquinas de abajo a la izquierda y de arriba a la derecha."""
    low, high = ([pick(p[k] for p in points) for k in (0, 1)] for pick in (min, max))
    return snap(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2)), low, high


def fits(low: Point, high: Point, scale: int, columns: int, rows: int) -> bool:
    """True si a esa escala caben las dos esquinas, con sitio alrededor para los textos."""
    return (high[0] - low[0] + 3) * scale <= columns and (high[1] - low[1] + 2) * scale / 2 <= rows


def sheet(view: View, strokes: list[tuple[list[Point], int, int]], tones: dict,
          wrong: tuple[Point, Point] | None = None, box: tuple[Point, Point] | None = None):
    """Las celdas con los trazos, (puntos, color, LINE, ELEMENT o PICKED), y la cuadrícula.

    `wrong` es un trazo que no vale, en el color de los errores, y `box`, el recuadro de selección.
    """
    if box:
        (x1, y1), (x2, y2) = box
        strokes = [*strokes, ([(x1, y1), (x2, y1), (x2, y2), (x1, y2), (x1, y1)], tones["active"], LINE)]
    if wrong:
        strokes = [*strokes, (wrong, tones["error"], PICKED)]
    lines = [([(*view.dot(p), 0) for p in points], tone, False, rank) for points, tone, rank in strokes]
    cells = ship_render.paint(ship_render.sheet(view.columns, view.rows), lines=lines, solid=False)
    _grid(cells, view, tones["faint"])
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


def write(cells, view: View, point: Point, text: str, tone: int, align: float = 0) -> None:
    """Escribe un texto en un punto: align 0 lo empieza ahí, 0.5 lo centra y 1 lo acaba."""
    column, row = view.cell(point)
    ship_render.write(cells, text, column - round(align * (len(text) - 1)), row, tone)


def write_marks(cells, view: View, marks: list[Point], cursor: Point | None, tone: int) -> None:
    """Lo último, para que se vea encima de todo: los terminales que se resaltan y el cursor."""
    for point in marks:
        write(cells, view, point, MARK, tone)
    if cursor:
        write(cells, view, cursor, "╋", tone)


def arrow(points: list[Point], size: float = 0.17) -> list[list[Point]]:
    """Las líneas de un trazo acabado en flecha."""
    (x1, y1), (x2, y2) = points[-2:]
    way = math.degrees(math.atan2(y1 - y2, x1 - x2))
    left, right = (turn((size, 0), way + side) for side in (30, -30))
    return [points, [(x2 + left[0], y2 + left[1]), (x2, y2), (x2 + right[0], y2 + right[1])]]
