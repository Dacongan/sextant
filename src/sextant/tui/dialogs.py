"""Una pregunta con botones encima de la pantalla: guardar o descartar, recuperar, sobrescribir..."""

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static


class Dialog(ModalScreen):
    """Devuelve la clave del botón elegido, o None con Esc.

    `choices` es {clave: texto del botón}. El primero sale marcado: es el que elige Enter.
    """

    DEFAULT_CSS = """
    Dialog { align: center middle; }
    Dialog > Vertical { width: 72; max-width: 95%; height: auto; max-height: 95%;
                        border: round $accent; background: $background; padding: 1 2; }
    Dialog #dialog-title { color: $accent; text-style: bold; }
    /* En una terminal baja se recorta el texto, nunca los botones. */
    Dialog VerticalScroll { height: auto; max-height: 50vh; margin: 1 0; }
    Dialog Horizontal { height: auto; }
    Dialog Button { width: auto; min-width: 0; margin-right: 2; padding: 0 2; }
    Dialog Button:focus { color: $background; background: $accent; text-style: bold; }
    Dialog Button:ansi:focus { color: ansi_black; background: $accent; }
    """
    BINDINGS = [
        Binding("escape", "dismiss", show=False),
        Binding("left,up", "app.focus_previous", show=False),
        Binding("right,down", "app.focus_next", show=False),
    ]

    def __init__(self, title: str, text: str, choices: dict[str, str]) -> None:
        super().__init__()
        self.heading, self.text, self.choices = title, text, choices

    def compose(self) -> ComposeResult:
        with Vertical():
            # Text: si no, [bar] se lee como formato y no se ve.
            yield Static(Text(self.heading), id="dialog-title")
            with VerticalScroll(can_focus=False):
                yield Static(Text(self.text), id="dialog-text")
            with Horizontal():
                for key, label in self.choices.items():
                    yield Button(label, id=key, compact=True)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        event.stop()
        self.dismiss(event.button.id)
