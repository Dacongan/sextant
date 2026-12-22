"""Menú de funciones (Ctrl+F en la Hoja): categorías, funciones y su formulario.

A la izquierda, las categorías; en el centro, sus funciones con la etiqueta de su
docstring; a la derecha, el formulario de la función elegida con su vista previa.
Se adapta al ancho de la terminal (los tamaños están en app.py): si es medio, del
centro solo quedan los nombres; si es estrecho, se ven las listas o el formulario.
Enter en el formulario cierra el menú y devuelve (prefijo, llamada) a la Hoja,
que inserta la línea. Qué funciones salen y cómo se escribe la llamada lo decide
menu.py.
"""

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.events import DescendantFocus
from textual.screen import ModalScreen
from textual.widgets import OptionList, Select, Static
from textual.widgets.option_list import Option

from sextant.menu import catalog, label
from sextant.tui.module_tab import FunctionForm, SheetForm

TITLE = "Funciones"
HINT_LISTS = "↑↓ elegir · Enter o Tab avanza · Esc cierra"
HINT_FORM = "Enter inserta la línea en la Hoja · Tab casilla siguiente · Esc cierra"
HINT_FORM_NARROW = "Enter inserta la línea · Esc vuelve a la lista"
NAME_WIDTH = 22   # columna de los nombres; con ancho medio, la lista corta justo ahí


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
    FunctionMenu #menu { width: 95%; height: 90%; max-width: 160; max-height: 46;
                         border: round $accent; background: $background;
                         border-title-color: $accent; border-title-style: bold; }
    FunctionMenu OptionList { height: 1fr; border: none; border-right: vkey $secondary;
                              background: $background; scrollbar-size-vertical: 1;
                              text-wrap: nowrap; text-overflow: ellipsis; }
    FunctionMenu OptionList:focus { border: none; border-right: vkey $accent;
                                    background-tint: $foreground 0%; }
    FunctionMenu #menu-categories { width: 18; }
    FunctionMenu #menu-functions { width: 1fr; }
    FunctionMenu #menu-form { width: 1fr; }
    FunctionMenu #menu-hint { height: 1; padding: 0 1; color: $secondary;
                              text-wrap: nowrap; text-overflow: ellipsis; }

    FunctionMenu.-short #menu, FunctionMenu.-medium #menu, FunctionMenu.-narrow #menu {
        width: 100%; height: 100%; }
    FunctionMenu.-medium #menu-functions { width: 25; text-overflow: clip; }
    FunctionMenu.-narrow #menu-form { display: none; }
    FunctionMenu.-narrow .-filling #menu-form { display: block; }
    FunctionMenu.-narrow .-filling OptionList { display: none; }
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
                yield Vertical(id="menu-form")
            yield Static(Text(HINT_LISTS), id="menu-hint")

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
            Option(Text.assemble((name.ljust(NAME_WIDTH), "bold"), (label(func), "dim")), id=name)
            for name, func in self.entries)
        functions.highlighted = 0

    def show_form(self, entry: tuple) -> None:
        """Pone a la derecha el formulario de la función (el a medida, si lo tiene)."""
        name, func = entry
        box = self.query_one("#menu-form", Vertical)
        box.remove_children()
        box.mount(custom_form(name) or FunctionForm(name, func))

    def focus_form(self) -> None:
        """Pasa al formulario. En estrecho antes hay que mostrarlo: el foco va después."""
        self.show_filling(True)
        self.call_after_refresh(self._focus_first_field)

    def _focus_first_field(self) -> None:
        fields = self.query("#menu-form Input, #menu-form Select")
        if fields:
            fields.first().focus()

    def show_filling(self, filling: bool) -> None:
        """Se está en el formulario (True) o en las listas: cambia la ayuda y, en estrecho, qué se ve."""
        self.query_one("#menu").set_class(filling, "-filling")
        hint = HINT_LISTS
        if filling:
            hint = HINT_FORM_NARROW if self.has_class("-narrow") else HINT_FORM
        self.query_one("#menu-hint", Static).update(Text(hint))

    def on_descendant_focus(self, event: DescendantFocus) -> None:
        self.show_filling(not isinstance(event.widget, OptionList) or
                          event.widget.id not in ("menu-categories", "menu-functions"))

    def on_sheet_form_chosen(self, event: SheetForm.Chosen) -> None:
        self.dismiss((event.prefix, event.call))

    def action_close(self) -> None:
        """Esc: cierra el menú; en estrecho, del formulario vuelve antes a la lista."""
        if isinstance(self.focused, Select) and self.focused.expanded:
            return   # el desplegable abierto lo cierra él
        if self.has_class("-narrow") and self.query_one("#menu").has_class("-filling"):
            self.show_filling(False)
            self.call_after_refresh(self.query_one("#menu-functions", OptionList).focus)
            return
        self.dismiss(None)
