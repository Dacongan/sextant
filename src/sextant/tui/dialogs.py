"""Una pregunta con botones encima de la pantalla: guardar o descartar, recuperar, sobrescribir..."""

from collections.abc import Callable
from datetime import datetime

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from sextant import recovery
from sextant.i18n import tr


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


def offer_copies(app, copies: list, title: str, unnamed: str, preview: Callable, recover: Callable,
                 then: Callable[[], None] = lambda: None) -> None:
    """Ofrece las copias de recuperación de una en una, empezando por la más nueva.

    `preview(copy)` da el texto que la resume; `recover(lock, copy)` la abre, y las demás se quedan
    para otra vez. Al terminar se llama a `then`.
    """
    if not copies:
        then()
        return
    (lock, copy), rest = copies[0], copies[1:]

    def answer(choice: str | None) -> None:
        if choice == "recover":
            for other, _ in rest:
                recovery.release(other)
            recover(lock, copy)
            then()
            return
        if choice == "discard":
            recovery.delete_copy(lock)
        else:
            recovery.release(lock)
        offer_copies(app, rest, title, unnamed, preview, recover, then)

    parts = [f"{copy.path or unnamed} · {datetime.fromtimestamp(copy.time):%Y-%m-%d %H:%M}"]
    warning = recovery.file_warning(copy)
    if warning:
        parts.append(f"⚠ {warning}")
    if rest:
        parts.append(tr("Copias que quedan por ver: {}", len(rest)))
    parts.append(preview(copy))
    app.push_screen(Dialog(title, "\n\n".join(part for part in parts if part), {
        "recover": tr("Recuperar"), "discard": tr("Descartar"), "later": tr("Ahora no")}), answer)
