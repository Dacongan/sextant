import asyncio

from textual.widgets import Input, RichLog, Static, TabbedContent

from sextant.modules import phasors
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
