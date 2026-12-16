import math

import pytest
import sympy as sp

from sextant.format import format_result
from sextant.modules.calculus import (
    antiderivative, definite, derivative, limit_at, simpson, simpson38, trapezoid,
)

x, t = sp.symbols("x t")


# --- Simbólico ---

def test_antiderivative():
    assert antiderivative(x**2) == x**3 / 3
    assert antiderivative(sp.cos(t)) == sp.sin(t)  # la única variable de la expresión


def test_antiderivative_without_elementary_primitive():
    with pytest.raises(ValueError, match="primitiva"):
        antiderivative(x**x)


def test_definite_exact():
    r = definite(x**2, 0, 1)
    assert r.exact == sp.Rational(1, 3) and r.warning is None
    assert format_result(r) == "∫ x**2 dx de 0 a 1\n1/3\n≈ 0.33333"


def test_definite_improper():
    r = definite(sp.exp(-x**2), 0, sp.oo)
    assert r.exact == sp.sqrt(sp.pi) / 2
    assert r.value == pytest.approx(0.886226925)
    assert definite(sp.exp(-x), 0, math.inf).exact == 1  # inf de Python vale como oo


def test_definite_divergent():
    r = definite(1 / x, 1, sp.oo)
    assert r.exact == sp.oo and r.value == math.inf
    assert "(la integral diverge)" in format_result(r)


def test_definite_falls_back_to_quad():
    r = definite(x**x, 0, 1)
    assert r.exact is None
    assert r.value == pytest.approx(0.7834305107, abs=1e-9)
    assert "numérico" in r.warning
    assert "Aviso" in format_result(r)


def test_definite_with_free_parameter_and_no_primitive():
    a = sp.Symbol("a")
    with pytest.raises(ValueError, match="valor numérico a a"):
        definite(x**(a * x), 0, 1, x)


def test_derivative():
    assert derivative(x**3, n=2) == 6 * x
    assert derivative(sp.sin(x)) == sp.cos(x)
    with pytest.raises(ValueError):
        derivative(x**3, n=0)


def test_limits():
    assert limit_at(sp.sin(x) / x, 0) == 1
    assert limit_at(1 / x, 0, side="+") == sp.oo
    assert limit_at(1 / x, sp.oo) == 0
    with pytest.raises(ValueError, match="laterales"):
        limit_at(1 / x, 0)
    with pytest.raises(ValueError, match="laterales"):
        limit_at(sp.Abs(x) / x, 0)


# --- Reglas de integración ---

def test_trapezoid_table():
    r = trapezoid(x**2, 0, 1, 4)
    assert [row[3] for row in r.rows] == [1, 2, 2, 2, 1]
    assert r.sum == pytest.approx(2.75)
    assert r.value == pytest.approx(0.34375)
    assert r.reference == pytest.approx(1 / 3)
    assert r.error == pytest.approx(0.34375 - 1 / 3)


def test_trapezoid_with_step_instead_of_n():
    assert trapezoid(x**2, 0, 1, h=0.25).value == pytest.approx(0.34375)
    with pytest.raises(ValueError, match="partes iguales"):
        trapezoid(x**2, 0, 1, h=0.3)


def test_simpson_sine():
    r = simpson(sp.sin(x), 0, sp.pi, 4)
    assert [row[3] for row in r.rows] == [1, 4, 2, 4, 1]
    assert r.value == pytest.approx(2.0045598, abs=1e-7)
    assert r.reference == pytest.approx(2)


def test_simpson_is_exact_for_cubics():
    assert simpson(x**3, 0, 2, 2).value == pytest.approx(4)
    assert simpson38(x**3, 0, 3, 3).value == pytest.approx(20.25)


def test_simpson38_multipliers():
    assert [row[3] for row in simpson38(x, 0, 6, 6).rows] == [1, 3, 3, 2, 3, 3, 1]


def test_wrong_number_of_intervals():
    with pytest.raises(ValueError, match="par"):
        simpson(x**2, 0, 1, 5)
    with pytest.raises(ValueError, match="múltiplo de 3"):
        simpson38(x**2, 0, 1, 4)
    with pytest.raises(ValueError, match="6 valores = 5 intervalos"):
        simpson([1, 2, 3, 4, 5, 6], h=1)


def test_rules_with_tabulated_values():
    r = trapezoid([1, 2, 3], h=1)
    assert r.value == pytest.approx(4)
    assert r.reference is None and r.error is None
    assert simpson([1, 2, 3], h=1).value == pytest.approx(4)
    assert simpson38([0, 1, 8, 27], h=1).value == pytest.approx(20.25)  # x³ de 0 a 3
    assert [row[1] for row in trapezoid([1, 2, 3], a=10, h=0.5).rows] == [10, 10.5, 11]
    with pytest.raises(ValueError, match="paso h"):
        trapezoid([1, 2, 3])


def test_rule_needs_n_or_h():
    with pytest.raises(ValueError, match="n o el paso h"):
        trapezoid(x**2, 0, 1)
    with pytest.raises(ValueError, match="n o el paso h"):
        trapezoid(x**2, 0, 1, 4, 0.25)


def test_rule_text():
    text = format_result(simpson(sp.sin(x), 0, sp.pi, 4))
    lines = text.splitlines()
    assert lines[0] == "Simpson 1/3 · n = 4 · h = 0.7854"
    assert lines[1].split() == ["i", "xᵢ", "f(xᵢ)", "mult.", "producto"]
    assert "resultado = h/3 · Σ = 2.0046" in text
    assert "quad = 2   error = 0.0045598" in text
    assert "no hay valor de referencia" in format_result(trapezoid([1, 2, 3], h=1))
