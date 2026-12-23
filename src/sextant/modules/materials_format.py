"""Cómo se muestran los resultados de materials.py. La primera línea es el resumen que
sale en la columna de la Hoja; al pie va siempre la referencia de los datos.
"""

from types import SimpleNamespace

from sextant.format import EMPTY, cell, columns, number, quantity_text
from sextant.modules.materials import UNITS, is_composite

LABELS = [
    ("E", "Módulo elástico E"), ("G", "Módulo de cortante G"), ("nu", "Coef. de Poisson ν"),
    ("rho", "Densidad ρ"), ("Sy", "Límite elástico Sy"), ("Su", "Rotura Su"),
    ("Sc", "Límite el. a compresión Sc"), ("Ss", "Rotura a cortante Ss"),
    ("Scu", "Rotura a compresión Scu"), ("ILSS", "Cortante interlaminar ILSS"),
    ("el", "Alargamiento el"),
]
ONLY_METALS, ONLY_COMPOSITES = ("Sy", "Sc"), ("Scu", "ILSS")
DIRECTIONS = {"1": "1: la de la fibra (en un tejido, la urdimbre)",
              "2": "2: transversal a la fibra (en un tejido, la trama)"}
HEAD_UNITS = {"temp": "T [°C]", "E": "E [GPa]", "G": "G [GPa]", "nu": "ν", "rho": "ρ [kg/m³]"}
BASES = {
    "A": "A: lo supera el 99 % de la población, con un 95 % de confianza",
    "B": "B: lo supera el 90 % de la población, con un 95 % de confianza",
    "S": "S: mínimo de la especificación",
    "media": "media de los ensayos, no un mínimo de diseño",
}
MINIMUM = "Son mínimos de diseño, no valores típicos."
OLD = "El MIL-HDBK-5J ya no está en vigor (lo sustituye el MMPDS): no vale para certificar."
MIXED = "⚠ El ranking mezcla mínimos de diseño con otros tipos de valor: no son comparables."
VARIANTS = "Es la variante de menor Sy de las {} que hay; acota con form, t, basis o direction."
COMPOSITE = ("Los compuestos son ensayos de una lámina, en la dirección de la fibra, a temperatura "
             "ambiente y sin humedad si no se pide otra cosa. Un laminado real rinde menos.")
OLD_17 = ("El MIL-HDBK-17-2F es de 2002 y muchos ensayos son de pocas probetas (Screening): "
          "no vale para certificar. Le sigue el CMH-17.")
CONDITIONS = "Hay {} ensayos que encajan; acota con direction, temp, wet o basis."
MAX_LISTED = 40


def _title(row) -> str:
    return " · ".join(text for text in (row["alloy"], row["temper"]) if text)


def _thickness(row) -> str:
    low, high = row["t_min"], row["t_max"]
    if low is None and high is None:
        return ""
    if low is None:
        return f"hasta {number(high)} mm"
    if high is None:
        return f"desde {number(low)} mm"
    return f"{number(low)} mm" if low == high else f"{number(low)}–{number(high)} mm"


def _warnings(rows) -> list[str]:
    out = [MINIMUM] if any(row.get("kind") == "mínimo" for row in rows) else []
    out += [COMPOSITE] if any(is_composite(row) for row in rows) else []
    return out + [text for source, text in (("mil_hdbk_5j", OLD), ("mil_hdbk_17_2f", OLD_17))
                  if any(row["source_id"] == source for row in rows)]


def _material(m: SimpleNamespace) -> str:
    row, composite = m.row, is_composite(m.row)
    short = [f"{name} = {quantity_text(getattr(m, name))}" for name in ("E", "rho", "Sy", "Su")
             if getattr(m, name) is not None]
    hidden = ONLY_METALS if composite else ONLY_COMPOSITES
    lines = [f"{_title(row)}: {', '.join(short)}"]
    about = [("Familia", m.family), ("Fibra y matriz" if composite else "Forma", m.form),
             ("Espesor", _thickness(row)),
             ("Detalle", m.detail), ("Especificación", m.spec),
             ("Dirección", DIRECTIONS.get(m.direction, m.direction)),
             ("Temperatura", f"{number(row['temp'])} °C" if composite else ""),
             ("Humedad", {"sí": "probeta con humedad", "no": "probeta sin acondicionar"}
              .get(m.wet, m.wet)),
             ("Base", BASES.get(m.basis, m.basis))]
    values = [(label, EMPTY if getattr(m, name) is None else quantity_text(getattr(m, name))
               if UNITS[name] else number(getattr(m, name)))
              for name, label in LABELS if name not in hidden]
    lines.append(columns([[a, b] for a, b in about if b] + [["", ""]]
                         + [list(v) for v in values]))
    if m.variants > 1:
        lines.append((CONDITIONS if composite else VARIANTS).format(m.variants))
    if composite and row.get("notes"):
        lines.append(f"Ensayos: {row['notes']}")
    return "\n".join([*lines, *_warnings([row]), f"Fuente: {m.reference}"])


def _ranking(r: SimpleNamespace) -> str:
    first = r.ranking[0]
    lines = [f"{r.index}: 1.º {_title(first[1])} ({number(first[0])})"]
    head = ["", r.index, *[HEAD_UNITS.get(n, f"{n} [{'%' if n == 'el' else UNITS[n]}]")
                           for n in r.names], "Material", "Forma", "Base", "Tabla, pág."]
    rows = [head]
    for i, (value, row) in enumerate(r.ranking, start=1):
        rows.append([str(i), number(value), *[cell(row[n]) for n in r.names], _title(row),
                     row["form"], " ".join(t for t in (row["basis"], row["direction"]) if t),
                     f"{row['table']}, {row['page']}" if row.get("table") else EMPTY])
    lines.append(columns(rows))
    lines.append(f"{len(r.ranking)} de {r.total} materiales; de cada uno, su variante más "
                 "desfavorable. E y G en GPa, resistencias en MPa y ρ en kg/m³.")
    if r.mixed:
        lines.append(MIXED)
    return "\n".join([*lines, *_warnings([row for _, row in r.ranking]),
                      *[f"Fuente: {text}" for text in r.references]])


def _range(rows, name: str) -> str:
    values = [row[name] for row in rows if row[name] is not None]
    if not values:
        return EMPTY
    low, high = min(values), max(values)
    return cell(low) if low == high else f"{cell(low)}–{cell(high)}"


def _found(r: SimpleNamespace) -> str:
    lines = [f"{len(r.materials)} materiales"]
    rows = [["Material", "Familia", "E [GPa]", "ρ [kg/m³]", "Sy [MPa]", "Su [MPa]"]]
    for m in r.materials[:MAX_LISTED]:
        rows.append([_title(m.rows[0]), m.family,
                     *[_range(m.rows, name) for name in ("E", "rho", "Sy", "Su")]])
    lines.append(columns(rows))
    if len(r.materials) > MAX_LISTED:
        lines.append(f"… y {len(r.materials) - MAX_LISTED} más: acota con un nombre o un filtro.")
    return "\n".join([*lines, *_warnings([m.rows[0] for m in r.materials]),
                      *[f"Fuente: {text}" for text in r.references]])


def format_result(value) -> str | None:
    """Texto de un resultado de materials.py, o None si no es suyo."""
    if hasattr(value, "ranking"):
        return _ranking(value)
    if hasattr(value, "materials"):
        return _found(value)
    if hasattr(value, "ashby"):
        rows = [["Índice", "Para"], *[list(item) for item in value.ashby]]
        return "\n".join([f"{len(value.ashby)} índices", columns(rows),
                          f"Fuente: {value.reference}"])
    if hasattr(value, "variants") and hasattr(value, "row"):
        return _material(value)
    return None
