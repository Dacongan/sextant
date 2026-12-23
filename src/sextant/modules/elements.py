"""Tabla periódica: las propiedades de cada elemento y su sitio en la tabla.

Los datos están en data/elements.csv, que se prepara con tools/elementos.py. Un dato que
la fuente no da, o que otra base no confirma, queda vacío (None).
"""

import csv
import unicodedata
from functools import cache
from pathlib import Path
from types import SimpleNamespace

from sextant.modules.units import Q_

CATEGORY = "Química"
CATEGORY_ORDER = 87

DATA = Path(__file__).parent.parent / "data" / "elements.csv"
# Propiedad → unidad de Pint en la que está guardada.
UNITS = {"mass": "g/mol", "radius": "pm", "IE": "eV", "EA": "eV", "Tm": "K", "Tb": "K",
         "rho": "kg/m^3"}
SOURCES = [
    ("Masa atómica", "IUPAC/CIAAW, Abridged Standard Atomic Weights. "
                     "https://www.ciaaw.org/abridged-atomic-weights.htm"),
    ("Ionización", "NIST Atomic Spectra Database, Ionization Energies. "
                   "https://physics.nist.gov/asd"),
    ("Lo demás", "PubChem (NIH), Periodic Table of Elements. "
                 "https://pubchem.ncbi.nlm.nih.gov/periodic-table/"),
]


@cache
def all_elements() -> list[SimpleNamespace]:
    """Los 118 elementos, por orden, con sus propiedades en unidades."""
    with open(DATA, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    found = []
    for row in rows:
        values = dict(row)
        for name in ("Z", "period", "group", "mass_number"):
            values[name] = int(row[name]) if row[name] else None
        for name, unit in UNITS.items():
            values[name] = Q_(float(row[name]), unit) if row[name] else None
        values["EN"] = float(row["EN"]) if row["EN"] else None
        found.append(SimpleNamespace(**values))
    return found


def _plain(text: str) -> str:
    """«Níquel» → «niquel»: sin tildes ni mayúsculas."""
    text = unicodedata.normalize("NFD", text.strip().lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def element(name: str) -> SimpleNamespace:
    """Propiedades de un elemento por su símbolo, nombre o número atómico (Fe, hierro, 26)"""
    wanted = _plain(str(name))
    for e in all_elements():
        if wanted in (str(e.Z), e.symbol.lower(), _plain(e.name)):
            return e
    raise ValueError(f"No hay ningún elemento «{name}». Ejemplos: Fe, hierro, 26")


def _position(e: SimpleNamespace, wide: bool) -> tuple[int, int]:
    """(fila, columna) del elemento, desde 0.

    Tabla normal: 18 columnas, con lantánidos y actínidos debajo (filas 7 y 8).
    Ampliada: 32 columnas, con el bloque f entre los grupos 2 y 3.
    """
    first = {6: 57, 7: 89}.get(e.period)    # La y Ac
    if wide:
        if e.group is None:
            return e.period - 1, 2 + e.Z - first
        return e.period - 1, e.group - 1 if e.group <= 2 else e.group + 13
    if first and first <= e.Z <= first + 14:
        return e.period + 1, 2 + e.Z - first
    return e.period - 1, e.group - 1


def positions(wide: bool = False) -> dict:
    """{(fila, columna): elemento} de la tabla normal o de la ampliada"""
    return {_position(e, wide): e for e in all_elements()}
