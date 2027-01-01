"""Archivos .sxt: un ciclo en JSON, con un equipo o una tubería por línea.

    {
    "sextant_cycle": 1,
    "made_with": "1.6.0",
    "fluid": "Water",
    "power": "100 [MW]",
    "elements": [
    {"kind": "turbine", "name": "T", "at": [6, 2], "eta": "0.85"},
    {"kind": "pipe", "start": "T", "end": "Cond", "P": "0.08 [bar]"}
    ]
    }

El primer número es la versión del formato: si es mayor que FORMAT, el archivo no se abre. De cada
elemento solo se escribe lo que no tiene su valor por defecto. Un ciclo al que le faltan datos también se
guarda y se abre: aquí solo se revisa que el archivo esté bien escrito. Lo común, en drawing.py.
"""

import json
from pathlib import Path

from sextant import __version__
from sextant.cycles import KINDS, Cycle, Device, Pipe
from sextant.drawing import (
    drawing_text, element_line, is_point, parse_drawing, read_drawing, with_extension, write_drawing,
)
from sextant.i18n import tr

FORMAT = 1
DAMAGED = tr("está dañado o no es un ciclo de Sextant")
USUAL = Cycle([], [])                                     # valores por defecto
HEADING = tuple(name for name in Cycle._fields if name not in ("devices", "pipes"))


def cycle_path(path: str | Path) -> Path:
    """El archivo en el que se guarda un ciclo: añade la extensión .sxt si falta."""
    return with_extension(path, ".sxt")


# --- Escribir ---

def _pipe_line(pipe: Pipe) -> str:
    line = json.loads(element_line(pipe, Pipe(), ("start", "end")))
    return json.dumps({"kind": "pipe"} | line, ensure_ascii=False)


def cycle_text(cycle: Cycle) -> str:
    """El contenido del archivo .sxt de un ciclo."""
    heading = {"sextant_cycle": FORMAT, "made_with": __version__}
    heading |= {name: getattr(cycle, name) for name in HEADING
                if name == "fluid" or getattr(cycle, name) != getattr(USUAL, name)}
    return drawing_text(heading, [element_line(device, Device("", ""), ("kind", "name", "at")) for device in cycle.devices]
                        + [_pipe_line(pipe) for pipe in cycle.pipes])


def write_cycle(path: str | Path, cycle: Cycle) -> Path:
    """Guarda un ciclo y devuelve su archivo, con la extensión .sxt."""
    path = cycle_path(path)
    write_drawing(path, cycle_text(cycle))
    return path


# --- Leer ---

def _valid(name: str, value) -> bool:
    """True si el valor de un campo es del tipo que toca."""
    if name == "at":
        return is_point(value)
    if name == "number":
        return isinstance(value, int) and not isinstance(value, bool) and 0 <= value < 1000
    if name in ("incompressible", "ideal"):
        return isinstance(value, bool)
    return isinstance(value, str)


def _element(data, number: int) -> Device | Pipe:
    kind = data.get("kind") if isinstance(data, dict) else None
    if not isinstance(kind, str):
        raise ValueError(tr("está dañado: el elemento {} no se entiende", number))
    if kind != "pipe" and kind not in KINDS:
        raise ValueError(tr("el elemento {} es de un tipo que este Sextant no conoce: «{}»", number, kind))
    shape = Pipe if kind == "pipe" else Device
    fields = {name: value for name, value in data.items() if shape is Device or name != "kind"}
    for name, value in fields.items():
        if name not in shape._fields or not _valid(name, value):
            raise ValueError(tr("está dañado: el elemento {} tiene mal el campo «{}»", number, name))
    if shape is Device and "name" not in fields:
        raise ValueError(tr("está dañado: el elemento {} no se entiende", number))
    return shape(**{name: tuple(value) if isinstance(value, list) else value for name, value in fields.items()})


def parse_cycle(text: str) -> Cycle:
    """El ciclo de un texto .sxt. Lanza un ValueError que dice por qué no se puede abrir."""
    data = parse_drawing(text, "sextant_cycle", FORMAT, DAMAGED)
    heading = {name: data[name] for name in HEADING if name in data}
    if not all(_valid(name, value) for name, value in heading.items()):
        raise ValueError(DAMAGED)
    elements = [_element(element, number) for number, element in enumerate(data["elements"], 1)]
    return Cycle([e for e in elements if isinstance(e, Device)], [e for e in elements if isinstance(e, Pipe)], **heading)


def read_cycle(path: str | Path) -> Cycle:
    """Abre un archivo .sxt. Lanza OSError si no se puede leer y ValueError si no vale."""
    return parse_cycle(read_drawing(path, DAMAGED))
