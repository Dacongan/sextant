"""Catálogo de sustancias de Termo: buscador arriba y fluidos por grupos debajo.

Lo abren el botón «Catálogo» o Ctrl+L en la casilla de la sustancia, tanto en la
pantalla de Termodinámica como en el formulario de estado del menú de funciones (Ctrl+F).
Qué fluidos hay y en qué grupo va cada uno lo decide modules/thermo.py.
"""

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, OptionList, Static
from textual.widgets.option_list import Option

from sextant.i18n import tr
from sextant.modules import thermo

TITLE = tr("Catálogo de sustancias")
SEARCH = tr("Busca: agua, amoniaco, R744, metano…")
HINT = tr("Escribe para filtrar · ↑↓ elegir · Enter elige · Esc cierra")
LOADING = tr("Cargando las sustancias de CoolProp…")
NOTHING_FOUND = tr("Ninguna sustancia coincide con «{}»")
GROUP = "{} ({})"
BUTTON = tr("Catálogo")


def search_keys() -> dict[str, set[str]]:
    """Fluido → textos por los que se encuentra: su nombre, el español y los alias de CoolProp (R744...)."""
    keys: dict[str, set[str]] = {}
    for key, fluid in thermo._lookup().items():
        keys.setdefault(fluid.removesuffix(".mix"), set()).add(thermo._without_accents(key))
    return keys


def filter_fluids(groups: dict[str, list[str]], keys: dict[str, set[str]],
                  text: str) -> dict[str, list[str]]:
    """Los grupos con los fluidos que contienen el texto buscado; los grupos vacíos no salen."""
    wanted = thermo._key(thermo._without_accents(text))
    found = {}
    for group, names in groups.items():
        hits = [f for f in names if any(wanted in k for k in keys.get(f, {thermo._key(f)}))]
        if hits:
            found[group] = hits
    return found


def sort_key(fluid: str) -> list[str]:
    """Orden alfabético por lo que se ve, sin tildes ni mayúsculas: «agua» antes que «agua pesada»."""
    return thermo._without_accents(thermo.fluid_label(fluid)).lower().split(" · ")


class FluidCatalog(ModalScreen):
    """Ventana del catálogo. Devuelve el nombre de CoolProp elegido, o None con Esc."""

    DEFAULT_CSS = """
    FluidCatalog { align: center middle; }
    FluidCatalog #catalog { width: 72; max-width: 100%; height: 85%; border: round $accent;
                            background: $background; border-title-color: $accent;
                            border-title-style: bold; }
    FluidCatalog.-short #catalog { height: 100%; }
    FluidCatalog #catalog-search { margin: 0 1 1 1; width: 1fr; }
    FluidCatalog #catalog-list { height: 1fr; border: none; background: $background;
                                 scrollbar-size-vertical: 1; }
    FluidCatalog #catalog-hint { height: 1; padding: 0 1; color: $secondary;
                                 text-wrap: nowrap; text-overflow: ellipsis; }
    """

    BINDINGS = [
        Binding("escape", "close", tr("Cerrar")),
        Binding("down", "move('down')", show=False),
        Binding("up", "move('up')", show=False),
    ]

    def __init__(self, current: str = "") -> None:
        super().__init__()
        self.current = current      # lo que ya hay en la casilla, para marcarlo
        self.groups: dict[str, list[str]] | None = None
        self.keys: dict[str, set[str]] = {}
        self.shown: list[str | None] = []   # fluido de cada fila; None en los encabezados

    def compose(self) -> ComposeResult:
        with Vertical(id="catalog") as box:
            box.border_title = TITLE
            yield Input(placeholder=SEARCH, id="catalog-search", compact=True)
            yield OptionList(Option(LOADING, disabled=True), id="catalog-list")
            yield Static(Text(HINT), id="catalog-hint")

    def on_mount(self) -> None:
        self.query_one("#catalog-search", Input).focus()
        # La primera vez CoolProp tarda ~1 s: se carga sin bloquear la interfaz.
        self.run_worker(self._load, thread=True)

    def _load(self) -> None:
        groups, keys = thermo.fluids(), search_keys()
        try:
            current = thermo.resolve(self.current).removesuffix(".mix")
        except ValueError:
            current = ""
        self.app.call_from_thread(self._loaded, groups, keys, current)

    def _loaded(self, groups, keys, current) -> None:
        self.groups, self.keys, self.current = groups, keys, current
        self.fill()

    def fill(self) -> None:
        """Rellena la lista con lo que coincide con la búsqueda."""
        if self.groups is None:
            return
        text = self.query_one("#catalog-search", Input).value.strip()
        found = filter_fluids(self.groups, self.keys, text)
        rows = self.query_one("#catalog-list", OptionList)
        rows.clear_options()
        self.shown = []
        if not found:
            rows.add_option(Option(NOTHING_FOUND.format(text), disabled=True))
            return
        for group, names in found.items():
            names = sorted(names, key=sort_key)
            rows.add_option(Option(Text(GROUP.format(group, len(names)), style="bold"),
                                   disabled=True))
            self.shown.append(None)
            rows.add_options(Option("  " + thermo.fluid_label(f)) for f in names)
            self.shown += names
        mark = self.current if not text and self.current in self.shown else None
        rows.highlighted = self.shown.index(mark) if mark else \
            next(i for i, f in enumerate(self.shown) if f)

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self.fill()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.choose(self.query_one("#catalog-list", OptionList).highlighted)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        event.stop()
        self.choose(event.option_index)

    def choose(self, index: int | None) -> None:
        if index is not None and index < len(self.shown) and self.shown[index]:
            self.dismiss(self.shown[index])

    def action_move(self, direction: str) -> None:
        """↑↓ desde el buscador mueven la lista sin quitarle el foco al buscador."""
        rows = self.query_one("#catalog-list", OptionList)
        getattr(rows, f"action_cursor_{direction}")()

    def action_close(self) -> None:
        self.dismiss(None)


class FluidField(Horizontal):
    """Casilla de la sustancia con el botón del catálogo al lado; Ctrl+L también lo abre."""

    DEFAULT_CSS = """
    FluidField { height: auto; }
    FluidField Input { width: 1fr; }
    FluidField .catalog-button { width: 12; min-width: 12; margin: 0 0 0 1; }
    """

    BINDINGS = [Binding("ctrl+l", "catalog", BUTTON), Binding("f4", "catalog", show=False)]

    def __init__(self, field: Input) -> None:
        super().__init__(field, Button(BUTTON, classes="catalog-button", compact=True))
        self.field = field

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.action_catalog()

    def action_catalog(self) -> None:
        def picked(fluid: str | None) -> None:
            if fluid:
                self.field.value = fluid
            self.field.focus()

        self.app.push_screen(FluidCatalog(self.field.value), picked)
