"""Aplicación Textual: pestaña Hoja y una pestaña por cada módulo con TAB_NAME (Termo y Psicro),
en el orden de TAB_ORDER. Las funciones de los demás módulos se usan desde la Hoja."""

import importlib
import pkgutil
from collections.abc import Iterable
from functools import partial

from textual.app import App, ComposeResult, SystemCommand
from textual.binding import Binding
from textual.command import CommandPalette, DiscoveryHit
from textual.containers import Horizontal
from textual.system_commands import SystemCommandsProvider
from textual.theme import ThemeProvider
from textual.widgets import Footer, Static, TabbedContent, TabPane, Tabs

import sextant.modules
from sextant import SIGNATURE, __version__
from sextant.i18n import save_language, tr
from sextant.tui.sheet_tab import SheetTab
from sextant.tui.theme import SEXTANT, load_theme, save_theme


SEARCH_COMMANDS = tr("Buscar un comando…")
SEARCH_THEMES = tr("Buscar un tema…")
NAVAL_COMMAND = (tr("Ingeniería naval"), tr("Casco en 3D, hidrostáticas y estabilidad"))
ELEMENTS_COMMAND = (tr("Tabla periódica"), tr("Los 118 elementos y sus propiedades"))
MATERIALS_COMMAND = (tr("Materiales"), tr("Catálogo con ficha, diagrama de Ashby y curva σ-ε"))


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
    """La vista de la pestaña de un módulo, en tui/<módulo>_tab.py."""
    return importlib.import_module(f"sextant.tui.{tab_id(module)}_tab").build_tab()


def _preload_libraries() -> None:
    """Importa las librerías pesadas mientras el usuario empieza a escribir."""
    import numpy  # noqa: F401
    import sympy  # noqa: F401
    import CoolProp  # noqa: F401  (el paquete, nunca un submódulo: ver thermo._cp)


class Commands(SystemCommandsProvider):
    """Los comandos de la paleta en el orden de get_system_commands, no por orden alfabético."""

    async def discover(self):
        for name, help_text, callback, shown in self.app.get_system_commands(self.screen):
            if shown:
                yield DiscoveryHit(name, callback, help=help_text)


class SextantApp(App):
    """Sextant: calculadora de ingeniería.

    Teclado: Esc lleva a la barra de pestañas; ahí ←/→ o 1-3 eligen pestaña
    y Enter o ↓ entran en ella.
    """

    TITLE = "Sextant"
    # La firma va en la misma línea que los atajos, a la derecha y en gris tenue.
    CSS = """
    #bottom { dock: bottom; height: 1; }
    #bottom Footer { dock: none; width: 1fr; }
    #signature, #version { width: auto; padding: 0 1; color: $secondary; background: $panel; }
    /* La firma entera solo si no quita sitio a los atajos; si no, la versión. */
    #signature { display: none; }
    .-huge #signature { display: block; }
    .-huge #version, .-medium #version, .-narrow #version { display: none; }

    /* Casillas de una línea: el fondo dice dónde se escribe, y el foco, cuál está activa. */
    Input.-textual-compact, Select.-textual-compact > SelectCurrent {
        background: $secondary 30%; padding: 0 1; }
    FluidField .catalog-button { background: $secondary 30%; }
    Input.-textual-compact:focus, Select.-textual-compact:focus > SelectCurrent {
        background: $accent 30%; }

    /* Fila marcada en los menús: en ámbar la de la lista activa, apagada la de las otras. */
    FunctionMenu OptionList > .option-list--option-highlighted {
        color: $accent; background: $secondary 30%; text-style: bold; }
    FunctionMenu OptionList:focus > .option-list--option-highlighted,
    FluidCatalog OptionList > .option-list--option-highlighted {
        color: $background; background: $accent; text-style: bold; }

    CommandPalette > Vertical, CommandPalette #--results { width: 76; max-width: 100%; }

    /* Los temas ANSI usan los colores de la terminal, que no se pueden mezclar con el fondo. */
    Input.-textual-compact:ansi, Select.-textual-compact:ansi > SelectCurrent,
    FluidField .catalog-button:ansi { background: ansi_bright_black; color: ansi_bright_white; }
    Select.-textual-compact:ansi SelectCurrent Static#label { color: ansi_bright_white; }
    Input.-textual-compact:ansi:focus, Select.-textual-compact:ansi:focus > SelectCurrent {
        background: $accent; color: ansi_black; }
    FunctionMenu OptionList:ansi > .option-list--option-highlighted {
        color: ansi_bright_white; background: ansi_bright_black; }
    FunctionMenu OptionList:ansi:focus > .option-list--option-highlighted,
    FluidCatalog OptionList:ansi > .option-list--option-highlighted {
        color: ansi_black; background: $accent; }
    """
    COMMANDS = {Commands}
    # Tamaños de terminal que miran los estilos de las pestañas y de los menús.
    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (72, "-medium"), (116, "-wide"), (150, "-huge")]
    VERTICAL_BREAKPOINTS = [(0, "-short"), (36, "-tall")]
    BINDINGS = [
        Binding("escape", "focus_tabs", tr("Pestañas")),
        Binding("1", "pick_tab(1)", tr("Elegir"), key_display="1-3"),
        *[Binding(str(n), f"pick_tab({n})", show=False) for n in range(2, 4)],
        Binding("enter", "enter_tab", tr("Entrar")),
        Binding("down", "enter_tab", show=False),
        Binding("ctrl+q", "quit", tr("Salir")),
        Binding("ctrl+p", "command_palette", tr("Comandos"), show=False, priority=True),
    ]

    def __init__(self, tab: str = "hoja", path: str | None = None,
                 theme: str | None = None, naval: bool = False,
                 elements: bool = False, materials: bool = False) -> None:
        super().__init__()
        # Tema: el de --theme (solo esta sesión), si no el guardado y si no, sextant.
        self.register_theme(SEXTANT)
        self.saved_theme = theme or load_theme() or SEXTANT.name
        self.theme = self.saved_theme
        self.start_tab = tab      # pestaña con la que se abre: "hoja", "thermo"...
        self.path = path          # hoja .sx que se abre al arrancar
        self.start_naval = naval  # abrir encima la pantalla de ingeniería naval
        self.start_elements = elements  # abrir encima la tabla periódica
        self.start_materials = materials    # abrir encima el catálogo de materiales
        self.session: dict = {}   # variables de la Hoja; las usan también los formularios
        self.modules = discover_modules()
        # Sin animaciones: menos redibujados y la terminal va más fluida.
        self.animation_level = "none"

    def compose(self) -> ComposeResult:
        with TabbedContent(initial=self.start_tab):
            with TabPane(tr("Hoja"), id="hoja"):
                yield SheetTab(self.path)
            for module in self.modules:
                with TabPane(module.TAB_NAME, id=tab_id(module)):
                    yield build_tab(module)
        with Horizontal(id="bottom"):
            yield Footer()
            yield Static(SIGNATURE, id="signature")
            yield Static(f"Sextant {__version__}", id="version")

    def on_mount(self) -> None:
        for box in self.query("Input, TextArea"):
            box.cursor_blink = False   # el parpadeo obliga a redibujar sin parar
        if self.start_tab == "hoja":
            self.query_one("SheetTab TextArea").focus()
        else:
            self.call_after_refresh(self.action_enter_tab)
        if self.start_naval:
            self.open_naval()
        if self.start_elements:
            self.open_elements()
        if self.start_materials:
            self.open_materials()
        # SymPy, NumPy y CoolProp se cargan en segundo plano: el primer cálculo no espera.
        self.run_worker(_preload_libraries, thread=True)

    def watch_theme(self, name: str) -> None:
        """El tema elegido en la paleta (Ctrl+P → tema) se guarda para la próxima vez."""
        if name != self.saved_theme:
            self.saved_theme = name
            save_theme(name)

    def check_action(self, action: str, parameters: tuple) -> bool:
        """Los números, Enter y ↓ solo cambian de pestaña si el foco está en la barra."""
        if action in ("pick_tab", "enter_tab"):
            return isinstance(self.focused, Tabs)
        return True

    def get_system_commands(self, screen) -> Iterable[SystemCommand]:
        """Paleta de comandos (Ctrl+P): primero lo que se abre y después los ajustes."""
        for tabs in screen.query(TabbedContent):
            for pane in tabs.query(TabPane):
                label = str(tabs.get_tab(pane.id).label)
                yield SystemCommand(tr("Pestaña {}", label), tr("Ir a la pestaña {}", label),
                                    partial(self.open_tab, pane.id))
        yield SystemCommand(*MATERIALS_COMMAND, self.open_materials)
        yield SystemCommand(*ELEMENTS_COMMAND, self.open_elements)
        yield SystemCommand(*NAVAL_COMMAND, self.open_naval)
        yield SystemCommand(tr("Tema"), tr("Cambiar los colores de la interfaz"), self.action_change_theme)
        # Los dos idiomas, para encontrarlo aunque no se entienda el que está puesto.
        yield SystemCommand("Idioma · Language: Español", tr("Abrir Sextant en español"),
                            partial(self.change_language, "es"))
        yield SystemCommand("Idioma · Language: English", tr("Abrir Sextant en inglés"),
                            partial(self.change_language, "en"))
        if screen.query("HelpPanel"):
            yield SystemCommand(tr("Teclas"), tr("Ocultar el panel de teclas"), self.action_hide_help_panel)
        else:
            yield SystemCommand(tr("Teclas"), tr("Ver las teclas que se pueden usar aquí"),
                                self.action_show_help_panel)
        if screen.maximized is not None:
            yield SystemCommand(tr("Restaurar"), tr("Volver al tamaño normal"), screen.action_minimize)
        elif screen.focused is not None and screen.focused.allow_maximize:
            yield SystemCommand(tr("Maximizar"), tr("Ampliar la zona activa a toda la pantalla"),
                                screen.action_maximize)
        yield SystemCommand(tr("Captura"), tr("Guardar la pantalla como imagen SVG"),
                            lambda: self.set_timer(0.1, self.deliver_screenshot))
        yield SystemCommand(tr("Salir"), tr("Cerrar Sextant"), self.action_quit)

    def action_command_palette(self) -> None:
        if not CommandPalette.is_open(self):
            self.push_screen(CommandPalette(placeholder=SEARCH_COMMANDS, id="--command-palette"))

    def change_language(self, name: str) -> None:
        """Guarda el idioma; los textos se eligen al arrancar, así que vale desde la próxima vez."""
        save_language(name)
        self.notify(tr("Idioma guardado: cierra Sextant y vuelve a abrirlo"))

    def search_themes(self) -> None:
        self.push_screen(CommandPalette(providers=[ThemeProvider], placeholder=SEARCH_THEMES))

    def open_tab(self, tab: str) -> None:
        """Va a una pestaña y pone el cursor en su primera casilla."""
        self.query_one(TabbedContent).active = tab
        self.call_after_refresh(self.action_enter_tab)

    def open_naval(self) -> None:
        """Abre la pantalla de ingeniería naval encima de las pestañas."""
        from sextant.tui.naval_view import NavalScreen

        if not any(isinstance(screen, NavalScreen) for screen in self.screen_stack):
            self.push_screen(NavalScreen())

    def open_elements(self) -> None:
        """Abre la tabla periódica encima de las pestañas."""
        from sextant.tui.elements_view import ElementsScreen

        if not any(isinstance(screen, ElementsScreen) for screen in self.screen_stack):
            self.push_screen(ElementsScreen())

    def open_materials(self) -> None:
        """Abre el catálogo de materiales encima de las pestañas."""
        from sextant.tui.materials_view import MaterialsScreen

        if not any(isinstance(screen, MaterialsScreen) for screen in self.screen_stack):
            self.push_screen(MaterialsScreen())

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
            boxes = pane.query("TextArea, Input")
            if boxes:
                boxes.first().focus()


def run(tab: str = "hoja", path: str | None = None, theme: str | None = None,
        naval: bool = False, elements: bool = False, materials: bool = False) -> None:
    """Arranca la interfaz en la pestaña indicada (y en la Hoja, con el archivo .sx dado).

    Con naval=True abre encima la pantalla de ingeniería naval; con elements=True, la tabla
    periódica, y con materials=True, el catálogo de materiales. Al cerrarlas queda la Hoja.
    """
    SextantApp(tab, path, theme, naval, elements, materials).run()
