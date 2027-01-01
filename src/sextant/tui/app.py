"""Aplicación Textual: la Hoja y, encima, las herramientas que se abren con Ctrl+P (Termodinámica,
Psicrometría, Materiales...). Cada una ocupa toda la pantalla y con Esc se vuelve a la Hoja."""

from collections.abc import Iterable
from functools import partial
from pathlib import Path

from textual.app import ComposeResult, SystemCommand
from textual.binding import Binding
from textual.command import CommandPalette, DiscoveryHit
from textual.screen import Screen
from textual.system_commands import SystemCommandsProvider
from textual.theme import ThemeProvider

from sextant import SIGNATURE, __version__, recovery
from sextant.config import decimal_mark, save_config, save_digits, uncertainty_digits
from sextant.i18n import save_language, tr
from sextant.tui.dialogs import Dialog, offer_copies
from sextant.tui.key_bar import KeyFooter
from sextant.tui.sheet_tab import SheetTab
from sextant.tui.theme import ThemedApp, save_theme


SEARCH_COMMANDS = tr("Buscar un comando…")
SEARCH_THEMES = tr("Buscar un tema…")
# Las herramientas, en el orden en que salen en Ctrl+P: nombre → (título, ayuda).
TOOLS = {
    "thermo": (tr("Termodinámica"), tr("Estados y saturación de un fluido, con su diagrama")),
    "psychro": (tr("Psicrometría"), tr("Aire húmedo: estados, procesos y diagrama psicrométrico")),
    "materials": (tr("Materiales"), tr("Catálogo con ficha, diagrama de Ashby y curva σ-ε")),
    "elements": (tr("Tabla periódica"), tr("Los 118 elementos y sus propiedades")),
    "naval": (tr("Ingeniería naval"), tr("Casco en 3D, hidrostáticas y estabilidad")),
    "circuits": (tr("Circuitos"), tr("Dibujar un circuito y copiar su código circuitikz")),
    "structures": (tr("Estructuras"), tr("Dibujar una viga, un pórtico o un arco y copiar su código TikZ")),
}
EDITORS = ("circuits", "structures")     # las herramientas que abren y guardan archivos


def tool_screen(name: str) -> Screen:
    """La pantalla de una herramienta. Se importa al abrirla, para que la Hoja arranque rápido."""
    if name == "thermo":
        from sextant.tui.thermo_view import ThermoScreen
        return ThermoScreen()
    if name == "psychro":
        from sextant.tui.psychro_view import PsychroScreen
        return PsychroScreen()
    if name == "materials":
        from sextant.tui.materials_view import MaterialsScreen
        return MaterialsScreen()
    if name == "elements":
        from sextant.tui.elements_view import ElementsScreen
        return ElementsScreen()
    if name == "circuits":
        from sextant.tui.circuit_view import CircuitScreen
        return CircuitScreen()
    if name == "structures":
        from sextant.tui.structure_view import StructureScreen
        return StructureScreen()
    from sextant.tui.naval_view import NavalScreen
    return NavalScreen()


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


class SextantApp(ThemedApp):
    """Sextant: calculadora de ingeniería.

    Teclado: Ctrl+P abre las herramientas y los ajustes; Esc vuelve a la Hoja.
    """

    TITLE = "Sextant"
    CSS = """
    /* Casillas de una línea: el fondo dice dónde se escribe, y el foco, cuál está activa. */
    Input.-textual-compact, Select.-textual-compact > SelectCurrent, FluidField .catalog-button {
        background: $field; color: $field-text; }
    Input.-textual-compact, Select.-textual-compact > SelectCurrent { padding: 0 1; }
    Select.-textual-compact SelectCurrent Static#label { color: $field-empty; }
    Select.-textual-compact SelectCurrent.-has-value Static#label { color: $field-text; }
    Input.-textual-compact:focus, Select.-textual-compact:focus > SelectCurrent {
        background: $field-active; color: $field-active-text; }

    TextArea > .text-area--placeholder { color: $hint; }

    /* Fila marcada en los menús: en ámbar la de la lista activa, apagada la de las otras. */
    FunctionMenu OptionList > .option-list--option-highlighted {
        color: $marked; background: $field; text-style: bold; }
    FunctionMenu OptionList:focus > .option-list--option-highlighted,
    FluidCatalog OptionList > .option-list--option-highlighted {
        color: $on-accent; background: $accent; text-style: bold; }

    CommandPalette > Vertical, CommandPalette #--results { width: 76; max-width: 100%; }
    """
    COMMANDS = {Commands}
    # Tamaños de terminal que miran los estilos de las pantallas y de los menús.
    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (72, "-medium"), (116, "-wide"), (150, "-huge")]
    VERTICAL_BREAKPOINTS = [(0, "-short"), (36, "-tall")]
    BINDINGS = [
        Binding("ctrl+q", "quit", tr("Salir")),
        Binding("ctrl+p", "command_palette", tr("Herramientas"), show=False,
                priority=True),   # el pie la enseña siempre a la derecha
    ]

    def __init__(self, tool: str = "", path: str | None = None, theme: str | None = None) -> None:
        super().__init__(theme)
        self.tool = tool          # herramienta que se abre al arrancar: "thermo"...; "" es la Hoja
        self.path = path          # archivo que se abre al arrancar: una hoja o, con una de EDITORS, su dibujo
        self.session: dict = {}   # variables de la Hoja; las usan también los formularios
        # Sin animaciones: menos redibujados y la terminal va más fluida.
        self.animation_level = "none"

    def compose(self) -> ComposeResult:
        yield SheetTab(None if self.tool in EDITORS else self.path)
        # La firma va en la misma línea que los atajos; si no cabe entera, solo la versión.
        yield KeyFooter(notes=(SIGNATURE, f"Sextant {__version__}"))

    def call_from_thread(self, callback, *args, **kwargs):
        """Lo que acaba en un hilo mientras Sextant se cierra ya no tiene dónde enseñarse: se deja."""
        def run():
            return callback(*args, **kwargs) if self.is_running else None
        return super().call_from_thread(run)

    def on_mount(self) -> None:
        for box in self.query("Input, TextArea"):
            box.cursor_blink = False   # el parpadeo obliga a redibujar sin parar
        self.query_one("SheetTab TextArea").focus()
        if self.tool:
            self.open_tool(self.tool)
        if self.path is None:
            self.query_one(SheetTab).offer_recovery(partial(self.offer_drawings, EDITORS))
        elif self.tool in EDITORS:
            self.offer_drawings((self.tool,))
        else:
            self.query_one(SheetTab).offer_recovery()
        # SymPy, NumPy y CoolProp se cargan en segundo plano: el primer cálculo no espera.
        self.run_worker(_preload_libraries, thread=True)

    def watch_theme(self, name: str) -> None:
        """El tema elegido en la paleta (Ctrl+P → tema) se guarda para la próxima vez."""
        if name != self.saved_theme:
            self.saved_theme = name
            save_theme(name)

    def get_system_commands(self, screen) -> Iterable[SystemCommand]:
        """Paleta de comandos (Ctrl+P): primero lo que se abre y después los ajustes."""
        if screen is not self.default_screen:
            yield SystemCommand(tr("Hoja"), tr("Volver a la Hoja"), self.close_tools)
        for name, (title, help_text) in TOOLS.items():
            yield SystemCommand(title, help_text, partial(self.open_tool, name))
        yield SystemCommand(tr("Exportar a LaTeX"), tr("Guardar la hoja en un archivo .tex, con sus gráficas"),
                            self.export_latex)
        yield SystemCommand(tr("Tema"), tr("Cambiar los colores de la interfaz"), self.action_change_theme)
        # Los dos idiomas, para encontrarlo aunque no se entienda el que está puesto.
        yield SystemCommand("Idioma · Language: Español", tr("Abrir Sextant en español"),
                            partial(self.change_language, "es"))
        yield SystemCommand("Idioma · Language: English", tr("Abrir Sextant en inglés"),
                            partial(self.change_language, "en"))
        other = 3 - uncertainty_digits()
        yield SystemCommand(tr("Incertidumbre con {} cifras", 2) if other == 2 else tr("Incertidumbre con 1 cifra"),
                            tr("P = 1058 ± 28 W, en vez de 1060 ± 30 W") if other == 2 else
                            tr("P = 1060 ± 30 W, en vez de 1058 ± 28 W"), partial(self.change_digits, other))
        if decimal_mark() == ".":
            yield SystemCommand(tr("Gráficas con coma decimal"), tr("0,5 en vez de 0.5, en las gráficas que se exportan"),
                                partial(self.change_decimal, ","))
        else:
            yield SystemCommand(tr("Gráficas con punto decimal"), tr("0.5 en vez de 0,5, en las gráficas que se exportan"),
                                partial(self.change_decimal, "."))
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

    async def action_quit(self) -> None:
        """Sale de Sextant (Ctrl+Q y Ctrl+P → Salir); con cambios sin guardar, pregunta antes."""
        ask = partial(self.query_one(SheetTab).confirm_changes, self.leave, tr("Salir sin guardar"))
        for name in EDITORS:                  # cada pregunta, al contestarla, lleva a la siguiente
            if self.is_screen_installed(name):
                ask = partial(self.get_screen(name).confirm_changes, ask, tr("Salir sin guardar"))
        ask()

    def leave(self) -> None:
        self.query_one(SheetTab).drop_copy()
        for name in EDITORS:
            if self.is_screen_installed(name):
                self.get_screen(name).drop_copy()
        self.exit()

    def offer_drawings(self, names: tuple[str, ...]) -> None:
        """Al abrir: si algún circuito o alguna estructura se quedó sin guardar, ofrece recuperarlo."""
        if not names:
            return
        name, then = names[0], partial(self.offer_drawings, names[1:])
        path = Path(self.path).expanduser() if self.path and self.tool == name else None
        copies = recovery.find_copies(path, **{name: True})
        if not copies:
            then()
            return
        if name == "circuits":
            from sextant.tui.circuit_view import copy_preview
            title, unnamed = tr("Sextant se cerró sin guardar este circuito"), tr("circuito sin guardar")
        else:
            from sextant.tui.structure_view import copy_preview
            title, unnamed = tr("Sextant se cerró sin guardar esta estructura"), tr("estructura sin guardar")
        offer_copies(self, copies, title, unnamed, copy_preview, partial(self.recover_drawing, name), then)

    def recover_drawing(self, name: str, lock, copy) -> None:
        self.open_tool(name)
        self.get_screen(name).recover(lock, copy)

    def action_command_palette(self) -> None:
        # Con una pregunta abierta no hay paleta: primero se contesta.
        if not CommandPalette.is_open(self) and not isinstance(self.screen, Dialog):
            self.push_screen(CommandPalette(placeholder=SEARCH_COMMANDS, id="--command-palette"))

    def change_language(self, name: str) -> None:
        """Guarda el idioma; los textos se eligen al arrancar, así que vale desde la próxima vez."""
        save_language(name)
        self.notify(tr("Idioma guardado: cierra Sextant y vuelve a abrirlo"))

    def change_digits(self, digits: int) -> None:
        """Guarda las cifras de la incertidumbre y vuelve a escribir los resultados de la Hoja."""
        save_digits(digits)
        self.query_one(SheetTab).repaint()

    def change_decimal(self, mark: str) -> None:
        """Guarda cómo se escriben los decimales en las gráficas que se exporten desde ahora."""
        save_config("decimal", mark)
        self.notify(tr("Las próximas gráficas que exportes llevarán coma decimal") if mark == "," else
                    tr("Las próximas gráficas que exportes llevarán punto decimal"))

    def search_themes(self) -> None:
        self.push_screen(CommandPalette(providers=[ThemeProvider], placeholder=SEARCH_THEMES))

    def open_tool(self, name: str) -> None:
        """Abre una herramienta encima de la Hoja, en lugar de la que hubiera.

        La primera vez se crea y se guarda, así que al volver a ella sigue como se dejó.
        """
        if not self.is_screen_installed(name):
            screen = tool_screen(name)
            if name == self.tool and name in EDITORS:
                screen.start_path = self.path
            self.install_screen(screen, name)
        if self.screen is not self.get_screen(name):
            self.close_tools()
            self.push_screen(name)

    def export_latex(self) -> None:
        """Ctrl+P → Exportar a LaTeX: lo mismo que Ctrl+L en la Hoja."""
        self.close_tools()
        self.query_one(SheetTab).action_latex()

    def close_tools(self) -> None:
        """Vuelve a la Hoja: cierra todo lo que haya encima."""
        while len(self.screen_stack) > 1:
            self.pop_screen()


def run(tool: str = "", path: str | None = None, theme: str | None = None) -> None:
    """Arranca la interfaz en la Hoja, con el archivo .sx dado, o con una herramienta de TOOLS
    abierta encima ("thermo", "naval"...). Al cerrarla queda la Hoja.
    Con "circuits", el archivo es .sxc, y con "structures", .sxe."""
    SextantApp(tool, path, theme).run()
