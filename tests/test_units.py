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
