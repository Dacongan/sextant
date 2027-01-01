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


# --- Unidades eléctricas compuestas ---

import pytest  # noqa: E402

from sextant.modules.units import Q_, convert  # noqa: E402


@pytest.mark.parametrize("value, text", [
    (Q_(230, "V") / Q_(10, "ohm"), "23 A"),
    (1 / (Q_(314.159265, "Hz") * Q_(100, "uF")), "31.831 Ω"),
    (Q_(314.159265, "Hz") * Q_(10, "mH"), "3.1416 Ω"),
    (1 / Q_(10, "ohm"), "100 mS"),
    (Q_(230, "V") * Q_(10, "A"), "2.3 kVA"),
    (Q_(1e-4, "A") * Q_(1, "s") / Q_(1, "V"), "100 µF"),
    (Q_(2, "uF") * Q_(5, "V"), "10 µC"),
])
def test_compound_electric_units_are_simplified(value, text):
    assert format_result(value).replace("μ", "µ") == text


def test_complex_current_in_amperes():
    current = Q_(230, "V") / Q_(3 + 4j, "ohm")
    assert format_result(current) == "(27.6 - 36.8j  =  46.000 ∠ -53.13°) A"


def test_unit_written_by_user_is_kept():
    assert format_result(Q_(0.5, "A")) == "0.5 A"
    assert format_result(Q_(2000, "kVAr")) == "2000 kVAr"


def test_non_electric_units_are_not_touched():
    assert format_result(Q_(2, "kg/s") * Q_(100, "kJ/kg")) == "200 kJ/s"
    assert format_result(Q_(10, "V/m")) == "10 V/m"


@pytest.mark.parametrize("value, text", [
    (Q_(0.044568, "kg/s") * Q_(1121.9, "kJ/kg") / Q_(12.122, "kW"), "4.1248"),   # un COP
    (Q_(30, "kW") / Q_(500, "W"), "60"),
    (Q_(0.69, "kW") / (Q_(1000, "V") * Q_(1, "A")), "0.69"),                      # un factor de potencia
    (Q_(3 + 4j, "V") * Q_(1, "A") / Q_(2, "W"), "1.5 + 2j  =  2.5000 ∠ 53.13°"),
    (Q_(50, "Hz") * Q_(2, "s"), "100"),
])
def test_units_that_cancel_are_not_shown(value, text):
    assert format_result(value) == text


@pytest.mark.parametrize("value, text", [
    (Q_(3, "mm") / Q_(2, "m"), "1.5 mm/m"),        # una pendiente o una deformación
    (Q_(10, "g") / Q_(2, "kg"), "5 g/kg"),         # una humedad
    (Q_(25, "percent"), "25 %"),
    (Q_(30, "deg"), "30 deg"),
    (Q_(10, "kJ") / Q_(2, "kW"), "5 kJ/kW"),       # no se anulan: es un tiempo
    (convert("kPa", "psi"), "0.14504 psi/kPa"),    # un factor de conversión vale 1
    (convert("kWh", "kJ"), "3600 kJ/kWh"),
])
def test_proportions_and_angles_keep_their_unit(value, text):
    assert format_result(value) == text


def test_complex_quantity_without_imaginary_part():
    assert format_result(Q_(2.5 + 0j, "J")) == "2.5 J"


# --- Nombres de variables con formato (al estilo EES) ---

import pytest  # noqa: E402

from sextant.format import name_parts, pretty_name  # noqa: E402


@pytest.mark.parametrize("name, parts", [
    ("Q_dot", ("Q\u0307", "")),          # Q no tiene punto ya hecho: va el combinante encima
    ("m_dot_1", ("ṁ₁", "")),             # ṁ ya hecha (un solo carácter)
    ("Q_dot_in", ("Q\u0307", "in")),
    ("W_dot_net", ("Ẇ", "net")),
    ("x_ddot", ("ẍ", "")),
    ("x_bar", ("x̄", "")),
    ("v_hat", ("v̂", "")),
    ("Q_1", ("Q₁", "")),
    ("T_12", ("T₁₂", "")),
    ("T_sat", ("T", "sat")),
    ("W_neto", ("W", "neto")),           # antes Wₙₑₜₒ: las letras van a tamaño normal
    ("P_alta", ("P", "alta")),
    ("P_baja", ("P", "baja")),           # igual que P_alta, aunque b y j no tengan subíndice
    ("h_fg", ("h", "fg")),
    ("T_C", ("T", "C")),
    ("h_2s", ("h", "2s")),               # con alguna letra, todo el subíndice va aparte
    ("T_in_1", ("T", "in,1")),
    ("eta_th", ("η", "th")),
    ("rho", ("ρ", "")),
    ("Omega", ("Ω", "")),
    ("OMEGA", ("Ω", "")),
    ("delta_1", ("δ₁", "")),
    ("Delta_T", ("ΔT", "")),
    ("DELTA_h_1", ("Δh₁", "")),
    ("Delta_h_in", ("Δh", "in")),
    ("T_alpha", ("T", "α")),
    ("P1", ("P1", "")),                   # sin guion bajo no hay subíndice
    ("Vol_dot", ("Vol", "dot")),          # el adorno solo va sobre una letra
])
def test_name_parts(name, parts):
    assert name_parts(name) == parts


@pytest.mark.parametrize("name, shown", [
    ("T_1", "T₁"),
    ("Q_dot_in", "Q\u0307_in"),
    ("W_neto", "W_neto"),
    ("eta_th", "η_th"),
    ("T_in_1", "T_in,1"),
    ("Delta_T_1", "ΔT₁"),
])
def test_pretty_name_is_plain_text_with_underscore(name, shown):
    # en los errores y las notas no hay tenue: el subíndice con letras lleva su guion bajo
    assert pretty_name(name) == shown


@pytest.mark.parametrize("name", ["x", "x_", "_x", "a__b", "oMega"])
def test_pretty_name_leaves_what_cannot_be_written(name):
    assert pretty_name(name) == name


def test_matrix_with_unit():
    from sextant.format import short_result
    from sextant.modules.units import registry

    force = registry().Quantity(sp.Matrix([[1, 2], [3, 4]]), "kN")
    assert format_result(force) == "⎡1  2⎤\n⎢    ⎥ kN\n⎣3  4⎦"
    assert short_result(force) == "Matrix([[1, 2], [3, 4]]) kN"
    assert short_result(force / 4 * 1.0) == "Matrix([[0.25, 0.5], [0.75, 1.0]]) kN"
    exact = format_result(registry().Quantity(sp.Matrix([sp.Rational(1, 5), 1]), "m"))
    assert exact.count(" m") == 2 and "≈" in exact   # la exacta y la decimal
    assert format_result([1, 2] * registry().Quantity(3, "m")) == "[3 m, 6 m]"


def test_huge_integers():
    assert format_result(2**64) == "18446744073709551616"
    assert format_result(2**100000) == "9.9900e+30102"
