"""Incertidumbres en la Hoja: V = 230 ± 2 [V]."""

import math

import pytest
from typer.testing import CliRunner

from sextant import sheet
from sextant.cli import app
from sextant.modules.thermo import state
from sextant.recovery import write_copy
from sextant.sheet import (
    evaluate_sheet, newer_format_warning, read_sheet, result_text, solve_sheet, write_sheet,
)
from sextant.uncertainty import has_plus_minus, parse_datum, part_rows, rounded
from test_i18n import english

POWER = "V = 230 ± 2 [V]\nR = 50 ± 1 [ohm]\nP = V^2/R [W]"


def live(text: str) -> list:
    return evaluate_sheet(text)[0]


def solved(text: str) -> list:
    return solve_sheet(text)[0]


both = pytest.mark.parametrize("results", [live, solved])


# --- El dato ---

@pytest.mark.parametrize("code, value, u, tail", [
    ("V = 230 ± 2 [V]", "230", 2, " [V]"),
    ("V = 230 +/- 2 [V]", "230", 2, " [V]"),
    ("V = (230 ± 2) [V]", "230", 2, " [V]"),
    ("V = 230 [V] ± 2 [V]", "230", 2, " [V]"),
    ("V = 230 [V] ± 200 [mV]", "230", 0.2, " [V]"),
    ("V = 230 [V] ± 1 [%]", "230", 2.3, " [V]"),
    ("T = -10 [C] ± 0.5 [K]", "-10", 0.5, " [C]"),
    ("eta = 85 ± 2 [%]", "85", 2, " [%]"),            # el corchete es de los dos números
    ("eta = 85 [%] ± 2 [%]", "85", 2, " [%]"),        # y no el 2 % de 85
    ("n = 1.5e-3 ± 2e-5", "1.5e-3", 2e-5, ""),
])
def test_parse_datum(code, value, u, tail):
    datum = parse_datum(code)
    assert (datum.value, datum.tail) == (value, tail)
    assert datum.u == pytest.approx(u)


def test_unit_after_the_name():
    [result] = live("P [bar] = 1000 ± 10 [kPa]")
    assert result_text(result) == "10 ± 0.1 bar"
    [result] = live("V [V] = 230 ± 1 [%]")
    assert result_text(result) == "230 ± 2.3 V"


@pytest.mark.parametrize("code, message", [
    ("P = 3*(2 ± 1)", "± va solo en un dato"),
    ("230 ± 2 [V]", "± va solo en un dato"),
    ("2*x = 10 ± 1", "± va solo en un dato"),
    ("T ~ 300 ± 2 [C]", "± va solo en un dato"),
    ("V = 230,5 ± 2 [V]", "los decimales llevan punto"),
    ("V = 230 ± -2 [V]", "no puede ser negativa"),
    ("T = 25 [C] ± 1 [%]", "escribe la incertidumbre en grados"),
    ("b = 5 [m] ± 1 [V]", "Las unidades no cuadran"),
])
def test_wrong_data(code, message):
    [result] = live(code)
    assert message in result.error and result.code == code
    with pytest.raises(ValueError, match="Línea 2: ") as error:
        solve_sheet("a = 1\n" + code)
    assert message in str(error.value) and error.value.line == 2


def test_plus_minus_in_comments_and_texts_is_not_a_datum():
    assert not has_plus_minus("texto('± 2')")
    assert [r.uncertainty for r in live('a = 2 "± 1"\nb = 3 // +/- 1')] == [None, None]
    [result] = live("a = 230 +- 2")       # Python válido desde siempre: 230 + (-2)
    assert result.value == 228 and result.uncertainty is None


# --- Propagación ---

@both
def test_power(results):
    voltage, resistance, power = results(POWER)
    assert [result_text(r) for r in (voltage, resistance, power)] == [
        "230 ± 2 V", "50 ± 1 Ω", "1058 ± 28 W"]
    assert power.uncertainty.u == pytest.approx(math.hypot(2*230/50*2, 230**2/50**2), rel=1e-3)
    assert part_rows(power.uncertainty) == [("R", "21 W", "57 %"), ("V", "18 W", "43 %")]
    assert voltage.code == "V = 230 ± 2 [V]" and power.warning is None


@both
def test_a_value_minus_itself_has_no_uncertainty(results):
    *_, zero, ratio = results("x = 3 ± 1\na = x - x\nb = x/x")
    assert (result_text(zero), result_text(ratio)) == ("0 ± 0", "1 ± 0")


@both
def test_lines_that_do_not_depend_on_the_datum(results):
    *_, other, sum_ = results("x = 3 ± 1\nb = 5 [m]\nc = 2*b")
    assert other.uncertainty is None and sum_.uncertainty is None
    assert result_text(sum_) == "10 m"


def test_reassigned_variable_stops_depending():
    *_, last = live("x = 3 ± 1\nx = 5\ny = 2*x")
    assert last.uncertainty is None


@both
def test_temperature_in_celsius_and_coolprop(results):
    *_, h = results("T1 = 300 ± 2 [C]\nP1 = 10 ± 0.1 [bar]\ne1 = estado('Water', P=P1, T=T1)\nh1 = e1.h")

    def enthalpy(pressure, temperature):
        found = state("Water", P=f"{pressure} bar", T=f"{temperature} C")
        return found.h.to("kJ/kg").magnitude

    parts = [(enthalpy(10.1, 300) - enthalpy(9.9, 300)) / 2, (enthalpy(10, 302) - enthalpy(10, 298)) / 2]
    assert h.uncertainty.u == pytest.approx(math.hypot(*parts), rel=1e-6)
    assert result_text(h) == "3051.6 ± 4.3 kJ/kg"


def test_system_with_unknowns():
    text = "x + y = a\nx - y = b\na = 10 ± 0.3 [m]\nb = 2 ± 0.4 [m]\nx*1"
    results, _, report = solve_sheet(text)
    assert result_text(results[-1]) == "6.00 ± 0.25 m"       # u = √(0.3² + 0.4²)/2
    assert report.uncertainties["y"].u == pytest.approx(0.25)
    assert dict(sheet.solution_rows(report))["y"] == "4.00 ± 0.25 m"


def test_system_keeps_the_solution_near_the_guess():
    results = solved("x^2 = a\na = 4 ± 0.4\nx ~ -1")
    assert result_text(results[0]) == "-2.00 ± 0.10"


def test_live_equation():
    *_, volume = live("W = 100 ± 3 [kJ]\nP = 2 [bar]\nP * V [m^3] = W")
    assert result_text(volume) == "0.500 ± 0.015 m³"


# --- Cuándo no es de fiar, o no la hay ---

def test_not_linear_is_warned():
    *_, square = live("x = 0 ± 1\ny = x^2")
    assert result_text(square) == "0 ± 0" and "no varía en línea recta con x" in square.warning


def test_result_on_one_side_only():
    *_, h = live("x1 = 0.99 ± 0.02\nh = estado('Water', P=10 [bar], x=x1).h")
    assert "solo hay resultado hacia un lado" in h.warning
    assert h.uncertainty.u == pytest.approx(0.02 * 2014.6, rel=1e-3)     # x·h_fg a 10 bar


def test_no_result_on_either_side():
    text = "x = 0 ± 2\ny = sqrt(1 - abs(x))\nz = asin(abs(x))"
    *_, z = live(text)
    assert z.value == 0 and z.uncertainty.u is None
    assert "al variar x no hay resultado" in z.warning and result_text(z) == "0"


def test_only_real_numbers():
    _, complex_, module, state_ = live(
        "r = 3 ± 1\nZ = rect(r, 30)\nm = abs(Z)\ne = estado('Water', P=1 [bar], T=r*100 [K])")
    assert "números reales" in complex_.uncertainty.note and complex_.warning is None
    assert result_text(module) == "3.0 ± 1.0"
    assert state_.error or "números reales" in state_.uncertainty.note


@both
def test_the_shifted_sheets_do_not_write_files(results, tmp_path, monkeypatch):
    """La gráfica guardada es la del dato tal cual, y no se vuelve a guardar con él movido."""
    saved = []
    monkeypatch.setattr("sextant.modules.plot.export",
                        lambda p, file, view=None: saved.append(p.series[0].ys[-1]) or file)
    results("a = 3 ± 1\nplot(a*x, (x, 0, 1), file='g.pdf')\nb = 2*a")
    assert saved == [pytest.approx(3)]


def test_sweep_uses_the_central_value():
    *_, table = solved("P = 3 ± 1\ny = 2*P\nbarrido(P, 1, 5, y, n=3)")
    assert table.error is None and table.value.columns[1].values == [2, 6, 10]


def test_cache_does_not_repeat_the_shifted_sheets(monkeypatch):
    calls = []
    original = sheet.evaluate
    monkeypatch.setattr(sheet, "evaluate", lambda *args: calls.append(args[0]) or original(*args))
    cache = {}
    evaluate_sheet(POWER + "\nq = 5", cache)
    assert len(calls) == 4 + 8        # la hoja y, por cada dato, su línea y P dos veces
    calls.clear()
    results, _ = evaluate_sheet(POWER + "\nq = 6", cache)
    assert calls == ["q = 6"] and result_text(results[2]) == "1058 ± 28 W"


# --- Redondeo ---

@pytest.mark.parametrize("x, u, text", [
    (1058, 28.05, "1058 ± 28"),
    (3.14159, 0.0123, "3.142 ± 0.012"),
    (3.14159, 0.0996, "3.14 ± 0.10"),          # 0.0996 pasa a 0.10, no a 0.100
    (10584, 283, "10580 ± 280"),
    (-0.001, 0.25, "0.00 ± 0.25"),
    (1234567, 12345, "(1.235 ± 0.012)e6"),     # sin ceros que parezcan exactos
    (3e-9, 3e-11, "(3.000 ± 0.030)e-9"),
    (0, 0, "0 ± 0"),
])
def test_rounded(x, u, text):
    assert rounded(x, u) == text


# --- Archivos, CLI e idioma ---

def test_sx_format_2_only_with_uncertainties(tmp_path):
    path = write_sheet(tmp_path / "a.sx", POWER)
    assert read_sheet(path) == (POWER + "\n", 2)
    assert newer_format_warning(2) is None
    path = write_sheet(tmp_path / "b.sx", 'a = 1 "± 2"')
    assert read_sheet(path)[1] == 1


def test_recovery_copy_has_the_format_of_the_sheet(tmp_path):
    import json

    with (tmp_path / "x.lock").open("w+b") as lock:
        write_copy(lock, None, POWER, "")
    assert json.loads((tmp_path / "x.json").read_text(encoding="utf-8"))["format"] == 2


def test_solve_command(tmp_path):
    path = write_sheet(tmp_path / "p.sx", POWER + "\n2*P")
    result = CliRunner().invoke(app, ["solve", str(path)])
    assert result.exit_code == 0
    assert "1058 ± 28 W" in result.output and "2*P  →  2116 ± 56 W" in result.output
    assert "P: R 57 % · V 43 %" in result.output


def test_calc_explains_where_it_goes():
    result = CliRunner().invoke(app, ["calc", "230 ± 2"])
    assert result.exit_code == 1 and "± va solo en un dato" in " ".join(result.output.split())


def test_in_english(tmp_path):
    path = write_sheet(tmp_path / "p.sx", "x = 0 ± 1\ny = x^2\nz = 2*x")
    output = english("solve", str(path))
    assert "What each value contributes to the uncertainty" in output
    assert "does not vary in a straight line with x" in output
