"""Menú de funciones (Ctrl+F en la Hoja): categorías, funciones y su formulario.

A la izquierda, las categorías; en el centro, sus funciones con la etiqueta de su
docstring; a la derecha, el formulario de la función elegida con su vista previa.
Al escribir en las listas se busca una función en todas las categorías.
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
from textual.events import DescendantFocus, Key, Resize
from textual.screen import ModalScreen
from textual.widgets import Input, OptionList, Select, Static
from textual.widgets.option_list import Option

from sextant.i18n import tr
from sextant.menu import catalog, label, search
from sextant.tui.module_tab import FunctionForm, SheetForm

TITLE = tr("Funciones")
SEARCH = tr("Escribe para buscar una función: integral, media, mezcla…")
NOTHING_FOUND = tr("Ninguna función coincide")
HINT_LISTS = tr("↑↓ elegir · Enter o Tab avanza · escribe para buscar · Esc cierra")
HINT_SEARCH = tr("↓ o Enter va a la lista · Esc borra la búsqueda")
HINT_FORM = tr("Enter inserta la línea en la Hoja · Tab casilla siguiente · Esc cierra")
HINT_FORM_NARROW = tr("Enter inserta la línea · Esc vuelve a la lista")


def custom_form(name: str) -> SheetForm | None:
    """Formulario a medida de estado, gas_ideal y aire; None para las demás."""
    if name in ("estado", "state"):
        from sextant.tui.thermo_view import ThermoForm
        return ThermoForm()
    if name in ("gas_ideal", "ideal_gas"):
        from sextant.tui.thermo_view import IdealGasForm
        return IdealGasForm()
    if name in ("aire", "air"):
        from sextant.tui.psychro_view import PsychroForm
        return PsychroForm()
    return None


class FunctionMenu(ModalScreen):
    """Ventana del menú. Devuelve (prefijo, llamada) o None si se cierra con Esc."""

    DEFAULT_CSS = """
    FunctionMenu { align: center middle; }
    FunctionMenu #menu { width: 95%; height: 90%; max-width: 160; max-height: 46;
                         border: round $accent; background: $background;
                         border-title-color: $accent; border-title-style: bold; }
    FunctionMenu #menu-search { margin: 0 1 1 1; }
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

    BINDINGS = [Binding("escape", "close", tr("Cerrar"))]

    def __init__(self) -> None:
        super().__init__()
        self.menu = catalog()
        self.categories = list(self.menu)
        self.found: list | None = None      # lo encontrado; None si no se está buscando
        self.shown: str | None = None       # función del formulario que se ve

    def compose(self) -> ComposeResult:
        with Vertical(id="menu") as box:
            box.border_title = TITLE
            yield Input(placeholder=SEARCH, id="menu-search", compact=True,
                        select_on_focus=False)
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
        """Funciones (nombre, función) que se ven: las encontradas o las de la categoría."""
        if self.found is not None:
            return self.found
        index = self.query_one("#menu-categories", OptionList).highlighted or 0
        return self.menu[self.categories[index]]

    def on_key(self, event: Key) -> None:
        """Una letra en las listas empieza a buscar."""
        if isinstance(self.focused, OptionList) and event.is_printable and event.character:
            event.stop()
            box = self.query_one("#menu-search", Input)
            box.focus()
            box.insert_text_at_cursor(event.character)
        elif self.focused is self.query_one("#menu-search") and event.key == "down":
            event.stop()
            self.query_one("#menu-functions", OptionList).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "menu-search":
            text = event.value.strip()
            self.found = search(self.menu, text) if text else None
            self.fill_functions()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "menu-search":
            self.query_one("#menu-functions", OptionList).focus()

    def on_resize(self, event: Resize) -> None:
        self.call_after_refresh(self.fill_functions)

    async def on_option_list_option_highlighted(self, event: OptionList.OptionHighlighted) -> None:
        if event.option_list.id == "menu-functions":
            await self.show_form()
        elif event.option_list.has_focus or self.found is None:     # se elige otra categoría
            self.query_one("#menu-search", Input).value = ""
            self.found = None
            self.fill_functions()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        """Enter en una lista: pasa a la columna siguiente."""
        if event.option_list.id == "menu-categories":
            self.query_one("#menu-functions", OptionList).focus()
        else:
            self.focus_form()

    def fill_functions(self) -> None:
        """La lista, sin perder la función elegida: el nombre y, si cabe, debajo su etiqueta."""
        functions = self.query_one("#menu-functions", OptionList)
        chosen = functions.highlighted_option.id if functions.highlighted_option else None
        names = [name for name, _ in self.entries]
        functions.clear_options()
        if not names:
            functions.add_option(Option(NOTHING_FOUND, disabled=True))
            self.call_later(self.show_form)
            return
        short = self.has_class("-medium")
        functions.add_options(
            Option(Text(name, "bold") if short else
                   Text.assemble((name, "bold"), ("\n  " + label(func), "dim")), id=name)
            for name, func in self.entries)
        functions.highlighted = names.index(chosen) if chosen in names else 0

    async def show_form(self) -> None:
        """Pone a la derecha el formulario de la función marcada (el a medida, si lo tiene).

        Si ya está puesto, no se toca: al cambiar el tamaño de la ventana la lista se rehace
        y se perdería lo escrito. Se espera a que se vaya uno y se monte el otro, porque quitar
        un formulario a medio montar da error.
        """
        option = self.query_one("#menu-functions", OptionList).highlighted_option
        name = option.id if option else None
        if name == self.shown:
            return
        self.shown = name
        box = self.query_one("#menu-form", Vertical)
        await box.remove_children()
        if name is not None:
            await box.mount(custom_form(name) or FunctionForm(name, dict(self.entries)[name]))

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
        lists = ("menu-categories", "menu-functions", "menu-search")
        self.show_filling(event.widget.id not in lists)
        if event.widget.id == "menu-search":
            self.query_one("#menu-hint", Static).update(Text(HINT_SEARCH))

    def on_sheet_form_chosen(self, event: SheetForm.Chosen) -> None:
        self.dismiss((event.prefix, event.call))

    def action_close(self) -> None:
        """Esc: cierra el menú; en estrecho, del formulario vuelve antes a la lista."""
        if isinstance(self.focused, Select) and self.focused.expanded:
            return   # el desplegable abierto lo cierra él
        if self.focused is self.query_one("#menu-search"):     # borra la búsqueda y vuelve
            self.query_one("#menu-search", Input).value = ""
            self.query_one("#menu-categories", OptionList).focus()
            return
        if self.has_class("-narrow") and self.query_one("#menu").has_class("-filling"):
            self.show_filling(False)
            self.call_after_refresh(self.query_one("#menu-functions", OptionList).focus)
            return
        self.dismiss(None)
