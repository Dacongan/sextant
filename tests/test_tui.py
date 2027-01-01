import asyncio

import pytest
from conftest import wait_until

from textual.app import App
from textual.widgets import (
    Input, OptionList, Select, Static, TextArea,
)

from sextant import __version__
from sextant.modules import calculus, odes, phasors
from sextant.tui.app import TOOLS, SextantApp
from sextant.tui.module_tab import Datum, FunctionForm, public_functions


def run(test):
    """Ejecuta una prueba asíncrona de Textual sin pytest-asyncio."""
    asyncio.run(test())


async def settle(pilot, app):
    """Espera a que la Hoja deje de recalcular (retardo de 0,3 s y el hilo)."""
    await pilot.pause(0.4)
    await app.workers.wait_for_complete()
    await pilot.pause()


async def started(pilot, app):
    """Espera a que la app arranque: al abrir en Termodinámica o Psicrometría pone el foco en la
    primera casilla tras el primer refresco, que en Windows puede tardar."""
    await wait_until(pilot, lambda: isinstance(app.focused, Input))


def sheet_column(app) -> str:
    """Texto de la columna de resultados de la Hoja."""
    return str(app.query_one("#sheet-results", Static).render())


# --- La Hoja ---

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
            assert column[:2] == ["a = 4", "b = 40 bar"] and column[2] == ""
            assert "División por cero" in column[3] and column[4] == "40 bar"
            assert app.session["b"].to("bar").magnitude == 40
            # Si cambia a, se recalcula b.
            editor.replace("3", (0, 4), (0, 7))
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[1] == "b = 30 bar"

    run(test)


def test_sheet_detail_shows_full_result_of_cursor_line():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(120, 45)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("e1 = agua(P=10 [bar], T=300 [C])\nsolve(x^2-2, x)")
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[0].startswith("e1 = Water · vapor sobrecalentado")
            editor.move_cursor((0, 0))
            await pilot.pause()
            detail = str(app.query_one("#sheet-detail-text", Static).render())
            assert "e1 =" in detail and "3051.6" in detail
            assert sheet_column(app).splitlines()[1] == "≈ [-1.4142, 1.4142]"

    run(test)


def test_sheet_warns_on_newer_format_at_start(tmp_path):
    async def test():
        path = tmp_path / "futura.sx"
        path.write_text("// sx-format: 4 · Sextant 9.0.0\na = 1\n", encoding="utf-8")
        app = SextantApp(path=str(path))
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, app)
            assert app.query_one(TextArea).text == "a = 1\n"
            assert "usa el formato 4" in str(app.query_one("#sheet-status").render())

    run(test)


def test_sheet_does_not_crash_on_a_non_utf8_file_at_start(tmp_path):
    async def test():
        path = tmp_path / "latin1.sx"
        path.write_bytes("T = 20 [°C]\n".encode("latin-1"))
        app = SextantApp(path=str(path))
        async with app.run_test(size=(120, 40)) as pilot:
            await settle(pilot, app)
            tab = app.query_one("SheetTab")
            assert app.query_one(TextArea).text == ""
            assert "No se pudo abrir" in str(app.query_one("#sheet-status").render())
            assert tab.path is None   # guardar pide un nombre y no pisa el archivo
        assert path.read_bytes() == "T = 20 [°C]\n".encode("latin-1")

    run(test)


def test_sheet_save_and_open(tmp_path):
    async def test():
        path = tmp_path / "nueva.sx"
        app = SextantApp(path=str(path))   # aún no existe: se crea al guardar
        async with app.run_test(size=(120, 40)) as pilot:
            tab = app.query_one("SheetTab")
            await pilot.press(*"5*5", "ctrl+s")
            header = f"// sx-format: 1 · Sextant {__version__}\n"
            assert path.read_text(encoding="utf-8") == header + "5*5\n"
            assert "●" not in str(app.query_one("#sheet-status").render())
            await pilot.press("enter", *"1+1", "f2")   # F2 ya no guarda: es Resolver
            assert path.read_text(encoding="utf-8") == header + "5*5\n"
            await pilot.press("ctrl+s")
            assert path.read_text(encoding="utf-8") == header + "5*5\n1+1\n"

            other = tmp_path / "otra.sx"
            other.write_text("P = 2 [bar]\nP [kPa]\n", encoding="utf-8")
            await pilot.press("ctrl+o")
            box = app.query_one("#sheet-file", Input)
            assert box.has_class("visible")
            box.value = str(other)
            await pilot.press("enter")
            await settle(pilot, app)
            assert tab.path == other and not box.has_class("visible")
            assert sheet_column(app).splitlines()[:2] == ["P = 2 bar", "200 kPa"]

            await pilot.press("ctrl+o")
            app.query_one("#sheet-file", Input).value = str(tmp_path / "no-existe.sx")
            await pilot.press("enter")
            assert "No se pudo abrir" in str(app.query_one("#sheet-status").render())
            await pilot.press("escape")
            assert app.focused is app.query_one(TextArea)

            newer = tmp_path / "nueva-version.sx"
            newer.write_text("// sx-format: 4 · Sextant 9.0.0\na = 1\n", encoding="utf-8")
            await pilot.press("ctrl+o")
            app.query_one("#sheet-file", Input).value = str(newer)
            await pilot.press("enter")
            await settle(pilot, app)
            assert app.query_one(TextArea).text == "a = 1\n"   # la cabecera no se ve
            assert "usa el formato 4" in str(app.query_one("#sheet-status").render())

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
            assert column[2] == "V₁ = 0.06 m³  ⚠ despejada"
            assert "2 incógnitas (V_2, T_9)" in column[3]
            assert len(column) == 4   # un error largo no parte la línea: la columna sigue alineada
            app.query_one(TextArea).move_cursor((2, 0))
            await pilot.pause()
            assert "⚠ despejada V₁" in str(app.query_one("#sheet-detail-text").render())
            assert any(b.description == "▶ Resolver" for b in tab.BINDINGS)

    run(test)


def test_sheet_uncertainty_column_and_contributions():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("V = 230 ± 2 [V]\nR_1 = 50 +/- 1 [ohm]\nP = V^2/R_1 [W]\nZ = rect(V, 30)")
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[:3] == ["V = 230 ± 2 V", "R₁ = 50 ± 1 Ω",
                                                          "P = 1060 ± 30 W"]

            def detail():
                return str(app.query_one("#sheet-detail-text", Static).render())

            editor.move_cursor((2, 0))
            await pilot.pause()
            assert "P = 1060 ± 30 W" in detail() and "Lo que aporta cada dato" in detail()
            assert "R₁   ± 20 W    57 %" in detail() and "V    ± 20 W    43 %" in detail()
            editor.move_cursor((0, 0))      # un dato no se aporta a sí mismo
            await pilot.pause()
            assert "Lo que aporta" not in detail()
            app.change_digits(2)
            await settle(pilot, app)
            assert sheet_column(app).splitlines()[2] == "P = 1058 ± 28 W"
            app.change_digits(1)
            await settle(pilot, app)
            editor.move_cursor((3, 0))
            await pilot.pause()
            assert "pide uno, como e1.h o abs(Z)" in detail()
            titles = lambda: [command.title for command in app.get_system_commands(app.screen)]
            assert "Gráficas con coma decimal" in titles()
            app.change_decimal(",")
            assert "Gráficas con punto decimal" in titles() and "Gráficas con coma decimal" not in titles()

            await pilot.press("ctrl+r")
            await app.workers.wait_for_complete()
            await pilot.pause()
            assert sheet_column(app).splitlines()[2] == "P = 1060 ± 30 W"
            assert "P   =  1060 ± 30 W" in detail()

    run(test)


def test_sheet_letter_subscripts_are_dim():
    # W_neto: W con «neto» a tamaño normal y en tenue; los números en subíndice Unicode
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 40)) as pilot:
            app.query_one(TextArea).load_text("W_neto = 3 [kW]\nT_1 = 300 [K]")
            await settle(pilot, app)
            column = app.query_one("#sheet-results", Static).render()
            first, second = column.plain.splitlines()
            assert first == "Wneto = 3 kW" and second == "T₁ = 300 K"
            dim = [column.plain[span.start:span.end] for span in column.spans
                   if "dim" in str(span.style)]
            assert dim == ["neto"]
            assert "Wneto =" in str(app.query_one("#sheet-detail-text").render())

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
            assert column[3] == "z = 2"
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
            assert sheet_column(app).splitlines()[:2] == ["m = 2", "6"]

    run(test)


def test_public_functions_in_definition_order():
    names = [f.__name__ for f in public_functions(phasors)]
    assert names == ["polar", "rect", "par", "power", "roots"]


class FormApp(App):
    """App mínima con un solo formulario del menú Ctrl+F."""

    def __init__(self, form) -> None:
        super().__init__()
        self.form = form
        self.session: dict = {}
        self.chosen = []

    def compose(self):
        yield self.form

    def on_sheet_form_chosen(self, event) -> None:
        self.chosen.append((event.prefix, event.call))


def preview_text(app) -> str:
    return str(app.screen.query_one(".preview", Static).render())


async def wait_preview(pilot, app):
    await pilot.pause(0.4)
    await app.workers.wait_for_complete()
    await pilot.pause()


def test_var_args_form_accepts_comma_list_and_previews():
    async def test():
        app = FormApp(FunctionForm("par", phasors.par))
        async with app.run_test() as pilot:
            app.query_one(Input).value = "10, 10"
            await wait_preview(pilot, app)
            assert preview_text(app) == "5"
            assert "ans" not in app.session   # la vista previa no cambia la sesión
            await pilot.press("enter")
            assert app.chosen == [("r", "par(10, 10)")]

    run(test)


def test_form_preview_uses_session_variables_and_shows_errors():
    async def test():
        app = FormApp(FunctionForm("pol", phasors.polar))
        async with app.run_test() as pilot:
            app.session["Z"] = 3 + 4j
            app.query_one(Input).value = "Z"
            await wait_preview(pilot, app)
            assert preview_text(app).startswith("(5")
            app.query_one(Input).value = ""
            await wait_preview(pilot, app)
            assert "Falta el valor de z" in preview_text(app)
            await pilot.press("enter")
            assert app.chosen == []

    run(test)


def test_str_params_are_quoted():
    async def test():
        app = FormApp(FunctionForm("integral", calculus.definite))
        async with app.run_test() as pilot:
            for box, text in zip(app.query(Input), ["x**2", "0", "3"]):
                box.value = text
            await wait_preview(pilot, app)
            assert "9" in preview_text(app)
            form = app.query_one(FunctionForm)
            assert form.call() == "integral(x**2, 0, 3)"
            edo = FunctionForm("edo", odes.solve_ode)
            await app.mount(edo)
            edo.query(Input).first().value = "y' = y"
            assert edo.call() == "edo(\"y' = y\")"

    run(test)


def tool(app) -> str:
    """El nombre de la herramienta que se ve, o "hoja"."""
    return next((name for name in TOOLS if app.is_screen_installed(name)
                 and app.get_screen(name) is app.screen), "hoja")


def test_esc_goes_back_to_the_sheet_and_the_tool_keeps_its_data():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.press("escape")                # en la Hoja no hace nada
            assert app.focused is app.query_one(TextArea)
            for name, view, boxes in (("thermo", "ThermoView", {"#prop1": "P=10", "#prop2": "T=300"}),
                                      ("psychro", "PsychroView", {"#air1": "T=25", "#air2": "HR=50"})):
                app.open_tool(name)
                await started(pilot, app)
                for box, value in boxes.items():
                    app.screen.query_one(box, Input).value = value
                app.screen.query_one(view).calculate()
                await pilot.press("escape")
                await pilot.pause()
                assert tool(app) == "hoja" and app.focused is app.query_one(TextArea)
                app.open_tool(name)
                await pilot.pause()
                assert len(app.screen.query_one(view).history) == 1
                assert app.screen.query_one(list(boxes)[1], Input).value == list(boxes.values())[1]
                assert isinstance(app.focused, Input)

    run(test)


def test_a_tool_replaces_the_one_that_was_open():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            for name in [*TOOLS, "thermo", "thermo"]:
                app.open_tool(name)
                await pilot.pause()
                assert tool(app) == name and len(app.screen_stack) == 2
            app.screen.query_one("ThermoView").action_export()   # y con otra pantalla encima
            await pilot.pause()
            assert len(app.screen_stack) == 3
            app.open_tool("psychro")
            await pilot.pause()
            assert tool(app) == "psychro"
            await pilot.press("escape")
            await pilot.pause()
            assert tool(app) == "hoja"

    run(test)


def test_a_closed_plot_viewer_still_answers_the_footer():
    """El pie puede consultar las teclas del visor cuando ya se han quitado sus casillas."""
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            app.screen.query_one("ThermoView").action_export()
            await pilot.pause()
            viewer = app.screen
            app.open_tool("psychro")
            await wait_until(pilot, lambda: not viewer.query("#export"))
            assert viewer.check_action("turn", ()) and not viewer.exporting

    run(test)


def test_a_tool_follows_a_resize_made_from_the_sheet():
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            await pilot.press("escape")
            await pilot.resize_terminal(80, 24)
            await pilot.pause()
            app.open_tool("thermo")
            await pilot.pause()
            assert app.screen.has_class("-short") and app.screen.has_class("-medium")
            await assert_inside(pilot, "#thermo-inputs", "#thermo-diagram")

    run(test)


# --- Termodinámica ---

async def open_from_palette(pilot, app, text: str) -> None:
    """Ctrl+P, unas letras y Enter, como lo hace el usuario."""
    await pilot.press("ctrl+p")
    await pilot.pause()
    await pilot.press(*text)
    await wait_until(pilot, lambda: any(o.option_count for o in app.screen.query(OptionList)))
    await pilot.pause(0.3)
    await pilot.press("enter")
    await pilot.pause()


def test_thermo_state_table_and_send_to_sheet():
    from textual.widgets import DataTable

    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            await open_from_palette(pilot, app, "termod")
            await started(pilot, app)
            assert tool(app) == "thermo"
            app.screen.query_one("#prop1", Input).value = "P=10 bar"
            app.screen.query_one("#prop2", Input).value = "T=300 C"
            app.screen.query_one("#prop2", Input).focus()
            await pilot.press("enter")
            await pilot.pause()
            table = app.screen.query_one("ThermoView DataTable", DataTable)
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


def test_thermo_saturation_columns_and_diagrams():
    from textual.widgets import DataTable, RadioSet

    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            assert tool(app) == "thermo"
            app.screen.query_one("#fluid", Input).value = "R134a"
            app.screen.query_one("#prop1", Input).value = "T=-10"
            tab = app.screen.query_one("ThermoView")
            tab.calculate()
            await pilot.pause()
            table = app.screen.query_one("ThermoView DataTable", DataTable)
            assert len(table.columns) == 5
            assert table.get_row("T")[1] == "-10"
            for index in range(4):   # cada diagrama se dibuja sin errores
                app.screen.query_one(RadioSet).query("RadioButton")[index].value = True
                await pilot.pause()
                assert tab.diagram == ["T-s", "p-h", "P-v", "h-s"][index]
                assert "Error" not in str(app.screen.query_one("#message").render())

    run(test)


def test_thermo_shows_errors():
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            app.screen.query_one("#prop1", Input).value = "P 10"
            app.screen.query_one("ThermoView").calculate()
            await pilot.pause()
            assert "propiedad=valor" in str(app.screen.query_one("#message").render())
            assert app.screen.query_one("ThermoView").history == []

    run(test)


def test_thermo_export_key_opens_viewer_with_file_box(tmp_path):
    from textual.widgets import DataTable

    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            tab = app.screen.query_one("ThermoView")
            for a, b in [("P=10", "T=300"), ("P=0.1", "x=0.9")]:
                app.screen.query_one("#prop1", Input).value = a
                app.screen.query_one("#prop2", Input).value = b
                tab.calculate()
            app.screen.query_one("#fluid", Input).value = "R134a"
            app.screen.query_one("#prop1", Input).value = "T=0"
            app.screen.query_one("#prop2", Input).value = ""
            tab.calculate()   # otro fluido: no entra en el diagrama del agua
            # El cambio de la casilla se procesa antes de elegir el estado.
            await wait_until(pilot, lambda: tab.fluid_timer is not None)
            tab.show(tab.history[0])
            app.screen.query_one("ThermoView DataTable", DataTable).focus()
            await pilot.pause()   # el foco se aplica en diferido: sin esto, la «e» puede llegar antes
            await pilot.press("e")
            await pilot.pause()
            screen = app.screen
            assert isinstance(screen, PlotScreen), (
                f"foco: {app.focused}; mensaje: {tab.query_one('#message').render()}")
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


def test_thermo_history_state_wins_over_a_pending_fluid_change(monkeypatch):
    # Un retardo largo: el temporizador sigue en marcha por lento que vaya el equipo.
    monkeypatch.setattr("sextant.tui.thermo_view.FLUID_DELAY", 60)

    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            tab = app.screen.query_one("ThermoView")
            app.screen.query_one("#prop1", Input).value = "P=10"
            app.screen.query_one("#prop2", Input).value = "T=300"
            tab.calculate()
            app.screen.query_one("#fluid", Input).value = "R134a"
            await pilot.pause()
            assert tab.fluid_timer is not None   # la campana del R134a, pendiente
            tab.show(tab.history[0])
            assert tab.fluid_timer is None       # ya no puede quitar el estado del agua
            assert tab.fluid == "agua" and tab.shown_entry() is tab.history[0]

    run(test)


def test_thermo_export_without_state_is_the_dome():
    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            app.screen.query_one("ThermoView").action_export()
            await pilot.pause()
            assert isinstance(app.screen, PlotScreen)
            assert app.screen.plot.title == "Water · T-s · referencia IAPWS"
            assert [s.style for s in app.screen.plot.series] == ["guide", "guide"]

    run(test)


# --- Psicrometría ---

def test_psychro_states_process_and_send_to_sheet():
    from textual.widgets import Checkbox, DataTable

    async def test():
        app = SextantApp()
        async with app.run_test(size=(160, 45)) as pilot:
            await open_from_palette(pilot, app, "psicro")
            await started(pilot, app)
            assert tool(app) == "psychro"
            tab = app.screen.query_one("PsychroView")
            for a, b in [("T=19", "W=12 g/kg"), ("T=26", "W=12 g/kg")]:
                app.screen.query_one("#air1", Input).value = a
                app.screen.query_one("#air2", Input).value = b
                tab.calculate()
            await pilot.pause()
            table = app.screen.query_one("PsychroView DataTable", DataTable)
            assert table.get_row("T")[1] == "26"
            process = str(app.screen.query_one("#psychro-process").render())
            assert "Proceso 1 → 2" in process and "SHF" in process
            for box in app.screen.query(Checkbox):   # cambiar las líneas no rompe el dibujo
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


def test_psychro_altitude_and_errors():
    async def test():
        app = SextantApp("psychro")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            tab = app.screen.query_one("PsychroView")
            app.screen.query_one("#air1", Input).value = "T=25"
            app.screen.query_one("#air2", Input).value = "HR=50"
            app.screen.query_one("#air-pressure", Input).value = "altitud=1500"
            tab.calculate()
            await pilot.pause()
            assert "84.55" in str(app.screen.query_one("#psychro-title").render())
            table = app.screen.query_one("PsychroView DataTable")
            table.focus()
            await pilot.press("enter")
            await settle(pilot, app)
            assert "a1 = aire(T=25, HR=50, altitude=1500)" in app.query_one(TextArea).text
            assert app.session["a1"].P.to("kPa").magnitude == pytest.approx(84.56, abs=0.05)
            app.screen.query_one("#air-pressure", Input).value = "Z=3"
            tab.calculate()
            await pilot.pause()
            assert "P=... o altitud" in str(app.screen.query_one("#psychro-message").render())
            assert len(tab.history) == 1

    run(test)


# --- Menú de funciones y paleta de comandos ---

def test_every_calculation_module_declares_a_menu_category():
    """Todo módulo con funciones públicas sale en el menú Ctrl+F."""
    import importlib
    import pkgutil

    import sextant.modules

    # Piezas internas, no funciones para el usuario: el formato de cada módulo
    # y el registro de unidades.
    internal = {"units"}
    categories, orders = [], []
    for info in pkgutil.iter_modules(sextant.modules.__path__):
        if info.name.endswith("_format") or info.name in internal:
            continue
        module = importlib.import_module(f"sextant.modules.{info.name}")
        if public_functions(module):
            categories.append(module.CATEGORY)       # AttributeError si falta
            orders.append(module.CATEGORY_ORDER)
    assert set(categories) == {"Termodinámica", "Gas ideal", "Psicrometría", "Complejos", "Trifásica",
                               "Sistemas", "Cálculo", "EDOs", "Laplace", "Estadística", "Naval", "Secciones", "Vigas", "Tensiones", "Pandeo", "Materiales", "Química",
                               "Gráficas"}
    assert len(set(categories)) == len(categories) and len(set(orders)) == len(orders)


@pytest.mark.parametrize("line, shown", [
    ("diagrama(estado('Water', P=10 [bar], T=300 [C]))", "Gráfica 2D: P = 10 bar"),
    ("diagrama(fluid='agua')", "Gráfica 2D: Water · T-s"),   # ninguna curva tiene nombre
])
def test_sheet_detail_skips_unnamed_curves(line, shown):
    async def test():
        app = SextantApp()
        async with app.run_test(size=(100, 40)) as pilot:
            app.query_one(TextArea).load_text(line)
            await settle(pilot, app)
            detail = str(app.query_one("#sheet-detail-text").render()).splitlines()[0]
            assert detail.startswith(shown)
            assert ", ," not in detail and not detail.endswith(", ")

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
            assert screen.exporting and app.focused is box and box.value == "grafica.pdf"
            box.value = str(tmp_path / "vista.svg")
            await pilot.press("enter")
            await pilot.pause()
            assert (tmp_path / "vista.svg").exists() and not screen.exporting

            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, PlotScreen)

    run(test)


def test_sheet_ctrl_g_draws_a_parametric_table():
    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp()
        async with app.run_test(size=(100, 40)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("a = 3\nb = a^2\nbarrido(a, 0, 4, b, n=5)")
            editor.move_cursor((2, 0))
            await settle(pilot, app)
            await pilot.press("ctrl+g")   # sin resolver aún no hay tabla: dice qué hacer
            await pilot.pause()
            assert not isinstance(app.screen, PlotScreen)
            assert "se calcula con Ctrl+R" in str(app.query_one("#sheet-status").render())

            await pilot.press("ctrl+r")
            await settle(pilot, app)
            assert "▸ tabla de 5 puntos" in sheet_column(app)
            detail = str(app.query_one("#sheet-detail-text").render())
            assert "Barrido de a: 5 puntos de 0 a 4" in detail and "Ctrl+G dibuja b" in detail
            await pilot.press("ctrl+g")
            await pilot.pause()
            assert isinstance(app.screen, PlotScreen)

    run(test)


@pytest.mark.parametrize("size", [(60, 20), (120, 35)])
def test_plot_viewer_exports_with_the_chosen_size_and_dpi(tmp_path, size):
    import struct

    def pixels(name):
        return struct.unpack(">II", (tmp_path / name).read_bytes()[16:24])

    async def test():
        app = SextantApp()
        async with app.run_test(size=size) as pilot:
            app.query_one(TextArea).load_text("plot(sin(x), (x, 0, 3))")
            await settle(pilot, app)
            await pilot.press("ctrl+g")
            await pilot.pause()
            screen = app.screen
            await pilot.press("e")
            await pilot.pause()
            for selector in ("#export Input", "#export-size", "#export-dpi"):
                region = screen.query_one(selector).region
                assert region.width >= 16 and screen.region.contains_region(region), selector
            screen.query_one("#export-size", Select).value = "12x6"
            screen.query_one("#export-dpi", Select).value = "150dpi"
            screen.query_one(Input).value = str(tmp_path / "a.png")
            await pilot.press("enter")
            await pilot.pause()
            assert pixels("a.png") == pytest.approx((709, 354), abs=1)
            status = str(screen.query_one("#status", Static).render())
            assert "\\includegraphics{a.png}" in status
            # La medida escrita detrás del nombre manda sobre la del desplegable.
            await pilot.press("e")
            screen.query_one(Input).value = str(tmp_path / "b.png") + " 1x1"
            await pilot.press("enter")
            await pilot.pause()
            assert pixels("b.png") == pytest.approx((709, 709), abs=1)
            # Esc cierra primero las casillas y después el visor.
            await pilot.press("e", "escape")
            await pilot.pause()
            assert app.screen is screen and not screen.exporting
            await pilot.press("escape")
            await pilot.pause()
            assert app.screen is not screen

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
            assert "No entiendo «mal.jpg»" in str(screen.message) and screen.exporting
            await pilot.press("escape", "escape")
            await pilot.pause()
            assert not isinstance(app.screen, PlotScreen)

    run(test)


def test_psychro_export_key_uses_states_at_the_same_pressure():
    from sextant.tui.plot_view import PlotScreen

    async def test():
        app = SextantApp("psychro")
        async with app.run_test(size=(160, 45)) as pilot:
            await started(pilot, app)
            tab = app.screen.query_one("PsychroView")
            for a, b, where in [("T=30", "HR=50", ""), ("T=14", "HR=95", ""),
                                ("T=20", "HR=50", "altitud=1500")]:
                app.screen.query_one("#air1", Input).value = a
                app.screen.query_one("#air2", Input).value = b
                app.screen.query_one("#air-pressure", Input).value = where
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
    from sextant.tui.module_tab import param_hint

    params = inspect.signature(stats.ci_mean).parameters.values()
    assert [param_hint(p) for p in params][:3] == [
        "lista de números, opcional", "0.95 por defecto · número", "número, opcional"]


def test_every_menu_parameter_has_a_hint_in_spanish():
    import inspect

    from sextant.menu import catalog
    from sextant.tui.function_menu import custom_form
    from sextant.tui.module_tab import SEVERAL, TYPE_NAMES, VALUE_HINT, param_hint

    known = [*TYPE_NAMES.values(), VALUE_HINT, SEVERAL]
    for entries in catalog().values():
        for name, func in entries:
            assert len(name) <= 22, name   # con ancho medio, la lista lo cortaría
            if custom_form(name) is None:
                for param in inspect.signature(func).parameters.values():
                    assert any(text in param_hint(param) for text in known), (name, param)


# --- Menú de funciones (Ctrl+F) ---

async def open_menu(pilot, app, category: str, function: str):
    """Ctrl+F y elige la categoría y la función; devuelve el formulario."""
    from textual.widgets import OptionList

    from sextant.tui.function_menu import FunctionMenu, custom_form

    await pilot.press("ctrl+f")
    await pilot.pause()
    menu = app.screen
    custom = custom_form(function)   # estado y aire tienen formulario a medida
    assert isinstance(menu, FunctionMenu)
    menu.query_one("#menu-categories", OptionList).highlighted = menu.categories.index(category)
    await pilot.pause()
    names = [name for name, _ in menu.entries]
    menu.query_one("#menu-functions", OptionList).highlighted = names.index(function)
    await pilot.pause(0.05)

    def shown() -> bool:                   # el formulario anterior puede tardar en irse (Windows)
        forms = list(menu.query_one("#menu-form").children)
        return len(forms) == 1 and forms[0].is_mounted and (
            custom is not None and type(forms[0]) is type(custom)
            or getattr(forms[0], "name_in_sheet", None) == function)

    await wait_until(pilot, shown, seen=lambda: (function, list(menu.query_one("#menu-form").children)))
    return menu.query_one("#menu-form").children[0]


def test_ctrl_f_inserts_the_line_below_the_cursor():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("Z = 3+4j\nr1 = 7")
            editor.move_cursor((0, 3))
            await settle(pilot, app)
            form = await open_menu(pilot, app, "Complejos", "pol")
            assert isinstance(form, FunctionForm)
            box = form.query_one(Input)
            box.value = "Z"
            await wait_preview(pilot, app)
            assert preview_text(app).startswith("(5")
            box.focus()
            await pilot.press("enter")
            await settle(pilot, app)
            assert editor.text == "Z = 3+4j\nr2 = pol(Z)\nr1 = 7"
            assert app.focused is editor and editor.cursor_location == (1, 11)
            assert app.session["r2"][0] == pytest.approx(5)

    run(test)


def test_ctrl_f_on_an_empty_line_writes_there_and_esc_closes():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            editor = app.query_one(TextArea)
            editor.load_text("a = 1\n\nb = 2")
            editor.move_cursor((1, 0))
            form = await open_menu(pilot, app, "Cálculo", "derivada")
            form.query(Input).first().value = "x**3"
            form.query(Input).first().focus()
            await pilot.press("enter")
            await pilot.pause()
            assert editor.text == "a = 1\nr1 = derivada(x**3)\nb = 2"
            await open_menu(pilot, app, "Complejos", "pol")
            await pilot.press("escape")
            await pilot.pause()
            assert app.focused is editor and editor.text == "a = 1\nr1 = derivada(x**3)\nb = 2"

    run(test)


def test_ctrl_f_thermo_form_state_property_and_saturation():
    from sextant.tui.thermo_view import ThermoForm

    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            form = await open_menu(pilot, app, "Termodinámica", "estado")
            assert isinstance(form, ThermoForm)
            first, second = form.query(".value").results(Input)
            first.value, second.value = "10", "300"
            form.query_one("#form-output").value = "h"
            await wait_preview(pilot, app)
            assert form.call() == "estado('Water', P=10 [bar], T=300 [C]).h"
            assert "3051" in preview_text(app)
            # El segundo dato vacío: saturación, con la tabla entera.
            second.value = ""
            with pytest.raises(ValueError, match="estado entero"):
                form.call()
            form.query_one("#form-output").value = ""
            form.query_one("#form-ref").value = "IIR"
            assert form.call() == "sat('Water', ref='IIR', P=10 [bar])"
            # Al cambiar la propiedad del dato, cambia su unidad.
            form.query(Datum).last().query_one(Select).value = "s"
            await pilot.pause()
            assert [box.value for box in form.query(".unit").results(Input)] == ["bar", "kJ/kg·K"]
            second.value = "7"
            form.query_one("#form-output").value = "x"
            first.focus()
            await pilot.press("enter")
            await settle(pilot, app)
            assert app.query_one(TextArea).text == \
                "x1 = estado('Water', ref='IIR', P=10 [bar], s=7 [kJ/kg·K]).x"

    run(test)


def test_ctrl_f_ideal_gas_form():
    from sextant.tui.thermo_view import IdealGasForm

    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            form = await open_menu(pilot, app, "Gas ideal", "gas_ideal")
            assert isinstance(form, IdealGasForm)
            first, second = form.query(".value").results(Input)
            first.value = "1"
            with pytest.raises(ValueError, match="necesita dos datos"):   # no hay saturación
                form.call()
            second.value = "300"
            await wait_preview(pilot, app)
            assert form.call() == "gas_ideal('Air', P=1 [bar], T=300 [C])"
            assert "gas ideal" in preview_text(app)
            form.query_one("#form-output").value = "gamma"
            first.focus()
            await pilot.press("enter")
            await settle(pilot, app)
            assert app.query_one(TextArea).text == \
                "gamma1 = gas_ideal('Air', P=1 [bar], T=300 [C]).gamma"
            assert app.session["gamma1"] == pytest.approx(1.379, abs=0.001)

    run(test)


def test_ideal_gas_warning_in_the_menu_and_in_the_sheet():
    from sextant.modules.ideal_gas import LIQUID

    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            form = await open_menu(pilot, app, "Gas ideal", "gas_ideal")
            form.query_one("#form-fluid").value = "agua"
            form.query_one("#form-output").value = "h"
            first, second = form.query(".value").results(Input)
            first.value, second.value = "10", "20"
            await wait_preview(pilot, app)
            assert preview_text(app).startswith(f"⚠ {LIQUID}")
            first.focus()
            await pilot.press("enter")
            await settle(pilot, app)
            assert str(app.query_one("#sheet-results", Static).render()).startswith("⚠ h1 = 2538.7")
            assert f"⚠ {LIQUID}" in str(app.query_one("#sheet-detail-text", Static).render())

    run(test)


def test_ctrl_f_psychro_form():
    from sextant.tui.psychro_view import PsychroForm

    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            form = await open_menu(pilot, app, "Psicrometría", "aire")
            assert isinstance(form, PsychroForm)
            first, second, where = form.query(".value").results(Input)
            first.value, second.value = "25", "50"
            assert form.call() == "aire(T=25 [C], HR=50)"
            form.query(Datum).last().query_one(Select).value = "altitude"
            await pilot.pause()
            where.value = "1500"
            form.query_one("#form-output").value = "W"
            await wait_preview(pilot, app)
            assert form.call() == "aire(T=25 [C], HR=50, altitude=1500 [m]).W"
            assert "0.0119" in preview_text(app)
            first.focus()
            await pilot.press("enter")
            await pilot.pause()
            assert app.query_one(TextArea).text == "W1 = aire(T=25 [C], HR=50, altitude=1500 [m]).W"

    run(test)


def test_tab_completes_function_names_with_signature_hint():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            editor = app.query_one(TextArea)
            await pilot.pause()
            await pilot.press(*"r = ajuste_l", "tab")
            await pilot.pause()
            assert editor.text == "r = ajuste_lineal("
            status = str(app.query_one("#sheet-status", Static).render())
            assert "ajuste_lineal(" in status
            # Varias: completa lo común y las enseña.
            editor.load_text("rk")
            editor.move_cursor((0, 2))
            await pilot.press("tab")
            await pilot.pause()
            assert editor.text == "rk"
            assert "rk2 · rk4 · rk4_sis" in str(app.query_one("#sheet-status", Static).render())
            # Un atributo (e1.h) no se completa, y sin nombre Tab sale del editor.
            editor.load_text("e1.h")
            editor.move_cursor((0, 4))
            await pilot.press("tab")
            await pilot.pause()
            assert editor.text == "e1.h" and app.focused is not editor

    run(test)


# --- Catálogo de sustancias (F4 o el botón Catálogo) ---

def test_catalog_filter_finds_by_name_spanish_and_r_number():
    from sextant.modules import thermo
    from sextant.tui.fluid_catalog import filter_fluids, search_keys

    groups, keys = thermo.fluids(), search_keys()
    assert filter_fluids(groups, keys, "134") == {"Refrigerantes sin cloro (HFC y PFC)": ["R134a"]}
    assert filter_fluids(groups, keys, "amoniaco") == {"Refrigerantes naturales": ["Ammonia"]}
    assert filter_fluids(groups, keys, "Nitrógeno") == {"Aire y gases": ["Nitrogen"]}
    # El CO₂ está en dos grupos y se encuentra por su número R.
    assert set(filter_fluids(groups, keys, "R744")) == {"Aire y gases", "Refrigerantes naturales"}
    assert "R454B" in filter_fluids(groups, keys, "454b")["Mezclas aproximadas (reglas de mezcla)"]
    assert filter_fluids(groups, keys, "xyzq") == {}
    assert filter_fluids(groups, keys, "") == groups


async def open_catalog(pilot, app):
    from sextant.tui.fluid_catalog import FluidCatalog

    await pilot.press("ctrl+l")
    await pilot.pause()
    assert isinstance(app.screen, FluidCatalog)
    await app.screen.workers.wait_for_complete()
    await pilot.pause()
    return app.screen


def test_catalog_in_thermo_fills_the_fluid():
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(140, 45)) as pilot:
            await started(pilot, app)
            fluid = app.screen.query_one("#fluid", Input)
            fluid.focus()
            catalog = await open_catalog(pilot, app)
            # Abre con la sustancia actual marcada: «agua» es Water.
            assert catalog.shown[catalog.query_one("#catalog-list").highlighted] == "Water"
            await pilot.press(*"r134a", "enter")
            await pilot.pause()
            assert fluid.value == "R134a" and app.focused is fluid
            # Esc cierra sin cambiar nada.
            await open_catalog(pilot, app)
            await pilot.press(*"amon", "escape")
            await pilot.pause()
            assert fluid.value == "R134a"

    run(test)


def test_catalog_arrows_and_button_in_function_menu():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            form = await open_menu(pilot, app, "Termodinámica", "estado")
            form.query_one("#form-fluid", Input).focus()
            await pilot.click(".catalog-button")
            await pilot.pause()
            catalog = app.screen
            await catalog.workers.wait_for_complete()
            await pilot.pause()
            # «R744»: el CO₂ sale en dos grupos; ↓ pasa al segundo sin dejar el buscador.
            await pilot.press(*"R744", "down")
            await pilot.pause()
            assert catalog.shown == [None, "CarbonDioxide", None, "CarbonDioxide"]
            assert catalog.query_one("#catalog-list").highlighted == 3
            await pilot.press("enter")
            await pilot.pause()
            assert form.query_one("#form-fluid", Input).value == "CarbonDioxide"
            next(form.query(".value").results(Input)).value = "10"
            assert form.call() == "sat('CarbonDioxide', P=10 [bar])"

    run(test)


# --- Diagramas sin datos ---

def plot_text(app, tab: str) -> str:
    """Lo que dibuja el diagrama de una pantalla, como texto y sin colores."""
    import re

    return re.sub(r"\x1b\[[0-9;]*m", "", app.screen.query_one(f"{tab} PlotextPlot").plt.build())


async def ready(pilot, app, tab: str):
    """Espera a que la pantalla haya cargado CoolProp y dibujado su primer diagrama."""
    await wait_until(pilot, lambda: app.screen.query_one(tab).ready)
    await pilot.pause()


def test_thermo_draws_the_dome_without_data():
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await ready(pilot, app, "ThermoView")
            text = plot_text(app, "ThermoView")
            assert "Water · T-s" in text
            assert "↑ T [°C]" in text and "s [kJ/kg·K] →" in text
            assert "300┤" in text and "200┤" in text   # marcas redondas
            # Otro fluido en la casilla: su campana al dejar de teclear.
            app.screen.query_one("#fluid", Input).value = "R134a"
            await pilot.pause(0.6)
            assert "R134a · T-s" in plot_text(app, "ThermoView")
            # Un nombre a medio escribir no da error ni borra la campana.
            app.screen.query_one("#fluid", Input).value = "amon"
            await pilot.pause(0.6)
            assert "R134a · T-s" in plot_text(app, "ThermoView")
            assert "Error" not in str(app.screen.query_one("#message").render())
            # Enter sin propiedades: la campana, sin error.
            app.screen.query_one("#fluid", Input).value = "amoniaco"
            app.screen.query_one("ThermoView").calculate()
            await pilot.pause()
            assert "Ammonia · T-s" in plot_text(app, "ThermoView")
            assert app.screen.query_one("ThermoView").current is None
            # p-h: presión en escala log con potencias de 10.
            app.screen.query_one("ThermoView").diagram = "p-h"
            app.screen.query_one("ThermoView").draw()
            text = plot_text(app, "ThermoView")
            assert "↑ P [bar]" in text and "h [kJ/kg] →" in text
            assert "10┤" in text and "100┤" in text

    run(test)


def test_thermo_state_of_another_fluid_is_not_drawn_on_the_dome():
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await ready(pilot, app, "ThermoView")
            tab = app.screen.query_one("ThermoView")
            app.screen.query_one("#prop1", Input).value = "P=10 bar"
            app.screen.query_one("#prop2", Input).value = "T=300 C"
            tab.calculate()
            assert tab.shown_entry() is tab.current
            app.screen.query_one("#fluid", Input).value = "R134a"
            await pilot.pause(0.6)
            # El diagrama pasa a la campana del R134a; la tabla sigue con el estado del agua.
            assert tab.shown_entry() is None and "R134a · T-s" in plot_text(app, "ThermoView")
            assert "Water" in str(app.screen.query_one("#title").render())

    run(test)


def test_psychro_draws_the_chart_without_data():
    async def test():
        app = SextantApp("psychro")
        async with app.run_test(size=(160, 45)) as pilot:
            await ready(pilot, app, "PsychroView")
            text = plot_text(app, "PsychroView")
            assert "P = 101.3 kPa" in text
            assert "↑ W [g/kg a.s.]" in text and "T seca [°C] →" in text
            # Altitud sin datos: el diagrama a esa presión.
            app.screen.query_one("#air-pressure", Input).value = "altitud=1500"
            app.screen.query_one("PsychroView").calculate()
            await pilot.pause()
            assert "P = 84.56 kPa" in plot_text(app, "PsychroView")
            assert app.screen.query_one("PsychroView").current is None

    run(test)


def test_log_diagrams_can_be_redrawn_many_times():
    """plotext volvía a aplicar el log en cada redibujo: «expected a positive input»."""
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=(160, 45)) as pilot:
            await ready(pilot, app, "ThermoView")
            tab = app.screen.query_one("ThermoView")
            app.screen.query_one("#prop1", Input).value = "P=10 bar"
            app.screen.query_one("#prop2", Input).value = "T=300 C"
            tab.calculate()
            for diagram in ("p-h", "P-v", "T-s", "P-v", "h-s", "p-h"):
                tab.diagram = diagram
                tab.draw()
                await pilot.pause()
                plot = tab.query_one("PlotextPlot").plt
                first, second = plot.build(), plot.build()   # redibujar no rompe nada
                assert first == second
            await pilot.resize_terminal(120, 40)   # cambiar el tamaño redibuja
            await pilot.pause()
            assert "10┤" in plot_text(app, "ThermoView")

    run(test)


def test_viewer_log_diagram_can_be_redrawn():
    import plotext

    from sextant.modules import thermo
    from sextant.modules.plot_format import draw

    plotext.clear_figure()
    draw(plotext, thermo.diagram(fluid="agua", diagram="P-v"))
    assert plotext.build() == plotext.build()
    plotext.clear_figure()


# --- Tamaños de terminal ---

SIZES = [(60, 20), (80, 24), (120, 35), (200, 55)]


async def assert_inside(pilot, *selectors: str) -> None:
    """Cada zona se ve entera: tiene tamaño y no se sale de la pantalla."""
    def fits() -> bool:
        screen = pilot.app.screen
        regions = [screen.query_one(selector).region for selector in selectors]
        return all(region.width > 10 and region.height > 2
                   and screen.region.contains_region(region) for region in regions)

    await wait_until(pilot, fits)


@pytest.mark.parametrize("size", SIZES)
def test_function_menu_fits_the_terminal(size):
    async def test():
        app = SextantApp()
        async with app.run_test(size=size) as pilot:
            await open_menu(pilot, app, "Estadística", "contraste_medias")   # la de más casillas
            menu = app.screen
            await assert_inside(pilot, "#menu", "#menu-categories", "#menu-functions")
            menu.query_one("#menu-functions").focus()
            await pilot.press("enter")
            await pilot.pause()
            assert isinstance(app.focused, Input)
            await assert_inside(pilot, "#menu", "#menu-form", ".preview-box")   # la vista previa, siempre
            lists_visible = menu.query_one("#menu-functions").region.width > 0
            assert lists_visible == (size[0] >= 72)
            await pilot.press("escape")
            await pilot.pause()
            if size[0] < 72:   # estrecho: del formulario se vuelve a la lista
                assert app.screen is menu and app.focused.id == "menu-functions"
                await pilot.press("escape")
                await pilot.pause()
            assert app.screen is not menu

    run(test)


@pytest.mark.parametrize("size", SIZES)
def test_fluid_catalog_fits_the_terminal(size):
    async def test():
        app = SextantApp("thermo")
        async with app.run_test(size=size) as pilot:
            await started(pilot, app)
            app.screen.query_one("#fluid", Input).focus()
            await open_catalog(pilot, app)
            await assert_inside(pilot, "#catalog", "#catalog-list")

    run(test)


@pytest.mark.parametrize("size", SIZES)
@pytest.mark.parametrize("tab, name, boxes, values", [
    ("thermo", "ThermoView", ("#prop1", "#prop2"), ("P=10 bar", "T=300 C")),
    ("psychro", "PsychroView", ("#air1", "#air2"), ("T=25", "HR=50")),
])
def test_thermo_and_psychro_fit_the_terminal(size, tab, name, boxes, values):
    async def test():
        app = SextantApp(tab)
        async with app.run_test(size=size) as pilot:
            await ready(pilot, app, name)
            table, diagram = f"#{tab}-table", f"#{tab}-diagram"
            await assert_inside(pilot, f"#{tab}-inputs", diagram)
            for box, value in zip(boxes, values):
                app.screen.query_one(box, Input).value = value
            app.screen.query_one(name).calculate()
            await pilot.pause()
            await assert_inside(pilot, f"#{tab}-inputs", table)
            if size[0] >= 116:   # caben los dos
                await assert_inside(pilot, diagram)
            else:                # solo uno: al calcular sale la tabla y Ctrl+T vuelve al diagrama
                assert app.screen.query_one(diagram).region.width == 0
                await pilot.press("ctrl+t")
                await pilot.pause()
                await assert_inside(pilot, diagram)
                assert app.screen.query_one(table).region.width == 0

    run(test)


def test_long_results_do_not_push_the_lines_below():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(80, 24)) as pilot:
            app.query_one(TextArea).load_text("e1 = estado('Water', P=10 [bar], T=300 [C])\nb = 2")
            await settle(pilot, app)
            strips = app.screen._compositor.render_strips()
            row = next(line for line in ("".join(s.text for s in strip) for strip in strips)
                       if "b = 2 " in line)
            assert row.count("b = 2") == 2   # la línea y, a su lado, su resultado

    run(test)


def test_command_palette_is_in_spanish():
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.press("ctrl+p")
            await pilot.pause()
            assert app.screen.query_one(Input).placeholder == "Buscar un comando…"
            titles = [command.title for command in app.get_system_commands(app.screen_stack[0])]
            assert {"Tema", "Teclas", "Captura", "Salir"} <= set(titles)

    run(test)


@pytest.mark.parametrize("size", [(130, 40), (80, 24), (60, 24)])
def test_function_menu_search(size):
    from sextant.tui.function_menu import FunctionMenu

    async def test():
        app = SextantApp()
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            await pilot.press("ctrl+f")
            await wait_until(pilot, lambda: isinstance(app.screen, FunctionMenu)
                             and app.focused is not None)
            menu = app.screen
            search = menu.query_one("#menu-search", Input)
            await pilot.press(*"mezcla")         # desde las listas, sin ir antes al buscador
            await wait_until(pilot, lambda: search.value == "mezcla")
            assert [name for name, _ in menu.entries] == ["mezcla"]
            await pilot.press("enter")
            await wait_until(pilot, lambda: app.focused.id == "menu-functions")
            await pilot.press("enter")
            await wait_until(pilot, lambda: isinstance(app.focused, Input)
                             and app.focused is not search)     # ya en su formulario
            search.focus()
            await pilot.press("escape")          # borra la búsqueda y vuelve a las categorías
            await wait_until(pilot, lambda: menu.found is None
                             and app.focused.id == "menu-categories")
            assert len(menu.entries) == len(menu.menu[menu.categories[0]])
            await pilot.press("escape")
            await wait_until(pilot, lambda: app.screen is not menu)

    run(test)


def test_command_palette_starts_with_what_you_open():
    app = SextantApp()

    async def test():
        async with app.run_test() as pilot:
            await pilot.pause()
            titles = [c.title for c in app.get_system_commands(app.screen)]
            assert titles[:9] == ["Termodinámica", "Psicrometría", "Materiales", "Tabla periódica",
                                  "Ingeniería naval", "Circuitos", "Estructuras", "Exportar a LaTeX", "Tema"]
            assert titles[-1] == "Salir"
            await pilot.press("ctrl+p")
            await wait_until(pilot, lambda: [o for o in app.screen.query(OptionList)
                                             if o.option_count >= len(titles)])
            shown = app.screen.query_one(OptionList)
            first = [shown.get_option_at_index(i).hit.text for i in range(4)]
            assert first == titles[:4]
            await pilot.press("escape")
            app.open_tool("thermo")
            await pilot.pause()
            # Desde una herramienta, lo primero es volver a la Hoja.
            assert next(iter(app.get_system_commands(app.screen))).title == "Hoja"
            await open_from_palette(pilot, app, "hoja")
            assert tool(app) == "hoja"

    run(test)


def test_fluid_catalog_order_and_spanish_names():
    from sextant.modules import thermo
    from sextant.tui.fluid_catalog import sort_key

    assert sorted(["HeavyWater", "Water"], key=sort_key) == ["Water", "HeavyWater"]
    assert set(thermo.SPANISH_NAMES) <= {f for names in thermo.fluids().values() for f in names}
    assert thermo.resolve("óxido de etileno") == "EthyleneOxide"


def test_function_menu_keeps_what_is_written_when_resized():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            form = await open_menu(pilot, app, "Termodinámica", "estado")
            form.query(".value").first(Input).value = "10"
            for size in ((100, 30), (130, 40)):     # la lista cambia de formato
                await pilot.resize_terminal(*size)
                await wait_until(pilot, lambda: app.screen.size.width == size[0])
                await pilot.pause(0.2)
                assert app.screen.query(".value").first(Input).value == "10"
                assert list(app.screen.query_one("#menu-form").children) == [form]

    run(test)


def test_function_menu_survives_fast_changes():
    async def test():
        app = SextantApp()
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.press("ctrl+f")
            await wait_until(pilot, lambda: app.focused is not None
                             and app.focused.id == "menu-categories")
            menu = app.screen
            functions = menu.query_one("#menu-functions", OptionList)
            search = menu.query_one("#menu-search", Input)
            for text in ("estado", "aire", "nadaquever", "media", "", "estado", "mezcla"):
                search.value = text                 # sin esperar a que se monte cada formulario
            await wait_until(pilot, lambda: functions.highlighted_option is not None
                             and functions.highlighted_option.id == "mezcla"
                             and [getattr(f, "name_in_sheet", None) for f in
                                  menu.query_one("#menu-form").children] == ["mezcla"])

    run(test)
