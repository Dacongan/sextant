"""Cómo se muestra un estado de gas ideal de ideal_gas.py."""

from types import SimpleNamespace

from sextant.format import cell, columns, unit_of
from sextant.i18n import tr

ROWS = [
    ("T", "T"), ("P", "P"), ("h", "h"), ("s", "s"), ("v", "v"), ("u", "u"),
    ("cp", "cp"), ("cv", "cv"), ("gamma", "γ"), ("R", "R"), ("rho", "ρ"), ("c", "c"),
]
NOTE = tr("h, u y s dependen de la referencia: compara diferencias, no valores sueltos")


def format_result(value) -> str | None:
    """Texto de un estado de gas ideal; None si el valor no es de ideal_gas.py."""
    if not (isinstance(value, SimpleNamespace) and hasattr(value, "ideal")):
        return None
    title = tr("{} · gas ideal · referencia {}", value.fluid, value.reference)
    rows = [(label, cell(getattr(value, attr)), unit_of(getattr(value, attr)))
            for attr, label in ROWS]
    return "\n".join([title, columns(rows), NOTE])
