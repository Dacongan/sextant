"""El editor de circuitos con el ratón: la paleta, colocar, girar, tirar cables, mover y alargar."""

import math
import shutil
import subprocess

import pytest
from test_circuit_view import LOOP, SMALL, at, drag, drawing, run_circuit, text_of

from sextant.circuit_edit import ends
from sextant.circuit_file import read_circuit, write_circuit
from sextant.circuits import KINDS, Branch, Circuit, Device, circuit_latex, nets, nodes, terminals
from sextant.tui.circuit_draw import MARK
from sextant.tui.circuit_palette import GROUPS, CircuitPalette, PaletteGroup, PaletteItem
from sextant.tui.circuit_properties import CircuitProperties
from sextant.tui.circuit_view import CircuitCanvas
from sextant.tui.key_bar import KeyBar
from sextant.tui.theme import cell_tones

R = Branch("resistor", (0, 0), (2, 0), "R_1")
WIRE = Branch("wire", (-4, 0), (4, 0))


def item(kind: str) -> str:
    return "#put-" + kind.replace(" ", "-")


async def pick(pilot, kind: str) -> None:
    """Clic en la paleta, después de desplegar su grupo y llegar a él con la rueda."""
    palette = pilot.app.screen.query_one(CircuitPalette)
    for group in palette.query(PaletteGroup):
        group.folded = False
    palette.refresh_list()
    await pilot.pause()
    pilot.app.screen.query_one(item(kind)).scroll_visible(animate=False)
    await pilot.pause()
    assert await pilot.click(item(kind))


async def click(pilot, screen, point, **options) -> None:
    await pilot.hover(**at(screen, point))
    await pilot.click(**at(screen, point), **options)


async def start_with(pilot, screen, *elements) -> None:
    screen.circuit = screen.saved = Circuit(list(elements))
    screen.show()
    await pilot.pause()


def tone_at(app, screen, point, dx=0) -> str:
    """El color de una celda del dibujo: "data", "dim", "active", "error"..."""
    column, row = screen.view().cell(point)
    tones = cell_tones(app)[0]
    front = screen.query_one(CircuitCanvas).cells.front[row, column + dx]
    return next(name for name in ("active", "error", "data", "dim", "faint") if tones[name] == front)


def marked(screen) -> set:
    """Los puntos resaltados en el dibujo."""
    view, lines = screen.view(), drawing(screen).splitlines()
    return {view.point(column, row) for row, line in enumerate(lines) for column, c in enumerate(line) if c == MARK}


# --- 1. Paleta ---

def test_the_palette_has_every_element_and_hides():
    assert {kind for group in GROUPS.values() for kind in group} == set(KINDS)

    async def steps(app, screen, pilot):
        palette, canvas = screen.query_one(CircuitPalette), screen.query_one(CircuitCanvas)
        assert palette.region.x >= canvas.region.right and len(palette.query(PaletteItem)) == len(KINDS)
        assert palette.region.contains_region(palette.query_one(item("wire")).region)
        width = canvas.size.width
        await pilot.press("b")
        await pilot.pause()
        assert not palette.region and canvas.size.width == width + 32
        await pilot.press("b")
        await pilot.pause()
        assert palette.region and canvas.size.width == width and app.focused is canvas
    run_circuit(steps, size=(80, 24))


# --- 2. Colocar ---

def test_click_and_click_places_as_many_as_you_want():
    async def steps(app, screen, pilot):
        await pick(pilot, "resistor")
        assert screen.query_one(item("resistor")).has_class("-active") and app.focused is screen.query_one(CircuitCanvas)
        assert not drawing(screen).count("R₁") and not screen.circuit.elements     # aún no ha llegado al dibujo
        await pilot.hover(**at(screen, (-2, 1)))
        assert "R₁" in drawing(screen) and not screen.circuit.elements             # en la mano, sin poner
        await pilot.click(**at(screen, (-2, 1)))
        await click(pilot, screen, (2, -1))
        assert [(e.name, e.start, e.end) for e in screen.circuit.elements] \
            == [("R_1", (-3, 1), (-1, 1)), ("R_2", (1, -1), (3, -1))]
        assert screen.tool == "resistor" and screen.picked is None and len(screen.past) == 2
    run_circuit(steps)


@pytest.mark.parametrize("how", ["escape", "right click"])
def test_drop_what_is_in_hand(how):
    async def steps(app, screen, pilot):
        await pick(pilot, "capacitor")
        await pilot.hover(**at(screen, (0, 0)))
        assert "C₁" in drawing(screen)
        if how == "escape":
            await pilot.press("escape")
        else:
            await pilot.click(**at(screen, (0, 0)), button=3)
        assert screen.tool is None and "C₁" not in drawing(screen) and not screen.circuit.elements
        assert app.screen is screen and not screen.query_one(item("capacitor")).has_class("-active")
        await pilot.click(**at(screen, (0, 0)), button=3)          # sin nada en la mano, no hace nada
        assert app.screen is screen
    run_circuit(steps)


def test_drag_from_the_palette_places_one():
    async def steps(app, screen, pilot):
        await pilot.mouse_down(item("inductor"))
        await pilot.hover(**at(screen, (1, 1)))
        assert "L₁" in drawing(screen)
        await pilot.mouse_up(**at(screen, (1, 1)))
        assert screen.circuit.elements == [Branch("inductor", (0, 1), (2, 1), "L_1")] and screen.tool is None
        await click(pilot, screen, (-3, -2))
        assert len(screen.circuit.elements) == 1
        await pilot.mouse_down(item("inductor"))                   # donde no cabe, sigue en la mano
        await pilot.hover(**at(screen, (1, 1)))
        await pilot.mouse_up(**at(screen, (1, 1)))
        assert len(screen.circuit.elements) == 1 and screen.tool == "inductor"
    run_circuit(steps)


def test_in_hand_it_is_dim_and_marks_what_it_would_connect():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        await pick(pilot, "resistor")
        await pilot.hover(**at(screen, (0, 3)))
        assert tone_at(app, screen, (0, 3), 5) == "dim" and marked(screen) == set()
        await pilot.hover(**at(screen, (3, 0)))                    # su izquierda toca el final de R_1
        assert marked(screen) == {(2, 0)} and tone_at(app, screen, (2, 0)) == "active"
        await pilot.click(**at(screen, (3, 0)))
        assert len(nodes(screen.circuit)) == 3 and tone_at(app, screen, (3, 0), 5) == "data"
        await pilot.press("escape")
        await pick(pilot, "ground")
        await pilot.hover(**at(screen, (0.2, 0.2)))                # cerca de un terminal, va a él
        assert marked(screen) == {(0, 0)}
        await pilot.click(**at(screen, (0.2, 0.2)))
        assert screen.circuit.elements[-1] == Device("ground", (0, 0))
    run_circuit(steps)


def test_where_it_does_not_fit_it_is_red_and_the_click_does_nothing():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        before = screen.circuit
        await pick(pilot, "capacitor")
        for point in ((1, 0), (2, 0)):
            await pilot.hover(**at(screen, point))
            assert "C₁" in drawing(screen) and not marked(screen) and "C_1" in text_of(screen, "message")
            cells = screen.query_one(CircuitCanvas).cells
            assert (cells.front == cell_tones(app)[0]["error"]).any()
            await pilot.click(**at(screen, point))
            assert screen.circuit is before and screen.tool == "capacitor" and not screen.past
        await click(pilot, screen, (1, 2))                         # y donde cabe, se pone
        assert len(screen.circuit.elements) == 2 and not text_of(screen, "message").strip()
    run_circuit(steps)


@pytest.mark.parametrize("kind, spots", [("capacitor", {(-1, 0), (1, 0)}), ("voltage source", {(-1, 0), (1, 0)})])
def test_on_a_wire_it_goes_into_it(kind, spots):
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, WIRE)
        await pick(pilot, kind)
        await pilot.hover(**at(screen, (0, 0)))
        assert marked(screen) == spots
        await pilot.click(**at(screen, (0, 0)))
        wires = {frozenset((e.start, e.end)) for e in screen.circuit.elements if e.kind == "wire"}
        assert wires == {frozenset({(-4, 0), (-1, 0)}), frozenset({(1, 0), (4, 0)})}
        assert len(nodes(screen.circuit)) == 2 and len(screen.past) == 1
    run_circuit(steps)


def test_moving_onto_a_wire_goes_into_it_too():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, WIRE, R._replace(start=(-1, 2), end=(1, 2)))
        await pilot.mouse_down(**at(screen, (0, 2)))
        await pilot.hover(**at(screen, (0, 0)))
        assert marked(screen) == {(-1, 0), (1, 0)}
        await pilot.mouse_up(**at(screen, (0, 0)))
        assert len(screen.circuit.elements) == 3 and len(nodes(screen.circuit)) == 2 and len(screen.past) == 1
        await pilot.press("ctrl+z")
        assert len(screen.circuit.elements) == 2
    run_circuit(steps)


# --- 3. Girar y alargar ---

def test_turn_before_and_after_placing():
    async def steps(app, screen, pilot):
        await pick(pilot, "voltage source")
        await pilot.hover(**at(screen, (0, 0)))
        await pilot.press("g")
        await pilot.click(**at(screen, (0, 0)))
        await click(pilot, screen, (3, 0))                         # el siguiente conserva el giro
        assert [(e.start, e.end) for e in screen.circuit.elements] == [((0, -1), (0, 1)), ((3, -1), (3, 1))]
        await pilot.press("escape")
        await click(pilot, screen, (3, 0))
        placed = screen.circuit
        for quarter in ((4, 0), (2, 0)), ((3, 1), (3, -1)), ((2, 0), (4, 0)), ((3, -1), (3, 1)):
            await pilot.press("g")
            assert (screen.circuit.elements[1].start, screen.circuit.elements[1].end) == quarter
        assert screen.circuit == placed
    run_circuit(steps)


def test_four_turns_of_one_with_its_centre_between_two_points():
    async def steps(app, screen, pilot):
        before = R._replace(end=(2.5, 0))
        await start_with(pilot, screen, before)
        await click(pilot, screen, (1, 0))
        for _ in range(4):
            await pilot.press("g")
            assert all(2 * x == int(2 * x) for p in ends(screen.circuit.elements[0]) for x in p)
        assert screen.circuit.elements == [before]
    run_circuit(steps)


def test_mirror_a_symbol_in_the_hand_and_placed():
    async def steps(app, screen, pilot):
        await pick(pilot, "op amp")
        await pilot.hover(**at(screen, (-2, 0)))
        assert "y" in keys_at(screen)
        await pilot.press("y", "g", "g")
        await pilot.click(**at(screen, (-2, 0)))
        placed = screen.circuit.elements[0]
        assert placed.mirrored and placed.angle == 180
        await pilot.press("escape")
        await click(pilot, screen, (-2, 0))
        assert "y" in keys_at(screen)
        before = screen.circuit
        await pilot.press("y")
        assert not screen.circuit.elements[0].mirrored and len(screen.past) == 2
        await pilot.press("ctrl+z")
        assert screen.circuit == before
    run_circuit(steps)


def test_a_mirrored_symbol_keeps_its_wires():
    """Un transistor con un cable en cada terminal, reflejado: los tres lo siguen."""
    async def steps(app, screen, pilot):
        q = Device("npn", (0, 0), 0, "Q_1")
        loads = [R._replace(start=a, end=b, name=f"R_{n}") for n, (a, b) in enumerate(
            [((-5, 0), (-3, 0)), ((0, 3), (3, 3)), ((0, -3), (3, -3))])]
        await start_with(pilot, screen, q, *loads, *(Branch("wire", a, b) for a, b in [((-3, 0), (-1, 0)), ((0, 1), (0, 3)), ((0, -1), (0, -3))]))

        def joined_to() -> set:
            found = nets(screen.circuit)
            q = terminals(screen.circuit.elements[0])
            net = lambda p: next(k for k, group in enumerate(found) if any(math.dist(p, r) < 1e-6 for r in group))
            return {(name, e.name) for name, p in q.items() for e in screen.circuit.elements if e.kind == "resistor"
                    for end in ends(e) if net(end) == net(p)}

        assert joined_to() == {("B", "R_0"), ("C", "R_1"), ("E", "R_2")}
        screen.choose({0})
        await pilot.press("y")
        assert terminals(screen.circuit.elements[0])["B"] == (1, 0)
        assert joined_to() == {("B", "R_0"), ("C", "R_1"), ("E", "R_2")}
    run_circuit(steps)


def test_what_cannot_be_mirrored_says_so(monkeypatch):
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R, Device("npn", (-3, -1), 0, "Q_1"))
        before = screen.circuit
        screen.choose({0})
        await pilot.press("y")
        assert "Se reflejan los símbolos" in screen.note[0] and "y" not in keys_at(screen)
        await pilot.press("r", "y")
        assert "Se reflejan los símbolos" in screen.note[0]
        await pilot.press("escape")

        def refuse(*args, **kwargs):
            raise ValueError("Se soltaría algo")
        monkeypatch.setattr("sextant.tui.circuit_view.check_connections", refuse)
        screen.choose({1})
        await pilot.press("y")
        assert screen.note == ("No se ha reflejado. Se soltaría algo", "error") and screen.circuit == before
        assert not screen.past or screen.past[-1] != before
    run_circuit(steps)


def test_drag_the_end_of_the_chosen_element():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        await click(pilot, screen, (1, 0))
        await drag(pilot, screen, (2, 0), (2, 2))                  # cambian su longitud y su ángulo
        assert screen.circuit.elements == [R._replace(end=(2, 2))] and screen.picked == 0
        await drag(pilot, screen, (2, 2), (0.5, 0))                # demasiado corto: se queda como estaba
        assert screen.circuit.elements == [R._replace(end=(2, 2))] and "corto" in text_of(screen, "message")
    run_circuit(steps)


# --- 4. Cables ---

def test_a_terminal_lights_up_near_the_mouse():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R, Device("npn", (5, 0), 0, "Q_1"))
        for point, seen in (((1.8, 0.2), {(2, 0)}), ((1, 0), set()), ((5, 1), {(5, 1)}), ((4, 0), {(4, 0)}), ((3, 3), set())):
            await pilot.hover(**at(screen, point))
            assert marked(screen) == seen
        assert screen.picked is None and "╋" not in drawing(screen)
    run_circuit(steps)


def test_drag_from_a_terminal_pulls_a_wire_to_another():
    async def steps(app, screen, pilot):
        other = Branch("resistor", (4, 2), (6, 2), "R_2")
        await start_with(pilot, screen, R, other)
        await pilot.mouse_down(**at(screen, (2, 0)))
        await pilot.hover(**at(screen, (3.8, 1.8)))
        assert marked(screen) == {(2, 0), (4, 2)}                  # los dos que quedarían unidos
        await pilot.mouse_up(**at(screen, (3.8, 1.8)))
        assert screen.circuit.elements[:2] == [R, other] and len(nodes(screen.circuit)) == 3
        assert screen.tool is None and screen.picked is None and len(screen.past) == 1
        await drag(pilot, screen, (6, 2), (5, -1))                 # en un hueco, se queda ahí
        assert (5, -1) in [p for e in screen.circuit.elements for p in ends(e)]
        before = len(nodes(screen.circuit))
        await drag(pilot, screen, (5, -1), (0, 0))                 # y se puede seguir desde su extremo
        assert len(nodes(screen.circuit)) == before - 1
    run_circuit(steps, size=(150, 40))


def test_a_wire_ends_on_another_wire():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, WIRE, R._replace(start=(0, 2), end=(2, 2)))
        await drag(pilot, screen, (0, 2), (0, 0))
        assert len(nodes(screen.circuit)) == 2 and WIRE in screen.circuit.elements
    run_circuit(steps)


def test_a_click_on_a_terminal_chooses_and_then_it_stretches():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        await click(pilot, screen, (2, 0))
        assert screen.picked == 0 and screen.tool is None and not screen.past
        await drag(pilot, screen, (2, 0), (4, 0))
        assert screen.circuit.elements == [R._replace(end=(4, 0))]
        await click(pilot, screen, (0, 3))                         # sin elegir, sale un cable
        await drag(pilot, screen, (4, 0), (6, 0))
        assert screen.circuit.elements == [R._replace(end=(4, 0)), Branch("wire", (4, 0), (6, 0))]
    run_circuit(steps, size=(150, 40))


def test_draw_a_circuit_with_the_mouse_only():
    async def steps(app, screen, pilot):
        await pick(pilot, "resistor")
        await click(pilot, screen, (1, 2))
        await pick(pilot, "voltage source")
        await pilot.press("g")
        await click(pilot, screen, (0, 1))
        await pilot.click(**at(screen, (4, 4)), button=3)
        await drag(pilot, screen, (2, 2), (0, 0))
        assert sorted(screen.circuit.elements, key=str) == sorted(SMALL.elements, key=str)
        await pick(pilot, "wire")                                  # el cable de la paleta: un clic en cada extremo
        await click(pilot, screen, (2, 2))
        assert screen.start == (2, 2) and "acabarlo" in text_of(screen, "status")
        await click(pilot, screen, (4, 2))
        assert screen.start is None and screen.tool == "wire"
        assert Branch("wire", (2, 2), (4, 2)) in screen.circuit.elements
        await click(pilot, screen, (4, 2))
        await pilot.click(**at(screen, (4, 0)), button=3)          # el clic derecho lo deja a medias
        assert screen.start is None and screen.tool == "wire"
        await pilot.click(**at(screen, (4, 0)), button=3)
        assert screen.tool is None
    run_circuit(steps)


@pytest.mark.parametrize("cancel", ["escape", "right"])
def test_cancel_a_wire_being_pulled(cancel):
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        before = screen.circuit
        await pilot.mouse_down(**at(screen, (2, 0)))
        await pilot.hover(**at(screen, (4, 2)))
        if cancel == "escape":
            await pilot.press("escape")
        else:
            await pilot.mouse_down(**at(screen, (4, 2)), button=3)
        await pilot.hover(**at(screen, (5, 2)))
        await pilot.mouse_up(**at(screen, (5, 2)))
        assert screen.circuit is before and screen.tool is None and screen.start is None
        await pilot.mouse_down(**at(screen, (2, 0)))               # ir y volver tampoco deja nada
        await pilot.hover(**at(screen, (4, 2)))
        await pilot.hover(**at(screen, (2, 0)))
        await pilot.mouse_up(**at(screen, (2, 0)))
        assert screen.circuit is before and screen.tool is None
    run_circuit(steps)


# --- 5. Mover ---

def test_drag_moves_and_the_wires_follow():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, *LOOP.elements)
        await pilot.mouse_down(**at(screen, (1.5, 3)))
        await pilot.hover(**at(screen, (1.5, 4)))
        assert tone_at(app, screen, (1.5, 4), 5) == "dim" and marked(screen) == {(0, 4), (3, 4)}
        await pilot.mouse_up(**at(screen, (1.5, 4)))
        assert screen.circuit.elements[1][1:3] == ((0, 4), (3, 4)) and len(nodes(screen.circuit)) == 2
        assert screen.picked == 1 and len(screen.past) == 1
        before = screen.circuit
        await drag(pilot, screen, (1.5, 4), (0, 1.5))              # encima de la fuente no cabe: vuelve
        assert screen.circuit is before and "V_1" in text_of(screen, "message")
    run_circuit(steps)


@pytest.mark.parametrize("kind", ["node", "ground", "terminal", "npn"])
def test_symbols_move_with_their_wires(kind):
    async def steps(app, screen, pilot):
        point = ends(Device(kind, (0, 0)))[0]
        await start_with(pilot, screen, Device(kind, (0, 0), 0, "X"), Branch("wire", point, (point[0], 3)))
        await click(pilot, screen, (0, 0))
        assert screen.picked == 0
        await drag(pilot, screen, (0, 0), (2, -1))
        assert screen.circuit.elements[0].at == (2, -1) and len(nodes(screen.circuit)) == (3 if kind == "npn" else 1)
    run_circuit(steps, size=(150, 40))


def test_a_double_click_opens_the_data_of_a_symbol():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, Device("npn", (0, 0), 0, "Q_1"), Device("ground", (3, 0)))
        await pilot.click(**at(screen, (0, 0.5)), times=2)
        await pilot.pause()
        assert app.focused.id == "name"
        app.screen.query_one("#value").value = "100"
        await pilot.press("enter")
        await pilot.pause()
        assert screen.circuit.elements[0].value == "100" and "β = 100" in drawing(screen)
        await pilot.click(**at(screen, (3, 0)), times=2)
        await pilot.pause()
        assert app.focused.id == "name" and not screen.query_one("#row-value").display
    run_circuit(steps)


def test_dragging_repaints_only_the_drawing(monkeypatch):
    """Si se vuelve a colocar o a pintar toda la pantalla, el arrastre va a tirones."""
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, *LOOP.elements)
        await pilot.mouse_down(**at(screen, (1.5, 3)))
        await pilot.hover(**at(screen, (1.5, 3.5)))
        full = []
        canvas, palette = screen.query_one(CircuitCanvas), screen.query_one(CircuitPalette)
        with monkeypatch.context() as patch:          # undo() quitaría también la configuración aislada
            patch.setattr(screen, "_refresh_layout", lambda *_, **__: full.append("layout"))
            for widget in (screen, canvas, palette, screen.query_one("#circuit-body")):
                refresh = widget.refresh
                patch.setattr(widget, "refresh", lambda *regions, _refresh=refresh, _widget=widget, **options: (
                    full.append(_widget) if not regions else None, _refresh(*regions, **options))[1])
            for y in (4, 4.5, 4):
                await pilot.hover(**at(screen, (1.5, y)))
            assert not full and not screen._selecting and screen.job == "move"
        await pilot.mouse_up(**at(screen, (1.5, 4)))
    run_circuit(steps)


# --- 6. Duplicar, y el pie ---

def test_duplicate_on_top_and_follow_the_mouse():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        await click(pilot, screen, (1, 0))
        await pilot.press("d")
        assert screen.job == "copy" and tone_at(app, screen, (1, 0), 5) == "dim"       # encima del original
        await pilot.hover(**at(screen, (1, 2)))
        assert "R₁" in drawing(screen) and "R₂" in drawing(screen)
        await pilot.click(**at(screen, (1, 2)))
        assert screen.circuit.elements == [R, R._replace(start=(0, 2), end=(2, 2), name="R_2")] and screen.picked == 1
        spot = keys_at(screen)["d"]                                 # y con un clic en el pie
        await pilot.click("#circuit-keys", offset=spot)
        assert screen.job == "copy"
        await pilot.hover(**at(screen, (-2, -2)))                  # viene cogida por el centro
        await pilot.click(**at(screen, (-2, -2)))
        assert screen.circuit.elements[2][1:4] == ((-3, -2), (-1, -2), "R_3")
        await pilot.press("d")
        await pilot.hover(**at(screen, (3, 3)))
        await pilot.click(**at(screen, (3, 3)), button=3)
        assert screen.job is None and len(screen.circuit.elements) == 3
    run_circuit(steps)


def keys_at(screen) -> dict:
    """Dónde está cada tecla del pie: {"g": (1, 0), ...}. Falla si alguna no se ve entera, salvo las menos usadas."""
    bar = screen.query_one("#circuit-keys", KeyBar)
    lines = [bar.render_line(y).text for y in range(bar.size.height)]
    found = {}
    for key, label, action in bar.keys:
        text = f"{key} {label}".strip()
        row = next((y for y, line in enumerate(lines) if text in line), None)
        if row is None and bar.action_of((key, label, action)) in bar.less_used:
            continue
        assert row is not None, (bar.size, text, lines)
        found[key] = lines[row].index(text) + 1, row
    return found


@pytest.mark.parametrize("width", [80, 100, 150])
def test_every_key_of_the_footer_is_seen_and_only_the_useful_ones(width):
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R, WIRE._replace(start=(-2, 2), end=(2, 2)), Device("npn", (-3, -1), 0, "Q_1"),
                         Device("node", (3, 1)))
        await pilot.press("tab", "o", "o", "ctrl+z")
        assert {"^s", "p", "^z", "b", "Esc"} <= set(keys_at(screen)) and not {"g", "l", "⌫"} & set(keys_at(screen))
        seen = []
        for picked in range(4):
            screen.choose({picked})
            screen.show()
            await pilot.pause()
            seen.append(set(keys_at(screen)))
        assert {"g", "G", "a", "d", "x", "o", "e"} <= seen[0] and "g" not in seen[1] | seen[3] and "g" in seen[2]
        await pilot.press("ctrl+a")
        assert {"g", "d", "⌫"} <= set(keys_at(screen)) and "x" not in keys_at(screen)
        await pilot.press("m")
        assert set(keys_at(screen)) == {"Enter", "Esc", "f", "+", "-"}
        await pilot.press("escape", "escape", "c")
        assert "l" in keys_at(screen)
        await pilot.press("r")
        assert {"g", "G", "a"} <= set(keys_at(screen)) and "^s" not in keys_at(screen)
        await pilot.press("a")
        assert set(keys_at(screen)) == {"Esc"}
    run_circuit(steps, size=(width, 40))


def test_the_keys_of_the_footer_can_be_clicked():
    async def steps(app, screen, pilot):
        await start_with(pilot, screen, R)
        await click(pilot, screen, (1, 0))
        await pilot.click("#circuit-keys", offset=keys_at(screen)["g"])
        assert screen.circuit.elements[0][1:3] == ((1, -1), (1, 1))
        await pilot.click("#circuit-keys", offset=keys_at(screen)["G"])
        assert screen.circuit.elements == [R]
        await pilot.press("G", "G", "g", "g")
        assert screen.circuit.elements == [R]
        await pilot.click("#circuit-keys", offset=keys_at(screen)["Enter"])
        assert app.focused.id == "name"
        await pilot.click("#circuit-keys", offset=keys_at(screen)["⌫"])
        assert not screen.circuit.elements and app.focused is screen.query_one(CircuitCanvas)
        assert not screen.query_one(CircuitProperties).display
        await pilot.click("#circuit-keys", offset=keys_at(screen)["^z"])
        assert screen.circuit.elements == [R]
    run_circuit(steps)


def test_every_element_has_its_key():
    async def steps(app, screen, pilot):
        for group in GROUPS.values():
            for kind, (_, _, key) in group.items():
                if key:                       # no hay letras para todos: los demás, con el buscador
                    await pilot.press(key)
                    assert screen.tool == kind
    run_circuit(steps)


# --- Todos los elementos ---

@pytest.mark.latex       # sin LaTeX hace todo menos compilar
def test_every_element_from_the_palette_is_saved_opened_and_compiled(tmp_path):
    kinds = [kind for kind in KINDS if kind != "wire"]

    async def steps(app, screen, pilot):
        await pilot.press("minus")
        for k, kind in enumerate(kinds):
            await pick(pilot, kind)
            await pilot.press(*["g"] * (k == 2))
            await click(pilot, screen, (3 * (k % 12) - 16, 3 * (k // 12) - 8))
        await pick(pilot, "wire")
        await drag(pilot, screen, (-3, 6.5), (5, 6.5))
        await pilot.press("escape")
        assert [e.kind for e in screen.circuit.elements] == [*kinds, "wire"]
        write_circuit(tmp_path / "todo.sxc", screen.circuit)
        assert read_circuit(tmp_path / "todo.sxc") == screen.circuit
        (tmp_path / "c.tex").write_text(circuit_latex(screen.circuit, document=True), encoding="utf-8")
    run_circuit(steps, size=(190, 50))
    if shutil.which("pdflatex"):
        result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "c.tex"], cwd=tmp_path,
                                stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        assert result.returncode == 0, result.stdout.decode("utf-8", "replace")[-800:]


@pytest.mark.parametrize("size", [(80, 24), (60, 20), (200, 60)])
def test_every_symbol_at_every_scale_and_angle(size):
    async def steps(app, screen, pilot):
        elements = [Device(kind, (3 * k, 0), 37 * k, f"X_{k}", "", k % 2 == 0) if row.terminals else
                    Branch(kind, (3 * k, 3), (3 * k + 2, 4), f"X_{k}", voltage="U", current="I")
                    for k, (kind, row) in enumerate(KINDS.items()) if kind != "wire"]
        await start_with(pilot, screen, *elements)
        for key in ("f", "plus", "minus", "minus", "minus", "minus", "tab", "g", "x", "o", "e", "a", "escape"):
            await pilot.press(key)
        assert "SVG" in app.export_screenshot().upper()
    run_circuit(steps, size)
