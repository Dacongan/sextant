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
archivo esté bien escrito.
"""

import json
import math
from pathlib import Path

from sextant import __version__
from sextant.circuits import KINDS, STYLES, Branch, Circuit, Device
from sextant.i18n import tr

FORMAT = 1
LIMIT = 10_000                       # cm: una coordenada mayor es de un archivo dañado
SAMPLES = {Branch: Branch("wire", (0, 0), (0, 0)), Device: Device("node", (0, 0))}   # valores por defecto


def circuit_path(path: str | Path) -> Path:
    """El archivo en el que se guarda un circuito: añade la extensión .sxc si falta."""
    path = Path(path).expanduser()
    return path if path.suffix == ".sxc" else path.with_name(path.name + ".sxc")


# --- Escribir ---

def _written(value):
    """Un punto o un número como van en el archivo: (3.0, 1.5) → [3, 1.5]"""
    if isinstance(value, tuple):
        return [_written(number) for number in value]
    return int(value) if isinstance(value, float) and value.is_integer() else value


def _line(element: Branch | Device) -> str:
    sample = SAMPLES[type(element)]._asdict()
    always = ("kind", "start", "end", "at")
    return json.dumps({name: _written(value) for name, value in element._asdict().items()
                       if name in always or value != sample[name]}, ensure_ascii=False)


def circuit_text(circuit: Circuit) -> str:
    """El contenido del archivo .sxc de un circuito."""
    heading = {"sextant_circuit": FORMAT, "made_with": __version__,
               "resistors": circuit.resistors, "inductors": circuit.inductors}
    if circuit.frequency:
        heading["frequency"] = circuit.frequency
    lines = "".join(f"{json.dumps(name)}: {json.dumps(value)},\n" for name, value in heading.items())
    elements = ",\n".join(map(_line, circuit.elements))
    return f'{{\n{lines}"elements": [\n{elements}\n]\n}}\n'


def write_circuit(path: str | Path, circuit: Circuit) -> Path:
    """Guarda un circuito y devuelve su archivo, con la extensión .sxc."""
    path = circuit_path(path)
    # newline="\n": el mismo archivo en Windows, macOS y Linux.
    path.write_text(circuit_text(circuit), encoding="utf-8", newline="\n")
    return path


# --- Leer ---

def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value) and abs(value) <= LIMIT


def _is_point(value) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(map(_is_number, value))


def _valid(name: str, value) -> bool:
    """True si el valor de un campo es del tipo que toca."""
    if name in ("start", "end", "at"):
        return _is_point(value) or name != "at" and isinstance(value, str)
    if name in ("angle", "position"):
        return _is_number(value) and (name == "angle" or 0 <= value <= 100)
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
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(tr("está dañado o no es un circuito de Sextant (línea {})", error.lineno)) from None
    except (RecursionError, ValueError):     # listas dentro de listas sin fin, números enormes
        raise ValueError(tr("está dañado o no es un circuito de Sextant")) from None
    version = data.get("sextant_circuit") if isinstance(data, dict) else None
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError(tr("está dañado o no es un circuito de Sextant"))
    if version > FORMAT:
        raise ValueError(tr("es del formato {}, de un Sextant más nuevo; este ({}) solo abre hasta el {}. "
                            "Actualiza Sextant", version, __version__, FORMAT))
    elements = data.get("elements")
    styles = {name: data.get(name, options[0]) for name, options in STYLES.items()}
    frequency = data.get("frequency", "")
    if not isinstance(elements, list) or not isinstance(frequency, str) \
            or any(styles[name] not in options for name, options in STYLES.items()):
        raise ValueError(tr("está dañado o no es un circuito de Sextant"))
    return Circuit([_element(element, number) for number, element in enumerate(elements, 1)], frequency=frequency, **styles)


def read_circuit(path: str | Path) -> Circuit:
    """Abre un archivo .sxc. Lanza OSError si no se puede leer y ValueError si no vale."""
    try:
        # utf-8-sig: el Bloc de notas de Windows añade una marca BOM al principio.
        text = Path(path).expanduser().read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(tr("está dañado o no es un circuito de Sextant")) from None
    return parse_circuit(text)
