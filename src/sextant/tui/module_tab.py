"""Formularios del menú de funciones (Ctrl+F en la Hoja).

SheetForm es la base: a partir de lo que se escribe en sus casillas monta la línea
que se insertará en la Hoja (call) y enseña debajo su valor, calculado igual que en
la Hoja (vista previa). Enter en una casilla elige la línea.

FunctionForm se genera solo a partir de la firma y el docstring de una función: una
casilla por parámetro. Termo y Psicro tienen el suyo a medida (ThermoForm en
thermo_tab.py y PsychroForm en psychro_tab.py).
"""

import inspect
import types
from functools import partial
from typing import get_args

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.message import Message
from textual.widgets import Input, Label, Select, Static
from textual.worker import get_current_worker

from sextant.format import format_result
from sextant.menu import call_text, label, preview
from sextant.tui.theme import text_colors

DELAY = 0.3   # segundos sin teclear antes de calcular la vista previa

PREVIEW_HINT = "Escribe los datos; Enter inserta la línea en la Hoja"
PREVIEW_ERROR = "Error: {}"
OPTIONAL = "{}, opcional"
TEXT_PARAM = "{}  (texto)"
VALUE_HINT = "valor"
UNIT_HINT = "unidad"


def public_functions(module) -> list:
    """Funciones definidas en el módulo que no empiezan por "_", en orden de definición."""
    return [
        f for name, f in vars(module).items()
        if inspect.isfunction(f) and f.__module__ == module.__name__ and not name.startswith("_")
    ]


def _placeholder(param: inspect.Parameter) -> str:
    """Texto de ayuda del Input: nombre y tipo del parámetro."""
    if param.annotation is str:
        return TEXT_PARAM.format(param.name)
    hint = param.annotation
    optional = False
    if type(hint) is types.UnionType and type(None) in get_args(hint):
        # «float | None» → «float, opcional»
        optional = True
        rest = [a for a in get_args(hint) if a is not type(None)]
        if len(rest) == 1:
            hint = rest[0]
    hint = "" if hint is inspect.Parameter.empty else getattr(hint, "__name__", str(hint))
    if optional:
        hint = OPTIONAL.format(hint)
    if param.kind is inspect.Parameter.VAR_POSITIONAL:
        return f"{param.name}1, {param.name}2, …  ({hint})"
    return f"{param.name}  ({hint})" if hint else param.name


def with_unit(value: str, unit: str) -> str:
    """'10', 'bar' → '10 [bar]'. Si el valor no es un número (P1, 2*P1), va sin unidad."""
    value, unit = value.strip(), unit.strip()
    try:
        float(value)
    except ValueError:
        return value
    return f"{value} [{unit}]" if unit else value


class SheetForm(Vertical):
    """Base de los formularios del menú: vista previa y la línea que se inserta."""

    DEFAULT_CSS = """
    SheetForm { height: auto; padding: 0 1; }
    SheetForm .title { color: $accent; margin-bottom: 1; }
    SheetForm Label { color: $secondary; }
    SheetForm Input, SheetForm Select { margin: 0; }
    SheetForm .preview { margin-top: 1; padding: 0 1; border: round $secondary;
                         height: auto; min-height: 3; }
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

    def preview_box(self) -> Static:
        return Static(Text(PREVIEW_HINT), classes="preview")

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
        except ValueError as error:
            self.show_preview(str(error), "error")
            return
        session = dict(getattr(self.app, "session", {}))
        self.run_worker(partial(self._compute, call, session), thread=True,
                        exclusive=True, group="preview")

    def _compute(self, call: str, session: dict) -> None:
        try:
            text, role = format_result(preview(call, session)), "data"
        except Exception as error:
            text, role = PREVIEW_ERROR.format(error), "error"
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

    def compose(self) -> ComposeResult:
        yield Label(Text(f"{self.name_in_sheet}: {label(self.func)}"), classes="title")
        for param in self.params:
            yield Input(placeholder=_placeholder(param))
        yield self.preview_box()

    def call(self) -> str:
        texts = [box.value for box in self.query(Input)]
        return call_text(self.name_in_sheet, self.func, texts)


# --- Piezas de los formularios a medida (Termo y Psicro) ---

class Datum(Horizontal):
    """Un dato del estado: propiedad, valor y unidad (P · 10 · bar).

    Al cambiar de propiedad, la unidad pasa a la habitual de esa propiedad.
    """

    DEFAULT_CSS = """
    Datum { height: auto; }
    Datum Select { width: 12; }
    Datum .value { width: 1fr; }
    Datum .unit { width: 14; }
    """

    def __init__(self, units: dict[str, str], name: str, value: str = "") -> None:
        super().__init__()
        self.units = units
        self.start = (name, value)

    def compose(self) -> ComposeResult:
        name, value = self.start
        yield Select([(n, n) for n in self.units], value=name, allow_blank=False)
        yield Input(value, placeholder=VALUE_HINT, classes="value")
        yield Input(self.units[name], placeholder=UNIT_HINT, classes="unit")

    def on_select_changed(self, event: Select.Changed) -> None:
        self.query_one(".unit", Input).value = self.units[str(event.value)]

    def read(self) -> tuple[str, str]:
        """(propiedad, valor con su unidad); el valor es "" si la casilla está vacía."""
        name = str(self.query_one(Select).value)
        value = self.query_one(".value", Input).value
        unit = self.query_one(".unit", Input).value
        return name, with_unit(value, unit) if value.strip() else ""
