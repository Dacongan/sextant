"""Binomial, Poisson, exponencial y ANOVA de un factor.

Las distribuciones se comparan con cuentas exactas hechas aparte, con fracciones. El ANOVA, con los
valores certificados de dos conjuntos de datos del NIST (Statistical Reference Datasets).
"""

import math
from fractions import Fraction

import pytest
from scipy import stats

from sextant.evaluator import evaluate
from sextant.format import format_result, short_result
from sextant.latex import value_latex
from sextant.modules.stats import anova, binomial, exponential, poisson
from sextant.modules.stats_format import latex_result

# https://www.itl.nist.gov/div898/strd/anova/SiRstv.html (resistividad del silicio, 5 instrumentos)
SILICON = [
    [196.3052, 196.1240, 196.1890, 196.2569, 196.3403],
    [196.3042, 196.3825, 196.1669, 196.3257, 196.0422],
    [196.1303, 196.2005, 196.2889, 196.0343, 196.1811],
    [196.2795, 196.1748, 196.1494, 196.1485, 195.9885],
    [196.2119, 196.1051, 196.1850, 196.0052, 196.2090],
]

# https://www.itl.nist.gov/div898/strd/anova/AtmWtAg.html (peso atómico de la plata, 2 instrumentos)
SILVER = [
    [107.8681568, 107.8681465, 107.8681572, 107.8681785, 107.8681446, 107.8681903, 107.8681526,
     107.8681494, 107.8681616, 107.8681587, 107.8681519, 107.8681486, 107.8681419, 107.8681569,
     107.8681508, 107.8681672, 107.8681385, 107.8681518, 107.8681662, 107.8681424, 107.8681360,
     107.8681333, 107.8681610, 107.8681477],
    [107.8681079, 107.8681344, 107.8681513, 107.8681197, 107.8681604, 107.8681385, 107.8681642,
     107.8681365, 107.8681151, 107.8681082, 107.8681517, 107.8681448, 107.8681198, 107.8681482,
     107.8681334, 107.8681609, 107.8681101, 107.8681512, 107.8681469, 107.8681360, 107.8681254,
     107.8681261, 107.8681450, 107.8681368],
]


def test_binomial_by_hand():
    # 5 pruebas con p = 0.3: P(X = 2) = 10·0.09·0.343 = 0.3087
    r = binomial(2, 5, 0.3)
    exact = [math.comb(5, i) * Fraction(3, 10)**i * Fraction(7, 10)**(5 - i) for i in range(6)]
    assert r.density == pytest.approx(0.3087) and r.density == pytest.approx(float(exact[2]))
    assert r.left == pytest.approx(float(sum(exact[:3]))) and r.right == pytest.approx(float(sum(exact[3:])))
    assert r.below == pytest.approx(float(sum(exact[:2]))) and r.at_least == pytest.approx(float(sum(exact[2:])))
    assert (r.mean, r.var) == (pytest.approx(1.5), pytest.approx(1.05))
    assert r.terms == pytest.approx([float(p) for p in exact[:3]])


def test_poisson_by_hand():
    r = poisson(3, 2.5)
    exact = [math.exp(-2.5) * 2.5**i / math.factorial(i) for i in range(4)]
    assert r.density == pytest.approx(exact[3]) and r.left == pytest.approx(sum(exact))
    assert r.right == pytest.approx(1 - sum(exact)) and r.mean == r.var == 2.5


def test_poisson_is_the_limit_of_the_binomial():
    assert binomial(3, 10**6, 2.5e-6).density == pytest.approx(poisson(3, 2.5).density, rel=1e-5)


def test_exponential_by_hand():
    r = exponential(1.5, 2)
    assert r.right == pytest.approx(math.exp(-3)) and r.left == pytest.approx(1 - math.exp(-3))
    assert r.density == pytest.approx(2 * math.exp(-3)) and (r.mean, r.var) == (0.5, 0.25)


def test_exponential_has_no_memory():
    # P(X > 3) = P(X > 1)·P(X > 2)
    assert exponential(3, 0.7).right == pytest.approx(exponential(1, 0.7).right * exponential(2, 0.7).right)


def test_edges():
    assert binomial(0, 4, 0.5).left == pytest.approx(1 / 16) and binomial(0, 4, 0.5).below == 0
    assert binomial(4, 4, 0.5).right == 0 and binomial(4, 4, 0.5).at_least == pytest.approx(1 / 16)
    assert exponential(0, 3).right == 1
    assert "0.025225" in format_result(binomial(500, 1000, 0.5))        # C(1000, 500) no se desborda


@pytest.mark.parametrize("data, between, within, f, digits", [
    (SILICON, 5.11462616e-02, 2.16636560e-01, 1.18046237440255, 1e-8),
    (SILVER, 3.638341875e-09, 1.04951729166667e-08, 15.9467335677930, 1e-6),    # 7 cifras iguales en cada dato
])
def test_anova_certified_by_nist(data, between, within, f, digits):
    r = anova(*data)
    assert r.between == pytest.approx(between, rel=digits)
    assert r.within == pytest.approx(within, rel=digits)
    assert r.value == pytest.approx(f, rel=digits)
    assert r.p == pytest.approx(stats.f_oneway(*data).pvalue, rel=1e-5)


def test_anova_decision_and_different_sizes():
    data = [[5.1, 4.9, 5.3], [5.6, 5.8, 5.5, 5.7], [5.0, 5.2]]
    r = anova(*data)
    assert (r.df1, r.df2, r.n) == (2, 6, 9)
    assert r.value == pytest.approx(stats.f_oneway(*data).statistic)
    assert r.reject and r.value > r.crit
    assert not anova(*SILICON).reject
    assert not anova(*data, alpha=0.0001).reject


def test_two_groups_is_the_t_test():
    # Con dos grupos, F = t² y el p-valor es el mismo.
    one, two = [4.1, 3.9, 4.3, 4.0], [4.4, 4.6, 4.2, 4.5]
    t = stats.ttest_ind(one, two)
    r = anova(one, two)
    assert r.value == pytest.approx(t.statistic**2) and r.p == pytest.approx(t.pvalue)


@pytest.mark.parametrize("text, message", [
    ("binomial(6, 5, 0.3)", "entre 0 y n"), ("binomial(1.5, 5, 0.3)", "entero"), ("binomial(-1, 5, 0.3)", "entero"),
    ("binomial(2, 5, 1.2)", "entre 0 y 1"), ("binomial(2 [m], 5, 0.3)", "sin unidades"),
    ("poisson(2, 0)", "mayor que 0"), ("poisson(x, 2)", "sin unidades"), ("exponencial(-1, 2)", "negativa"),
    ("exponencial(1, -2)", "mayor que 0"), ("anova([1, 2, 3])", "al menos 2 grupos"),
    ("anova([1, 2], [3])", "al menos 2 datos"), ("anova([1, 1], [2, 2])", "no hay variación"),
    ("anova([1, 2], [2, 4], alpha=3)", "entre 0 y 1"),
])
def test_clear_errors(text, message):
    from sextant.sheet import evaluate_sheet

    line = evaluate_sheet(text)[0][0]
    assert line.error and message in line.error


def test_in_the_sheet():
    assert short_result(evaluate("binomial(2, 5, 0.3)", {})) == "P(X = 2) = 0.3087, P(X ≤ 2) = 0.83692 …"
    assert evaluate("exponential(1.5, 2)", {}).right == evaluate("exponencial(1.5, 2)", {}).right
    text = format_result(evaluate("anova([5.1, 4.9, 5.3], [5.6, 5.8, 5.5], [5.0, 5.2, 4.8])", {}))
    assert "F = 10.097 > 5.1433 (α = 0.05): se rechaza H₀" in text


def test_latex_has_the_steps():
    r = binomial(2, 5, 0.3)
    assert value_latex(r) == (r"P(X = 2) = \num{0.3087}", "")
    blocks = latex_result(r)[1]
    assert r"\binom{5}{2} \cdot \num{0.3}^{2} \cdot \num{0.7}^{3}" in blocks[1] and r"\toprule" in blocks[2]
    assert len(latex_result(anova(*SILICON))[1]) == 5
