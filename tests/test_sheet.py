import pytest

from sextant.format import format_result
from sextant.modules.units import registry
from sextant.sheet import (bracket_units, evaluate_sheet, find_assignment, free_name,
                           line_names, read_sheet, replace_units, split_comment, write_sheet)


def values(text):
    """Valor (o error) de cada línea con código."""
    results, _ = evaluate_sheet(text)
    return [r.error or r.value for r in results if r.code]


# --- Comentarios ---

def test_comment_in_double_quotes():
    assert split_comment('P = 10 [bar] "presión de entrada"') == ("P = 10 [bar]", "presión de entrada")


def test_comment_after_slashes():
    assert split_comment("a = 2  // dato del enunciado") == ("a = 2", "dato del enunciado")


def test_whole_line_comment():
    assert split_comment('"Datos"') == ("", "Datos")


def test_single_quotes_are_text_not_comment():
    assert split_comment("sat('R134a', T=-10)") == ("sat('R134a', T=-10)", "")


# --- Unidades ---

@pytest.mark.parametrize("code, expected", [
    ("P1 = 10 [bar]", "P1 = unidad(10, 'bar')"),
    ("x = 1e-3 [m]", "x = unidad(1e-3, 'm')"),
    ("W = m*(h1 - h2) [kJ]", "W = unidad(m*(h1 - h2), 'kJ')"),
    ("P1 [kPa]", "unidad(P1, 'kPa')"),
    ("F = 10 [kN] * 2 [m]", "F = unidad(10, 'kN') * unidad(2, 'm')"),
    ("h = agua(P=10, T=300).h [kJ/kg]", "h = unidad(agua(P=10, T=300).h, 'kJ/kg')"),
])
def test_replace_units(code, expected):
    assert replace_units(code) == expected


@pytest.mark.parametrize("code", ["a = [1, 2]", "a[0]", "f([1, 2])", "v[x]", "2 + [m]"])
def test_brackets_that_are_not_units(code):
    assert replace_units(code) == code


@pytest.mark.parametrize("unit", ["C", "ºC", "°C"])
def test_celsius_in_brackets(unit):
    [t] = values(f"T = 25 [{unit}]")
    assert t == registry().Quantity(25, "degC")


def test_celsius_inside_compound_unit_is_a_difference():
    [cp] = values("cp = 4.18 [kJ/kg·C]")
    assert cp.to("kJ/(kg*K)").magnitude == pytest.approx(4.18)


def test_class_units_with_dot():
    [cp] = values("cp = 4.18 [kJ/kg·K]")
    assert cp.to("J/(kg*K)").magnitude == pytest.approx(4180)


def test_bracket_after_quantity_converts():
    assert values("P = 10 [bar]\nP [kPa]")[1].magnitude == pytest.approx(1000)


def test_incompatible_conversion_is_an_error():
    assert "No se puede pasar" in values("P = 10 [bar]\nP [m]")[1]


def test_unit_letters_can_be_variables():
    t = values("m = 2\ns = 3\nh = 4\ng = 5\nK = 6\nt = m*s*h*g*K")[-1]
    assert t == 720


def test_heat_with_units():
    text = "m = 2 [kg]\ncp = 4.18 [kJ/kg·K]\nT1 = 20 [C]\nT2 = 80 [C]\nQ = m*cp*(T2 - T1) [kJ]"
    q = values(text)[-1]
    assert q.magnitude == pytest.approx(501.6)
    assert format_result(q) == "501.6 kJ"


def test_complex_quantity_is_shown():
    [z] = values("z = (3+4j) [V]")
    assert format_result(z).endswith("V")


# --- Dependencias y evaluación ---

def test_line_names():
    assert line_names("W = m*(h1 - h2)") == ("W", {"m", "h1", "h2"})
    assert line_names("2 + a") == (None, {"a"})


def test_variables_chain_and_ans():
    results, session = evaluate_sheet("a = 2\nb = a*3\nb + 1\nans*10")
    assert [r.value for r in results] == [2, 6, 7, 70]
    assert session["b"] == 6 and session["ans"] == 70


def test_empty_and_comment_lines_give_nothing():
    results, _ = evaluate_sheet('\n"solo un comentario"\n')
    assert all(r.value is None and r.error is None for r in results)


def test_error_stays_on_its_line():
    results, session = evaluate_sheet("a = 1\nb = c + 1\nd = a + 1")
    assert results[1].error == "Nombre desconocido: c"
    assert results[2].value == 2 and "b" not in session


def test_use_before_definition_is_an_error():
    assert values("b = a + 1\na = 2")[0] == "Nombre desconocido: a"


def test_deleted_line_removes_its_variable():
    cache = {}
    evaluate_sheet("a = 2\nb = a", cache)
    results, session = evaluate_sheet("b = a", cache)
    assert "Nombre desconocido" in results[0].error and "a" not in session


def test_cache_reuses_unchanged_lines():
    cache = {}
    first, _ = evaluate_sheet("a = [1, 2]\nb = a + [3]\nc = 5", cache)
    second, _ = evaluate_sheet("a = [1, 2]\nb = a + [3]\nc = 6", cache)
    assert second[0].value is first[0].value
    assert second[1].value is first[1].value


def test_cache_recomputes_dependent_lines():
    cache = {}
    evaluate_sheet("a = 2\nb = a*10", cache)
    results, _ = evaluate_sheet("a = 3\nb = a*10", cache)
    assert results[1].value == 30


def test_symbolic_lines():
    results, _ = evaluate_sheet("k = 2\nsolve(x^2 - k, x)")
    assert len(results[1].value) == 2


def test_text_arguments_in_single_quotes():
    [h] = values("sat('Water', P=10).vapor.h")
    assert h.to("kJ/kg").magnitude == pytest.approx(2777, rel=1e-3)


# --- Archivos .sx ---

def test_sx_round_trip(tmp_path):
    text = 'P1 = 10 [bar]  "presión"\nT1 = 300 [C]\n'
    path = write_sheet(tmp_path / "ciclo", text)
    assert path.name == "ciclo.sx"
    assert read_sheet(path) == text


# --- Líneas que envían Termo y Psicro ---

@pytest.mark.parametrize("text, expected", [
    ("10 bar", "10 [bar]"), ("300C", "300 [C]"), ("-10 °C", "-10 [°C]"),
    ("1e5 Pa", "1e5 [Pa]"), ("12 g/kg", "12 [g/kg]"), ("50", "50"), (" 0.5 ", "0.5"),
])
def test_bracket_units(text, expected):
    assert bracket_units(text) == expected


def test_free_name_skips_names_in_use():
    text = 'e1 = 3\ne2 = 4  "e3 = 5 solo es un comentario"\nP == 2'
    assert free_name(text, "e") == "e3"
    assert free_name(text, "e", 5) == "e5"
    assert free_name("", "a") == "a1"


def test_find_assignment_ignores_comments():
    text = 'e1 = estado(\'Water\', P=10 [bar], T=300 [C])  "Termo"\nb = 2'
    assert find_assignment(text, "estado('Water', P=10 [bar], T=300 [C])") == "e1"
    assert find_assignment(text, "3") is None


def test_sent_state_lines_evaluate():
    results, session = evaluate_sheet(
        "e1 = estado('Water', P=10 [bar], T=300 [C])  \"Termo\"\n"
        "s1 = sat('R134a', ref='IIR', T=-10 [C])\n"
        "a1 = aire(T=25, HR=50, altitude=1500)  \"Psicro\"")
    assert [r.error for r in results] == [None, None, None]
    assert session["e1"].h.to("kJ/kg").magnitude == pytest.approx(3051.6, abs=0.1)
    assert session["a1"].P.to("kPa").magnitude == pytest.approx(84.56, abs=0.05)
