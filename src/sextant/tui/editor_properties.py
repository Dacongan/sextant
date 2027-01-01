"""Las propiedades del elemento elegido, debajo de la paleta de un editor.

Enter, cambiar de casilla o pulsar en el dibujo aplican lo escrito; Esc lo deja como estaba.
Qué datos tiene cada elemento lo dice cada editor: el de circuitos, en circuit_properties.py.
"""

from collections.abc import Iterable

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Input, Label, Select

from sextant.i18n import tr


def read_angle(text: str) -> float:
    """'30°' o '22,5' → grados; ValueError que lo explica si no es un número."""
    try:
        angle = float(text.strip().replace(",", ".").removesuffix("°"))
        if abs(angle) < 1e6:              # ni infinito, ni NaN
            return angle
    except ValueError:
        pass
    raise ValueError(tr("Escribe un número de grados, como 30 o 22.5"))


class EditorProperties(Vertical):
    """Un renglón por dato: cada uno es un Horizontal con id "row-<dato>", y su casilla, un Input con id "<dato>".

    Cada editor pone sus renglones en compose() y dice, con las funciones de abajo, cuáles se enseñan, qué
    hay en cada casilla y qué elemento sale de lo escrito.
    """

    DEFAULT_CSS = """
    EditorProperties { height: auto; border: round $secondary; padding: 0 1; display: none; }
    EditorProperties.visible { display: block; }
    EditorProperties Horizontal { height: 1; }
    EditorProperties Horizontal.off { display: none; }
    EditorProperties Label { width: 11; }
    EditorProperties Input, EditorProperties Select { width: 1fr; }
    EditorProperties KeyBar { width: 1fr; height: 1; padding: 0; }
    """
    BINDINGS = [
        Binding("up", "app.focus_previous", show=False),
        Binding("down", "app.focus_next", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.element = None
        self.shown = None                     # lo que hay puesto: (elemento, cuántos hay elegidos)
        self.filled: dict[str, str] = {}      # lo que se escribió en cada casilla al elegirlo

    # --- Lo que pone cada editor ---

    def rows(self, element, count: int) -> Iterable[str]:
        """Los renglones que se enseñan; `element` es None si hay un grupo de `count` elementos."""
        raise NotImplementedError

    def title(self, element) -> str:
        """El nombre de ese tipo de elemento, para el marco."""
        raise NotImplementedError

    def boxes(self, element) -> dict[str, tuple[str, str]]:
        """Lo que va en cada casilla: {dato: (texto, ejemplo para cuando está vacía)}"""
        raise NotImplementedError

    def read(self, element, texts: dict[str, str]):
        """El elemento con lo escrito, y su ángulo si ha cambiado o None. ValueError si algo no vale."""
        raise NotImplementedError

    # --- Común ---

    def text_rows(self, labels: dict[str, str]) -> ComposeResult:
        """Los renglones de las casillas: {dato: rótulo}"""
        for name, label in labels.items():
            with Horizontal(id=f"row-{name}"):
                yield Label(label)
                yield Input(id=name, compact=True)

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False

    def show(self, element, count: int) -> None:
        """Enseña un elemento; de un grupo, solo lo que se puede hacer con todos."""
        if (element, count) == self.shown:
            return
        self.shown, self.element = (element, count), element
        self.set_class(count > 0, "visible")
        rows = set(self.rows(element, count)) if count else set()
        for row in self.children:
            row.set_class(row.id.removeprefix("row-") not in rows, "off")
        if element:
            self.border_title = self.title(element)
            self.fill()
        elif count:
            self.border_title = tr("{} elementos", count)

    def fill(self) -> None:
        """Pone en las casillas los datos del elemento."""
        self.filled = {}
        for name, (text, example) in self.boxes(self.element).items():
            box = self.query_one(f"#{name}", Input)
            box.value = self.filled[name] = text
            box.placeholder = example

    def edit(self, name: str = "") -> None:
        """Pone el cursor en una casilla: por defecto, la primera."""
        box = self.query_one(f"#{name or next(iter(self.filled))}", Input)
        box.focus()
        box.action_select_all()

    def apply(self) -> str:
        """Aplica lo escrito, si ha cambiado algo. Devuelve por qué no se puede, o ""."""
        if self.element is None:
            return ""
        texts = {name: self.query_one(f"#{name}", Input).value.strip() for name in self.filled}
        try:
            new, angle = self.read(self.element, texts)
            if new != self.element or angle is not None:
                self.screen.change(new, angle)
        except ValueError as error:
            return str(error)
        return ""

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.screen.leave_properties(stay=True)

    def on_select_changed(self, event: Select.Changed) -> None:
        event.stop()
        self.apply()

    def on_descendant_blur(self) -> None:
        if self.screen.is_current:
            self.apply()
