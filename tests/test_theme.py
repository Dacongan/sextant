import asyncio
import json
from types import SimpleNamespace

from textual.color import Color
from textual.widgets import Input, Static
from typer.testing import CliRunner

from sextant.cli import app as cli
from sextant.tui import theme
from sextant.tui.app import SextantApp

runner = CliRunner()

ANSI_DARK = {"foreground": "ansi_default", "background": "ansi_default",
             "accent": "ansi_green", "error": "ansi_red"}
GRUVBOX = {"foreground": "#FBF1C7", "background": "#282828",
           "accent": "#F9BD2F", "error": "#FA4934"}


def fake_app(name: str, variables: dict | None = None):
    return SimpleNamespace(theme=name, theme_variables=variables or {})


def run(test):
    asyncio.run(test())


# --- Colores ---

def test_sextant_keeps_its_colors():
    """El tema por defecto es el neutro, y el verde de antes sigue igual, salvo el gris, que se leía mal."""
    c = theme.colors(fake_app("sextant"))
    assert (c["data"], c["background"]) == ("#d4d4d4", "#101214")
    assert c["active"] == c["series"][1] == "#e4b448" and c["error"] == "#f0716b"
    green = theme.colors(fake_app("sextant-verde"))
    assert (green["data"], green["active"], green["error"], green["background"]) == (
        "#33ff66", "#ffb000", "#ff5555", "#000000")
    assert green["series"] == ["#33ff66", "#ffb000", "#00d7ff", "#ff5fd7", "#ffffff"]
    assert green["dim"] != "#5f6f5f"


def test_the_two_sextant_themes_come_first():
    assert theme.theme_names()[:2] == ["sextant", "sextant-verde"] and theme.DEFAULT == "sextant"


def test_ansi_theme_colors():
    c = theme.colors(fake_app("ansi-dark", ANSI_DARK))
    assert c["data"] == "ansi_default" and c["active"] == "ansi_green"
    assert c["dim"] == "ansi_bright_black"
    assert all(color.startswith("ansi_") for color in c["series"])


def test_hex_theme_dim_is_a_blend():
    c = theme.colors(fake_app("gruvbox", GRUVBOX))
    assert c["data"] == "#FBF1C7" and c["active"] == "#F9BD2F"
    assert c["dim"].startswith("#") and c["dim"] not in ("#FBF1C7", "#282828")


def test_rich_and_plotext_colors():
    assert theme.rich_color("#33ff66") == "#33ff66"
    assert theme.rich_color("ansi_blue") == "color(4)"
    assert theme.rich_color("ansi_bright_black") == "color(8)"
    assert theme.rich_color("ansi_default") == "default"
    assert theme.plotext_color("#33ff66") == (51, 255, 102)
    assert theme.plotext_color("ansi_green") == 2
    assert theme.plotext_color("ansi_default") == "default"


def test_plotext_theme():
    assert theme.plotext_theme(fake_app("sextant")) == "auto"
    assert theme.plotext_theme(fake_app("gruvbox", GRUVBOX)) == "auto"
    assert theme.plotext_theme(fake_app("ansi-dark", ANSI_DARK)) == "clear"


def test_plot_colors_converts_the_series():
    c = theme.plot_colors(fake_app("ansi-dark", ANSI_DARK))
    assert c["data"] == "default" and c["active"] == 2
    assert all(isinstance(color, (int, str)) for color in c["series"])


# --- Configuración ---

def test_config_missing_broken_or_unknown(isolated_config):
    assert theme.load_theme() is None
    isolated_config.parent.mkdir(parents=True)
    isolated_config.write_text("{esto no es json", encoding="utf-8")
    assert theme.load_theme() is None
    isolated_config.write_text('["ansi-dark"]', encoding="utf-8")
    assert theme.load_theme() is None
    isolated_config.write_text('{"theme": "no-existe"}', encoding="utf-8")
    assert theme.load_theme() is None


def test_save_and_load_keeps_other_keys(isolated_config):
    theme.save_theme("ansi-dark")
    assert theme.load_theme() == "ansi-dark"
    isolated_config.write_text('{"theme": "sextant", "otra": 1}', encoding="utf-8")
    theme.save_theme("gruvbox")
    assert json.loads(isolated_config.read_text(encoding="utf-8")) == {"theme": "gruvbox", "otra": 1}


# --- CLI ---

def test_cli_theme_option(monkeypatch):
    import sextant.tui.app as tui

    calls = []
    monkeypatch.setattr(tui, "run", lambda tool="", path=None, theme=None:
                        calls.append((tool, path, theme)))
    assert runner.invoke(cli, ["--theme", "ansi-dark"]).exit_code == 0
    assert runner.invoke(cli, ["--theme", "ansi-dark", "ciclo.sx"]).exit_code == 0
    assert runner.invoke(cli, ["--theme", "gruvbox", "thermo"]).exit_code == 0
    assert runner.invoke(cli, []).exit_code == 0
    assert calls == [("", None, "ansi-dark"), ("", "ciclo.sx", "ansi-dark"),
                     ("thermo", None, "gruvbox"), ("", None, None)]


def test_cli_unknown_theme():
    result = runner.invoke(cli, ["--theme", "rosa"])
    assert result.exit_code == 1
    assert "rosa" in result.output and "ansi-dark" in result.output


# --- App ---

def test_app_uses_saved_theme_and_cli_theme_is_not_saved(isolated_config):
    async def test():
        theme.save_theme("ansi-dark")
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            assert app.theme == "ansi-dark"
        app = SextantApp(theme="gruvbox")
        async with app.run_test() as pilot:
            await pilot.pause()
            assert app.theme == "gruvbox"
        assert theme.load_theme() == "ansi-dark"

    run(test)


def test_the_green_theme_is_chosen_in_the_palette_and_kept(isolated_config):
    async def test():
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            assert {"sextant", "sextant-verde"} <= set(app.available_themes)
            app.theme = "sextant-verde"
            await pilot.pause()
        app = SextantApp()
        async with app.run_test() as pilot:
            await pilot.pause()
            assert app.theme == "sextant-verde" and app.theme_variables["foreground"].lower() == "#33ff66"

    run(test)


def test_palette_choice_is_saved_and_tabs_repaint(isolated_config):
    async def test():
        app = SextantApp()
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            assert app.theme == "sextant" and not isolated_config.exists()
            app.query_one("SheetTab TextArea").load_text("1/0")
            await pilot.pause(0.4)
            await app.workers.wait_for_complete()
            await pilot.pause()
            column = app.query_one("#sheet-results", Static)
            assert column.render().spans[0].style.foreground == Color.parse(theme.NEUTRAL["error"])
            app.theme = "ansi-dark"
            await pilot.pause()
            assert theme.load_theme() == "ansi-dark"
            assert column.render().spans[0].style.foreground.ansi == 1   # ansi_red

    run(test)


def test_thermo_and_psychro_draw_with_ansi_theme():
    async def test():
        app = SextantApp("thermo", theme="ansi-dark")
        async with app.run_test(size=(160, 45)) as pilot:
            await pilot.pause()
            app.screen.query_one("#prop1", Input).value = "P=10 bar"
            app.screen.query_one("#prop2", Input).value = "T=300 C"
            app.screen.query_one("ThermoView").calculate()
            await pilot.pause()
            assert "Error" not in str(app.screen.query_one("#message").render())
            assert app.screen.query_one("ThermoView PlotextPlot").theme == "clear"
            app.open_tool("psychro")
            await pilot.pause()
            for air in ["T=25", "T=30"]:   # con dos estados sale el balance del proceso
                app.screen.query_one("#air1", Input).value = air
                app.screen.query_one("#air2", Input).value = "HR=50"
                app.screen.query_one("PsychroView").calculate()
                await pilot.pause()
            assert "Error" not in str(app.screen.query_one("#psychro-message").render())
            assert "Proceso 1 → 2" in str(app.screen.query_one("#psychro-process").render())

    run(test)


def test_export_keeps_white_background_with_any_theme(tmp_path):
    from sextant.evaluator import evaluate
    from sextant.tui.plot_view import PlotApp

    async def test():
        app = PlotApp(evaluate("plot(sin(x), (x, 0, 3))", {}), "ansi-dark")
        async with app.run_test() as pilot:
            await pilot.pause()
            assert app.theme == "ansi-dark"
            await pilot.press("e")
            box = app.screen.query_one(Input)
            box.value = str(tmp_path / "g.svg")
            await pilot.press("enter")
            await pilot.pause()
        svg = (tmp_path / "g.svg").read_text(encoding="utf-8")
        assert "fill: #ffffff" in svg

    run(test)
