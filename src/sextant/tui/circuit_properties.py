"""Las propiedades de cada elemento de un circuito. Cómo se escriben y se aplican está en editor_properties.py."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Label, Select, Static

from sextant.circuit_edit import angle_of
from sextant.circuits import KINDS, Branch, Device, _check_element, datum_text, read_datum, state_of
from sextant.i18n import tr
from sextant.tui.editor_properties import EditorProperties, read_angle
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


class CircuitProperties(EditorProperties):
    def compose(self) -> ComposeResult:
        yield from self.text_rows({name: label for name, (label, _) in FIELDS.items()})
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
        self.query_one("#side", KeyBar).show([("", "⇄ " + tr("Al otro lado"), "screen.flip_label")])
        self.query_one("#turn", KeyBar).show(TURNS)
        self.query_one("#dots", KeyBar).show([("", "⇅ " + tr("Prim."), "screen.flip_dot('primary')"),
                                              ("", "⇅ " + tr("Secun."), "screen.flip_dot('secondary')")])

    def rows(self, element: Branch | Device | None, count: int) -> set[str]:
        names = fields_of(element) if element else []
        return {*names, *(["side"] if "label" in names or count > 1 else []),
                *(["turn"] if "angle" in names or count > 1 else []), *(["solved"] if element else []),
                *(["state"] if element and KINDS[element.kind].states else []),
                *(["dots"] if element and element.kind in ("transformer", "coupled inductors") else [])}

    def title(self, element: Branch | Device) -> str:
        return KINDS[element.kind].label

    def fill(self) -> None:
        super().fill()
        element, kind = self.element, KINDS[self.element.kind]
        self.query_one("#row-value Label", Label).update(kind.value_name)
        self.query_one("#solved", Static).update(tr("se resuelve") if kind.solved else tr("solo se dibuja"))
        if kind.states:
            self.query_one("#state", KeyBar).show([("", "⇄ " + STATES[state_of(element)], "screen.next_state")])
        if "label" in fields_of(element):
            self.query_one("#label", Select).value = element.label

    def boxes(self, element: Branch | Device) -> dict[str, tuple[str, str]]:
        kind, boxes = KINDS[element.kind], {}
        examples = {name: example for name, (_, example) in FIELDS.items()} | {
            "value": EXAMPLES[kind.unit], "control": "U_R" if kind.control == "voltage" else "I_1"}
        if element.kind == "wire":
            examples["current"] = "I_1"
        for name in fields_of(element):
            if name == "label":               # no es una casilla: se elige de una lista
                continue
            value = angle_of(element) if name == "angle" else getattr(element, name)
            if name in DATA:                  # con su dato, si lo lleva: U_R = 12 [V]
                value = datum_text(value, getattr(element, f"{name}_value", ""))
            boxes[name] = value if isinstance(value, str) else f"{value:g}", examples[name]
        return boxes

    def read(self, element: Branch | Device, texts: dict[str, str]) -> tuple[Branch | Device, float | None]:
        new = element._replace(**{name: text for name, text in texts.items() if name not in ("angle", "position", *DATA)})
        for name in DATA:
            if name in texts:
                text, value = read_datum(texts[name])
                new = new._replace(**{name: text, f"{name}_value": value})
        if "label" in fields_of(element):
            new = new._replace(label=self.query_one("#label", Select).value)
        angle = None
        if texts.get("angle") != self.filled.get("angle"):
            angle = read_angle(texts["angle"])
        if texts.get("position") != self.filled.get("position"):
            new = new._replace(position=read_position(texts["position"]))
        if new != element:
            _check_element(new)               # él solo: lo que falle con los demás lo dice la pantalla
        return new, angle
