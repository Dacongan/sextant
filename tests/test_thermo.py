import subprocess
import sys

import pytest

from sextant.modules import thermo
from sextant.modules.thermo import (
    BROKEN_MIXTURES, coords, dome, fluids, isoline, resolve, saturation, state,
)


def mag(q, unit):
    return q.to(unit).magnitude


# --- Agua, contra el NIST Chemistry WebBook (la URL de cada consulta, en cada test) ---

def test_superheated_water():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    st = state("agua", P=10, T=300)
    assert mag(st.h, "kJ/kg") == pytest.approx(3051.6324, rel=1e-5)
    assert mag(st.s, "kJ/(kg*K)") == pytest.approx(7.1246236, rel=1e-5)
    assert mag(st.v, "m^3/kg") == pytest.approx(0.25798787, rel=1e-5)
    assert mag(st.u, "kJ/kg") == pytest.approx(2793.6445, rel=1e-5)
    assert st.phase == "vapor sobrecalentado"
    assert st.x is None
    assert st.reference == "IAPWS"


def test_text_units_and_other_pairs():
    st = state("Water", P="1 MPa", T="300C")
    back = state("agua", P=10, h=st.h)
    assert mag(back.T, "degC") == pytest.approx(300, abs=1e-3)
    from_hs = state("agua", h=st.h, s=st.s)
    assert mag(from_hs.P, "bar") == pytest.approx(10, rel=1e-4)
    from_v = state("agua", T=300, v=st.v)
    assert mag(from_v.P, "bar") == pytest.approx(10, rel=1e-4)


def test_saturation_at_one_atm():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=1.01325&PHigh=1.01325&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    sat = saturation("agua", P="1 atm")
    assert mag(sat.liquid.T, "degC") == pytest.approx(99.974296, rel=1e-5)


def test_saturation_at_ten_bar():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    sat = saturation("agua", P=10)
    assert mag(sat.liquid.T, "degC") == pytest.approx(179.87801, rel=1e-5)
    assert mag(sat.liquid.h, "kJ/kg") == pytest.approx(762.51507, rel=1e-5)
    assert mag(sat.vapor.h, "kJ/kg") == pytest.approx(2777.1086, rel=1e-5)
    assert mag(sat.hfg, "kJ/kg") == pytest.approx(2777.1086 - 762.51507, rel=1e-5)
    assert sat.liquid.phase == "líquido saturado"
    assert sat.vapor.phase == "vapor saturado"
    assert sat.glide is None


def test_surface_tension_at_100C():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    sat = saturation("agua", T=100)
    assert mag(sat.sigma, "N/m") == pytest.approx(0.058911869, rel=1e-3)


def test_water_transport_at_25C():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=1.01325&TLow=25&THigh=25&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    st = state("agua", P="1 atm", T=25)
    assert mag(st.mu, "Pa*s") == pytest.approx(890.02249e-6, rel=1e-5)
    assert mag(st.k, "W/(m*K)") == pytest.approx(0.60651608, rel=1e-5)
    assert st.Pr == pytest.approx(890.02249e-6 * 4181.3150 / 0.60651608, rel=1e-5)   # μ·cp/k


def test_phases():
    assert state("agua", P=10, T=20).phase == "líquido comprimido"
    assert state("agua", P=10, x=0.5).phase == "mezcla saturada"
    assert state("agua", P=300, T=500).phase == "fluido supercrítico"


def test_phase_names_follow_cengel_around_the_critical_point():
    # T > Tc con P < Pc: CoolProp dice supercritical_gas, Çengel vapor sobrecalentado
    assert state("agua", P=30, T=400).phase == "vapor sobrecalentado"
    # P > Pc con T < Tc: CoolProp dice supercritical_liquid, Çengel líquido comprimido
    assert state("agua", P=300, T=300).phase == "líquido comprimido"


def test_two_phase_has_no_cp_or_transport():
    st = state("agua", P=10, x=0.5)
    assert st.x == pytest.approx(0.5)
    assert st.cp is None and st.mu is None and st.c is None and st.Pr is None


def test_water_ignores_refrigerant_reference():
    a = state("agua", "IIR", P=10, T=300)
    assert a.reference == "IAPWS"
    assert mag(a.h, "kJ/kg") == pytest.approx(3051.6, abs=0.2)


# --- Refrigerantes y estados de referencia ---

def test_r134a_ashrae_matches_tables():
    st = state("R134a", P=2, x=1)
    assert mag(st.h, "kJ/kg") == pytest.approx(244.46, abs=0.1)
    assert st.reference == "ASHRAE"


@pytest.mark.parametrize("ref, T, h, s", [
    ("ASHRAE", -40, 0, 0),      # líquido saturado a −40 °C: h = 0, s = 0
    ("IIR", 0, 200, 1),         # líquido saturado a 0 °C: h = 200 kJ/kg, s = 1 kJ/kg·K
])
def test_reference_definitions(ref, T, h, s):
    st = state("R134a", ref, T=T, x=0)
    assert mag(st.h, "kJ/kg") == pytest.approx(h, abs=1e-6)
    assert mag(st.s, "kJ/(kg*K)") == pytest.approx(s, abs=1e-6)
    assert st.reference == ref


def test_reference_nbp():
    st = state("R134a", "NBP", P="1 atm", x=0)
    assert mag(st.h, "kJ/kg") == pytest.approx(0, abs=1e-6)
    assert st.reference == "NBP"


def test_reference_falls_back_when_not_applicable():
    # R14 tiene su punto crítico por debajo de −40 °C: ASHRAE no se puede aplicar.
    st = state("R14", T=-100, x=0)
    assert st.reference.startswith("CoolProp por defecto")


def test_unknown_reference():
    with pytest.raises(ValueError, match="Referencia"):
        state("R134a", "XYZ", P=2, x=1)


def test_names_are_flexible():
    assert resolve("r134a") == "R134a"
    assert resolve("R-134a") == "R134a"
    assert resolve("amoniaco") == "Ammonia"
    assert resolve("R717") == "Ammonia"
    assert resolve("propano") == "n-Propane"
    assert resolve("co2") == "CarbonDioxide"
    assert resolve("R454B") == "R454B.mix"


def test_pseudo_pure_blend_has_glide_and_no_warning():
    sat = saturation("R407C", P=5)
    assert sat.warning is None
    assert 4 < mag(sat.glide, "K") < 8


def test_mixture_warning_and_glide():
    sat = saturation("R454B", P=5)
    assert sat.warning == "aproximado (reglas de mezcla)"
    assert sat.reference == "CoolProp por defecto"
    assert mag(sat.glide, "K") > 0


# --- Errores ---

@pytest.mark.parametrize("props, message", [
    ({"P": 10}, "dos propiedades"),
    ({"P": 10, "T": 300, "h": 1}, "dos propiedades"),
    ({"P": 10, "q": 1}, "Propiedad desconocida"),
    ({"P": 10, "x": 1.5}, "de 0 a 1"),
    ({"v": 1, "rho": 1}, "distintas"),
    ({"T": 300, "u": 2800}, "CoolProp no puede"),
    ({"P": "10 m", "T": 300}, "compatibles"),
])
def test_bad_inputs(props, message):
    with pytest.raises(ValueError, match=message):
        state("agua", **props)


def test_unknown_and_broken_fluids():
    with pytest.raises(ValueError, match="desconocido"):
        state("kriptonita", P=1, T=20)
    with pytest.raises(ValueError, match="no puede calcular la mezcla"):
        resolve("R401A")


def test_no_saturation_above_critical():
    with pytest.raises(ValueError, match="crítico"):
        saturation("agua", P=300)


# --- Lista de fluidos ---

def test_fluid_groups():
    groups = fluids()
    assert groups["Agua"] == ["HeavyWater", "Water"]
    assert "Air" in groups["Aire y gases"] and "Nitrogen" in groups["Aire y gases"]
    assert "n-Propane" in groups["Refrigerantes naturales"]
    assert "R1234yf" in groups["Refrigerantes HFO y HCFO (R1xxx)"]
    assert "R1233zd(E)" in groups["Refrigerantes HFO y HCFO (R1xxx)"]
    assert "R134a" in groups["Refrigerantes sin cloro (HFC y PFC)"]
    assert "R22" in groups["Refrigerantes con cloro (CFC y HCFC)"]
    assert "R11" in groups["Refrigerantes con cloro (CFC y HCFC)"]
    assert groups["Mezclas (modelo propio)"] == ["R404A", "R407C", "R410A", "R507A"]
    mixtures = groups["Mezclas aproximadas (reglas de mezcla)"]
    assert "R454B" in mixtures and "R401A" not in mixtures
    assert "Methane" in groups["Hidrocarburos"] and "Benzene" in groups["Hidrocarburos"]
    assert "D4" in groups["Siloxanos"]
    assert "Ethanol" in groups["Otros fluidos"]


def test_every_fluid_is_in_some_group():
    from sextant.modules.thermo import _pure_fluids

    listed = {f for group in fluids().values() for f in group}
    assert set(_pure_fluids()) <= listed


def test_natural_refrigerants_are_also_in_their_family():
    groups = fluids()
    assert "CarbonDioxide" in groups["Aire y gases"]
    assert "n-Propane" in groups["Hidrocarburos"]
    assert "n-Propane" not in groups["Otros fluidos"]


def test_spanish_names():
    from sextant.modules.thermo import ALIASES, fluid_label, resolve

    assert fluid_label("Water") == "agua · Water"
    assert fluid_label("R134a") == "R134a"
    assert resolve("nitrógeno") == resolve("nitrogeno") == "Nitrogen"
    assert resolve("xenón") == "Xenon"
    for alias in ALIASES:  # todos los nombres en español llevan a un fluido de CoolProp
        resolve(alias)


def test_listed_mixtures_work_and_broken_ones_still_fail():
    import CoolProp.CoolProp as CP

    for m in fluids()["Mezclas aproximadas (reglas de mezcla)"]:
        CP.PropsSI("T", "P", 5e5, "Q", 0, m + ".mix")
    for m in BROKEN_MIXTURES:  # si alguna empieza a funcionar, hay que sacarla de la lista
        with pytest.raises(ValueError):
            CP.PropsSI("T", "P", 5e5, "Q", 0, m + ".mix")


# --- Diagramas ---

@pytest.mark.parametrize("diagram", thermo.DIAGRAMS)
def test_dome_ends_at_critical_point(diagram):
    liquid, vapor = dome("agua", diagram)
    assert len(liquid) > 50 and len(vapor) > 50
    assert liquid[-1] == vapor[-1]
    if diagram == "T-s":
        assert liquid[-1][1] == pytest.approx(373.95, abs=0.05)
        assert liquid[0][0] < vapor[0][0]  # el líquido queda a la izquierda


def test_mixture_dome_has_points():
    liquid, vapor = dome("R454B", "p-h")
    assert len(liquid) > 20 and len(vapor) > 20


def test_isobar_is_flat_inside_the_dome():
    st = state("agua", P=10, T=300)
    points = isoline("agua", st, "T-s")
    flat = [p for p in points if p[1] == pytest.approx(179.88, abs=0.02)]
    assert len(flat) == 2
    assert flat[0][0] < flat[1][0]  # de líquido a vapor


def test_isotherm_in_ph():
    st = state("agua", P=10, T=150)
    points = isoline("agua", st, "p-h")
    assert len(points) > 50
    assert any(p[1] == pytest.approx(4.76, abs=0.01) for p in points)  # Psat a 150 °C


def test_coords():
    st = state("agua", P=10, T=300)
    assert coords(st, "T-s") == pytest.approx((7.1246, 300), abs=1e-3)
    assert coords(st, "P-v") == pytest.approx((0.25799, 10), abs=1e-4)


def test_diagram_ts_water_with_isobar_through_the_state(tmp_path):
    st = state("agua", P=10, T=300)
    d = thermo.diagram(st, "T-s", file=str(tmp_path / "ts.pdf"))
    assert (tmp_path / "ts.pdf").stat().st_size > 1000 and d.file.endswith("ts.pdf")
    styles = [s.style for s in d.series]
    assert styles == ["guide", "guide", "main", "dots"]
    dots = d.series[-1]
    assert (dots.xs[0], dots.ys[0]) == pytest.approx((7.1246, 300), abs=1e-3)
    isobar = d.series[2]
    assert isobar.label == "P = 10 bar"
    assert any(abs(x - 7.1246) < 0.15 and abs(y - 300) < 15 for x, y in zip(isobar.xs, isobar.ys))
    assert d.texts == [("1", *coords(st, "T-s"))]
    assert d.labels == ("s [kJ/(kg·K)]", "T [°C]") and "IAPWS" in d.title


def test_diagram_scales_and_isotherms():
    states = [state("agua", P=10, T=300), state("agua", P=1, T=300)]
    ph = thermo.diagram(states, "p-h")
    assert (ph.xscale, ph.yscale) == ("linear", "log")
    assert [s.label for s in ph.series if s.style == "main"] == ["T = 300 °C"]  # sin repetir
    pv = thermo.diagram(states, "P-v")
    assert (pv.xscale, pv.yscale) == ("log", "log")
    assert [t for t, _, _ in pv.texts] == ["1", "2"]


def test_diagram_saturation_counts_as_two_states():
    d = thermo.diagram(saturation("agua", P=10), "T-s")
    assert len(d.series[-1].xs) == 2 and [t for t, _, _ in d.texts] == ["1", "2"]


def test_diagram_errors():
    with pytest.raises(ValueError, match="fluidos distintos"):
        thermo.diagram([state("agua", P=10, T=300), state("R134a", P=2, x=1)])
    with pytest.raises(ValueError, match="referencias distintas"):
        thermo.diagram([state("R134a", P=2, x=1), state("R134a", P=2, x=1, ref="IIR")])
    with pytest.raises(ValueError, match="al menos un estado o el fluido"):
        thermo.diagram([])
    with pytest.raises(ValueError, match="Diagrama"):
        thermo.diagram(state("agua", P=10, T=300), "x-y")


def test_empty_diagram_is_the_dome_of_the_fluid(tmp_path):
    d = thermo.diagram(fluid="agua", diagram="p-h", file=str(tmp_path / "ph.pdf"))
    assert d.title == "Water · p-h · referencia IAPWS"
    assert [s.style for s in d.series] == ["guide", "guide"] and d.texts == []
    assert d.labels == ("h [kJ/kg]", "P [bar]") and d.yscale == "log"
    assert d.file.endswith("ph.pdf")
    assert thermo.diagram(fluid="R134a", ref="IIR").title == "R134a · T-s · referencia IIR"
    assert thermo.diagram(fluid="R454B").title.startswith("R454B · T-s")


def test_diagram_draws_in_the_terminal():
    from sextant.modules.plot_format import format_result

    text = format_result(thermo.diagram(state("agua", P=10, T=300), "h-s"))
    assert "Water · h-s" in text and "P = 10 bar" in text


def test_unknown_diagram():
    with pytest.raises(ValueError, match="Diagrama"):
        dome("agua", "x-y")


def test_import_does_not_load_coolprop():
    code = (
        "import sys\n"
        "import sextant.modules.thermo\n"
        "assert 'CoolProp' not in sys.modules\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


# --- Tablas tipo Çengel ---

from sextant.modules.thermo import table  # noqa: E402


def test_saturation_table_by_temperature_water():
    # Fila de 100 °C: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    tab = table("agua", "satT", 50, 150, 50)
    assert tab.columns[:2] == ["T", "P"]
    assert list(tab.T.to("degC").magnitude) == [50, 100, 150]
    assert mag(tab.P[1], "kPa") == pytest.approx(101.41800, rel=1e-5)
    assert mag(tab.vf[1], "m^3/kg") == pytest.approx(0.0010434611, rel=1e-5)
    assert mag(tab.vg[1], "m^3/kg") == pytest.approx(1.6717661, rel=1e-5)
    assert mag(tab.hfg[1], "kJ/kg") == pytest.approx(2675.5699 - 419.16616, rel=1e-5)
    assert mag(tab.sg[1], "kJ/(kg*K)") == pytest.approx(7.3541191, rel=1e-5)
    assert tab.title == "Saturación por temperatura"


def test_saturation_table_by_pressure_water():
    # Fila de 10 bar: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    tab = table("agua", "satP", 5, 10, 5)
    assert tab.columns[:2] == ["P", "T"]
    assert mag(tab.T[-1], "degC") == pytest.approx(179.87801, rel=1e-5)
    assert mag(tab.hg[-1], "kJ/kg") == pytest.approx(2777.1086, rel=1e-5)


def test_saturation_table_skips_rows_above_critical():
    tab = table("agua", "satT", 350, 400, 25)
    assert tab.skipped == [375.0, 400.0]
    assert len(tab.T) == 1


def test_r134a_saturation_table():
    # Fila de −10 °C, referencia ASHRAE: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatP&Digits=8&TLow=-10&THigh=-10&TInc=1&RefState=ASH&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    tab = table("R134a", "satT", -10, 0, 10)
    assert mag(tab.P[0], "kPa") == pytest.approx(200.60304, rel=1e-5)
    assert mag(tab.hf[0], "kJ/kg") == pytest.approx(38.552494, rel=1e-5)
    assert mag(tab.hg[0], "kJ/kg") == pytest.approx(244.52054, rel=1e-5)
    assert tab.reference == "ASHRAE"


def test_superheated_table_water():
    # Saturación: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    # 200 °C: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    tab = table("agua", "sobrecalentado", 100, 300, 100, P=10)
    assert tab.saturation_row == 0
    assert list(tab.T.to("degC").magnitude)[1:] == [200, 300]   # 100 °C es líquido: no sale
    assert mag(tab.T[0], "degC") == pytest.approx(179.87801, rel=1e-5)
    assert mag(tab.v[0], "m^3/kg") == pytest.approx(0.19436192, rel=1e-5)
    assert mag(tab.v[1], "m^3/kg") == pytest.approx(0.20602165, rel=1e-5)
    assert mag(tab.h[1], "kJ/kg") == pytest.approx(2828.2645, rel=1e-5)
    assert mag(tab.s[1], "kJ/(kg*K)") == pytest.approx(6.6955428, rel=1e-5)
    assert mag(tab.pressure, "bar") == pytest.approx(10)


def test_compressed_liquid_table_water():
    # 20 °C: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=50&TLow=20&THigh=20&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    # Saturación: https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=50&PHigh=50&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    tab = table("agua", "liquido", 20, 300, 20, P="5 MPa")
    assert mag(tab.v[0], "m^3/kg") == pytest.approx(0.00099956059, rel=1e-5)
    assert mag(tab.h[0], "kJ/kg") == pytest.approx(88.606939, rel=1e-5)
    assert mag(tab.s[0], "kJ/(kg*K)") == pytest.approx(0.29543147, rel=1e-5)
    assert tab.saturation_row == len(tab.T) - 1   # la fila de saturación va al final
    assert mag(tab.T[-1], "degC") == pytest.approx(263.94072, rel=1e-5)


def test_supercritical_table_has_no_saturation_row():
    tab = table("agua", "sobrecalentado", 400, 500, 50, P=300)
    assert tab.saturation_row is None
    assert len(tab.T) == 3


def test_mixture_table_has_bubble_and_dew_columns():
    tab = table("R407C", "satP", 1, 10, 3)
    assert tab.columns[:3] == ["P", "Tf", "Tg"]
    assert all(g > f for f, g in zip(tab.Tf.magnitude, tab.Tg.magnitude))
    mixture = table("R454B", "satT", -10, 10, 10)
    assert mixture.columns[:3] == ["T", "Pf", "Pg"]
    assert mixture.warning == "aproximado (reglas de mezcla)"


@pytest.mark.parametrize("args, kwargs, message", [
    (("agua", "rara", 0, 10, 1), {}, "Tipo de tabla"),
    (("agua", "satT", 0, 10, 0), {}, "paso"),
    (("agua", "satT", 10, 0, 1), {}, "mayor que el inicio"),
    (("agua", "satT", 0, 1000, 1), {}, "Demasiadas filas"),
    (("agua", "satT", 0, 10, 5), {"P": 10}, "no llevan P"),
    (("agua", "sobrecalentado", 200, 300, 50), {}, "presión"),
    (("agua", "satT", 400, 500, 50), {}, "Ningún valor"),
    (("agua", "liquido", 200, 300, 50), {"P": 1}, "Ninguna temperatura"),
])
def test_table_errors(args, kwargs, message):
    with pytest.raises(ValueError, match=message):
        table(*args, **kwargs)


def test_two_threads_can_load_coolprop_at_once():
    # Al abrir la app, Termo y Psicro la cargan cada una en su hilo.
    code = """
import threading
from sextant.modules import psychro, thermo
gate, loaded = threading.Barrier(2), []
def load(function):
    gate.wait()
    loaded.append(function())
threads = [threading.Thread(target=load, args=(f,)) for f in (thermo._cp, psychro._ha)]
[t.start() for t in threads]
[t.join() for t in threads]
assert len(loaded) == 2
"""
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
