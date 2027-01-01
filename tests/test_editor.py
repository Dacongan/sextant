"""Tests de lo común de los editores, con uno de juguete que no sabe nada de circuitos: barras y puntos.

Lo que hace el editor de circuitos está en test_circuit_view.py y test_circuit_mouse.py.
"""

import asyncio
import math
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

import pytest
from textual.widgets import Input, Static

from sextant import recovery
from sextant.drawing import (
    drawing_text, element_line, is_point, parse_drawing, read_drawing, snap, with_extension,
)
from sextant.tui.editor_draw import ELEMENT, LINE, PICKED, SCALES, fits, limits, sheet, write_marks
from sextant.tui.editor_palette import EditorPalette, has_words
from sextant.tui.editor_properties import EditorProperties, read_angle
from sextant.tui.editor_view import (
    DELETE_KEYS, FILE_KEYS, GROUP_KEYS, MOVE_KEYS, VIEW_KEYS, EditorCanvas, EditorScreen,
)
from sextant.tui.theme import ThemedApp

DAMAGED = "no es un dibujo"


class Bar(NamedTuple):
    kind: str
    start: tuple[float, float]
    end: tuple[float, float]
    name: str = ""


class Spot(NamedTuple):
    kind: str
    at: tuple[float, float]
    name: str = ""


class Sketch(NamedTuple):
    elements: list


def ends(element) -> list:
    return [element.start, element.end] if isinstance(element, Bar) else [element.at]


def nearest(sketch, point, reach, first=None):
    away = {k: min(math.dist(p, point) for p in [*ends(e), *([tuple(sum(c) / 2 for c in zip(*ends(e)))])])
            for k, e in enumerate(sketch.elements)}
    return min((k for k in away if away[k] <= reach), key=away.get, default=None)


def moved(element, dx, dy):
    return element._replace(**{name: (point[0] + dx, point[1] + dy) for name, point in element._asdict().items()
                               if name in ("start", "end", "at")})


GEOMETRY = SimpleNamespace(
    ends=ends, find=nearest, hook=lambda sketch, point, skip=(): snap(point),
    step=lambda sketch, point, dx, dy, skip=(): (point[0] + dx / 2, point[1] + dy / 2),
    terminal_at=lambda sketch, point, reach: next(
        (p for e in sketch.elements for p in ends(e) if math.dist(p, point) <= reach), None),
    in_box=lambda sketch, a, b: {k for k, e in enumerate(sketch.elements) if all(
        min(a[n], b[n]) <= p[n] <= max(a[n], b[n]) for p in ends(e) for n in (0, 1))},
    centre=lambda sketch, picked: ends(sketch.elements[min(picked)])[0],
    delete=lambda sketch, *picked: Sketch([e for k, e in enumerate(sketch.elements) if k not in picked]))


class Canvas(EditorCanvas):
    BINDINGS = [*FILE_KEYS, *MOVE_KEYS, *DELETE_KEYS, *GROUP_KEYS, *VIEW_KEYS]


class Palette(EditorPalette):
    def __init__(self) -> None:
        super().__init__({"Todo": {"bar": ("──", "Barra", ""), "spot": ("●", "Punto", "")}},
                         lambda text, kind, label: has_words(text, f"{kind} {label}"))


class Properties(EditorProperties):
    def compose(self):
        yield from self.text_rows({"name": "Nombre", "size": "Tamaño"})

    def rows(self, element, count):
        return ["name"] if element else []

    def title(self, element):
        return element.kind

    def boxes(self, element):
        return {"name": (element.name, "A")}

    def read(self, element, texts):
        if "$" in texts["name"]:
            raise ValueError("Ese nombre no vale")
        return element._replace(name=texts["name"]), None


class SketchScreen(EditorScreen):
    TOOL, PREFIX, NAME, FILE = "sketch", "sketch", "Dibujo", "dibujo.sk"
    UNNAMED, NOTHING, EXPORT, HINT = "sin guardar", "está vacío", "Guardar en LaTeX", "Pon algo"
    EMPTY, LINES = Sketch([]), ("bar",)
    CANVAS, PALETTE, PROPERTIES, geometry = Canvas, Palette, Properties, GEOMETRY

    def file_for(self, path):
        return with_extension(path, ".sk")

    def file_text(self):
        samples = {Bar: Bar("", (), ()), Spot: Spot("", ())}
        return drawing_text({"sketch": 1}, [element_line(e, samples[type(e)], ("kind",)) for e in self.drawing.elements])

    def parse(self, text):
        return Sketch([(Bar if "end" in e else Spot)(**{k: tuple(v) if isinstance(v, list) else v for k, v in e.items()})
                       for e in parse_drawing(text, "sketch", 1, DAMAGED)["elements"]])

    def read(self, path):
        return self.parse(read_drawing(path, DAMAGED))

    def new_lock(self):
        return recovery.new_lock()

    def check(self, drawing):
        pass

    def describe(self, element):
        return element.name or element.kind

    def by_centre(self, kind):
        return True

    def attempt(self):
        elements, chosen = list(self.drawing.elements), self.chosen()
        if self.tool == "bar":
            return (self.drawing, set()) if self.start in (None, self.cursor) else (
                Sketch([*elements, Bar("bar", self.start, self.cursor)]), {len(elements)})
        if self.tool:
            return Sketch([*elements, Spot("spot", self.cursor)]), {len(elements)}
        away = self.cursor[0] - self.grabbed[0], self.cursor[1] - self.grabbed[1]
        if self.job == "move":
            return Sketch([moved(e, *away) if k in chosen else e for k, e in enumerate(elements)]), chosen
        if self.job == "copy":
            return Sketch([*elements, *(moved(elements[k], *away) for k in chosen)]), {len(elements)}
        if self.job == "stretch":
            elements[self.picked] = elements[self.picked]._replace(**{self.which: self.cursor})
        return Sketch(elements), chosen

    def review(self, drawing, chosen):
        places = [e.at for e in drawing.elements if isinstance(e, Spot)]
        if len(set(places)) < len(places):
            raise ValueError("Ahí ya hay un punto")

    def change(self, new, angle):
        elements = list(self.drawing.elements)
        elements[self.picked] = new
        self.commit(Sketch(elements), {self.picked})
        self.show()

    def framed(self, columns, rows):
        centre, low, high = limits([p for e in self.drawing.elements for p in ends(e)])
        return *centre, max((s for s in SCALES if fits(low, high, s, columns, rows)), default=SCALES[0])

    def picture(self, drawing, chosen, tones, wrong, look):
        strokes = [(ends(e), tones[look if k in chosen else "data"], PICKED if k in chosen else ELEMENT)
                   for k, e in enumerate(drawing.elements) if isinstance(e, Bar)]
        cells = sheet(self.view(), strokes, tones, wrong, self.box)
        write_marks(cells, self.view(), [e.at for e in drawing.elements if isinstance(e, Spot)],
                    self.cursor if self.keyboard else None, tones["data"])
        return cells

    def tool_status(self, where):
        return f"{self.tool} en {where}"

    def tool_keys(self):
        return []

    def chosen_keys(self, chosen):
        return [("m", "Mover", "screen.grab('move')")]

    def latex(self, document):
        return f"% {len(self.drawing.elements)}\n"

    def open_pdf(self, code):
        return Path("dibujo.pdf")

    def copy_text(self, text):
        self.copied = text
        return True


def run(steps) -> None:
    """Abre el editor de juguete y ejecuta steps(screen, pilot)."""
    async def test():
        app = ThemedApp()
        async with app.run_test(size=(110, 36)) as pilot:
            screen = SketchScreen()
            await app.push_screen(screen)
            await pilot.pause()
            try:
                await steps(screen, pilot)
            finally:
                screen.drop_copy()
    asyncio.run(test())


def at(screen, point) -> dict:
    return {"widget": Canvas, "offset": screen.view().cell(point)}


def said(screen, name="message") -> str:
    return str(screen.query_one(f"#sketch-{name}", Static).render())


def test_the_common_part_knows_nothing_of_circuits():
    """Ni siquiera los importa: si no, no valdría para otro editor."""
    code = ("import sys, sextant.drawing, sextant.tui.editor_view; "
            "print([name for name in sys.modules if name.startswith('sextant') and 'circuit' in name])")
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "[]"


def test_put_pull_move_and_undo():
    async def steps(screen, pilot):
        assert said(screen) == "Pon algo"
        await pilot.click("#put-spot")
        await pilot.click(**at(screen, (1, 1)))
        assert screen.drawing.elements == [Spot("spot", (1, 1))] and screen.tool == "spot"
        await pilot.click(**at(screen, (1, 1)))
        assert said(screen) == "Ahí ya hay un punto" and len(screen.drawing.elements) == 1
        await pilot.press("escape")
        await pilot.mouse_down(**at(screen, (1, 1)))          # de un terminal sale una línea
        await pilot.hover(**at(screen, (4, 1)))
        await pilot.mouse_up(**at(screen, (4, 1)))
        assert screen.drawing.elements[1:] == [Bar("bar", (1, 1), (4, 1))] and screen.tool is None
        await pilot.mouse_down(**at(screen, (2.5, 1)))        # y de la mitad, se mueve
        await pilot.hover(**at(screen, (2.5, 3)))
        await pilot.mouse_up(**at(screen, (2.5, 3)))
        assert screen.drawing.elements[1] == Bar("bar", (1, 3), (4, 3)) and screen.picked == 1
        await pilot.press("ctrl+z")
        assert screen.drawing.elements[1] == Bar("bar", (1, 1), (4, 1))
        await pilot.press("ctrl+z", "ctrl+z", "ctrl+z")
        assert screen.drawing == Sketch([]) and said(screen) == "No hay nada que deshacer"
        await pilot.press("ctrl+y")
        assert len(screen.drawing.elements) == 1
    run(steps)


def test_group_duplicate_stretch_and_delete():
    async def steps(screen, pilot):
        screen.commit(Sketch([Spot("spot", (0, 0)), Bar("bar", (2, 0), (4, 0))]), set())
        screen.action_fit()
        await pilot.press("ctrl+a")
        assert screen.marked == {0, 1}
        await pilot.press("escape", "tab", "tab", "e", "right", "enter")
        assert screen.drawing.elements[1] == Bar("bar", (2, 0), (4.5, 0))
        await pilot.press("shift+tab", "e")
        assert said(screen) == "Ese símbolo no tiene longitud"
        screen.action_duplicate()
        await pilot.press("enter")
        assert "encima del original" in said(screen)
        await pilot.press("up", "enter", "backspace")
        assert len(screen.drawing.elements) == 2 and len(screen.past) == 4
    run(steps)


def test_properties():
    async def steps(screen, pilot):
        screen.commit(Sketch([Spot("spot", (0, 0))]), {0})
        screen.show()
        await pilot.press("enter", "B", "$", "enter")
        assert said(screen) == "Ese nombre no vale" and screen.drawing.elements[0].name == ""
        await pilot.press("backspace", "enter")
        assert screen.drawing.elements[0].name == "B" and isinstance(screen.focused, Canvas)
        assert not screen.query_one("#row-name").has_class("off") and screen.query_one("#row-size").has_class("off")
    run(steps)


def test_search_the_palette():
    async def steps(screen, pilot):
        await pilot.press("slash", *"punt", "enter")
        assert screen.tool == "spot" and isinstance(screen.focused, Canvas)
    run(steps)


def test_save_open_recover_and_export(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    sketch = Sketch([Spot("spot", (0, 0), "A"), Bar("bar", (0, 0), (2.5, 1))])

    async def steps(screen, pilot):
        screen.commit(sketch, set())
        [copy] = recovery.folder().glob("*.json")             # la copia, mientras no se guarde
        await pilot.press("ctrl+s", "enter")
        assert not copy.exists() and not screen.changed and screen.path == Path("dibujo.sk")
        assert screen.read(Path("dibujo.sk")) == sketch
        screen.commit(Sketch([]), set())
        screen.saved = screen.drawing
        await pilot.press("ctrl+o", "enter")
        assert screen.drawing == sketch and "Abierto: 2 elementos" in said(screen)
        Path("roto.sk").write_text("{\n{", encoding="utf-8")
        screen.open("roto")
        assert "roto.sk: no es un dibujo (línea 2)" in said(screen) and screen.drawing == sketch
        await pilot.press("ctrl+l")
        assert screen.copied == "% 2\n"
        await pilot.press("ctrl+e", "enter", "enter")
        assert Path("dibujo.tex").read_text(encoding="utf-8") == "% 2\n"
        lock = recovery.new_lock()
        recovery.write_copy(lock, Path("dibujo.sk"), screen.file_text(), "")
        screen.commit(Sketch([]), set())
        screen.recover(lock, recovery.read_copy(lock))
        assert screen.drawing == sketch and screen.changed and "Recuperado" in said(screen)
    run(steps)


@pytest.mark.parametrize("text, why", [
    ('{"sketch": 1}', DAMAGED), ('{"elements": []}', DAMAGED), ("[]", DAMAGED), ("{", f"{DAMAGED} (línea 1)"),
    ('{"sketch": true, "elements": []}', DAMAGED), ('{"sketch": 9, "elements": []}', "es del formato 9")])
def test_files_that_do_not_open(text, why):
    with pytest.raises(ValueError) as error:
        parse_drawing(text, "sketch", 1, DAMAGED)
    assert str(error.value).startswith(why)


def test_small_pieces():
    assert snap((1.2, 0.4)) == (1, 0.5) and read_angle("22,5°") == 22.5
    assert is_point([1, 2.5]) and not is_point([1, math.inf]) and not is_point([True, 0]) and not is_point([1e5, 0])
    assert with_extension("a", ".sk") == with_extension("a.sk", ".sk") == Path("a.sk")
    assert LINE < ELEMENT < PICKED
