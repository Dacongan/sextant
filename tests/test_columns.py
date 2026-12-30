"""Columnas de la Hoja: cuentas fila a fila, y las funciones que reciben listas, como siempre."""
import math
import re
import shutil
import subprocess

import pytest
from test_i18n import english
from typer.testing import CliRunner

from sextant.cli import app
from sextant.evaluator import SHORTCUTS, error_text, evaluate
from sextant.format import format_result
from sextant.latex import value_latex
from sextant.modules import calculus, naval, odes, stats, systems
from sextant.modules.units import registry
from sextant.sheet import evaluate_sheet, replace_units, result_text, sheet_format, solve_sheet, write_sheet

Q = registry().Quantity
NAN = math.nan


def values(text: str) -> list:
    results, _ = evaluate_sheet(text)
    assert [(r.code, r.error) for r in results if r.error] == []
    return [r.value for r in results]


def error(text: str) -> str:
    return evaluate_sheet(text)[0][-1].error


# --- Cuentas ---

@pytest.mark.parametrize("text, result", [
    ("[1, 2]*2", [2, 4]), ("[1, 2]*[3, 4]", [3, 8]), ("[1, 2] + [3, 4]", [4, 6]), ("2 - [1, 2]", [1, 0]),
    ("-[1, 2]", [-1, -2]), ("[4, 9]/[2, 3]", [2, 3]), ("2^[1, 2, 3]", [2, 4, 8]), ("sqrt([4, 9])", [2, 3]),
    ("[1, 2]*10^18*100", [10**20, 2 * 10**20]), ("abs([-1, 2])", [1, 2]), ("round([1.26, 2.31], 1)", [1.3, 2.3]),
    ("sum([1, 2]*[3, 4])", 11), ("max([1, 5]*2)", 10), ("[v + 1 for v in [1, 2]]", [2, 3]),
])
def test_operations_go_row_by_row(text, result):
    assert evaluate(text, {}) == result


def test_ohm_by_hand():
    *_, R, P = values("V = [1.0, 2.1, 3.0] [V]\nI = [0.1, 0.2, 0.3] [A]\nR = V/I\nP = V*I [mW]")
    assert R.to("ohm").magnitude.tolist() == pytest.approx([10, 10.5, 10])
    assert format_result(R) == "[10 Ω, 10.5 Ω, 10 Ω]" and str(P.units) == "milliwatt"
    assert P.magnitude.tolist() == pytest.approx([100, 420, 900])


@pytest.mark.parametrize("operation", [
    "a*b", "a/b", "a + b", "a - b", "-a", "a^2", "a^-1", "a^0.5", "2*a - b/3", "a*a/b", "(a - b)/(a + b)", "abs(b - a)",
    "sqrt(a*b)", "a*3 [m]", "exp(-a/b)", "log(a/b)", "a//b", "a % b", "a + 1", "1/(a - a)", "(b - a)^0.5",
])
@pytest.mark.parametrize("units", [("V", "V"), ("V", "mV"), ("C", "C"), ("C", "K"), ("m", "s"), ("%", "%"), ("deg", "rad")])
def test_a_column_gives_the_same_as_loose_data(operation, units):
    first, second = [1.5, 7.0, 32.0], [2.0, 5.0, 16.0]
    columns = f"a = {first} [{units[0]}]\nb = {second} [{units[1]}]\n"
    together = evaluate_sheet(columns + operation)[0][-1]
    for row, (a, b) in enumerate(zip(first, second)):
        alone = evaluate_sheet(f"a = {a} [{units[0]}]\nb = {b} [{units[1]}]\n{operation}")[0][-1]
        assert together.error == alone.error
        if alone.error is None:
            found = together.value[row]
            assert getattr(found, "units", "") == getattr(alone.value, "units", "")
            assert complex(getattr(found, "magnitude", found)) == pytest.approx(
                complex(getattr(alone.value, "magnitude", alone.value)), rel=1e-12, abs=1e-12)


def test_property_functions_go_row_by_row():
    h, one = values("T = [120, 200] [C]\nagua(T=T, P=1 [bar]).h\nagua(T=200 [C], P=1 [bar]).h")[1:]
    assert len(h) == 2 and h[1].magnitude == pytest.approx(one.magnitude) and h.units == one.units


@pytest.mark.parametrize("text, message", [
    ("[1, 2, 3]*[1, 2]", "una tiene 3 y la otra, 2"),
    ("V = [1, 2] [V]\nI = [1, 2] [A]\nV + I", "Las unidades no cuadran: V frente a A"),
    ("[1, 2]/[1, 0]", "División por cero"), ("V = [1, 2] [V]\nV/[1, 0]", "División por cero"),
    ("V = [1, 0] [V]\nV^-1", "División por cero"), ("V = [1, 0] [V]\n1/V[1]", "División por cero"),
    ("[1 2; 3 4]*[1, 2]", "no se opera con una matriz"), ("[[1, 2], [3, 4]]*2", "separa las filas con punto y coma"),
    ("['a']*2", "solo se opera con números"),
])
def test_errors_are_clear(text, message):
    assert message in error(text)


@pytest.mark.parametrize("line, message", [
    ("a = 2 [m] + 3", "m frente a sin unidad"), ("V = [1, 2] [V]\nW = V + 3", "V frente a sin unidad"),
    ("T = 20 [C]\nT2 = T + 5", "°C frente a sin unidad. Para sumar o restar 5 grados: T + (5 [ΔC])"),
    ("T = [20, 30] [C]\nT2 = T - 5", "°C frente a sin unidad. Para sumar o restar 5 grados: T + (5 [ΔC])"),
    ("T = 20 [C]\nT2 = T + (5 [K])", "Para sumar o restar 5 grados: T + (5 [ΔC])"),
])
def test_mismatched_units_are_the_real_ones(line, message):
    """Al escribir y con Ctrl+R, que decía «adimensional frente a adimensional»."""
    assert message in error(line)
    with pytest.raises(ValueError) as info:
        solve_sheet(line)
    assert message in str(info.value) and "adimensional" not in str(info.value)


def test_the_proposed_way_to_add_degrees_works():
    assert values("T = 20 [C]\nT + (5 [ΔC])")[-1].to("degC").magnitude == pytest.approx(25)
    assert values("T = [20, 30] [C]\nT + (5 [ΔC])")[-1].to("degC").magnitude == pytest.approx([25, 35])


def test_matrices_keep_the_matrix_product():
    import sympy as sp
    assert evaluate("[1 2; 3 4]*[5; 6]", {}) == sp.Matrix([17, 39])
    assert evaluate("[1 2; 3 4]*[1 2; 3 4]", {}) == sp.Matrix([[7, 10], [15, 22]])
    assert evaluate("[1 2 3]*2", {}) == sp.Matrix([[2, 4, 6]])
    F, = values("[1 2; 3 4] [kN] * [5; 6]")
    assert F.magnitude == sp.Matrix([17, 39])


def test_ctrl_r_works_with_columns():
    results, session, _ = solve_sheet("V = [1, 2] [V]\nI = [1, 4] [A]\nR = V/I\nx + y = 3\nx - y = 1\nsum(R)")
    assert format_result(session["R"]) == "[1 Ω, 0.5 Ω]" and session["x"] == pytest.approx(2)
    assert format_result(results[-1].value) == "1.5 Ω"


# --- Lo de siempre, con listas ---

X, Y = [1.0, 2.0, 3.0, 4.0, 5.0], [2.1, 3.9, 6.2, 7.8, 10.1]
LISTS = [
    ("linear([[2, 1], [1, 3]], [3, 5])", lambda: systems.linear([[2, 1], [1, 3]], [3, 5])),
    ("linear([[2, 0], [0, 4]], b)", lambda: systems.linear([[2, 0], [0, 4]], [Q(2.0, "kN"), Q(4.0, "kN")])),
    ("gauss([[2, 1], [1, 3]], [3, 5])", lambda: systems.gauss([[2, 1], [1, 3]], [3, 5])),
    ("gauss([[2, 0], [0, 4]], b)", lambda: systems.gauss([[2, 0], [0, 4]], [Q(2.0, "kN"), Q(4.0, "kN")])),
    ("det([[2, 1], [1, 3]])", lambda: systems.det([[2, 1], [1, 3]])),
    ("inv([[2, 1], [1, 3]])", lambda: systems.inv([[2, 1], [1, 3]])),
    ("autovalores([[2, 1], [1, 3]])", lambda: systems.eigen([[2, 1], [1, 3]])),
    ("rk4_sis(['v', '-u'], [0, 1], 0.1, 5)", lambda: odes.rk4_system(["v", "-u"], [0, 1], 0.1, 5)),
    ("euler_sis(['v', '-u'], [0, 1], 0.1, 5)", lambda: odes.explicit_euler_system(["v", "-u"], [0, 1], 0.1, 5)),
    ("trapecios([1, 2, 4], h=0.5)", lambda: calculus.trapezoid([1, 2, 4], h=0.5)),
    ("simpson([1, 2, 4], h=0.5)", lambda: calculus.simpson([1, 2, 4], h=0.5)),
    ("simpson38([1, 2, 4, 7], h=0.5)", lambda: calculus.simpson38([1, 2, 4, 7], h=0.5)),
    ("flotacion([0, 3, 4, 3, 0], h=5)", lambda: naval.waterplane([0, 3, 4, 3, 0], h=5)),
    ("carena_cuadernas([0, 10, 12, 10, 0], h=5)", lambda: naval.sections_volume([0, 10, 12, 10, 0], h=5)),
    ("carena_flotaciones([0, 10, 12], h=1)", lambda: naval.waterlines_volume([0, 10, 12], h=1)),
    ("describir(X)", lambda: stats.describe(X)), ("ic_media(X)", lambda: stats.ci_mean(X)),
    ("contraste_medias(X, Y)", lambda: stats.test_two_means(X, Y)),
    ("ajuste_lineal(X, Y)", lambda: stats.fit_linear(X, Y)), ("ajuste_pol(X, Y)", lambda: stats.fit_poly(X, Y)),
    ("ajuste_exp(X, Y)", lambda: stats.fit_exp(X, Y)), ("ajuste_pot(X, Y)", lambda: stats.fit_power(X, Y)),
    ("grafica_ajuste(ajuste_lineal(X, Y))", lambda: stats.fit_plot(stats.fit_linear(X, Y))),
]


@pytest.mark.parametrize("text, direct", LISTS, ids=[text for text, _ in LISTS])
def test_functions_get_the_same_lists_as_always(text, direct):
    session = {"X": X, "Y": Y, "b": evaluate(replace_units("[2, 4] [kN]"), {})}

    def outcome(calculate):
        try:
            return format_result(calculate())
        except Exception as problem:
            return error_text(problem)
    assert outcome(lambda: evaluate(text, dict(session))) == outcome(direct)
    assert outcome(lambda: evaluate(text.replace("X", "(X*2/2)").replace("Y", "(Y + 0)"), dict(session))) == outcome(direct)


def test_every_function_gets_a_list_and_not_an_array(monkeypatch):
    """Ninguna función de las de siempre ve un array: una columna con unidad le llega como lista de cantidades."""
    from sextant.evaluator import _with_lists
    given = evaluate(replace_units("[1, 2] [V]"), {})
    seen = _with_lists(lambda *args, **named: (args, named))([given, [3, 4]], given, y0=given)
    volts = [Q(1.0, "V"), Q(2.0, "V")]
    assert seen == (([volts, [3, 4]], volts), {"y0": volts}) and "linear" in SHORTCUTS


# --- Huecos ---

def test_gaps_stay_in_their_row():
    a, b = stats.Column([1.0, NAN, 3.0, 4.0]), stats.Column([2.0, 5.0, 6.0])
    a.file = b.file = "datos.csv"
    result = evaluate("a*b^0", {"a": a, "b": b})     # b acaba antes: su última celda también falta
    assert str(result) == "[1.0, nan, 3.0, nan]" and result.file == "datos.csv"
    assert str(evaluate("log(a)*0 + 1", {"a": a})) == "[1.0, nan, 1.0, 1.0]"
    volts = evaluate(replace_units("a*2 [V]"), {"a": a})
    assert format_result(a) == "[1, —, 3, 4]" and format_result(volts) == "[2 V, —, 6 V, 8 V]"
    assert "nan" not in value_latex(volts)[0] and "\\text{—}" in value_latex(volts)[0]
    with pytest.raises(ValueError, match=r"filas: 2 \(de 4\)\. Así no se puede calcular sum"):
        evaluate("sum(a)", {"a": a})


# Todas las cuentas de la Hoja que admiten una columna, con una a la que le falta el tercer dato.
WITH_GAPS = [
    "sum(d.y)", "max(d.y)", "min(d.y)", "media(d.y)", "desviacion(d.y)", "describir(d.y)", "media(d.y*2)", "sum(d.y/d.x)",
    "ic_media(d.y)", "ic_media(d.y, sigma=1)", "ic_varianza(d.y)", "contraste_media(data=d.y, mu=20)",
    "contraste_varianza(data=d.y, sigma2=4)", "contraste_medias(d.x, d.y)", "contraste_varianzas(d.x, d.y)",
    "anova(d.x, d.y)",
    "ajuste_lineal(d.x, d.y)", "ajuste_pol(d.x, d.y)", "ajuste_exp(d.x, d.y)", "ajuste_pot(d.x, d.y)",
    "ajuste('a*x + b', d.x, d.y)", "trapecios(d.y, h=1)", "simpson(d.y, h=1)", "simpson38(d.y, h=1)",
    "flotacion(d.y, h=1)", "carena_cuadernas(d.y, h=1)", "carena_flotaciones(d.y, h=1)",
    "linear([[2, 1], [1, 3]], [d.y[1], d.y[2]])", "gauss([[2, 1], [1, 3]], [d.y[1], d.y[2]])",
    "det([[d.y[2], 1], [1, 3]])", "inv([[d.y[2], 1], [1, 3]])", "autovalores([[d.y[2], 1], [1, 3]])",
    "d.y*2", "sqrt(d.y)", "d.y", "d.y[2]", "d.y[2]*2", "abs(d.y[2])",
]


@pytest.fixture
def gap_csv(tmp_path):
    path = tmp_path / "huecos.csv"
    path.write_text("x,y,V [V],u(V) [V]\n1,10,1,0.1\n2,20.5,2,0.1\n3,,,\n4,41,4,0.1\n5,49,5,0.1\n6,61,6,0.1\n7,70,7,0.1\n",
                    encoding="utf-8")
    return path


@pytest.mark.parametrize("column", ["y", "V"])
@pytest.mark.parametrize("code", WITH_GAPS)
def test_a_gap_never_gives_nan(gap_csv, code, column):
    line = evaluate_sheet(f"d = columnas('{gap_csv.as_posix()}')\n{code.replace('d.y', f'd.{column}')}")[0][1]
    shown = line.error or f"{result_text(line)}\n{format_result(line.value)}\n{value_latex(line.value)[0]}"
    assert not re.search(r"\bnan\b", shown, re.I), shown
    if line.error is None and getattr(line.value, "stat", None) in ("describe", "interval", "variance_interval", "test", "anova"):
        assert "Filas sin dato, que no cuentan: 3 (1 de 7)" in line.warning
    if getattr(line.value, "stat", None) == "fit":
        assert "Filas sin usar, porque les falta x o y: 1" in format_result(line.value)


def test_csv_columns_with_unit_and_uncertainty(tmp_path):
    path = tmp_path / "ensayo.csv"
    path.write_text("t [s];V [V];u(V) [mV];I [mA];u(I) [%];T [°C];k;raro [zz]\n0;1,0;20;100;1;20;1;1\n1;2,1;20;200;2;22;2;2\n"
                    "2;3,0;30;300;1;24;3;3\n", encoding="utf-8")
    text = (f"d = columnas('{path.as_posix()}')\nd.V\nd.t*2\nd.I\nR = d.V/d.I\nm = media(d.V)\nd.T + 0 [K]\nd.k*2\n"
            "d.c1*2\nd.raro\nW = d.V\nW - d.V\nW/d.I*d.I")
    for results in (evaluate_sheet(text)[0], solve_sheet(text)[0]):
        assert [r.error for r in results if r.error] == []
        table, V, t, I, R, m, T, k, alias, odd, W, zero, same = results
        assert result_text(V) == "[1.00 ± 0.02, 2.10 ± 0.02, 3.00 ± 0.03] V"
        assert t.uncertainty is None and k.uncertainty is None and table.uncertainty is None      # sin u(...), sin ±
        assert result_text(t) == "[0 s, 2 s, 4 s]" and k.value == [2, 4, 6] and odd.value == [1, 2, 3]
        assert I.uncertainty.u == pytest.approx([1, 4, 3])                       # el % es de cada valor
        assert R.value.to("ohm").magnitude.tolist() == pytest.approx([10, 10.5, 10])
        assert R.uncertainty.u == pytest.approx([10 * math.hypot(0.02, 0.01), 10.5 * math.hypot(0.02 / 2.1, 0.02),
                                                 10 * math.hypot(0.01, 0.01)], rel=1e-3)
        assert m.uncertainty.u == pytest.approx(math.sqrt(0.02**2 + 0.02**2 + 0.03**2) / 3)
        assert [name for name, *_ in m.uncertainty.parts] == ["d.V"]
        assert alias.uncertainty.u == pytest.approx([0.04, 0.04, 0.06])          # d.c1 es d.V
        assert W.uncertainty.u == same.uncertainty.u == pytest.approx([0.02, 0.02, 0.03])
        assert zero.uncertainty.u == pytest.approx([0, 0, 0], abs=1e-15)
    shown = format_result(results[0].value)
    assert "Con incertidumbre: V, I" in shown and "no se entiende o falta: raro [zz]" in shown


def test_a_csv_with_units_gives_the_same_fit_with_units(tmp_path):
    """Los ajustes no saben todavía de unidades: reciben los números del archivo, como en la v1.2.0."""
    path = tmp_path / "a.csv"
    path.write_text("I [A],V [V]\n1,2.1\n2,3.9\n3,\n4,8.1\n5,\n", encoding="utf-8")
    d = stats.read_columns(str(path))
    line = evaluate_sheet(f"d = columnas('{path.as_posix()}')\najuste_lineal(d.I, d.V)")[0][1]
    plain = stats.fit_linear(d.I, d.V)
    assert line.value.params == plain.params and line.value.skipped == plain.skipped == 2
    assert line.value.equation == plain.equation and [str(u) for u in line.value.param_units] == ["ohm", "volt"]


@pytest.mark.parametrize("cells, message", [
    ("V [V],u(V) [V]\n1,0.1\n2,\n", "A u(V) le falta el dato en las filas 2"),
    ("V [V],u(V) [V]\n1,-0.1\n", "no puede ser negativa"),
])
def test_wrong_uncertainties_in_a_csv(tmp_path, cells, message):
    path = tmp_path / "a.csv"
    path.write_text(cells, encoding="utf-8")
    assert message in error(f"d = columnas('{path.as_posix()}')")


def test_mean_and_deviation_with_units():
    *_, m, s, T, mT, sT, described, m0, s0 = values(
        "R = [10, 12, 14] [ohm]\nmedia(R)\ndesviacion(R)\nT = [20, 22, 24] [C]\nmean(T)\nstdev(T)\ndescribir(R)\n"
        "media([1 2 6])\ndesviacion([2, 4, 4, 4, 5, 5, 7, 9])")
    assert (m, s) == (Q(12.0, "ohm"), Q(2.0, "ohm")) and mT == Q(22.0, "degC") and sT == Q(2.0, "delta_degC")
    assert (described.mean, described.s, described.max) == (Q(12.0, "ohm"), Q(2.0, "ohm"), Q(14.0, "ohm"))
    assert described.var == Q(4.0, "ohm**2") and "x̄ = 12 Ω, s = 2 Ω (n = 3)" in format_result(described)
    assert m0 == 3 and s0 == pytest.approx(math.sqrt(32 / 7))           # entre n − 1, no entre n
    assert "al menos 2 datos" in error("desviacion([1])")


def test_media_can_still_be_a_variable():
    """Son nombres corrientes: una hoja guardada que los use de variable, también como incógnita, sigue igual."""
    first, second, both = values("media = media([1, 3])\nmedia([5, 7])\nmedia*2")
    assert (first, second, both) == (2, 6, 4)
    _, session, _ = solve_sheet("media + desviacion = 3\nmedia - desviacion = 1")
    assert session["media"] == pytest.approx(2) and session["desviacion"] == pytest.approx(1)


SHEET_WITH_GAPS = "d = columnas('{}')\nf = ajuste_lineal(d.x, d.y)\ns_1 = describir(d.V)\nR = d.V/(2 [A])\nd.V\nV = [1, 2] ± 0.1 [V]\nP = V^2/(3 [ohm])"


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="hace falta LaTeX")
def test_latex_says_the_rows_left_out(gap_csv, tmp_path):
    """El resumen de un ajuste y el de describir dicen las filas que sobran, en los dos idiomas, y todo compila."""
    path = write_sheet(tmp_path / "hoja.sx", SHEET_WITH_GAPS.format(gap_csv.as_posix()))
    es, en = tmp_path / "es.tex", tmp_path / "en.tex"
    assert CliRunner().invoke(app, ["latex", str(path), "-d", "-o", str(es)]).exit_code == 0
    english("latex", str(path), "-d", "-o", str(en))
    running = []
    for file, fit, sample in ((es, "Filas sin usar, porque les falta x o y", "Filas sin dato, que no cuentan"),
                              (en, "Rows not used", "Rows without a value, left out")):
        text = file.read_text(encoding="utf-8")
        assert fit in text and sample in text and not re.search(r"\bnan\b", text)
        running.append(subprocess.Popen(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", file.name],
                                        cwd=tmp_path, stdout=subprocess.PIPE))
    for process in running:
        output = process.communicate(timeout=120)[0].decode("utf-8", "replace")
        assert process.returncode == 0, output[-1500:]


@pytest.mark.parametrize("text", ["V = [1, 2] [V]\nI = [1, 4] [A]\nV = R*I", "a = [1, 2]\nb + a = 3",
                                  "a = [1, 2]\nb + c + a = 3\nb - c + a = 1"])
def test_an_equation_with_columns_is_not_solved(text):
    assert "con columnas no se despeja" in error(text) or "sistema" in error(text)
    with pytest.raises(ValueError, match="con columnas no se despeja"):
        solve_sheet(text)


def test_a_comprehension_keeps_the_uncertainty():
    line = evaluate_sheet("V = [1, 2] ± 0.1 [V]\nW = [v^2 for v in V]")[0][1]
    assert line.uncertainty.u == pytest.approx([0.2, 0.4]) and line.uncertainty.unit == "V²"


# --- La incertidumbre del aparato: ± comun(...) ---

@pytest.mark.parametrize("line, u", [
    ("[1, 2] ± 1 [%] [V]", [0.01, 0.02]), ("[1, 2] [V] ± 1 [%]", [0.01, 0.02]), ("[1, 2] ± comun(1 [%]) [V]", [0.01, 0.02]),
    ("[1, 2] ± 3 ± comun(4) [V]", [5, 5]), ("[1, 2] ± [3, 0] ± common(4) [V]", [5, 4]), ("[1, 2] +/- comun(4) [V]", [4, 4]),
    ("([1, 2] ± 3 ± comun(4)) [V]", [5, 5]), ("[1, 2] ± 3 [V] ± comun(4000 [mV])", [5, 5]),
    ("[-1, 2] ± 3 [%] ± comun(4 [%]) [V]", [0.05, 0.1]), ("[1, 2] ± comun(1 [%])", [0.01, 0.02]), ("230 ± 1 [%] [V]", 2.3),
])
def test_ways_of_writing_the_uncertainty(line, u):
    (result,), _ = evaluate_sheet(f"V = {line}")
    assert result.error is None and result.uncertainty.u == pytest.approx(u)
    assert sheet_format(f"V = {line}") == (3 if isinstance(u, list) else 2)


@pytest.mark.parametrize("line, message", [
    ("230 ± comun(1) [V]", "en una columna"), ("[1, 2] ± comun(-1) [V]", "no puede ser negativa"),
    ("[1, 2] ± comun(1) ± 2 [V]", "van con comas"), ("[1, 2] ± 1 ± 2 [V]", "van con comas"),
    ("[20, 30] ± comun(1 [%]) [C]", "no tiene sentido"), ("[1, 2] ± comun(1 [A]) [V]", "A frente a V"),
])
def test_wrong_instrument_uncertainties(line, message):
    assert message in error(f"V = {line}")


def test_the_instrument_moves_every_row_together():
    text = "V = [1, 2, 3] ± 0.03 ± comun(0.01) [V]\nmedia(V)\nV - V[0]\nG = [1, 2, 3] ± comun(1 [%]) [V]\nG/G[0]\nmedia(G)"
    for results in (evaluate_sheet(text)[0], solve_sheet(text)[0]):
        _, mean, apart, _, ratio, scaled = results
        assert mean.uncertainty.u == pytest.approx(math.hypot(0.03 / math.sqrt(3), 0.01))
        assert [name for name, *_ in mean.uncertainty.parts] == ["V", "V (aparato)"]
        assert apart.uncertainty.u == pytest.approx([0, 0.03 * math.sqrt(2), 0.03 * math.sqrt(2)], abs=1e-12)
        assert ratio.uncertainty.u == pytest.approx([0, 0, 0], abs=1e-12)       # el 1 % alarga todas igual
        assert scaled.uncertainty.u == pytest.approx(0.02)


def test_instrument_uncertainty_in_a_csv(tmp_path):
    path = tmp_path / "aparato.csv"
    path.write_text("V [V];u(V) [V];u_comun(V) [%];I [A];u_common(I) [mA];k;u(k) [%]\n"
                    "1,0;0,03;1;0,1;1;10;5\n2,0;0,03;1;0,2;1;20;5\n;;;0,3;1;30;5\n", encoding="utf-8")
    table, V, I, k, mean = evaluate_sheet(f"d = columnas('{path.as_posix()}')\nd.V\nd.I\nd.k\nmedia(d.I)")[0]
    assert V.uncertainty.u[:2] == pytest.approx([math.hypot(0.03, 0.01), math.hypot(0.03, 0.02)])
    assert I.uncertainty.u == pytest.approx([1e-3] * 3) and mean.uncertainty.u == pytest.approx(1e-3)
    assert k.uncertainty.u == pytest.approx([0.5, 1, 1.5])
    assert [name for name, *_ in mean.uncertainty.parts] == ["d.I (aparato)"]
    assert "Con incertidumbre: V, k, I" in format_result(table.value)


def test_the_uncertainty_matches_a_random_simulation():
    """100 000 ensayos al azar, con el error de cada lectura y el del aparato, frente a lo que propaga la Hoja."""
    import numpy as np

    v, i = np.array([1.0, 2.1, 2.9, 4.2]), np.array([0.1, 0.2, 0.3, 0.4])
    rng, n = np.random.default_rng(1), 100_000
    V = v + rng.normal(0, 0.02, (n, 4)) + rng.normal(0, 0.03, (n, 1))           # ± 0.02 ± comun(0.03)
    I = i * (1 + rng.normal(0, 0.005, (n, 4)) + rng.normal(0, 0.01, (n, 1)))    # ± 0.5 % ± comun(1 %)
    away = I - I.mean(axis=1, keepdims=True)
    slope = (away * V).sum(axis=1) / (away**2).sum(axis=1)
    x = np.log(I) - np.log(I).mean(axis=1, keepdims=True)
    power = (x * np.log(V)).sum(axis=1) / (x**2).sum(axis=1)
    simulated = [V.mean(axis=1), V - V[:, :1], V / I, slope, V.mean(axis=1) - slope * I.mean(axis=1), power]

    text = ("V = [1, 2.1, 2.9, 4.2] ± 0.02 ± comun(0.03)\nI = [0.1, 0.2, 0.3, 0.4] ± [0.0005, 0.001, 0.0015, 0.002] ± comun(1 [%])\nmedia(V)\n"
            "V - V[0]\nV/I\nf = ajuste_lineal(I, V)\nf.params[0][1]\nf.params[1][1]\nfit_power(I, V).params[1][1]")
    results = evaluate_sheet(text)[0]
    assert [r.error for r in results if r.error] == []
    for result, draws in zip([*results[2:5], *results[6:]], simulated):
        assert result.uncertainty.u == pytest.approx(draws.std(axis=0).tolist(), rel=0.02, abs=1e-12)
