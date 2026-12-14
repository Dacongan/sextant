"""Aplicación Textual: pestaña Calc y una pestaña por cada módulo con TAB_NAME."""

import importlib
import pkgutil

from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.theme import Theme
from textual.widgets import Footer, Input, RichLog, TabbedContent, TabPane

import sextant.modules
from sextant.evaluator import evaluate
from sextant.format import format_result
from sextant.tui.module_tab import build_module_tab

# Tema único de la app: terminal "hacker".
GREEN = "#33ff66"   # datos
AMBER = "#ffb000"   # punto activo, títulos
GREY = "#5f6f5f"    # ejes, bordes, texto tenue
RED = "#ff5555"     # errores

THEME = Theme(
    name="sextant",
    primary=GREEN,
    secondary=GREY,
    accent=AMBER,
    error=RED,
    foreground=GREEN,
    background="#000000",
    surface="#000000",
    panel="#0a0f0a",
    dark=True,
)


def discover_modules() -> list:
    """Módulos de sextant.modules que declaran TAB_NAME."""
    modules = []
    for info in pkgutil.iter_modules(sextant.modules.__path__):
        module = importlib.import_module(f"sextant.modules.{info.name}")
        if hasattr(module, "TAB_NAME"):
            modules.append(module)
    return modules


class CalcTab(Vertical):
    """Caja Calc: historial arriba y línea de entrada abajo. ↑/↓ recuperan expresiones."""

    DEFAULT_CSS = """
    CalcTab RichLog { height: 1fr; border: round $secondary; background: $background; }
    CalcTab Input { border: round $accent; }
    """

    BINDINGS = [
        ("up", "history(-1)", "Anterior"),
        ("down", "history(1)", "Siguiente"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.inputs: list[str] = []   # expresiones escritas, para ↑/↓
        self.position = 0

    def compose(self) -> ComposeResult:
        yield RichLog(wrap=True)
        yield Input(placeholder="Expresión (ej. (3+4j)*(2-1j), solve(x^2-2, x), a = 5)")

    def on_input_submitted(self, event: Input.Submitted) -> None:
        expr = event.value.strip()
        if not expr:
            return
        event.input.value = ""
        self.inputs.append(expr)
        self.position = len(self.inputs)

        log = self.query_one(RichLog)
        log.write(Text(f"› {expr}", style=GREY))
        try:
            result = evaluate(expr, self.app.session)
        except Exception as error:
            log.write(Text(f"Error: {error}", style=RED))
            return
        log.write(Text(format_result(result), style=GREEN))

    def action_history(self, step: int) -> None:
        if not self.inputs:
            return
        self.position = max(0, min(len(self.inputs), self.position + step))
        box = self.query_one(Input)
        box.value = self.inputs[self.position] if self.position < len(self.inputs) else ""
        box.cursor_position = len(box.value)


class SextantApp(App):
    """Sextant: calculadora de ingeniería."""

    TITLE = "Sextant"
    BINDINGS = [("ctrl+q", "quit", "Salir")]

    def __init__(self) -> None:
        super().__init__()
        self.session: dict = {}   # ans y variables, compartidas por todas las pestañas
        self.modules = discover_modules()

    def compose(self) -> ComposeResult:
        with TabbedContent():
            with TabPane("Calc", id="calc"):
                yield CalcTab()
            for module in self.modules:
                with TabPane(module.TAB_NAME, id=module.__name__.rsplit(".", 1)[-1]):
                    yield build_module_tab(module)
        yield Footer()

    def on_mount(self) -> None:
        self.register_theme(THEME)
        self.theme = "sextant"
        self.query_one(CalcTab).query_one(Input).focus()


def run() -> None:
    """Arranca la interfaz."""
    SextantApp().run()
