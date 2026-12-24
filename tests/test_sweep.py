"""Tablas paramétricas: barrido(variable, desde, hasta, resultados)."""

import pytest
from typer.testing import CliRunner

from sextant.cli import app
from sextant.format import format_result, short_result
from sextant.menu import catalog, completions, signature_hint
from sextant.sheet import evaluate_sheet, solve_sheet
from sextant.sweep import parse_sweep


def table(text):
    """El barrido de la última línea de una hoja; falla si la línea da error."""
    last = solve_sheet(text)[0][-1]
    assert last.error is None, last.error
    return last.value


def error(text):
    return solve_sheet(text)[0][-1].error


def test_sweep_of_plain_numbers():
    t = table("a = 3\nb = a^2 + c\nc = 1\nbarrido(a, 0, 4, b, b/2, n=5)")
    assert [c.label for c in t.columns] == ["a", "b", "b/2"]
    assert t.columns[0].values == [0, 1, 2, 3, 4]
    assert t.columns[1].values == pytest.approx([1, 2, 5, 10, 17])
    assert t.columns[2].values == pytest.approx([0.5, 1, 2.5, 5, 8.5])
    assert t.failed == []


def test_sweep_keeps_the_solution_of_the_sheet():
    _, session, report = solve_sheet("a = 3\nb = a^2\nbarrido(a, 0, 4, b)")
    assert session["b"] == 9 and list(report.values) == ["a", "b"]


def test_sweep_units_of_the_variable_and_the_outputs():
    t = table("P = 2 [bar]\nV = 3 [m^3]\nW = P*V [kJ]\nbarrido(P, 100 [kPa], 3 [bar], W, W [MJ], n=3)")
    x, w, w_mj = t.columns
    assert (x.unit, x.values) == ("kPa", pytest.approx([100, 200, 300]))
    assert (w.unit, w.values) == ("kJ", pytest.approx([300, 600, 900]))
    assert (w_mj.label, w_mj.unit, w_mj.values) == ("W", "MJ", pytest.approx([0.3, 0.6, 0.9]))


def test_sweep_in_celsius_matches_each_state():
    from sextant.evaluator import evaluate

    t = table("T1 = 300 [C]\nh1 = estado('Water', P=10 [bar], T=T1).h\nbarrido(T1, 200 [C], 400 [C], h1, n=3)")
    assert t.columns[0].unit == "°C" and t.columns[0].values == [200, 300, 400]
    for T, h in zip(*(c.values for c in t.columns)):
        one = evaluate(f"estado('Water', P=unidad(10, 'bar'), T=unidad({T}, 'degC')).h", {})
        assert h == pytest.approx(one.to("kJ/kg").magnitude)
    assert t.columns[1].values[1] == pytest.approx(3051.6324, rel=1e-5)   # NIST, ver test_validation.py


def test_sweep_solves_a_block_at_each_point():
    # x + y = s, x*y = 2: la solución con x > y, partiendo del punto anterior.
    t = table("x ~ 3\ny ~ 1\nx + y = S\nx*y = 2\nS = 4\nbarrido(S, 3, 6, x, y, n=4)")
    for S, x, y in zip(*(c.values for c in t.columns)):
        assert x == pytest.approx((S + (S**2 - 8) ** 0.5) / 2) and x + y == pytest.approx(S)


def test_sweep_of_an_ac_circuit():
    t = table("U = 230 [V]\nf = 50 [Hz]\nR1 = 10 [ohm]\nL = 50 [mH]\n"
              "I1*(R1 + j*2*pi*f*L) = U\nbarrido(f, 0 [Hz], 100 [Hz], abs(I1) [A], n=3)")
    expected = [230 / abs(10 + 2j * 3.141592653589793 * f * 0.05) for f in (0, 50, 100)]
    assert t.columns[1].values == pytest.approx(expected) and t.columns[1].unit == "A"


def test_points_without_solution_stay_empty():
    t = table("a = 4\nb = 1/a\nbarrido(a, -1, 1, b, n=3)")
    assert t.columns[1].values == [-1, None, 1]
    assert len(t.failed) == 1 and t.failed[0][0] == 0 and "División por cero" in t.failed[0][1]
    text = format_result(t)
    assert "—" in text and "Puntos sin solución: 1 de 3" in text


def test_text_of_the_table():
    t = table("P_1 = 2 [bar]\nP_2 = 4 [bar]\neta = P_1/P_2 [%]\nbarrido(P_1, 1 [bar], 3 [bar], eta, n=3)")
    lines = format_result(t).splitlines()
    assert lines[0] == "Barrido de P₁: 3 puntos de 1 a 3 bar"
    assert lines[2].split() == ["P₁", "η"] and lines[3].split() == ["bar", "%"]
    assert lines[4].split() == ["1", "25"]
    assert short_result(t) == "▸ tabla de 3 puntos"


def test_plot_only_mixes_outputs_with_the_same_unit():
    t = table("P = 2 [bar]\nV = 3 [m^3]\nW = P*V [kJ]\nQ = 2*W\nk = P/(1 [bar])\n"
              "barrido(P, 1 [bar], 3 [bar], W, k, Q)")
    assert [s.label for s in t.plot.series] == ["W", "Q"]
    assert t.plot.labels == ("P [bar]", "W, Q [kJ]")


def test_csv_can_be_read_back(tmp_path):
    from sextant.modules.stats import read_columns

    path = tmp_path / "salida" / "tabla.csv"
    t = table(f"P = 2 [bar]\nV = 3 [m^3]\nW = P*V [kJ]\nbarrido(P, 1 [bar], 3 [bar], W, n=3, file='{path}')")
    assert t.file == str(path.resolve())
    assert path.read_text(encoding="utf-8").splitlines()[0] == "P [bar],W [kJ]"
    data = read_columns(str(path))
    assert data.P == [1, 2, 3] and data.W == pytest.approx([300, 600, 900])


def test_plot_is_exported(tmp_path):
    path = tmp_path / "g.pdf"
    table(f"a = 1\nb_1 = a^2\nbarrido(a, 0, 4, b_1, file='{path}')")
    assert path.read_bytes().startswith(b"%PDF")


@pytest.mark.parametrize("line, message", [
    ("barrido(b, 1, 2, a)", "Solo se puede barrer un dato"),
    ("barrido(q, 1, 2, a)", "Solo se puede barrer un dato"),
    ("barrido(a, 1 [bar], 2 [bar], b)", "no cuadran con las de a"),
    ("barrido(P, 1, 2, b)", "no cuadran con las de P"),
    ("barrido(P, 1 [bar], 2 [kg], b)", "no cuadran con las de P"),
    ("barrido(a, 1, 2)", "Escribe barrido"),
    ("barrido(2*a, 1, 2, b)", "Escribe barrido"),
    ("barrido(a, 1, 2, nada)", "Nombre desconocido: nada"),
    ("barrido(a, 1, 2, b + 2*j)", "no es un número real"),
    ("barrido(a, 1, 2, b, n=1)", "n es el número de puntos"),
    ("barrido(a, 1, 2, b, n=2.5)", "n es el número de puntos"),
    ("barrido(a, 1, 2, b, puntos=5)", "no admite «puntos»"),
    ("barrido(a, 1, 2, b, file='t.doc')", "No entiendo «t.doc»"),
    ("barrido(c, 0, 0, d)", "Ningún punto tiene solución"),
])
def test_sweep_errors(line, message):
    assert message in error(f"a = 1\nb = 2*a\nP = 2 [bar]\nc = 1\nd = 1/c\n{line}")


def test_an_error_in_the_sweep_does_not_lose_the_solution():
    results, session, _ = solve_sheet("a = 1\nbarrido(b, 1, 2, a)\nb = 2*a")
    assert session["b"] == 2 and results[1].error


def test_live_sheet_waits_for_ctrl_r():
    results, session = evaluate_sheet("a = 1\nbarrido(a, 1, 2, b)\nb = 2*a\nbarrido(a, 1)")
    assert results[1].kind == "system" and "Ctrl+R" in results[1].error
    assert session["b"] == 2
    assert results[3].kind is None and "Escribe barrido" in results[3].error


def test_a_name_in_a_sweep_does_not_count_as_an_equation():
    # «c» solo sale en una línea y en el barrido: es un nombre sin definir, no un sistema.
    results, _ = evaluate_sheet("a = 1\nb = a + c*d\nbarrido(a, 1, 2, c, d)")
    assert results[1].kind is None and "Ctrl+R" not in results[1].error


def test_sweep_cannot_be_assigned():
    with pytest.raises(ValueError, match="va sola en una línea"):
        solve_sheet("a = 1\nr = barrido(a, 1, 2, a)")


def test_parse_sweep():
    p = parse_sweep("barrido(P, unidad(1, 'bar'), unidad(9, 'bar'), eta, unidad(m, 'kg/h'), x**2, "
                    "estado('Water', P=P, x=1).h, n=20)")
    assert (p.name, p.n, p.file) == ("P", 20, "")
    assert [label for label, _ in p.outputs] == ["eta", "m", "x^2", "estado('Water', P=P, x=1).h"]
    assert p.outputs[1][1].startswith("unidad(m, ")


def test_tab_completes_it_but_the_menu_does_not_list_it():
    assert "barrido" in completions("bar")
    assert "barrido" not in [name for items in catalog().values() for name, _ in items]


def test_solve_command_prints_the_whole_table(tmp_path):
    path = tmp_path / "h.sx"
    path.write_text("a = 1\nb = a^2\nbarrido(a, 1, 3, b, n=3)", encoding="utf-8")
    result = CliRunner().invoke(app, ["solve", str(path)])
    assert result.exit_code == 0
    assert "Barrido de a: 3 puntos de 1 a 3" in result.output and "3  9" in result.output


def test_tab_hint_shows_an_example():
    assert "barrido(P1, 1 [bar], 9 [bar], eta" in signature_hint("barrido")
