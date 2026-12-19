import asyncio

import pytest

from textual.app import App
from textual.widgets import Input, Static, TabbedContent, Tabs, TextArea

from sextant.modules import odes, phasors
from sextant.tui.app import SextantApp
from sextant.tui.module_tab import FunctionForm, public_functions


def run(test):
    """Ejecuta una prueba asíncrona de Textual sin pytest-asyncio."""
    asyncio.run(test())


async def settle(pilot, app):
    """Espera a que la Hoja deje de recalcular (retardo de 0,3 s y el hilo)."""
    await pilot.pause(0.4)
    await app.workers.wait_for_complete()
    await pilot.pause()


def sheet_column(app) -> str:
    """Texto de la columna de resultados de la Hoja."""
    return str(app.query_one("#sheet-results", Static).render())


def test_tabs_exist():
    async def test():
        app = SextantApp()
        async with app.run_test():
            tabs = app.query_one(TabbedContent)
            labels = [str(tabs.get_tab(pane.id).label) for pane in tabs.query("TabPane")]
            assert labels == ["Hoja", "Termo", "Psicro"]

    run(test)


# --- Pestaña Hoja ---

def test_sheet_results_per_line_and_dependencies():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(120, 40)) as pilot:
            editor = app.query_one(TextArea)
            await pilot.pause()
            assert app.focused is editor
            await pilot.press(*"2+2")
            await settle(pilot, app)
            assert sheet_column(app).splitlines() == ["4"]
            editor.load_text('a = 2+2\nb = a*10 [bar]  "comentario"\n\n1/0\nans')
            await settle(pilot, app)
            column = sheet_column(app).splitlines()
            assert column[:2] == ["4", "40 bar"] and column[2] == ""
            assert "División por cero" in column[3] and column[4] == "40 bar"
            assert app.session["b"].to("bar").magnitude == 40
            # Si cambia a, se recalcula b.
            editor.replace("3", (0, 4), (0, 7))
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[1] == "30 bar"

    run(test)


def test_sheet_detail_shows_full_result_of_cursor_line():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(120, 45)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("e1 = agua(P=10 [bar], T=300 [C])\nsolve(x^2-2, x)")
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[0].startswith("Water · vapor sobrecalentado")
            editor.move_cursor((0, 0))
            await pilot.pause()
            detail = str(app.query_one("#sheet-detail-text", Static).render())
            assert "e1 =" in detail and "3051.6" in detail
            assert sheet_column(app).splitlines()[1] == "≈ [-1.4142, 1.4142]"

    run(test)


def test_sheet_save_and_open(tmp_path):
    async def test():
        path = tmp_path / "nueva.sx"
        app = SextantApp(path=str(path))   # aún no existe: se crea al guardar
        async with app.run_test(size=(120, 40)) as pilot:
            tab = app.query_one("SheetTab")
            await pilot.press(*"5*5", "ctrl+s")
            assert path.read_text() == "5*5\n"
            assert "●" not in str(app.query_one("#sheet-status").render())
            await pilot.press("enter", *"1+1", "f2")   # F2 ya no guarda: es Resolver
            assert path.read_text() == "5*5\n"
            await pilot.press("ctrl+s")
            assert path.read_text() == "5*5\n1+1\n"

            other = tmp_path / "otra.sx"
            other.write_text("P = 2 [bar]\nP [kPa]\n", encoding="utf-8")
            await pilot.press("ctrl+o")
            box = app.query_one("#sheet-file", Input)
            assert box.has_class("visible")
            box.value = str(other)
            await pilot.press("enter")
            await settle(pilot, app)
            assert tab.path == other and not box.has_class("visible")
            assert sheet_column(app).splitlines()[:2] == ["2 bar", "200 kPa"]

            await pilot.press("ctrl+o")
            app.query_one("#sheet-file", Input).value = str(tmp_path / "no-existe.sx")
            await pilot.press("enter")
            assert "No se pudo abrir" in str(app.query_one("#sheet-status").render())
            await pilot.press("escape")
            assert app.focused is app.query_one(TextArea)

    run(test)


def test_sheet_marks_solved_equations_and_ctrl_r_recalculates():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 40)) as pilot:
            tab = app.query_one("SheetTab")
            app.query_one(TextArea).load_text(
                "P_1 = 5 [bar]\nW_12 = 30 [kJ]\nP_1 * V_1 [m^3] = W_12\nP_1*V_2 = T_9")
            await pilot.press("ctrl+r")   # sin esperar el retardo
            await app.workers.wait_for_complete()
            await pilot.pause()
            column = sheet_column(app).splitlines()
            assert column[2] == "0.06 m³  ⚠ despejada V_1"
            assert "2 incógnitas (V_2, T_9)" in column[3]
            assert len(column) == 4   # un error largo no parte la línea: la columna sigue alineada
            app.query_one(TextArea).move_cursor((2, 0))
            await pilot.pause()
            assert "⚠ despejada V_1" in str(app.query_one("#sheet-detail-text").render())
            assert any(b.description == "▶ Resolver" for b in tab.BINDINGS)

    run(test)


def test_sheet_ctrl_r_solves_the_system_and_editing_goes_back_to_live():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("x + y = 3\nx - y = 1\nx ~ 5\nz = x*y\n0 <= y <= 10")
            await settle(pilot, app)
            column = sheet_column(app).splitlines()
            assert column[0] == column[1] == "⧗ sistema · Ctrl+R"
            assert column[2] == "~ 5  valor inicial"
            assert column[4] == "0 ≤ y ≤ 10  límites"

            await pilot.press("ctrl+r")
            await app.workers.wait_for_complete()
            await pilot.pause()
            column = sheet_column(app).splitlines()
            assert column[:2] == ["x = 2", "y = 1"]   # con su nombre: no es la de la izquierda
            assert column[3] == "2"
            assert column[4] == "0 ≤ y ≤ 10  límites  ✓ dentro"
            assert "✓ resuelto: 3 incógnitas" in str(app.query_one("#sheet-status").render())
            editor.move_cursor((0, 0))
            await pilot.pause()
            detail = str(app.query_one("#sheet-detail-text", Static).render())
            assert "resuelve x · bloque de 2 (x, y)" in detail
            assert "Solución del sistema" in detail and "z  =  2" in detail

            # Al editar, vuelve el modo en vivo.
            editor.insert("\n", (4, 12))
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[0] == "⧗ sistema · Ctrl+R"
            assert "Solución" not in str(app.query_one("#sheet-detail-text", Static).render())

            # Si no se puede resolver, la línea del error sale en rojo y el aviso abajo.
            editor.load_text("a = 1\nb = 1/0")
            await pilot.press("ctrl+r")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert sheet_column(app).splitlines()[1] == "✗ Línea 2: División por cero"
            assert "✗ Línea 2" in str(app.query_one("#sheet-status").render())

    run(test)


def test_sheet_opens_file_at_start(tmp_path):
    async def test():
        path = tmp_path / "ciclo.sx"
        path.write_text("m = 2\nm*3\n", encoding="utf-8")
        app = SextantApp(path=str(path))
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[:2] == ["2", "6"]

    run(test)


def test_public_functions_in_definition_order():
    names = [f.__name__ for f in public_functions(phasors)]
    assert names == ["polar", "rect", "par", "power", "roots"]


class FormApp(App):
    """App mínima con un solo formulario, como los que abrirá el menú Ctrl+F."""

    def __init__(self, func) -> None:
        super().__init__()
        self.func = func
        self.session: dict = {}

    def compose(self):
        yield FunctionForm(self.func)


def test_var_args_form_accepts_comma_list():
    async def test():
        app = FormApp(phasors.par)
        async with app.run_test() as pilot:
            form = app.query_one(FunctionForm)
            form.query_one(Input).value = "10, 10"
            form.calculate()
            await pilot.pause()
            assert str(form.query_one(".result", Static).render()) == "5"
            assert app.session["ans"] == 5

    run(test)


def test_str_params_take_raw_text():
    async def test():
        app = FormApp(odes.solve_ode)
        async with app.run_test() as pilot:
            form = app.query_one(FunctionForm)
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
            assert tabs.active == "thermo"
            await pilot.press("right")
            assert tabs.active == "psychro"
            await pilot.press("1", "enter")
            assert tabs.active == "hoja"
            assert app.focused is app.query_one(TextArea)
            await pilot.press("escape", "3", "down")
            assert tabs.active == "psychro"
            assert isinstance(app.focused, Input)

    run(test)


def test_numbers_in_inputs_do_not_switch_tabs():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.press("2", "3")
            assert app.query_one(TabbedContent).active == "hoja"
            assert app.query_one(TextArea).text == "23"

    run(test)


# --- Pestaña Termo ---

async def open_thermo(pilot, app):
    await pilot.press("escape", "2", "enter")
    await pilot.pause()
    assert app.query_one(TabbedContent).active == "thermo"


def test_thermo_tab_state_table_and_send_to_sheet():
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
            # Enter en la tabla escribe en la Hoja la llamada que reproduce el estado.
            table.focus()
            table.move_cursor(row=2, column=1)
            await pilot.press("enter")
            await settle(pilot, app)
            line = "e1 = estado('Water', P=10 [bar], T=300 [C])  \"Termo\""
            assert app.query_one(TextArea).text == line
            assert app.session["e1"].h.to("kJ/kg").magnitude == pytest.approx(3051.6, abs=0.1)
            await pilot.press("enter")   # el mismo estado no se repite
            assert app.query_one(TextArea).text == line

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
            assert app.query_one("ThermoTab").history == []

    run(test)


def test_thermo_tab_export_key_opens_viewer_with_file_box(tmp_path):
    from textual.widgets import DataTable

    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp(tab="thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            tab = app.query_one("ThermoTab")
            for a, b in [("P=10", "T=300"), ("P=0.1", "x=0.9")]:
                app.query_one("#prop1", Input).value = a
                app.query_one("#prop2", Input).value = b
                tab.calculate()
            app.query_one("#fluid", Input).value = "R134a"
            app.query_one("#prop1", Input).value = "T=0"
            app.query_one("#prop2", Input).value = ""
            tab.calculate()   # otro fluido: no entra en el diagrama del agua
            tab.show(tab.history[0])
            app.query_one("ThermoTab DataTable", DataTable).focus()
            await pilot.press("e")
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, PlotScreen)
            assert len(screen.plot.series[-1].xs) == 2 and "Water" in screen.plot.title
            box = screen.query_one(Input)
            assert box.has_focus and box.value == "ts.pdf"
            box.value = str(tmp_path / "ts.pdf")
            await pilot.press("enter")
            await pilot.pause()
            assert (tmp_path / "ts.pdf").exists()
            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, PlotScreen)

    run(test)


def test_thermo_tab_export_without_state_says_so():
    async def test():
        app = SextantApp(tab="thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            app.query_one("ThermoTab").action_export()
            await pilot.pause()
            assert "Calcula un estado" in str(app.query_one("#message").render())

    run(test)


# --- Pestaña Psicro ---

def test_psychro_tab_states_process_and_send_to_sheet():
    from textual.widgets import Checkbox, DataTable

    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.press("escape", "3", "enter")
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
            process = str(app.query_one("#psychro-process").render())
            assert "Proceso 1 → 2" in process and "SHF" in process
            for box in app.query(Checkbox):   # cambiar las líneas no rompe el dibujo
                box.value = not box.value
                await pilot.pause()
            table.focus()
            table.move_cursor(row=8, column=1)   # fila h
            # El nombre a2 ya está en uso en la hoja: se coge el siguiente libre.
            app.query_one(TextArea).load_text("a2 = 1")
            await pilot.press("enter")
            await settle(pilot, app)
            text = app.query_one(TextArea).text
            assert text == 'a2 = 1\na3 = aire(T=26, W=12 [g/kg])  "Psicro"'
            assert app.session["a3"].h.to("kJ/kg").magnitude == pytest.approx(56.73, abs=0.05)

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
            assert "84.55" in str(app.query_one("#psychro-title").render())
            table = app.query_one("PsychroTab DataTable")
            table.focus()
            await pilot.press("enter")
            await settle(pilot, app)
            assert "a1 = aire(T=25, HR=50, altitude=1500)" in app.query_one(TextArea).text
            assert app.session["a1"].P.to("kPa").magnitude == pytest.approx(84.56, abs=0.05)
            app.query_one("#air-pressure", Input).value = "Z=3"
            tab.calculate()
            await pilot.pause()
            assert "P=... o altitud" in str(app.query_one("#psychro-message").render())
            assert len(tab.history) == 1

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


def test_every_calculation_module_declares_a_menu_category():
    """Todo módulo con funciones públicas sale en el menú Ctrl+F, tenga pestaña o no."""
    import importlib
    import pkgutil

    import sextant.modules

    # Piezas internas, no funciones para el usuario: el formato de cada módulo,
    # las gráficas (se usan con plot(...) en la Hoja) y el registro de unidades.
    internal = {"plot", "units"}
    categories, orders = [], []
    for info in pkgutil.iter_modules(sextant.modules.__path__):
        if info.name.endswith("_format") or info.name in internal:
            continue
        module = importlib.import_module(f"sextant.modules.{info.name}")
        if public_functions(module):
            categories.append(module.CATEGORY)       # AttributeError si falta
            orders.append(module.CATEGORY_ORDER)
    assert set(categories) == {"Termodinámica", "Psicrometría", "Complejos", "Sistemas",
                               "Cálculo", "EDOs", "Estadística", "Naval"}
    assert len(set(categories)) == len(categories) and len(set(orders)) == len(orders)


def test_tabs_follow_tab_order():
    from sextant.tui.app import discover_modules, tab_id

    async def test():
        app = SextantApp()
        async with app.run_test():
            tabs = app.query_one(TabbedContent)
            ids = [pane.id for pane in tabs.query("TabPane")]
            labels = [str(tabs.get_tab(i).label) for i in ids]
            assert ids == ["hoja"] + [tab_id(m) for m in discover_modules()]
            assert labels == ["Hoja", "Termo", "Psicro"]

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
            assert {"Pestaña Hoja", "Pestaña Termo", "Pestaña Psicro"} <= set(titles)
            await pilot.press("ctrl+p")
            await pilot.pause()
            await pilot.press(*"Psicro")
            await pilot.pause(0.5)
            await pilot.press("enter")
            await pilot.pause()
            assert app.query_one(TabbedContent).active == "psychro"

    run(test)


def test_sheet_ctrl_g_opens_plot_viewer_and_turns_3d(tmp_path):
    from textual_plotext import PlotextPlot

    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp()
        async with app.run_test(size=(100, 40)) as pilot:
            app.query_one(TextArea).load_text("plot(x*y, (x, -1, 1), (y, -1, 1))")
            await settle(pilot, app)
            assert sheet_column(app) == "▸ gráfica 3D"
            assert "Gráfica 3D: x*y" in str(app.query_one("#sheet-detail-text").render())
            assert not isinstance(app.screen, PlotScreen)   # el visor no se abre solo
            await pilot.press("ctrl+g")
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, PlotScreen) and screen.view == (30, -60)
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
            app.query_one(TextArea).load_text("2+2\nplot(sin(x), (x, 0, 3))")
            await settle(pilot, app)
            await pilot.press("ctrl+g")   # el cursor está en 2+2: no es una gráfica
            assert "no es una gráfica" in str(app.query_one("#sheet-status").render())
            app.query_one(TextArea).move_cursor((1, 0))
            await pilot.press("ctrl+g")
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


def test_psychro_tab_export_key_uses_states_at_the_same_pressure():
    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp(tab="psychro")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            tab = app.query_one("PsychroTab")
            for a, b, where in [("T=30", "HR=50", ""), ("T=14", "HR=95", ""),
                                ("T=20", "HR=50", "altitud=1500")]:
                app.query_one("#air1", Input).value = a
                app.query_one("#air2", Input).value = b
                app.query_one("#air-pressure", Input).value = where
                tab.calculate()
            tab.show(tab.history[1])
            tab.action_export()
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, PlotScreen)
            assert len(screen.plot.series[-1].xs) == 2      # el de 1500 m no entra
            assert screen.query_one(Input).value == "carta.pdf"

    run(test)


def test_optional_params_placeholder():
    import inspect

    from sextant.modules import stats
    from sextant.tui.module_tab import _placeholder

    params = inspect.signature(stats.ci_mean).parameters.values()
    assert [_placeholder(p) for p in params][:3] == [
        "data  (list, opcional)", "conf  (float)", "sigma  (float, opcional)"]
