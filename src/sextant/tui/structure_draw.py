"""Dibujo de una estructura en la terminal. Los trazos salen de structure_shapes.py; aquí van sus colores."""

from sextant.drawing import Point
from sextant.structure_edit import ends
from sextant.structure_shapes import Shape, shapes
from sextant.structures import KINDS, Structure
from sextant.tui.editor_draw import ELEMENT, LINE, PICKED, SCALES, View, limits, sheet, write, write_marks

LOAD_TONE = 2                       # las cargas, en el tercer color de las gráficas
NOTES = ("dimension", "guide", "angle")
MARGIN = 1                          # cm libres al encajar: ya se cuenta todo lo que se dibuja


def fit(structure: Structure, columns: int, rows: int) -> tuple[float, float, int]:
    """El centro y la mayor escala con la que una estructura cabe entera, con sus textos."""
    drawn = shapes(structure)
    points = [p for shape in drawn for line in shape.lines for p in line] + [p for e in structure.elements for p in ends(e)]
    points += [shape.at for shape in drawn if shape.text]
    centre, low, high = limits(points or [(0, 0)])
    wide, tall = high[0] - low[0] + MARGIN, high[1] - low[1] + MARGIN
    room = [s for s in SCALES if wide * s <= columns and tall * s / 2 <= rows
            and all(_reach(shape, centre[0], s) <= columns / 2 for shape in drawn)]
    return *centre, max(room, default=SCALES[0])


def _reach(shape: Shape, x: float, scale: int) -> float:
    """A cuántas columnas de `x` llega un texto."""
    size, away = len(shape.text), (shape.at[0] - x) * scale
    return max(shape.align * size - away, away + (1 - shape.align) * size) if size else 0


def _write_free(cells, view: View, shape: Shape, tone: int, taken: set[tuple[int, int]], moves: bool) -> None:
    """Escribe un texto o, si pisa a otro, en el renglón libre más cercano."""
    (x, y), size = shape.at, len(shape.text)
    for rows in (0, 1, -1, 2, -2, 3, -3) if moves else (0,):
        at = (x, y + 2 * rows / view.scale)
        column, row = view.cell(at)
        first = column - round(shape.align * (size - 1))
        spot = {(c, row) for c in range(first - 1, first + size + 1)}
        if not spot & taken:
            break
    else:
        at = shape.at
    taken |= spot
    write(cells, view, at, shape.text, tone, shape.align)


def draw(structure: Structure, view: View, tones: dict, picked: set[int] = frozenset(), cursor: Point | None = None,
         wrong: tuple[Point, Point] | None = None, box: tuple[Point, Point] | None = None,
         look: str = "active", marks: list[Point] = ()):
    """Los caracteres y colores del dibujo. Los elementos elegidos van del color `look`; lo demás, como en sheet()."""
    drawn, lines = shapes(structure), []

    def tone(k: int) -> int:
        kind = structure.elements[k].kind
        return tones[look if k in picked else "dim" if kind in NOTES else LOAD_TONE if KINDS[kind].role == "load" else "data"]

    for k, shape in enumerate(drawn):
        rank = PICKED if k in picked else LINE if structure.elements[k].kind in NOTES else ELEMENT
        lines += [(line, tone(k), rank) for line in shape.lines]
    cells = sheet(view, lines, tones, wrong, box)
    taken: set[tuple[int, int]] = set()
    # Primero lo que no se puede apartar: las rótulas y las letras.
    for k in sorted(range(len(drawn)), key=lambda k: {"hinge": 0, "node": 1}.get(structure.elements[k].kind, 2)):
        if drawn[k].text:
            _write_free(cells, view, drawn[k], tone(k), taken, structure.elements[k].kind != "hinge")
    write_marks(cells, view, marks, cursor, tones["active"])
    return cells
