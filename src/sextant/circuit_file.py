"""Archivos .sxc: un circuito en JSON, con un elemento por línea.

    {
    "sextant_circuit": 1,
    "made_with": "1.2.0",
    "resistors": "european",
    "inductors": "cute",
    "frequency": "50 [Hz]",
    "elements": [
    {"kind": "resistor", "start": [0, 0], "end": [3, 0], "name": "R_1", "value": "10 [Ω]"},
    {"kind": "wire", "start": [3, 0], "end": "Q1.B"}
    ]
    }

El primer número es la versión del formato: si es mayor que FORMAT, el archivo no se abre.
Solo se escribe lo que no tiene su valor por defecto; la frecuencia, si se ha puesto. Un circuito con errores (dos elementos con
el mismo nombre, un extremo mal puesto) también se guarda y se abre: aquí solo se revisa que el
archivo esté bien escrito. Lo que vale para cualquier dibujo está en drawing.py.
"""

from pathlib import Path

from sextant import __version__
from sextant.circuits import KINDS, STYLES, Branch, Circuit, Device
from sextant.drawing import (
    drawing_text, element_line, is_number, is_point, parse_drawing, read_drawing, with_extension, write_drawing,
)
from sextant.i18n import tr

FORMAT = 1
SAMPLES = {Branch: Branch("wire", (0, 0), (0, 0)), Device: Device("node", (0, 0))}   # valores por defecto
DAMAGED = tr("está dañado o no es un circuito de Sextant")


def circuit_path(path: str | Path) -> Path:
    """El archivo en el que se guarda un circuito: añade la extensión .sxc si falta."""
    return with_extension(path, ".sxc")


# --- Escribir ---

def circuit_text(circuit: Circuit) -> str:
    """El contenido del archivo .sxc de un circuito."""
    heading = {"sextant_circuit": FORMAT, "made_with": __version__,
               "resistors": circuit.resistors, "inductors": circuit.inductors}
    if circuit.frequency:
        heading["frequency"] = circuit.frequency
    return drawing_text(heading, [element_line(e, SAMPLES[type(e)], ("kind", "start", "end", "at"))
                                  for e in circuit.elements])


def write_circuit(path: str | Path, circuit: Circuit) -> Path:
    """Guarda un circuito y devuelve su archivo, con la extensión .sxc."""
    path = circuit_path(path)
    write_drawing(path, circuit_text(circuit))
    return path


# --- Leer ---

def _valid(name: str, value) -> bool:
    """True si el valor de un campo es del tipo que toca."""
    if name in ("start", "end", "at"):
        return is_point(value) or name != "at" and isinstance(value, str)
    if name in ("angle", "position"):
        return is_number(value) and (name == "angle" or 0 <= value <= 100)
    if name in ("mirrored", "voltage_reversed", "current_reversed", "voltage_arrow", "label_reversed",
                "primary_dot_down", "secondary_dot_down"):
        return isinstance(value, bool)
    if name == "label":
        return value in ("both", "name", "value")
    return isinstance(value, str)


def _element(data, number: int) -> Branch | Device:
    kind = data.get("kind") if isinstance(data, dict) else None
    if not isinstance(kind, str):
        raise ValueError(tr("está dañado: el elemento {} no se entiende", number))
    if kind not in KINDS:
        raise ValueError(tr("el elemento {} es de un tipo que este Sextant no conoce: «{}»", number, kind))
    cls, needed = (Device, {"at"}) if KINDS[kind].terminals else (Branch, {"start", "end"})
    for name, value in data.items():
        if name not in cls._fields or not _valid(name, value):
            raise ValueError(tr("está dañado: el elemento {} tiene mal el campo «{}»", number, name))
    if not needed <= set(data):
        raise ValueError(tr("está dañado: el elemento {} no se entiende", number))
    return cls(**{name: tuple(value) if isinstance(value, list) else value for name, value in data.items()})


def parse_circuit(text: str) -> Circuit:
    """El circuito de un texto .sxc. Lanza un ValueError que dice por qué no se puede abrir."""
    data = parse_drawing(text, "sextant_circuit", FORMAT, DAMAGED)
    styles = {name: data.get(name, options[0]) for name, options in STYLES.items()}
    frequency = data.get("frequency", "")
    if not isinstance(frequency, str) or any(styles[name] not in options for name, options in STYLES.items()):
        raise ValueError(DAMAGED)
    return Circuit([_element(element, number) for number, element in enumerate(data["elements"], 1)],
                   frequency=frequency, **styles)


def read_circuit(path: str | Path) -> Circuit:
    """Abre un archivo .sxc. Lanza OSError si no se puede leer y ValueError si no vale."""
    return parse_circuit(read_drawing(path, DAMAGED))
