"""Sistemas de ecuaciones y matrices: Gauss-Jordan paso a paso (a mano, con fracciones
exactas), lineales (NumPy), simbólicos y numéricos (SymPy), det, inversa, rango y autovalores.
"""

from types import SimpleNamespace

CATEGORY = "Sistemas"
CATEGORY_ORDER = 40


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


def linear(A: list[list[complex]], b: list[complex]) -> list[complex]:
    """Sistema lineal A·x = b (numérico, admite complejos)"""
    import numpy as np

    try:
        return np.linalg.solve(_array(A), _array(b).ravel()).tolist()
    except np.linalg.LinAlgError:
        raise ValueError("Sistema sin solución única (matriz singular)") from None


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
        raise ValueError("No converge: prueba con otro punto inicial") from None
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
        raise ValueError(f"{what}: la matriz debe ser cuadrada (es {M.rows}×{M.cols})")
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
    return f"F{target} ← F{target} {sign} {coef}F{source}"


def _scale(row: int, pivot) -> str:
    """Texto de Fi ← Fi / pivote (o multiplicada por su inverso si el pivote es una fracción)."""
    if pivot.is_Integer:
        return f"F{row} ← F{row} / {pivot}" if pivot > 0 else f"F{row} ← F{row} / ({pivot})"
    return f"F{row} ← {_coef(_tidy(1 / pivot))}·F{row}"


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

    left = _exact(A)
    cols = left.cols
    M = left
    right = None
    if b is not None:
        right = _exact(b)
        right = right.reshape(len(right), 1)
        if right.rows != left.rows:
            raise ValueError(f"b tiene {right.rows} elementos y A tiene {left.rows} filas")
        M = left.row_join(right)

    start, steps, pivots, row = M, [], [], 0
    for col in range(cols):
        pick = next((r for r in range(row, M.rows) if M[r, col] != 0), None)
        if pick is None:
            continue
        if pick != row:
            M = M.elementary_row_op("n<->m", row1=row, row2=pick)
            steps.append(([f"F{row + 1} ↔ F{pick + 1}"], M))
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
                             ref_name=None, reference=None, error=None)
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
        solution[c] = _tidy(M[r, cols] - sum(M[r, f] * params[f] for f in free))
    result.solution = solution
    result.params = list(params.values())
    if free:
        result.kind = "indeterminado"
    else:
        result.kind = "determinado"
        result.ref_name, result.reference, result.error = _reference(left, right, solution)
    return result


def det(A: list[list[float]]):
    """Determinante (exacto)"""
    return _square(A, "det").det()


def inv(A: list[list[float]]):
    """Matriz inversa (exacta)"""
    M = _square(A, "inv")
    if M.det() == 0:
        raise ValueError("La matriz es singular (det = 0): no tiene inversa")
    return M.inv().applyfunc(_tidy)


def rank(A: list[list[float]]) -> int:
    """Rango de la matriz"""
    return int(_exact(A).rank())


# Hasta 4×4 los autovalores salen exactos (raíces de un polinomio de grado ≤ 4).
EXACT_EIGEN_SIZE = 4


def eigen(A: list[list[float]]) -> SimpleNamespace:
    """Autovalores con su multiplicidad y autovectores"""
    M = _square(A, "eigen")
    if M.rows <= EXACT_EIGEN_SIZE or M.free_symbols:
        rows = [(_tidy(value), mult, [v.applyfunc(_tidy) for v in vectors])
                for value, mult, vectors in M.eigenvects()]
        return SimpleNamespace(eigen=rows, values=[r[0] for r in rows], exact=True)

    import numpy as np

    values, vectors = np.linalg.eig(_array(M))
    if not values.imag.any():
        values, vectors = values.real, vectors.real
    rows = [(values[i].item(), 1, [vectors[:, i].tolist()]) for i in range(len(values))]
    return SimpleNamespace(eigen=rows, values=[r[0] for r in rows], exact=False)
