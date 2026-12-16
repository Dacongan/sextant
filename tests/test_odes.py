import math

import pytest
import sympy as sp

from sextant.format import format_result
from sextant.modules.odes import (
    explicit_euler, explicit_euler_system, heun, implicit_euler, implicit_euler_system,
    midpoint, rk4, rk4_system, solve_ode,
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


# --- Sistemas: y'' + 4y = 0, y(0) = 1, y'(0) = 0 (exacta: cos 2x, −2 sen 2x) ---

OSCILLATOR = "y'' + 4*y = 0"


def test_higher_order_becomes_system():
    r = rk4_system(OSCILLATOR, 0, [1, 0], 0.1, 1)
    assert r.names == ["y1", "y2"] and r.functions == [sp.Symbol("y2"), -4 * sp.Symbol("y1")]
    assert r.change.endswith("y1 = y, y2 = y'")
    assert r.exact == [sp.cos(2 * x), -2 * sp.sin(2 * x)] and r.error_against == "exacta"


def test_rk4_system_oscillator():
    r = rk4_system(OSCILLATOR, 0, [1, 0], 0.1, 1)
    assert len(r.rows) == 11 and len(r.rows[0][3]) == 4
    assert r.rows[-1][2] == pytest.approx([math.cos(2), -2 * math.sin(2)], abs=1e-4)
    assert max(abs(e) for e in r.rows[-1][6]) < 1e-4
    assert r.rows[-1][4] == pytest.approx(r.rows[-1][5], abs=1e-8)   # solve_ivp ≈ exacta


def test_explicit_euler_system_by_hand():
    r = explicit_euler_system(OSCILLATOR, 0, [1, 0], 0.1, 0.2)
    assert r.rows[0][3] == ([0, -4],)                     # k₁ = (y2, −4·y1) en (1, 0)
    assert r.rows[1][2] == pytest.approx([1, -0.4])
    assert r.rows[2][2] == pytest.approx([0.96, -0.8])


def test_implicit_euler_system_stiff():
    # y' = −50y, z' = y − z: el implícito no diverge con h = 0.1.
    r = implicit_euler_system("y' = -50*y, z' = y - z", 0, [1, 0], 0.1, 1)
    assert r.rows[-1][2][0] == pytest.approx((1 / 6)**10)
    assert r.rows[1][2] == pytest.approx([1 / 6, (1 / 6) * 0.1 / 1.1])
    assert r.k_names == [] and r.exact is not None


def test_nonlinear_system_compares_with_solve_ivp():
    r = rk4_system("y' = y - y*z, z' = -z + y*z", 0, [2, 1], 0.5, 1)
    assert r.names == ["y", "z"] and r.exact is None and r.error_against == "solve_ivp"
    assert r.rows[-1][6][1] == pytest.approx(r.rows[-1][2][1] - r.rows[-1][4][1])


def test_system_with_x_as_unknown_uses_t():
    r = rk4_system("x' = v; v' = -x", 0, [1, 0], 0.1, 1)
    assert r.x == t and r.names == ["x", "v"]
    assert r.exact == [sp.cos(t), -sp.sin(t)]


def test_third_order_and_forcing_term():
    r = rk4_system("y''' + y' = 0", 0, [1, 0, 1], 0.1, 0.5)
    assert r.names == ["y1", "y2", "y3"] and r.exact[0] == 2 - sp.cos(x)
    forced = rk4_system("y'' + 0.5*y' + 4*y = sin(x)", 0, [1, 0], 0.1, 1)
    assert forced.exact is not None and not forced.exact[0].atoms(sp.Float)
    assert max(abs(e) for e in forced.rows[-1][6]) < 1e-4


def test_system_errors():
    with pytest.raises(ValueError, match="2 incógnitas .* y 3 valores"):
        rk4_system(OSCILLATOR, 0, [1, 0, 0], 0.1, 1)
    with pytest.raises(ValueError, match="primer orden"):
        rk4_system("y' = z, z'' = -y", 0, [1, 0], 0.1, 1)
    with pytest.raises(ValueError, match="no es ninguna incógnita"):
        rk4_system("y' = a*z, z' = -y", 0, [1, 0], 0.1, 1)
    with pytest.raises(ValueError, match="No hay derivadas"):
        rk4_system("y + 1 = 0", 0, [1], 0.1, 1)
    with pytest.raises(ValueError, match="no permitida"):
        rk4_system("y' = __import__('os')", 0, [1], 0.1, 1)


def test_split_keeps_commas_inside_parentheses():
    r = rk4_system("y' = Max(z, 0), z' = -y", 0, [1, 0], 0.5, 1)
    assert r.names == ["y", "z"]


def test_system_table_text():
    text = format_result(rk4_system(OSCILLATOR, 0, [1, 0], 0.1, 0.3))
    lines = text.splitlines()
    assert lines[0] == "RK4 · sistema de 2 ecuaciones · h = 0.1 · 3 pasos"
    assert lines[1] == "Paso a sistema: y'' + 4*y = 0  →  y1 = y, y2 = y'"
    assert lines[4] == "y1(0) = 1, y2(0) = 0"
    assert lines[5].split() == ["n", "xₙ", "valor", "k₁", "k₂", "k₃", "k₄",
                                "solve_ivp", "exacta", "error"]
    assert lines[6].split()[:4] == ["0", "0", "y1", "1"]
    assert lines[7].split()[:2] == ["y2", "0"]
    assert "Solución exacta: y1 = cos(2*x), y2 = -2*sin(2*x)" in text
