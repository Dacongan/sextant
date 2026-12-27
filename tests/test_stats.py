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


# --- Ajustes por mínimos cuadrados ---

FX = [1, 2, 3, 4, 5]
FY = [2.1, 3.9, 6.2, 7.8, 10.1]


def test_fit_linear_matches_class_formulas():
    import numpy as np

    r = st.fit_linear(FX, FY)
    x, y, n = np.array(FX), np.array(FY), len(FX)
    sxx, sxy = np.sum((x - x.mean()) ** 2), np.sum((x - x.mean()) * (y - y.mean()))
    m = sxy / sxx
    b = y.mean() - m * x.mean()
    s = np.sqrt(np.sum((y - m * x - b) ** 2) / (n - 2))
    (_, m_fit, se_m, low, high), (_, b_fit, se_b, _, _) = r.params
    assert m_fit == pytest.approx(m) and b_fit == pytest.approx(b)
    assert se_m == pytest.approx(s / np.sqrt(sxx))
    assert se_b == pytest.approx(s * np.sqrt(1 / n + x.mean() ** 2 / sxx))
    t = sps.t.ppf(0.975, n - 2)
    assert (low, high) == pytest.approx((m - t * se_m, m + t * se_m))
    assert r.s == pytest.approx(s)
    assert r.r2 == pytest.approx(r.r**2)
    assert r.equation == "y = 1.99*x + 0.05"


def test_fit_accepts_sheet_columns_and_two_column_matrix():
    rows = sp.Matrix([[x, y] for x, y in zip(FX, FY)])
    by_columns = st.fit_linear(sp.Matrix(FX), sp.Matrix(FY).T)
    pasted = st.fit_linear(rows)
    for got, expected in zip(pasted.params, by_columns.params):
        assert got[1:] == pytest.approx(expected[1:])


def test_fit_poly_recovers_parabola_and_matches_linear():
    xs = [0, 1, 2, 3, 4, 5]
    r = st.fit_poly(xs, [2 - 3 * x + 0.5 * x**2 for x in xs], degree=2)
    assert [p[1] for p in r.params] == pytest.approx([2, -3, 0.5])
    assert r.r2 == pytest.approx(1)
    line = st.fit_poly(FX, FY, degree=1)
    linear = st.fit_linear(FX, FY)
    assert line.params[1][1:] == pytest.approx(linear.params[0][1:])   # a1 = m, con su error


def test_fit_exp_and_power_recover_parameters():
    from math import exp

    xs = [0.5, 1, 1.5, 2, 2.5]
    r = st.fit_exp(xs, [3 * exp(0.7 * x) for x in xs])
    assert [p[1] for p in r.params] == pytest.approx([3, 0.7])
    assert "linealizado" in r.note
    p = st.fit_power(xs, [4 * x**-1.5 for x in xs])
    assert [q[1] for q in p.params] == pytest.approx([4, -1.5])
    a, value, _, low, high = p.params[0]
    assert low <= value <= high


def test_fit_curve_three_parameters():
    import numpy as np

    xs = np.linspace(0, 5, 12)
    ys = 4 * np.exp(-0.6 * xs) + 1 + 0.01 * np.sin(7 * xs)   # casi exacto
    r = st.fit_curve("y = a*exp(-b*x) + c", xs.tolist(), ys.tolist(), p0=[3, 1, 1])
    assert [p[0] for p in r.params] == ["a", "b", "c"]
    assert [p[1] for p in r.params] == pytest.approx([4, 0.6, 1], abs=0.02)
    assert r.r2 > 0.999


def test_fit_errors():
    with pytest.raises(ValueError, match="mismos"):
        st.fit_linear([1, 2, 3], [1, 2])
    with pytest.raises(ValueError, match="al menos 3"):
        st.fit_linear([1, 2], [1, 2])
    with pytest.raises(ValueError, match="y > 0"):
        st.fit_exp([1, 2, 3], [1, -2, 3])
    with pytest.raises(ValueError, match="x > 0"):
        st.fit_power([0, 1, 2], [1, 2, 3])
    with pytest.raises(ValueError, match="dos columnas"):
        st.fit_linear([1, 2, 3])
    with pytest.raises(ValueError, match="depender de x"):
        st.fit_curve("a*t + b", FX, FY)
    with pytest.raises(ValueError, match="p0"):
        st.fit_curve("a*x + b", FX, FY, p0=[1])


def test_fit_format():
    r = st.fit_exp([0, 1, 2, 3], [2, 5.4, 14.8, 40.2])
    text = format_result(r)
    assert text.startswith("y = 1.9946*exp(1.001*x)   (r² = ")
    assert "IC 95 %" in text and "⚠ ajuste linealizado" in text
    assert short_result(st.fit_linear(FX, FY)).startswith("y = 1.99*x + 0.05")


def test_fit_plot_series_and_export(tmp_path):
    fit = st.fit_linear(FX, FY)
    p = st.fit_plot(fit, xlabel="t [s]")
    dots, line = p.series
    assert dots.style == "dots" and dots.xs == FX and dots.ys == FY
    assert line.style == "main" and line.label == fit.equation
    assert line.ys[0] == pytest.approx(1.99 * 1 + 0.05)
    assert p.labels == ("t [s]", "y") and short_result(p) == "▸ gráfica 2D"
    out = st.fit_plot(fit, file=str(tmp_path / "ajuste.pdf"))
    assert (tmp_path / "ajuste.pdf").stat().st_size > 1000 and out.file.endswith("ajuste.pdf")
    with pytest.raises(ValueError, match="ajuste"):
        st.fit_plot(st.describe(FX))


# --- Columnas desde CSV ---

def test_read_columns_comma(tmp_path):
    path = tmp_path / "datos.csv"
    path.write_text("x,y\n1,2.5\n2,4.5\n3,6.5\n", encoding="utf-8")
    d = st.read_columns(str(path))
    assert d.x == [1, 2, 3] and d.y == [2.5, 4.5, 6.5] and d.c1 == d.y
    assert st.fit_linear(d.x, d.y).params[0][1] == pytest.approx(2)


def test_read_columns_semicolon_decimal_comma_and_headers(tmp_path):
    path = tmp_path / "medidas.csv"
    path.write_text("t (s);T [°C];file\n0;20,5;1\n1;25,1;2\n2;29,8;\n", encoding="utf-8")
    d = st.read_columns(str(path))
    assert d.t == [0, 1, 2] and d.T == [20.5, 25.1, 29.8]
    assert d.c2 == [1, 2] and d.file.endswith("medidas.csv")   # «file» no pisa el campo
    assert "3 columnas, 3 filas" in format_result(d)


def test_read_columns_without_header_and_errors(tmp_path):
    path = tmp_path / "sin.csv"
    path.write_text("1\t10\n2\t20\n", encoding="utf-8")
    d = st.read_columns(str(path))
    assert d.c0 == [1, 2] and d.c1 == [10, 20]
    bad = tmp_path / "mal.csv"
    bad.write_text("x,y\n1,2\n2,hola\n", encoding="utf-8")
    with pytest.raises(ValueError, match="Fila 3, columna 2"):
        st.read_columns(str(bad))
    with pytest.raises(ValueError, match="No existe"):
        st.read_columns(str(tmp_path / "no.csv"))


def csv_file(tmp_path, text: str) -> str:
    path = tmp_path / "huecos.csv"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_missing_cells_never_cross_rows(tmp_path):
    """Hasta la v1.1.0, los valores de debajo de una celda vacía subían, y 2 se emparejaba con 30."""
    d = st.read_columns(csv_file(tmp_path, "x,y\n1,\n2,20\n3,30\n\n,40\n5,50\n6,61\n"))
    assert str(d.x) == "[1.0, 2.0, 3.0, nan, 5.0, 6.0]" and str(d.y) == "[nan, 20.0, 30.0, 40.0, 50.0, 61.0]"
    fit = st.fit_linear(d.x, d.y)
    assert (fit.x, fit.y, fit.n, fit.skipped) == ([2, 3, 5, 6], [20, 30, 50, 61], 4, 2)
    assert st.fit_plot(fit).series[0].xs == [2, 3, 5, 6]
    for other in (st.fit_poly(d.x, d.y), st.fit_exp(d.x, d.y), st.fit_power(d.x, d.y), st.fit_curve("a*x + b", d.x, d.y)):
        assert other.x == [2, 3, 5, 6] and "Filas sin usar, porque les falta x o y: 2" in format_result(other)
    text = format_result(d)                # la fila en blanco cuenta: son las del archivo
    assert text.startswith("⚠ 2 columnas, 6 filas")
    assert "A x le faltan celdas en las filas del archivo: 6" in text
    assert "A y le faltan celdas en las filas del archivo: 2" in text
    assert st.describe(d.y).n == 5 and st.describe(d.y).mean == pytest.approx(40.2)


def test_random_missing_cells(tmp_path):
    """Con y = 10·x en todas las filas, ningún ajuste puede ver otra pareja."""
    import random

    chance = random.Random(5)
    for _ in range(60):
        rows = [(x, 10 * x) for x in chance.sample(range(1, 99), 12)]
        cells = [[str(v) if chance.random() < 0.75 else "" for v in row] for row in rows]
        d = st.read_columns(csv_file(tmp_path, "x,y\n" + "\n".join(map(",".join, cells))))
        whole = [row for row, cell in zip(rows, cells) if all(cell)]
        if len(whole) > 2:
            fit = st.fit_linear(d.x, d.y)
            assert list(zip(fit.x, fit.y)) == whole
            assert fit.skipped == max(len(d.x), len(d.y)) - len(whole)


def test_a_column_shorter_at_the_end(tmp_path):
    """No es un hueco: no avisa, y el ajuste usa las filas que tienen los dos datos."""
    d = st.read_columns(csv_file(tmp_path, "x,y\n1,10\n2,20\n3,31\n4,\n5,\n"))
    assert d.x == [1, 2, 3, 4, 5] and d.y == [10, 20, 31] and "⚠" not in format_result(d)
    fit = st.fit_linear(d.x, d.y)
    assert fit.x == [1, 2, 3] and fit.skipped == 2
    with pytest.raises(ValueError, match="x tiene 5 datos e y tiene 3"):
        st.fit_linear(list(d.x), list(d.y))        # escritas a mano, no se sabe cuál falta
    other = st.Column(d.y)                          # y de otro archivo, tampoco
    with pytest.raises(ValueError, match="x tiene 5 datos e y tiene 3"):
        st.fit_linear(d.x, other)


def test_too_few_complete_rows(tmp_path):
    d = st.read_columns(csv_file(tmp_path, "x,y\n1,\n2,20\n,30\n4,40\n"))
    with pytest.raises(ValueError, match="al menos 3 datos"):
        st.fit_linear(d.x, d.y)


def test_integrating_a_column_with_gaps_is_an_error(tmp_path):
    from sextant.modules import calculus, naval

    d = st.read_columns(csv_file(tmp_path, "x,y\n0,1\n1,\n2,3\n"))
    with pytest.raises(ValueError, match="Falta el valor 2 de la lista"):
        calculus.trapezoid(d.y, h=1)
    with pytest.raises(ValueError, match="falta algún valor"):
        naval.waterplane(d.y, 1)


def test_fit_equation_without_rounding_noise():
    assert st.fit_poly([1, 2, 3, 4], [1, 4, 9, 16], 2).equation == "y = 1.0*x^2"
    assert "0.19*x" in st.fit_poly([1, 2, 3, 4], [1.1, 3.9, 9.2, 15.8], 2).equation
