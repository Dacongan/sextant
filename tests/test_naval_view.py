"""Tests de la pantalla de ingeniería naval (tui/naval_view.py)."""

import asyncio

import pytest
from textual.widgets import Input, Static, TextArea

from sextant.modules import naval
from sextant.sheet import evaluate_sheet
from sextant.tui import naval_view
from sextant.tui.app import SextantApp
from sextant.tui.naval_view import (EXAMPLE, NavalScreen, ShipPlot, TablesScreen, box_faces, hide,
                                    hull_faces, project, sea_points, silhouette, visible_edges)

BARGE = [[5.0] * 3 for _ in range(5)]


def run_naval(steps, size=(150, 44), theme="sextant"):
    """Abre la pantalla naval y ejecuta steps(app, screen, pilot)."""
    async def test():
        app = SextantApp(naval=True, theme=theme)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, NavalScreen)
            await steps(app, screen, pilot)
    asyncio.run(test())


def text_of(screen, selector: str) -> str:
    return str(screen.query_one(selector, Static).render())


def drawing(screen) -> str:
    return screen.query_one(ShipPlot).render().plain


# --- Geometría del dibujo ---

def test_example_is_the_wigley_hull():
    # ∇ = 4/9·L·B·T y KB = 5/8·T, exactos en el casco de Wigley.
    rows = [[float(v) for v in line.split()] for line in EXAMPLE.splitlines()]
    H = naval.hydrostatics(rows, 10, 1.25)
    assert H.volume.magnitude == pytest.approx(4 / 9 * 80 * 12 * 5, rel=1e-3)
    assert H.kb.magnitude == pytest.approx(5 / 8 * 5, rel=1e-3)


def test_project_views():
    assert project((0, -1, 0), (0, 180)) == pytest.approx((1, 0))    # desde popa: estribor, derecha
    assert project((0, 0, 1), (0, 37)) == pytest.approx((0, 1))


@pytest.mark.parametrize("view, faces", [((20, -55), 3), ((0, 0), 1), ((90, 0), 1), ((-20, 45), 2)])
def test_only_the_faces_towards_the_viewer_are_seen(view, faces):
    box = box_faces(0, 2, 1, 0, 1)
    seen = [f for f in box if visible_edges([f], lambda p: project(p, view))]
    assert len(seen) == faces


def test_hull_faces_look_outwards():
    # De costado se ve solo un costado; desde proa, el espejo de una gabarra.
    wet, dry = hull_faces(naval.hull(BARGE, 10, 1, freeboard=1))
    for azim, sign in ((-90, -1), (90, 1)):
        seen = [f for f in wet + dry if visible_edges([f], lambda p: project(p, (0, azim)))]
        assert seen and all(sign * y > 0 for face in seen for _, y, _ in face)
    seen = [f for f in wet + dry if visible_edges([f], lambda p: project(p, (0, 0)))]
    assert len(seen) == 2 and all(x == 40 for face in seen for x, *_ in face)


def test_hidden_points_and_sea_stay_out_of_the_hull():
    square = silhouette([(0, 0), (2, 0), (2, 2), (0, 2), (1, 1)])
    assert len(square) == 4
    assert hide([(1, 1), (3, 1)], square) == [(3, 1)]
    ship = naval.hull(BARGE, 10, 1)
    assert all(not (0 <= x < 40 and abs(y) < 5) for x, y, _ in sea_points(ship, 1.0))


# --- Pantalla ---

def test_opens_with_the_example_and_its_marks():
    async def steps(app, screen, pilot):
        assert "ESTABLE" in str(screen.query_one("#naval-table", Static).content.columns[0]._cells[0])
        for label in ("KM =", "KG =", "KB ="):
            assert label in drawing(screen)
        await pilot.press("escape")
        await pilot.pause()
        assert not isinstance(app.screen, NavalScreen)   # vuelve a la Hoja
    run_naval(steps)


def test_keys_turn_heel_and_move_g():
    async def steps(app, screen, pilot):
        view = screen.view
        await pilot.press("right", "up")
        assert screen.view == (view[0] + 10, view[1] + 10)
        await pilot.press("r")
        assert screen.view == view
        await pilot.press("d", "d", "g")
        assert screen.stability.heel.magnitude == 2
        assert screen.stability.kg.magnitude == pytest.approx(4.7)
        assert screen.query_one("#kg", Input).value == "4.7"
        assert "GZ =" in drawing(screen)
        screen.query_one("#kg", Input).value = "7"
        await pilot.pause(naval_view.DELAY + 0.2)
        assert screen.stability.state == "inestable"
    run_naval(steps)


@pytest.mark.parametrize("theme", ["sextant", "ansi-dark"])
@pytest.mark.parametrize("size", [(150, 44), (100, 40), (80, 24), (60, 20)])
def test_every_view_draws_in_every_size(size, theme):
    async def steps(app, screen, pilot):
        await pilot.press("d")
        for key in "12345":
            await pilot.press(key)
            assert drawing(screen).strip()
    run_naval(steps, size, theme)


def test_barge_from_any_side():
    async def steps(app, screen, pilot):
        screen.query_one("#offsets", TextArea).text = "5 5 5\n5 5 5\n5 5 5"
        screen.calculate()
        assert not screen.failed
        for elev in (-90, -30, 0, 40, 90):
            for azim in range(-180, 180, 45):
                screen.view = (elev, azim)
                screen.draw()
                assert drawing(screen).strip()
    run_naval(steps)


def test_sea_moves_and_stops():
    async def steps(app, screen, pilot):
        phase = screen.phase
        screen.tick()
        assert screen.phase > phase
        await pilot.press("m")
        phase = screen.phase
        screen.tick()
        assert screen.phase == phase
    run_naval(steps)


def test_wrong_data_says_so_and_hides_the_old_numbers():
    async def steps(app, screen, pilot):
        for name, value in (("hx", "3 kg"), ("kg", ""), ("heel", "95")):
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
        assert E.gz.magnitude == pytest.approx(screen.stability.gz.magnitude)
    run_naval(steps)


def test_offsets_can_be_a_sheet_variable():
    async def steps(app, screen, pilot):
        app.session["Y"] = BARGE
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
            app.open_naval()
            await pilot.pause()
            app.open_naval()
            assert sum(isinstance(s, NavalScreen) for s in app.screen_stack) == 1
    asyncio.run(test())
