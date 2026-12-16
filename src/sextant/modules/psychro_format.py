"""Cómo se muestran los resultados de psychro.py: aire húmedo, procesos, mezclas e impulsión.

format_result() la llama sextant.format; air_rows() la usa también la pestaña Psicro.
"""

from types import SimpleNamespace

from sextant.format import cell, columns, number, quantity_text, unit_of

# Filas del estado del aire húmedo: (atributo, etiqueta, unidad si no es la de Pint).
# «a.s.» = por kg de aire seco.
PSYCHRO_ROWS = [
    ("T", "T", None), ("Twb", "T húmeda", None), ("Tdp", "T rocío", None),
    ("HR", "HR", "%"), ("W", "W", "kg/kg a.s."), ("Ws", "Ws", "kg/kg a.s."),
    ("sat_degree", "μ (grado sat.)", ""), ("pv", "pv", None),
    ("h", "h", "kJ/kg a.s."), ("v", "v", "m³/kg a.s."), ("rho", "ρ", None),
    ("cp", "cp", "kJ/kg a.s.·K"), ("mu", "viscosidad", None), ("k", "k", None),
    ("P", "P", None),
]
# Filas cortas para comparar entrada y salida de un proceso.
PROCESS_ROWS = [("T", "T", None), ("HR", "HR", "%"), ("W", "W", "kg/kg a.s."),
                ("h", "h", "kJ/kg a.s."), ("Twb", "T húmeda", None)]


def is_air(value) -> bool:
    """True si es un estado de aire húmedo de psychro.air()."""
    return isinstance(value, SimpleNamespace) and hasattr(value, "Twb")


def air_rows(state: SimpleNamespace, rows=PSYCHRO_ROWS) -> list[tuple[str, str, str, str]]:
    """Filas (atributo, etiqueta, valor, unidad) de un estado de aire húmedo."""
    result = []
    for attr, label, unit in rows:
        value = getattr(state, attr)
        result.append((attr, label, cell(value), unit_of(value) if unit is None else unit))
    return result


def process_notes(result: SimpleNamespace) -> list[str]:
    """Líneas de balance de un proceso, una mezcla o una impulsión."""
    notes = []
    if hasattr(result, "Qs"):
        water = result.water.to("kg/h").magnitude
        kind = "añadida" if water > 0 else "condensada" if water < 0 else "sin cambio"
        notes += [
            f"ṁ aire seco = {quantity_text(result.m_da)}   V entrada = {quantity_text(result.V_in)}",
            f"Q sensible = {quantity_text(result.Qs)}   Q latente = {quantity_text(result.Ql)}"
            f"   Q total = {quantity_text(result.Q)}",
            f"agua = {quantity_text(result.water)} ({kind})"
            + (f"   SHF = {number(result.SHF)}" if result.SHF is not None else ""),
        ]
    elif hasattr(result, "fraction_a"):
        notes.append(f"ṁ aire seco = {quantity_text(result.m_da)}"
                     f"   V salida = {quantity_text(result.V_out)}"
                     f"   fracción de la primera corriente = {number(result.fraction_a)}")
    elif hasattr(result, "supply"):
        notes.append(f"SHF = {number(result.SHF)}   ṁ aire seco = {quantity_text(result.m_da)}"
                     f"   V impulsión = {quantity_text(result.V_supply)}")
    return notes


def is_psychro(value) -> bool:
    """True si es un estado o un resultado de psychro.py (proceso, mezcla, impulsión)."""
    return is_air(value) or (isinstance(value, SimpleNamespace) and (
        hasattr(value, "inlet") or hasattr(value, "fraction_a") or hasattr(value, "supply")))


def format_result(value) -> str | None:
    """Texto de un estado de aire o de un proceso; None si el valor no es de psychro.py."""
    if not is_psychro(value):
        return None
    if is_air(value):
        rows = [row[1:] for row in air_rows(value)]
        return "Aire húmedo\n" + columns(rows)
    if hasattr(value, "inlet"):
        inlet = air_rows(value.inlet, PROCESS_ROWS)
        outlet = air_rows(value.outlet, PROCESS_ROWS)
        rows = [("", "entrada", "salida", "")]
        rows += [(a[1], a[2], b[2], a[3]) for a, b in zip(inlet, outlet)]
        return "\n".join(["Proceso", columns(rows), *process_notes(value)])
    state, title = (value.supply, "Impulsión") if hasattr(value, "supply") else (value.outlet, "Mezcla")
    rows = [row[1:] for row in air_rows(state, PROCESS_ROWS)]
    return "\n".join([title, columns(rows), *process_notes(value)])
