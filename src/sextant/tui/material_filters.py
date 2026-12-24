"""Panel de filtros del catálogo de materiales (Ctrl+F en `sextant materials`).

Se rellena lo que se le pide al material (qué tracción aguanta, en qué agua trabaja, entre qué
valores está cada propiedad) y el panel escribe el filtro: «St>=300 and sea>=3 and rho<=5000».
Ese texto es el que queda en el buscador, y sirve igual en la Hoja y en `sextant materials --where`.
"""

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select, Static

from sextant.i18n import tr
from sextant.modules import materials
from sextant.modules.materials import UNITS
from sextant.modules.materials_format import LABELS
from sextant.tui.theme import text_colors

TITLE = tr("Filtros")
NEEDS, RANGES = tr("Qué tiene que cumplir"), tr("Propiedades, entre un mínimo y un máximo")
ANY = tr("Da igual")
LOAD, SAFETY = tr("Tracción que debe aguantar [MPa]"), tr("Coeficiente de seguridad")
MINIMUM, MAXIMUM = tr("mín."), tr("máx.")
SHOW = tr("Ver {} de {} materiales")
NOTHING = tr("Ningún material cumple todo")
MISSING = tr("A otros {} les falta algún dato de los que pides: no se pueden comprobar.")
LOAD_NOTE = tr("La tracción se compara con Sy o, en los compuestos y los plásticos que no lo tienen, "
             "con Su. Las cerámicas y las maderas no entran: solo hay datos a flexión.")
SOURCES = tr("Agua: solo las aleaciones que valoran las fuentes citadas en la ficha. Precio, "
           "soldabilidad o reciclaje no están: no hay una fuente abierta con esos datos.")
NOT_A_NUMBER = tr("«{}» no es un número")
HINT = tr("Tab casilla siguiente · Enter aplica · Ctrl+L borra todo · Esc vuelve")
DELAY = 0.2         # segundos sin teclear antes de volver a contar

# Desplegables: (id, nombre, [(texto, filtro)]).
CHOICES = [
    ("sea", tr("En agua de mar"), [(tr("Regular o mejor"), "sea>=2"), (tr("Buena o mejor"), "sea>=3"),
                               (tr("Excelente o inerte"), "sea>=4")]),
    ("scc", tr("Agrietamiento en agua salada"), [(tr("Resistencia media o alta"), "scc>=2"),
                                             (tr("Resistencia alta"), "scc>=3")]),
    ("fresh", tr("En agua dulce"), [(tr("Regular o mejor"), "fresh>=2"), (tr("Buena o mejor"), "fresh>=3")]),
]
PROPERTIES = [*LABELS, ("temp", tr("Temperatura del ensayo (compuestos)"))]


def number_in(text: str) -> float | None:
    """El número de una casilla (vale la coma decimal), o None si está vacía."""
    text = text.strip()
    if not text:
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError:
        raise ValueError(NOT_A_NUMBER.format(text)) from None


def where_text(values: dict) -> str:
    """El filtro que corresponde a las casillas: {"rho-max": "3000"} → «rho<=3000»."""
    parts = [values[key] for key in ("family", "sea", "scc", "fresh") if values.get(key)]
    load = number_in(values.get("load", ""))
    if load is not None:
        parts.append(f"St>={load * (number_in(values.get('safety', '')) or 1):g}")
    for name, _ in PROPERTIES:
        for side, sign in (("min", ">="), ("max", "<=")):
            value = number_in(values.get(f"{name}-{side}", ""))
            if value is not None:
                parts.append(f"{name}{sign}{value:g}")
    return " and ".join(parts)


class MaterialFilters(ModalScreen):
    """Devuelve (filtro, casillas) para el buscador, o None si se sale con Esc."""

    DEFAULT_CSS = """
    MaterialFilters { align: center middle; }
    MaterialFilters #filters { width: 84; max-width: 100%; height: 90%; max-height: 42;
                               border: round $accent; background: $background; padding: 0 1;
                               border-title-color: $accent; border-title-style: bold; }
    MaterialFilters VerticalScroll { height: 1fr; scrollbar-size-vertical: 1; }
    MaterialFilters .title { color: $accent; width: 100%; margin-top: 1; }
    MaterialFilters .title.first { margin-top: 0; }
    MaterialFilters .row { height: 1; }
    MaterialFilters .row Label { width: 1fr; color: $secondary; }
    MaterialFilters .row Input { width: 14; margin-left: 1; }
    MaterialFilters .row Select, MaterialFilters .row .wide { width: 29; margin-left: 1; }
    MaterialFilters .note { color: $secondary; height: auto; margin-top: 1; }
    MaterialFilters #filters-count { height: auto; margin-top: 1; }
    MaterialFilters Button { width: 100%; }
    MaterialFilters #filters-hint { height: 1; color: $secondary; }
    """
    BINDINGS = [
        Binding("escape", "close", tr("Volver")),
        Binding("ctrl+l", "clear", tr("Borrar todo"), priority=True),
        Binding("down", "app.focus_next", show=False),
        Binding("up", "app.focus_previous", show=False),
    ]

    def __init__(self, values: dict) -> None:
        super().__init__()
        self.values = values        # lo que había en las casillas la última vez
        self.timer = None

    def compose(self) -> ComposeResult:
        families = [(group, f"family=='{group}'") for group in
                    dict.fromkeys(m.family for m in materials.browse())]
        with Vertical(id="filters") as box:
            box.border_title = TITLE
            with VerticalScroll(can_focus=False):
                yield Label(NEEDS, classes="title first")
                yield from self.choice("family", tr("Familia"), families)
                yield from self.numbers(LOAD, [("load", "300")])
                yield from self.numbers(SAFETY, [("safety", "1")])
                for key, name, options in CHOICES:
                    yield from self.choice(key, name, options)
                yield Label(RANGES, classes="title")
                for name, label in PROPERTIES:
                    unit = {"percent": "%", "degC": "°C", "kg/m^3": "kg/m³",
                            "MPa*m^0.5": "MPa·m½"}.get(UNITS[name], UNITS[name])
                    yield from self.numbers(f"{label} [{unit}]" if unit else label, [
                        (f"{name}-min", MINIMUM), (f"{name}-max", MAXIMUM)])
                yield Static(LOAD_NOTE, classes="note")
                yield Static(SOURCES, classes="note")
            yield Static(id="filters-count")
            yield Button("", id="filters-show", variant="primary", compact=True)
            yield Static(HINT, id="filters-hint")

    def choice(self, key: str, name: str, options: list) -> ComposeResult:
        with Horizontal(classes="row"):
            yield Label(name)
            yield Select(options, prompt=ANY, id=f"f-{key}", compact=True,
                         value=self.values.get(key) or Select.NULL)

    def numbers(self, name: str, boxes: list) -> ComposeResult:
        with Horizontal(classes="row"):
            yield Label(Text(name))
            for key, hint in boxes:
                yield Input(self.values.get(key, ""), placeholder=hint, id=f"f-{key}", compact=True,
                            classes="wide" if len(boxes) == 1 else "")

    def on_mount(self) -> None:
        self.query_one("#f-load", Input).focus()
        self.count()

    # --- Lo que hay escrito y cuántos lo cumplen ---

    def read(self) -> dict:
        """{casilla: texto} de las que no están vacías."""
        values = {box.id[2:]: box.value for box in self.query(Input)}
        values |= {box.id[2:]: box.value for box in self.query(Select)
                   if box.value is not Select.NULL}
        return {key: value for key, value in values.items() if value.strip()}

    def on_input_changed(self, event: Input.Changed) -> None:
        self.count_later()

    def on_select_changed(self, event: Select.Changed) -> None:
        self.count_later()

    def count_later(self) -> None:
        if self.timer is not None:
            self.timer.stop()
        self.timer = self.set_timer(DELAY, self.count)

    def count(self) -> None:
        """Cuántos materiales cumplen lo escrito, y a cuántos les falta algún dato."""
        colors = text_colors(self.app)
        total = len(materials.browse())
        message, found, error = "", total, False
        try:
            where = where_text(self.read())
            if where:
                found = len(materials.browse(where))
                missing = materials.without_data(where)
                message = MISSING.format(missing) if missing else ""
        except ValueError as problem:
            message, found, error = str(problem), 0, True
        self.query_one("#filters-count", Static).update(
            Text(message, colors["error" if error else "dim"]))
        button = self.query_one("#filters-show", Button)
        button.label = SHOW.format(found, total) if found else NOTHING
        button.disabled = not found

    # --- Teclas ---

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.apply()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.apply()

    def apply(self) -> None:
        self.count()
        if not self.query_one("#filters-show", Button).disabled:
            values = self.read()
            self.dismiss((where_text(values), values))

    def action_clear(self) -> None:
        for box in self.query(Input):
            box.value = ""
        for box in self.query(Select):
            box.clear()

    def action_close(self) -> None:
        if isinstance(self.focused, Select) and self.focused.expanded:
            return      # el desplegable abierto lo cierra él
        self.dismiss(None)
