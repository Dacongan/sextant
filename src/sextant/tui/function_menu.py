"""Menú de funciones (Ctrl+F en la Hoja): categorías, funciones y su formulario.

A la izquierda, las categorías; en el centro, sus funciones con la etiqueta de su
docstring; a la derecha, el formulario de la función elegida con su vista previa.
Enter en el formulario cierra el menú y devuelve (prefijo, llamada) a la Hoja,
que inserta la línea. Qué funciones salen y cómo se escribe la llamada lo decide
menu.py.
"""

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import OptionList, Select, Static
from textual.widgets.option_list import Option

from sextant.menu import catalog, label
from sextant.tui.module_tab import FunctionForm, SheetForm

TITLE = "Funciones"
HINT = "↑↓ elegir · Enter o Tab pasa a la columna siguiente · Enter en el formulario inserta · Esc cierra"


def custom_form(name: str) -> SheetForm | None:
    """Formulario a medida de Termo (estado) y Psicro (aire); None para las demás."""
    if name == "estado":
        from sextant.tui.thermo_tab import ThermoForm
        return ThermoForm()
    if name == "aire":
        from sextant.tui.psychro_tab import PsychroForm
        return PsychroForm()
    return None


class FunctionMenu(ModalScreen):
    """Ventana del menú. Devuelve (prefijo, llamada) o None si se cierra con Esc."""

    DEFAULT_CSS = """
    FunctionMenu { align: center middle; }
    FunctionMenu #menu { width: 95%; height: 90%; border: round $accent;
                         background: $background; border-title-color: $accent; }
    FunctionMenu #menu-categories { width: 20; border: none; border-right: vkey $secondary;
                                    background: $background; }
    FunctionMenu #menu-functions { width: 2fr; border: none; border-right: vkey $secondary;
                                   background: $background; }
    FunctionMenu #menu-form { width: 3fr; }
    FunctionMenu #menu-hint { height: 1; padding: 0 1; color: $secondary; }
    """

    BINDINGS = [Binding("escape", "close", "Cerrar")]

    def __init__(self) -> None:
        super().__init__()
        self.menu = catalog()
        self.categories = list(self.menu)

    def compose(self) -> ComposeResult:
        with Vertical(id="menu") as box:
            box.border_title = TITLE
            with Horizontal():
                yield OptionList(*self.categories, id="menu-categories")
                yield OptionList(id="menu-functions")
                yield VerticalScroll(id="menu-form")
            yield Static(Text(HINT), id="menu-hint")

    def on_mount(self) -> None:
        categories = self.query_one("#menu-categories", OptionList)
        categories.highlighted = 0
        categories.focus()

    @property
    def entries(self) -> list:
        """Funciones (nombre, función) de la categoría elegida."""
        index = self.query_one("#menu-categories", OptionList).highlighted or 0
        return self.menu[self.categories[index]]

    def on_option_list_option_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        if event.option_list.id == "menu-categories":
            self.fill_functions()
        else:
            self.show_form(self.entries[event.option_index])

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Enter en una lista: pasa a la columna siguiente."""
        if event.option_list.id == "menu-categories":
            self.query_one("#menu-functions", OptionList).focus()
        else:
            self.focus_form()

    def fill_functions(self) -> None:
        functions = self.query_one("#menu-functions", OptionList)
        functions.clear_options()
        functions.add_options(
            Option(Text.assemble((name, "bold"), "  ", label(func)), id=name)
            for name, func in self.entries)
        functions.highlighted = 0

    def show_form(self, entry: tuple) -> None:
        """Pone a la derecha el formulario de la función (el a medida, si lo tiene)."""
        name, func = entry
        box = self.query_one("#menu-form", VerticalScroll)
        box.remove_children()
        box.mount(custom_form(name) or FunctionForm(name, func))

    def focus_form(self) -> None:
        fields = self.query("#menu-form Input, #menu-form Select")
        if fields:
            fields.first().focus()

    def on_sheet_form_chosen(self, event: SheetForm.Chosen) -> None:
        self.dismiss((event.prefix, event.call))

    def action_close(self) -> None:
        """Esc: si hay un desplegable abierto lo cierra él; si no, se cierra el menú."""
        if isinstance(self.focused, Select) and self.focused.expanded:
            return
        self.dismiss(None)
