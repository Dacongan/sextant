"""Las propiedades de cada elemento de una estructura y, sin nada elegido, las del dibujo.

Cómo se escriben y se aplican está en editor_properties.py.
"""

import math
import re

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Label, Select

from sextant.i18n import tr
from sextant.structure_edit import angle_of, is_member, turns
from sextant.structures import (
    ARCHES, KINDS, Mark, Span, Structure, _check_element, _coordinate, distance, point_text, polar, direction, read_scale,
)
from sextant.tui.editor_properties import EditorProperties, read_angle
from sextant.tui.key_bar import KeyBar

FIELDS = {   # casillas: (rótulo, ejemplo)
    "text": (tr("Texto"), ""),
    "length": (tr("Largo, cm"), "4"),
    "angle": (tr("Ángulo °"), "30"),
    "sweep": (tr("Abarca °"), "45"),
    "rise": (tr("Flecha, cm"), "2"),
    "q1": (tr("Al inicio"), tr("de 0 a 1")),
    "q2": (tr("Al final"), tr("de 0 a 1")),
    "height": (tr("Alto, cm"), "0.7"),
    "offset": (tr("Separar cm"), "0"),
    "at": (tr("Sitio"), "(3, 0)"),
    "start": (tr("Desde"), "(0, 0)"),
    "end": (tr("Hasta"), "(4, 0)"),
    "scale": (tr("Escala"), "1 cm = 2 m"),
}
POINTS = ("at", "start", "end")
EXAMPLES = {"distributed load": "q = 4 [kN/m]", "force": "P = 10 [kN]", "weight": "G = 5 [kN]", "moment": "M_0",
            "dimension": "2a = 5 [m]", "angle": "α", "node": "A"}
CHOICES = {   # listas: (rótulo, [(lo que se lee, lo que se guarda)])
    "load": (tr("Dirección"), [(tr("Perpendicular"), "normal"), (tr("Vertical"), "vertical"), (tr("En planta"), "projected")]),
    "dimension": (tr("Dirección"), [(tr("Paralela"), "normal"), (tr("Horizontal"), "x"), (tr("Vertical"), "y")]),
    "notation": (tr("Notación"), [("N_x V_z M_y", "xz"), ("N_x V_y M_z", "xy")]),
}


def fields_of(element: Span | Mark | Structure) -> list[str]:
    """Las casillas que tiene cada elemento."""
    if isinstance(element, Structure):
        return ["scale"]
    if isinstance(element, Mark):
        text = ["text"] if element.kind in EXAMPLES else []
        return [*text, *(["angle"] if turns(element.kind) else []), *(["sweep"] if element.kind == "angle" else []), "at"]
    if is_member(element):
        return ["length", "angle", *(["rise"] if element.kind in ARCHES else []), "start", "end"]
    return {"distributed load": ["text", "q1", "q2", "height"], "dimension": ["text", "offset"]}.get(element.kind, []) + [
        "start", "end"]


def choice_of(element: Span | Mark | Structure) -> str:
    """La lista que tiene un elemento, o ""."""
    if isinstance(element, Structure):
        return "notation"
    return {"distributed load": "load", "dimension": "dimension"}.get(element.kind, "")


def read_number(text: str) -> float:
    """'2,5' o '2.5 cm' → 2.5; ValueError que lo explica si no es un número."""
    try:
        number = float(text.strip().replace(",", ".").removesuffix("cm"))
        if math.isfinite(number):
            return number
    except ValueError:
        pass
    raise ValueError(tr("«{}» no es un número", text))


def read_point(text: str) -> tuple[float, float]:
    """'(3, 1.5)', '3 1.5' o '3; 1,5' → (3.0, 1.5); ValueError que lo explica si no vale."""
    parts = re.split(r"\s*;\s*|\s*,\s+|\s+", text.strip().strip("()").strip())
    parts = parts[0].split(",") if len(parts) == 1 else parts
    if len(parts) != 2:
        raise ValueError(tr("Escribe un punto en centímetros, como (3, 1.5)"))
    return read_number(parts[0]), read_number(parts[1])


class StructureProperties(EditorProperties):
    def compose(self) -> ComposeResult:
        yield from self.text_rows({name: label for name, (label, _) in FIELDS.items()})
        for name, (label, options) in CHOICES.items():
            with Horizontal(id=f"row-{name}"):
                yield Label(label)
                yield Select(options, allow_blank=False, id=name, compact=True)
        for name, label in (("side", tr("Lado")), ("sense", tr("Sentido")), ("turn", tr("Girar")),
                            ("legend", tr("Leyenda")), ("missing", tr("Cotas"))):
            with Horizontal(id=f"row-{name}"):
                yield Label(label)
                yield KeyBar(id=name)

    def on_mount(self) -> None:
        self.query_one("#side", KeyBar).show([("", "⇄ " + tr("Al otro lado"), "screen.flip")])
        self.query_one("#sense", KeyBar).show([("", "⇄ " + tr("Invertir"), "screen.swap")])
        self.query_one("#turn", KeyBar).show([("", "⟲ 90°", "screen.rotate"), ("", "⟳ 90°", "screen.rotate(-1)")])
        self.query_one("#missing", KeyBar).show([("", "+ " + tr("Las que faltan"), "screen.dimensions")])

    def rows(self, element: Span | Mark | Structure | None, count: int) -> set[str]:
        if element is None:
            return {"turn"}
        names = {*fields_of(element), choice_of(element)} - {""}
        if isinstance(element, Structure):
            return names | {"legend", "missing"}
        kind = element.kind
        return names | ({"side"} if kind in (*ARCHES, "distributed load", "dimension", "force") else set()) \
            | ({"sense"} if kind in ("distributed load", "force", "moment") or is_member(element) else set()) \
            | ({"turn"} if turns(kind) or is_member(element) else set())

    def title(self, element: Span | Mark | Structure) -> str:
        return tr("Dibujo") if isinstance(element, Structure) else KINDS[element.kind].label

    def fill(self) -> None:
        super().fill()
        element, choice = self.element, choice_of(self.element)
        if choice:
            self.query_one(f"#{choice}", Select).value = element.notation if choice == "notation" else element.direction
        if isinstance(element, Structure):
            self.query_one("#legend", KeyBar).show(
                [("", "⇄ " + (tr("Sí") if element.legend else tr("No")), "screen.toggle_legend")])

    def boxes(self, element: Span | Mark | Structure) -> dict[str, tuple[str, str]]:
        found = {}
        for name in fields_of(element):
            example = EXAMPLES.get(element.kind, "") if name == "text" else FIELDS[name][1]
            if name in POINTS:
                value = point_text(getattr(element, name))
            elif name in ("text", "scale"):
                value = getattr(element, name)
            else:
                value = _coordinate(distance(element.start, element.end) if name == "length" else
                                    angle_of(element) if name == "angle" else getattr(element, name))
            found[name] = value, example
        return found

    def read(self, element: Span | Mark | Structure, texts: dict[str, str]):
        new, angle = element, None
        choice = choice_of(element)
        if choice:
            new = new._replace(**{"notation" if choice == "notation" else "direction": self.query_one(f"#{choice}", Select).value})
        for name, text in texts.items():
            if text == self.filled.get(name):     # los números se enseñan redondeados: lo que no se toca queda igual
                continue
            if name == "angle":
                angle = read_angle(text)
            elif name == "length":
                size = read_number(text)
                if size <= 0:
                    raise ValueError(tr("El largo tiene que ser mayor que 0"))
                new = new._replace(end=polar(new.start, direction(new.start, new.end), size))
            else:
                new = new._replace(**{name: read_point(text) if name in POINTS else text if name in ("text", "scale")
                                      else read_angle(text) if name == "sweep" else read_number(text)})
        if isinstance(new, Structure):
            if new.scale and new.scale != element.scale:
                read_scale(new.scale)
        elif new != element:
            _check_element(new)                   # él solo: lo que falle con los demás lo dice la pantalla
        return new, angle
