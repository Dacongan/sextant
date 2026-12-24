from math import pi

import pytest

from sextant.modules.phasors import par, polar, power, rect, roots


def test_polar():
    r, ang = polar(3 + 4j)
    assert r == pytest.approx(5)
    assert ang == pytest.approx(53.130, abs=1e-3)


def test_rect():
    assert rect(5, 53.130102) == pytest.approx(3 + 4j)


def test_polar_rect_round_trip():
    z = -2 - 7j
    assert rect(*polar(z)) == pytest.approx(z)


def test_par_equal_resistors():
    assert par(10, 10) == pytest.approx(5)


def test_par_three_branches():
    assert par(10, 20, 20) == pytest.approx(5)


def test_par_short_circuit():
    assert par(10, 0) == 0


def test_par_resonance_raises():
    with pytest.raises(ValueError, match="Resonancia"):
        par(10j, -10j)


def test_power():
    s = power(230, rect(10, -30))
    assert s.real == pytest.approx(1991.86, abs=0.01)
    assert s.imag == pytest.approx(1150, abs=0.01)


def test_roots_of_minus_eight():
    result = roots(-8, 3)
    assert len(result) == 3
    assert any(z == pytest.approx(-2) for z in result)
    for z in result:
        assert z**3 == pytest.approx(-8)


# --- Con unidades (cantidades Pint) ---

def q(value, unit):
    from sextant.modules.units import registry
    return registry().Quantity(value, unit)


def test_polar_with_units_keeps_the_unit_in_the_magnitude():
    r, ang = polar(q(3 + 4j, "ohm"))
    assert r.to("ohm").magnitude == pytest.approx(5)
    assert ang == pytest.approx(53.130, abs=1e-3)
    assert isinstance(ang, float)


def test_rect_with_units_gives_the_complex_in_that_unit():
    v = rect(q(230, "volt"), 30)
    assert v.to("volt").magnitude == pytest.approx(199.186 + 115j, abs=1e-3)


@pytest.mark.parametrize("angle, unit", [(30, "degree"), (pi / 6, "radian"), (30, ""),
                                         (0.3, "bar / kilopascal")])
def test_rect_with_units_in_the_angle(angle, unit):
    v = rect(q(230, "volt"), q(angle, unit))
    assert v.to("volt").magnitude == pytest.approx(199.186 + 115j, abs=1e-3)
    assert rect(230, q(angle, unit)) == pytest.approx(199.186 + 115j, abs=1e-3)


@pytest.mark.parametrize("unit", ["volt", "percent", "ppm"])
def test_rect_rejects_an_angle_in_another_unit(unit):
    with pytest.raises(ValueError, match="El ángulo va en grados o en radianes"):
        rect(230, q(30, unit))


def test_polar_rect_round_trip_with_units():
    z = q(-2 - 7j, "ampere")
    back = rect(*polar(z))
    assert back.to("ampere").magnitude == pytest.approx(-2 - 7j)


def test_power_with_units_gives_volt_amperes():
    s = power(q(230, "volt"), rect(q(10, "ampere"), -30))
    s = s.to("volt * ampere").magnitude
    assert s.real == pytest.approx(1991.86, abs=0.01)
    assert s.imag == pytest.approx(1150, abs=0.01)


def test_roots_with_units():
    result = roots(q(-8, "volt"), 3)
    assert len(result) == 3
    for z in result:
        assert (z**3).to("volt").magnitude == pytest.approx(-8)


def test_par_with_units():
    z = par(q(10, "ohm"), q(10, "ohm"))
    assert z.to("ohm").magnitude == pytest.approx(5)


def test_par_mixing_units_and_plain_numbers_raises():
    with pytest.raises(Exception):
        par(q(10, "ohm"), 10)
