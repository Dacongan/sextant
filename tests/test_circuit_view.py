"""Tests del editor de circuitos (tui/circuit_view.py): el teclado, los datos y lo que se ve.

Lo que se hace con el ratón y la paleta está en test_circuit_mouse.py.
"""

import asyncio
import shutil
import subprocess
import sys
from types import SimpleNamespace

import pytest
from textual.widgets import Input, Select, Static

from sextant.circuits import Branch, Circuit, circuit_latex, nodes
from sextant.tui import circuit_view
from sextant.tui.app import SextantApp
from sextant.tui.circuit_draw import SCALES, View
from sextant.tui.circuit_properties import CircuitProperties
from sextant.tui.circuit_view import CircuitCanvas, CircuitScreen

KEYS = {(1, 0): "right", (-1, 0): "left", (0, 1): "up", (0, -1): "down"}
LOOP = Circuit([
    Branch("voltage source", (0, 0), (0, 3), "V_1"),
    Branch("resistor", (0, 3), (3, 3), "R_1"),
    Branch("wire", (3, 3), (3, 0)),
    Branch("wire", (3, 0), (0, 0)),
])

# Lo mismo, con la longitud de un elemento recién puesto.
SMALL = Circuit([
    Branch("voltage source", (0, 0), (0, 2), "V_1"),
    Branch("resistor", (0, 2), (2, 2), "R_1"),
    Branch("wire", (2, 2), (2, 0)),
    Branch("wire", (2, 0), (0, 0)),
])


@pytest.fixture(autouse=True)
def copied(monkeypatch) -> list[str]:
    """Lo que se copia, sin tocar el portapapeles del ordenador."""
    texts = []
    monkeypatch.setattr(circuit_view, "to_clipboard", lambda app, text: texts.append(text) or True)
    return texts


def run_circuit(steps, size=(120, 40), theme="sextant"):
    """Abre el editor y ejecuta steps(app, screen, pilot)."""
    async def test():
        app = SextantApp("circuits", theme=theme)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, CircuitScreen)
            try:
                await steps(app, screen, pilot)
            finally:
                screen.drop_copy()            # cierra su bloqueo
    asyncio.run(test())


async def go(pilot, screen, point) -> None:
    """Lleva el cursor a un punto con las flechas."""
    for axis in (0, 1):
        while point[axis] != screen.cursor[axis]:
            way = 1 if point[axis] > screen.cursor[axis] else -1
            await pilot.press(KEYS[(way, 0) if axis == 0 else (0, way)])


def at(screen, point) -> dict:
    """Dónde pulsar con el ratón para dar en un punto del plano."""
    return {"widget": CircuitCanvas, "offset": screen.view().cell(point)}


async def drag(pilot, screen, start, end) -> None:
    await pilot.mouse_down(**at(screen, start))
    await pilot.hover(**at(screen, end))
    await pilot.mouse_up(**at(screen, end))


def text_of(screen, name: str) -> str:
    return str(screen.query_one(f"#circuit-{name}", Static).render())


def drawing(screen) -> str:
    cells = screen.query_one(CircuitCanvas).cells
    return "\n".join("".join(map(chr, row)) for row in cells.chars)


def test_draw_a_circuit_with_the_keyboard(copied):
    """Las letras hacen lo mismo que un clic en la paleta: el elemento sale entero, y Enter lo pone."""
    async def steps(app, screen, pilot):
        await pilot.press("v", "g")
        await go(pilot, screen, (0, 1))
        await pilot.press("enter", "r", "g", "g", "g")       # conserva el giro del anterior
        await go(pilot, screen, (1, 2))
        await pilot.press("enter", "c")
        await go(pilot, screen, (2, 2))
        await pilot.press("enter")
        await go(pilot, screen, (0, 0))
        await pilot.press("enter")
        assert screen.circuit == SMALL and len(nodes(screen.circuit)) == 2
        assert "V₁" in drawing(screen) and "R₁" in drawing(screen)
        await pilot.press("ctrl+l")
        assert copied == [circuit_latex(SMALL)]
        assert "Código copiado al portapapeles" in text_of(screen, "message")
    run_circuit(steps)


def test_a_click_does_not_change_anything():
    async def steps(app, screen, pilot):
        screen.circuit = LOOP
        screen.action_fit()
        for point in ((1.5, 3), (0, 3), (3, 0), (1.5, 1.5)):
            await pilot.click(**at(screen, point))
        assert screen.circuit is LOOP and not screen.past and screen.picked is None
    run_circuit(steps)


def test_status_line_says_the_tool_and_what_enter_does():
    async def steps(app, screen, pilot):
        assert "Seleccionar · Enter: nada" in text_of(screen, "status")
        assert "Elige un elemento en la paleta" in text_of(screen, "message")
        await pilot.press("c")
        assert "Cable con codo · Clic o Enter: empezarlo en (0, 0)" in text_of(screen, "status")
        await pilot.press("l")
        assert "Cable recto" in text_of(screen, "status")
        await pilot.press("I")
        assert "Fuente de corriente alterna" in text_of(screen, "status")
        await pilot.press("r", "right", "right", "right", "right")
        assert "Resistencia · Clic o Enter: ponerlo en (2, 0) · g: girar · Esc" in text_of(screen, "status")
        await pilot.press("enter", "escape", "tab")
        assert "Seleccionar · Enter: cambiar los datos de R_1" in text_of(screen, "status")
        await pilot.press("m")
        assert "Mover R_1 · Enter: dejarlo aquí" in text_of(screen, "status")
        await pilot.press("escape", "e")
        assert "Alargar R_1 · Enter" in text_of(screen, "status")
    run_circuit(steps)


def test_esc_cancels_then_drops_the_tool_then_leaves():
    async def steps(app, screen, pilot):
        await pilot.press("c", "enter", "right")
        await pilot.press("escape")
        assert screen.start is None and screen.tool == "wire"
        await pilot.press("escape")
        assert screen.tool is None and app.screen is screen
        await pilot.press("escape")
        assert app.screen is not screen
        app.open_tool("circuits")
        await pilot.pause()
        assert app.screen is screen
    run_circuit(steps)


def test_too_short_is_refused():
    async def steps(app, screen, pilot):
        before = screen.circuit = Circuit([Branch("resistor", (0, 0), (2, 0), "R_1")])
        await pilot.press("tab", "e", "left", "left")
        assert "demasiado corto" in text_of(screen, "message")
        await pilot.press("enter")
        assert screen.circuit is before and screen.job == "stretch"        # sigue a medias
        await pilot.press("right", "enter")
        assert screen.circuit.elements == [Branch("resistor", (0, 0), (1.5, 0), "R_1")]
        assert not text_of(screen, "message").strip()
    run_circuit(steps)


def test_move_stretch_rotate_swap_delete_and_undo():
    async def steps(app, screen, pilot):
        screen.circuit = Circuit([Branch("voltage source", (0, 0), (2, 0), "V_1")])
        seen = [screen.circuit]
        ends = lambda: screen.circuit.elements[0][1:3]
        await pilot.press("tab", "m", "up", "up")
        assert screen.circuit is seen[0]                   # hasta Enter no cambia
        await pilot.press("enter")
        assert ends() == ((0, 1), (2, 1))
        seen.append(screen.circuit)
        await pilot.press("e", "right", "enter")
        assert ends() == ((0, 1), (2.5, 1))
        seen.append(screen.circuit)
        await pilot.press("e", "e", "left", "enter")       # e otra vez: el otro extremo
        assert ends() == ((-0.5, 1), (2.5, 1))
        seen.append(screen.circuit)
        await pilot.press("g")                             # sobre su centro
        assert ends() == ((1, -0.5), (1, 2.5))
        seen.append(screen.circuit)
        await pilot.press("x")
        assert ends() == ((1, 2.5), (1, -0.5))
        seen.append(screen.circuit)
        await pilot.press("backspace")
        assert not screen.circuit.elements
        for circuit in reversed(seen):
            await pilot.press("ctrl+z")
            assert screen.circuit == circuit
        await pilot.press("ctrl+z")
        assert "nada que deshacer" in text_of(screen, "message")
        for circuit in [*seen[1:], Circuit([])]:
            await pilot.press("ctrl+y")
            assert screen.circuit == circuit
        await pilot.press("ctrl+y")
        assert "nada que rehacer" in text_of(screen, "message")
    run_circuit(steps)


def test_tab_goes_through_the_elements():
    async def steps(app, screen, pilot):
        screen.circuit = LOOP
        picked = []
        for _ in range(5):
            await pilot.press("tab")
            picked.append(screen.picked)
            assert screen.cursor == LOOP.elements[screen.picked].end
        assert picked == [0, 1, 2, 3, 0]
        await pilot.press("shift+tab")
        assert screen.picked == 3
    run_circuit(steps)


def rows(screen) -> list[str]:
    """Las casillas que se ven en las propiedades."""
    return [row.id.removeprefix("row-") for row in screen.query_one(CircuitProperties).children if row.display]


def test_edit_the_data_of_an_element():
    async def steps(app, screen, pilot):
        screen.circuit = LOOP
        await pilot.press("tab", "tab")
        assert rows(screen) == ["name", "value", "voltage", "current", "angle", "label", "side", "turn", "solved"]
        await pilot.press("enter")
        assert app.focused.id == "name" and app.focused.value == "R_1" and app.screen is screen     # sin ventana
        screen.query_one("#value", Input).value = "10 [V]"
        await pilot.press("enter")
        assert app.focused.id == "name" and "unidad" in text_of(screen, "message") and not screen.past
        screen.query_one("#value", Input).value = "10 [Ω]"
        screen.query_one("#current", Input).value = "I_1"
        await pilot.press("enter")
        assert screen.circuit.elements[1] == LOOP.elements[1]._replace(value="10 [Ω]", current="I_1")
        assert "R₁ = 10 Ω" in drawing(screen) and "I₁" in drawing(screen)
        assert isinstance(app.focused, CircuitCanvas) and len(screen.past) == 1
        await pilot.press("tab")                           # un cable solo lleva su corriente
        assert rows(screen) == ["current", "solved"]
        await pilot.press("enter", *"I_9", "escape")       # Esc lo deja como estaba
        assert isinstance(app.focused, CircuitCanvas) and len(screen.past) == 1
        assert screen.query_one("#current", Input).value == ""
        await pilot.press("escape")
        assert not screen.query_one(CircuitProperties).display and app.screen is screen
    run_circuit(steps)


def test_what_is_written_is_applied_when_leaving_the_box():
    """Con Tab, con un clic en el dibujo, con Ctrl+S o al salir: lo escrito no se pierde."""
    async def steps(app, screen, pilot):
        screen.circuit = screen.saved = Circuit([LOOP.elements[1], Branch("resistor", (0, 0), (3, 0), "R_2")])
        screen.show()
        value = screen.query_one("#value", Input)
        for number, leave in enumerate(("tab", "click", "other", "keys"), 1):
            await pilot.click(**at(screen, (1.5, 3)))
            await pilot.press("enter", "tab")
            assert app.focused is value
            value.value = f"{number} [Ω]"
            if leave == "tab":
                await pilot.press("tab")
            elif leave == "keys":
                await pilot.click("#circuit-keys", offset=(1, 0))
            else:
                await pilot.click(**at(screen, (1.5, 0) if leave == "other" else (-3, -3)))
            await pilot.pause()
            assert [e.value for e in screen.circuit.elements] == [f"{number} [Ω]", ""], leave
            assert screen.picked == {"tab": 0, "click": None, "other": 1, "keys": 0}[leave]
            screen.query_one(CircuitCanvas).focus()
        await pilot.press("enter")
        value.value = "mal"
        await pilot.click(**at(screen, (1.5, 0)))          # lo que no vale se dice y no se aplica
        assert "no entiendo el valor" in text_of(screen, "message") and screen.picked == 1
        assert [e.value for e in screen.circuit.elements] == ["4 [Ω]", ""]
    run_circuit(steps)


def test_the_angle_and_what_is_written_from_the_properties():
    async def steps(app, screen, pilot):
        screen.circuit = Circuit([LOOP.elements[1]._replace(value="10 [Ω]")])
        await pilot.press("tab")
        for label, seen in (("name", "R₁"), ("value", "10 Ω")):
            screen.query_one("#label", Select).value = label
            await pilot.pause()
            assert screen.circuit.elements[0].label == label and seen in drawing(screen) and "=" not in drawing(screen)
        await pilot.click("#side", offset=(1, 0))
        assert screen.circuit.elements[0].label_reversed
        before = screen.circuit
        await pilot.click("#turn", offset=(1, 0))
        assert screen.circuit.elements[0][1:3] == ((1.5, 1.5), (1.5, 4.5)) or screen.circuit.elements[0].start[0] == 1.5
        await pilot.click("#turn", offset=(9, 0))          # y al revés: donde estaba
        assert screen.circuit == before
        screen.query_one("#angle", Input).value = "90"
        screen.query_one("#angle", Input).focus()
        await pilot.press("enter")
        (x1, y1), (x2, y2) = screen.circuit.elements[0][1:3]
        assert x1 == x2 and y2 - y1 == 3 and screen.query_one("#angle", Input).value == "90"
    run_circuit(steps)


def test_text_goes_to_the_other_side_with_the_same_polarity():
    """Dos resistencias verticales a 3 cm, con las etiquetas hacia dentro, se pisan en el papel."""
    async def steps(app, screen, pilot):
        element = Branch("resistor", (0, 0), (0, 3), "R_1", "10 [Ω]", "U_1", "I_1")
        screen.circuit = Circuit([element])
        await pilot.press("tab")
        before = drawing(screen).splitlines()
        await pilot.press("o")
        after = drawing(screen).splitlines()
        assert screen.circuit.elements == [element._replace(label_reversed=True)]
        row, = [k for k, line in enumerate(before) if "U₁" in line]
        assert before[row].index("R₁") < before[row].index("U₁")
        assert after[row].index("U₁") < after[row].index("R₁")
        for sign in "+−":                                  # los signos, a la misma altura
            assert [sign in line for line in before] == [sign in line for line in after]
        await pilot.press("ctrl+z")
        assert screen.circuit.elements == [element]
        screen.circuit = Circuit([Branch("wire", (0, 0), (3, 0))])
        await pilot.press("tab", "o")
        assert "Ese texto no se puede pasar" in text_of(screen, "message") and len(screen.past) == 0
    run_circuit(steps)


def test_move_a_group_is_one_step(copied):
    async def steps(app, screen, pilot):
        far = Branch("resistor", (6, 0), (6, 3), "R_9")
        screen.circuit = Circuit([*LOOP.elements, far])
        await pilot.press("tab", "space", "tab", "space")
        assert screen.marked == {0, 1} and "Grupo de 2" in text_of(screen, "status")
        await pilot.press("space", "tab", "space")         # quita el 1 y pone el 2
        assert screen.marked == {0, 2}
        await pilot.press("escape")
        assert not screen.marked and app.screen is screen
        await pilot.press("ctrl+a", "m", "up", "right", "enter")
        assert [e.start for e in screen.circuit.elements] == [
            (x + 0.5, y + 0.5) for x, y in (e.start for e in [*LOOP.elements, far])]
        assert len(screen.past) == 1 and screen.marked == {0, 1, 2, 3, 4}
        await pilot.press("ctrl+z")
        assert screen.circuit == Circuit([*LOOP.elements, far]) and not screen.marked
        await pilot.press("ctrl+a", "e")
        assert "de uno en uno" in text_of(screen, "message") and screen.job is None
        await pilot.press("o")
        assert [e.label_reversed for e in screen.circuit.elements] == [True, True, False, False, True]
        await pilot.press("backspace")
        assert screen.circuit.elements == [] and len(screen.past) == 2
    run_circuit(steps)


def test_four_turns_of_a_group():
    """Un grupo de 2.5 cm de ancho: su centro cae entre dos puntos, y aun así vuelve a su sitio."""
    async def steps(app, screen, pilot):
        elements = [Branch("resistor", (0, 0), (2.5, 0), "R_1"), Branch("wire", (2.5, 0), (2.5, 1))]
        screen.circuit = Circuit(elements)
        await pilot.press("ctrl+a", "g")
        assert screen.circuit.elements != elements
        await pilot.press("g", "g", "g")
        assert screen.circuit.elements == elements and len(screen.past) == 4
    run_circuit(steps)


def test_duplicate_a_group_with_the_keyboard():
    async def steps(app, screen, pilot):
        screen.circuit = LOOP
        await pilot.press("ctrl+a", "d", "enter")
        assert "encima del original" in text_of(screen, "message") and screen.circuit is LOOP
        await pilot.press("right")
        assert "Duplicar 4 elementos" in text_of(screen, "status") and "R₂" in drawing(screen)
        await pilot.press("escape")
        assert screen.circuit is LOOP and screen.marked == {0, 1, 2, 3}
        await pilot.press("d", *["right"] * 10, "enter")
        new = screen.circuit.elements[4:]
        assert screen.circuit.elements[:4] == LOOP.elements and screen.marked == {4, 5, 6, 7}
        assert [e.name for e in new] == ["V_2", "R_2", "", ""] and new[0].start == (5, 0)
        assert len(screen.past) == 1
        await pilot.press("ctrl+z")
        assert screen.circuit == LOOP
        await pilot.press("tab", "d", "left", "left", "left", "enter")     # uno solo queda elegido
        assert screen.picked == 4 and screen.circuit.elements[4].name == "V_2"
    run_circuit(steps)


def test_exact_angle_and_a_wire_to_the_loose_end():
    async def steps(app, screen, pilot):
        screen.circuit = Circuit([Branch("resistor", (0, 0), (3, 0), "R_1")])
        await go(pilot, screen, (0, 0))
        await pilot.press("right", "left", "a")
        box = app.focused
        assert box.id == "angle" and box.value == "0"
        box.value = "treinta"
        await pilot.press("enter")
        assert "número de grados" in text_of(screen, "message") and len(screen.past) == 0
        box.value = "30°"
        await pilot.press("enter")
        tip = screen.circuit.elements[0].end
        assert tip == (2.598076211, 1.5) and screen.cursor == (0, 0) and not screen.asking
        await pilot.press("tab")
        assert screen.cursor == tip
        await pilot.press("c", "enter", "right", "right", "enter", "escape")
        assert Branch("wire", tip, (3.5, 1.5)) in screen.circuit.elements
        assert nodes(screen.circuit)                           # el circuito vale, y el cable conecta
        assert len(nodes(screen.circuit)) == 2
        await pilot.press("c")                                 # con el ratón, el mismo extremo
        await pilot.click(**at(screen, tip))
        assert screen.start == tip
        await pilot.press("escape", "escape", "ctrl+a", "a")
        assert "de uno en uno" in text_of(screen, "message") and not screen.asking
    run_circuit(steps)


def test_any_angle_in_hand():
    async def steps(app, screen, pilot):
        await pilot.press("r", "a")
        box = screen.query_one("#circuit-file", Input)
        assert screen.asking == "angle" and box.value == "0" and "Enter: girar a ese ángulo" in text_of(screen, "status")
        box.value = "x"
        await pilot.press("enter")
        assert "número de grados" in text_of(screen, "message") and screen.asking
        box.value = "30"
        await pilot.press("enter")
        assert not screen.asking and screen.tool == "resistor"
        await pilot.press("enter")
        assert screen.circuit.elements[0].start == (-0.866025404, -0.5)
        await pilot.press("a")
        await pilot.click(CircuitCanvas, offset=(1, 1))        # un clic en el dibujo cierra la casilla
        assert not screen.asking and app.screen is screen
        await pilot.press("escape", "c", "a")
        assert "Un cable no se gira" in text_of(screen, "message")
    run_circuit(steps)


def test_what_is_held_by_the_middle_moves_in_steps():
    """Un elemento cogido por la mitad no se sale de la cuadrícula al pasar cerca de un extremo suelto."""
    async def steps(app, screen, pilot):
        screen.circuit = Circuit([Branch("resistor", (0, 0), (2.598076211, 1.5), "R_1"),
                                  Branch("resistor", (0, 3), (3, 3), "R_2")])
        await drag(pilot, screen, (1.5, 3), (4.6, 1.5))
        assert screen.circuit.elements[1].start == (3, 1.5)
    run_circuit(steps)


def test_a_box_with_the_mouse():
    async def steps(app, screen, pilot):
        screen.circuit = LOOP
        await pilot.press("f")
        await pilot.mouse_down(**at(screen, (-1, 4)))
        await pilot.hover(**at(screen, (4, 2)))
        assert screen.box and screen.picked == 1
        await pilot.hover(**at(screen, (4, -1)))
        await pilot.mouse_up(**at(screen, (4, -1)))
        assert screen.box is None and screen.marked == {0, 1, 2, 3}
        await drag(pilot, screen, (1.5, 3), (3, 4))        # desde uno del grupo: se mueven todos
        assert screen.circuit.elements[0].start == (1.5, 1) and len(screen.past) == 1
        await pilot.click(**at(screen, (0, 0)))            # un clic en un hueco lo suelta
        assert not screen.marked and screen.picked is None and screen.circuit.elements[0].start == (1.5, 1)
    run_circuit(steps)


def test_a_wrong_circuit_can_be_edited_but_not_copied(copied):
    async def steps(app, screen, pilot):
        await pilot.press("ctrl+l")
        assert "No se ha copiado: el circuito está vacío" in text_of(screen, "message")
        twice = [LOOP.elements[1], LOOP.elements[1]._replace(start=(0, 5), end=(3, 5))]
        screen.circuit = Circuit(twice)
        await pilot.press("tab")
        assert "Hay dos elementos que se llaman R_1" in text_of(screen, "message")
        await pilot.press("ctrl+l")
        assert not copied and "No se ha copiado: Hay dos" in text_of(screen, "message")
        await pilot.press("m", "down", "enter")
        assert screen.circuit.elements[0].start == (0, 2.5)
    run_circuit(steps)


def test_the_view_follows_the_cursor_and_fits():
    async def steps(app, screen, pilot):
        for way, count in (((1, 0), 30), ((0, 1), 25), ((-1, 0), 60), ((0, -1), 50)):
            for _ in range(count):
                screen.action_go(*way)
                column, row = screen.view().cell(screen.cursor)
                assert 0 < column < screen.view().columns - 1 and 0 < row < screen.view().rows - 1
        screen.circuit = Circuit([Branch("wire", (-20, -5), (20, -5)), Branch("wire", (20, -5), (20, 9))])
        await pilot.press("f")
        for point in ((-20, -5), (20, 9)):
            column, row = screen.view().cell(point)
            assert 0 <= column < screen.view().columns and 0 <= row < screen.view().rows
        screen.circuit = LOOP
        await pilot.press("f")
        assert screen.scale > 8
    run_circuit(steps)


def test_zoom_keeps_the_point_under_the_mouse():
    async def steps(app, screen, pilot):
        screen.circuit = LOOP
        screen.show()
        column, row = screen.view().cell((3, 3))
        for step in (1, 1, 1, 1, -1, -1, -1, -1, -1, -1):
            screen.zoom(step, column, row)
            found = screen.view().cell((3, 3))
            assert abs(found[0] - column) <= screen.scale / 2 and abs(found[1] - row) <= screen.scale / 4
        assert screen.scale == SCALES[0]
    run_circuit(steps)


@pytest.mark.parametrize("scale", SCALES[1:])
def test_every_grid_point_can_be_clicked(scale):
    view = View(1.5, -2, scale, 101, 33)
    for x in range(-4, 9):
        for y in range(-10, 4):
            column, row = view.cell((x / 2, y / 2))
            assert view.point(column, row) == (x / 2, y / 2)


@pytest.mark.parametrize("theme", ["ansi-dark", "textual-light"])
@pytest.mark.parametrize("size", [(80, 24), (200, 60)])
def test_other_themes_and_sizes(theme, size):
    async def steps(app, screen, pilot):
        screen.circuit = Circuit([*LOOP.elements, *(
            Branch(kind, (5 + k, 0), (5 + k, 3), f"Q_{k}", voltage="U", current="I")
            for k, kind in enumerate(("resistor", "voltage source", "ac voltage source", "current source",
                                      "ac current source")))])
        for key in ("f", "plus", "plus", "minus", "minus", "minus", "minus", "tab", "e"):
            await pilot.press(key)
        await pilot.pause()
        app.export_screenshot()
        assert text_of(screen, "status")
    run_circuit(steps, size, theme)


@pytest.mark.parametrize("system, code, sure", [("darwin", 0, True), ("darwin", 1, False), ("linux", 0, False)])
def test_clipboard(monkeypatch, system, code, sure):
    """En macOS, además de la terminal, pbcopy: es el único que confirma que se ha copiado."""
    monkeypatch.undo()
    sent, calls = [], []

    def run(command, input, **_):
        calls.append((command, input.decode("utf-8")))
        return SimpleNamespace(returncode=code)

    monkeypatch.setattr(sys, "platform", system)
    monkeypatch.setattr(subprocess, "run", run)
    assert circuit_view.to_clipboard(SimpleNamespace(copy_to_clipboard=sent.append), "10 Ω") is sure
    assert sent == ["10 Ω"] and calls == ([(["pbcopy"], "10 Ω")] if system == "darwin" else [])


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
def test_the_copied_code_compiles(tmp_path, copied):
    async def steps(app, screen, pilot):
        for k, key in enumerate("rvViI"):
            await pilot.press(key, *["g"] * (k == 0))
            await pilot.click(**at(screen, (2 * k - 4, k % 2)))
        await pilot.press("c")
        await drag(pilot, screen, (-4, 1), (-2, 2))
        await pilot.press("escape", "tab", "m", "left", "down", "enter", "ctrl+l")
        assert len(screen.circuit.elements) >= 6
    run_circuit(steps)
    (code,) = copied
    (tmp_path / "c.tex").write_text("\\documentclass{article}\n\\usepackage{amsmath, siunitx, circuitikz}\n"
                                    "\\begin{document}\n" + code + "\\end{document}\n", encoding="utf-8")
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "c.tex"], cwd=tmp_path,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    assert result.returncode == 0, result.stdout.decode("utf-8", "replace")[-800:]


# --- Cambios que soltarían o unirían algo que no toca ---

R_2 = Branch("resistor", (3, 3), (1, 3), "R_2")


def slanted(end) -> Circuit:
    """R_1 con un cable en diagonal: al girar R_1, el cable pasaría por un extremo de R_2."""
    return Circuit([Branch("resistor", (0, 0), (2, 0), "R_1"), Branch("wire", (2, 0), end), R_2])


def test_a_rotation_that_joins_something_else_is_undone():
    async def steps(app, screen, pilot):
        screen.circuit = before = slanted((5, 5))
        await go(pilot, screen, (1, 0))
        await pilot.press("g")
        assert screen.circuit is before and not screen.past and screen.picked == 0
        assert "No se ha girado. Así, R_1 se uniría con R_2" in text_of(screen, "message")
        await pilot.press("G")                                 # al otro lado no estorba nada
        assert screen.circuit != before and len(screen.past) == 1 and not text_of(screen, "message").strip()
    run_circuit(steps)


def test_an_exact_angle_that_joins_something_else_is_undone():
    async def steps(app, screen, pilot):
        screen.circuit = before = slanted((6, 4))
        await go(pilot, screen, (0, 0))
        await pilot.press("right", "left", "a")
        box = app.focused
        box.value = "90"
        await pilot.press("enter")
        assert screen.circuit is before and not screen.past
        assert "No se ha girado. Así, R_1 se uniría con R_2" in text_of(screen, "message")
        box.value = "-90"
        await pilot.press("enter")
        assert screen.circuit.elements[0].end == (0, -2)
    run_circuit(steps)


def test_a_move_that_joins_something_else_is_red_and_is_not_done():
    async def steps(app, screen, pilot):
        screen.circuit = before = slanted((5, 5))
        await go(pilot, screen, (1, 0))
        await pilot.press("m", "left", "left", "up", "up")     # el cable iría de (1, 1) a (5, 5)
        assert "Así, R_1 se uniría con R_2" in text_of(screen, "message")
        await pilot.press("enter")
        assert screen.circuit is before and screen.job == "move" and not screen.past
        assert "Así, R_1 se uniría con R_2" in text_of(screen, "message")
        await pilot.press("left", "enter")                     # y un paso más allá, sí
        assert screen.circuit.elements[0].start == (-1.5, 1) and screen.job is None
    run_circuit(steps)


def test_a_wire_that_passes_over_something_else_is_not_placed():
    async def steps(app, screen, pilot):
        screen.circuit = before = Circuit([
            Branch("resistor", (2 * k, 0), (2 * k, -2), f"R_{k + 1}") for k in range(3)])
        await pilot.press("c", "l")                            # recto
        await go(pilot, screen, (0, 0))
        await pilot.press("enter")
        await go(pilot, screen, (4, 0))
        assert "Así, R_1 se uniría con R_2" in text_of(screen, "message")
        await pilot.press("enter")
        assert screen.circuit is before and not screen.past and screen.start == (0, 0)
        assert "Así, R_1 se uniría con R_2" in text_of(screen, "message")
        await pilot.press("l", "enter")                        # con codo, lo rodea
        assert len(screen.past) == 1 and len(nodes(screen.circuit)) == 5
    run_circuit(steps)
