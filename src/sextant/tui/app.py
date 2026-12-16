"""Aplicación Textual: pestaña Calc y una pestaña por cada módulo con TAB_NAME, en el orden de TAB_ORDER."""

import importlib
import importlib.util
import pkgutil
from collections.abc import Iterable
from functools import partial

from rich.text import Text
from textual.app import App, ComposeResult, SystemCommand
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.theme import Theme
from textual.widgets import Footer, Input, RichLog, Static, TabbedContent, TabPane, Tabs

import sextant.modules
from sextant import SIGNATURE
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
    """Módulos de sextant.modules que declaran TAB_NAME, ordenados por su TAB_ORDER."""
    modules = []
    for info in pkgutil.iter_modules(sextant.modules.__path__):
        module = importlib.import_module(f"sextant.modules.{info.name}")
        if hasattr(module, "TAB_NAME"):
            modules.append(module)
    # Un módulo sin TAB_ORDER va al final (un test exige que todos lo declaren).
    return sorted(modules, key=lambda m: getattr(m, "TAB_ORDER", 1000))


def tab_id(module) -> str:
    """Id de la pestaña de un módulo: el nombre de su archivo (thermo, phasors...)."""
    return module.__name__.rsplit(".", 1)[-1]


def build_tab(module):
    """La vista propia de tui/<módulo>_tab.py si existe; si no, la pestaña de formularios."""
    name = f"sextant.tui.{tab_id(module)}_tab"
    if importlib.util.find_spec(name) is None:
        return build_module_tab(module)
    # Se importa aquí porque las vistas propias usan los colores de este archivo.
    return importlib.import_module(name).build_tab()


def _preload_libraries() -> None:
    """Importa las librerías pesadas mientras el usuario empieza a escribir."""
    import numpy  # noqa: F401
    import sympy  # noqa: F401
    import CoolProp.CoolProp  # noqa: F401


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
        from sextant.tui.plot_view import PlotScreen, is_plot

        if is_plot(result):
            # La gráfica se abre en el visor; en el historial queda una línea.
            names = ", ".join(s.label for s in result.series)
            saved = f" · guardada en {result.file}" if result.file else ""
            log.write(Text(f"Gráfica {result.dim}D: {names}{saved}  (ans la vuelve a abrir)",
                           style=GREEN))
            self.app.push_screen(PlotScreen(result))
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
    """Sextant: calculadora de ingeniería.

    Teclado: Esc lleva a la barra de pestañas; ahí ←/→ o 1-8 eligen pestaña
    y Enter o ↓ entran en ella.
    """

    TITLE = "Sextant"
    # La firma va en la misma línea que los atajos, a la derecha y en gris tenue.
    CSS = """
    #bottom { dock: bottom; height: 1; }
    #bottom Footer { dock: none; width: 1fr; }
    #signature { width: auto; max-width: 50%; padding: 0 1; color: $secondary;
                 background: $panel; text-wrap: nowrap; text-overflow: ellipsis; }
    """
    BINDINGS = [
        Binding("escape", "focus_tabs", "Pestañas"),
        Binding("1", "pick_tab(1)", "Elegir", key_display="1-9"),
        *[Binding(str(n), f"pick_tab({n})", show=False) for n in range(2, 10)],
        Binding("enter", "enter_tab", "Entrar"),
        Binding("down", "enter_tab", show=False),
        Binding("ctrl+q", "quit", "Salir"),
    ]

    def __init__(self, tab: str = "calc") -> None:
        super().__init__()
        self.start_tab = tab      # pestaña con la que se abre: "calc", "thermo"...
        self.session: dict = {}   # ans y variables, compartidas por todas las pestañas
        self.modules = discover_modules()
        # Sin animaciones: menos redibujados y la terminal va más fluida.
        self.animation_level = "none"

    def compose(self) -> ComposeResult:
        with TabbedContent(initial=self.start_tab):
            with TabPane("Calc", id="calc"):
                yield CalcTab()
            for module in self.modules:
                with TabPane(module.TAB_NAME, id=tab_id(module)):
                    yield build_tab(module)
        with Horizontal(id="bottom"):
            yield Footer()
            yield Static(SIGNATURE, id="signature")

    def on_mount(self) -> None:
        self.register_theme(THEME)
        self.theme = "sextant"
        for box in self.query(Input):
            box.cursor_blink = False   # el parpadeo obliga a redibujar sin parar
        if self.start_tab == "calc":
            self.query_one(CalcTab).query_one(Input).focus()
        else:
            self.call_after_refresh(self.action_enter_tab)
        # SymPy, NumPy y CoolProp se cargan en segundo plano: el primer cálculo no espera.
        self.run_worker(_preload_libraries, thread=True)

    def check_action(self, action: str, parameters: tuple) -> bool:
        """Los números, Enter y ↓ solo cambian de pestaña si el foco está en la barra."""
        if action in ("pick_tab", "enter_tab"):
            return isinstance(self.focused, Tabs)
        return True

    def get_system_commands(self, screen) -> Iterable[SystemCommand]:
        """Paleta de comandos (Ctrl+P): los de Textual y una entrada por pestaña."""
        yield from super().get_system_commands(screen)
        for tabs in screen.query(TabbedContent):
            for pane in tabs.query(TabPane):
                label = str(tabs.get_tab(pane.id).label)
                yield SystemCommand(f"Pestaña {label}", f"Ir a la pestaña {label}",
                                    partial(self.open_tab, pane.id))

    def open_tab(self, tab: str) -> None:
        """Va a una pestaña y pone el cursor en su primera casilla."""
        self.query_one(TabbedContent).active = tab
        self.call_after_refresh(self.action_enter_tab)

    def action_focus_tabs(self) -> None:
        self.query_one(TabbedContent).query_one(Tabs).focus()

    def action_pick_tab(self, number: int) -> None:
        tabs = self.query_one(TabbedContent)
        panes = list(tabs.query(TabPane))
        if number <= len(panes):
            tabs.active = panes[number - 1].id

    def action_enter_tab(self) -> None:
        """Pone el cursor en la primera casilla de la pestaña activa."""
        pane = self.query_one(TabbedContent).active_pane
        if pane is not None:
            boxes = pane.query(Input)
            if boxes:
                boxes.first().focus()


def run(tab: str = "calc") -> None:
    """Arranca la interfaz en la pestaña indicada."""
    SextantApp(tab).run()
