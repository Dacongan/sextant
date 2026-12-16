"""Sistemas de ecuaciones: lineales (NumPy), simbólicos y numéricos (SymPy)."""

TAB_NAME = "Sistemas"
TAB_ORDER = 20


def _as_list(value) -> list:
    """Permite pasar una sola ecuación o incógnita sin meterla en una lista."""
    return list(value) if isinstance(value, (list, tuple)) else [value]


def _as_zero(eq):
    """Eq(a, b) → a - b; una expresión se toma como expr = 0."""
    import sympy as sp

    return eq.lhs - eq.rhs if isinstance(eq, sp.Equality) else eq


def linear(A: list[list[complex]], b: list[complex]) -> list[complex]:
    """Sistema lineal A·x = b (numérico, admite complejos)"""
    import numpy as np

    try:
        return np.linalg.solve(np.array(A), np.array(b)).tolist()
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
