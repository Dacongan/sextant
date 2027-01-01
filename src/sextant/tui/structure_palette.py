"""La paleta del editor de estructuras: qué elementos tiene y en qué grupos. Lo demás está en editor_palette.py."""

from sextant.i18n import tr
from sextant.structures import KINDS
from sextant.tui.editor_palette import EditorPalette, has_words

# {grupo: {elemento de KINDS: (símbolo, nombre, tecla)}}
GROUPS = {
    tr("Barras"): {
        "bar": ("══════", tr("Barra"), "v"),
        "tie": ("──────", tr("Tirante"), "t"),
        "circular arch": ("╭────╮", tr("Arco circular"), "c"),
        "parabolic arch": ("╱‾‾‾‾╲", tr("Arco parabólico"), "C"),
    },
    tr("Nudos y apoyos"): {
        "node": ("  A   ", tr("Letra de un nudo"), "n"),
        "hinge": ("══○══ ", tr("Rótula"), "r"),
        "pinned support": ("  △   ", tr("Apoyo fijo"), "1"),
        "roller support": ("  △‗  ", tr("Apoyo móvil"), "2"),
        "fixed support": ("╱┃═══ ", tr("Empotramiento"), "3"),
    },
    tr("Cargas"): {
        "distributed load": ("↓↓↓↓↓↓", tr("Carga repartida"), "q"),
        "force": ("  ↓   ", tr("Fuerza"), "P"),
        "weight": ("  ↓ G ", tr("Peso"), "W"),
        "moment": ("  ↺   ", tr("Momento"), "M"),
    },
    tr("Anotaciones"): {
        "dimension": ("├─L──┤", tr("Cota"), "l"),
        "angle": ("  ∠   ", tr("Ángulo"), ""),
        "guide": ("╌╌╌╌╌╌", tr("Línea de guía"), ""),
    },
}


def matches(text: str, kind: str, label: str) -> bool:
    """True si todas las palabras buscadas están en alguno de los nombres del elemento."""
    return has_words(text, f"{label} {KINDS[kind].label} {kind}")


class StructurePalette(EditorPalette):
    def __init__(self) -> None:
        super().__init__(GROUPS, matches)
