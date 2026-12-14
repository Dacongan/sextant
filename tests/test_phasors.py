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
