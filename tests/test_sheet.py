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


# --- Despejar una incógnita ---

def solved(text):
    """(nombre, valor, error, nota) de la última línea."""
    results, _ = evaluate_sheet(text)
    last = results[-1]
    return last.target, last.value, last.error, last.note


GAS = "P_1 = 5 [bar]\nW_12 = 30 [kJ]\n"


def test_equation_with_unit_on_the_unknown():
    name, value, error, note = solved(GAS + "P_1 * V_1 [m^3] = W_12")
    assert error is None and name == "V_1" and note == "despejada V_1"
    assert value.to("m^3").magnitude == pytest.approx(0.06)
    assert f"{value.units:~P}" == "m³"


def test_equation_unit_from_dimensional_analysis_and_dependencies():
    results, session = evaluate_sheet(GAS + "P_1 * V_1 = W_12\nV_1 [L]")
    assert session["V_1"].to("m^3").magnitude == pytest.approx(0.06)
    assert results[-1].value.magnitude == pytest.approx(60)
    # Si cambia P_1, se vuelve a despejar.
    cache = {}
    evaluate_sheet(GAS + "P_1 * V_1 = W_12", cache)
    _, session = evaluate_sheet(GAS.replace("5 [bar]", "10 [bar]") + "P_1 * V_1 = W_12", cache)
    assert session["V_1"].to("m^3").magnitude == pytest.approx(0.03)


def test_known_name_on_the_left_makes_an_equation():
    _, value, error, _ = solved(GAS + "W_12 = P_1 * V_1")
    assert error is None and value.to("m^3").magnitude == pytest.approx(0.06)
    # Con el nombre sin definir es una asignación normal (aquí, simbólica).
    assert solved("y = 2*x")[3] is None


def test_unit_after_a_number_belongs_to_the_number():
    name, value, error, _ = solved("P_1 = 5 [bar]\nP_1 * V_1 = 30 [kJ]")
    assert name == "V_1" and value.to("m^3").magnitude == pytest.approx(0.06)


def test_temperature_unknown_comes_out_in_celsius():
    _, value, error, _ = solved("m = 2 [kg]\ncp = 4.18 [kJ/kg·K]\nT_1 = 20 [C]\n"
                                "Q = 100 [kJ]\nQ = m*cp*(T_2 - T_1)")
    assert error is None and f"{value.units:~P}" == "°C"
    assert value.magnitude == pytest.approx(31.962, abs=1e-3)


def test_several_solutions_assign_the_positive_one():
    name, value, error, note = solved("x^2 = 4 [m^2]")
    assert value.to("m").magnitude == pytest.approx(2)
    assert "2 soluciones: -2 m, 2 m; se asigna 2 m" in note


def test_no_analytic_solution_goes_numeric():
    _, value, error, note = solved("cos(x) = x")
    assert value == pytest.approx(0.739085, abs=1e-6)
    assert "solución numérica" in note


@pytest.mark.parametrize("line, message", [
    ("V_3 + 1 [m^3] = W_12", "el lado izquierdo da m³ y el derecho J"),
    ("P_1 * V_1 [kJ] = W_12", "V_1 sale en m³ y [kJ] no es compatible"),
    ("P_1 * V_1 = T_1", "2 incógnitas (V_1, T_1): resolver sistemas llegará en la v0.7"),
    ("P_1 * 2 = W_12 / 3", "0 incógnitas"),
])
def test_equation_errors(line, message):
    _, value, error, _ = solved(GAS + line)
    assert value is None and message in error


def test_comparisons_and_keyword_arguments_are_not_equations():
    from sextant.solver import split_equation

    assert split_equation("a*b = c") == ("a*b", "c")
    assert split_equation("2 == 2") is None and split_equation("a <= b") is None
    assert split_equation("agua(P=10, T=300).h") is None
    assert split_equation("f('a=b')") is None
    assert values("2 == 2\nh = agua(P=10, T=300).h") [0] is True


def test_equation_with_state_attributes_keeps_units():
    name, value, error, _ = solved("e1 = estado('Water', P=10 [bar], T=300 [C])\n"
                                   "h2 = 2257.2 [kJ/kg]\n3 [MW] = m_3*(e1.h - h2)")
    assert error is None and f"{value.units:~P}" == "kg/s"
    assert value.magnitude == pytest.approx(3.7763, abs=1e-4)


def test_unknown_inside_a_function_is_for_v07():
    _, _, error, _ = solved("estado('Water', P=10 [bar], T=T_x).h = 3051.6 [kJ/kg]")
    assert "T_x va dentro de una función" in error and "T_x ~ 300 [C]" in error


def test_sheet_matrices():
    import sympy as sp

    text = "A = [2 1 -1; -3 -1 2; -2 1 2]\nb = [8; -11; -3]\nA**-1*b\nC = [1 2; 3]"
    a, b, x, c = values(text)
    assert x == sp.Matrix([2, 3, -1])
    assert c == "Fila 2: 1 elemento, se esperaban 2"
    target, used = line_names("x = A**-1*[1; b]")
    assert target == "x" and {"A", "b"} <= used


def test_sheet_matrix_with_units_is_an_error():
    *_, error = values("L = 2 [m]\nB = [L 1]")
    assert "no admiten unidades" in error
