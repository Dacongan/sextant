"""Laplace directa e inversa.

Los pares de la tabla son los de la DLMF del NIST, tabla 1.14.4 (https://dlmf.nist.gov/1.14.T4).
Los demás casos se comparan con la definición, integrando con mpmath.
"""

import mpmath
import pytest
import sympy as sp

from sextant.evaluator import evaluate
from sextant.format import format_result, short_result
from sextant.latex import value_latex
from sextant.modules.laplace import inverse, laplace

t, s = sp.symbols("t s")
a, b = sp.symbols("a b", positive=True)

DLMF = [
    ("1", "1/s"), ("t^3/6", "1/s^4"), ("1/sqrt(pi*t)", "1/sqrt(s)"), ("exp(-a*t)", "1/(s + a)"),
    ("t^2*exp(-a*t)/2", "1/(s + a)^3"), ("(exp(-a*t) - exp(-b*t))/(b - a)", "1/((s + a)*(s + b))"),
    ("sin(a*t)", "a/(s^2 + a^2)"), ("cos(a*t)", "s/(s^2 + a^2)"), ("sinh(a*t)", "a/(s^2 - a^2)"),
    ("cosh(a*t)", "s/(s^2 - a^2)"), ("t*sin(a*t)", "2*a*s/(s^2 + a^2)^2"),
    ("t*cos(a*t)", "(s^2 - a^2)/(s^2 + a^2)^2"),
]


def same(one, other) -> bool:
    """True si las dos expresiones valen lo mismo en varios puntos."""
    difference = sp.sympify(one) - sp.sympify(other)
    points = [{t: sp.Rational(3, 7), s: 9, a: 2, b: 5}, {t: sp.Rational(17, 5), s: 13, a: sp.Rational(1, 3), b: 4}]
    return all(abs(complex(difference.subs(point).evalf(30))) < 1e-12 for point in points)


def expression(text: str):
    return sp.sympify(text.replace("^", "**"), locals={"t": t, "s": s, "a": a, "b": b})


@pytest.mark.parametrize("f, F", DLMF)
def test_dlmf_table(f, F):
    assert same(laplace(f).F, expression(F))


@pytest.mark.parametrize("f, F", [pair for pair in DLMF if "sqrt" not in pair[0]])
def test_dlmf_table_backwards(f, F):
    assert same(inverse(F).f, expression(f))


def test_definition_of_the_rest():
    # F(9) = ∫ f(t)·e^(−9t) dt, con mpmath.
    for text, f, cuts in [
        ("t*exp(-t)*sin(2*t)", lambda x: x * mpmath.exp(-x) * mpmath.sin(2 * x), [0, mpmath.inf]),
        ("sin(2*t)*cos(3*t)", lambda x: mpmath.sin(2 * x) * mpmath.cos(3 * x), [0, mpmath.inf]),
        ("sin(3*t + 1)", lambda x: mpmath.sin(3 * x + 1), [0, mpmath.inf]),
        ("t^2*u(t - 0.5)", lambda x: x**2 if x > 0.5 else 0, [0, 0.5, mpmath.inf]),
        ("u(t - 1) - u(t - 3)", lambda x: 1 if 1 < x < 3 else 0, [0, 1, 3, 4]),
        ("exp(2*t)*u(t + 1)", lambda x: mpmath.exp(2 * x), [0, mpmath.inf]),
    ]:
        exact = mpmath.quad(lambda x: f(x) * mpmath.exp(-9 * x), cuts)
        assert float(laplace(text).F.subs(s, 9)) == pytest.approx(float(exact), rel=1e-9), text


def test_a_step_times_t_and_a_sine_does_not_hang():
    # ∫ de 1 a ∞ de t·sin(3t)·e^(−4t): SymPy se atasca si se le da con el escalón.
    exact = mpmath.quad(lambda x: x * mpmath.sin(3 * x) * mpmath.exp(-4 * x), [1, 2, 4, mpmath.inf])
    assert float(laplace("t*sin(3*t)*u(t - 1)").F.subs(s, 4)) == pytest.approx(float(exact), rel=1e-9)
    assert same(laplace("(t - 1)*sin(3*t - 3)*u(t - 1)").rows[0].base, 6 * s / (s**2 + 9)**2)
    assert same(laplace("t*u(t - 1)*u(t - 3)").F, laplace("t*u(t - 3)").F)


def test_steps_add_up_to_the_result():
    r = laplace("3*t^2 - 5 + exp(-2*t)*sin(3*t) + (t - 1)*u(t - 1) + 2*delta(t - 4)")
    assert sorted(row.rule for row in r.rows) == ["delay", "impulse", "one", "power", "shift"]
    assert same(sum(row.term for row in r.rows).subs(t, 2), r.f.subs(t, 2))
    assert same(sum(row.F for row in r.rows), r.F)
    assert r.limit == 0


def test_where_it_converges():
    assert laplace("exp(-3*t)").limit == -3
    assert laplace("cosh(2*t) + exp(-t)").limit == 2
    assert laplace("delta(t - 1)").limit == -sp.oo


def test_partial_fractions():
    # (s + 3)/((s + 1)(s + 2)²) = 2/(s + 1) − 2/(s + 2) − 1/(s + 2)²: a mano, tapando cada raíz.
    r = inverse((s + 3) / ((s + 1) * (s + 2)**2))
    assert {row.part for row in r.rows} == {2 / (s + 1), -2 / (s + 2), -1 / (s + 2)**2}
    assert same(r.f, 2 * sp.exp(-t) - 2 * sp.exp(-2 * t) - t * sp.exp(-2 * t))


def test_complex_roots_complete_the_square():
    # (2s + 7)/(s² + 4s + 13) = [2(s + 2) + 3]/((s + 2)² + 3²)
    r = inverse((2 * s + 7) / (s**2 + 4 * s + 13))
    assert [row.rule for row in r.rows] == ["pair"]
    assert same(r.f, sp.exp(-2 * t) * (2 * sp.cos(3 * t) + sp.sin(3 * t)))


def test_repeated_complex_roots():
    # Con ω = √31/2, y con un parámetro. La primera se compara con la definición.
    r = inverse("(s + 2)/(s^2 + s + 8)^3")
    F = mpmath.quad(lambda x: float(r.f.subs(t, x)) * mpmath.exp(-9 * x), [0, 1, 3, 6])
    assert float(F) == pytest.approx(11 / 98**3, rel=1e-9)
    assert same(inverse("1/(2*s^2 + 2*a^2)^2").f, (sp.sin(a * t) - a * t * sp.cos(a * t)) / (8 * a**3))


def test_repeated_roots_with_a_square_root():
    r = inverse("1/(s^2 - 3)^2")
    assert same(r.f, (sp.sqrt(3) * t * sp.cosh(sp.sqrt(3) * t) - sp.sinh(sp.sqrt(3) * t)) / (6 * sp.sqrt(3)))


def test_delay_and_impulse():
    r = inverse("(1 - exp(-2*s))/s^2 + s/(s + 1)")
    assert r.delayed
    for x, value in [(1, 1 - 0.36787944117), (5, 2 - 0.00673794700)]:       # t − (t − 2)·u(t − 2) − e⁻ᵗ
        assert float(r.f.subs(t, x)) == pytest.approx(value)
    assert r.f.has(sp.DiracDelta)


def test_roots_without_exact_form():
    # s³ + s + 1: raíz real −0.6823278 (la única de x³ + x + 1).
    r = inverse(1 / (s**3 + s + 1))
    assert "0.68233" in format_result(r)
    F = mpmath.quad(lambda x: float(r.f.subs(t, x)) * mpmath.exp(-9 * x), [0, 1, 3, 6])
    assert float(F) == pytest.approx(1 / (729 + 9 + 1), rel=1e-9)


def test_there_and_back():
    for f in ("t^2*exp(-3*t)", "exp(-0.5*t)*cos(1.5*t) + 2", "sinh(t) - t", "(t - 2)*exp(-t)*u(t - 2)"):
        r = laplace(f)
        assert same(inverse(r).f, r.f), f


@pytest.mark.parametrize("function, value, message", [
    (laplace, "exp(t^2)", "no tiene transformada"), (laplace, "1/t", "no tiene transformada"),
    (laplace, "x + 1 +", "No se entiende"), (laplace, sp.Symbol("x"), "aparece x"), (laplace, "s*t", "aparece s"),
    (laplace, "__name__", "no permitida"), (laplace, [1, 2], "Escribe una función de t"),
    (inverse, s**2 / (s + 1), "mayor grado"), (inverse, "exp(2*s)/s", "antes de t = 0"),
    (inverse, "log(s)", "cociente de polinomios"), (inverse, "1/(s^2 + a*s + b)", "da un valor"),
    (inverse, "1/(s^5 + s + 3)^2", "No se pueden hallar las raíces"),
])
def test_clear_errors(function, value, message):
    with pytest.raises(ValueError, match=message):
        function(value)


def test_units_are_not_admitted():
    from sextant.modules.units import registry

    with pytest.raises(ValueError, match="sin unidades"):
        laplace(registry().Quantity(3, "volt"))


def test_in_the_sheet():
    session = {}
    F = evaluate("F = laplace(exp(-2*t)*sin(3*t))", session)
    assert short_result(F) == "F(s) = 3/(s² + 4·s + 13) …"
    assert same(evaluate("laplace_inversa(F.F/s)", session).F, 3 / (s * (s**2 + 4 * s + 13)))
    assert same(evaluate("inverse_laplace(F).f", session), sp.exp(-2 * t) * sp.sin(3 * t))


def test_decimals_stay_decimals():
    text = format_result(inverse(1 / (s**2 + sp.Float(0.5) * s + 4)))
    assert "0.50395·exp(-0.25·t)·sin(1.9843·t)" in text and "sqrt" not in text


def test_latex():
    assert r"\frac{e^{- 2 s}}{s}" in value_latex(laplace("u(t - 2) + t"))[0]
    from sextant.modules.laplace_format import latex_result

    blocks = latex_result(laplace("u(t - 2) + t"))[1]
    assert r"u\left(t - 2\right)" in blocks[1] and r"\toprule" in blocks[1] and len(blocks) == 3
