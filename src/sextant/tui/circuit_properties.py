"""Las propiedades del elemento elegido, debajo de la paleta del editor de circuitos.

Enter, cambiar de casilla o pulsar en el dibujo aplican lo escrito; Esc lo deja como estaba.
"""

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.widgets import Input, Label, Select, Static

from sextant.circuit_edit import angle_of
from sextant.circuits import KINDS, Branch, Circuit, Device, _check_element, datum_text, read_datum, state_of
from sextant.i18n import tr
from sextant.tui.key_bar import KeyBar

FIELDS = {   # casillas: (rótulo, ejemplo)
    "name": (tr("Nombre"), "R_1"),
    "value": (tr("Valor"), ""),
    "primary": (tr("Primario"), "50 [mH]"),
    "secondary": (tr("Secundario"), "20 [mH]"),
    "position": (tr("Cursor %"), "50"),
    "control": (tr("Depende de"), ""),
    "voltage": (tr("Tensión"), "U_R = 12 [V]"),
    "current": (tr("Corriente"), "I_1 = 2 [A]"),
    "angle": (tr("Ángulo °"), "30"),
}
DATA = ("voltage", "current")      # admiten también un dato, para hallar una incógnita
LABELS = [(tr("Ambos"), "both"), (tr("El nombre"), "name"), (tr("El valor"), "value")]
EXAMPLES = {"ohm": "10 [Ω]", "volt": "12 [V]", "ampere": "2 [A]", "farad": "100 [µF]", "henry": "10 [mH]",
            "siemens": "0.5 [S]", "watt": "750 [W]", "ratio": "10:1", "": "100"}
STATES = {"open": tr("Abierto"), "closed": tr("Cerrado"), "1": tr("En el 1"), "2": tr("En el 2")}
TURNS = [("", "⟲ 90°", "screen.rotate"), ("", "⟳ 90°", "screen.rotate(-1)")]


def fields_of(element: Branch | Device) -> list[str]:
    """Las casillas que tiene cada elemento."""
    kind = KINDS[element.kind]
    if element.kind == "wire":
        return ["current"]
    names = ["name", *(["value"] if kind.value_name else []), *(["control"] if kind.control else [])]
    if isinstance(element, Branch):
        return [*names, "voltage", "current", "angle", "label"]
    names += {"coupled inductors": ["primary", "secondary"], "potentiometer": ["position"]}.get(element.kind, [])
    return names if element.kind in ("node", "terminal") else [*names, "angle"]


def read_position(text: str) -> float:
    """'40 %' o '37,5' → de 0 a 100; ValueError que lo explica si no vale."""
    try:
        position = float(text.strip().replace(",", ".").removesuffix("%"))
        if 0 <= position <= 100:
            return position
    except ValueError:
        pass
    raise ValueError(tr("Escribe la posición del cursor de 0 a 100, en %"))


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
        with Horizontal(id="row-state"):
            yield Label(tr("Estado"))
            yield KeyBar(id="state")
        with Horizontal(id="row-dots"):
            yield Label(tr("Puntos"))
            yield KeyBar(id="dots")
        with Horizontal(id="row-side"):
            yield Label(tr("Texto"))
            yield KeyBar(id="side")
        with Horizontal(id="row-turn"):
            yield Label(tr("Girar"))
            yield KeyBar(id="turn")
        with Horizontal(id="row-solved"):
            yield Label(tr("Resolución"))
            yield Static(id="solved")

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False
        self.query_one("#side", KeyBar).show([("", "⇄ " + tr("Al otro lado"), "screen.flip_label")])
        self.query_one("#turn", KeyBar).show(TURNS)
        self.query_one("#dots", KeyBar).show([("", "⇅ " + tr("Prim."), "screen.flip_dot('primary')"),
                                              ("", "⇅ " + tr("Secun."), "screen.flip_dot('secondary')")])

    def show(self, element: Branch | Device | None, count: int) -> None:
        """Enseña un elemento; de un grupo, solo lo que se puede hacer con todos."""
        if (element, count) == self.shown:
            return
        self.shown, self.element = (element, count), element
        self.set_class(count > 0, "visible")
        names = fields_of(element) if element else []
        rows = {*names, *(["side"] if "label" in names or count > 1 else []),
                *(["turn"] if "angle" in names or count > 1 else []), *(["solved"] if element else []),
                *(["state"] if element and KINDS[element.kind].states else []),
                *(["dots"] if element and element.kind in ("transformer", "coupled inductors") else [])}
        for row in self.children:
            row.set_class(row.id.removeprefix("row-") not in rows, "off")
        if element:
            kind = KINDS[element.kind]
            self.border_title = kind.label
            self.query_one("#row-value Label", Label).update(kind.value_name)
            self.query_one("#solved", Static).update(tr("se resuelve") if kind.solved else tr("solo se dibuja"))
            if kind.states:
                self.query_one("#state", KeyBar).show([("", "⇄ " + STATES[state_of(element)], "screen.next_state")])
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
            value = angle_of(element) if name == "angle" else getattr(element, name)
            if name in DATA:              # con su dato, si lo lleva: U_R = 12 [V]
                value = datum_text(value, getattr(element, f"{name}_value", ""))
            box.value = self.filled[name] = value if isinstance(value, str) else f"{value:g}"
            kind = KINDS[element.kind]
            box.placeholder = "I_1" if element.kind == "wire" else {"value": EXAMPLES[kind.unit], "control": "U_R" if kind.control == "voltage" else "I_1"}.get(
                name, FIELDS[name][1])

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
        new = element._replace(**{name: text for name, text in texts.items() if name not in ("angle", "position", *DATA)})
        for name in DATA:
            if name in texts:
                text, value = read_datum(texts[name])
                new = new._replace(**{name: text, f"{name}_value": value})
        if "label" in fields_of(element):
            new = new._replace(label=self.query_one("#label", Select).value)
        angle = None
        try:
            if texts.get("angle") != self.filled.get("angle"):
                angle = read_angle(texts["angle"])
            if texts.get("position") != self.filled.get("position"):
                new = new._replace(position=read_position(texts["position"]))
            if new != element:
                _check_element(new)           # él solo: lo que falle con los demás lo dice la pantalla
            if new != element or angle is not None:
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
