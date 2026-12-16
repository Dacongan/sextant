import sympy as sp

from sextant.format import format_result


def test_complex_binomial_and_polar():
    assert format_result(10 + 5j) == "10 + 5j  =  11.180 ∠ 26.57°"


def test_complex_negative_imaginary():
    assert format_result(3 - 4j) == "3 - 4j  =  5.0000 ∠ -53.13°"


def test_complex_without_imaginary_is_real():
    assert format_result(2 + 0j) == "2"


def test_rounding_noise_is_hidden():
    assert format_result(-1 + 1.2246e-16j) == "-1"


def test_float_five_significant_figures():
    assert format_result(2.8284271247) == "2.8284"
    assert format_result(3051.63) == "3051.6"
    assert format_result(4.0) == "4"


def test_sympy_exact_and_approx():
    assert format_result(sp.sqrt(8)) == "2⋅√2\n≈ 2.8284"


def test_sympy_integer_has_no_approx():
    assert format_result(sp.Integer(4)) == "4"


def test_sympy_list():
    roots = [-sp.sqrt(2), sp.sqrt(2)]
    assert format_result(roots) == "[-√2, √2]\n≈ [-1.4142, 1.4142]"


def test_plain_list_and_tuple():
    assert format_result([1.0, 2.5]) == "[1, 2.5]"
    assert format_result((5.0, 53.130102)) == "(5, 53.13)"


def test_sympy_floats_five_figures():
    assert format_result(sp.Float("0.739085133215161")) == "0.73909"
    x = sp.Symbol("x")
    assert format_result([sp.Float("0.739085133215161"), 2 * x]) == "[0.73909, 2⋅x]"


def test_quantity_with_class_units():
    from sextant.modules.units import Q_

    assert format_result(Q_(3051.632, "kJ/kg")) == "3051.6 kJ/kg"
    assert format_result(Q_(7.12462, "kJ/(kg*K)")) == "7.1246 kJ/kg·K"
    assert format_result(Q_(300, "degC")) == "300 °C"
    assert format_result(Q_(0.25799, "m^3/kg")) == "0.25799 m³/kg"


def test_thermo_state_table():
    from sextant.modules.thermo import state

    text = format_result(state("agua", P=10, T=300))
    assert text.startswith("Water · vapor sobrecalentado · referencia IAPWS")
    assert "h   3051.6" in text and "W/m·K" in text and "Pa·s" in text
    assert "x   —" in text


def test_thermo_saturation_table():
    from sextant.modules.thermo import saturation

    text = format_result(saturation("R407C", P=5))
    assert "líquido (f)" in text and "fg" in text
    assert "deslizamiento = 6.2149 K" in text


def test_cengel_table_text():
    from sextant.modules.thermo import table

    text = format_result(table("agua", "satT", 350, 400, 25))
    lines = text.splitlines()
    assert lines[0] == "Water · Saturación por temperatura · referencia IAPWS"
    assert lines[1].split()[:3] == ["T", "P", "vf"]
    assert lines[2].split()[:3] == ["°C", "bar", "m³/kg"]
    assert lines[-1] == "Sin datos en: 375, 400"


def test_rounding_noise_is_zero_in_thermo_tables():
    from sextant.modules.thermo import state

    text = format_result(state("R134a", T=-40, x=0))
    assert "h   0 " in text or "h   0\n" in text


def test_air_and_process_text():
    from sextant.modules.psychro import air, mix, process, supply

    text = format_result(air(T=30, HR=50))
    assert text.startswith("Aire húmedo") and "kJ/kg a.s." in text and "HR              50" in text
    r = process(air(T=30, HR=80), air(T=14, HR=100), "10 m^3/min")
    text = format_result(r)
    assert "entrada" in text and "salida" in text and "(condensada)" in text and "SHF" in text
    assert format_result(mix(air(T=14, HR=100), 1, air(T=32, HR=60), 1)).startswith("Mezcla")
    assert format_result(supply(air(T=24, HR=50), 10, 3, 14)).startswith("Impulsión")


def test_infinity_has_no_approximation():
    assert format_result(sp.oo) == "∞"
    assert format_result(-sp.oo) == "-∞"
    assert format_result([sp.oo, sp.Integer(1)]) == "[∞, 1]"


def test_nan_and_complex_infinity_have_no_approximation():
    assert "≈" not in format_result(sp.zoo)
    assert "≈" not in format_result(sp.nan)


def test_short_result_is_one_line():
    import sympy as sp

    from sextant.evaluator import evaluate
    from sextant.format import short_result

    x = sp.Symbol("x")
    assert short_result(4) == "4"
    assert short_result(sp.sqrt(8)) == "≈ 2.8284"
    assert short_result(sp.Integral(sp.sin(x), x).doit() / x) == "-cos(x)/x"
    assert short_result(evaluate("agua(P=10, T=300)", {})).startswith("Water · vapor")
    assert short_result(evaluate("agua(P=10, T=300)", {})).endswith(" …")
    assert short_result(evaluate("plot(sin(x), (x, 0, 1))", {})) == "▸ gráfica 2D"


def test_matrix_exact_and_decimal():
    text = format_result(sp.Matrix([[sp.Rational(3, 5), 1]]))
    assert text.splitlines()[0] == "[3/5  1]"
    assert text.splitlines()[1:] == ["≈", "[0.6  1.0]"]
    assert format_result(sp.Matrix([[1, 2]])) == "[1  2]"
