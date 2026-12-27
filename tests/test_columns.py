"""Columnas de la Hoja: cuentas fila a fila, y las funciones que reciben listas, como siempre."""
import math

import pytest

from sextant.evaluator import SHORTCUTS, error_text, evaluate
from sextant.format import format_result
from sextant.latex import value_latex
from sextant.modules import calculus, naval, odes, stats, systems
from sextant.modules.units import registry
from sextant.sheet import evaluate_sheet, replace_units, solve_sheet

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
    with pytest.raises(ValueError, match=r"filas 2 \(de 4\): sum"):
        evaluate("sum(a)", {"a": a})
