"""Archivos .sxe: una estructura en JSON, con un elemento por línea.

    {
    "sextant_structure": 1,
    "made_with": "1.5.0",
    "scale": "1 cm = 2 m",
    "notation": "xz",
    "legend": true,
    "elements": [
    {"kind": "bar", "start": [0, 0], "end": [6, 0]},
    {"kind": "pinned support", "at": [0, 0]}
    ]
    }

El primer número es la versión del formato: si es mayor que FORMAT, el archivo no se abre. La escala va
siempre, vacía si el dibujo es esquemático. De cada elemento solo se escribe lo que no tiene su valor por
defecto. Una estructura con algo mal puesto también se guarda y se abre: aquí solo se revisa que el
archivo esté bien escrito. Lo que vale para cualquier dibujo está en drawing.py.
"""

from pathlib import Path

from sextant import __version__
from sextant.drawing import (
    drawing_text, element_line, is_number, is_point, parse_drawing, read_drawing, with_extension, write_drawing,
)
from sextant.i18n import tr
from sextant.structures import DIMENSIONS, KINDS, LOADS, NOTATIONS, Mark, Span, Structure

FORMAT = 1
SAMPLES = {Span: Span("bar", (0, 0), (0, 0)), Mark: Mark("node", (0, 0))}   # valores por defecto
DAMAGED = tr("está dañado o no es una estructura de Sextant")


def structure_path(path: str | Path) -> Path:
    """El archivo en el que se guarda una estructura: añade la extensión .sxe si falta."""
    return with_extension(path, ".sxe")


# --- Escribir ---

def structure_text(structure: Structure) -> str:
    """El contenido del archivo .sxe de una estructura."""
    heading = {"sextant_structure": FORMAT, "made_with": __version__, "scale": structure.scale,
               "notation": structure.notation, "legend": structure.legend}
    return drawing_text(heading, [element_line(e, SAMPLES[type(e)], ("kind", "start", "end", "at"))
                                  for e in structure.elements])


def write_structure(path: str | Path, structure: Structure) -> Path:
    """Guarda una estructura y devuelve su archivo, con la extensión .sxe."""
    path = structure_path(path)
    write_drawing(path, structure_text(structure))
    return path


# --- Leer ---

def _valid(name: str, value) -> bool:
    """True si el valor de un campo es del tipo que toca."""
    if name in ("start", "end", "at"):
        return is_point(value)
    if name in ("kind", "text"):
        return isinstance(value, str)
    if name == "direction":
        return value in (*LOADS, *DIMENSIONS)
    if name in ("flipped", "push", "clockwise"):
        return isinstance(value, bool)
    return is_number(value)


def _element(data, number: int) -> Span | Mark:
    kind = data.get("kind") if isinstance(data, dict) else None
    if not isinstance(kind, str):
        raise ValueError(tr("está dañado: el elemento {} no se entiende", number))
    if kind not in KINDS:
        raise ValueError(tr("el elemento {} es de un tipo que este Sextant no conoce: «{}»", number, kind))
    shape = KINDS[kind].shape
    for name, value in data.items():
        if name not in shape._fields or not _valid(name, value):
            raise ValueError(tr("está dañado: el elemento {} tiene mal el campo «{}»", number, name))
    if not ({"at"} if shape is Mark else {"start", "end"}) <= set(data):
        raise ValueError(tr("está dañado: el elemento {} no se entiende", number))
    return shape(**{name: tuple(value) if isinstance(value, list) else value for name, value in data.items()})


def parse_structure(text: str) -> Structure:
    """La estructura de un texto .sxe. Lanza un ValueError que dice por qué no se puede abrir."""
    data = parse_drawing(text, "sextant_structure", FORMAT, DAMAGED)
    scale, notation, legend = data.get("scale", ""), data.get("notation", "xz"), data.get("legend", True)
    if not isinstance(scale, str) or notation not in NOTATIONS or not isinstance(legend, bool):
        raise ValueError(DAMAGED)
    return Structure([_element(element, number) for number, element in enumerate(data["elements"], 1)], scale, notation, legend)


def read_structure(path: str | Path) -> Structure:
    """Abre un archivo .sxe. Lanza OSError si no se puede leer y ValueError si no vale."""
    return parse_structure(read_drawing(path, DAMAGED))
