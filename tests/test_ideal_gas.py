"""Gas ideal: a baja presión coincide con el gas real, y cumple P·v = R·T siempre."""

from math import log

import pytest

from sextant.format import format_result, short_result
from sextant.modules.ideal_gas import ideal_gas
from sextant.modules.thermo import state
from sextant.sheet import evaluate_sheet, solve_sheet


def mag(q, unit):
    return q.to(unit).magnitude


@pytest.mark.parametrize("fluid", ["Air", "Nitrogen", "CarbonDioxide", "Water", "R134a"])
def test_matches_the_real_gas_at_low_pressure(fluid):
    ideal = ideal_gas(fluid, T=150, P="10 Pa")
    real = state(fluid, T=150, P="10 Pa")
    for name in ("h", "u", "s", "cp", "cv", "v", "c"):
        assert getattr(ideal, name).magnitude == pytest.approx(
            getattr(real, name).magnitude, rel=1e-5), name
    assert ideal.reference == real.reference


def test_enthalpy_does_not_depend_on_pressure():
    low, high = ideal_gas("aire", T=300, P=1), ideal_gas("aire", T=300, P=500)
    assert low.h == high.h and low.u == high.u and low.cp == high.cp
    R = mag(low.R, "kJ/(kg*K)")
    assert mag(low.s - high.s, "kJ/(kg*K)") == pytest.approx(R * log(500))
    assert mag(low.h - low.u, "kJ/kg") == pytest.approx(R * 573.15)


@pytest.mark.parametrize("pair", [
    ("T", "P"), ("T", "v"), ("T", "rho"), ("T", "s"), ("h", "P"), ("h", "v"), ("h", "s"),
    ("u", "P"), ("u", "v"), ("u", "s"), ("P", "v"), ("P", "rho"), ("P", "s"), ("v", "s"),
    ("rho", "s"),
])
def test_any_independent_pair_gives_the_same_state(pair):
    expected = ideal_gas("Air", T=500, P=8)
    st = ideal_gas("Air", **{name: getattr(expected, name) for name in pair})
    assert mag(st.T, "K") == pytest.approx(773.15, rel=1e-8)
    assert mag(st.P, "bar") == pytest.approx(8, rel=1e-7)


def test_isentropic_compression_of_a_monatomic_gas():
    """En el argón cp es constante: T2/T1 = (P2/P1)^((γ-1)/γ), con γ = 5/3."""
    one = ideal_gas("Argon", T="300 K", P=1)
    two = ideal_gas("Argon", P=10, s=one.s)
    assert one.gamma == pytest.approx(5 / 3, rel=1e-6)
    assert mag(two.T, "K") == pytest.approx(300 * 10 ** 0.4, rel=1e-6)


@pytest.mark.parametrize("props, message", [
    ({"T": 300}, "exactamente dos"),
    ({"T": 300, "h": 500}, "dependen unas de otras"),
    ({"h": 500, "u": 400}, "dependen unas de otras"),
    ({"v": 1, "rho": 1}, "deben ser distintas"),
    ({"T": 300, "x": 1}, "no tiene título"),
    ({"T": 2500, "P": 1}, "se sale del rango"),
    ({"h": 1e6, "P": 1}, "se sale del rango"),
    ({"P": 1000, "v": 10}, "se sale del rango"),
    ({"T": 300, "P": 0}, "mayor que cero"),
])
def test_clear_errors(props, message):
    with pytest.raises(ValueError, match=message):
        ideal_gas("Air", **props)


def test_approximate_mixtures_are_rejected():
    with pytest.raises(ValueError, match="R454B"):
        ideal_gas("R454B", T=20, P=1)


def test_format():
    text = format_result(ideal_gas("Air", T=300, P=10))
    assert text.startswith("Air · gas ideal · referencia CoolProp por defecto")
    assert "γ" in text and "compara diferencias" in text


# --- En la Hoja ---

COMPRESSOR = """e1 = gas_ideal('aire', T=300 [K], P=1 [bar])
P2 = 10*e1.P
e2s = gas_ideal('aire', P=P2, s=e1.s)
"""


def test_in_the_sheet():
    results, session = evaluate_sheet(COMPRESSOR + "w = e2s.h - e1.h")
    assert [r.error for r in results] == [None] * 4
    assert short_result(results[0].value) == "Air · gas ideal · referencia CoolProp por defecto …"
    # La entropía de e2s es la de e1, y el trabajo es el de la variación de entalpía.
    e1, e2s = session["e1"], session["e2s"]
    assert mag(e2s.s, "kJ/(kg*K)") == pytest.approx(mag(e1.s, "kJ/(kg*K)"))
    assert mag(session["w"], "kJ/kg") == pytest.approx(mag(e2s.h, "kJ/kg") - mag(e1.h, "kJ/kg"))


def test_as_an_unknown_with_ctrl_r():
    """Compresor con rendimiento 0,8 y la temperatura de salida T2 como incógnita."""
    sheet = COMPRESSOR + """T2 ~ 700 [K]
0.8 = (e2s.h - e1.h)/(e2.h - e1.h)
e2 = gas_ideal('aire', P=P2, T=T2)
"""
    values = solve_sheet(sheet)[2].values
    e1, e2s, e2 = values["e1"], values["e2s"], values["e2"]
    h2 = mag(e1.h, "kJ/kg") + (mag(e2s.h, "kJ/kg") - mag(e1.h, "kJ/kg")) / 0.8
    assert mag(e2.h, "kJ/kg") == pytest.approx(h2)
    assert mag(values["T2"], "K") == pytest.approx(
        mag(ideal_gas("aire", P=10, h=f"{h2} kJ/kg").T, "K"), abs=0.01)
