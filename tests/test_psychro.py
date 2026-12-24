import subprocess
import sys

import pytest

from sextant.modules.psychro import (
    air, chart, chart_point, cooling_coil, diagram, evaporative, mix, pressure_at, process,
    sensible, shf_line, steam, supply,
)
from sextant.modules.thermo import state


def mag(q, unit):
    return q.to(unit).magnitude


# --- Estados ---

def test_state_at_30C_50_percent():
    # Diagrama psicrométrico (1 atm): W ≈ 0.0133, h ≈ 64.3 kJ/kg, Twb ≈ 22.0 °C, Tdp ≈ 18.4 °C, v ≈ 0.877.
    a = air(T=30, HR=50)
    assert a.W == pytest.approx(0.0133, abs=2e-4)
    assert mag(a.h, "kJ/kg") == pytest.approx(64.3, abs=0.3)
    assert mag(a.Twb, "degC") == pytest.approx(22.0, abs=0.1)
    assert mag(a.Tdp, "degC") == pytest.approx(18.4, abs=0.1)
    assert mag(a.v, "m^3/kg") == pytest.approx(0.877, abs=2e-3)
    assert a.HR == pytest.approx(50)
    assert a.sat_degree == pytest.approx(a.W / a.Ws)
    assert mag(a.P, "kPa") == pytest.approx(101.325)


@pytest.mark.parametrize("props", [
    {"Twb": 22.0009, "T": 30},
    {"Tdp": 18.4508, "T": 30},
    {"W": 0.01337, "T": 30},
    {"h": 64.3557, "HR": 50},
    {"v": 0.87696, "HR": 50},
])
def test_any_pair_gives_the_same_state(props):
    assert mag(air(**props).T, "degC") == pytest.approx(30, abs=0.01)


def test_text_inputs_and_percent():
    a = air(T="303.15 K", HR="50%")
    assert mag(a.T, "degC") == pytest.approx(30)
    assert air(T=30, W="13.37 g/kg").HR == pytest.approx(50, abs=0.1)


def test_altitude():
    # Atmósfera estándar: a 1500 m, unos 84.6 kPa.
    assert mag(pressure_at(1500), "kPa") == pytest.approx(84.56, abs=0.05)
    high = air(altitude=1500, T=25, HR=50)
    low = air(T=25, HR=50)
    assert high.W > low.W   # a menos presión, más agua por kg de aire seco


def test_below_freezing():
    cold = air(T=-10, HR=80)
    assert 0 < cold.W < 0.002


@pytest.mark.parametrize("props, message", [
    ({"T": 25}, "dos datos"),
    ({"T": 25, "HR": 120}, "de 0 a 100"),
    ({"T": 25, "q": 1}, "desconocida"),
    ({"Twb": 20, "h": 50}, "no admite el par"),
    ({"T": 25, "W": 0.05}, "más agua"),
])
def test_bad_states(props, message):
    with pytest.raises(ValueError, match=message):
        air(**props)


def test_pressure_and_altitude_together():
    with pytest.raises(ValueError, match="no las dos"):
        air(P=100, altitude=500, T=25, HR=50)


# --- Procesos ---

def test_cooling_with_dehumidification_balances():
    """Balance de agua y de energía: lo que entra con el aire sale con el aire o con el condensado"""
    a, b = air(T=30, HR=80), air(T=14, HR=100)
    r = process(a, b, "10 m^3/min")
    dry_air = 10 / 60 / mag(a.v, "m^3/kg")                      # kg/s
    condensed = dry_air * (a.W - b.W)
    h_water = mag(state("agua", P="1 atm", T=14).h, "kJ/kg")    # el condensado sale a 14 °C
    removed = dry_air * (mag(a.h, "kJ/kg") - mag(b.h, "kJ/kg")) - condensed * h_water
    assert mag(r.m_da, "kg/s") == pytest.approx(dry_air)
    assert mag(r.water, "kg/s") == pytest.approx(-condensed)
    assert mag(r.Q, "kW") == pytest.approx(-removed, rel=1e-3)
    assert condensed > 0 and removed > 0


def test_adiabatic_mixing_balances():
    """Balance de aire seco, de agua y de energía, sin calor"""
    a, b = air(T=14, HR=100), air(T=32, HR=60)
    m = mix(a, "50 m^3/min", b, "20 m^3/min")
    ma, mb = 50 / mag(a.v, "m^3/kg"), 20 / mag(b.v, "m^3/kg")   # kg/min
    out = m.outlet
    assert mag(m.m_da, "kg/min") == pytest.approx(ma + mb)
    assert (ma + mb) * out.W == pytest.approx(ma * a.W + mb * b.W)
    assert (ma + mb) * mag(out.h, "kJ/kg") == pytest.approx(
        ma * mag(a.h, "kJ/kg") + mb * mag(b.h, "kJ/kg"))
    assert mag(m.V_out, "m^3/min") == pytest.approx((ma + mb) * mag(out.v, "m^3/kg"))
    assert 14 < mag(out.T, "degC") < 32


def test_sensible_heating():
    r = sensible(air(T=10, HR=70), "1000 m^3/h", 25)
    assert r.outlet.W == pytest.approx(r.inlet.W)
    assert r.SHF == pytest.approx(1)
    assert mag(r.water, "kg/h") == pytest.approx(0, abs=1e-9)
    assert mag(r.Q, "kW") > 0


def test_sensible_cooling_below_dew_point_is_refused():
    with pytest.raises(ValueError, match="rocío"):
        sensible(air(T=30, HR=80), 1, 20)


def test_cooling_coil_with_bypass():
    r = cooling_coil(air(T=27, HR=50), 1, adp=10, bypass=0.1)
    assert mag(r.outlet.T, "degC") == pytest.approx(10 + 0.1 * 17, abs=0.1)   # casi lineal en T
    assert mag(r.water, "kg/h") < 0 and mag(r.Q, "kW") < 0
    assert r.adp.HR == pytest.approx(100)


def test_steam_humidification_is_adiabatic():
    r = steam(air(T=20, HR=30), 1, HR=60)
    assert r.outlet.HR == pytest.approx(60, abs=0.01)
    assert mag(r.Q, "kW") == pytest.approx(0, abs=1e-6)   # la energía la trae el vapor
    assert mag(r.outlet.T, "degC") > 20                    # el vapor a 100 °C calienta un poco


def test_evaporative_cooling_keeps_wet_bulb():
    r = evaporative(air(T=36, HR=20), 1, efficiency=0.8)
    T1, Twb = 36, mag(r.inlet.Twb, "degC")
    assert mag(r.outlet.T, "degC") == pytest.approx(T1 - 0.8 * (T1 - Twb), abs=1e-6)
    assert mag(r.outlet.Twb, "degC") == pytest.approx(Twb, abs=0.01)
    assert mag(r.water, "kg/h") > 0
    by_hr = evaporative(air(T=36, HR=20), 1, HR=90)
    assert by_hr.outlet.HR == pytest.approx(90, abs=0.01)


def test_room_supply_meets_the_loads():
    room = air(T=24, HR=50)
    s = supply(room, 10, 3, 14)
    assert s.SHF == pytest.approx(10 / 13)
    assert mag(s.supply.T, "degC") == pytest.approx(14)
    check = process(s.supply, room, s.m_da)
    assert mag(check.Qs, "kW") == pytest.approx(10, rel=0.01)
    assert mag(check.Ql, "kW") == pytest.approx(3, rel=0.02)


def test_shf_line_of_one_is_horizontal():
    room = air(T=24, HR=50)
    assert shf_line(room, 1, 14).W == pytest.approx(room.W)


@pytest.mark.parametrize("call, message", [
    (lambda: cooling_coil(air(T=27, HR=50), 1, adp=10, bypass=1.2), "bypass"),
    (lambda: cooling_coil(air(T=30, HR=80), 1, adp=10, bypass=0.1), "niebla"),
    (lambda: steam(air(T=20, HR=30), 1, HR=60, W=0.01), "solo una"),
    (lambda: evaporative(air(T=36, HR=20), 1), "eficiencia"),
    (lambda: evaporative(air(T=36, HR=20), 1, efficiency=2), "de 0 a 1"),
    (lambda: shf_line(air(T=24, HR=50), 0, 14), "de 0 a 1"),
    (lambda: process(air(T=24, HR=50), air(T=30, HR=50), "3 m"), "caudal"),
    (lambda: mix(air(T=24, HR=50), 1, air(altitude=1000, T=24, HR=50), 1), "presión"),
])
def test_process_errors(call, message):
    with pytest.raises(ValueError, match=message):
        call()


# --- Diagrama ---

def test_chart_lines():
    lines = chart()
    assert [label for label, _ in lines["HR"]][-1] == "100 %"
    saturation = dict(lines["HR"])["100 %"]
    t, w = saturation[-1]
    assert t == 31 and 28 < w <= 30   # a 32 °C ya pasa de 30 g/kg: el diagrama se corta ahí
    for group in lines.values():
        for _, points in group:
            assert all(0 <= w <= 30 for _, w in points)


def test_chart_point():
    assert chart_point(air(T=30, HR=50)) == pytest.approx((30, 13.37), abs=0.01)


def test_diagram_joins_the_states(tmp_path):
    a1, a2 = air(T=30, HR=50), air(T=14, HR=95)
    d = diagram([a1, a2], file=str(tmp_path / "carta.pdf"))
    assert (tmp_path / "carta.pdf").stat().st_size > 1000
    process_line, dots = d.series[-2:]
    assert process_line.style == "main" and dots.style == "dots"
    assert (dots.xs[0], dots.ys[0]) == pytest.approx((30, 13.37), abs=0.01)
    assert process_line.xs == dots.xs and process_line.ys == dots.ys
    assert ("1", *chart_point(a1)) in d.texts and ("2", *chart_point(a2)) in d.texts
    assert "100%" in [t for t, _, _ in d.texts]
    assert sum(s.style == "guide" for s in d.series) == 10   # HR del 10 al 100 %
    assert {s.style for s in d.series} == {"guide", "faint", "main", "dots"}
    assert (d.xlim, d.ylim, d.yaxis) == ((-10, 50), (0, 30), "right")


def test_diagram_without_join_and_wider_limits():
    d = diagram([air(T=55, HR=10), air(T=20, HR=50)], join=False)
    assert not [s for s in d.series if s.style == "main"]
    assert d.xlim == (-10, 60)


def test_diagram_needs_one_pressure():
    with pytest.raises(ValueError, match="presiones distintas"):
        diagram([air(T=30, HR=50), air(T=30, HR=50, altitude=1500)])
    with pytest.raises(ValueError, match="no des P ni altitude"):
        diagram(air(T=30, HR=50), altitude=1500)


def test_empty_diagram_at_a_pressure_or_altitude(tmp_path):
    d = diagram()
    assert d.title == "Diagrama psicrométrico · P = 101.3 kPa"
    assert d.xlim == (-10, 50) and d.ylim == (0, 30)
    assert all(s.kind == "line" for s in d.series)          # sin puntos de estados
    assert all(not t[0].isdigit() for t in d.texts)        # solo las etiquetas de HR
    assert "84.56 kPa" in diagram(altitude=1500).title
    assert "80 kPa" in diagram(P="80 kPa").title
    assert diagram([], file=str(tmp_path / "carta.pdf")).file.endswith("carta.pdf")


def test_diagram_draws_in_the_terminal():
    from sextant.modules.plot_format import format_result

    assert "Diagrama psicrométrico" in format_result(diagram(air(T=25, HR=50)))


def test_import_does_not_load_coolprop():
    code = (
        "import sys\n"
        "import sextant.modules.psychro\n"
        "assert 'CoolProp' not in sys.modules\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


# --- Porcentajes con [%] (magnitudes de Pint) ---

def test_percent_quantities_give_the_same_as_numbers():
    from sextant.modules.units import with_unit

    def percent(number):
        return with_unit(str(number), "%")

    inlet = air(T=30, HR=percent(50))
    assert inlet.HR == pytest.approx(50)
    for by_number, by_percent in [
        (steam(inlet, 1, HR=80), steam(inlet, 1, HR=percent(80))),
        (evaporative(inlet, 1, HR=90), evaporative(inlet, 1, HR=percent(90))),
        (evaporative(inlet, 1, 0.8), evaporative(inlet, 1, percent(80))),
        (cooling_coil(inlet, 1, 10, 0.15), cooling_coil(inlet, 1, 10, percent(15))),
    ]:
        assert by_percent.outlet.T.magnitude == pytest.approx(by_number.outlet.T.magnitude)
        assert by_percent.outlet.HR == pytest.approx(by_number.outlet.HR)


def test_wrong_relative_humidity_is_explained():
    with pytest.raises(ValueError, match="No entiendo la humedad relativa"):
        air(T=30, HR="mucha")
    for value in (150, -1):
        with pytest.raises(ValueError, match="de 0 a 100"):
            air(T=30, HR=value)
