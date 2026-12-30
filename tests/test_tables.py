"""Ajustes con unidades y ponderados, barras de error en plot y tabla_datos."""
import math
import re
import shutil
import subprocess
from types import SimpleNamespace

import nist_fits
import numpy as np
import pytest
from test_i18n import english
from typer.testing import CliRunner

from sextant.cli import app
from sextant.config import save_digits
from sextant.format import format_result
from sextant.latex import sheet_latex, uncertain_latex
from sextant.modules import plot as plots
from sextant.modules import stats
from sextant.sheet import evaluate_sheet, result_text, solve_sheet, write_sheet

OHM = ("V = [1.02, 2.05, 2.98, 4.01] ± [0.02, 0.02, 0.03, 0.05] ± comun(0.01) [V]\n"
       "I = [0.101, 0.205, 0.301, 0.398] ± 0.002 [A]\n")


def live(text: str) -> list:
    results, _ = evaluate_sheet(text)
    assert [(r.code, r.error) for r in results if r.error] == []
    return results


def solved(text: str) -> list:
    results, _, _ = solve_sheet(text)
    assert [(r.code, r.error) for r in results if r.error] == []
    return results


both = pytest.mark.parametrize("results", [live, solved])


def error(text: str) -> str:
    return evaluate_sheet(text)[0][-1].error


# --- Ajustes ---

@pytest.mark.parametrize("certified, x, y, fit", [
    (nist_fits.NORRIS, nist_fits.NORRIS_X, nist_fits.NORRIS_Y, stats.fit_linear),
    (nist_fits.PONTIUS, nist_fits.PONTIUS_X, nist_fits.PONTIUS_Y, stats.fit_poly),
])
def test_certified_by_nist(certified, x, y, fit):
    coefficients, s, r2 = certified
    found = fit(x, y)
    params = {name: (value, se) for name, value, se, *_ in found.params}
    order = ["b", "m"] if "m" in params else ["a0", "a1", "a2"]
    for name, (value, se) in zip(order, coefficients):
        assert params[name] == (pytest.approx(value, rel=1e-9), pytest.approx(se, rel=1e-9))
    assert (found.s, found.r2) == (pytest.approx(s, rel=1e-9), pytest.approx(r2, rel=1e-12))


def test_certified_by_nist_from_the_sheet():
    """Los mismos datos, como columnas con unidad y con ±: el ajuste sin ponderar no cambia."""
    x, y = nist_fits.NORRIS_X, nist_fits.NORRIS_Y
    fit = live(f"x1 = {x} ± 0.5 [ppb]\ny1 = {y} ± 0.5 [ppb]\nf = ajuste_lineal(x1, y1)")[-1].value
    for name, (value, se) in zip("bm", nist_fits.NORRIS[0]):
        assert float(getattr(fit, name).magnitude) == pytest.approx(value, rel=1e-6)
        assert float(getattr(fit, f"se_{name}").magnitude) == pytest.approx(se, rel=1e-6)


@pytest.mark.parametrize("call, units", [
    ("ajuste_lineal(I, V)", ["ohm", "volt"]), ("ajuste_pol(I, V, 2)", ["volt", "ohm", "volt / ampere ** 2"]),
    ("ajuste_exp(I, V)", ["volt", "1 / ampere"]), ("ajuste_pot(I, V)", ["None", "None"]),
    ("ajuste('a*x + c', I, V)", ["None", "None"]),
])
def test_units_of_the_parameters(call, units):
    text = "V = [1.02, 2.05, 2.98, 4.01] [V]\nI = [0.101, 0.205, 0.301, 0.398] [A]\n"
    fit = live(text + call)[-1].value
    assert [str(u) for u in fit.param_units] == units
    plain = live(text.replace(" [V]", "").replace(" [A]", "") + call)[-1].value
    assert [p[1] for p in fit.params] == pytest.approx([p[1] for p in plain.params])
    assert "x va en A e y, en V" in format_result(fit) and "x va en" not in format_result(plain)


def test_slope_in_degrees_is_a_difference():
    fit = live("T = [20, 30, 40, 50.1] [C]\nL = [1, 1.1, 1.2, 1.3] [m]\nf = ajuste_lineal(L, T)")[-1].value
    assert fit.m.units == fit.se_m.units / 1 and "Δ°C" in format_result(fit) and str(fit.b.units) == "degree_Celsius"
    assert str(fit.se_b.units) == "delta_degree_Celsius"


@both
def test_standard_error_and_propagated_bars_are_apart(results):
    """En la tabla van los dos, cada uno en su columna; f.m lleva el mayor, aquí el de las barras."""
    *_, line, slope, standard, _ = results(OHM + "f = ajuste_lineal(I, V)\nR = f.m\nf.se_m\ngrafica_ajuste(f)")
    fit, v, i = line.value, np.array([1.02, 2.05, 2.98, 4.01]), np.array([0.101, 0.205, 0.301, 0.398])
    plain = stats.fit_linear(i.tolist(), v.tolist())
    assert fit.params == plain.params and fit.ux == pytest.approx([0.002] * 4)
    assert fit.uy == pytest.approx([math.hypot(u, 0.01) for u in (0.02, 0.02, 0.03, 0.05)])   # la total

    def slope_of(x, y):
        return ((x - x.mean()) * y).sum() / ((x - x.mean())**2).sum()

    moved = [slope_of(i, v + du) - slope_of(i, v) for du in np.diag([0.02, 0.02, 0.03, 0.05])]
    moved += [(slope_of(i + du, v) - slope_of(i - du, v)) / 2 for du in np.eye(4) * 0.002]    # la común no la cambia
    assert fit.bars[0] == slope.uncertainty.u == pytest.approx(math.hypot(*moved), rel=1e-6)
    assert plain.params[0][2] < fit.bars[0]
    assert "este ± sale de propagar las barras" in slope.warning and "0.1 Ω (f.se_m)" in slope.warning
    assert standard.value.magnitude == pytest.approx(plain.params[0][2])
    shown = format_result(fit)
    assert "valor ± error típico" in shown and "± de las barras" in shown and "Sin ponderar" in shown


SPREAD = "I = [1, 2, 3, 4, 5] ± 0.001 [A]\nV = [1.5, 4.6, 5.0, 8.1, 9.0] ± 0.004 [V]\nk = 2 ± 0.1\n"
SPREAD_I, SPREAD_V = [1, 2, 3, 4, 5], [1.5, 4.6, 5.0, 8.1, 9.0]


@both
@pytest.mark.parametrize("weighted", ["", ", ponderado=True"])
def test_scatter_larger_than_the_bars(results, weighted):
    """f.m lleva el error típico, que es una fuente más en lo que se calcule después. Nunca se suma a las barras."""
    *_, line, slope, double, again = results(SPREAD + f"f = ajuste_lineal(I, V{weighted})\nR = f.m\nP = k*R\nf.m + R")
    se = stats.fit_linear(SPREAD_I, SPREAD_V).params[0][2]
    assert 0 < line.value.bars[0] < 0.002 < 0.2 < se
    assert slope.uncertainty.u == pytest.approx(se)                    # y no √(se² + barras²)
    assert [name for name, *_ in slope.uncertainty.parts] == ["f (dispersión)"]
    assert "este ± es el error típico de la dispersión; el que sale de propagar las barras de error es 0.001 Ω" == slope.warning
    assert double.uncertainty.u == pytest.approx(math.hypot(2 * se, 0.1 * line.value.params[0][1]))
    assert {name for name, *_ in double.uncertainty.parts} == {"k", "f (dispersión)"}
    assert again.uncertainty.u == pytest.approx(2 * se)                # el mismo ajuste por dos caminos
    shown = format_result(line.value)
    assert "1.9 ± 0.2 Ω" in shown and "0.001 Ω" in shown               # en la tabla siguen los dos


@both
def test_scatter_without_bars(results):
    line, slope, value, r2 = results(f"f = ajuste_pol({SPREAD_I}, {SPREAD_V}, 1)\nf.a1\nP = 3*f.a1\nf.r2")
    se = stats.fit_linear(SPREAD_I, SPREAD_V).params[0][2]
    assert slope.uncertainty.u == pytest.approx(se) and value.uncertainty.u == pytest.approx(3 * se)
    assert slope.warning == "este ± es el error típico de la dispersión: los datos no llevan ±"
    assert "± 0.2" in result_text(slope) and "barras" not in format_result(line.value) and r2.uncertainty is None


@both
def test_scatter_moves_all_the_parameters_together(results):
    """La recta en un punto: el error típico de la predicción, s·√(1/n + (x − x̄)²/Sxx), y no m y b por separado."""
    text = SPREAD + "f = ajuste_lineal(I, V)\nm = f.m\ny = m*(9 [A]) + f.b\nW = f.m*I + f.b\nplot(I, W)"
    *_, y, column, plot = results(text)
    s = stats.fit_linear(SPREAD_I, SPREAD_V).s
    assert y.uncertainty.u == pytest.approx(s * math.sqrt(1 / 5 + 6**2 / 10), rel=1e-6)
    expected = [s * math.sqrt(1 / 5 + (x - 3)**2 / 10) for x in SPREAD_I]
    assert column.uncertainty.u == pytest.approx(expected, rel=1e-3) and plot.warning is None
    assert plot.value.series[0].uy == pytest.approx(column.uncertainty.u)


@both
@pytest.mark.parametrize("call, name", [("ajuste_pol({}, 2)", "a2"), ("ajuste_exp({})", "b"), ("ajuste_exp({})", "a"),
                                        ("ajuste_pot({})", "a"), ("ajuste('a*x^2 + b*x + c', {})", "a")])
def test_every_fit_carries_the_larger_one(results, call, name):
    for data in (SPREAD, SPREAD.replace("0.004", "1.4").replace("0.001", "0.4")):
        for weighted in ("", ", ponderado=True"):
            line, value = results(data + f"f = {call.format('I, V')[:-1]}{weighted})\nf.{name}")[-2:]
            n = [param[0] for param in line.value.params].index(name)
            se, bar = line.value.params[n][2], line.value.bars[n]
            assert (se > bar) == (data is SPREAD) and value.uncertainty.u == pytest.approx(max(se, bar), rel=1e-6)


def test_each_fit_chooses_its_own():
    """Un cociente de dos pendientes: de una cuenta la dispersión y de la otra, las barras."""
    *_, f, g, ratio = live(SPREAD + "U = [1.5, 4.6, 5.0, 8.1, 9.0] ± 1.4 [V]\nf = ajuste_lineal(I, V)\n"
                           "g = ajuste_lineal(I, U)\nq = f.m/g.m")
    m = f.value.params[0][1]
    assert ratio.uncertainty.u == pytest.approx(math.hypot(f.value.params[0][2] / m, g.value.bars[0] / m), rel=0.03)
    assert {name for name, *_ in ratio.uncertainty.parts} >= {"U", "f (dispersión)"}
    assert "g (dispersión)" not in {name for name, *_ in ratio.uncertainty.parts}


def test_the_same_fit_twice_and_with_two_names():
    text = SPREAD + "f = ajuste_lineal(I, V)\ng = ajuste_lineal(I, V)\nh = f\ng.m\nh.m - f.m\nh.m"
    cache = {}
    for extra in ("", "\n1", "\n1\n2"):                 # también con lo ya calculado de la vez anterior
        results = evaluate_sheet(text + extra, cache)[0]
        se = results[3].value.params[0][2]
        assert results[6].uncertainty.u == results[8].uncertainty.u == pytest.approx(se)
        assert results[7].uncertainty.u == 0


@both
def test_two_points_use_the_bars(results):
    data = "V = [1, 3] ± 0.1 [V]\nI = [1, 2] ± 0 [A]\n"
    *_, line, slope = results(data + "f = ajuste_lineal(I, V)\nR = f.m")
    assert line.value.params[0] == ("m", pytest.approx(2), None, None, None)
    assert slope.uncertainty.u == line.value.bars[0] == pytest.approx(0.1 * math.sqrt(2))
    assert slope.warning.endswith("con tantos puntos como parámetros no hay error típico")
    shown = format_result(line.value)
    assert "no hay dispersión, ni error típico" in shown and "nan" not in shown and "None" not in shown
    weighted = results(data + "f = ajuste_lineal(I, V, ponderado=True)\nR = f.m")[-1]
    assert weighted.uncertainty.u == pytest.approx(slope.uncertainty.u)
    assert "al menos 3 datos" in error("ajuste_lineal([1, 2], [1, 3])")          # sin ±, como siempre


def test_a_fit_without_a_name_says_it_has_only_the_bars():
    assert "dale antes un nombre al ajuste" in live(SPREAD + "R = ajuste_lineal(I, V).m")[-1].warning


def test_why_a_column_has_no_bars():
    """Con Ctrl+R, U ya tiene nombre: el motivo es la incógnita."""
    text = "V = [1, 2, 3.1] ± 0.1 [V]\nt = [0, 1, 2] [s]\n"
    *_, unknown, inline = solved("a + b = 3\na - b = 1\n" + text + "U = V*a\nplot(t, U)\nplot(t, V*2)")
    assert unknown.warning == "Sin el ± de U: depende de una incógnita, y las barras se calculan antes de resolver el sistema"
    assert inline.warning == "Sin el ± de V*2: dale antes un nombre, como R = V/I"
    for results in (live, solved):
        fit = results(text + "g = ajuste_lineal(t, V, ponderado=True)\nU = g.m*t\nplot(t, U)")[-1]
        assert fit.warning.startswith("Sin el ± de U: depende de un ajuste que ya usa las barras")


def test_without_bars_there_is_nothing_about_them():
    shown = format_result(live("ajuste_lineal([1, 2, 3], [2, 4.1, 5.9])")[0].value)
    assert "barras" not in shown and "onderad" not in shown


FITS = ["ajuste_lineal({})", "ajuste_pol({}, 2)", "ajuste_exp({})", "ajuste_pot({})", "ajuste('a*x^2 + b*x + c', {})"]


@pytest.mark.parametrize("call", FITS)
def test_a_weight_is_the_same_as_repeating_the_point(call):
    """Con u = 1/√n, un punto cuenta como n puntos iguales (en ln y, u(ln y) = u/y)."""
    x, y, n = [1, 2, 3, 4, 5], [2.1, 3.9, 6.5, 7.8, 10.6], [1, 4, 9, 1, 4]
    logs = "exp" in call or "pot" in call
    u = [(b if logs else 1) / math.sqrt(k) for b, k in zip(y, n)]
    weighted = live(f"y1 = {y} ± {u}\n" + call.format(f"{x}, y1").replace(")", ", ponderado=True)"))[-1].value
    many = [[v for v, k in zip(values, n) for _ in range(k)] for values in (x, y)]
    repeated = live(call.format(f"{many[0]}, {many[1]}"))[-1].value
    assert [p[1] for p in weighted.params] == pytest.approx([p[1] for p in repeated.params], rel=1e-5)
    assert weighted.r2 == pytest.approx(repeated.r2)
    # El error típico sigue saliendo de la dispersión, con los grados de libertad de los puntos que hay.
    ratio = math.sqrt((sum(n) - len(weighted.params)) / (len(x) - len(weighted.params)))
    assert [p[2] for p in weighted.params] == pytest.approx([p[2] * ratio for p in repeated.params], rel=1e-4)


@both
def test_weights_use_only_each_reading_of_y(results):
    """Ni la incertidumbre de x ni la del aparato cambian los pesos, y el resultado lo dice."""
    line = "f = ajuste_lineal(I, V, ponderado=True)"
    whole = results(OHM + line)[-1].value
    alone = results(OHM.replace(" ± comun(0.01)", "").replace(" ± 0.002", "") + line)[-1].value
    assert whole.weighted and whole.params == alone.params != results(OHM + "f = ajuste_lineal(I, V)")[-1].value.params
    assert "Ponderado con 1/u²: u es la incertidumbre de cada lectura de y" in format_result(whole)
    assert whole.bars[1] > alone.bars[1]           # la del aparato sí está en lo que sale de propagar


def test_weighted_fit_of_a_calculated_column():
    """R = V/I lleva su propia u, y los pesos no cambian al propagar."""
    results = live(OHM + "R = V/I\nf = ajuste_lineal(I, R, ponderado=True)\nf.b\nfit_linear(I, R, weighted=True).b")
    assert results[3].value.bars[1] == results[4].uncertainty.u == pytest.approx(results[5].uncertainty.u)
    v, i = np.array([1.02, 2.05, 2.98, 4.01]), np.array([0.101, 0.205, 0.301, 0.398])
    own = v / i * np.hypot(np.array([0.02, 0.02, 0.03, 0.05]) / v, 0.002 / i)
    rng, w = np.random.default_rng(2), 1 / own**2
    V = v + rng.normal(0, 1, (100_000, 4)) * [0.02, 0.02, 0.03, 0.05] + rng.normal(0, 0.01, (100_000, 1))
    I = i + rng.normal(0, 0.002, (100_000, 4))
    R, mean = V / I, (I @ w / w.sum())[:, None]
    slope = ((I - mean) * R) @ w / (((I - mean)**2) @ w)
    draws = R @ w / w.sum() - slope * mean[:, 0]
    assert results[4].uncertainty.u == pytest.approx(draws.std(), rel=0.03)


@pytest.mark.parametrize("line, message", [
    ("ajuste_lineal(I, [1, 2, 3, 4], ponderado=True)", "y tiene que llevar su ±"),
    ("ajuste_lineal(I, V*2, ponderado=True)", "dale antes un nombre"),
    ("W = [1, 2, 3, 4] ± comun(0.1)\najuste_lineal(I, W, ponderado=True)", "no puede ser 0 (la de comun(...) no cuenta)"),
    ("plot(I)", "hacen falta dos columnas"), ("tabla_datos(3)", "necesita columnas"),
    ("tabla_datos(V, [1, 2])", "una tiene 4 y la otra, 2"), ("tabla_datos(V, cifras=3)", "con 1 o 2 cifras"),
    ("plot(I, V, V, I)", "Las unidades no cuadran"), ("comun(0.1)", "en una columna"),
])
def test_errors_are_clear(line, message):
    assert message in error(OHM + line)


# --- Gráficas con barras ---

@both
def test_plot_draws_points_bars_and_the_line(results):
    """Con comun(...), la barra es la incertidumbre total."""
    points, line = results(OHM + "f = ajuste_lineal(I, V)\nplot(I, V, f)")[-1].value.series
    assert points.xs == [0.101, 0.205, 0.301, 0.398] and points.ys == [1.02, 2.05, 2.98, 4.01]
    assert points.uy == pytest.approx([math.hypot(u, 0.01) for u in (0.02, 0.02, 0.03, 0.05)])
    assert points.ux == pytest.approx([0.002] * 4) and line.kind == "line" and line.xs[0] == 0.101


def test_plot_of_data():
    plot = live(OHM + "R = V/I\nU = [1000, 2000, 3000, 4000] ± 100 [mV]\nplot(I, V, I, U, 10*x, xlabel='corriente [A]')")[-1].value
    first, second, curve = plot.series
    assert plot.labels == ("corriente [A]", "V [V]") and (first.label, second.label) == ("V", "U")
    assert second.ys == pytest.approx([1, 2, 3, 4]) and second.uy == pytest.approx([0.1] * 4)      # en la unidad del eje
    assert (curve.xs[0], curve.xs[-1]) == (0.101, 0.398)
    plain = live("plot([1, 2], [3, 4])")[-1].value
    assert plain.labels == ("x", "y") and plain.series[0].ux is plain.series[0].uy is None


def test_a_calculation_without_a_name_says_it_has_no_bars():
    *_, bare, named = live(OHM + "t = [0, 1, 2, 3] [s]\nR = V/I\nplot(t, V/I)\nplot(t, R)")
    assert bare.warning == "Sin el ± de V/I: dale antes un nombre, como R = V/I" and named.warning is None
    table = live(OHM + "tabla_datos(V, V*2, names=['a', 'b'])")[-1]
    assert "Sin el ± de V*2" in table.warning


def test_bars_on_the_screen_and_in_the_file(tmp_path):
    file = (tmp_path / "g.svg").as_posix()
    big = "V = [1, 2, 3] ± 0.5 [V]\nI = [1, 2, 3] ± 0.3 [A]\n"
    drawn = live(big + f"plot(I, V, file='{file}')")[-1].value
    assert "LineCollection" in (tmp_path / "g.svg").read_text(encoding="utf-8")       # las barras
    bare = SimpleNamespace(**{**vars(drawn), "series": [SimpleNamespace(**{**vars(s), "ux": None, "uy": None}) for s in drawn.series]})
    plots.export(bare, file)
    assert "LineCollection" not in (tmp_path / "g.svg").read_text(encoding="utf-8")
    assert format_result(drawn).count("●") == format_result(bare).count("●") and format_result(drawn) != format_result(bare)
    assert any("\u2800" < char < "\u2900" for char in format_result(drawn))        # las barras, en puntos braille


def test_fit_plot_has_the_bars_and_the_units():
    plot = live(OHM + "f = ajuste_lineal(I, V)\ngrafica_ajuste(f)")[-1].value
    assert plot.labels == ("x [A]", "y [V]") and plot.series[0].ux == pytest.approx([0.002] * 4)


# --- La leyenda del ajuste ---

@both
def test_legend_has_the_names_and_the_digits_of_the_uncertainty(results):
    """Los coeficientes, con las cifras de f.m y f.b: manda el ± de las barras, que es el mayor."""
    text = OHM + "f = ajuste_lineal(I, V)\nf.m\nplot(I, V, f)"
    *_, m, plot = results(text)
    line = plot.value.series[-1]
    assert m.uncertainty.u == pytest.approx(0.2, abs=0.05)
    assert line.label == "V = 10.0·I + 0.00" and line.tex == r"$V = 10.0 \cdot I + 0.00$"
    save_digits(2)
    assert re.fullmatch(r"V = 10\.0\d·I [+-] 0\.00\d", results(text)[-1].value.series[-1].label)


@pytest.mark.parametrize("line, label", [
    ("ajuste_pol(x_1, y, 2)", r"y = [\d.]+·x₁\^2 [+-] [\d.]+·x₁ [+-] [\d.]+"),
    ("ajuste_exp(x_1, y)", r"y = [\d.]+·e\^\([\d.]+·x₁\)"),
    ("ajuste_pot(x_1, y)", r"y = [\d.]+·x₁\^[\d.]+"),
    ("ajuste('a*x^2 + b*sin(2.5*x)', x_1, y)", r"y = [\d.]+·x₁\^2 \+ .*·sin\(2\.5·x₁\)"),
])
def test_legend_of_other_fits(tmp_path, line, label):
    plot = live(f"x_1 = [1, 2, 3, 4, 5]\ny = [1.1, 3.8, 9.3, 15.8, 25.4]\nf = {line}\nplot(x_1, y, f)")[-1].value
    assert re.fullmatch(label, plot.series[-1].label), plot.series[-1].label
    assert plots.export(plot, str(tmp_path / "g.pdf coma"))


def test_legend_says_the_units_if_they_are_not_those_of_the_axes():
    text = "I = [100, 200, 300] [mA]\nV = [1, 2, 3.1] [V]\nA1 = [0.1, 0.2, 0.3] [A]\nf = ajuste_lineal(I, V)\n"
    assert live(text + "plot(A1, V, f)")[-1].value.series[-1].label.endswith(" (I [mA], V [V])") is False
    label = live(text + "plot(A1, V, I, V, f)")[-1].value.series[-1].label
    assert label.startswith("V = ") and label.endswith(" (I [mA], V [V])")


@pytest.mark.filterwarnings("error")
def test_legend_with_special_names(tmp_path):
    for x, y in (("año", "Q_dot_in"), ("eta_t", "m_dot_1"), ("dT", "V_e/I_1")):
        first = "V_e = [1, 2, 3.1]\nI_1 = [1, 1, 1]" if "/" in y else f"{y} = [1, 2, 3.1]"
        plot = live(f"{first}\n{x} = [1, 2, 3]\nf = ajuste_lineal({x}, {y})\nplot({x}, {y}, f)")[-1]
        assert plot.error is None and plots.export(plot.value, str(tmp_path / "g.pdf"))


def test_the_saved_file_has_the_final_legend(tmp_path):
    file = (tmp_path / "g.svg").as_posix()
    text = OHM + f"f = ajuste_lineal(I, V)\nplot(I, V, f, file='{file} coma')"
    cache = {}
    plot = evaluate_sheet(text, cache)[0][-1].value
    saved = (tmp_path / "g.svg").read_bytes()
    stamp = (tmp_path / "g.svg").stat().st_mtime_ns
    evaluate_sheet(text + "\n1 + 1", cache)              # sin cambios, no se guarda otra vez
    assert (tmp_path / "g.svg").stat().st_mtime_ns == stamp
    plots.export(plot, f"{file} coma")
    strip = lambda data: re.sub(rb"<dc:date>.*?</dc:date>|#?\b[mpC]\w*[0-9a-f]{8,}\w*", b"", data)
    assert len(strip(saved)) == len(strip((tmp_path / "g.svg").read_bytes()))


# --- tabla_datos ---

@both
def test_data_table(results):
    text = OHM + "R = V/I\ntabla_datos(V, I, R)\ntabla_datos(V, R, cifras=2)"
    *_, one, two = [format_result(r.value).splitlines() for r in results(text)]
    assert one[0] == "Tabla de datos: 4 filas" and one[1].split() == ["V", "[V]", "I", "[A]", "R", "[Ω]"]
    assert one[2].split("  ") == ["1.02 ± 0.02", "0.101 ± 0.002", "10.1 ± 0.3"]
    assert two[2].split() == "1.020 ± 0.022 10.10 ± 0.30".split()
    save_digits(2)
    assert format_result(results(text)[3].value).splitlines()[2].startswith("1.020 ± 0.022")


def test_data_table_scales_the_uncertainty_with_the_unit():
    text = format_result(live("I = [1, 2] ± 0.1 [mA]\nR = [1, 2] ± 0.1 [ohm]\nV = R*I\nT = [20, 30] ± 0.5 [C]\ntabla_datos(V, T)")[-1].value)
    assert "V [mV]" in text and "1.0 ± 0.1" in text and "20.0 ± 0.5" in text


CSV = ("t [s];V [V];u(V) [V];u_comun(V) [%];I [mA];u(I) [mA]\n0;1,02;0,02;1;101;2\n1;2,05;0,02;1;;\n2;;;;301;2\n"
       "3;4,01;0,05;1;398;2\n4;5,03;0,05;1;506;2\n")
CSV_SHEET = ("d = columnas('{}')\nR = d.V/d.I\ntabla_datos(d.t, d.V, d.I, R)\nf = ajuste_lineal(d.I, d.V, ponderado=True)\n"
             "f.m\nplot(d.I, d.V, f)")


@both
def test_a_csv_with_decimal_comma_and_gaps(results, tmp_path):
    path = tmp_path / "ensayo.csv"
    path.write_text(CSV, encoding="utf-8")
    _, R, table, fit, slope, plot = results(CSV_SHEET.format(path.as_posix()))
    lines = format_result(table.value).splitlines()
    assert lines[1].split() == ["t", "[s]", "V", "[V]", "I", "[mA]", "R", "[Ω]"]
    assert "—" in lines[3] and "—" in lines[4] and "nan" not in "\n".join(lines)
    assert fit.value.n == 3 and fit.value.skipped == 2 and fit.value.weighted and slope.uncertainty.u > 0
    assert [str(u) for u in fit.value.param_units] == ["kiloohm", "volt"]
    points = plot.value.series[0]
    assert points.xs == [101, 398, 506] and points.uy[0] == pytest.approx(math.hypot(0.02, 0.0102))
    assert plot.warning == "Filas sin usar, porque les falta x o y: 2"


# --- LaTeX ---

@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
def test_everything_compiles_in_latex(tmp_path):
    """Tablas, ajustes (con y sin ponderar) y gráficas, en los dos idiomas, con y sin huecos."""
    (tmp_path / "ensayo.csv").write_text(CSV, encoding="utf-8")
    text = (OHM + "R = V/I\ntabla_datos(V, I, R)\ntabla_datos(V, V/I, cifras=2)\n"
            + "\n".join(call.format("I, V") for call in FITS) + "\n"
            + "\n".join(call.format("I, V").replace(")", ", ponderado=True)") for call in FITS)
            + "\nplot(I, V, ajuste_lineal(I, V))\nT = [20, 30, 41] ± comun(0.5) [C]\nL = [1, 2, 3] [m]\najuste_pol([1, 2, 3, 4], V, 2)\n"
            + "ajuste_lineal(L, T)\nC = [1, 2] ± 0.1\nf = ajuste_lineal(C, C)\nf.m\n" + CSV_SHEET.format((tmp_path / "ensayo.csv").as_posix()))
    sheet = write_sheet(tmp_path / "hoja.sx", text)
    result = CliRunner().invoke(app, ["latex", str(sheet), "-d", "-o", str(tmp_path / "es.tex")])
    assert result.exit_code == 0, result.output
    english("latex", str(sheet), "-d", "-o", str(tmp_path / "en.tex"))
    running = [subprocess.Popen(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", name],
                                cwd=tmp_path, stdout=subprocess.PIPE) for name in ("es.tex", "en.tex")]
    for process in running:
        output = process.communicate(timeout=120)[0].decode("utf-8", "replace")
        assert process.returncode == 0, output[-1500:]
        assert "Missing character" not in output
    tex = (tmp_path / "es.tex").read_text(encoding="utf-8")
    assert r"$V$ [\unit{V}] & $I$ [\unit{A}] & $R$ [\unit{\ohm}]" in tex and r"\toprule" in tex
    assert r"$\num{1.02} \pm \num{0.02}$" in tex and r"$\num{1.020} \pm \num{0.022}$" in tex
    assert "Ponderado con" in tex and "Weighted with" in (tmp_path / "en.tex").read_text(encoding="utf-8")
    assert "nan" not in tex and r"ajuste\_lineal}\left(I;\ V\right) \to V = " in tex


def equation(text: str) -> tuple[str, list[str]]:
    results = live(text)
    body = sheet_latex(results, None, "g")[0]
    return body.split(r"\to ")[-1].split("\n")[0], body.split(r"\noindent ")[1:]


def test_equation_in_latex():
    """Con los nombres y las unidades de las columnas, y cada coeficiente con el mismo ± que f.m y f.b, el mayor de los dos."""
    tex, notes = equation(OHM + "ajuste_lineal(I, V)")
    assert tex == (r"V = (\num{10.0} \pm \num{0.2})\,\unit{\ohm} \cdot I + (\num{0.00} \pm \num{0.04})\,\unit{V}")
    for text in (OHM, OHM.replace("0.101, 0.205", "0.151, 0.185")):       # ganan las barras, o la dispersión
        tex = equation(text + "ajuste_lineal(I, V)")[0]
        for own in live(text + "f = ajuste_lineal(I, V)\nm = f.m\nb = f.b")[-2:]:
            assert uncertain_latex(own.uncertainty) in tex
    assert notes[0].count(" = ") == 4 and notes[0].startswith("Ajuste lineal: n = ")        # los estadísticos, juntos
    assert not any("En la ecuación" in note for note in notes)
    tex, _ = equation(OHM + "ajuste_pol(I, V, 2)")
    assert r"\cdot {I}^{2}" in tex and r"\unit{V/A^{2}}" in tex
    assert re.fullmatch(r"V = \(.*\)\\,\\unit\{V\} \\cdot e\^\{\(.*\)\\,\\unit\{1/A\} \\cdot I\}", equation(OHM + "ajuste_exp(I, V)")[0])
    tex, notes = equation(OHM + "ajuste_pot(I, V)")
    assert re.fullmatch(r"V = \(.*\) \\cdot I\^\{\(.*\)\}", tex) and any("va en" in note for note in notes)
    tex, _ = equation(OHM + "ajuste('a*x^2 + b*sin(2.5*x)', I, V)")
    assert r"\cdot I^{2}" in tex and r"\sin{\left(\num{2.5} \cdot I \right)}" in tex and "sx" not in tex
    assert equation("ajuste_lineal([1 2.1; 2 3.9; 3 6.2; 4 7.8])")[0].startswith("y = ")
    assert equation(OHM + "R = V/I\najuste_lineal(V/I, R)")[0].startswith("R = ")
    for call in FITS:
        assert "*" not in equation(OHM + call.format("I, V"))[0]


def test_result_in_one_line():
    fit, table = live(OHM + "f = ajuste_lineal(I, V)\ntabla_datos(V, I)")[2:]
    assert result_text(fit).startswith("y = ") and result_text(table) == "Tabla de datos: 4 filas …"
