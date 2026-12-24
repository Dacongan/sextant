"""Cómo se muestran los resultados de thermo.py: estados, saturaciones y tablas tipo Çengel.

format_result() la llama sextant.format; las filas y títulos los usan también la
CLI (tablas Rich) y la pantalla de Termodinámica.
"""

from types import SimpleNamespace

from sextant.format import cell, columns, number, quantity_text, unit_label, unit_of
from sextant.i18n import tr

# Filas de la tabla de un estado: (atributo, etiqueta).
STATE_ROWS = [
    ("T", "T"), ("P", "P"), ("h", "h"), ("s", "s"), ("v", "v"), ("u", "u"),
    ("x", "x"), ("cp", "cp"), ("cv", "cv"), ("gamma", "γ"), ("rho", "ρ"),
    ("c", "c"), ("mu", "μ"), ("k", "k"), ("Pr", "Pr"),
]
# Filas de la tabla de saturación; h, s, v y u tienen además la columna fg.
SATURATION_ROWS = [
    ("T", "T"), ("P", "P"), ("h", "h"), ("s", "s"), ("v", "v"), ("u", "u"),
    ("rho", "ρ"), ("cp", "cp"), ("mu", "μ"), ("k", "k"), ("Pr", "Pr"),
]


def state_rows(st: SimpleNamespace) -> list[tuple[str, str, str, str]]:
    """Filas (atributo, etiqueta, valor, unidad) de un estado termodinámico."""
    return [(attr, label, cell(getattr(st, attr)), unit_of(getattr(st, attr)))
            for attr, label in STATE_ROWS]


def saturation_rows(sat: SimpleNamespace) -> list[tuple[str, str, str, str, str, str]]:
    """Filas (atributo, etiqueta, f, g, fg, unidad) de una saturación."""
    rows = []
    for attr, label in SATURATION_ROWS:
        f, g = getattr(sat.liquid, attr), getattr(sat.vapor, attr)
        fg = getattr(sat, attr + "fg", None)
        unit = unit_of(f) or unit_of(g)
        rows.append((attr, label, cell(f), cell(g), "" if fg is None else cell(fg), unit))
    return rows


def thermo_title(result: SimpleNamespace) -> str:
    """Encabezado: fluido · fase · referencia (y el aviso de mezcla si lo hay)."""
    phase = result.phase if hasattr(result, "phase") else tr("saturación")
    title = tr("{} · {} · referencia {}", result.fluid, phase, result.reference)
    return title + (f" · {result.warning}" if result.warning else "")


def saturation_notes(sat: SimpleNamespace) -> list[str]:
    """Datos sueltos de una saturación: deslizamiento y tensión superficial."""
    notes = []
    if sat.glide is not None:
        notes.append(tr("deslizamiento = {}", quantity_text(sat.glide)))
    if sat.sigma is not None:
        notes.append(f"σ = {quantity_text(sat.sigma)}")
    return notes


def is_table(value) -> bool:
    """True si es una tabla tipo Çengel de thermo.table()."""
    return isinstance(value, SimpleNamespace) and hasattr(value, "columns")


def table_title(tab: SimpleNamespace) -> str:
    """Encabezado: fluido · tipo de tabla (y presión) · referencia (y aviso de mezcla)."""
    if tab.pressure is None:
        title = tr("{} · {} · referencia {}", tab.fluid, tab.title, tab.reference)
    else:
        title = tr("{} · {} a {} · referencia {}", tab.fluid, tab.title,
                   quantity_text(tab.pressure), tab.reference)
    return title + (f" · {tab.warning}" if tab.warning else "")


def table_cells(tab: SimpleNamespace) -> tuple[list[str], list[str], list[list[str]]]:
    """Nombres de columna, unidades y filas de texto. La fila de saturación lleva «sat»."""
    data = [getattr(tab, name) for name in tab.columns]
    units = [unit_label(column.units) for column in data]
    rows = []
    for i in range(len(data[0].magnitude)):
        row = [cell(float(column.magnitude[i])) for column in data]
        if i == tab.saturation_row:
            row[0] = "sat " + row[0]
        rows.append(row)
    return list(tab.columns), units, rows


def table_notes(tab: SimpleNamespace) -> list[str]:
    """Filas que no se pudieron calcular (por encima del punto crítico, por ejemplo)."""
    if not tab.skipped:
        return []
    return [tr("Sin datos en: {}", ", ".join(number(v) for v in tab.skipped))]


def is_thermo(value) -> bool:
    """True si es un estado o una saturación de thermo.py."""
    return isinstance(value, SimpleNamespace) and (hasattr(value, "phase") or hasattr(value, "liquid"))


def format_result(value) -> str | None:
    """Texto de una tabla, un estado o una saturación; None si el valor no es de thermo.py."""
    if is_table(value):
        names, units, rows = table_cells(value)
        return "\n".join([table_title(value), columns([names, units, *rows], right=True),
                          *table_notes(value)])
    if not is_thermo(value):
        return None
    if hasattr(value, "phase"):
        rows = [row[1:] for row in state_rows(value)]
        return thermo_title(value) + "\n" + columns(rows)
    rows = [("", tr("líquido (f)"), tr("vapor (g)"), "fg", "")]
    rows += [row[1:] for row in saturation_rows(value)]
    return "\n".join([thermo_title(value), columns(rows), *saturation_notes(value)])
