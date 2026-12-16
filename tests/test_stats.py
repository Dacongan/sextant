import subprocess
import sys

import pytest
import sympy as sp
from scipy import stats as sps

from sextant.format import format_result, short_result
# Como módulo: sus funciones test_mean… no deben confundirse con tests de pytest.
from sextant.modules import stats as st

DATA = [10.2, 9.8, 10.5, 10.1, 9.9, 10.4, 10.3, 10.0, 9.7, 10.6]
OTHER = [9.6, 9.9, 9.5, 10.0, 9.4, 9.8, 9.7]


# --- Distribuciones (valores de tabla) ---

def test_normal_table_values():
    r = st.normal(1.96)
    assert r.left == pytest.approx(0.9750, abs=1e-4)
    assert r.right == pytest.approx(0.0250, abs=1e-4)
    assert r.both == pytest.approx(0.0500, abs=1e-4)
    assert r.density == pytest.approx(0.05844, abs=1e-5)
    assert st.normal(-1).left == pytest.approx(0.1587, abs=1e-4)


def test_normal_with_mean_and_sigma():
    assert st.normal(110, mu=100, sigma=5).left == pytest.approx(0.9772, abs=1e-4)
    assert st.zq(0.9772, mu=100, sigma=5) == pytest.approx(110, abs=0.01)


def test_quantiles_table_values():
    assert st.zq(0.975) == pytest.approx(1.960, abs=1e-3)
    assert st.zq(0.95) == pytest.approx(1.645, abs=1e-3)
    assert st.tq(0.975, 10) == pytest.approx(2.228, abs=1e-3)
    assert st.tq(0.95, 5) == pytest.approx(2.015, abs=1e-3)
    assert st.chi2q(0.95, 10) == pytest.approx(18.307, abs=1e-3)
    assert st.chi2q(0.05, 10) == pytest.approx(3.940, abs=1e-3)
    assert st.fq(0.95, 5, 10) == pytest.approx(3.326, abs=1e-3)


def test_direct_and_inverse_agree():
    assert st.t_dist(2.228, 10).right == pytest.approx(0.025, abs=1e-4)
    assert st.chi2(18.307, 10).right == pytest.approx(0.05, abs=1e-4)
    assert st.f_dist(3.326, 5, 10).right == pytest.approx(0.05, abs=1e-4)


def test_quantile_rejects_bad_probability():
    with pytest.raises(ValueError, match="entre 0 y 1"):
        st.zq(1.5)


# --- Descriptiva y datos ---

def test_describe_matches_numpy():
    import numpy as np

    r = st.describe(DATA)
    assert r.n == 10
    assert r.mean == pytest.approx(np.mean(DATA))
    assert r.s == pytest.approx(np.std(DATA, ddof=1))
    assert r.var == pytest.approx(np.var(DATA, ddof=1))
    assert r.median == pytest.approx(10.15)
    assert (r.min, r.max) == (9.7, 10.6)


def test_data_from_sheet_row_and_column():
    assert st.describe(sp.Matrix([DATA])).mean == pytest.approx(10.15)
    assert st.describe(sp.Matrix(DATA)).mean == pytest.approx(10.15)


def test_data_errors():
    with pytest.raises(ValueError, match="fila o una columna"):
        st.describe(sp.Matrix([[1, 2], [3, 4]]))
    with pytest.raises(ValueError, match="al menos 2"):
        st.describe([1])
    with pytest.raises(ValueError, match="resumen"):
        st.ci_mean()
    with pytest.raises(ValueError, match="resumen"):
        st.ci_variance(s=2)


# --- Intervalos de confianza ---

def test_ci_mean_known_sigma():
    # x̄ = 64.46, σ = 1, n = 10, 95 % → 64.46 ± 0.62 (Montgomery, ej. 8-1)
    r = st.ci_mean(mean=64.46, s=1, n=10, sigma=1)
    assert (r.low, r.high) == pytest.approx((63.84, 65.08), abs=0.01)
    assert r.crit == pytest.approx(1.96, abs=1e-3)


def test_ci_mean_t_matches_scipy():
    r = st.ci_mean(DATA, conf=0.99)
    low, high = sps.t.interval(0.99, len(DATA) - 1, loc=sps.tmean(DATA), scale=sps.sem(DATA))
    assert (r.low, r.high) == pytest.approx((low, high))
    summary = st.ci_mean(mean=r.estimate, s=st.describe(DATA).s, n=10, conf=0.99)
    assert (summary.low, summary.high) == pytest.approx((low, high))


def test_ci_proportion():
    # 10 defectuosas de 85, 95 % → [0.049, 0.186]
    r = st.ci_proportion(10, 85)
    assert (r.low, r.high) == pytest.approx((0.04915, 0.18614), abs=1e-4)
    assert r.note == ""
    assert "no es fiable" in st.ci_proportion(2, 20).note


def test_ci_variance():
    # s² = 0.0153, n = 20, 95 %: (19·s²/χ²₀.₉₇₅, 19·s²/χ²₀.₀₂₅)
    r = st.ci_variance(s=0.0153 ** 0.5, n=20)
    assert r.low == pytest.approx(19 * 0.0153 / 32.852, rel=1e-3)
    assert r.high == pytest.approx(19 * 0.0153 / 8.907, rel=1e-3)
    assert r.sigma_high == pytest.approx(r.high ** 0.5)


# --- Contrastes ---

@pytest.mark.parametrize("alt", ["two-sided", "less", "greater"])
def test_test_mean_matches_scipy(alt):
    r = st.test_mean(DATA, mu0=10, alt=alt)
    ref = sps.ttest_1samp(DATA, 10, alternative=alt)
    assert r.value == pytest.approx(ref.statistic)
    assert r.p == pytest.approx(ref.pvalue)


def test_test_mean_known_sigma():
    # Velocidad de combustión: μ₀ = 50, σ = 2, n = 25, x̄ = 51.3 → z = 3.25, p = 0.0012
    r = st.test_mean(mu0=50, sigma=2, mean=51.3, s=2, n=25)
    assert r.value == pytest.approx(3.25)
    assert r.p == pytest.approx(0.0012, abs=1e-4)
    assert r.reject
    assert r.crit == pytest.approx((-1.96, 1.96), abs=1e-3)


def test_test_mean_symbols_for_alternative():
    assert st.test_mean(DATA, mu0=10, alt="<").h1 == "μ < 10"
    assert st.test_mean(DATA, mu0=10, alt="≠").alt == "two-sided"
    with pytest.raises(ValueError, match="alt debe ser"):
        st.test_mean(DATA, alt="bilateral")


def test_test_proportion():
    # 4 de 200, p₀ = 0.05, H₁: p < 0.05 → z = -1.95, p = 0.0256
    r = st.test_proportion(4, 200, 0.05, alt="less")
    assert r.value == pytest.approx(-1.95, abs=0.01)
    assert r.p == pytest.approx(0.0256, abs=1e-3)
    assert r.reject


def test_test_variance():
    # s² = 0.0153, n = 20, σ₀² = 0.01, H₁: σ² > 0.01 → χ² = 29.07 < 30.14: no se rechaza
    r = st.test_variance(var0=0.01, alt="greater", s=0.0153 ** 0.5, n=20)
    assert r.value == pytest.approx(29.07)
    assert r.crit[1] == pytest.approx(30.144, abs=1e-3)
    assert not r.reject


@pytest.mark.parametrize("equal_var", [True, False])
@pytest.mark.parametrize("alt", ["two-sided", "greater"])
def test_test_two_means_matches_scipy(equal_var, alt):
    r = st.test_two_means(DATA, OTHER, alt=alt, equal_var=equal_var)
    ref = sps.ttest_ind(DATA, OTHER, equal_var=equal_var, alternative=alt)
    assert r.value == pytest.approx(ref.statistic)
    assert r.p == pytest.approx(ref.pvalue)


def test_test_two_means_from_summaries():
    a, b = st.describe(DATA), st.describe(OTHER)
    r = st.test_two_means(mean1=a.mean, s1=a.s, n1=a.n, mean2=b.mean, s2=b.s, n2=b.n)
    assert r.value == pytest.approx(sps.ttest_ind(DATA, OTHER).statistic)


def test_test_two_variances():
    r = st.test_two_variances(DATA, OTHER)
    a, b = st.describe(DATA), st.describe(OTHER)
    assert r.value == pytest.approx(a.var / b.var)
    dist = sps.f(9, 6)
    assert r.p == pytest.approx(2 * min(dist.cdf(r.value), dist.sf(r.value)))


# --- Formato ---

def test_format_probability():
    text = format_result(st.normal(1.96))
    assert text.splitlines()[0] == "P(Z ≤ 1.96) = 0.975"
    assert "P(Z > 1.96)" in text and "densidad" in text


def test_format_interval_and_describe():
    assert short_result(st.ci_mean(mean=64.46, s=1, n=10, sigma=1)) == \
        "μ ∈ [63.84, 65.08]  (95 %) …"
    assert format_result(st.describe(DATA)).startswith("x̄ = 10.15, s = 0.30277 (n = 10)")
    assert "σ ∈" in format_result(st.ci_variance(DATA))


def test_format_test_regions():
    text = format_result(st.test_mean(DATA, mu0=10))
    assert text.splitlines()[0] == "t = 1.5667, p = 0.15163: no se rechaza H₀"
    assert "|t| > 2.2622" in text
    assert "χ² > 30.144" in format_result(st.test_variance(var0=0.01, alt=">",
                                                           s=0.0153 ** 0.5, n=20))
    assert "F < " in format_result(st.test_two_variances(DATA, OTHER))


def test_import_is_lazy():
    code = (
        "import sys\n"
        "import sextant.modules.stats\n"
        "assert 'scipy' not in sys.modules and 'numpy' not in sys.modules\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
