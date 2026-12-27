"""Tests de la pantalla de ingeniería naval (tui/naval_view.py)."""

import asyncio

import numpy as np
import pytest
from conftest import wait_drawing
from textual import events
from textual.widgets import Input, Static, TextArea
from textual_plotext import PlotextPlot

from sextant.modules import naval
from sextant.sheet import evaluate_sheet
from sextant.tui import lines_plan, naval_view, ship_render
from sextant.tui.app import SextantApp
from sextant.tui.naval_view import NavalScreen, ShipArea, ShipCanvas, TablesScreen

BARGE = [[5.0] * 5 for _ in range(5)]
SIDE, BOW, ABOVE = (0, -90), (0, 0), (90, 0)   # vistas: costado de estribor, proa y planta


def run_naval(steps, size=(150, 44), theme="sextant"):
    """Abre la pantalla naval y ejecuta steps(app, screen, pilot)."""
    async def test():
        app = SextantApp("naval", theme=theme)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, NavalScreen)
            await wait_drawing(pilot)
            await steps(app, screen, pilot)
    asyncio.run(test())


def text_of(screen, selector: str) -> str:
    return str(screen.query_one(selector, Static).render())


def drawing(screen) -> str:
    """Texto del dibujo que se ve: el del casco en 3D o el de la gráfica."""
    if naval_view.VIEWS[screen.shown] == "Curva de áreas":
        return screen.query_one(PlotextPlot).render().plain
    return "\n".join("".join(map(chr, row)) for row in screen.query_one(ShipCanvas).cells.chars)


def barge_scene(view, heel=0.0, cut=False, columns=80, rows=30):
    """Gabarra de 40 × 10 m, calado 2 m y puntal 4 m, a 1 m por punto."""
    hull = ship_render.mesh(naval.hull(BARGE, 10, 1, 2))
    return ship_render.scene(hull, view, heel, (20, 0, 2), 1.0, columns, rows, cut), hull


# --- Motor de dibujo ---

def test_camera_axes():
    right, up, eye = ship_render.camera((0, 180))
    assert right == pytest.approx([0, -1, 0], abs=1e-12)   # desde popa: estribor, a la derecha
    assert up == pytest.approx([0, 0, 1], abs=1e-12)
    assert eye == pytest.approx([-1, 0, 0], abs=1e-12)


def test_refine_keeps_the_points():
    fine = ship_render.refine(np.array([0.0, 1.0, 4.0]), 2)
    assert fine.tolist() == [0, 0.5, 1, 2.5, 4]


@pytest.mark.parametrize("view, width, height", [(SIDE, 40, 4), (BOW, 10, 4), (ABOVE, 40, 10)])
def test_silhouette_has_the_real_size(view, width, height):
    seen = np.isfinite(barge_scene(view)[0].depth)
    if view == ABOVE:   # en planta, la eslora va en vertical
        seen = seen.T
    assert abs(seen.any(axis=0).sum() - width) <= 1
    assert abs(seen.any(axis=1).sum() - height) <= 1
    assert seen[np.ix_(seen.any(axis=1), seen.any(axis=0))].all()   # sin huecos


def test_nearest_side_hides_the_other_and_the_cut_shows_it():
    # De costado, a 5 m de crujía hacia el observador; con el corte, la otra banda.
    assert np.nanmax(barge_scene(SIDE)[0].depth) == pytest.approx(5)
    cut = barge_scene(SIDE, cut=True)[0].depth
    assert cut.max() == pytest.approx(0, abs=0.6)   # quedan la media cubierta y el otro costado
    assert np.isfinite(cut).sum() == pytest.approx(160, abs=45)


def test_mesh_goes_through_the_offsets():
    ship = naval.hull([[0, 1, 2], [1, 3, 4], [0, 1, 1.5]], 5, 1, 1)
    points = {tuple(p.round(6)) for kind, side, line in ship_render.mesh(ship).lines
              if kind == "station" and side == 1 for p in line}
    for x, row in zip(ship.xs, ship.offsets):
        for z, y in zip(ship.zs, row):
            assert (x, y, z) in points


def test_paint_uses_the_colors_and_hides_lines_behind():
    s, hull = barge_scene(SIDE)
    behind = s.to_screen(np.array([[5, 4, 1], [35, 4, 1]]))   # detrás del costado de estribor
    for hidden in (True, False):
        cells = ship_render.paint(s, hull, (0, 0, 0), [(behind, 0x123456, hidden, 1)], sea=False)
        assert (cells.front == 0x123456).any() == (not hidden)
    wire = ship_render.paint(s, hull, (0, 0, 0), [], solid=False)
    assert (wire.back == ship_render.NONE).all() and (wire.chars == ord(" ")).all()


def test_blocks_draw_the_quarters():
    # Una celda (4 × 2 puntos) con la mitad de arriba clara, y otra con la diagonal.
    light, dark = [200.0] * 3, [0.0] * 3
    image = np.array([[light, light, light, dark]] * 2 + [[dark, dark, dark, light]] * 2)
    chars, front, back, _ = ship_render.blocks(image, 1, 2)
    assert "".join(map(chr, chars[0])) == "▀▚"
    assert front.tolist() == [[0xC8C8C8] * 2] and back.tolist() == [[0, 0]]


def test_a_curve_is_not_mixed_with_the_grid():
    paper = ship_render.sheet(4, 2)
    across = ([(0, 3, 0), (7, 3, 0)], 1, False, lines_plan.GRID)
    down = ([(2, 0, 0), (2, 7, 0)], 2, False, lines_plan.CURVE)
    cells = ship_render.paint(paper, lines=[across, down], solid=False)
    assert chr(cells.chars[0, 1]) == "⡇" and cells.front[0, 1] == 2   # solo la curva


# --- Plano de formas ---

@pytest.fixture(scope="module")
def example():
    rows = [[float(v) for v in line.split()] for line in naval_view.EXAMPLE.splitlines()]
    ship = naval.hull(rows, 8, 1.5, 6)
    return ship, naval.fair(ship)


def curves(view, family):
    return [(number, points) for kind, number, points, level in view.strokes
            if kind == family and level != lines_plan.GRID]


def test_the_three_views_agree(example):
    # Un punto de la longitudinal L1 (y = 2 m) debe estar también en la cuaderna y en la LA.
    ship, form = example
    assert lines_plan.distances(ship) == [2, 4, 6]
    buttock = dict(curves(lines_plan.profile(ship, form), "buttock"))[1]
    stations = curves(lines_plan.body(ship, form), "station")
    waterlines = dict(curves(lines_plan.plan(ship, form), "waterline"))
    for i in (2, 10):
        z = np.interp(ship.xs[i], *zip(*buttock))
        section = next(points for number, points in stations if number == i)
        side = np.interp(z, [p[1] for p in section], [abs(p[0]) for p in section])
        assert side == pytest.approx(2, abs=0.05)
    for j, points in waterlines.items():
        assert np.interp(ship.xs[9], *zip(*points[1:-1])) == pytest.approx(ship.offsets[9][j])


def test_body_plan_is_european(example):
    # Popa (cuadernas 0-5) a la izquierda, proa (7-12) a la derecha y la maestra a los dos lados.
    sides = {}
    for number, points in curves(lines_plan.body(*example), "station"):
        sides.setdefault(number, set()).add(np.sign(points[-1][0]))
    assert all(sides[i] == {-1} for i in range(6)) and all(sides[i] == {1} for i in range(7, 13))
    assert sides[6] == {-1, 1}


def test_zoom_does_not_cost_much_more():
    # Con mucho zoom solo se calcula el trozo que se ve (antes, la pantalla se atascaba).
    hull = ship_render.mesh(naval.hull(BARGE, 10, 1, 2))
    start = naval_view.perf_counter()
    for scale in (0.5, 0.05, 0.005):
        s = ship_render.scene(hull, (18, -50), 5, (20, 0, 2), scale, 300, 90)
        ship_render.paint(s, hull, (0, 0, 0), [(p, 1, True, 1) for _, p in s.lines])
    assert naval_view.perf_counter() - start < 3


# --- Pantalla ---

def test_opens_with_the_example_and_its_marks():
    async def steps(app, screen, pilot):
        assert "ESTABLE" in str(screen.query_one("#naval-table", Static).content.columns[0]._cells[0])
        for label in ("KM 7.10 m", "KG 6.00 m", "KB 3.34 m"):
            assert label in drawing(screen)
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(app.screen, NavalScreen)   # vuelve a la Hoja
    run_naval(steps)


def test_what_was_pending_when_it_is_closed_is_dropped():
    """Se sale justo después de teclear: el cálculo y el dibujo llegan con los paneles ya quitados."""
    async def steps(app, screen, pilot):
        app.pop_screen()
        await screen.remove_children()
        screen.calculate()
        for stale in (True, False):
            screen.stale = stale
            screen.attend()
    run_naval(steps)


async def settle(pilot):
    """Espera a que se atienda el dibujo pedido."""
    await pilot.pause(naval_view.GATHER * 3)
    await wait_drawing(pilot)


def test_keys_turn_heel_and_move_g():
    async def steps(app, screen, pilot):
        view = screen.view
        await pilot.press("right", "up")
        assert screen.view == (view[0] + 10, view[1] + 10)
        await pilot.press("r")
        assert screen.view == view
        await pilot.press("d", "d", "g")
        await settle(pilot)
        assert screen.stability.heel.magnitude == 2
        assert screen.stability.kg.magnitude == pytest.approx(6.1)
        assert screen.query_one("#kg", Input).value == "6.1"
        assert "GZ 0.0" in drawing(screen)
        screen.query_one("#kg", Input).value = "8"
        await pilot.pause(naval_view.DELAY + 0.2)
        assert screen.stability.state == "inestable"
    run_naval(steps)


def test_many_keys_make_few_drawings():
    async def steps(app, screen, pilot):
        await settle(pilot)
        count, draw = [], screen.draw
        screen.draw = lambda: (count.append(1), draw())
        view = screen.view
        for _ in range(30):
            screen.action_turn(0, 10)
            screen.action_zoom(0.9)
        await settle(pilot)
        # Uno; con el equipo cargado puede colarse alguno pendiente del arranque.
        assert 1 <= len(count) <= 3 and screen.view != view
    run_naval(steps)


def test_only_the_changed_rows_are_painted_again():
    async def steps(app, screen, pilot):
        await settle(pilot)
        canvas, painted = screen.query_one(ShipCanvas), []
        canvas.refresh = lambda *regions, **options: painted.append(regions)
        screen.draw()
        assert painted == []              # nada ha cambiado
        screen.action_nudge("kg", 1)
        screen.calculate()
        assert len(painted) == 1 and 0 < len(painted[0]) < 12
    run_naval(steps)


@pytest.mark.parametrize("theme", ["sextant", "ansi-dark"])
@pytest.mark.parametrize("size", [(150, 44), (100, 40), (80, 24), (60, 20)])
def test_every_view_draws_in_every_size(size, theme):
    async def steps(app, screen, pilot):
        await pilot.press("d")
        for key in "1234567":
            await pilot.press(key)
            await settle(pilot)
            assert drawing(screen).strip()
    run_naval(steps, size, theme)


def test_barge_from_any_side():
    async def steps(app, screen, pilot):
        screen.query_one("#offsets", TextArea).text = "5 5 5 5 5\n5 5 5 5 5\n5 5 5 5 5"
        screen.calculate()
        assert not screen.failed
        for screen.cut in (False, True):
            for elev in (-90, -30, 0, 40, 90):
                for azim in range(-180, 180, 45):
                    screen.view = (elev, azim)
                    screen.draw()
                    assert drawing(screen).strip()
    run_naval(steps)


def test_lines_plan_labels_and_highlight():
    async def steps(app, screen, pilot):
        await pilot.press("2")
        await settle(pilot)
        for text in ("LONGITUDINAL", "HORIZONTAL", "TRANSVERSAL", "L1", "12"):
            assert text in drawing(screen)
        await pilot.press("n", "n", "n")
        await settle(pilot)
        assert screen.station == 2
        assert "cuaderna 2: x = 16 m · semimanga 7.00 m" in text_of(screen, "#naval-title")
        await pilot.press("N", "N", "N")
        assert screen.station is None
    run_naval(steps, size=(190, 55))


def test_halves_keep_the_curves(example):
    ship, form = example
    whole = lines_plan.plan(ship, form)
    stern, bow = lines_plan.halves(whole, 48)
    assert (stern.width, bow.width) == ((0, 48), (48, 96))
    for piece in (stern, bow):
        xs = [x for *_, points, _ in piece.strokes for x, _ in points]
        assert min(xs) == piece.width[0] and max(xs) == piece.width[1]
    for number, points in curves(bow, "waterline"):   # en la maestra, la semimanga de la cartilla
        assert max(y for x, y in points if x == 48) == pytest.approx(ship.offsets[6][number])


def test_clip_cuts_a_line_that_leaves_and_comes_back():
    pieces = lines_plan.clip([(0, 0), (10, 10), (0, 20)], 0, 5)
    assert pieces == [[(0, 0), (5, 5)], [(5, 15), (0, 20)]]


@pytest.mark.parametrize("key", ["4", "5"])
def test_long_views_are_split_and_not_squashed(key):
    async def steps(app, screen, pilot):
        await pilot.press(key, "f")
        await settle(pilot)
        text = drawing(screen)
        assert "POPA" in text and "PROA" in text
        assert text.rstrip().splitlines()[-1].split() == ["6", "7", "8", "9", "10", "11", "12"]
        part = lines_plan.plan(screen.ship, screen.form)
        _, along, across = screen.strips(part)
        assert 1 <= along / across <= naval_view.STRETCH + 1e-9
    run_naval(steps, size=(190, 55))


def test_small_window_suggests_full_screen():
    async def steps(app, screen, pilot):
        await pilot.press("2")
        await settle(pilot)
        assert "pulsa f" in text_of(screen, "#naval-title")
        await pilot.press("f")
        await settle(pilot)
        assert "pulsa f" not in text_of(screen, "#naval-title")
    run_naval(steps, size=(100, 40))


def test_arrows_move_the_plans_and_f_hides_the_panels():
    async def steps(app, screen, pilot):
        await pilot.press("3")
        view, width = screen.view, screen.query_one(ShipCanvas).size.width
        await pilot.press("left", "up", "plus")
        assert screen.view == view and screen.pan == (naval_view.PAN, naval_view.PAN / 2)
        await pilot.press("r")
        assert screen.pan == (0, 0) and screen.zoom == 1
        await pilot.press("f")
        await settle(pilot)
        assert screen.query_one(ShipCanvas).size.width > width + 60
        assert drawing(screen).strip()
    run_naval(steps)


def test_heeled_section_fits_in_the_drawing():
    async def steps(app, screen, pilot):
        screen.query_one("#heel", Input).value = str(naval_view.MAX_HEEL)
        screen.calculate()
        await pilot.press("6")
        await settle(pilot)
        rows = drawing(screen).splitlines()
        assert not rows[0].strip() and not rows[-1].strip()
    run_naval(steps)


def test_sea_is_still_until_asked():
    async def steps(app, screen, pilot):
        await pilot.pause(naval_view.FRAME * 2)
        assert screen.phase == 0
        await pilot.press("m")
        await pilot.pause(naval_view.FRAME * 3)
        assert screen.phase > 0
        await pilot.press("m")
        await pilot.pause(naval_view.FRAME * 2)
        phase = screen.phase
        await pilot.pause(naval_view.FRAME * 2)
        assert screen.phase == phase
    run_naval(steps)


def test_mouse_turns_and_zooms():
    async def steps(app, screen, pilot):
        area = screen.query_one(ShipArea)
        (elev, azim), zoom = screen.view, screen.zoom
        x, y = area.region.center

        async def mouse(kind, dx=0, dy=0, button=1):
            """Un gesto del ratón, como llega de la terminal: por la app."""
            app.post_message(kind(None, x + dx, y + dy, dx, dy, button, False, False, False))
            await pilot.pause()

        await mouse(events.MouseMove, 10, 2, button=0)   # sin pulsar, no gira
        assert screen.view == (elev, azim)
        await mouse(events.MouseDown)
        assert app.mouse_captured is area
        await mouse(events.MouseMove, 10, 2)
        assert screen.view == (elev + 6, azim - 15)
        await mouse(events.MouseUp)
        assert app.mouse_captured is None
        await mouse(events.MouseScrollUp, button=0)
        assert screen.zoom < zoom
    run_naval(steps)


def test_wrong_data_says_so_and_hides_the_old_numbers():
    async def steps(app, screen, pilot):
        for name, value in (("hx", "3 kg"), ("kg", ""), ("heel", "95"), ("draft", "5")):
            box = screen.query_one(f"#{name}", Input)
            good, box.value = box.value, value
            screen.calculate()
            assert screen.failed and text_of(screen, "#naval-message").startswith("Error")
            assert text_of(screen, "#naval-table") == ""
            assert text_of(screen, "#naval-title") == naval_view.TITLE_ERROR
            box.value = good
        screen.query_one("#offsets", TextArea).text = "1 2\n3"
        screen.calculate()
        assert screen.failed
    run_naval(steps)


def test_tables_and_sending_to_the_sheet():
    async def steps(app, screen, pilot):
        await pilot.press("t")
        assert isinstance(app.screen, TablesScreen) and "mult." in app.screen.text
        await pilot.press("escape")
        await pilot.press("d", "h", "h")   # la segunda vez no repite las líneas
        text = app.screen_stack[0].query_one("SheetTab").editor.text
        assert [line.split(" =")[0] for line in text.strip().splitlines()] == ["Y1", "H1", "E1"]
        results = evaluate_sheet(text)[0]
        E = next(r.value for r in results if r.target == "E1")
        assert next(r.value for r in results if r.target == "H1").draft.magnitude == 6
        assert E.gz.magnitude == pytest.approx(screen.stability.gz.magnitude)
    run_naval(steps)


def test_offsets_can_be_a_sheet_variable():
    async def steps(app, screen, pilot):
        app.session["Y"] = BARGE   # 5 flotaciones cada 1.5 m: la última, a 6 m
        screen.query_one("#offsets", TextArea).text = "Y"
        screen.calculate()
        assert not screen.failed and screen.ship.beam == 10
    run_naval(steps)


def test_open_from_the_command_palette_only_once():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            assert "Ingeniería naval" in [
                command.title for command in app.get_system_commands(app.screen)]
            app.open_tool("naval")
            await pilot.pause()
            app.open_tool("naval")
            assert sum(isinstance(s, NavalScreen) for s in app.screen_stack) == 1
    asyncio.run(test())
