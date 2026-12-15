"""Cómo se muestra cada tipo de resultado (texto plano, sin colores)."""

import cmath
import math
from types import SimpleNamespace

# Por debajo de esta fracción del módulo, una parte real o imaginaria se toma como 0
# (así exp(j*pi) se ve como -1 y no como -1 + 1.2246e-16j).
TINY = 1e-12


# Por debajo de esto, un valor de una tabla termodinámica es ruido de redondeo (h = -2.8e-14).
NOISE = 1e-10


def _number(value: float) -> str:
    """Número real con 5 cifras significativas."""
    if math.isfinite(value) and value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.5g}"


def _complex(z: complex) -> str:
    """Complejo en binómica y polar: 10 + 5j  =  11.180 ∠ 26.57°"""
    size = abs(z)
    re = 0.0 if abs(z.real) <= TINY * size else z.real
    im = 0.0 if abs(z.imag) <= TINY * size else z.imag
    if im == 0:
        return _number(re)

    if re == 0:
        binomial = f"{_number(im)}j"
    else:
        sign = "-" if im < 0 else "+"
        binomial = f"{_number(re)} {sign} {_number(abs(im))}j"
    angle = math.degrees(cmath.phase(complex(re, im)))
    return f"{binomial}  =  {size:#.5g} ∠ {angle:.2f}°"


def is_sympy(value) -> bool:
    """True si el valor (o algún elemento de una lista/tupla/dict) es de SymPy."""
    if isinstance(value, dict):
        return any(is_sympy(k) or is_sympy(v) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return any(is_sympy(v) for v in value)
    return type(value).__module__.startswith("sympy")


def _approx(value) -> str | None:
    """Aproximación decimal de un resultado de SymPy, o None si no aporta nada."""
    import sympy as sp

    if isinstance(value, (list, tuple)):
        parts = [_approx(v) for v in value]
        if all(p is None for p in parts):
            return None
        shown = [p if p is not None else str(v) for p, v in zip(parts, value)]
        return "[" + ", ".join(shown) + "]"
    if not isinstance(value, sp.Basic) or not value.is_number:
        return None
    if isinstance(value, (sp.Integer, sp.Float)):
        return None
    return _complex(complex(value))


def _round_floats(value):
    """Los decimales de SymPy (también dentro de expresiones y listas) con 5 cifras."""
    import sympy as sp

    if isinstance(value, (list, tuple)):
        return type(value)(_round_floats(v) for v in value)
    if isinstance(value, (sp.Basic, sp.MatrixBase)):
        return value.xreplace({f: sp.Float(f, 5) for f in value.atoms(sp.Float)})
    return value


def _sympy(value) -> str:
    """Forma exacta (pretty print) y, si es un número, su valor decimal."""
    import sympy as sp

    if isinstance(value, sp.Float):
        return _number(float(value))
    exact = sp.pretty(_round_floats(value), use_unicode=True)
    approx = _approx(value)
    if approx is None:
        return exact
    return f"{exact}\n≈ {approx}"


# Unidades de Pint → como se escriben en clase. Las demás, con la abreviatura de Pint.
UNIT_LABELS = {
    "degree_Celsius": "°C",
    "kilojoule / kilogram": "kJ/kg",
    "kilojoule / kelvin / kilogram": "kJ/kg·K",
    "meter ** 3 / kilogram": "m³/kg",
    "kilogram / meter ** 3": "kg/m³",
    "meter / second": "m/s",
    "pascal * second": "Pa·s",
    "watt / kelvin / meter": "W/m·K",
    "newton / meter": "N/m",
}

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
EMPTY = "—"


def is_quantity(value) -> bool:
    """True si el valor es una cantidad de Pint."""
    return hasattr(value, "magnitude") and hasattr(value, "units")


def unit_label(units) -> str:
    """Unidad de Pint en notación de clase: kJ/kg·K, m³/kg, °C..."""
    return UNIT_LABELS.get(str(units), f"{units:~P}")


def _value(value) -> str:
    """Número de una tabla (sin unidad): 5 cifras significativas o — si falta."""
    if value is None:
        return EMPTY
    number = float(value.magnitude if is_quantity(value) else value)
    return _number(0.0 if abs(number) < NOISE else number)


def _unit(value) -> str:
    return unit_label(value.units) if is_quantity(value) else ""


def state_rows(st: SimpleNamespace) -> list[tuple[str, str, str, str]]:
    """Filas (atributo, etiqueta, valor, unidad) de un estado termodinámico."""
    return [(attr, label, _value(getattr(st, attr)), _unit(getattr(st, attr)))
            for attr, label in STATE_ROWS]


def saturation_rows(sat: SimpleNamespace) -> list[tuple[str, str, str, str, str, str]]:
    """Filas (atributo, etiqueta, f, g, fg, unidad) de una saturación."""
    rows = []
    for attr, label in SATURATION_ROWS:
        f, g = getattr(sat.liquid, attr), getattr(sat.vapor, attr)
        fg = getattr(sat, attr + "fg", None)
        unit = _unit(f) or _unit(g)
        rows.append((attr, label, _value(f), _value(g), "" if fg is None else _value(fg), unit))
    return rows


def thermo_title(result: SimpleNamespace) -> str:
    """Encabezado: fluido · fase · referencia (y el aviso de mezcla si lo hay)."""
    phase = result.phase if hasattr(result, "phase") else "saturación"
    title = f"{result.fluid} · {phase} · referencia {result.reference}"
    return title + (f" · {result.warning}" if result.warning else "")


def saturation_notes(sat: SimpleNamespace) -> list[str]:
    """Datos sueltos de una saturación: deslizamiento y tensión superficial."""
    notes = []
    if sat.glide is not None:
        notes.append(f"deslizamiento = {_quantity(sat.glide)}")
    if sat.sigma is not None:
        notes.append(f"σ = {_quantity(sat.sigma)}")
    return notes


def _quantity(q) -> str:
    return f"{_number(float(q.magnitude))} {unit_label(q.units)}"


def _columns(rows: list, right: bool = False) -> str:
    """Tabla de texto con columnas alineadas (a la derecha si son números)."""
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    align = str.rjust if right else str.ljust
    return "\n".join("  ".join(align(cell, w) for cell, w in zip(row, widths)).rstrip()
                     for row in rows)


def is_table(value) -> bool:
    """True si es una tabla tipo Çengel de thermo.table()."""
    return isinstance(value, SimpleNamespace) and hasattr(value, "columns")


def table_title(tab: SimpleNamespace) -> str:
    """Encabezado: fluido · tipo de tabla (y presión) · referencia (y aviso de mezcla)."""
    title = f"{tab.fluid} · {tab.title}"
    if tab.pressure is not None:
        title += f" a {_quantity(tab.pressure)}"
    title += f" · referencia {tab.reference}"
    return title + (f" · {tab.warning}" if tab.warning else "")


def table_cells(tab: SimpleNamespace) -> tuple[list[str], list[str], list[list[str]]]:
    """Nombres de columna, unidades y filas de texto. La fila de saturación lleva «sat»."""
    columns = [getattr(tab, name) for name in tab.columns]
    units = [unit_label(column.units) for column in columns]
    rows = []
    for i in range(len(columns[0].magnitude)):
        row = [_value(float(column.magnitude[i])) for column in columns]
        if i == tab.saturation_row:
            row[0] = "sat " + row[0]
        rows.append(row)
    return list(tab.columns), units, rows


def table_notes(tab: SimpleNamespace) -> list[str]:
    """Filas que no se pudieron calcular (por encima del punto crítico, por ejemplo)."""
    if not tab.skipped:
        return []
    return ["Sin datos en: " + ", ".join(_number(v) for v in tab.skipped)]


def _table(tab: SimpleNamespace) -> str:
    names, units, rows = table_cells(tab)
    return "\n".join([table_title(tab), _columns([names, units, *rows], right=True),
                      *table_notes(tab)])


def _thermo(result: SimpleNamespace) -> str:
    if hasattr(result, "phase"):
        rows = [row[1:] for row in state_rows(result)]
        return thermo_title(result) + "\n" + _columns(rows)
    rows = [("", "líquido (f)", "vapor (g)", "fg", "")]
    rows += [row[1:] for row in saturation_rows(result)]
    lines = [thermo_title(result), _columns(rows), *saturation_notes(result)]
    return "\n".join(lines)


def is_thermo(value) -> bool:
    """True si es un estado o una saturación de thermo.py."""
    return isinstance(value, SimpleNamespace) and (hasattr(value, "phase") or hasattr(value, "liquid"))


def format_result(value) -> str:
    """Convierte cualquier resultado en el texto que ve el usuario."""
    if value is None:
        return ""
    if type(value).__module__ == "numpy" and hasattr(value, "tolist"):
        value = value.tolist()
    if is_quantity(value):
        return _quantity(value)
    if is_table(value):
        return _table(value)
    if is_thermo(value):
        return _thermo(value)
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _number(value)
    if isinstance(value, complex):
        return _complex(value)
    if is_sympy(value):
        return _sympy(value)
    if isinstance(value, list):
        return "[" + ", ".join(format_result(v) for v in value) + "]"
    if isinstance(value, tuple):
        return "(" + ", ".join(format_result(v) for v in value) + ")"
    if isinstance(value, dict):
        items = [f"{k}: {format_result(v)}" for k, v in value.items()]
        return "{" + ", ".join(items) + "}"
    return str(value)
