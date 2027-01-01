"""Cómo se muestra cada tipo de resultado (texto plano, sin colores).

Aquí solo va lo genérico: números, complejos, SymPy, listas y cantidades Pint.
Los resultados propios de un módulo (un estado de termo, un proceso de psicro...)
los formatea su archivo modules/<módulo>_format.py, y format_result() se los pasa.
"""

import cmath
import importlib
import math
from decimal import Decimal
import pkgutil
import unicodedata
from functools import cache

from sextant.i18n import tr

# Por debajo de esta fracción del módulo, una parte real o imaginaria se toma como 0
# (así exp(j*pi) se ve como -1 y no como -1 + 1.2246e-16j).
TINY = 1e-12


# Por debajo de esto, un valor de una tabla termodinámica es ruido de redondeo (h = -2.8e-14).
NOISE = 1e-10


def number(value: float) -> str:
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
        return number(re)

    if re == 0:
        binomial = f"{number(im)}j"
    else:
        sign = "-" if im < 0 else "+"
        binomial = f"{number(re)} {sign} {number(abs(im))}j"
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
    if not value.is_finite:  # oo, -oo, zoo y nan no tienen aproximación decimal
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
        return number(float(value))
    exact = sp.pretty(_round_floats(value), use_unicode=True)
    if isinstance(value, sp.MatrixBase):
        # Con fracciones o raíces, debajo la misma matriz en decimales.
        numbers = value.atoms(sp.Number, sp.NumberSymbol)
        inexact = any(not isinstance(n, (sp.Integer, sp.Float)) for n in numbers)
        if not inexact:
            return exact
        return f"{exact}\n≈\n{sp.pretty(_round_floats(value.evalf(5)), use_unicode=True)}"
    approx = _approx(value)
    if approx is None:
        return exact
    return f"{exact}\n≈ {approx}"


# --- Cantidades Pint y tablas de texto (las usan también los *_format.py) ---

# Unidades de Pint → como se escriben en clase. Las demás, con la abreviatura de Pint.
UNIT_LABELS = {
    "megapascal * meter ** 0.5": "MPa·m½",
    "degree_Celsius": "°C",
    "kilojoule / kilogram": "kJ/kg",
    "kilojoule / kelvin / kilogram": "kJ/kg·K",
    "meter ** 3 / kilogram": "m³/kg",
    "kilogram / meter ** 3": "kg/m³",
    "meter / second": "m/s",
    "pascal * second": "Pa·s",
    "watt / kelvin / meter": "W/m·K",
    "newton / meter": "N/m",
    "watt / kelvin / meter ** 2": "W/m²·K",
    "meter * newton": "N·m",
    "kilonewton * meter": "kN·m",
    "barril_petroleo": "bbl",
}
EMPTY = "—"


def is_quantity(value) -> bool:
    """True si el valor es una cantidad de Pint."""
    return hasattr(value, "magnitude") and hasattr(value, "units")


def unit_label(units) -> str:
    """Unidad de Pint en notación de clase: kJ/kg·K, m³/kg, °C..."""
    return UNIT_LABELS.get(str(units), f"{units:~P}")


# Unidades eléctricas a las que se pasa un resultado compuesto (V/Ω → A, 1/(Hz·µF) → Ω).
# La potencia sale en VA: Pint no distingue W, VA y VAr (se elige con [kW] o [kVAr]).
ELECTRIC_UNITS = ["ohm", "siemens", "ampere", "volt", "farad", "henry", "coulomb",
                  "weber", "tesla", "volt_ampere", "joule"]

# Prefijos para dejar el número entre 1 y 1000: 0.0001 F → 100 µF.
PREFIXES = {-12: "pico", -9: "nano", -6: "micro", -3: "milli", 0: "",
            3: "kilo", 6: "mega", 9: "giga"}


def _is_electric(name: str) -> bool:
    """True si la unidad (sin exponente) es eléctrica: V, A, Ω, F, H, S..."""
    from sextant.modules.units import registry

    return "[current]" in registry().Unit(name).dimensionality


# Proporciones que se escriben con su unidad: mm/m, g/kg, mol/mol.
PROPORTIONS = ("[length]", "[mass]", "[substance]")


def _cancels(q, names: list) -> bool:
    """True si las unidades se anulan entre sí: kW/W, kJ/(kW·s). Los ángulos y mm/m o g/kg, no."""
    from sextant.modules.units import registry

    ureg = registry()
    if not q.dimensionless or ureg.get_base_units(q.units)[1] != ureg.dimensionless:
        return False   # rpm·min es un ángulo
    dims = {d for name, _ in names for d in ureg.Unit(name).dimensionality}
    return not (len(names) == 2 and len(dims) == 1 and dims.issubset(PROPORTIONS))


def electric(q):
    """Unidad compuesta → la que se lee: Hz·mH → Ω, con prefijo, y kJ/(kW·s) → sin unidad"""
    names = list(q.unit_items())
    if len(names) == 1 and names[0][1] == 1:
        return q   # una sola unidad, como la puso el usuario: [mA], [kVA]
    if len(names) > 1 and _cancels(q, names):
        plain = q.to("dimensionless")
        # Si vale 1 es un factor de conversión: convert('kPa', 'psi') son 0.145 psi/kPa.
        factor = isinstance(plain.magnitude, (int, float)) and math.isclose(plain.magnitude, 1)
        return q if factor else plain
    if not any(_is_electric(name) for name, _ in names):
        return q   # kJ/s, kg·m/s²: no se tocan
    target = next((u for u in ELECTRIC_UNITS if q.check(u)), None)
    if target is None:
        return q   # V/m, Ω·m...: sin unidad con nombre
    q = q.to(target)
    size = 0
    if getattr(q.magnitude, "ndim", 0):          # una columna: el mayor, sin contar los datos que faltan
        size = max((abs(x) for x in q.magnitude.ravel().tolist() if x == x), default=0)
    elif not is_sympy(q.magnitude):
        size = abs(complex(q.magnitude))
    if not size or not math.isfinite(size):
        return q
    power = min(max(3 * math.floor(math.log10(size) / 3), -12), 9)
    return q.to(PREFIXES[power] + target)


def is_matrix(value) -> bool:
    """True si es una matriz de SymPy."""
    return is_sympy(value) and hasattr(value, "shape")


def _matrix_text(matrix, unit: str) -> str:
    """La matriz con la unidad a la derecha, en la fila del centro."""
    blocks = []
    for block in _sympy(matrix).split("\n≈\n"):   # la exacta y, si hace falta, la decimal
        lines = block.splitlines()
        lines[len(lines) // 2] += f" {unit}"
        blocks.append("\n".join(lines).rstrip())
    return "\n≈\n".join(blocks)


def quantity_text(q) -> str:
    """Cantidad con su unidad de clase: 3051.6 kJ/kg"""
    q = electric(q)
    magnitude = q.magnitude
    if is_matrix(magnitude):
        return _matrix_text(magnitude, unit_label(q.units))
    if isinstance(magnitude, complex):
        text = _complex(magnitude)
        unit = unit_label(q.units)
        text = f"({text})" if "∠" in text and unit else text   # sin parte imaginaria, sin paréntesis
        return f"{text} {unit}".rstrip()
    if is_sympy(magnitude) and magnitude.free_symbols:
        return f"{magnitude} {unit_label(q.units)}".rstrip()
    return f"{number(float(magnitude))} {unit_label(q.units)}".rstrip()


def cell(value) -> str:
    """Número de una tabla (sin unidad): 5 cifras significativas o — si falta."""
    if value is None:
        return EMPTY
    x = float(value.magnitude if is_quantity(value) else value)
    return number(0.0 if abs(x) < NOISE else x)


def unit_of(value) -> str:
    """Unidad de clase de una cantidad, o "" si es un número sin unidad."""
    return unit_label(value.units) if is_quantity(value) else ""


def _width(text: str) -> int:
    """Casillas que ocupa el texto: el punto de Q̇ va encima de la letra y no cuenta."""
    return sum(not unicodedata.combining(char) for char in text)


def columns(rows: list, right: bool = False) -> str:
    """Tabla de texto con columnas alineadas (a la derecha si son números)."""
    widths = [max(_width(row[i]) for row in rows) for i in range(len(rows[0]))]

    def align(text, width):
        gap = " " * (width - _width(text))
        return gap + text if right else text + gap

    return "\n".join("  ".join(align(text, w) for text, w in zip(row, widths)).rstrip()
                     for row in rows)


# --- Tablas paramétricas (sweep.py) ---

SWEEP_TITLE = tr("Barrido de {}: {} puntos de {} a {}")
SWEEP_SHORT = tr("▸ tabla de {} puntos")
SWEEP_FAILED = tr("⚠ Puntos sin solución: {} de {}")


def is_sweep_table(value) -> bool:
    """True si el valor es la tabla de un barrido(...)."""
    return hasattr(value, "sweep") and hasattr(value, "columns")


def _sweep_table(table) -> str:
    """Título, nombres, unidades y una fila por punto; debajo, los que no tienen solución."""
    x = table.columns[0]
    title = SWEEP_TITLE.format(pretty_name(x.label), len(x.values), cell(x.values[0]),
                               f"{cell(x.values[-1])} {x.unit}".rstrip())
    names = [pretty_label(c.label) for c in table.columns]
    rows = [names, [c.unit for c in table.columns]]
    rows += [[cell(v) for v in row] for row in zip(*(c.values for c in table.columns))]
    text = f"{title}\n\n{columns(rows, right=True)}"
    if table.failed:
        text += "\n\n" + SWEEP_FAILED.format(len(table.failed), len(x.values))
        for point, reason in table.failed:
            text += f"\n  {pretty_name(x.label)} = {format_result(point)}: {reason}"
    if table.file:
        text += "\n\n" + tr("Guardado en {}", table.file)
    return text


# --- Reparto a los módulos ---

@cache
def format_modules() -> list:
    """Los modules/*_format.py, en orden alfabético de archivo."""
    import sextant.modules

    names = sorted(info.name for info in pkgutil.iter_modules(sextant.modules.__path__)
                   if info.name.endswith("_format"))
    return [importlib.import_module(f"sextant.modules.{name}") for name in names]


def module_formatters() -> list:
    """Sus format_result(), que dan el texto de cada resultado propio de un módulo."""
    return [module.format_result for module in format_modules()]


def format_result(value) -> str:
    """Convierte cualquier resultado en el texto que ve el usuario."""
    if value is None:
        return ""
    if type(value).__module__ == "numpy" and hasattr(value, "tolist"):
        value = value.tolist()
    if is_quantity(value) and getattr(value.magnitude, "ndim", 0):
        value = electric(value)   # una columna: toda en la misma unidad
        return "[" + ", ".join(EMPTY if x != x else quantity_text(type(value)(x, value.units))
                               for x in value.magnitude.tolist()) + "]"
    if is_quantity(value):
        return quantity_text(value)
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        # Más de 100 bits (unas 30 cifras): en notación científica. Python se niega a
        # escribir un entero de más de 4300 cifras.
        return str(value) if value.bit_length() <= 100 else f"{Decimal(value):.5g}"
    if isinstance(value, float):
        return number(value)
    if isinstance(value, complex):
        return _complex(value)
    if is_sympy(value):
        return _sympy(value)
    if isinstance(value, list):
        return "[" + ", ".join(EMPTY if type(v) is float and v != v else format_result(v) for v in value) + "]"
    if isinstance(value, tuple):
        return "(" + ", ".join(format_result(v) for v in value) + ")"
    if isinstance(value, dict):
        items = [f"{k}: {format_result(v)}" for k, v in value.items()]
        return "{" + ", ".join(items) + "}"
    if is_sweep_table(value):
        return _sweep_table(value)
    # Un resultado propio de un módulo: lo formatea el primer *_format.py que lo reconoce.
    for formatter in module_formatters():
        text = formatter(value)
        if text is not None:
            return text
    return str(value)


# --- Resumen de una línea (columna de resultados de la Hoja) ---

def is_plot(value) -> bool:
    """True si el valor es una gráfica de plot.py."""
    return hasattr(value, "series") and hasattr(value, "dim")


def short_result(value) -> str:
    """El resultado en una sola línea: el valor, o el título si es una tabla."""
    if is_plot(value):
        return tr("▸ gráfica {}D", value.dim)
    if is_sweep_table(value):
        return SWEEP_SHORT.format(len(value.columns[0].values))
    text = format_result(value)
    lines = text.splitlines()
    if len(lines) <= 1:
        return text
    if is_quantity(value) and is_matrix(value.magnitude):
        import sympy as sp

        q = electric(value)
        rows = sp.sstr(_round_floats(q.magnitude).tolist(), full_prec=False)
        return f"Matrix({rows}) {unit_label(q.units)}".rstrip()
    if is_sympy(value):
        # El pretty print ocupa varias líneas: vale más la aproximación o la forma en texto.
        last = lines[-1]
        return last if last.startswith("≈ ") else str(value)
    return lines[0] + " …"


# --- Nombres de variables con formato, al estilo EES (solo presentación) ---

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "zeta": "ζ",
    "eta": "η", "theta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ",
    "nu": "ν", "xi": "ξ", "omicron": "ο", "pi": "π", "rho": "ρ", "sigma": "σ",
    "tau": "τ", "upsilon": "υ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
}
# Adornos que van encima de la letra: Q_dot → Q̇, x_ddot → ẍ, x_bar → x̄, v_hat → v̂.
ACCENTS = {"dot": "\u0307", "ddot": "\u0308", "bar": "\u0304", "hat": "\u0302"}
# Solo los números van en subíndice Unicode: las letras pequeñas se leen mal y no están todas.
SUBSCRIPTS = dict(zip("0123456789", "₀₁₂₃₄₅₆₇₈₉"))


def _greek(word: str) -> str:
    """'eta' → η, 'Omega' u 'OMEGA' → Ω; cualquier otra palabra se queda igual."""
    letter = GREEK.get(word.lower())
    if letter is None or word not in (word.lower(), word.capitalize(), word.upper()):
        return word
    return letter if word == word.lower() else letter.upper()


def name_parts(name: str) -> tuple[str, str]:
    """Nombre de variable en dos trozos: la letra con su adorno y el subíndice con letras.

    Q_dot_in → ('Q̇', 'in'), W_neto → ('W', 'neto'), eta_th → ('η', 'th'),
    T_12 → ('T₁₂', ''), Delta_T_1 → ('ΔT₁', ''), T_in_1 → ('T', 'in,1').
    - Letras griegas por su nombre: eta → η, DELTA o Delta → Δ. Δ va delante de lo que sigue.
    - _dot, _ddot, _bar y _hat detrás de una sola letra la adornan por encima.
    - Un subíndice solo de números va en subíndice Unicode (T₁). Si lleva letras, se devuelve
      aparte, a tamaño normal: la Hoja lo pinta en tenue y el texto plano le pone guion bajo.
    Solo cambia cómo se ve: en la Hoja y en los .sx el nombre sigue siendo el mismo.
    """
    parts = name.split("_")
    if "" in parts:
        return name, ""   # _x, x_, a__b: se dejan como están
    base, rest = _greek(parts[0]), parts[1:]
    if base == "Δ" and rest:
        inner, tail = name_parts("_".join(rest))
        return base + inner, tail
    while rest and rest[0] in ACCENTS and len(base) == 1:
        base = unicodedata.normalize("NFC", base + ACCENTS[rest.pop(0)])  # ṁ si existe ya hecha
    if all(part.isdigit() for part in rest):
        return base + "".join(SUBSCRIPTS[char] for char in "".join(rest)), ""
    return base, ",".join(_greek(part) for part in rest)


def pretty_name(name: str) -> str:
    """Nombre en texto plano (errores, notas): Q_dot_in → Q̇_in, T_1 → T₁, eta_th → η_th."""
    base, tail = name_parts(name)
    return f"{base}_{tail}" if tail else base


def pretty_label(text: str) -> str:
    """Un nombre de variable, con formato (eta → η); una expresión (e4.x, W/Q), tal cual."""
    return pretty_name(text) if text.isidentifier() else text
