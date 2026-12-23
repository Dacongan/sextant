"""Tabla periódica: datos, sitio en la tabla y pantalla (tui/elements_view.py)."""

import asyncio

import pytest
from textual.widgets import Static, TextArea

from sextant.format import format_result
from sextant.modules.elements import all_elements, element, positions
from sextant.tui.app import SextantApp
from sextant.tui.elements_view import ElementsScreen, ElementTable


def test_iron():        # CIAAW, NIST y PubChem
    fe = element("Fe")
    assert (fe.Z, fe.name, fe.group, fe.period, fe.block) == (26, "Hierro", 8, 4, "d")
    assert fe.mass.to("g/mol").magnitude == 55.845
    assert fe.IE.to("eV").magnitude == pytest.approx(7.9025, abs=1e-4)
    assert fe.Tm.to("K").magnitude == 1811 and fe.rho.to("kg/m^3").magnitude == 7874


@pytest.mark.parametrize("name", ["Ni", "ni", "níquel", "NIQUEL", "28", 28])
def test_find_by_symbol_name_or_number(name):
    assert element(name).symbol == "Ni"


def test_unknown_element():
    with pytest.raises(ValueError, match="No hay ningún elemento"):
        element("Xx")


def test_radioactive_elements_have_mass_number():
    assert element("Tc").mass is None and element("Tc").mass_number == 98
    assert "[98]" in format_result(element("Tc"))
    assert all(e.mass is not None or e.mass_number for e in all_elements())


@pytest.mark.parametrize("wide, columns, rows", [(False, 18, 9), (True, 32, 7)])
def test_positions_have_no_collisions(wide, columns, rows):
    grid = positions(wide)
    assert len(grid) == 118 and {e.Z for e in grid.values()} == set(range(1, 119))
    assert all(0 <= r < rows and 0 <= c < columns for r, c in grid)


def test_known_places():
    normal = {e.symbol: place for place, e in positions().items()}
    wide = {e.symbol: place for place, e in positions(wide=True).items()}
    assert normal["H"] == (0, 0) and normal["He"] == (0, 17) and normal["Hf"] == (5, 3)
    assert normal["La"] == (7, 2) and normal["Lu"] == (7, 16) and normal["U"] == (8, 5)
    # Ampliada: Ba, La … Yb, Lu, Hf seguidos en la misma fila.
    assert [wide[s] for s in ("Ba", "La", "Yb", "Lu", "Hf")] == [
        (5, 1), (5, 2), (5, 15), (5, 16), (5, 17)]
    assert wide["Sc"] == (3, 16) and wide["Og"] == (6, 31)


def test_groups_by_known_columns():
    for group, symbols in {1: "H Li Na K Rb Cs Fr", 11: "Cu Ag Au Rg", 14: "C Si Ge Sn Pb Fl",
                           18: "He Ne Ar Kr Xe Rn Og"}.items():
        assert [e.symbol for e in all_elements() if e.group == group] == symbols.split()


def test_sources_and_missing_values_are_shown():
    text = format_result(element("Og"))
    assert text.count("Fuente (") == 3 and "—" in text


def test_cli():
    from typer.testing import CliRunner

    from sextant.cli import app

    assert "Hierro" in CliRunner().invoke(app, ["elements", "Fe"]).output
    assert CliRunner().invoke(app, ["elementos", "Xx"]).exit_code == 1


# --- Pantalla ---

def run_table(steps, size=(120, 44), theme="sextant"):
    async def test():
        app = SextantApp(elements=True, theme=theme)
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            assert isinstance(app.screen, ElementsScreen)
            await steps(app, app.screen.query_one(ElementTable), pilot)
    asyncio.run(test())


def data(app) -> str:
    return str(app.screen.query_one("#element-data", Static).render())


def test_move_type_and_expand():
    async def steps(app, table, pilot):
        assert table.element.symbol == "H"
        await pilot.press("f", "e")
        assert table.element.symbol == "Fe" and "Hierro" in data(app)
        await pilot.press("right")
        assert table.element.symbol == "Co"
        await pilot.press("down")
        assert table.element.symbol == "Rh"
        await pilot.press("space")
        assert table.wide and table.element.symbol == "Rh"
        await pilot.press("up")
        assert table.element.symbol == "Co"
    run_table(steps)


def test_click_and_send_to_the_sheet():
    async def steps(app, table, pilot):
        width, height = table.cell_size()
        await pilot.click(ElementTable, offset=(width * 7 + 1, height * 3))    # grupo 8, periodo 4
        assert table.element.symbol == "Fe"
        await pilot.press("enter")
        await pilot.press("escape")
        await pilot.pause()
        assert "= elemento('Fe')" in app.screen.query_one("SheetTab TextArea", TextArea).text
    run_table(steps)


@pytest.mark.parametrize("size", [(80, 24), (100, 30), (170, 50)])
@pytest.mark.parametrize("theme", ["sextant", "ansi-dark"])
def test_both_tables_fit(size, theme):
    async def steps(app, table, pilot):
        for wide in (False, True):
            assert table.wide is wide
            lines = table.render().plain.splitlines()
            assert max(map(len, lines[:-1])) <= size[0] - 2
            assert "Og" in "".join(lines)
            width, height = table.cell_size()       # cada símbolo, en su columna
            for (row, column), e in table.grid().items():
                line = lines[row * height + height - 1]
                assert line[column * width:column * width + 2].strip() == e.symbol
            await pilot.press("space")
    run_table(steps, size, theme)


def test_scroll_the_data_in_a_short_terminal():
    async def steps(app, table, pilot):
        box = app.screen.query_one("#element-box")
        await pilot.press("pagedown")
        assert box.scroll_y > 0 and app.focused is table
        await pilot.press("pageup")
        assert box.scroll_y == 0
    run_table(steps, (80, 24))
