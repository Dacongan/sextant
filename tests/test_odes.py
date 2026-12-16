import math

import pytest
import sympy as sp

from sextant.format import format_result
from sextant.modules.odes import (
    explicit_euler, heun, implicit_euler, midpoint, rk4, solve_ode,
)

x, y, t = sp.symbols("x y t")


def final(result) -> float:
    return result.rows[-1][2]


def error_at(result, n: int) -> float:
    return result.rows[n][6]


# --- y' = y, y(0) = 1, h = 0.1 (exacta: eˣ) ---

def test_explicit_euler_exponential():
    r = explicit_euler(y, 0, 1, 0.1, 1)
    assert len(r.rows) == 11
    assert final(r) == pytest.approx(1.1**10)            # 2.59374
    assert r.rows[0][3] == (1,)                           # k₁ = f(0, 1)
    assert r.exact == sp.exp(x) and r.error_against == "exacta"
    assert error_at(r, 10) == pytest.approx(1.1**10 - math.e)


def test_implicit_euler_exponential():
    r = implicit_euler(y, 0, 1, 0.1, 1)
    assert final(r) == pytest.approx((1 / 0.9)**10)      # 2.86797
    assert r.k_names == [] and r.rows[1][3] == ()


def test_rk4_is_much_more_accurate():
    r = rk4(y, 0, 1, 0.1, 1)
    assert r.rows[1][2] == pytest.approx(1.1051708, abs=1e-7)
    assert len(r.rows[0][3]) == 4
    assert abs(error_at(r, 1)) < 1e-6
    euler_error = abs(error_at(explicit_euler(y, 0, 1, 0.1, 1), 10))
    assert abs(error_at(r, 10)) < euler_error / 1000


def test_solve_ivp_column_matches_exact():
    r = rk4(y, 0, 1, 0.1, 1)
    assert r.rows[-1][4] == pytest.approx(math.e, rel=1e-8)
    assert r.rows[-1][5] == pytest.approx(math.e)


# --- Heun y punto medio no coinciden si f no es lineal: y' = y², y(0) = 1 ---

def test_heun_and_midpoint_one_step():
    assert heun(y**2, 0, 1, 0.1, 0.1).rows[1][2] == pytest.approx(1.1105)
    assert midpoint(y**2, 0, 1, 0.1, 0.1).rows[1][2] == pytest.approx(1.11025)


# --- Rígida: y' = −50y, y(0) = 1, h = 0.1 ---

def test_stiff_explicit_euler_diverges():
    values = [abs(row[2]) for row in explicit_euler(-50 * y, 0, 1, 0.1, 1).rows]
    assert values == sorted(values) and values[-1] == pytest.approx(4**10)


def test_stiff_implicit_euler_goes_to_zero():
    values = [row[2] for row in implicit_euler(-50 * y, 0, 1, 0.1, 1).rows]
    assert all(0 < b < a for a, b in zip(values, values[1:]))
    assert values[-1] == pytest.approx((1 / 6)**10)


# --- Sin solución exacta, otra variable independiente y errores ---

def test_without_exact_solution_compares_with_solve_ivp():
    r = rk4(sp.sin(x * y), 0, 1, 0.5, 1)
    assert r.exact is None and r.error_against == "solve_ivp"
    assert error_at(r, 2) == pytest.approx(r.rows[2][2] - r.rows[2][4])


def test_independent_variable_t():
    r = rk4(-2 * t * y, 0, 1, 0.5, 1)
    assert r.x == t and r.exact == sp.exp(-t**2)


def test_bad_steps():
    with pytest.raises(ValueError, match="partes iguales"):
        rk4(y, 0, 1, 0.3, 1)
    with pytest.raises(ValueError, match="h > 0"):
        rk4(y, 0, 1, -0.1, 1)
    with pytest.raises(ValueError, match="una variable más"):
        rk4(x + t + y, 0, 1, 0.1, 1)


def test_table_text():
    text = format_result(rk4(y, 0, 1, 0.1, 0.3))
    lines = text.splitlines()
    assert lines[0] == "RK4 · y' = y · y(0) = 1 · h = 0.1 · 3 pasos"
    assert lines[1].split() == ["n", "xₙ", "yₙ", "k₁", "k₂", "k₃", "k₄", "solve_ivp", "exacta", "error"]
    assert "Solución exacta: y = exp(x)" in text
    assert "error frente a exacta" in text
    assert "se compara con solve_ivp" in format_result(rk4(sp.sin(x * y), 0, 1, 0.5, 1))


# --- dsolve ---

def test_solve_ode_second_order_with_conditions():
    yf = sp.Function("y")
    assert solve_ode("y'' + 4*y = 0", "y(0)=1, y'(0)=0") == sp.Eq(yf(x), sp.cos(2 * x))


def test_solve_ode_general_solution_and_variable_t():
    yf, C1 = sp.Function("y"), sp.Symbol("C1")
    assert solve_ode("y' = y") == sp.Eq(yf(x), C1 * sp.exp(x))
    assert solve_ode("y' = t") == sp.Eq(yf(t), C1 + t**2 / 2)


def test_solve_ode_bad_input():
    with pytest.raises(ValueError, match="Condición no válida"):
        solve_ode("y' = y", "y0 = 1")
    with pytest.raises(ValueError, match="no permitida"):
        solve_ode("__import__('os')")
