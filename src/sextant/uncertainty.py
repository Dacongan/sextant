"""Incertidumbres de la Hoja: V = 230 ± 2 [V] (o 230 +/- 2 [V], sin teclas raras).

La hoja se calcula con los datos tal cual y, después, dos veces por cada dato con
incertidumbre: con el dato más u y con el dato menos u. Lo que aporta cada dato es la
mitad de la diferencia, y las aportaciones se combinan en cuadratura (es el método
numérico de la GUM, JCGM 100:2008, apartado 5.1.3). Así vale para cualquier función,
también las de CoolProp y los sistemas de Ctrl+R. Supone que los datos son
independientes entre sí.

En una columna, V = [1.02, 2.05] ± 0.02 [V], cada fila es un dato independiente de los demás:
la hoja se calcula dos veces por fila. En los resultados, lo que aportan sus filas sale junto.
La incertidumbre del aparato, ± comun(0.01), es un solo dato que mueve todas las filas a la vez:
la media no la reduce y V - V[0] la cancela.

Funciones puras: sheet.py separa las líneas y las evalúa; aquí se lee el dato, se
combinan los resultados y se escribe «1060 ± 30 W».
"""

import math
import re
from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

from sextant.columns import is_array, is_column, pack
from sextant.config import uncertainty_digits
from sextant.format import EMPTY, electric, is_quantity, number, unit_label
from sextant.i18n import tr
from sextant.modules.units import is_fraction, parse_unit, registry

NUMBER = r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*"
UNIT = r"(?:\[([^\[\]]+)\])?\s*"
LIST = r"\s*\[([-+\d.eE\s,]*)\]\s*"
# Las partes de «V = 230 [V] ± 1 [%]» o «V = [1.02, 2.05] ± 0.02 ± comun(1 [%]) [V]», separadas por el ±.
DATUM = re.compile(r"([A-Za-z_]\w*)\s*" + UNIT + "=(?:" + LIST + "|" + NUMBER + ")" + UNIT)   # nombre, unidad, valor, unidad
OWN = re.compile("(?:" + LIST + "|" + NUMBER + ")" + UNIT + UNIT)       # su unidad y la de toda la línea: 1 [%] [V]
COMMON = re.compile(r"\s*(?:comun|common)\s*\(" + NUMBER + UNIT + r"\)\s*" + UNIT)
PLUS_MINUS = re.compile(r"±|\+/-")
PARENTHESES = re.compile(r"=\s*\(((?:[^()]|\([^()]*\))*)\)\s*(\[[^\[\]]+\])?\s*$")   # V = (230 ± 2) [V]

ZERO = 1e-12     # una variación más pequeña que esto, relativa al valor, es redondeo
CURVED = 0.3     # parte de la incertidumbre que puede venir de la curvatura sin avisar
LEFTOVER = 0.05  # de lo que llega por un ajuste, lo que queda de curvatura al quitarlo en línea recta

USAGE = tr("± va solo en un dato con nombre y con números: V = 230 ± 2 [V]. Después, usa V en las "
           "demás líneas")
COLUMN_USAGE = tr("En una columna, los datos van con comas y la incertidumbre es un número o una lista: "
                  "V = [1.02, 2.05] ± 0.02 [V]")
COLUMN_LENGTHS = tr("La columna tiene {} datos y su incertidumbre, {}: debe haber una por dato, o una sola para todos")
ONLY_COLUMNS = tr("comun(...) es la incertidumbre del aparato en una columna: V = [1.02, 2.05] ± 0.02 ± comun(0.01) [V]. "
                  "Un dato suelto lleva una sola: V = 230 ± 2 [V]")
FROM_DEVICE = tr("{} (aparato)")
SCATTER = tr("{} (dispersión)")
NEGATIVE = tr("La incertidumbre no puede ser negativa")
PERCENT_OF_TEMPERATURE = tr("Un % de una temperatura en °C o °F no tiene sentido: escribe la "
                            "incertidumbre en grados, como 25 ± 0.5 [C]")
NOT_REAL = tr("La incertidumbre solo se calcula para números reales: pide uno, como e1.h o abs(Z)")
NO_RESULT = tr("sin incertidumbre: al variar {} no hay resultado")
ONE_SIDE = tr("al variar {} solo hay resultado hacia un lado: la incertidumbre es orientativa")
NOT_LINEAR = tr("el resultado no varía en línea recta con {} en ese margen: la incertidumbre es "
                "orientativa")


# --- El dato ---

def common(u: float) -> None:
    """Incertidumbre del aparato, igual en toda la columna: V = [1.02, 2.05] ± 0.02 ± comun(0.01) [V]"""
    raise ValueError(ONLY_COLUMNS)       # en su sitio, detrás del ±, la lee parse_datum()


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
    En una columna, `u` es una lista, con la de cada fila, en la unidad que tendrá la columna, y
    `common`, lo que mueve a cada fila la incertidumbre del aparato (None si no la lleva).
    """
    code = PARENTHESES.sub(r"= \1 \2", code).strip()
    is_list = is_column_datum(code)
    usage = COLUMN_USAGE if is_list else USAGE
    first, *parts = PLUS_MINUS.split(code)
    match = DATUM.fullmatch(first)
    common = COMMON.fullmatch(parts[-1])
    own = OWN.fullmatch(parts[0]) if len(parts) > 1 or not common else None
    if common and not is_list:
        raise ValueError(ONLY_COLUMNS)
    if match is None or len(parts) != bool(own) + bool(common):
        from sextant.evaluator import DECIMAL_COMMA   # aquí: evaluator importa este archivo

        raise ValueError(DECIMAL_COMMA if not is_list and re.search(r"\d,\d", code) else usage)

    name, name_unit, many, one, value_unit = match.groups()
    many_u, one_u, u_unit, line_unit = own.groups() if own else (None, "0", None, None)
    common_u, common_unit, end_unit = common.groups() if common else (None, None, None)
    try:
        numbers = [float(x) for x in (many.split(",") if is_list else [one])]
        us = [float(x) for x in many_u.split(",")] if many_u is not None else [float(one_u)] * len(numbers)
    except (TypeError, ValueError):        # [1 2], una coma de más...
        raise ValueError(usage) from None
    if len(us) != len(numbers):
        raise ValueError(COLUMN_LENGTHS.format(len(numbers), len(us)) if is_list else usage)

    value_unit = value_unit or line_unit or end_unit
    us, value_unit = in_value_unit(numbers, us, value_unit, name_unit, u_unit)
    shared = None
    if common:
        shared, _ = in_value_unit(numbers, [float(common_u)] * len(numbers), value_unit or name_unit or "", None,
                                  common_unit, signed=True)
    if is_list and value_unit and name_unit:    # V [kV] = [100, 200] ± 1 [V]: la columna queda en kV
        us, shared = ([_difference(x, value_unit, name_unit) for x in u] if u else u for u in (us, shared))
    return SimpleNamespace(name=name, head=_head(name, name_unit), value=f"[{many.strip()}]" if is_list else one,
                           u=us if is_list else us[0], common=shared, tail=f" [{value_unit}]" if value_unit else "")


def _head(name: str, unit: str | None) -> str:
    return f"{name} [{unit}] =" if unit else f"{name} ="


def in_value_unit(values: list[float], us: list[float], value_unit: str | None, name_unit: str | None,
                   u_unit: str | None, signed: bool = False) -> tuple[list[float], str | None]:
    """(la incertidumbre de cada valor, en la unidad de los valores; la unidad que se les escribe detrás)

    signed: un % lleva el signo del valor, porque el del aparato alarga o acorta todas las filas a la vez.
    value_unit "" es un valor que se sabe que no lleva unidad.
    """
    if any(u < 0 for u in us):
        raise ValueError(NEGATIVE)
    own = name_unit if value_unit is None else value_unit
    if own is not None and u_unit and is_fraction(u_unit) and not (own and is_fraction(own)):
        if own and registry().Quantity(0.0, parse_unit(own)).to_base_units().magnitude != 0:
            raise ValueError(PERCENT_OF_TEMPERATURE)       # °C o °F: el cero no es el cero de verdad
        return [(value if signed else abs(value)) * _difference(u, u_unit, "") for value, u in zip(values, us)], value_unit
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


def move(column, row: int | None, change):
    """La columna con un dato cambiado o, sin fila, todos: change es entonces una lista. En la unidad de la columna."""
    if is_array(column):
        magnitude = column.magnitude.copy()
        magnitude[slice(len(change)) if row is None else row] += change
        moved = type(column)(magnitude, column.units)
        if getattr(column, "written", None) is not None:          # la de un CSV
            moved.written = move(column.written, row, change)
        return moved
    moved = column.copy()
    for n, x in enumerate(change) if row is None else [(row, change)]:
        moved[n] += x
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


def half(up, down):
    """Lo que aporta un dato, con su signo: la mitad de la diferencia o, si solo hay resultado hacia un lado, ese."""
    if up is None:
        return 0.0 if down is None else -down
    return up if down is None else (up - down) / 2


def changes(value, moves: list[tuple]) -> tuple:
    """(hacia arriba, hacia abajo) de cada dato: lo que cambia el resultado, en un array con sus filas.

    moves: [(nombre, valor con +u, valor con -u)]. None donde no hay resultado.
    """
    units = value.units if is_quantity(value) else None
    column = is_column(value)
    x = _real_rows(value, units, len(value)) if column else _real(value)

    def change(y):
        y = None if y is None else _real_rows(y, units, len(x)) if column else _real(y, units)
        return None if y is None else y - x

    return [change(high) for _, high, _ in moves], [change(low) for *_, low in moves]


def with_scatter(value, moves: list[tuple], fits: list[tuple]) -> list[tuple]:
    """Los movimientos de un resultado, con la dispersión de cada ajuste del que depende si es lo mayor.

    De un ajuste cuenta una sola cosa, la mayor: lo que llega por él de los ± de los datos, o su
    dispersión, que entonces es una fuente más y sustituye a lo otro. Nunca se suman.
    fits: [(ajuste, lo que vale el resultado al mover cada parámetro: [(hacia arriba, hacia abajo)])],
    o None en lugar de la lista si no depende de él. El ajuste lleva name, steps (cuánto se ha movido
    cada parámetro), cov (su covarianza) y changes (lo que cambia cada uno con cada dato).
    """
    import numpy as np

    value = pack(value) if isinstance(value, list) else value
    units = value.units if is_quantity(value) else None
    x = _real_rows(value, units, len(value)) if is_column(value) else _real(value)
    names = [SCATTER.format(fit.name) for fit, _ in fits]
    if x is None or not any(passes for _, passes in fits):
        return moves + [(name, value, value) for name in names]       # no lo cambian
    ups, downs = changes(value, moves)
    for fit, passes in fits:
        high, low = changes(value, [("", *pair) for pair in passes or ()])
        if any(up is None and down is None for up, down in zip(high, low)):
            ups.append(None)
            downs.append(None)
            continue
        slopes = [np.nan_to_num(half(up, down)) / step for up, down, step in zip(high, low, fit.steps)]
        scatter = np.sqrt(np.maximum(0, sum(a * b * fit.cov[i, j] for i, a in enumerate(slopes) for j, b in enumerate(slopes)))
                          if fit.cov is not None and slopes else 0.0)
        through = [sum(slope * change[n] for slope, change in zip(slopes, fit.changes)) for n in range(len(ups))]
        wins = scatter > np.sqrt(sum(part**2 for part in through))
        for n, part in enumerate(through):         # lo que queda es lo que el dato aporta por otro camino
            nothing = wins & (np.abs(half(ups[n], downs[n]) - part) <= LEFTOVER * np.abs(part))
            ups[n], downs[n] = (np.where(nothing, 0.0, np.where(wins, change - sign * part, change)) if change is not None
                                else np.zeros_like(x) if np.all(nothing) else None
                                for sign, change in ((1, ups[n]), (-1, downs[n])))
        one_side = any(up is None or down is None for up, down in zip(high, low)) and np.any(wins)
        bend = 0.0 if one_side else sum(((up + down) / 2 for up, down in zip(high, low)), 0.0)
        ups.append(np.where(wins, bend + scatter, 0.0))
        downs.append(None if one_side else np.where(wins, bend - scatter, 0.0))

    def shown(change):
        if change is None:
            return None
        y = x + change if is_column(value) else float(x + change)
        return y if units is None else type(value)(y, units)

    names = [name for name, *_ in moves] + names
    return [(name, shown(up), shown(down)) for name, up, down in zip(names, ups, downs)]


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


def row_u(column, shifted: list[tuple]) -> list[float] | None:
    """La incertidumbre de cada fila de una columna, en su unidad; None si no se puede calcular."""
    import numpy as np

    column = pack(column) if isinstance(column, list) else column
    units = column.units if is_array(column) else None
    x = _real_rows(column, units, len(column))
    squares = 0 if x is None else np.zeros(len(x))
    for high, low in shifted if x is not None else ():
        rows = [y for y in (_real_rows(high, units, len(x)), _real_rows(low, units, len(x))) if y is not None]
        if not rows:
            return None
        part = (rows[0] - rows[1]) / 2 if len(rows) == 2 else rows[0] - x
        squares += np.where(np.isnan(x) | (np.abs(part) <= ZERO * np.abs(x)), 0, part) ** 2
    return None if x is None else np.sqrt(squares).tolist()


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

def _exponent(u: Decimal, digits: int) -> int:
    """La posición de la última cifra que se enseña: -2 son las centésimas. 0.096 pasa a 0.1, y no a 0.10."""
    last = u.adjusted() - digits + 1
    return last + (u.quantize(Decimal(1).scaleb(last), ROUND_HALF_UP).adjusted() > u.adjusted())


def rounded(x: float, u: float, digits: int | None = None) -> str:
    """'1060 ± 30': la incertidumbre con 1 cifra (o las elegidas) y el valor, hasta la misma posición.

    Solo para enseñarlo: por dentro nunca se redondea. Con números muy grandes o muy pequeños,
    con exponente: (1.23 ± 0.01)e6.
    """
    if u == 0:
        return f"{number(x)} ± 0"
    size = max(abs(x), u)
    power = math.floor(math.log10(size))
    if not -4 <= power < 6:
        return f"({rounded(x / 10**power, u / 10**power, digits)})e{power}"
    x, u = (Decimal(f"{v:.12g}") for v in (x, u))
    place = Decimal(1).scaleb(_exponent(u, digits or uncertainty_digits()))
    x, u = (v.quantize(place, ROUND_HALF_UP) + 0 for v in (x, u))      # + 0: sin «-0.00»
    return f"{x:f} ± {u:f}"


def rounded_alone(u: float, digits: int | None = None) -> str:
    """Una incertidumbre sin su valor, con las mismas cifras: '30'."""
    return rounded(0, u, digits).partition(" ± ")[2] if -4 <= math.log10(u or 1) < 6 else number(float(f"{u:.{(digits or uncertainty_digits()) - 1}e}"))


def uncertain_text(result: SimpleNamespace, written: bool = False) -> str:
    """'1060 ± 30 W'. Con written (la línea del dato), los números tal cual: '230 ± 2 V'."""
    def text(x: float, u: float) -> str:
        if x != x:
            return EMPTY
        return f"{number(x)} ± {number(u)}" if written else rounded(x, u)

    numbers = ("[" + ", ".join(map(text, result.value, result.u)) + "]" if isinstance(result.value, list)
               else text(result.value, result.u))
    return f"{numbers} {result.unit}".rstrip()


def part_rows(result: SimpleNamespace) -> list[tuple[str, str, str]]:
    """[('R', '20 W', '57 %')]: lo que aporta cada dato, de más a menos."""
    return [(name, f"{rounded_alone(part)} {result.unit}".rstrip(), f"{100 * share:.0f} %")
            for name, part, share in result.parts]
