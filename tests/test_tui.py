import asyncio

import pytest

from textual.widgets import Input, RichLog, Static, TabbedContent, Tabs

from sextant.modules import odes, phasors
from sextant.tui.app import SextantApp
from sextant.tui.module_tab import FunctionForm, public_functions


def run(test):
    """Ejecuta una prueba asíncrona de Textual sin pytest-asyncio."""
    asyncio.run(test())


def log_text(app) -> str:
    return "\n".join(line.text for line in app.query_one(RichLog).lines)


def test_tabs_exist():
    async def test():
        app = SextantApp()
        async with app.run_test():
            tabs = app.query_one(TabbedContent)
            labels = [str(tabs.get_tab(pane.id).label) for pane in tabs.query("TabPane")]
            assert labels[:3] == ["Calc", "Complejos", "Sistemas"]

    run(test)


def test_calc_shows_result_and_keeps_ans():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.press(*"2+2", "enter")
            await pilot.press(*"ans*10", "enter")
            await pilot.pause()
            text = log_text(app)
            assert "› 2+2\n4" in text
            assert "40" in text

    run(test)


def test_calc_error_is_shown():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.press(*"1/0", "enter")
            await pilot.pause()
            assert "División por cero" in log_text(app)

    run(test)


def test_calc_history_with_up_arrow():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.press(*"3*7", "enter", "up")
            assert app.query_one("CalcTab Input", Input).value == "3*7"

    run(test)


def test_public_functions_in_definition_order():
    names = [f.__name__ for f in public_functions(phasors)]
    assert names == ["polar", "rect", "par", "power", "roots"]


def test_var_args_form_accepts_comma_list():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.click("#--content-tab-phasors")
            await pilot.pause()
            assert app.query_one(TabbedContent).active == "phasors"
            form = next(f for f in app.query(FunctionForm) if f.func is phasors.par)
            form.query_one(Input).value = "10, 10"
            form.calculate()
            await pilot.pause()
            assert str(form.query_one(".result", Static).render()) == "5"
            assert app.session["ans"] == 5

    run(test)


def test_str_params_take_raw_text():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.click("#--content-tab-odes")
            await pilot.pause()
            form = next(f for f in app.query(FunctionForm) if f.func is odes.solve_ode)
            eq, ics = form.query(Input)
            eq.value = "y'' + 4*y = 0"
            ics.value = '"y(0)=1, y\'(0)=0"'
            form.calculate()
            await pilot.pause()
            assert not form.query_one(".result", Static).has_class("error")
            assert str(app.session["ans"]) == "Eq(y(x), cos(2*x))"

    run(test)


def test_keyboard_tab_navigation():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            tabs = app.query_one(TabbedContent)
            await pilot.press("escape")
            assert isinstance(app.focused, Tabs)
            await pilot.press("2")
            assert tabs.active == "phasors"
            await pilot.press("right")
            assert tabs.active == "systems"
            await pilot.press("1", "enter")
            assert tabs.active == "calc"
            assert app.focused is app.query_one("CalcTab Input")
            await pilot.press("escape", "3", "down")
            assert tabs.active == "systems"
            assert isinstance(app.focused, Input)

    run(test)


def test_numbers_in_inputs_do_not_switch_tabs():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.press("2", "3")
            assert app.query_one(TabbedContent).active == "calc"
            assert app.query_one("CalcTab Input", Input).value == "23"

    run(test)


# --- Pestaña Termo ---

async def open_thermo(pilot, app):
    await pilot.press("escape", "4", "enter")
    await pilot.pause()
    assert app.query_one(TabbedContent).active == "thermo"


def test_thermo_tab_state_table_and_session():
    from textual.widgets import DataTable

    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            await open_thermo(pilot, app)
            app.query_one("#prop1", Input).value = "P=10 bar"
            app.query_one("#prop2", Input).value = "T=300 C"
            app.query_one("#prop2", Input).focus()
            await pilot.press("enter")
            await pilot.pause()
            table = app.query_one("ThermoTab DataTable", DataTable)
            assert table.get_row("h")[1] == "3051.6"
            assert app.session["e1"].phase == "vapor sobrecalentado"
            # Enter en la celda del valor de h la envía a Calc como h1.
            table.focus()
            table.move_cursor(row=2, column=1)
            await pilot.press("enter")
            await pilot.pause()
            assert app.session["h1"].to("kJ/kg").magnitude == pytest.approx(3051.6, abs=0.1)

    run(test)


def test_thermo_tab_saturation_columns_and_diagrams():
    from textual.widgets import DataTable, RadioSet

    async def test():
        app = SextantApp(tab="thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            assert app.query_one(TabbedContent).active == "thermo"
            app.query_one("#fluid", Input).value = "R134a"
            app.query_one("#prop1", Input).value = "T=-10"
            tab = app.query_one("ThermoTab")
            tab.calculate()
            await pilot.pause()
            table = app.query_one("ThermoTab DataTable", DataTable)
            assert len(table.columns) == 5
            assert table.get_row("T")[1] == "-10"
            for index in range(4):   # cada diagrama se dibuja sin errores
                app.query_one(RadioSet).query("RadioButton")[index].value = True
                await pilot.pause()
                assert tab.diagram == ["T-s", "p-h", "P-v", "h-s"][index]
                assert "Error" not in str(app.query_one("#message").render())

    run(test)


def test_thermo_tab_shows_errors():
    async def test():
        app = SextantApp(tab="thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            app.query_one("#prop1", Input).value = "P 10"
            app.query_one("ThermoTab").calculate()
            await pilot.pause()
            assert "propiedad=valor" in str(app.query_one("#message").render())
            assert "e1" not in app.session

    run(test)


# --- Pestaña Psicro ---

def test_psychro_tab_states_process_and_send_to_calc():
    from textual.widgets import Checkbox, DataTable

    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.press("escape", "5", "enter")
            await pilot.pause()
            assert app.query_one(TabbedContent).active == "psychro"
            tab = app.query_one("PsychroTab")
            for a, b in [("T=19", "W=12 g/kg"), ("T=26", "W=12 g/kg")]:
                app.query_one("#air1", Input).value = a
                app.query_one("#air2", Input).value = b
                tab.calculate()
            await pilot.pause()
            table = app.query_one("PsychroTab DataTable", DataTable)
            assert table.get_row("T")[1] == "26"
            assert "a2" in app.session
            process = str(app.query_one("#psychro-process").render())
            assert "Proceso 1 → 2" in process and "SHF" in process
            for box in app.query(Checkbox):   # cambiar las líneas no rompe el dibujo
                box.value = not box.value
                await pilot.pause()
            table.focus()
            table.move_cursor(row=8, column=1)   # fila h
            await pilot.press("enter")
            await pilot.pause()
            assert app.session["h2"].to("kJ/kg").magnitude == pytest.approx(56.73, abs=0.05)

    run(test)


def test_psychro_tab_altitude_and_errors():
    async def test():
        app = SextantApp(tab="psychro")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            tab = app.query_one("PsychroTab")
            app.query_one("#air1", Input).value = "T=25"
            app.query_one("#air2", Input).value = "HR=50"
            app.query_one("#air-pressure", Input).value = "altitud=1500"
            tab.calculate()
            await pilot.pause()
            assert app.session["a1"].P.to("kPa").magnitude == pytest.approx(84.56, abs=0.05)
            app.query_one("#air-pressure", Input).value = "Z=3"
            tab.calculate()
            await pilot.pause()
            assert "P=... o altitud" in str(app.query_one("#psychro-message").render())
            assert "a2" not in app.session

    run(test)


def test_signature_is_shown():
    from sextant import SIGNATURE

    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 30)):
            assert str(app.query_one("#signature", Static).render()) == SIGNATURE

    run(test)


# --- Orden de las pestañas y paleta de comandos ---

def test_every_tab_module_declares_a_unique_tab_order():
    from sextant.tui.app import discover_modules

    modules = discover_modules()
    orders = [m.TAB_ORDER for m in modules]   # AttributeError si alguno no lo declara
    assert orders == sorted(orders) and len(set(orders)) == len(orders)


def test_tabs_follow_tab_order():
    from sextant.tui.app import discover_modules, tab_id

    async def test():
        app = SextantApp()
        async with app.run_test():
            tabs = app.query_one(TabbedContent)
            ids = [pane.id for pane in tabs.query("TabPane")]
            labels = [str(tabs.get_tab(i).label) for i in ids]
            assert ids == ["calc"] + [tab_id(m) for m in discover_modules()]
            assert labels[:5] == ["Calc", "Complejos", "Sistemas", "Termo", "Psicro"]

    run(test)


def test_number_keys_follow_tab_order():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            tabs = app.query_one(TabbedContent)
            panes = [pane.id for pane in tabs.query("TabPane")]
            for n in range(1, min(len(panes), 9) + 1):
                await pilot.press("escape", str(n))
                assert tabs.active == panes[n - 1]

    run(test)


def test_command_palette_has_one_entry_per_tab():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            titles = [c.title for c in app.get_system_commands(app.screen)]
            assert {"Pestaña Calc", "Pestaña Termo", "Pestaña Psicro"} <= set(titles)
            await pilot.press("ctrl+p")
            await pilot.pause()
            await pilot.press(*"Psicro")
            await pilot.pause(0.5)
            await pilot.press("enter")
            await pilot.pause()
            assert app.query_one(TabbedContent).active == "psychro"

    run(test)


def test_calc_opens_plot_viewer_and_turns_3d(tmp_path):
    from textual_plotext import PlotextPlot

    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp()
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.press(*"plot(x*y, (x, -1, 1), (y, -1, 1))", "enter")
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, PlotScreen) and screen.view == (30, -60)
            assert "Gráfica 3D: x*y" in log_text(app)
            assert screen.query_one(PlotextPlot)

            await pilot.press("left", "left", "up", "shift+right")
            assert screen.view == (40, -79)
            await pilot.press("r")
            assert screen.view == (30, -60)

            await pilot.press("down", "e")
            box = screen.query_one(Input)
            assert box.has_class("visible") and box.value == "grafica.pdf"
            box.value = str(tmp_path / "vista.svg")
            await pilot.press("enter")
            await pilot.pause()
            assert (tmp_path / "vista.svg").exists() and not box.has_class("visible")

            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, PlotScreen)

    run(test)


def test_plot_viewer_2d_ignores_turns_and_shows_export_errors():
    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp()
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.press(*"plot(sin(x), (x, 0, 3))", "enter")
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, PlotScreen) and screen.view is None
            await pilot.press("left", "e")
            box = screen.query_one(Input)
            box.value = "mal.jpg"
            await pilot.press("enter")
            await pilot.pause()
            assert "Formato" in str(screen.message) and box.has_class("visible")
            await pilot.press("escape", "escape")
            await pilot.pause()
            assert not isinstance(app.screen, PlotScreen)

    run(test)
