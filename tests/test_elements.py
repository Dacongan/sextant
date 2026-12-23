"""Tabla periódica: datos, sitio en la tabla y pantalla (tui/elements_view.py)."""

import asyncio

import pytest
from conftest import wait_until
from textual.widgets import Static, TextArea

from sextant.format import format_result
from sextant.modules.elements import (
    ORBITALS, all_elements, effective_charge, element, orbital_cloud, positions, subshells,
)
from sextant.tui.app import SextantApp
from sextant.tui.elements_view import ElementsScreen, ElementTable
from sextant.tui.orbital_view import OrbitalScreen, spins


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
                line = lines[row * height + (height > 1)]
                assert line[column * width:(column + 1) * width].strip() == e.symbol
            await pilot.press("space")
    run_table(steps, size, theme)


def test_scroll_the_data_in_a_short_terminal():
    async def steps(app, table, pilot):
        box = app.screen.query_one("#element-box")
        await wait_until(pilot, lambda: box.max_scroll_y > 0)
        await pilot.press("ctrl+n")
        await wait_until(pilot, lambda: box.scroll_y > 0)
        assert app.focused is table
        await pilot.press("pageup")
        await wait_until(pilot, lambda: box.scroll_y == 0)
    run_table(steps, (80, 24))


def test_the_table_is_bigger_than_the_data():
    async def steps(app, table, pilot):
        assert table.size.height > 1.5 * app.screen.query_one("#element-box").size.height
        await pilot.press("space")
        await pilot.pause()
        assert table.size.height > 1.5 * app.screen.query_one("#element-box").size.height
    run_table(steps)


# --- Orbitales ---

def test_every_configuration_adds_up_to_z():
    for e in all_elements():
        assert sum(count for *_, count in subshells(e)) == e.Z, e.symbol


def test_slater_charges_of_iron():     # 26 − (0.35 + 14·0.85 + 10) y 26 − (5·0.35 + 18)
    fe = element("Fe")
    assert effective_charge(fe, 4, 0) == pytest.approx(3.75)
    assert effective_charge(fe, 3, 2) == pytest.approx(6.25)
    assert effective_charge(element("H"), 1, 0) == 1


@pytest.mark.parametrize("n, l", [(1, 0), (2, 0), (2, 1), (3, 2), (4, 3)])
def test_cloud_mean_radius(n, l):
    """Media exacta de un átomo de un electrón: <r> = a₀·(3n² − l(l+1)) / 2Z"""
    import numpy as np

    for m, _ in ORBITALS[l]:
        points, sign = orbital_cloud(n, l, m, 2.0, 20000)
        assert len(points) == 20000 and set(sign) <= {-1, 0, 1}
        mean = np.linalg.norm(points, axis=1).mean()
        assert mean == pytest.approx(52.9177 * (3 * n * n - l * (l + 1)) / 4, rel=0.02)


def test_p_orbital_points_along_its_axis():
    import numpy as np

    for m, axis in ((1, 0), (-1, 1), (0, 2)):
        points, sign = orbital_cloud(2, 1, m, 1.0)
        assert np.argmax((points ** 2).mean(axis=0)) == axis
        assert np.all(np.sign(points[:, axis]) == np.sign(points[0, axis]) * sign * sign[0])


def test_hund():
    assert spins(2, 6) == ["↑↓", "↑ ", "↑ ", "↑ ", "↑ "]
    assert spins(1, 2) == ["↑ ", "↑ ", "  "]


@pytest.mark.parametrize("theme", ["sextant", "ansi-dark"])
def test_orbital_screen(theme):
    async def steps(app, table, pilot):
        await pilot.press("f", "e", "tab")
        await pilot.pause()
        screen = app.screen
        assert isinstance(screen, OrbitalScreen)
        await pilot.press("space")                  # quieto, para comparar dibujos
        picture = lambda: str(screen.query_one("#orbital", Static).render())
        assert "3d z²" in screen.query_one("#orbital").border_title
        first = picture()
        await pilot.press("right")
        assert picture() != first and "3d xz" in screen.query_one("#orbital").border_title
        await pilot.press("up")
        assert "4s" in screen.query_one("#orbital").border_title
        await pilot.press("escape")
        assert isinstance(app.screen, ElementsScreen)
    run_table(steps, theme=theme)


def test_masses_in_the_tiles():
    async def steps(app, table, pilot):
        text = table.render().plain
        assert "16.00" in text and "55.85" in text and "[98]" in text
        await pilot.press("space")          # en la ampliada no caben: ninguna
        assert "16.00" not in table.render().plain
    run_table(steps, (130, 44))
