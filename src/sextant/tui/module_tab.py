"""Formularios del menú de funciones (Ctrl+F en la Hoja).

SheetForm es la base: a partir de lo que se escribe en sus casillas monta la línea
que se insertará en la Hoja (call) y enseña debajo su valor, calculado igual que en
la Hoja (vista previa). Enter en una casilla elige la línea.

FunctionForm se genera solo a partir de la firma y el docstring de una función: una
casilla por parámetro. Termo y Psicro tienen el suyo a medida (ThermoForm en
thermo_view.py y PsychroForm en psychro_view.py).
"""

import inspect
from functools import partial
from typing import get_args

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.message import Message
from textual.widgets import Input, Label, Select, Static
from textual.worker import get_current_worker

from sextant.format import format_result
from sextant.evaluator import error_text
from sextant.i18n import tr
from sextant.names import shown_name
from sextant.menu import call_text, example, label, preview, preview_warning
from sextant.tui.theme import text_colors

DELAY = 0.3   # segundos sin teclear antes de calcular la vista previa

PREVIEW_HINT = tr("Escribe los datos; Enter inserta la línea en la Hoja")
PREVIEW_ERROR = "Error: {}"
PREVIEW_TITLE = tr("Vista previa")
OPTIONAL = tr("{}, opcional")
DEFAULT = tr("{1} por defecto · {0}")
SEVERAL = tr("uno o varios, separados por comas")
# Cómo se le dice al usuario el tipo de cada parámetro.
TYPE_NAMES = {
    "str": tr("texto"), "int": tr("entero"), "float": tr("número"), "complex": tr("número o complejo"),
    "bool": tr("True o False"), "tuple": "(a, b)", "list": tr("lista"),
    "list[float]": tr("lista de números"), "list[complex]": tr("lista de números"),
    "list[list[float]]": tr("matriz"), "list[list[complex]]": tr("matriz"),
    "Expr": tr("expresión"), "Symbol": tr("variable"), "SimpleNamespace": tr("resultado de otra línea"),
}
VALUE_HINT = tr("valor")
UNIT_HINT = tr("unidad")


def public_functions(module) -> list:
    """Funciones definidas en el módulo que no empiezan por "_", en orden de definición."""
    return [
        f for name, f in vars(module).items()
        if inspect.isfunction(f) and f.__module__ == module.__name__ and not name.startswith("_")
    ]


def type_name(hint) -> str:
    """El tipo de un parámetro en español: float | None → «número»; si no está en la tabla, su nombre."""
    if isinstance(hint, str):   # anotación entre comillas: "Symbol | None"
        text = hint
    else:
        text = str(hint) if get_args(hint) else getattr(hint, "__name__", str(hint))
    return tr(" o ").join(TYPE_NAMES.get(name, name) for name in text.split(" | ") if name != "None")


def param_hint(param: inspect.Parameter, sample: str = "") -> str:
    """Ayuda de una casilla vacía: qué se escribe y si es opcional («0.95 por defecto · número»).

    `sample` es un ejemplo («7075-T651»), que dice más que el tipo de dato.
    """
    if param.kind is inspect.Parameter.VAR_POSITIONAL:
        return SEVERAL
    text = sample or (VALUE_HINT if param.annotation is inspect.Parameter.empty
                      else type_name(param.annotation))
    if param.default is inspect.Parameter.empty:
        return text
    if param.default is None or param.default == "":
        return OPTIONAL.format(text)
    return DEFAULT.format(text, param.default)


def with_unit(value: str, unit: str) -> str:
    """'10', 'bar' → '10 [bar]'. Si el valor no es un número (P1, 2*P1), va sin unidad."""
    value, unit = value.strip(), unit.strip()
    try:
        float(value)
    except ValueError:
        return value
    return f"{value} [{unit}]" if unit else value


class SheetForm(Vertical):
    """Base de los formularios del menú: título, casillas, vista previa y la línea que se inserta.

    Cada formulario da su título (heading) y sus casillas (fields). La vista previa ocupa
    lo que sobra y siempre queda a la vista; si hay muchas casillas, se desplazan ellas.
    """

    SCOPED_CSS = False   # los estilos miran el tamaño de la pantalla (.-tall)

    DEFAULT_CSS = """
    SheetForm { height: 1fr; padding: 0 1; }
    SheetForm .title { color: $accent; margin-bottom: 1; width: 100%; }
    SheetForm Label { color: $secondary; }
    SheetForm .fields { height: auto; max-height: 60%; scrollbar-size-vertical: 1; }
    SheetForm .row { height: 1; }
    SheetForm .row Input { width: 1fr; }
    SheetForm .preview-box { height: 1fr; min-height: 3; padding: 0 1; border: round $secondary;
                             border-title-color: $secondary; scrollbar-size-vertical: 1; }
    SheetForm .preview-box:focus { border: round $accent; }
    SheetForm .preview { height: auto; }
    .-medium SheetForm Datum Select, .-medium SheetForm Datum .unit { width: 9; }
    .-tall SheetForm .row, .-tall SheetForm Datum { margin-bottom: 1; }
    .-tall SheetForm .fields > Label { margin-top: 1; }
    .-tall SheetForm .preview-box { margin-top: 1; }
    """

    class Chosen(Message):
        """Enter en el formulario: hay que insertar `name = call` en la Hoja."""

        def __init__(self, prefix: str, call: str) -> None:
            super().__init__()
            self.prefix = prefix
            self.call = call

    def __init__(self) -> None:
        super().__init__()
        self.timer = None

    def call(self) -> str:
        """La llamada que se inserta en la Hoja. Si faltan datos: ValueError."""
        raise NotImplementedError

    def prefix(self) -> str:
        """Nombre de la variable que se inserta, sin el número: r1, r2..."""
        return "r"

    def heading(self) -> str:
        """El título del formulario."""
        raise NotImplementedError

    def fields(self) -> ComposeResult:
        """Las casillas, de arriba abajo."""
        raise NotImplementedError

    def compose(self) -> ComposeResult:
        yield Label(Text(self.heading()), classes="title")
        with VerticalScroll(classes="fields", can_focus=False):
            yield from self.fields()
        with VerticalScroll(classes="preview-box") as box:
            box.border_title = PREVIEW_TITLE
            yield Static(Text(PREVIEW_HINT), classes="preview")

    def on_input_changed(self, event: Input.Changed) -> None:
        self.schedule_preview()

    def on_select_changed(self, event: Select.Changed) -> None:
        self.schedule_preview()

    def schedule_preview(self) -> None:
        if self.timer is not None:
            self.timer.stop()
        self.timer = self.set_timer(DELAY, self.update_preview)

    def update_preview(self) -> None:
        """Calcula la vista previa en otro hilo (CoolProp o SymPy pueden tardar)."""
        try:
            call = self.call()
        except ValueError as error:   # aún faltan datos: se dice sin alarmar; con Enter, en rojo
            self.show_preview(str(error), "dim")
            return
        session = dict(getattr(self.app, "session", {}))
        self.run_worker(partial(self._compute, call, session), thread=True,
                        exclusive=True, group="preview")

    def _compute(self, call: str, session: dict) -> None:
        try:
            value = preview(call, session)
            text, role = format_result(value), "data"
            warning = preview_warning(call, value, session)
            if warning:   # arriba: debajo de una tabla larga no se vería
                text = f"⚠ {warning}\n\n{text}"
        except Exception as error:
            text, role = PREVIEW_ERROR.format(error_text(error)), "error"
        if not get_current_worker().is_cancelled:
            self.app.call_from_thread(self.show_preview, text, role)

    def show_preview(self, text: str, role: str) -> None:
        style = text_colors(self.app)[role]
        self.query_one(".preview", Static).update(Text(text, style=style))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.choose()

    def choose(self) -> None:
        """Envía la línea al menú, o avisa en la vista previa de lo que falta."""
        try:
            call = self.call()
        except ValueError as error:
            self.show_preview(str(error), "error")
            return
        self.post_message(self.Chosen(self.prefix(), call))


class FunctionForm(SheetForm):
    """Formulario generado a partir de la firma de una función: una casilla por parámetro."""

    def __init__(self, name: str, func) -> None:
        super().__init__()
        self.name_in_sheet = name
        self.func = func
        self.params = list(inspect.signature(func).parameters.values())

    def heading(self) -> str:
        return f"{self.name_in_sheet}: {label(self.func)}"

    def fields(self) -> ComposeResult:
        width = max((len(shown_name(p.name)) for p in self.params), default=0) + 2
        for param in self.params:
            with Horizontal(classes="row"):
                yield Label(Text(shown_name(param.name).ljust(width)))
                yield Input(placeholder=param_hint(
                    param, example(self.name_in_sheet, param.name)), compact=True)

    def call(self) -> str:
        texts = [box.value for box in self.query(Input)]
        return call_text(self.name_in_sheet, self.func, texts)


# --- Piezas comunes de Termo y Psicro ---

def one_panel(screen) -> bool:
    """True si la terminal es tan baja y estrecha que solo cabe el diagrama o la tabla (Ctrl+T cambia)."""
    return screen.has_class("-short") and (screen.has_class("-narrow") or screen.has_class("-medium"))


def next_page(box) -> None:
    """Baja una página de un cuadro con más datos de los que caben; al final, vuelve arriba."""
    if box.scroll_y >= box.max_scroll_y:
        box.scroll_home(animate=False)
    else:
        box.scroll_relative(y=max(1, box.size.height - 1), animate=False)


class Datum(Horizontal):
    """Un dato del estado: propiedad, valor y unidad (P · 10 · bar).

    Al cambiar de propiedad, la unidad pasa a la habitual de esa propiedad.
    """

    DEFAULT_CSS = """
    Datum { height: auto; }
    Datum Select { width: 12; }
    Datum .value { width: 1fr; margin: 0 1; }
    Datum .unit { width: 12; }
    """

    def __init__(self, units: dict[str, str], name: str, value: str = "") -> None:
        super().__init__()
        self.units = units
        self.start = (name, value)

    def compose(self) -> ComposeResult:
        name, value = self.start
        yield Select([(shown_name(n), n) for n in self.units], value=name, allow_blank=False, compact=True)
        yield Input(value, placeholder=VALUE_HINT, classes="value", compact=True)
        yield Input(self.units[name], placeholder=UNIT_HINT, classes="unit", compact=True)

    def on_select_changed(self, event: Select.Changed) -> None:
        self.query_one(".unit", Input).value = self.units[str(event.value)]

    def read(self) -> tuple[str, str]:
        """(propiedad, valor con su unidad); el valor es "" si la casilla está vacía."""
        name = str(self.query_one(Select).value)
        value = self.query_one(".value", Input).value
        unit = self.query_one(".unit", Input).value
        return name, with_unit(value, unit) if value.strip() else ""
