"""Pantalla de materiales (tui/materials_view.py)."""

import asyncio

import pytest
from conftest import wait_until
from textual.widgets import Button, Input, Select, TextArea, Tree

from sextant.modules import materials
from sextant.tui.app import SextantApp
from sextant.tui.material_filters import MaterialFilters, where_text
from sextant.tui.materials_view import ASHBY, CARD, CURVE, MaterialsScreen
from sextant.tui.plot_view import PlotScreen


@pytest.fixture(autouse=True)
def only_built_in_data(tmp_path, monkeypatch):
    monkeypatch.setattr(materials, "USER_DATA", tmp_path)


def run_screen(steps, size=(160, 48), theme="sextant"):
    async def test():
        app = SextantApp(materials=True, theme=theme)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, MaterialsScreen)
            await steps(app, app.screen, pilot)
    asyncio.run(test())


def test_all_families_at_start():
    async def steps(app, screen, pilot):
        labels = [str(node.label) for node in screen.query_one(Tree).root.children]
        assert labels[0] == "Acero (29)" and "Compuesto (39)" in labels
        assert screen.group.family == "Acero"
    run_screen(steps)


def test_search_move_and_send_to_the_sheet():
    async def steps(app, screen, pilot):
        await pilot.press(*"as4/35")
        await pilot.pause()
        tree = screen.query_one(Tree)
        assert tree.cursor_node.data is screen.group and "AS4" in screen.group.alloy
        before = screen.group
        await pilot.press("down")
        await pilot.pause()
        assert screen.group is not before and tree.cursor_node.data is screen.group
        row = screen.row
        await pilot.press("enter", "escape")
        await pilot.pause()
        text = app.screen.query_one("SheetTab TextArea", TextArea).text
        assert f"m1 = material('{row['alloy']} {row['temper']}'" in text
    run_screen(steps)


def test_variants_change_the_card_and_the_call():
    async def steps(app, screen, pilot):
        await pilot.press(*"hitex")
        await pilot.pause()
        first = screen.row
        assert (first["direction"], first["wet"], first["basis"]) == ("1", "no", "media")
        await pilot.press("tab")
        assert screen.row is not first
        await pilot.press("shift+tab")
        assert screen.row is first
    run_screen(steps)


def test_enter_folds_a_family():
    async def steps(app, screen, pilot):
        await pilot.press("up")
        await pilot.pause()
        node = screen.query_one(Tree).cursor_node
        assert node.data is None and node.is_expanded
        await pilot.press("enter")
        await pilot.pause()
        assert not node.is_expanded
    run_screen(steps)


def test_filter_and_half_written_filter():
    async def steps(app, screen, pilot):
        search = screen.query_one("#mat-search")
        search.value = "rho<3000 and Sy>500"
        await pilot.pause()
        assert screen.group.usual["Sy"] > 500 and not screen.query_one("#mat-message").display
        kept = screen.group
        search.value = "rho<3000 and Sy>"
        await pilot.pause()
        assert screen.query_one("#mat-message").display and screen.group is kept
        search.value = "adamantium"
        await pilot.pause()
        assert "adamantium" in str(screen.query_one("#mat-message").render())
        await pilot.press("enter")      # sin lista, no falla
    run_screen(steps)


@pytest.mark.parametrize("size, views", [((160, 48), ASHBY), ((110, 40), [ASHBY[0], CURVE, *ASHBY[1:]]),
                                         ((80, 24), [CARD, ASHBY[0], CURVE, *ASHBY[1:]])])
@pytest.mark.parametrize("theme", ["sextant", "ansi-dark"])
def test_views_fit_the_terminal(size, views, theme):
    async def steps(app, screen, pilot):
        assert screen.views() == views
        for view in views:
            await pilot.pause()
            assert screen.query_one("#mat-card").display == (CARD not in views or view == CARD)
            assert screen.query_one("#mat-ashby").display == (view in ASHBY)
            shown = view == CURVE or size[0] == 160
            assert screen.query_one("#mat-curve").display == shown
            await pilot.press("ctrl+t")
        assert screen.view == 0
    run_screen(steps, size, theme)


def test_enlarge_and_missing_data():
    async def steps(app, screen, pilot):
        await pilot.press("ctrl+y")
        await pilot.pause()
        assert isinstance(app.screen, PlotScreen)
        await pilot.press("escape")
        await pilot.pause()
        await pilot.press(*"t700s")     # solo tiene cortante interlaminar: ni curva ni punto
        await pilot.pause()
        assert screen.group.alloy.startswith("T700S")
        await pilot.press("ctrl+y")
        await pilot.pause()
        assert app.screen is screen
        assert "no tiene los datos" in str(screen.query_one("#mat-curve").border_title)
    run_screen(steps)


def test_more_data_and_enlarge_what_is_shown():
    async def steps(app, screen, pilot):
        box = screen.query_one("#mat-card")
        await wait_until(pilot, lambda: box.max_scroll_y > 0)
        for _ in range(20):             # baja hasta el final y vuelve arriba
            before = box.scroll_y
            await pilot.press("ctrl+n")
            await wait_until(pilot, lambda: box.scroll_y != before)
            if box.scroll_y == 0:
                break
        assert before == box.max_scroll_y
        await pilot.press("ctrl+t", "ctrl+t")
        assert screen.views()[screen.view] == CURVE
        await pilot.press("ctrl+g")
        await pilot.pause()
        assert app.screen.plot.labels == ("ε [%]", "σ [MPa]")
    run_screen(steps, (80, 24))


# --- Panel de filtros (Ctrl+F) ---

def test_the_filter_text():
    assert where_text({}) == ""
    assert where_text({"load": "200", "safety": "1,5", "sea": "sea>=3", "rho-max": "8500",
                       "family": "family=='Titanio'"}) == (
        "family=='Titanio' and sea>=3 and St>=300 and rho<=8500")
    with pytest.raises(ValueError, match="no es un número"):
        where_text({"E-min": "mucho"})


@pytest.mark.parametrize("size", [(160, 48), (80, 24)])
def test_filter_panel_writes_the_search(size):
    async def steps(app, screen, pilot):
        await pilot.press("ctrl+f")
        await wait_until(pilot, lambda: isinstance(app.screen, MaterialFilters)
                         and app.focused is not None and app.focused.id == "f-load")
        panel = app.screen
        await pilot.press(*"200", "tab", *"1.5")
        panel.query_one("#f-sea", Select).value = "sea>=3"
        button = panel.query_one("#filters-show", Button)
        expected = len(materials.browse("sea>=3 and St>=300"))
        await wait_until(pilot, lambda: str(button.label).startswith(f"Ver {expected} de"))
        await pilot.press("enter")
        await wait_until(pilot, lambda: app.screen is screen and screen.where)
        assert screen.query_one("#mat-search", Input).value == "sea>=3 and St>=300"
        assert f"{expected} de" in screen.query_one("#mat-left").border_title
        assert all(row["St"] >= 300 for row in [screen.group.usual])
        # Al volver a abrirlo sigue lo escrito; Ctrl+L lo borra.
        await pilot.press("ctrl+f")
        await wait_until(pilot, lambda: isinstance(app.screen, MaterialFilters)
                         and len(app.screen.query("#f-load")) == 1)
        assert app.screen.query_one("#f-load", Input).value == "200"
        await pilot.press("ctrl+l")
        await wait_until(pilot, lambda: app.screen.read() == {})
    run_screen(steps, size)


def test_filter_panel_without_results_or_with_a_typo():
    async def steps(app, screen, pilot):
        await pilot.press("ctrl+f")
        await wait_until(pilot, lambda: isinstance(app.screen, MaterialFilters)
                         and app.focused is not None and app.focused.id == "f-load")
        button = app.screen.query_one("#filters-show", Button)
        for text in ("99999", "abc"):
            app.screen.query_one("#f-load", Input).value = text
            await wait_until(pilot, lambda: button.disabled)
            await pilot.press("enter")
            assert isinstance(app.screen, MaterialFilters)      # no hay nada que enseñar
            app.screen.query_one("#f-load", Input).value = ""
            await wait_until(pilot, lambda: not button.disabled)
        await pilot.press("escape")
        await wait_until(pilot, lambda: app.screen is screen)
        assert screen.query_one("#mat-search", Input).value == ""
    run_screen(steps)


def test_filtered_materials_stand_out_in_the_chart():
    plot = materials.highlight(materials.material("Ti-6Al-4V Annealed").row, "E-rho", "sea>=5")
    others, passing, chosen = plot.series
    assert passing.label == "Cumplen el filtro" and len(passing.xs) == len(materials.browse("sea>=5"))
    assert len(others.xs) > 300 and len(chosen.xs) == 1
