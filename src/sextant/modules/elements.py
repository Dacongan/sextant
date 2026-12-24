"""Tabla periódica: las propiedades de cada elemento y su sitio en la tabla.

Los datos están en data/elements.csv, que se prepara con tools/elementos.py. Un dato que
la fuente no da, o que otra base no confirma, queda vacío (None).
"""

import csv
import re
import unicodedata
from functools import cache
from pathlib import Path
from types import SimpleNamespace

from sextant.i18n import both, data_text, tr
from sextant.modules.units import Q_

CATEGORY = tr("Química")
CATEGORY_ORDER = 87

DATA = Path(__file__).parent.parent / "data" / "elements.csv"
# Propiedad → unidad de Pint en la que está guardada.
UNITS = {"mass": "g/mol", "radius": "pm", "IE": "eV", "EA": "eV", "Tm": "K", "Tb": "K",
         "rho": "kg/m^3"}
SOURCES = [
    (tr("Masa atómica"), "IUPAC/CIAAW, Abridged Standard Atomic Weights. "
                     "https://www.ciaaw.org/abridged-atomic-weights.htm"),
    (tr("Ionización"), "NIST Atomic Spectra Database, Ionization Energies. "
                   "https://physics.nist.gov/asd"),
    (tr("Lo demás"), "PubChem (NIH), Periodic Table of Elements. "
                 "https://pubchem.ncbi.nlm.nih.gov/periodic-table/"),
]


@cache
def all_elements() -> list[SimpleNamespace]:
    """Los 118 elementos, por orden, con sus propiedades en unidades."""
    with open(DATA, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    found = []
    for row in rows:
        values = {name: data_text(text) for name, text in row.items()}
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
        if wanted in (str(e.Z), e.symbol.lower(), *map(_plain, both(e.name))):
            return e
    raise ValueError(tr("No hay ningún elemento «{}». Ejemplos: Fe, hierro, 26", name))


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


# --- Orbitales ---
#
# Son orbitales hidrogenoides: la función de onda exacta del átomo de un electrón, con la
# carga efectiva de Slater en lugar de Z. La forma y los nodos son los de verdad; el
# tamaño, en un átomo con varios electrones, es aproximado.

LETTERS = "spdf"
BOHR = 52.917721        # radio de Bohr, en pm
# Nombre de cada orbital real por su m, en el orden en que se dibujan.
ORBITALS = {
    0: [(0, "")],
    1: [(1, "x"), (-1, "y"), (0, "z")],
    2: [(0, "z²"), (1, "xz"), (-1, "yz"), (2, "x²−y²"), (-2, "xy")],
    3: [(0, "z³"), (1, "xz²"), (-1, "yz²"), (2, "z(x²−y²)"), (-2, "xyz"),
        (3, "x(x²−3y²)"), (-3, "y(3x²−y²)")],
}


def subshells(e: SimpleNamespace) -> list[tuple[int, int, int]]:
    """[(n, l, electrones)] de la configuración: [Ar] 4s2 3d6 → 1s² 2s² 2p⁶ …"""
    core = re.match(r"\[(\w+)\]", e.config)
    inner = subshells(element(core[1])) if core else []
    outer = [(int(n), LETTERS.index(l), int(count))
             for n, l, count in re.findall(r"(\d)([spdf])(\d+)", e.config)]
    return inner + sorted(outer, key=lambda s: (s[0] + s[1], s[0]))   # orden de llenado


def effective_charge(e: SimpleNamespace, n: int, l: int) -> float:
    """Carga que ve un electrón de la subcapa, con las reglas de Slater."""
    shield = 0.0
    for n2, l2, count in subshells(e):
        if n2 == n and (l2 == l or max(l, l2) <= 1):        # su mismo grupo (s y p van juntas)
            shield += (0.30 if n == 1 else 0.35) * (count - (l2 == l))
        elif l <= 1:
            shield += count * (0.85 if n2 == n - 1 else 1.0 if n2 < n - 1 else 0.0)
        elif n2 < n or (n2 == n and l2 < l):
            shield += count
    return e.Z - shield


def orbital_cloud(n: int, l: int, m: int, charge: float, count: int = 6000):
    """Puntos (x, y, z) en pm repartidos según |ψ|², y el signo de ψ en cada uno."""
    import numpy as np
    from scipy.special import eval_genlaguerre, lpmv

    random = np.random.default_rng(n * 100 + l * 10 + m)     # siempre el mismo dibujo
    # Distancia al núcleo: probabilidad r²·R(r)², por su función acumulada.
    r = np.linspace(0, (2 * n * n + 12 * n) / charge, 4000)  # en radios de Bohr
    rho = 2 * charge * r / n
    radial = np.exp(-rho / 2) * rho ** l * eval_genlaguerre(n - l - 1, 2 * l + 1, rho)
    total = np.cumsum((r * radial) ** 2)
    distance = np.interp(random.random(count) * total[-1], total, r)

    def angular(cos, phi):      # armónico esférico real, sin normalizar
        turn = np.cos(m * phi) if m >= 0 else np.sin(-m * phi)
        return lpmv(abs(m), l, cos) * turn

    # Dirección: se tiran puntos al azar en la esfera y se aceptan según Y².
    cos, phi = 1 - 2 * random.random(60 * count), 2 * np.pi * random.random(60 * count)
    chance = angular(cos, phi) ** 2
    keep = np.flatnonzero(random.random(len(cos)) * chance.max() < chance)[:count]
    cos, phi, distance = cos[keep], phi[keep], distance[:len(keep)]
    sin = np.sqrt(1 - cos ** 2)
    points = np.stack([sin * np.cos(phi), sin * np.sin(phi), cos], axis=1)
    sign = np.sign(np.interp(distance, r, radial) * angular(cos, phi))
    return points * distance[:, None] * BOHR, sign
