"""Los valores de la tabla «Comprobado frente al NIST», cada uno con la consulta de la que sale.

CoolProp y el NIST usan las mismas formulaciones: esto comprueba que Sextant usa bien
CoolProp (unidades, referencias y entradas), no la física.
"""

import pytest

from sextant.modules.ideal_gas import ideal_gas
from sextant.modules.thermo import saturation, state


def check(quantity, unit, nist):
    assert quantity.to(unit).magnitude == pytest.approx(nist, rel=1e-5)


def test_superheated_water():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=10&TLow=200&THigh=300&TInc=100&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    check(state("agua", P=10, T=300).h, "kJ/kg", 3051.6324)


def test_saturation_temperature_of_water():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatT&Digits=8&PLow=10&PHigh=10&PInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    check(saturation("agua", P=10).liquid.T, "degC", 179.87801)


def test_saturation_pressure_of_water():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=SatP&Digits=8&TLow=100&THigh=100&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    check(saturation("agua", T=100).liquid.P, "kPa", 101.41800)


def test_compressed_water():
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7732185&Type=IsoBar&Digits=8&P=50&TLow=20&THigh=20&TInc=1&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    check(state("agua", P=50, T=20).h, "kJ/kg", 88.606939)


def test_saturated_r134a_with_the_ashrae_reference():
    # RefState=ASH: la misma referencia que usa Sextant
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C811972&Type=SatP&Digits=8&TLow=-10&THigh=-10&TInc=1&RefState=ASH&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    vapor = saturation("R134a", T=-10).vapor
    assert vapor.reference == "ASHRAE"
    check(vapor.h, "kJ/kg", 244.52054)


@pytest.mark.parametrize("T, h", [("300 K", 311.41709), ("1000 K", 1075.6541)])
def test_ideal_gas_nitrogen(T, h):
    # El WebBook no tiene aire. A 100 Pa, el N₂ real del NIST se comporta como gas ideal.
    # https://webbook.nist.gov/cgi/fluid.cgi?Action=Data&Wide=on&ID=C7727379&Type=IsoBar&Digits=8&P=0.001&TLow=26.85&THigh=726.85&TInc=700&RefState=DEF&TUnit=C&PUnit=bar&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=uPa*s&STUnit=N%2Fm
    check(ideal_gas("Nitrogen", T=T, P="100 Pa").h, "kJ/kg", h)
