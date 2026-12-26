"""Las propiedades del elemento elegido, debajo de la paleta del editor de circuitos.

Enter, cambiar de casilla o pulsar en el dibujo aplican lo escrito; Esc lo deja como estaba.
"""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Input, Label, Select

from sextant.circuit_edit import angle_of
from sextant.circuits import KINDS, Branch, Circuit, Device, check
from sextant.i18n import tr
from sextant.tui.key_bar import KeyBar

FIELDS = {   # casillas: (rótulo, ejemplo)
    "name": (tr("Nombre"), "R_1"),
    "value": (tr("Valor"), ""),
    "voltage": (tr("Tensión"), "U_R"),
    "current": (tr("Corriente"), "I_1"),
    "angle": (tr("Ángulo °"), "30"),
}
LABELS = [(tr("Ambos"), "both"), (tr("El nombre"), "name"), (tr("El valor"), "value")]
EXAMPLES = {"ohm": "10 [Ω]", "volt": "12 [V]", "ampere": "2 [A]", "farad": "100 [µF]", "henry": "10 [mH]", "": "100"}
TURNS = [("", "⟲ 90°", "screen.rotate"), ("", "⟳ 90°", "screen.rotate(-1)")]


def fields_of(element: Branch | Device) -> list[str]:
    """Las casillas que tiene cada elemento."""
    if isinstance(element, Branch):
        return ["current"] if element.kind == "wire" else [*FIELDS, "label"]
    return {"npn": ["name", "value", "angle"], "ground": ["name", "angle"]}.get(element.kind, ["name"])


def read_angle(text: str) -> float:
    """'30°' o '22,5' → grados; ValueError que lo explica si no es un número."""
    try:
        angle = float(text.strip().replace(",", ".").removesuffix("°"))
        if abs(angle) < 1e6:              # ni infinito, ni NaN
            return angle
    except ValueError:
        pass
    raise ValueError(tr("Escribe un número de grados, como 30 o 22.5"))


class CircuitProperties(Vertical):
    DEFAULT_CSS = """
    CircuitProperties { height: auto; border: round $secondary; padding: 0 1; display: none; }
    CircuitProperties.visible { display: block; }
    CircuitProperties Horizontal { height: 1; }
    CircuitProperties Horizontal.off { display: none; }
    CircuitProperties Label { width: 11; }
    CircuitProperties Input, CircuitProperties Select { width: 1fr; }
    CircuitProperties KeyBar { width: 1fr; height: 1; padding: 0; }
    """
    BINDINGS = [
        Binding("up", "app.focus_previous", show=False),
        Binding("down", "app.focus_next", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.element: Branch | Device | None = None
        self.shown = None                     # lo que hay puesto: (elemento, cuántos hay elegidos)
        self.filled: dict[str, str] = {}      # lo que se escribió en cada casilla al elegirlo

    def compose(self) -> ComposeResult:
        for name, (label, _) in FIELDS.items():
            with Horizontal(id=f"row-{name}"):
                yield Label(label)
                yield Input(id=name, compact=True)
        with Horizontal(id="row-label"):
            yield Label(tr("Se escribe"))
            yield Select(LABELS, allow_blank=False, id="label", compact=True)
        with Horizontal(id="row-side"):
            yield Label(tr("Texto"))
            yield KeyBar(id="side")
        with Horizontal(id="row-turn"):
            yield Label(tr("Girar"))
            yield KeyBar(id="turn")

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False
        self.query_one("#side", KeyBar).show([("", "⇄ " + tr("Al otro lado"), "screen.flip_label")])
        self.query_one("#turn", KeyBar).show(TURNS)

    def show(self, element: Branch | Device | None, count: int) -> None:
        """Enseña un elemento; de un grupo, solo lo que se puede hacer con todos."""
        if (element, count) == self.shown:
            return
        self.shown, self.element = (element, count), element
        self.set_class(count > 0, "visible")
        names = fields_of(element) if element else []
        rows = {*names, *(["side"] if "label" in names or count > 1 else []),
                *(["turn"] if "angle" in names or count > 1 else [])}
        for row in self.children:
            row.set_class(row.id.removeprefix("row-") not in rows, "off")
        if element:
            self.border_title = KINDS[element.kind].label
            self.fill()
        elif count:
            self.border_title = tr("{} elementos", count)

    def fill(self) -> None:
        """Pone en las casillas los datos del elemento."""
        element, self.filled = self.element, {}
        for name in fields_of(element):
            if name == "label":
                self.query_one("#label", Select).value = element.label
                continue
            box = self.query_one(f"#{name}", Input)
            box.value = self.filled[name] = f"{angle_of(element):g}" if name == "angle" else getattr(element, name)
            box.placeholder = FIELDS[name][1] or EXAMPLES[KINDS[element.kind].unit]

    def edit(self, name: str = "") -> None:
        """Pone el cursor en una casilla: por defecto, la primera."""
        box = self.query_one(f"#{name or fields_of(self.element)[0]}", Input)
        box.focus()
        box.action_select_all()

    def apply(self) -> str:
        """Aplica lo escrito, si ha cambiado algo. Devuelve por qué no se puede, o ""."""
        element = self.element
        if element is None:
            return ""
        texts = {name: self.query_one(f"#{name}", Input).value.strip() for name in self.filled}
        new = element._replace(**{name: text for name, text in texts.items() if name != "angle"})
        if "label" in fields_of(element):
            new = new._replace(label=self.query_one("#label", Select).value)
        angle = None
        try:
            if texts.get("angle") != self.filled.get("angle"):
                angle = read_angle(texts["angle"])
            if new != element:
                check(Circuit([new]))
        except ValueError as error:
            return str(error)
        if new != element or angle is not None:
            self.screen.change(new, angle)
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
