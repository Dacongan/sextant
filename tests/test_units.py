import inspect
import re
import subprocess
import sys

import pytest

from sextant.modules.units import Q_, quantity, registry


def test_number_takes_default_unit():
    assert quantity(10, "bar") == Q_(10, "bar")


def test_text_with_unit():
    assert quantity("10bar", "bar").to("kPa").magnitude == pytest.approx(1000)
    assert quantity("1 MPa", "bar").to("bar").magnitude == pytest.approx(10)


def test_text_without_unit_takes_default():
    assert quantity("300", "degC") == Q_(300, "degC")


def test_c_is_celsius_not_coulomb():
    t = quantity("300C", "degC")
    assert t.to("K").magnitude == pytest.approx(573.15)
    assert quantity("-10 C", "degC").to("K").magnitude == pytest.approx(263.15)
    assert quantity("300 °C", "degC").to("K").magnitude == pytest.approx(573.15)


def test_f_is_fahrenheit():
    assert quantity("212F", "degC").to("degC").magnitude == pytest.approx(100)


def test_kelvin():
    assert quantity("300 K", "degC").to("K").magnitude == pytest.approx(300)


def test_decimal_comma():
    assert quantity("2,5 bar", "bar").magnitude == pytest.approx(2.5)


def test_middle_dot_divides_everything():
    s = quantity("7.1246 kJ/kg·K", "kJ/(kg*K)")
    assert s.to("J/(kg*K)").magnitude == pytest.approx(7124.6)


def test_quantity_passes_through():
    p = Q_(2, "MPa")
    assert quantity(p, "bar") is p


def test_incompatible_units():
    with pytest.raises(ValueError, match="compatibles"):
        quantity("300 C", "bar")
    with pytest.raises(ValueError, match="compatibles"):
        quantity(Q_(1, "m"), "bar")


@pytest.mark.parametrize("bad", ["", "bar", "diez bar", "10 patatas"])
def test_bad_text(bad):
    with pytest.raises(ValueError):
        quantity(bad, "bar")


def test_registry_is_shared():
    assert registry() is registry()


def test_import_does_not_load_pint():
    code = (
        "import sys\n"
        "import sextant.modules.units\n"
        "assert 'pint' not in sys.modules\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


# --- Electricidad ---

from sextant.modules.units import parse_unit  # noqa: E402


@pytest.mark.parametrize("text", ["VAr", "var", "VAR", "kVAr", "kvar", "MVAr"])
def test_reactive_power(text):
    assert parse_unit(text).dimensionality == registry().watt.dimensionality


def test_reactive_power_converts():
    assert (Q_(2, "kVAr")).to("VAr").magnitude == pytest.approx(2000)


@pytest.mark.parametrize("text, pint_name", [
    ("F", "farad"), ("mF", "millifarad"), ("uF", "microfarad"), ("µF", "microfarad"),
    ("nF", "nanofarad"), ("ohm", "ohm"), ("Ω", "ohm"), ("kΩ", "kiloohm"),
    ("mH", "millihenry"), ("VA", "volt_ampere"), ("kVA", "kilovolt_ampere"), ("mS", "millisiemens"),
])
def test_electric_units_in_brackets(text, pint_name):
    assert parse_unit(text) == registry().Unit(pint_name)


def test_bracket_f_is_farad_and_fahrenheit_needs_degree_sign():
    assert parse_unit("F") == registry().farad
    assert parse_unit("ºF") == registry().degF
    assert parse_unit("°F") == registry().degF
    assert parse_unit("C") == registry().degC


def test_threads_share_one_registry():
    # En un proceso nuevo, porque aquí el registro ya está creado.
    import subprocess
    import sys

    code = ("import threading\n"
            "from sextant.modules.units import registry\n"
            "gate, found = threading.Barrier(4), []\n"
            "def ask():\n"
            "    gate.wait()\n"
            "    found.append(registry())\n"
            "threads = [threading.Thread(target=ask) for _ in range(4)]\n"
            "[t.start() for t in threads]\n"
            "[t.join() for t in threads]\n"
            "print(len({id(r) for r in found}))\n")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.stdout.strip() == "1", out.stderr


# --- Unidades de ingeniería ---

from sextant.modules.units import GAUGE_UNITS, NEW_UNITS, SYNONYMS, convert, converttemp  # noqa: E402


# Valores en SI que salen de las definiciones exactas (pie, libra, g₀, galón, Btu IT).
@pytest.mark.parametrize("text, si, unit", [
    ("cfm", 0.3048**3 / 60, "m^3/s"), ("gpm", 231 * 0.0254**3 / 60, "m^3/s"),
    ("lpm", 1e-3 / 60, "m^3/s"), ("m3/h", 1 / 3600, "m^3/s"),
    ("CV", 75 * 9.80665, "W"), ("PS", 75 * 9.80665, "W"),
    ("TR", 12000 * 1055.05585262 / 3600, "W"), ("frig/h", 4184 / 3600, "W"),
    ("mca", 9806.65, "Pa"), ("mmca", 9.80665, "Pa"), ("kp/cm2", 98066.5, "Pa"),
    ("N/mm2", 1e6, "Pa"), ("psia", 6894.757, "Pa"), ("bara", 1e5, "Pa"),
    ("tep", 4.1868e10, "J"), ("MMBtu", 1055.05585262e6, "J"), ("btu", 1055.05585262, "J"),
    ("lbm", 0.45359237, "kg"), ("lbmol", 453.59237, "mol"),
    ("bbl", 42 * 231 * 0.0254**3, "m^3"), ("galUK", 4.54609e-3, "m^3"), ("cm4", 1e-8, "m^4"),
    ("Nm", 1, "N*m"), ("kNm", 1000, "N*m"), ("nudos", 1852 / 3600, "m/s"),
    ("RPM", 2 * 3.141592653589793 / 60, "rad/s"), ("ppb", 1e-9, ""),
    ("clo", 0.155, "m^2*K/W"), ("met", 58.2, "W/m^2"), ("MPa·√m", 1e6, "Pa*m^0.5"),
    ("R", 5 / 9, "K"), ("ºR", 5 / 9, "K"), ("°R", 5 / 9, "K"),
])
def test_engineering_units(text, si, unit):
    assert Q_(1, parse_unit(text)).to(unit).magnitude == pytest.approx(si, rel=1e-6)


@pytest.mark.parametrize("text", ["kJ/kg-K", "kJ/kgK", "kJ/kg/K", "kJ/kg·ºC", "kJ/kg-C",
                                  "kJ/kg·K", "kJ/(kg·K)"])
def test_ways_of_writing_specific_heat(text):
    assert Q_(1, parse_unit(text)).to("J/(kg*K)").magnitude == pytest.approx(1000)


@pytest.mark.parametrize("text", ["W/mK", "W/m-K", "W/m·K"])
def test_conductivity_is_not_per_millikelvin(text):
    assert Q_(1, parse_unit(text)).to("W/(m*K)").magnitude == pytest.approx(1)


def test_english_heat_transfer_coefficient():
    for text in ["Btu/h-ft^2-R", "BTU/h·ft2·ºF", "Btu/h·ft²·°F"]:
        assert Q_(1, parse_unit(text)).to("W/(m^2*K)").magnitude == pytest.approx(5.678263, rel=1e-6)


def test_every_new_unit_and_synonym_is_readable():
    for definition in NEW_UNITS:
        parse_unit(definition.split("=")[2].strip())
    for text in SYNONYMS:
        parse_unit(text)


@pytest.mark.parametrize("unit", GAUGE_UNITS)
def test_gauge_pressure_explains_what_to_do(unit):
    with pytest.raises(ValueError, match="manométrica"):
        parse_unit(unit)
    with pytest.raises(ValueError, match="manométrica"):
        quantity(f"3 {unit}", "bar")


# --- convert y converttemp ---

def test_convert_gives_the_factor():
    assert convert("ft^2", "in^2").magnitude == pytest.approx(144)
    assert convert("m3/h", "L/s").magnitude == pytest.approx(1 / 3.6)


def test_multiplying_by_convert_leaves_the_target_unit():
    h = Q_(2326, "J/g") * convert("J/g", "Btu/lb")
    assert h.units == registry().Unit("Btu/lb")
    assert h.magnitude == pytest.approx(1000)


def test_convert_kinetic_energy():
    energy = Q_(2, "kg") * Q_(300, "m/s")**2 / 2 * convert("m^2/s^2", "kJ/kg")
    assert energy.units == registry().kilojoule
    assert energy.magnitude == pytest.approx(90)


def test_convert_needs_the_same_dimension():
    with pytest.raises(ValueError, match="cosas distintas"):
        convert("bar", "m")


def test_convert_sends_temperatures_to_converttemp():
    for pair in [("C", "ºF"), ("C", "F"), ("K", "C")]:
        with pytest.raises(ValueError, match="converttemp"):
            convert(*pair)
    assert convert("F", "uF").magnitude == pytest.approx(1e6)   # aquí F es faradio
    assert convert("K", "R").magnitude == pytest.approx(1.8)


@pytest.mark.parametrize("args, expected", [
    (("C", "F", 25), 77), (("F", "C", 212), 100), (("C", "K", 0), 273.15), (("K", "R", 300), 540),
])
def test_converttemp(args, expected):
    assert converttemp(*args).magnitude == pytest.approx(expected)


def test_converttemp_takes_a_quantity():
    assert converttemp("C", "F", Q_(25, "degC")).magnitude == pytest.approx(77)
    with pytest.raises(ValueError, match="temperatura"):
        converttemp("C", "F", Q_(1, "bar"))
    with pytest.raises(ValueError, match="escala"):
        converttemp("C", "bar", 25)


# --- change_unit (sextant units) ---

from sextant.modules.units import change_unit  # noqa: E402


@pytest.mark.parametrize("text, unit, expected", [
    ("250 MPa", "ksi", 36.2594), ("25C", "F", 77), ("-40 C", "F", -40), ("2,5 bar", "kPa", 250),
    ("10 uF", "nF", 10000), ("1 F", "mF", 1000), ("100 m3/h", "L/min", 5000 / 3),
])
def test_change_unit(text, unit, expected):
    assert change_unit(text, unit).magnitude == pytest.approx(expected, rel=1e-5)


@pytest.mark.parametrize("text, unit, message", [
    ("250", "ksi", "número y su unidad"), ("250 MPa", "m", "No se puede pasar"),
    ("3 barg", "psi", "manométrica"), ("3 patatas", "psi", "desconocida"),
])
def test_change_unit_errors(text, unit, message):
    with pytest.raises(ValueError, match=message):
        change_unit(text, unit)


# --- Métodos de una matriz con unidad ---

def stiffness():
    """K = [2 1; 1 3] [kN/m], con determinante 5"""
    import sympy as sp

    return Q_(sp.Matrix([[2, 1], [1, 3]]), "kN/m")


@pytest.mark.parametrize("name, args, unit", [
    ("inv", (), "m/kN"), ("pinv", (), "m/kN"), ("det", (), "kN^2/m^2"), ("adjugate", (), "kN/m"),
    ("norm", (), "kN/m"), ("row", (0,), "kN/m"), ("col", (1,), "kN/m"),
])
def test_matrix_methods_keep_the_unit(name, args, unit):
    K = stiffness()
    result = getattr(K, name)(*args)
    assert result.units == Q_(1, unit).units
    assert result.magnitude == getattr(K.magnitude, name)(*args)


def test_adjugate_unit_depends_on_the_size():
    import sympy as sp

    assert Q_(sp.eye(3), "kN/m").adjugate().units == Q_(1, "kN^2/m^2").units


def test_conjugate_transpose_keeps_the_unit():
    import sympy as sp

    Z = Q_(sp.Matrix([[1, sp.I], [0, 2]]), "ohm")
    assert Z.H.units == Z.units
    assert Z.H.magnitude == Z.magnitude.H


def test_inverse_times_force_is_a_displacement():
    import sympy as sp

    u = stiffness().inv() * Q_(sp.Matrix([5, 10]), "kN")
    assert u.units == Q_(1, "m").units
    assert u.magnitude == sp.Matrix([1, 3])


def test_matrix_methods_match_the_functions():
    from sextant.modules.systems import det, inv

    K = stiffness()
    assert K.inv().units == inv(K).units and K.inv().magnitude == inv(K).magnitude
    assert K.det() == det(K)


@pytest.mark.parametrize("name", ["inv", "pinv", "det", "adjugate", "norm"])
def test_matrix_in_celsius_asks_for_kelvin(name):
    import sympy as sp

    with pytest.raises(ValueError, match="temperaturas en K"):
        getattr(Q_(sp.Matrix([[20, 10], [10, 30]]), "degC"), name)()


def test_row_of_a_matrix_in_celsius():
    import sympy as sp

    row = Q_(sp.Matrix([[20, 10], [10, 30]]), "degC").row(0)
    assert row.units == Q_(1, "degC").units and row.magnitude == sp.Matrix([[20, 10]])


@pytest.mark.parametrize("name", ["inv", "det", "row", "H"])
def test_a_number_with_unit_has_no_matrix_methods(name):
    with pytest.raises(AttributeError):
        getattr(Q_(5, "bar"), name)()


NO_UNIT, LENGTH = "(1 [m]/2 [m])", "3 [m]"


def test_no_message_says_dimensionless():
    """Un cociente sin unidad, o una unidad que no toca, en cada dato de cada función de la Hoja."""
    from sextant.evaluator import SHORTCUTS, error_text, evaluate
    from sextant.format import format_result
    from sextant.sheet import replace_units

    texts = {}
    for name, function in SHORTCUTS.items():
        size = len(inspect.signature(function).parameters)
        for call in [f"{name}({', '.join([value] * n)})" for n in range(1, size + 1) for value in (NO_UNIT, LENGTH)]:
            try:
                texts[call] = format_result(evaluate(replace_units(call), {}))
            except Exception as error:      # el error es lo que se mira
                texts[call] = error_text(error)
    assert len(texts) > 300
    assert {call: text for call, text in texts.items() if re.search("dimensionless|adimensional", text)} == {}


@pytest.mark.parametrize("call, shown", [
    ("elemento(1 [m]/1 [m])", "«1.0»"), ("elemento(3 [kW])", "«3 kW»"), ("t_student(2, 9 [m]/1 [m])", "(9 g.l.)"),
    ("estado('Water', T=300 [C], P=1 [m]/1 [m])", "«1.0» no tiene unidades compatibles con bar"),
    ("aire(T=25 [C], HR=50 [bar])", "«50 bar» no tiene unidades compatibles con %"),
    ("unidad(1 [m]/1 [m], 'kN')", "no lleva unidad: no se puede pasar a kN"),
    ("integral(x*(1 [m]/1 [m]), 0, 1)", "∫ 1.0*x dx de 0 a 1"),
])
def test_a_quantity_in_a_message_is_short(call, shown):
    from sextant.format import format_result
    from sextant.sheet import evaluate_sheet

    result = evaluate_sheet(call)[0][0]
    assert shown in (result.error or format_result(result.value))
