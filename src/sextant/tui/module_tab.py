"""Genera la pestaña de un módulo a partir de sus funciones públicas.

Por cada función: su docstring como título, un Input por parámetro, un botón
y el resultado. Lo que se escribe en cada Input se evalúa como en la Hoja, así que
vale "3+4j", "rect(10, -30)" o una variable de la sesión. Los parámetros de tipo
str reciben el texto tal cual (por ejemplo, la EDO "y'' + 4*y = 0").
"""

import inspect
import types
from typing import get_args

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Button, Input, Label, Static

from sextant.evaluator import evaluate
from sextant.format import format_result


def public_functions(module) -> list:
    """Funciones definidas en el módulo que no empiezan por "_", en orden de definición."""
    return [
        f for name, f in vars(module).items()
        if inspect.isfunction(f) and f.__module__ == module.__name__ and not name.startswith("_")
    ]


def _placeholder(param: inspect.Parameter) -> str:
    """Texto de ayuda del Input: nombre y tipo del parámetro."""
    if param.annotation is str:
        return f"{param.name}  (texto)"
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
        hint = f"{hint}, opcional"
    if param.kind is inspect.Parameter.VAR_POSITIONAL:
        return f"{param.name}1, {param.name}2, …  ({hint})"
    return f"{param.name}  ({hint})" if hint else param.name


class FunctionForm(Vertical):
    """Formulario de una función del módulo."""

    DEFAULT_CSS = """
    FunctionForm {
        height: auto;
        border: round $secondary;
        padding: 0 1;
        margin-bottom: 1;
    }
    FunctionForm .title { color: $accent; }
    FunctionForm Horizontal { height: auto; }
    FunctionForm Input { width: 1fr; }
    FunctionForm .result { color: $primary; }
    FunctionForm .result.error { color: $error; }
    """

    def __init__(self, func) -> None:
        super().__init__()
        self.func = func
        self.params = list(inspect.signature(func).parameters.values())

    def compose(self) -> ComposeResult:
        doc = (self.func.__doc__ or "").strip().splitlines()
        title = f"{self.func.__name__}: {doc[0] if doc else ''}"
        yield Label(Text(title), classes="title")
        with Horizontal():
            for param in self.params:
                yield Input(placeholder=_placeholder(param))
            yield Button("Calcular")
        yield Static("", classes="result")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.calculate()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.calculate()

    def _read_args(self) -> list:
        """Evalúa cada Input y devuelve la lista de argumentos para la función."""
        # Se evalúa sobre una copia para que los Inputs no cambien "ans".
        session = dict(self.app.session)
        args = []
        for param, box in zip(self.params, self.query(Input)):
            text = box.value.strip()
            if param.annotation is str and text:
                # Texto tal cual; si lo ponen entre comillas, se quitan.
                if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
                    text = text[1:-1]
                args.append(text)
            elif param.kind is inspect.Parameter.VAR_POSITIONAL:
                if text:
                    args.extend(evaluate(f"({text},)", session))
            elif text:
                args.append(evaluate(text, session))
            elif param.default is not inspect.Parameter.empty:
                args.append(param.default)
            else:
                raise ValueError(f"Falta el valor de {param.name}")
        return args

    def calculate(self) -> None:
        """Llama a la función con los valores de los Inputs y muestra el resultado."""
        output = self.query_one(".result", Static)
        try:
            result = self.func(*self._read_args())
        except Exception as error:
            output.add_class("error")
            output.update(Text(f"Error: {error}"))
            return
        self.app.session["ans"] = result
        output.remove_class("error")
        output.update(Text(format_result(result)))


def build_module_tab(module) -> VerticalScroll:
    """Pestaña con un formulario por cada función pública del módulo."""
    return VerticalScroll(*[FunctionForm(f) for f in public_functions(module)])
