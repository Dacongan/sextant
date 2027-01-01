"""Tests del editor de estructuras (tui/structure_view.py): ratón, teclado, datos, archivos y lo que se ve."""

import asyncio
from pathlib import Path

import pytest
from conftest import wait_until
from textual.widgets import Input, Select, Static

from sextant import recovery
from sextant.structure_file import read_structure, structure_text, write_structure
from sextant.structure_latex import STYLE_FILE, structure_latex
from sextant.structures import KINDS, Mark, Span, Structure, check
from sextant.tui import faults, structure_view
from sextant.tui.app import SextantApp
from sextant.tui.dialogs import Dialog
from sextant.tui.structure_palette import GROUPS
from sextant.tui.structure_properties import StructureProperties, fields_of, read_point
from sextant.tui.structure_view import StructureCanvas, StructureScreen

EXAMPLES = sorted((Path(__file__).parents[1] / "examples").glob("*.sxe"))
KEYS = {(1, 0): "right", (-1, 0): "left", (0, 1): "up", (0, -1): "down"}
BEAM = Structure([Span("bar", (0, 0), (6, 0)), Mark("pinned support", (0, 0)), Mark("roller support", (6, 0)),
                  Mark("force", (2, 0), -90, "P"), Span("distributed load", (3, 0), (6, 0), "q")])
# Lo que se dibuja dos veces, con el ratón y con el teclado: (elemento, tecla, desde, hasta).
FRAME = [("bar", "v", (0, 0), (0, 3)), ("bar", "v", (0, 3), (4, 3)), ("bar", "v", (4, 3), (4, 0)),
         ("fixed support", "3", (0, 0), None), ("roller support", "2", (4, 0), None), ("node", "n", (0, 3), None),
         ("distributed load", "q", (0, 3), (4, 3)), ("force", "P", (0, 1.5), None), ("moment", "M", (4, 3), None)]


@pytest.fixture(autouse=True)
def copied(monkeypatch) -> list[str]:
    """Lo que se copia, sin tocar el portapapeles del ordenador."""
    texts = []
    monkeypatch.setattr(structure_view, "to_clipboard", lambda app, text: texts.append(text) or True)
    return texts


def run(steps, structure=None, size=(120, 40), path=None) -> None:
    """Abre el editor, con una estructura si se da, y ejecuta steps(screen, pilot)."""
    async def test():
        app = SextantApp("structures", path)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, StructureScreen)
            if structure:
                screen.load(structure, None)
                screen.saved = structure
                screen.show()
                await pilot.pause()
            try:
                await steps(screen, pilot)
            finally:
                screen.drop_copy()
    asyncio.run(test())


def at(screen, point) -> dict:
    return {"widget": StructureCanvas, "offset": screen.view().cell(point)}


async def drag(pilot, screen, start, end) -> None:
    await pilot.mouse_down(**at(screen, start))
    await pilot.hover(**at(screen, end))
    await pilot.mouse_up(**at(screen, end))


async def go(pilot, screen, point) -> None:
    """Lleva el cursor a un punto con las flechas: se para en las barras, así que puede dar más pasos."""
    for axis in (0, 1):
        for _ in range(60):
            away = point[axis] - screen.cursor[axis]
            if abs(away) < 1e-6:
                break
            way = 1 if away > 0 else -1
            await pilot.press(KEYS[(way, 0) if axis == 0 else (0, way)])
    assert screen.cursor == point


def said(screen, name="message") -> str:
    return str(screen.query_one(f"#structure-{name}", Static).render())


# --- Dibujar ---

def test_the_same_frame_with_the_mouse_and_with_the_keyboard():
    drawn = []

    async def mouse(screen, pilot):
        for kind, _, start, end in FRAME:
            screen.action_tool(kind)
            if end:
                await drag(pilot, screen, start, end)
            else:
                await pilot.click(**at(screen, start))
        drawn.append(screen.drawing)

    async def keyboard(screen, pilot):
        for _, key, start, end in FRAME:
            await pilot.press(key)
            await go(pilot, screen, start)
            await pilot.press("enter")
            if end:
                await go(pilot, screen, end)
                await pilot.press("enter")
        drawn.append(screen.drawing)

    run(mouse)
    run(keyboard)
    assert structure_text(drawn[0]) == structure_text(drawn[1])
    check(drawn[0])
    assert [e.kind for e in drawn[0].elements] == [kind for kind, *_ in FRAME]
    assert drawn[0].elements[3] == Mark("fixed support", (0, 0)) and drawn[0].elements[5].text == "A"
    assert drawn[0].elements[7] == Mark("force", (0, 1.5), -90, "P")


def test_pull_a_bar_out_of_another_and_drag_the_joint():
    async def steps(screen, pilot):
        await drag(pilot, screen, (0, 0), (0, 0))             # sin nada en la mano no pone nada
        assert screen.drawing.elements == []
        await pilot.press("v")
        await drag(pilot, screen, (0, 0), (0, 3))
        await pilot.press("escape")
        await drag(pilot, screen, (0, 3), (3, 3))             # de un extremo sale otra barra
        assert screen.drawing.elements[1] == Span("bar", (0, 3), (3, 3)) and screen.tool is None
        await pilot.click(**at(screen, (1.5, 3)))
        assert screen.picked == 1
        await drag(pilot, screen, (0, 3), (0, 4))             # y de una elegida, se lleva el nudo
        assert [e[1:3] for e in screen.drawing.elements] == [((0, 0), (0, 4)), ((0, 4), (3, 3))]
        await pilot.press("ctrl+z")
        assert screen.drawing.elements[0].end == (0, 3)
    run(steps)


def test_loads_go_with_their_bar():
    async def steps(screen, pilot):
        await pilot.press("tab")                              # la barra
        assert screen.picked == 0
        await pilot.press("m", "up", "up", "enter")
        assert {p for e in screen.drawing.elements for p in ([e.at] if isinstance(e, Mark) else e[1:3])} == {
            (0, 1), (6, 1), (2, 1), (3, 1)}
        await pilot.press("backspace")
        assert screen.drawing.elements == [] and "También se ha borrado" in said(screen) and "1 más" in said(screen)
        await pilot.press("ctrl+z")
        assert len(screen.drawing.elements) == 5
    run(steps, BEAM)


def test_drag_a_support_by_its_drawing():
    async def steps(screen, pilot):
        await drag(pilot, screen, (0, -0.5), (1, -0.25))      # el cursor busca la barra
        assert screen.drawing.elements[1].at == (1, 0) and screen.drawing.elements[0] == BEAM.elements[0]
    run(steps, BEAM)


def test_a_load_looks_for_the_bar():
    async def steps(screen, pilot):
        await pilot.press("P")
        await pilot.click(**at(screen, (4, 0.25)))
        assert screen.drawing.elements[-1] == Mark("force", (4, 0), -90, "P_2")
        await pilot.click(**at(screen, (4, 3)))               # en el aire también se pone, y lo dice
        assert screen.drawing.elements[-1].at == (4, 3) and "no toca ninguna barra" in said(screen)
    run(steps, BEAM)


def test_what_cannot_be_is_not_placed():
    async def steps(screen, pilot):
        await pilot.press("v")
        await drag(pilot, screen, (1, 0), (3, 0))
        assert screen.drawing == BEAM and "está encima de otra" in said(screen)
        await pilot.press("escape", "1")
        await pilot.click(**at(screen, (0, 0)))
        assert screen.drawing == BEAM and "ya hay otro" in said(screen)
    run(steps, BEAM)


def test_turn_swap_flip_and_direction():
    async def steps(screen, pilot):
        await pilot.press("P", "g")
        await go(pilot, screen, (1, 0))
        await pilot.press("enter", "a")
        assert screen.query_one("#structure-file", Input).value == "0"       # -90 + 90
        screen.query_one("#structure-file", Input).value = "45"
        await pilot.press("enter", "right", "enter", "escape")
        assert [e.angle for e in screen.drawing.elements[-2:]] == [0, 45]
        screen.choose({3})
        await pilot.press("g")
        assert screen.drawing.elements[3].angle == 0
        await pilot.press("x", "o")
        assert screen.drawing.elements[3].angle == 180 and screen.drawing.elements[3].push
        await pilot.press("w")
        assert "no tiene dirección" in said(screen)
        screen.choose({4})
        await pilot.press("w", "o", "x")
        assert screen.drawing.elements[4].direction == "vertical" and screen.drawing.elements[4].flipped
        await pilot.press("escape", "ctrl+a", "y")
        check(screen.drawing)
        await pilot.press("g")
        assert screen.drawing.elements[0].start[0] == screen.drawing.elements[0].end[0]
        await pilot.press("escape", "n", "g")
        assert said(screen) == "Eso no se gira"
        await pilot.press("y")
        assert "Se refleja lo que ya está puesto" in said(screen)
    run(steps, BEAM)


def test_missing_dimensions():
    async def steps(screen, pilot):
        await pilot.press("L")
        assert said(screen) == "Cotas puestas: 3" and len(screen.drawing.elements) == 8 and len(screen.marked) == 3
        await pilot.press("escape", "L")
        assert said(screen) == "No falta ninguna cota"
        await pilot.press("ctrl+z")
        assert screen.drawing == BEAM
    run(steps, BEAM)

    async def empty(screen, pilot):
        await pilot.press("L")
        assert "No se han puesto las cotas" in said(screen)
    run(empty)


# --- Propiedades ---

def test_properties_of_the_drawing():
    async def steps(screen, pilot):
        panel = screen.query_one(StructureProperties)
        assert panel.border_title == "Dibujo" and panel.has_class("visible")
        await pilot.press("enter", *"1 cm = 2 m", "enter")
        assert screen.drawing.scale == "1 cm = 2 m" and isinstance(screen.focused, StructureCanvas)
        await pilot.press("enter", "x", "enter")
        assert "no se entiende" in said(screen) and screen.drawing.scale == "1 cm = 2 m"
        await pilot.press("escape")
        screen.action_toggle_legend()
        panel.query_one("#notation", Select).value = "xy"
        await pilot.pause()
        assert not screen.drawing.legend and screen.drawing.notation == "xy"
        await pilot.press("ctrl+z", "ctrl+z", "ctrl+z")
        assert screen.drawing == BEAM
    run(steps, BEAM)


def test_properties_of_an_element():
    async def steps(screen, pilot):
        async def write(index, name, value):
            screen.choose({index})
            screen.show()
            screen.edit(name)
            screen.query_one(f"#{name}", Input).value = value
            await pilot.press("enter")
            return screen.drawing.elements[index]

        assert (await write(3, "text", "F = 10 [kN]")).text == "F = 10 [kN]"
        assert (await write(3, "angle", "-45")).angle == -45
        assert (await write(3, "at", "1,5; 0")).at == (1.5, 0)
        assert (await write(4, "q1", "0")).q1 == 0
        assert (await write(0, "length", "9")).end == (9, 0) and screen.drawing.elements[2].at == (9, 0)
        assert (await write(0, "angle", "90")).end == (0, 9) and screen.drawing.elements[4].end == (0, 9)
        before = screen.drawing
        for index, name, value, why in ((4, "q1", "2", "de 0 a 1"), (3, "text", "10 kN", "corchetes"), (3, "at", "1", "un punto"),
                                        (0, "length", "-1", "mayor que 0"), (0, "length", "x", "no es un número")):
            await write(index, name, value)
            assert why in said(screen) and screen.drawing == before
            await pilot.press("escape")
        screen.choose({4})
        screen.show()
        await pilot.pause()
        screen.query_one("#load", Select).value = "projected"
        await pilot.pause()
        assert screen.drawing.elements[4].direction == "projected"
    run(steps, BEAM)


@pytest.mark.parametrize("kind", KINDS)
def test_every_element_has_its_place(kind):
    """Cada uno está en la paleta, se pone, se elige, enseña sus datos y no cambia al dejarlos."""
    assert any(kind in items for items in GROUPS.values())

    async def steps(screen, pilot):
        screen.pick_from_palette(kind)
        if KINDS[kind].shape is Span:
            await drag(pilot, screen, (1, -2) if kind in ("bar", "tie") or "arch" in kind else (1, 0),
                       (5, -2) if kind in ("bar", "tie") or "arch" in kind else (5, 0))
        else:
            await pilot.click(**at(screen, (4, 0)))
        assert len(screen.drawing.elements) == 6, said(screen)
        await pilot.press("escape")
        screen.choose({5})
        screen.show()
        before = screen.drawing
        assert set(screen.query_one(StructureProperties).filled) == set(fields_of(before.elements[5]))
        assert screen.leave_properties() and screen.drawing == before
        check(screen.drawing)
    run(steps, BEAM)


def test_points_are_read_as_they_are_written():
    assert read_point("(3, 1.5)") == read_point("3 1.5") == read_point("3; 1,5") == read_point("3,1.5") == (3, 1.5)


# --- Archivos ---

@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_examples_open_and_are_saved_as_they_were(path, tmp_path):
    copy = tmp_path / path.name
    write_structure(copy, read_structure(path))
    text_before = copy.read_text(encoding="utf-8")

    async def steps(screen, pilot):
        assert "Abierto" in said(screen) and not screen.changed
        await pilot.press("ctrl+s")
        assert copy.read_text(encoding="utf-8") == text_before
        for index, e in enumerate(screen.drawing.elements):   # se elige cada uno sin que cambie nada
            screen.choose({index})
            screen.show()
        assert not screen.changed
    run(steps, path=str(copy))


def test_recover_and_ask_before_leaving(tmp_path):
    lock = recovery.new_lock(structures=True)
    recovery.write_copy(lock, tmp_path / "viga.sxe", structure_text(BEAM), "")
    recovery.release(lock)
    assert not recovery.find_copies() and not recovery.find_copies(circuits=True)

    async def test():
        app = SextantApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, Dialog) and "5 elementos" in str(app.screen.query_one("#dialog-text", Static).render())
            await pilot.press("enter")
            screen = app.screen
            assert isinstance(screen, StructureScreen) and screen.drawing == BEAM and screen.changed
            await pilot.press("ctrl+q")
            assert isinstance(app.screen, Dialog)
            await pilot.click("#save")
            assert read_structure(tmp_path / "viga.sxe") == BEAM and not recovery.find_copies(structures=True)
    asyncio.run(test())


# --- Exportar ---

def test_copy_and_export(copied, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    async def steps(screen, pilot):
        async def asked(button: str) -> None:            # en un ordenador lento, la pregunta tarda en salir
            await wait_until(pilot, lambda: screen.app.screen.query(button))

        await pilot.press("ctrl+l")
        assert copied == [structure_latex(BEAM)]
        await pilot.press("ctrl+e")
        await asked("#loose")
        await pilot.press("enter")
        await asked("#fragment")
        await pilot.press("enter", "enter")
        assert Path("estructura.tex").read_text(encoding="utf-8") == structure_latex(BEAM) and not Path(STYLE_FILE).exists()
        for answer, style in ((None, "% el mío\n"), ("replace", None)):       # otro .sty: pregunta antes de cambiarlo
            Path(STYLE_FILE).write_text("% el mío\n", encoding="utf-8")
            await pilot.press("ctrl+e")
            await asked("#macros")
            await pilot.click("#macros")
            await asked("#document")
            await pilot.click("#document")
            screen.query_one("#structure-file", Input).value = f"con{answer}"
            await pilot.press("enter")
            await asked("#replace")
            assert isinstance(screen.app.screen, Dialog) and STYLE_FILE in str(
                screen.app.screen.query_one("#dialog-title", Static).render())
            await (pilot.click(f"#{answer}") if answer else pilot.press("escape"))
            await pilot.pause()
            if style:
                assert Path(STYLE_FILE).read_text(encoding="utf-8") == style and not Path(f"con{answer}.tex").exists()
                await pilot.press("escape")
        assert Path("conreplace.tex").read_text(encoding="utf-8") == structure_latex(BEAM, True, True)
        assert "el mío" not in Path(STYLE_FILE).read_text(encoding="utf-8")
    run(steps, BEAM)


def test_a_loose_support_is_not_exported(copied):
    async def steps(screen, pilot):
        assert "está suelto" in said(screen)
        await pilot.press("ctrl+l")
        assert not copied and "No se ha copiado" in said(screen)
        await pilot.press("p")
        assert "No hay vista previa" in said(screen)
    run(steps, BEAM._replace(elements=[*BEAM.elements, Mark("pinned support", (3, 3))]))


def test_preview(monkeypatch):
    opened = []
    monkeypatch.setattr(structure_view, "compile_pdf", lambda code, name: opened.append((code, name)) or Path("estructura.pdf"))
    monkeypatch.setattr(structure_view, "open_file", opened.append)

    async def steps(screen, pilot):
        await pilot.press("p")
        await screen.workers.wait_for_complete()
        await pilot.pause()
        assert opened == [(structure_latex(BEAM, True), "estructura"), Path("estructura.pdf")] and "✓" in said(screen)
    run(steps, BEAM)


# --- Lo que se ve ---

@pytest.mark.parametrize("size", [(80, 24), (120, 40), (160, 50)])
def test_it_fits(size):
    """Nada se sale ni se corta, y las teclas del pie caben en sus dos renglones."""
    async def steps(screen, pilot):
        for chosen in (set(), *({k} for k in range(5)), {0, 1}):
            screen.choose(chosen)
            screen.show()
            await pilot.pause()
            bar = screen.query_one("#structure-keys")
            assert len(bar.fitting()) <= 2, chosen
            assert len(said(screen, "status")) <= size[0] * 2
        assert screen.scale >= 4
    run(steps, BEAM, size)


def test_warn_when_a_dimension_disagrees_with_the_scale():
    async def steps(screen, pilot):
        assert "con la escala" in said(screen)
        await pilot.press("ctrl+l")
        assert "copiado" in said(screen)                      # avisa, pero se exporta
    run(steps, BEAM._replace(scale="1 cm = 2 m", elements=[*BEAM.elements, Span("dimension", (0, 0), (6, 0), "5 [m]")]))


# --- A la Hoja ---

def test_send_a_beam_to_the_sheet():
    beam = read_structure(EXAMPLES[-1].with_name("viga.sxe"))

    async def steps(screen, pilot):
        editor = screen.app.query_one("SheetTab").editor
        editor.text = "a = 1"
        await pilot.press("h")
        await pilot.pause()
        assert editor.text.startswith("a = 1\n\n// ") and "v = viga(7 [m], " in editor.text
        assert screen.note == ("✓ Enviada a la Hoja, ya resuelta. Esc vuelve a ella", "data") and screen.drawing == beam
        await pilot.press("h")                                 # otra vez: con otros nombres
        await pilot.pause()
        assert "v_2 = viga(7 [m], " in editor.text and "q_2 = 6 [kN/m]" in editor.text
    run(steps, beam)


def test_what_cannot_go_to_the_sheet_is_said(monkeypatch):
    async def steps(screen, pilot):
        editor = screen.app.query_one("SheetTab").editor
        await pilot.press("h")
        assert screen.note == ("No se ha enviado a la Hoja: la estructura está vacía", "error")
        screen.load(BEAM, None)
        await pilot.press("h")
        assert screen.note[0].startswith("No se ha enviado a la Hoja: No se sabe cuánto mide la viga") and editor.text == ""
        await pilot.press("L", "h")                            # con las cotas puestas, van como letras
        assert screen.note[0].startswith("✓ Enviada a la Hoja. Allí falta dar valor a: L_") and "// P =  [kN]" in editor.text
        monkeypatch.setattr(faults, "RERAISE", False)
        monkeypatch.setattr("sextant.structure_sheet.sheet_lines", lambda *args: 1 / 0)
        await pilot.press("h")
        assert "es un fallo de Sextant" in screen.note[0] and "La estructura sigue abierta" in screen.note[0]
    run(steps)
