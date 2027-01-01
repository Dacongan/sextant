import pytest

from sextant import __version__
from sextant.format import format_result
from sextant.modules.units import registry
from sextant.sheet import (bracket_units, evaluate_sheet, find_assignment, free_name,
                           line_names, newer_format_warning, read_sheet, replace_units,
                           split_comment, write_sheet)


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


def test_double_quotes_inside_parentheses_are_text():
    line = 'r = edo("y\'\' + 4*y = 0", "y(0)=1, y\'(0)=0")  "oscilador"'
    assert split_comment(line) == ('r = edo("y\'\' + 4*y = 0", "y(0)=1, y\'(0)=0")', "oscilador")


def test_other_quote_inside_a_text_does_not_count():
    assert split_comment("f('di \"hola\"') // nota") == ("f('di \"hola\"')", "nota")
    assert split_comment('f("a // b")') == ('f("a // b")', "")


def test_ode_with_apostrophes_in_the_sheet():
    results, _ = evaluate_sheet('r = edo("y\'\' + 4*y = 0", "y(0)=1, y\'(0)=0")  "oscilador"')
    assert results[0].error is None
    assert "cos(2*x)" in str(results[0].value)
    assert results[0].comment == "oscilador"


def test_unit_after_a_call_with_text():
    assert replace_units('a = f("y\'(0) [bar]") [m]') == """a = unidad(f("y'(0) [bar]"), 'm')"""


# --- Unidades ---

@pytest.mark.parametrize("code, expected", [
    ("P1 = 10 [bar]", "P1 = unidad(10, 'bar')"),
    ("x = 1e-3 [m]", "x = unidad(1e-3, 'm')"),
    ("W = m*(h1 - h2) [kJ]", "W = unidad(m*(h1 - h2), 'kJ')"),
    ("P1 [kPa]", "unidad(P1, 'kPa')"),
    ("F = [1; 2] [kN]", "F = unidad([1; 2], 'kN')"),
    ("A[0, 1] [kN] * 2 [m]", "unidad(A[0, 1], 'kN') * unidad(2, 'm')"),
    ("F = 10 [kN] * 2 [m]", "F = unidad(10, 'kN') * unidad(2, 'm')"),
    ("h = agua(P=10, T=300).h [kJ/kg]", "h = unidad(agua(P=10, T=300).h, 'kJ/kg')"),
])
def test_replace_units(code, expected):
    assert replace_units(code) == expected


@pytest.mark.parametrize("code", ["a = [1, 2]", "a[0]", "f([1, 2])", "v[x]", "2 + [m]"])
def test_brackets_that_are_not_units(code):
    assert replace_units(code) == code


def test_complex_number_with_unit_inside_a_call():
    """f(8+6j [ohm]) es un solo valor; lo que ya valía sigue igual."""
    assert replace_units("f(a, x=0.2+0.4j [ohm], y=1 [V])") == "f(a, x=unidad(0.2+0.4j, 'ohm'), y=unidad(1, 'V'))"
    assert replace_units("[10 [ohm], 8 - 6j [ohm]]") == "[unidad(10, 'ohm'), unidad(8 - 6j, 'ohm')]"
    assert replace_units("f(a + 6j [ohm], 1 [V])") == "f(a + unidad(6j, 'ohm'), unidad(1, 'V'))"
    assert replace_units("f(1 + 2j [%], 1 [V])") == "f(1 + unidad(2j, '%'), unidad(1, 'V'))"
    assert replace_units("f(3 + 4 [m], 1 [V])") == "f(3 + unidad(4, 'm'), unidad(1, 'V'))"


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


def test_use_before_definition_waits_for_the_system():
    results, _ = evaluate_sheet("b = a + 1\na = 2")
    assert results[0].kind == "system" and "sin valor: a" in results[0].error
    assert results[1].value == 2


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
    assert read_sheet(path) == (text, 1)


def test_sx_header_is_written_once(tmp_path):
    path = write_sheet(tmp_path / "a.sx", "a = 1")
    header = f"// sx-format: 1 · Sextant {__version__}\n"
    assert path.read_bytes() == (header + "a = 1\n").encode("utf-8")   # \n también en Windows
    write_sheet(path, "// sx-format: 1 · Sextant 0.8.0\na = 1\n")    # cabecera pegada
    assert path.read_text(encoding="utf-8") == header + "a = 1\n"
    write_sheet(path, "")
    assert read_sheet(path) == ("", 1)


def test_sx_without_header_is_version_1(tmp_path):
    path = tmp_path / "vieja.sx"
    path.write_text("// mi hoja\na = 1\n", encoding="utf-8")
    assert read_sheet(path) == ("// mi hoja\na = 1\n", 1)


def test_sx_bom_and_crlf(tmp_path):
    path = tmp_path / "windows.sx"
    path.write_bytes("\ufeff// sx-format: 1 · Sextant 0.8.0\r\na = 1\r\nb = 2\r\n".encode("utf-8"))
    assert read_sheet(path) == ("a = 1\nb = 2\n", 1)


def test_sx_newer_format_warns(tmp_path):
    path = tmp_path / "futura.sx"
    path.write_text("// sx-format: 4 · Sextant 2.0.0\na = 1\n", encoding="utf-8")
    text, version = read_sheet(path)
    assert (text, version) == ("a = 1\n", 4)
    warning = newer_format_warning(version)
    assert "usa el formato 4" in warning and "solo lee hasta el 3" in warning
    assert newer_format_warning(1) is None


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
    assert error is None and name == "V_1" and note == "despejada V₁"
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
    ("P_1 * V_1 = T_1", "2 incógnitas (V_1, T_1): es un sistema"),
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


def test_unknown_inside_a_function():
    name, value, error, _ = solved("estado('Water', P=10 [bar], T=T_x).h = 3051.6 [kJ/kg]")
    assert error is None and name == "T_x" and f"{value.units:~P}" == "°C"
    assert value.magnitude == pytest.approx(300, abs=0.1)
    # Dentro de una cuenta no se sabe su unidad: se pide el valor inicial.
    _, _, error, _ = solved("estado('Water', P=10 [bar], T=2*T_x).h = 3051.6 [kJ/kg]")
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
    assert "la unidad va detrás" in error


def matrix_with_unit(rows, unit):
    import sympy as sp

    return registry().Quantity(sp.Matrix(rows), unit)


@pytest.mark.parametrize("line, rows, unit", [
    ("F = [1 2; 3 4] [kN]", [[1, 2], [3, 4]], "kN"),
    ("F [kN] = [1 2; 3 4]", [[1, 2], [3, 4]], "kN"),
    ("F [kN] = [1; 2]*2", [[2], [4]], "kN"),
    ("F = [1 2; 3 4] [kg/s] * 2 [m/s]", [[2, 4], [6, 8]], "kg*m/s**2"),
    ("F = [20 30] [%]", [[20, 30]], "percent"),        # números escritos: ya están en %
])
def test_matrix_with_one_unit(line, rows, unit):
    value, = values(line)
    solved_value = solve_sheet(line)[0][0].value   # igual con Ctrl+R
    expected = matrix_with_unit(rows, unit)
    assert value.units == solved_value.units == expected.units
    assert value.magnitude == solved_value.magnitude == expected.magnitude


def test_matrix_product_keeps_the_order_with_units():
    # B*K y K*B son distintos: la unidad no puede cambiar el orden del producto.
    *_, left, right, u, force = values(
        "K = [2 1; 1 3] [kN/m]\nB = [0 1; 0 0]\nB*K\nK*B\nK**-1*([1; 2] [kN])\nB*([1; 2] [kN])")
    assert left == matrix_with_unit([[1, 3], [0, 0]], "kN/m")
    assert right == matrix_with_unit([[0, 2], [0, 1]], "kN/m")
    assert u.to("mm").magnitude.evalf(6) == matrix_with_unit([[200], [600]], "mm").magnitude.evalf(6)
    assert force == matrix_with_unit([[2], [0]], "kN")


def test_matrix_elements_and_conversion():
    element, converted, transposed, error, rows = values(
        "([1 2; 3 4] [kN])[0, 1]\n[1; 2] [kN] + 500 [N]*[1; 1]\ntranspose([1; 2] [kN])\n"
        "([1; 2] [kN]) [m]\nG [kN] = [1 2; 3]")
    assert element == registry().Quantity(2, "kN")
    assert converted.to("N").magnitude.evalf(6) == matrix_with_unit([[1500], [2500]], "N").magnitude.evalf(6)
    assert transposed == matrix_with_unit([[1, 2]], "kN")
    assert error == "No se puede pasar kN a m"
    assert rows == "Fila 2: 1 elemento, se esperaban 2"


def test_unit_after_a_list_goes_to_each_element():
    x, written = values("linear([[2, 0], [0, 4]], [2, 2]) [mm]\n[20, 30] [%]")
    assert x.tolist() == [registry().Quantity(1.0, "mm"), registry().Quantity(0.5, "mm")]
    assert written.tolist() == [registry().Quantity(20, "percent"), registry().Quantity(30, "percent")]


# --- Valores iniciales, límites y sistemas (v0.7) ---

from sextant.modules.units import Q_
from sextant.sheet import (block_rows, check_limits, guess_or_limits, limits_text,
                           solution_rows, solution_summary, solve_sheet)


@pytest.mark.parametrize("code, expected", [
    ("T2 ~ 300 [C]", ("guess", "T2", Q_(300, "degC"))),
    ("x2 ~ 0.5", ("guess", "x2", 0.5)),
    ("0 <= x2 <= 1", ("limits", "x2", (0, 1))),
    ("x2 >= 0", ("limits", "x2", (0, None))),
    ("x2 < 1", ("limits", "x2", (None, 1))),
    ("1 >= x2 >= 0", ("limits", "x2", (0, 1))),
    ("0 [bar] <= P2 <= 5 [bar]", ("limits", "P2", (Q_(0, "bar"), Q_(5, "bar")))),
])
def test_guess_and_limits_lines(code, expected):
    assert guess_or_limits(code) == expected


@pytest.mark.parametrize("code", ["a < b", "2 == 2", "P1 > 2*P2", "0 <= x2 >= 1", "x = 2",
                                  "agua(P=10, T=300).h > 3000", "a"])
def test_lines_that_are_not_guesses_or_limits(code):
    assert guess_or_limits(code) is None


def test_limits_text_and_check():
    assert limits_text("x2", (0, 1)) == "0 ≤ x2 ≤ 1"
    assert limits_text("x2", (0, None)) == "x2 ≥ 0"
    assert limits_text("P", (None, Q_(5, "bar"))) == "P ≤ 5 bar"
    assert check_limits("P", (None, Q_(5, "bar")), {"P": Q_(200, "kPa")}) == "✓ dentro"
    assert check_limits("x", (0, 1), {"x": 1.5}) == "✗ x = 1.5: fuera"
    assert check_limits("x", (0, 1), {}) is None


def test_live_sheet_shows_guesses_and_checks_limits():
    results, session = evaluate_sheet("T2 ~ 300 [C]\n0 <= x <= 1\nx = 2\ny >= 0")
    assert results[0].kind == "guess" and results[0].target == "T2" and "T2" not in session
    assert results[1].kind == "limits" and results[1].note == "✗ x = 2: fuera"
    assert results[3].note is None   # y no tiene valor


def test_live_equation_uses_its_guess_and_limits():
    _, value, error, note = solved("x ~ -1\nx^2 = 4")
    assert error is None and value == pytest.approx(-2)
    _, value, _, _ = solved("x <= 0\nx^2 = 4")
    assert value == pytest.approx(-2)


def test_lines_of_a_system_wait_for_ctrl_r():
    results, _ = evaluate_sheet("x + y = 3\nx - y = 1\nP_1*V_2 = T_9\na = 1/0\nb = a + 1\nb + c = 2")
    assert [r.kind for r in results[:2]] == ["system", "system"]
    # P_1, V_2 y T_9 solo salen en su línea: falta información, no es un sistema.
    assert results[2].kind is None and "3 incógnitas (P_1, V_2, T_9): es un sistema" in results[2].error
    # b falla porque a ha fallado: eso es un error de verdad, no un sistema.
    assert results[4].kind is None and results[5].kind is None


RANKINE = """"Turbina en cualquier orden"
h2 = estado('Water', P=P2, s=s1).h
s1 = estado('Water', P=P1, T=T1).s
P1 = 10 [bar]
T1 = 300 [C]
P2 = 0.1 [bar]
W = m*(h1 - h2) [kW]
h1 = estado('Water', P=P1, T=T1).h
3 [MW] = m*(h1 - h2)
m [kg/h]
0 <= m <= 10 [kg/s]"""


def test_solve_sheet_rankine_in_any_order():
    results, session, report = solve_sheet(RANKINE)
    assert session["h1"].to("kJ/kg").magnitude == pytest.approx(3051.6324, rel=1e-5)   # NIST, ver test_validation.py
    assert session["W"].to("kW").magnitude == pytest.approx(3000)
    assert results[1].kind == "solved" and results[1].target == "h2"
    assert results[8].target == "m" and "resuelve m · despejada" in results[8].note
    assert results[9].kind is None and results[9].value.to("kg/s").magnitude == pytest.approx(
        session["m"].to("kg/s").magnitude)
    assert results[10].kind == "limits" and results[10].note == "✓ dentro"
    assert ("P1", "10 bar") in solution_rows(report)
    assert block_rows(report)[0] == "1. P2 · directa · línea 6"
    assert solution_summary(report).startswith("8 incógnitas en 8 bloques · residuo máximo")


def test_solve_sheet_block_with_guess():
    text = "x ~ 1\ny ~ 1\nx^2 + y^2 = 5\nx*y = 2\nx >= 0\ny >= 0\nz = x + y"
    results, session, report = solve_sheet(text)
    # Desde x = y = 1 (jacobiano singular), con límites: least_squares y luego root afina.
    assert session["x"] == pytest.approx(2, abs=1e-12) and session["y"] == pytest.approx(1, abs=1e-12)
    assert session["z"] == pytest.approx(3)
    assert "bloque de 2 (x, y) · scipy least_squares, con límites" in results[2].note
    assert solution_summary(report).startswith("3 incógnitas en 2 bloques")


@pytest.mark.parametrize("text, line, message", [
    ("a = 1\nb = 1/0", 2, "División por cero"),
    ("T9 ~ 3\nx = 2", 1, "T9 tiene valor inicial, pero no sale en ninguna ecuación"),
    ("x = 2\nq <= 4", 2, "q tiene límites"),
    ("pi ~ 3\nx = 1", 1, "pi es un nombre del evaluador"),
    ("x + y = 3", None, "1 ecuación y 2 incógnitas: faltan ecuaciones para y"),
    ("2 + 2", None, "no tiene ecuaciones"),
])
def test_solve_sheet_errors(text, line, message):
    with pytest.raises(ValueError, match=message) as info:
        solve_sheet(text)
    assert getattr(info.value, "line", None) == line


TURBINE = """"Turbina: ¿a qué presión sale para dar 3 MW?"
3 [MW] = m*(h1 - h2)
h2 = estado('Water', P=P2, s=s1).h
h1 = estado('Water', P=P1, T=T1).h
s1 = estado('Water', P=P1, T=T1).s
m = 4 [kg/s]
P1 = 10 [bar]
T1 = 300 [C]
P2 ~ 1 [bar]
0.01 [bar] <= P2 <= 10 [bar]"""


def test_block_unknown_comes_out_in_the_unit_of_its_guess():
    results, session, report = solve_sheet(TURBINE)
    assert f"{session['P2'].units:~P}" == "bar"
    h2 = session["m"] * (session["h1"] - session["h2"])
    assert h2.to("MW").magnitude == pytest.approx(3)
    assert "bloque de 2 (P2, h2)" in results[1].note and results[9].note == "✓ dentro"
    _, session, _ = solve_sheet("estado('Water', P=P1, T=T2).h = 3051.6 [kJ/kg]\n"
                                "P1 = 10 [bar]\nT2 ~ 200 [C]")
    assert f"{session['T2'].units:~P}" == "°C"
    assert session["T2"].magnitude == pytest.approx(300, abs=0.1)


def test_line_names_with_a_windows_path():
    from sextant.sheet import line_names

    assert line_names(r"r1 = plot(f, (x, 0, 1), file='C:\Users\yo\f.pdf')") == ("r1", {"plot", "f", "x"})


def test_solution_and_blocks_show_pretty_names():
    results, session, report = solve_sheet("Q_dot_in = 2 [kW]\nm_dot*4 [kJ/kg] = Q_dot_in")
    assert ("Q_dot_in", "2 kW") in solution_rows(report)   # el nombre crudo: lo pinta quien lo muestra
    assert any("ṁ" in row for row in block_rows(report))


# --- convert, converttemp y unidades de ingeniería en la Hoja ---

def test_convert_multiplies_in_the_sheet():
    results, session = evaluate_sheet("h = 2326 [kJ/kg]\nq = h*convert('kJ/kg', 'Btu/lb')\n"
                                      "T = converttemp('C', 'F', 25)\n", {})[:2]
    assert not [r.error for r in results if r.error]
    assert f"{session['q'].units:~P}" == "Btu/lb"
    assert abs(session["q"].magnitude - 1000) < 0.001   # Pint usa la Btu ISO, no la IT
    assert round(session["T"].magnitude, 6) == 77


def test_plain_exponents_and_ees_dash_in_brackets():
    results, session = evaluate_sheet("V = 3600 [m3/h]\ncp = 4.18 [kJ/kg-K]\n", {})[:2]
    assert not [r.error for r in results if r.error]
    assert round(session["V"].to("m^3/s").magnitude, 9) == 1


def test_gauge_pressure_error_in_the_sheet():
    results = evaluate_sheet("P = 3 [barg]\n", {})[0]
    assert "manométrica" in results[0].error


# --- Porcentajes ---

@pytest.mark.parametrize("code, percent", [
    ("50 [%]", 50), ("-5 [%]", -5), ("(0.5) [%]", 0.5), ("1e-3 [%]", 0.001),   # escrito: ya es %
    ("sqrt(0.0625) [%]", 25), ("1/8 [%]", 12.5), ("k [%]", 25),                 # una cuenta: se pasa
    ("p [%]", 6.25), ("k + 5 [%] + 0.1", 40), ("2*k [%] + 0", 50),
    ("a1.HR [%]", 50), ("a1.HR [%] + 0", 50),                                   # HR ya va en %
])
def test_percent_of_a_number_and_of_a_calculation(code, percent):
    results, _ = evaluate_sheet(f"k = 0.25\np = 6.25 [%]\na1 = aire(T=25, HR=50)\n{code}")
    assert results[-1].error is None
    value = results[-1].value
    value = value.to("percent").magnitude if hasattr(value, "to") else 100 * value
    assert value == pytest.approx(percent)


def test_percent_in_equations_and_guesses():
    results, session, _ = solve_sheet(
        "eta_1 ~ 30 [%]\neta_1 = W/Q\nW = 2 [kW]\nQ = 8 [kW]\nx [%] = W/Q\ny = eta_1 [%]\n0 <= x <= 90 [%]")
    assert [r.error for r in results if r.error] == []
    for name in ("eta_1", "x", "y"):
        assert session[name].to("percent").magnitude == pytest.approx(25), name
    assert session["x"].units == session["y"].units == session["x"].to("percent").units


# --- Ángulos ---

@pytest.mark.parametrize("code, degrees", [
    ("atan(1) [deg]", 45), ("atan(1) [°]", 45), ("-atan(1) [deg]", -45), ("(atan (1)) [deg]", 45),
    ("asin(0.5) [deg]", 30), ("atan2(1, 1) [deg]", 45), ("acos(P/S) [deg]", 60),
    ("atan(1) [rad]", 45), ("atan(1) [deg] + 10 [deg]", 55),
    ("45 [deg]", 45), ("atan(1)*180/pi [deg]", 45), ("degrees(atan(1)) [deg]", 45),   # como antes
    ("fi [deg]", 45),                                          # el ángulo de pol ya va en grados
])
def test_arc_functions_convert_to_degrees(code, degrees):
    results, _ = evaluate_sheet(f"P = 1 [kW]\nS = 2 [kW]\nfi = pol(1+1j)[1]\n{code}")
    assert results[-1].error is None
    assert results[-1].value.to("degree").magnitude == pytest.approx(degrees)


def test_arc_in_degrees_can_be_used_in_other_lines():
    _, session = evaluate_sheet("phi = acos(0.8) [deg]\nfp = cos(phi)")
    assert float(session["fp"]) == pytest.approx(0.8)


@pytest.mark.parametrize("line", ["phi = atan(Q/P) [deg]", "phi [deg] = atan(Q/P)"])
def test_arc_in_degrees_in_a_system(line):
    _, session, _ = solve_sheet(f"{line}\nS*cos(phi) = P\nQ = 4 [kW]\nP = 3 [kW]")
    assert f"{session['phi'].units}" == "degree"
    assert session["phi"].magnitude == pytest.approx(53.1301, abs=1e-4)
    assert session["S"].to("kW").magnitude == pytest.approx(5)


# --- La unidad detrás del nombre: phi [deg] = 30 ---

@pytest.mark.parametrize("text, name, magnitude, unit", [
    ("phi [deg] = 30", "phi", 30, "degree"),
    ("phi [deg] = 2*15", "phi", 30, "degree"),
    ("phi [deg] = pi/6", "phi", 0.523599, "degree"),   # como phi = pi/6 [deg]
    ("phi [deg] = pi/6 [rad]", "phi", 30, "degree"),
    ("phi [deg] = atan(1)", "phi", 45, "degree"),
    ("phi [deg] = atan(4 [kW]/(3 [kW]))", "phi", 53.1301, "degree"),
    ("a = 30\nphi [deg] = a", "phi", 30, "degree"),
    ("P [bar] = 10", "P", 10, "bar"),
    ("P [bar] = 200 [kPa]", "P", 2, "bar"),
    ("P [bar] = 200 [kPa] + 1 [bar]", "P", 3, "bar"),
    ("T [C] = 25", "T", 25, "degree_Celsius"),
    ("T [C] = 300 [K]", "T", 26.85, "degree_Celsius"),
    ("eta [%] = 30", "eta", 30, "percent"),
    ("a = 0.3\neta [%] = a", "eta", 30, "percent"),
    ("h [%] = aire(T=25 [C], HR=50).HR", "h", 50, "percent"),
    ("W = 30 [kJ]\nP = 5 [bar]\nV [L] = W/P", "V", 60, "liter"),
])
def test_unit_after_the_name(text, name, magnitude, unit):
    """En vivo y con Ctrl+R da lo mismo que con la unidad al final de la línea."""
    results, live = evaluate_sheet(text)
    assert results[-1].error is None
    _, solved_session, _ = solve_sheet(text)
    for session in (live, solved_session):
        assert f"{session[name].units}" == unit
        assert session[name].magnitude == pytest.approx(magnitude, rel=1e-5)


@pytest.mark.parametrize("text", [
    "phi [deg] = 30",
    "a = 30\nphi [deg] = a",
    "a = 30\nphi = a [deg]",
    "a = 30\na = phi [deg]",
    "a = 30\nP [bar] = a",
    "a = 25\nT [C] = a",
    "a = 0.3\neta [%] = 2*a",
    "Q = 1\nP = 1\nphi [deg] = atan(Q/P)",
    "P = 2 [bar]\nP2 [kPa] = 3*P",
])
def test_unit_after_the_name_has_no_false_residual(text):
    """Todas las líneas se comprueban, con la misma unidad que se usó al resolver."""
    _, _, report = solve_sheet(text)
    assert [line for line, _ in report.residuals] == list(range(1, len(text.splitlines()) + 1))
    assert all(residual < 1e-9 for _, residual in report.residuals)


def test_unit_after_the_name_with_an_unknown_is_an_equation():
    text = "W = 30 [kJ]\nV = 2 [m^3]\nW [kJ] = P*V"
    results, live = evaluate_sheet(text)
    assert results[-1].target == "P"
    _, solved_session, _ = solve_sheet(text)
    for session in (live, solved_session):
        assert session["P"].to("kPa").magnitude == pytest.approx(15)


def test_unit_after_the_name_can_reassign():
    _, session = evaluate_sheet("P = 5 [bar]\nP [bar] = 3")
    assert session["P"].to("bar").magnitude == pytest.approx(3)


def test_unit_after_the_name_that_does_not_fit():
    results, _ = evaluate_sheet("W = 2 [kW]\nV [L] = W")
    assert results[-1].error == "No se puede pasar kW a L"


@pytest.mark.parametrize("text, expected", [
    ("P = 10 [bar]\nb = P + 3 [bar]", "(3 [bar])"),
    ("10 [bar] + 3 [m]", "Las unidades no cuadran: bar frente a m"),
    ("[1 2; 3 4]*[1; 2; 3]", "no casan: (2, 2) y (3, 1)"),
    ("P = 1,5 [bar]", "los decimales llevan punto"),
    ("1,5 + 2", "los decimales llevan punto"),
    ("sen(30)", "¿quieres decir sin?"),
    ("3(4)", "Falta un operador"),
    ("pol()", "faltan datos: z"),
    ("pol(z=3, w=2)", "«w»"),
    ("log(0)", "fuera del dominio"),
    ("exp(1000)", "demasiado grande"),
    ("[1, 2, 3][7]", "No hay ningún elemento"),
    ("T1 = 20 [C]\nT1 + T1", "kelvin"),
    ("estado('Water', P=-1 [bar], T=300 [C])", "mayor que cero"),
    ("estado('Water', P=1 [bar], T=-20 [C])", "congelado"),
    ("aire(T=25 [C], HR=50 [%], altitude=100000)", "atmósfera estándar"),
])
def test_errors_are_explained_in_spanish(text, expected):
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("error")      # ni un aviso de Python a la vista
        result = evaluate_sheet(text)[0][-1]
    assert expected in result.error


def test_square_root_keeps_the_unit():
    results, _ = evaluate_sheet("h = 10 [m]\nv = sqrt(2*9.81 [m/s^2]*h)\nP = (1, 5)")
    assert results[1].value.to("m/s").magnitude == pytest.approx(14.007, abs=1e-3)
    assert results[2].value == (1, 5)       # con paréntesis sí es una pareja


def test_table_step_with_unit():
    for step in ("10", "10 [K]", "10 [C]"):
        results, _ = evaluate_sheet(f"t = tabla('Water', 'satT', 10 [C], 50 [C], {step})")
        assert [round(T.magnitude) for T in results[0].value.T] == [10, 20, 30, 40, 50]


def test_odd_newlines_are_normal_ones(tmp_path):
    path = tmp_path / "a.sx"
    path.write_bytes("a = 1\x0cb = 2\u2028c = 3\r\n".encode())
    assert read_sheet(path)[0] == "a = 1\nb = 2\nc = 3\n"   # como los deja el editor
