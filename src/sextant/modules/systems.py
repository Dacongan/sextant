"""Sistemas de ecuaciones y matrices: Gauss-Jordan paso a paso (a mano, con fracciones
exactas), lineales (NumPy), simbólicos y numéricos (SymPy), det, inversa, rango y autovalores.

Las matrices pueden llevar una unidad: se calcula solo con los números y la unidad del
resultado se pone al final.
"""

from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.units import registry

CATEGORY = tr("Sistemas")
CATEGORY_ORDER = 40

ROW = tr("F")   # F1, F2: las filas, en los pasos de Gauss

MISSING_UNIT = tr("Unos elementos tienen unidad y otros no: ponla en todos")
MIXED_UNITS = tr("Todos los elementos deben medir lo mismo: hay {} y {}")
OFFSET_UNIT = tr("Una matriz en {} no se puede operar así, porque el resultado dependería del "
               "cero de la escala: escribe las temperaturas en K")


def _as_list(value) -> list:
    """Permite pasar una sola ecuación o incógnita sin meterla en una lista."""
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _as_zero(eq):
    """Eq(a, b) → a - b; una expresión se toma como expr = 0."""
    import sympy as sp

    return eq.lhs - eq.rhs if isinstance(eq, sp.Equality) else eq


def _array(values):
    """Lista, lista de listas o Matrix de SymPy → array de NumPy (complejo solo si hace falta)."""
    import numpy as np

    if hasattr(values, "tolist"):
        values = values.tolist()
    array = np.array(values, dtype=complex)
    return array if array.imag.any() else array.real


# --- Unidades: se separan antes de calcular y se ponen al final ---

def _split(values) -> tuple:
    """Matriz o lista, con o sin unidad → (los números, la unidad o None)."""
    if hasattr(values, "units"):          # [1 2; 3 4] [kN]: una unidad para toda la matriz
        numbers, unit = values.magnitude, values.units
    else:                                 # [1, 2] [kN]: la unidad va en cada elemento
        unit = _first_unit(values)
        numbers = values if unit is None else _numbers_in(values, unit)
    # 0 °C no es 0 K: con una escala así, el producto de matrices no tiene sentido.
    if unit is not None and registry().Quantity(0, unit).to_root_units().magnitude != 0:
        raise ValueError(OFFSET_UNIT.format(f"{unit:~P}"))
    return numbers, unit


def _first_unit(values):
    """Unidad del primer elemento que la tenga, en una lista o lista de listas (None si no hay)."""
    if isinstance(values, (list, tuple)):
        return next((u for u in map(_first_unit, values) if u is not None), None)
    return getattr(values, "units", None)


def _numbers_in(values, unit):
    """Números de una lista (o lista de listas) de cantidades, todos en la misma unidad."""
    if isinstance(values, (list, tuple)):
        return [_numbers_in(v, unit) for v in values]
    if not hasattr(values, "units"):
        raise ValueError(MISSING_UNIT)
    if not values.is_compatible_with(unit):
        raise ValueError(MIXED_UNITS.format(f"{unit:~P}", f"{values.units:~P}"))
    return values.to(unit).magnitude


def _join(value, unit):
    """Pone la unidad a un resultado; sin unidad, lo deja como está."""
    return value if unit is None else registry().Quantity(value, unit)


def _solution_unit(unit_a, unit_b) -> tuple:
    """Unidad de x en A·x = b y factor para pasar a ella: N entre kN/m → (m, 0.001)."""
    if unit_a is None and unit_b is None:
        return None, 1
    ureg = registry()
    none = ureg.dimensionless
    q = ureg.Quantity(1, (unit_b or none) / (unit_a or none)).to_reduced_units()
    return (None if q.units == none else q.units), q.magnitude


def linear(A: list[list[complex]], b: list[complex]) -> list[complex]:
    """Sistema lineal A·x = b (numérico, admite complejos y unidades)"""
    import numpy as np

    (A, unit_a), (b, unit_b) = _split(A), _split(b)
    unit, factor = _solution_unit(unit_a, unit_b)
    try:
        solution = np.linalg.solve(_array(A), _array(b).ravel()) * factor
    except np.linalg.LinAlgError:
        raise ValueError(tr("Sistema sin solución única (matriz singular)")) from None
    return [_join(x, unit) for x in solution.tolist()]


def symbolic(eqs: list, unknowns: list) -> list[dict]:
    """Resuelve de forma exacta (cada solución es un dict incógnita: valor)"""
    import sympy as sp

    eqs = [_as_zero(e) for e in _as_list(eqs)]
    return sp.solve(eqs, _as_list(unknowns), dict=True)


def numeric(eqs: list, unknowns: list, guess: list[float]) -> list[complex]:
    """Resuelve de forma numérica desde un punto inicial (no lineales)"""
    import sympy as sp

    eqs = [_as_zero(e) for e in _as_list(eqs)]
    try:
        solution = sp.nsolve(eqs, _as_list(unknowns), _as_list(guess))
    except (ValueError, ZeroDivisionError):
        raise ValueError(tr("No converge: prueba con otro punto inicial")) from None
    return [float(v) if v.is_real else complex(v) for v in solution]


# --- Matrices: Gauss-Jordan a mano y lo demás con SymPy ---

def _exact(A):
    """Matrix de SymPy con fracciones exactas: los decimales (0.5, 1/3 como float) pasan a fracción."""
    import sympy as sp

    return sp.Matrix(A).applyfunc(lambda v: sp.nsimplify(v, rational=True))


def _tidy(value):
    """Deja un elemento en su forma más simple (a + b·i con fracciones si es complejo)."""
    import sympy as sp

    return sp.simplify(value) if value.free_symbols else sp.expand_complex(value)


def _square(A, what: str):
    """Matriz exacta; error si no es cuadrada."""
    M = _exact(A)
    if not M.is_square:
        raise ValueError(tr("{}: la matriz debe ser cuadrada (es {}×{})", what, M.rows, M.cols))
    return M


def _coef(value) -> str:
    """Coeficiente de una operación de filas: 3/2, (1 + 2j)..."""
    text = str(value).replace("**", "^").replace("*I", "j").replace("I", "j").replace("*", "·")
    return f"({text})" if " " in text else text


def _combine(target: int, factor, source: int) -> str:
    """Texto de Fi ← Fi − factor·Fk, con el signo ya resuelto."""
    if factor.is_real and factor < 0:
        sign, factor = "+", -factor
    else:
        sign = "−"
    coef = "" if factor == 1 else f"{_coef(factor)}·"
    return f"{ROW}{target} ← {ROW}{target} {sign} {coef}{ROW}{source}"


def _scale(row: int, pivot) -> str:
    """Texto de Fi ← Fi / pivote (o multiplicada por su inverso si el pivote es una fracción)."""
    if pivot.is_Integer:
        return f"{ROW}{row} ← {ROW}{row} / {pivot}" if pivot > 0 else f"{ROW}{row} ← {ROW}{row} / ({pivot})"
    return f"{ROW}{row} ← {_coef(_tidy(1 / pivot))}·{ROW}{row}"


def _reference(A, b, solution) -> tuple:
    """Solución con NumPy (solve si A es cuadrada, lstsq si no) y error máximo frente a la exacta."""
    import numpy as np

    if A.free_symbols or b.free_symbols:
        return None, None, None
    matrix, rhs = _array(A), _array(b).ravel()
    if A.is_square:
        method, values = "numpy.linalg.solve", np.linalg.solve(matrix, rhs)
    else:
        method, values = "numpy.linalg.lstsq", np.linalg.lstsq(matrix, rhs, rcond=None)[0]
    exact = np.array([complex(v) for v in solution])
    error = float(np.max(np.abs(values - exact)))
    values = values.tolist()
    return method, values, error


def gauss(A: list[list[float]], b: list[float] | None = None) -> SimpleNamespace:
    """Gauss-Jordan paso a paso con fracciones exactas (sin b, solo reduce A)"""
    import sympy as sp

    A, unit_a = _split(A)
    b, unit_b = _split(b)
    unit, scale = _solution_unit(unit_a, unit_b)
    scale = sp.nsimplify(scale, rational=True)
    left = _exact(A)
    cols = left.cols
    M = left
    right = None
    if b is not None:
        right = _exact(b)
        right = right.reshape(len(right), 1)
        if right.rows != left.rows:
            raise ValueError(tr("b tiene {} elementos y A tiene {} filas", right.rows, left.rows))
        M = left.row_join(right)

    start, steps, pivots, row = M, [], [], 0
    for col in range(cols):
        pick = next((r for r in range(row, M.rows) if M[r, col] != 0), None)
        if pick is None:
            continue
        if pick != row:
            M = M.elementary_row_op("n<->m", row1=row, row2=pick)
            steps.append(([f"{ROW}{row + 1} ↔ {ROW}{pick + 1}"], M))
        pivot = M[row, col]
        if pivot != 1:
            M = M.elementary_row_op("n->kn", row=row, k=1 / pivot).applyfunc(_tidy)
            steps.append(([_scale(row + 1, pivot)], M))
        ops = []
        for r in range(M.rows):
            factor = M[r, col]
            if r != row and factor != 0:
                M = M.elementary_row_op("n->n+km", row=r, k=-factor, row2=row).applyfunc(_tidy)
                ops.append(_combine(r + 1, factor, row + 1))
        if ops:
            steps.append((ops, M))
        pivots.append(col)
        row += 1
        if row == M.rows:
            break

    rank = len(pivots)
    result = SimpleNamespace(steps=steps, start=start, rref=M, cols=cols, augmented=b is not None,
                             rank=rank, rank_ab=None, kind=None, solution=None, params=[],
                             ref_name=None, reference=None, error=None,
                             unit_a=unit_a, unit_b=unit_b, unit=unit)
    if b is None:
        return result

    inconsistent = any(M[r, cols] != 0 for r in range(rank, M.rows))
    result.rank_ab = rank + 1 if inconsistent else rank
    if inconsistent:
        result.kind = "incompatible"
        return result

    # Las columnas sin pivote son variables libres: cada una es un parámetro t₁, t₂...
    free = [c for c in range(cols) if c not in pivots]
    params = {c: sp.Symbol(f"t{chr(0x2080 + i + 1)}") for i, c in enumerate(free)}
    solution = [params.get(c) for c in range(cols)]
    for r, c in enumerate(pivots):
        solution[c] = _tidy(scale * M[r, cols] - sum(M[r, f] * params[f] for f in free))
    result.solution = [_join(x, unit) for x in solution]
    result.params = [_join(t, unit) for t in params.values()]
    if free:
        result.kind = "indeterminado"
    else:
        result.kind = "determinado"
        name, values, error = _reference(left, right * scale, solution)
        if name:
            result.ref_name, result.error = name, _join(error, unit)
            result.reference = [_join(x, unit) for x in values]
    return result


def det(A: list[list[float]]):
    """Determinante (exacto)"""
    A, unit = _split(A)
    M = _square(A, "det")
    return _join(M.det(), unit and unit**M.rows)


def inv(A: list[list[float]]):
    """Matriz inversa (exacta)"""
    A, unit = _split(A)
    M = _square(A, "inv")
    if M.det() == 0:
        raise ValueError(tr("La matriz es singular (det = 0): no tiene inversa"))
    return _join(M.inv().applyfunc(_tidy), unit and unit**-1)


def rank(A: list[list[float]]) -> int:
    """Rango de la matriz"""
    return int(_exact(_split(A)[0]).rank())


# Hasta 4×4 los autovalores salen exactos (raíces de un polinomio de grado ≤ 4).
EXACT_EIGEN_SIZE = 4


def eigen(A: list[list[float]]) -> SimpleNamespace:
    """Autovalores con su multiplicidad y autovectores"""
    A, unit = _split(A)
    M = _square(A, "eigen")
    if M.rows <= EXACT_EIGEN_SIZE or M.free_symbols:
        rows = [(_tidy(value), mult, [v.applyfunc(_tidy) for v in vectors])
                for value, mult, vectors in M.eigenvects()]
        return SimpleNamespace(eigen=rows, values=[_join(r[0], unit) for r in rows],
                               exact=True, unit=unit)

    import numpy as np

    values, vectors = np.linalg.eig(_array(M))
    if not values.imag.any():
        values, vectors = values.real, vectors.real
    rows = [(values[i].item(), 1, [vectors[:, i].tolist()]) for i in range(len(values))]
    return SimpleNamespace(eigen=rows, values=[_join(r[0], unit) for r in rows],
                           exact=False, unit=unit)
