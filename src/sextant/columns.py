"""Columnas de datos en la Hoja: las cuentas entre listas van fila a fila.

`R = V/I` divide cada tensión entre su corriente, con la unidad del resultado. Una columna es:
- sin unidad, una lista de Python, como siempre: [1, 2, 3]; la de un CSV es una stats.Column, con
  nan donde falta una celda;
- con unidad, una cantidad de Pint con un array de NumPy: [1, 2, 3] [V].

Una matriz (con `;` o con espacios) no es una columna: sigue con su producto de matrices.
evaluator.py cambia cada operación del texto por operate(); las funciones que no saben de
columnas reciben la lista de siempre, con as_lists().
"""

import math
import numbers
import operator
from functools import lru_cache

from sextant.format import is_matrix, is_quantity
from sextant.i18n import tr
from sextant.modules.stats import Column
from sextant.modules.units import registry

LENGTHS = tr("Las columnas no tienen los mismos datos: una tiene {} y la otra, {}")
AND_MATRIX = tr("Una columna [1, 2] no se opera con una matriz: escribe las dos como matrices, [1; 2]")
NESTED = tr("Una lista de listas no se opera: para una matriz, separa las filas con punto y coma, [1 2; 3 4]")
NOT_NUMBERS = tr("Una columna solo se opera con números o con otra columna")
GAPS = tr("A la columna le falta el dato de estas filas: {} (de {}). Así no se puede calcular {}; "
          "describir(...) usa los que hay")

NO_DATUM = tr("A la columna le falta el dato [{}]")
LEFT_OUT = tr("Filas sin dato, que no cuentan: {} ({} de {})")


def is_array(value) -> bool:
    """True si es una columna con unidad."""
    return is_quantity(value) and getattr(value.magnitude, "ndim", 0) == 1


def is_column(value) -> bool:
    """True si es una lista de datos, con unidad o sin ella."""
    return isinstance(value, list) or is_array(value)


def items(column) -> list:
    """Los datos de una columna, uno a uno, con números de Python (los de NumPy no fallan al dividir entre 0)."""
    if is_array(column):
        make = registry().Quantity
        return [make(x, column.units) for x in column.magnitude.tolist()]
    return list(column)


def is_gap(value) -> bool:
    """True si falta el dato: es un nan."""
    value = value.magnitude if is_quantity(value) else value
    return isinstance(value, (float, complex)) and value != value


def numbers_of(column) -> tuple[list, object]:
    """(los números de una columna, su unidad o None). A la de un CSV le pueden faltar las últimas celdas."""
    if isinstance(column, list):
        column = pack(column, getattr(column, "file", None))
    if is_array(column):
        return getattr(column, "written", None) or column.magnitude.tolist(), column.units
    return column, None


def gaps(column) -> list[int]:
    """Las filas sin dato, contando desde 1."""
    return [n for n, value in enumerate(numbers_of(column)[0], 1) if is_gap(value)] if is_column(column) else []


def pack(values: list, file: str | None = None):
    """Los datos de una columna, juntos: con unidad, en un array si la comparten. `file`: el CSV del que salen."""
    known = [v for v in values if not is_gap(v)]
    if any(is_quantity(v) for v in known):
        array = _array([v if is_quantity(v) or not is_gap(v) else None for v in values])
        return values if array is None else array
    if file is not None:
        values = Column(values)
        values.file = file
    return values


def _array(values: list):
    """Una lista en un array con unidad; None si no puede ser (textos, SymPy, unidades distintas...).

    None en la lista es un dato que falta. Los números solos van sin unidad.
    """
    import numpy as np

    whole = [v for v in values if v is not None]
    if whole and all(is_quantity(v) for v in whole):
        units = whole[0].units
        try:
            values = [math.nan if v is None else v.magnitude if v.units == units else v.to(units).magnitude
                      for v in values]
        except Exception:         # [1 [bar], 300 [K]]: cada dato con la suya
            return None
    elif any(is_quantity(v) for v in whole):
        return None
    else:
        units, values = "dimensionless", [math.nan if v is None else v for v in values]
    if not all(isinstance(v, numbers.Number) and not isinstance(v, bool) for v in values):
        return None               # los números de SymPy no son numbers.Number
    kind = complex if any(isinstance(v, complex) for v in values) else float
    return registry().Quantity(np.array(values, dtype=kind), units)


def _plain(value):
    """Un número de NumPy (el de V[0] o max(V)), como número de Python."""
    if is_quantity(value) and type(value.magnitude).__module__ == "numpy" and not is_array(value):
        return type(value)(value.magnitude.item(), value.units)
    return value.item() if type(value).__module__ == "numpy" and not getattr(value, "ndim", 0) else value


def with_u(column, u: list[float], own: list[float]):
    """La columna con sus incertidumbres, en su unidad: las usan las gráficas, los ajustes ponderados y tabla_datos.

    u: la total de cada fila; own: la de cada lectura, sin la del aparato.
    """
    column = pack(column) if type(column) is list else column      # [v^2 for v in V]: cantidades sueltas
    if is_array(column):
        copy = type(column)(column.magnitude, column.units)
        copy.written = getattr(column, "written", None)
    else:
        copy = Column(column)
        copy.file = getattr(column, "file", "")
    copy.u_rows, copy.u_own = u, own
    return copy


# --- Cuentas fila a fila ---

def _rows(values: tuple) -> tuple[list[list], str | None]:
    """(cada columna o número, repetido hasta tener una lista por valor; el CSV del que salen o None)."""
    columns = [v for v in values if is_column(v)]
    files = {getattr(v, "file", None) for v in columns} - {None}
    file = files.pop() if len(files) == 1 else "" if files else None
    sizes = [len(v) for v in columns]
    size = max(sizes)
    if min(sizes) != size and not (file and all(getattr(v, "file", "") == file for v in columns)):
        raise ValueError(LENGTHS.format(sizes[0], next(n for n in sizes if n != sizes[0])))
    # A una columna de un CSV le pueden faltar las últimas celdas.
    return [items(v) + [math.nan] * (size - len(v)) if is_column(v) else [v] * size for v in values], file


def _check(values: tuple) -> None:
    for value in values:
        if is_matrix(value.magnitude if is_quantity(value) else value):
            raise ValueError(AND_MATRIX)
        if isinstance(value, list) and any(isinstance(v, (list, tuple)) or is_array(v) for v in value):
            raise ValueError(NESTED)
        if isinstance(value, (str, tuple, dict)) or isinstance(value, list) and any(isinstance(v, str) for v in value):
            raise ValueError(NOT_NUMBERS)


def by_rows(function, slow: bool = False):
    """La función, que con una columna se calcula en cada fila: sin([0, 1, 2]), estado('Water', P=P, T=T).

    slow: guarda lo de cada fila. Con ±, la hoja se calcula muchas veces y solo cambia una fila cada vez.
    """
    one = lru_cache(maxsize=5000)(function) if slow else function

    def call(*args, **named):
        values = (*args, *named.values())
        if not any(map(is_column, values)):
            return function(*args, **named)
        _check(tuple(v for v in values if not isinstance(v, str)))
        lists, file = _rows(values)
        return pack([math.nan if any(map(is_gap, row)) else
                     one(*row[:len(args)], **dict(zip(named, row[len(args):]))) for row in zip(*lists)], file)
    return call


def operate(function, *values):
    """Una operación del texto (+, −, *, /, ^...): si hay una columna, fila a fila."""
    values = tuple(map(_plain, values))
    if not any(map(is_column, values)):
        return function(*values)
    _check(values)
    fast = _at_once(function, values)
    return by_rows(function)(*values) if fast is None else fast


def _at_once(function, values: tuple):
    """La operación con los arrays enteros, mucho más rápida; None si hay que ir fila a fila."""
    if not any(map(is_quantity, values)) or function is operator.pow and is_column(values[1]):
        return None
    arrays = [_array(v) if isinstance(v, list) else v for v in values]
    sizes = [v.magnitude if is_quantity(v) else v for v in arrays]
    if not all(is_array(v) or isinstance(size, numbers.Number) for v, size in zip(arrays, sizes)) or len({len(v) for v in arrays if is_array(v)}) > 1:
        return None
    import numpy as np

    with np.errstate(all="ignore"):
        result = function(*arrays)
    if not is_array(result):
        return None
    gap = np.zeros(len(result), dtype=bool)
    for size in sizes:
        gap |= np.isnan(size)
    # Un infinito o un nan nuevos son un error (dividir entre 0) o un complejo: fila a fila salen bien.
    if not np.isfinite(result.magnitude[~gap]).all():
        return None
    if gap.any():
        result.magnitude[gap] = math.nan          # nan**0 sería 1
    return result


def field(value, name: str):
    """valor.nombre; de una lista de estados, el dato de cada uno: estado('Water', P=P, T=T).h"""
    if isinstance(value, list) and value and not hasattr(value, name):
        return pack([math.nan if is_gap(v) else getattr(v, name) for v in value], getattr(value, "file", None))
    return getattr(value, name)


def item(value, index):
    """valor[n]. Un dato que falta es un error: suelto, seguiría por la hoja como un nan."""
    found = _plain(value[index])
    if is_column(value) and is_gap(found):
        raise ValueError(NO_DATUM.format(index))
    return found


# --- Cuentas con la columna entera ---

def complete(column, what: str) -> None:
    """Error si a la columna le faltan datos: el resultado no sería el de todos, o saldría nan."""
    missing = gaps(column)
    if missing:
        raise ValueError(GAPS.format(some(missing), len(column), what))


def gap_warning(columns) -> str | None:
    """Las filas sin dato de unas columnas, que no cuentan en describir, los intervalos ni los contrastes."""
    found = [(gaps(c), len(c)) for c in columns if is_column(c) and not any(isinstance(v, (list, tuple)) for v in c)]
    return " · ".join(LEFT_OUT.format(some(missing), len(missing), size) for missing, size in found if missing) or None


def some(rows: list[int], most: int = 20) -> str:
    """'2, 5, 7', o las primeras y cuántas más hay"""
    text = ", ".join(map(str, rows[:most]))
    return text + (tr(" y {} más", len(rows) - most) if len(rows) > most else "")


def whole(function, name: str):
    """sum, max o min: con una columna a la que le faltan datos, un error claro y no un nan."""
    def call(*args, **named):
        for value in args:
            complete(value, name)
        if len(args) == 1 and is_array(args[0]) and function in (sum, min, max) and args[0]._is_multiplicative:
            numbers, units = numbers_of(args[0])
            return registry().Quantity(function(numbers), units)     # más rápido
        return _plain(function(*(items(v)[:len(numbers_of(v)[0])] if is_array(v) else v for v in args), **named))
    return call


def as_lists(value):
    """Lo que recibe una función que no sabe de columnas: la lista de siempre."""
    if is_array(value):
        return getattr(value, "written", None) or items(value)     # la de un CSV, los números del archivo
    if type(value) is list and any(map(is_array, value)):
        return [as_lists(v) for v in value]
    return value
