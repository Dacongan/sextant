"""Lo que comparten los editores de dibujo, sin nada de pantalla: la cuadrícula y los archivos.

Un archivo es un JSON con unos datos al principio y un elemento por línea. Uno de esos datos es la
versión de su formato. Qué elementos hay y qué campos tienen lo sabe cada editor: en los circuitos,
circuit_file.py. La pantalla común está en tui/editor_view.py.
"""

import json
import math
from pathlib import Path
from typing import NamedTuple

from sextant import __version__
from sextant.i18n import tr

Point = tuple[float, float]
GRID = 0.5                           # cm entre dos puntos de la cuadrícula
LIMIT = 10_000                       # cm: una coordenada mayor es de un archivo dañado


def snap(point: Point) -> Point:
    """El punto de la cuadrícula más cercano: (1.2, 0.4) → (1.0, 0.5)"""
    return tuple(round(value / GRID) * GRID for value in point)


def turn(point: Point, angle: float) -> Point:
    """Gira un punto alrededor del origen, en grados: turn((1, 0), 90) → (0, 1)"""
    x, y = point
    cos, sin = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return x * cos - y * sin, x * sin + y * cos


# --- Escribir ---

def with_extension(path: str | Path, extension: str) -> Path:
    """El archivo de un dibujo: añade la extensión, ".sxc", si falta."""
    path = Path(path).expanduser()
    return path if path.suffix == extension else path.with_name(path.name + extension)


def _written(value):
    """Un punto o un número como van en el archivo: (3.0, 1.5) → [3, 1.5]"""
    if isinstance(value, tuple):
        return [_written(number) for number in value]
    return int(value) if isinstance(value, float) and value.is_integer() else value


def element_line(element: NamedTuple, sample: NamedTuple, always: tuple[str, ...]) -> str:
    """El renglón de un elemento: los campos `always` y los que no valen lo mismo que en `sample`."""
    usual = sample._asdict()
    return json.dumps({name: _written(value) for name, value in element._asdict().items()
                       if name in always or value != usual[name]}, ensure_ascii=False)


def drawing_text(heading: dict, lines: list[str]) -> str:
    """El contenido de un archivo: los datos del principio y el renglón de cada elemento."""
    top = "".join(f"{json.dumps(name)}: {json.dumps(value)},\n" for name, value in heading.items())
    elements = ",\n".join(lines)
    return f'{{\n{top}"elements": [\n{elements}\n]\n}}\n'


def write_drawing(path: Path, text: str) -> None:
    # newline="\n": el mismo archivo en Windows, macOS y Linux.
    path.write_text(text, encoding="utf-8", newline="\n")


# --- Leer ---

def is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) \
        and math.isfinite(value) and abs(value) <= LIMIT


def is_point(value) -> bool:
    return isinstance(value, list) and len(value) == 2 and all(map(is_number, value))


def read_drawing(path: str | Path, damaged: str) -> str:
    """El texto de un archivo. Lanza OSError si no se puede leer y ValueError(damaged) si no es texto."""
    try:
        # utf-8-sig: el Bloc de notas de Windows añade una marca BOM al principio.
        return Path(path).expanduser().read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(damaged) from None


def parse_drawing(text: str, version_name: str, newest: int, damaged: str) -> dict:
    """Los datos de un archivo, con "elements" siempre como lista, aunque sin revisar lo que hay dentro.

    Lanza un ValueError que dice por qué no se puede abrir: `damaged`, si no es un archivo de ese
    editor, o que es de un formato más nuevo que `newest`. `version_name` es el dato con la versión.
    """
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(tr("{} (línea {})", damaged, error.lineno)) from None
    except (RecursionError, ValueError):     # listas dentro de listas sin fin, números enormes
        raise ValueError(damaged) from None
    version = data.get(version_name) if isinstance(data, dict) else None
    if not isinstance(version, int) or isinstance(version, bool) or version < 1:
        raise ValueError(damaged)
    if version > newest:
        raise ValueError(tr("es del formato {}, de un Sextant más nuevo; este ({}) solo abre hasta el {}. "
                            "Actualiza Sextant", version, __version__, newest))
    if not isinstance(data.get("elements"), list):
        raise ValueError(damaged)
    return data
