"""Incertidumbres de la Hoja: V = 230 ± 2 [V] (o 230 +/- 2 [V], sin teclas raras).

La hoja se calcula con los datos tal cual y, después, dos veces por cada dato con
incertidumbre: con el dato más u y con el dato menos u. Lo que aporta cada dato es la
mitad de la diferencia, y las aportaciones se combinan en cuadratura (es el método
numérico de la GUM, JCGM 100:2008, apartado 5.1.3). Así vale para cualquier función,
también las de CoolProp y los sistemas de Ctrl+R. Supone que los datos son
independientes entre sí.

En una columna, V = [1.02, 2.05] ± 0.02 [V], cada fila es un dato independiente de los demás:
la hoja se calcula dos veces por fila. En los resultados, lo que aportan sus filas sale junto.

Funciones puras: sheet.py separa las líneas y las evalúa; aquí se lee el dato, se
combinan los resultados y se escribe «1058 ± 28 W».
"""

import math
import re
from types import SimpleNamespace

from sextant.columns import is_array, is_column, pack
from sextant.format import EMPTY, electric, is_quantity, number, unit_label
from sextant.i18n import tr
from sextant.modules.units import is_fraction, parse_unit, registry

NUMBER = r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*"
UNIT = r"(?:\[([^\[\]]+)\])?\s*"
# «V = 230 [V] ± 1 [%]»: nombre (con su unidad o sin ella), valor, unidad, incertidumbre, unidad.
DATUM = re.compile(r"([A-Za-z_]\w*)\s*" + UNIT + "=" + NUMBER + UNIT + r"(?:±|\+/-)" + NUMBER + UNIT)
# Lo mismo con una columna: «V = [1.02, 2.05] ± 0.02 [V]», o con una incertidumbre por fila.
LIST = r"\s*\[([-+\d.eE\s,]*)\]\s*"
COLUMN = re.compile(r"([A-Za-z_]\w*)\s*" + UNIT + "=" + LIST + UNIT + r"(?:±|\+/-)(?:" + LIST + "|" + NUMBER + ")" + UNIT)
PARENTHESES = re.compile(r"=\s*\(([^()]*)\)\s*(\[[^\[\]]+\])?\s*$")   # V = (230 ± 2) [V]

ZERO = 1e-12     # una variación más pequeña que esto, relativa al valor, es redondeo
CURVED = 0.3     # parte de la incertidumbre que puede venir de la curvatura sin avisar

USAGE = tr("± va solo en un dato con nombre y con números: V = 230 ± 2 [V]. Después, usa V en las "
           "demás líneas")
COLUMN_USAGE = tr("En una columna, los datos van con comas y la incertidumbre es un número o una lista: "
                  "V = [1.02, 2.05] ± 0.02 [V]")
COLUMN_LENGTHS = tr("La columna tiene {} datos y su incertidumbre, {}: debe haber una por dato, o una sola para todos")
NEGATIVE = tr("La incertidumbre no puede ser negativa")
PERCENT_OF_TEMPERATURE = tr("Un % de una temperatura en °C o °F no tiene sentido: escribe la "
                            "incertidumbre en grados, como 25 ± 0.5 [C]")
NOT_REAL = tr("La incertidumbre solo se calcula para números reales: pide uno, como e1.h o abs(Z)")
NO_RESULT = tr("sin incertidumbre: al variar {} no hay resultado")
ONE_SIDE = tr("al variar {} solo hay resultado hacia un lado: la incertidumbre es orientativa")
NOT_LINEAR = tr("el resultado no varía en línea recta con {} en ese margen: la incertidumbre es "
                "orientativa")


# --- El dato ---

def has_plus_minus(code: str) -> bool:
    """True si la línea lleva ± o +/- fuera de un texto entre comillas."""
    without_texts = re.sub(r"'[^']*'|\"[^\"]*\"", "", code)
    return "±" in without_texts or "+/-" in without_texts


def is_column_datum(code: str) -> bool:
    """True si el dato con ± es una columna: V = [1.02, 2.05] ± 0.02 [V]"""
    return re.search(r"=\s*\(?\s*\[[^\]]*\]\s*(\[[^\[\]]+\])?\s*(±|\+/-)", code) is not None


def parse_datum(code: str) -> SimpleNamespace:
    """'V = 230 ± 2 [V]' → name 'V', head 'V =', value '230', tail ' [V]', u 2.0.

    `u` va en la unidad de `value`. Si el valor tiene su unidad y la incertidumbre va en
    [%], es una parte del valor: 230 [V] ± 1 [%] son ± 2.3 V.
    """
    code = PARENTHESES.sub(r"= \1 \2", code).strip()
    if is_column_datum(code):
        return _parse_column(code)
    match = DATUM.fullmatch(code)
    if match is None:
        from sextant.evaluator import DECIMAL_COMMA   # aquí: evaluator importa este archivo

        raise ValueError(DECIMAL_COMMA if re.search(r"\d,\d", code) else USAGE)
    name, name_unit, value, value_unit, u, u_unit = match.groups()
    (u,), value_unit = in_value_unit([float(value)], [float(u)], value_unit, name_unit, u_unit)
    return SimpleNamespace(name=name, head=_head(name, name_unit), value=value, u=u,
                           tail=f" [{value_unit}]" if value_unit else "")


def _parse_column(code: str) -> SimpleNamespace:
    """Lo mismo con una columna. `u` es una lista, con la de cada fila, en la unidad que tendrá la columna."""
    match = COLUMN.fullmatch(code)
    if match is None:
        raise ValueError(COLUMN_USAGE)
    name, name_unit, value, value_unit, many, one, u_unit = match.groups()
    try:
        numbers = [float(x) for x in value.split(",")]
        u = [float(x) for x in many.split(",")] if many is not None else [float(one)] * len(numbers)
    except ValueError:        # [1 2], una coma de más...
        raise ValueError(COLUMN_USAGE) from None
    if len(u) != len(numbers):
        raise ValueError(COLUMN_LENGTHS.format(len(numbers), len(u)))
    u, value_unit = in_value_unit(numbers, u, value_unit, name_unit, u_unit)
    if value_unit and name_unit:                # V [kV] = [100, 200] ± 1 [V]: la columna queda en kV
        u = [_difference(x, value_unit, name_unit) for x in u]
    return SimpleNamespace(name=name, head=_head(name, name_unit), value=f"[{value.strip()}]", u=u,
                           tail=f" [{value_unit}]" if value_unit else "")


def _head(name: str, unit: str | None) -> str:
    return f"{name} [{unit}] =" if unit else f"{name} ="


def in_value_unit(values: list[float], us: list[float], value_unit: str | None, name_unit: str | None,
                   u_unit: str | None) -> tuple[list[float], str | None]:
    """(la incertidumbre de cada valor, en la unidad de los valores; la unidad que se les escribe detrás)"""
    if any(u < 0 for u in us):
        raise ValueError(NEGATIVE)
    own = value_unit or name_unit
    if own and u_unit and is_fraction(u_unit) and not is_fraction(own):
        zero = registry().Quantity(0.0, parse_unit(own)).to_base_units()
        if zero.magnitude != 0:        # °C o °F: el cero no es el cero de verdad
            raise ValueError(PERCENT_OF_TEMPERATURE)
        return [abs(value) * _difference(u, u_unit, "") for value, u in zip(values, us)], value_unit
    if value_unit is None:
        return us, u_unit              # 230 ± 2 [V]: el corchete es de los dos números
    return [_difference(u, u_unit, own) for u in us] if u_unit else us, value_unit


def _difference(u: float, unit: str, target: str) -> float:
    """Una diferencia, de una unidad a otra: 0.5 K son 0.5 °C (y no -272.65)."""
    ureg = registry()
    target = parse_unit(target) if target else ureg.dimensionless
    end, start = (ureg.Quantity(x, parse_unit(unit)).to(target).magnitude for x in (u, 0.0))
    return end - start


def datum_line(datum: SimpleNamespace, sign: int = 0) -> str:
    """La línea sin el ±: 'V = 230 [V]', o con el dato movido: 'V = 232.0 [V]' (una columna se mueve con move())."""
    value = repr(float(datum.value) + sign * datum.u) if sign else datum.value
    return f"{datum.head} {value}{datum.tail}"


def move(column, row: int, change: float):
    """La columna con un solo dato cambiado, en la unidad de la columna."""
    if is_array(column):
        magnitude = column.magnitude.copy()
        magnitude[row] += change
        moved = type(column)(magnitude, column.units)
        if getattr(column, "written", None) is not None:          # la de un CSV
            moved.written = move(column.written, row, change)
        return moved
    moved = column.copy()
    moved[row] += change
    if type(column) is not list:
        moved = type(column)(moved)
        moved.file = column.file
    return moved


# --- Combinar ---

def _real(value, units=None) -> float | None:
    """El número de un valor real, en esa unidad si la lleva; None si no es un número real."""
    if isinstance(value, (bool, str)):
        return None
    try:
        if units is not None:
            value = value.to(units)
        x = float(value.magnitude if is_quantity(value) else value)
    except Exception:   # un complejo, una matriz, un estado, otra unidad...
        return None
    return x if math.isfinite(x) else None


def combine(value, shifted: list[tuple]) -> SimpleNamespace:
    """Incertidumbre de un resultado, a partir de lo que vale al mover cada dato.

    shifted: [(nombre del dato, valor con +u, valor con -u)], con None donde no hay
    resultado. Devuelve value y u (números en `unit`; u es None si no se puede calcular),
    parts [(nombre, aportación, fracción de u²)] de mayor a menor, warning (la
    incertidumbre no es de fiar) y note (por qué no la hay).
    """
    if is_column(value) and len(value):
        return _combine_column(value, shifted)
    result = SimpleNamespace(value=None, u=None, unit="", parts=[], warning=None, note=None)
    units = None
    if is_quantity(value) and _real(value) is not None:
        value = electric(value)
        units = value.units
        result.unit = unit_label(units)
    result.value = x = _real(value)
    if x is None:
        result.note = NOT_REAL
        return result

    # Las filas de una columna llevan todas su nombre: lo que aportan se junta.
    parts, bends, one_side, missing = {}, {}, [], []
    for name, high, low in shifted:
        moves = [None if y is None else y - x for y in (_real(high, units), _real(low, units))]
        up, down = [0.0 if m is not None and abs(m) <= ZERO * abs(x) else m for m in moves]
        if up is None and down is None:
            missing.append(name)
        elif up is None or down is None:
            one_side.append(name)
            parts[name] = math.hypot(parts.get(name, 0), down if up is None else up)
        else:
            parts[name] = math.hypot(parts.get(name, 0), (up - down) / 2)
            bends[name] = bends.get(name, 0) + (up + down) / 2
    if missing:
        result.warning = NO_RESULT.format(_names(missing))
        return result

    result.u = math.hypot(*parts.values())
    result.parts = sorted(((name, part, (part / result.u) ** 2) for name, part in parts.items() if part > 0),
                          key=lambda item: -item[1])
    result.warning = _doubts(one_side, [name for name, bend in bends.items() if abs(bend) > CURVED * result.u])
    return result


def _names(names: list[str]) -> str:
    return ", ".join(dict.fromkeys(names))


def _doubts(one_side: list[str], curved: list[str]) -> str | None:
    """El aviso de que la incertidumbre es orientativa, con los datos que lo causan."""
    return " · ".join(text.format(_names(names))
                      for text, names in ((ONE_SIDE, one_side), (NOT_LINEAR, curved)) if names) or None


def _combine_column(value, shifted: list[tuple]) -> SimpleNamespace:
    """combine() con una columna: value y u son listas, con nan donde falta el dato."""
    import numpy as np

    result = SimpleNamespace(value=None, u=None, unit="", parts=[], warning=None, note=None)
    units = None
    value = pack(value) if isinstance(value, list) else value      # [v^2 for v in V]: cantidades sueltas
    if is_array(value):
        value = electric(value)
        units = value.units
        result.unit = unit_label(units)
    x = _real_rows(value, units, len(value))
    if x is None:
        result.note = NOT_REAL
        return result
    result.value = x.tolist()

    squares, bends, one_side, missing = np.zeros(len(x)), {}, [], []
    for name, high, low in shifted:
        up, down = (None if y is None else y - x for y in (_real_rows(high, units, len(x)), _real_rows(low, units, len(x))))
        if up is None and down is None:
            missing.append(name)
            continue
        if up is None or down is None:
            one_side.append(name)
            part = down if up is None else up
        else:
            part = (up - down) / 2
            bends[name] = bends.get(name, 0) + (up + down) / 2
        squares += np.where(np.abs(part) <= ZERO * np.abs(x), 0, part) ** 2
    if missing:
        result.warning = NO_RESULT.format(_names(missing))
        return result
    u = np.sqrt(squares)
    curved = [name for name, bend in bends.items()
              if (np.abs(bend) > np.maximum(CURVED * u, ZERO * np.abs(x))).any()]
    result.u, result.warning = u.tolist(), _doubts(one_side, curved)
    return result


def _real_rows(column, units, size: int):
    """Los números de una columna en esa unidad, en un array; None si no son todos reales o no son `size`."""
    import numpy as np

    if not is_column(column) or len(column) != size:
        return None
    column = pack(column) if isinstance(column, list) else column
    try:
        if is_array(column):
            if np.iscomplexobj(column.magnitude):
                return None
            return column.to(units).magnitude if units is not None else column.to("").magnitude
        if any(isinstance(v, (bool, str, complex)) for v in column):
            return None
        return np.array([float(v if units is None else v.to(units).magnitude) for v in column])
    except Exception:
        return None


# --- Texto ---

def rounded(x: float, u: float) -> str:
    """'1058 ± 28': la incertidumbre con 2 cifras y el valor con los mismos decimales.

    Con números muy grandes o muy pequeños, con exponente: (1.235 ± 0.012)e6.
    """
    if u == 0:
        return f"{number(x)} ± 0"
    size = max(abs(x), u)
    power = math.floor(math.log10(size))
    if not -4 <= power < 6:
        return f"({rounded(x / 10**power, u / 10**power)})e{power}"
    digits = 1 - int(f"{u:.1e}".split("e")[1])   # decimales de la segunda cifra de u
    if digits <= 0:
        return f"{round(x, digits):.0f} ± {round(u, digits):.0f}".replace("-0 ±", "0 ±")
    x = round(x, digits) + 0.0   # + 0.0: sin «-0.00»
    return f"{x:.{digits}f} ± {u:.{digits}f}"


def uncertain_text(result: SimpleNamespace, written: bool = False) -> str:
    """'1058 ± 28 W'. Con written (la línea del dato), los números tal cual: '230 ± 2 V'."""
    def text(x: float, u: float) -> str:
        if x != x:
            return EMPTY
        return f"{number(x)} ± {number(u)}" if written else rounded(x, u)

    numbers = ("[" + ", ".join(map(text, result.value, result.u)) + "]" if isinstance(result.value, list)
               else text(result.value, result.u))
    return f"{numbers} {result.unit}".rstrip()


def part_rows(result: SimpleNamespace) -> list[tuple[str, str, str]]:
    """[('R', '21 W', '57 %')]: lo que aporta cada dato, de más a menos."""
    return [(name, f"{number(float(f'{part:.1e}'))} {result.unit}".rstrip(), f"{100 * share:.0f} %")
            for name, part, share in result.parts]
