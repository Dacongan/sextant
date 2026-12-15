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
