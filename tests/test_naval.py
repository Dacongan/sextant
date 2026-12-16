"""Tests de naval.py: gabarra con solución exacta, casco parabólico y errores."""

import pytest
import sympy

from sextant.format import format_result, short_result
from sextant.modules import naval
from sextant.modules.units import Q_

# Gabarra de 100 × 20 m con calado 8 m: 11 cuadernas (h = 10 m) y 5 flotaciones (h = 2 m).
L, B, T = 100, 20, 8
BARGE = [[B / 2] * 5 for _ in range(11)]


def m(q, unit: str) -> float:
    return q.to(unit).magnitude


# --- Gabarra: todo exacto ---

def test_barge_hydrostatics():
    r = naval.hydrostatics(BARGE, 10, 2)
    assert m(r.draft, "m") == pytest.approx(T)
    assert m(r.volume, "m^3") == pytest.approx(L * B * T)
    assert m(r.displacement, "t") == pytest.approx(1.025 * L * B * T)
    assert m(r.kb, "m") == pytest.approx(T / 2)
    assert m(r.lcb, "m") == pytest.approx(L / 2)
    assert m(r.lcb_mid, "m") == 0
    assert m(r.area, "m^2") == pytest.approx(L * B)
    assert m(r.xf, "m") == pytest.approx(L / 2)
    assert m(r.it, "m^4") == pytest.approx(L * B ** 3 / 12)
    assert m(r.il, "m^4") == pytest.approx(B * L ** 3 / 12)
    assert m(r.bmt, "m") == pytest.approx(B ** 2 / (12 * T))
    assert m(r.bml, "m") == pytest.approx(L ** 2 / (12 * T))
    assert m(r.kmt, "m") == pytest.approx(T / 2 + B ** 2 / (12 * T))
    assert m(r.tpc, "t/cm") == pytest.approx(L * B * 1.025 / 100)


def test_barge_with_trapezoid_and_density():
    r = naval.hydrostatics(BARGE, 10, 2, rule="trapecios", rho=1.0)
    assert r.rule_name == "Trapecios"
    assert m(r.displacement, "t") == pytest.approx(L * B * T)


def test_offsets_as_sheet_matrix_and_pint_steps():
    r = naval.hydrostatics(sympy.Matrix(BARGE), Q_(10, "m"), "200 cm")
    assert m(r.volume, "m^3") == pytest.approx(L * B * T)
    r = naval.hydrostatics(BARGE, 10, 2, x0=Q_(5, "m"), rho=Q_(1000, "kg/m^3"))
    assert m(r.lcb, "m") == pytest.approx(55)
    assert m(r.displacement, "t") == pytest.approx(L * B * T)


# --- Flotación ---

def test_waterplane_parabolic():
    # y = 6·(1 − ξ²) con ξ de −1 a 1 en 60 m: Simpson es exacto para A y XF (grado ≤ 3).
    y = [6 * (1 - ((x - 30) / 30) ** 2) for x in range(0, 61, 10)]
    r = naval.waterplane(y, 10)
    assert m(r.area, "m^2") == pytest.approx(2 * 4 / 3 * 6 * 30)
    assert m(r.xf, "m") == pytest.approx(30)
    assert m(r.xf_mid, "m") == 0
    # I_L respecto a la maestra = 2∫x²y dx (exacto: grado 4 no, se comprueba con tolerancia)
    exact_il = 2 * 6 * (2 * 30 ** 3 / 3 - 2 * 30 ** 3 / 5)
    assert m(r.il_mid, "m^4") == pytest.approx(exact_il, rel=0.02)
    assert m(r.il, "m^4") == pytest.approx(m(r.il_mid, "m^4"))


def test_waterplane_table_and_offcentre_xf():
    r = naval.waterplane([0, 2, 4, 6, 4], 5)
    assert [row[3] for row in r.rows] == [1, 4, 2, 4, 1]
    assert r.sums[0] == pytest.approx(0 + 8 + 8 + 24 + 4)
    assert m(r.area, "m^2") == pytest.approx(2 * 5 / 3 * 44)
    assert m(r.xf_mid, "m") > 0           # más manga a proa: F a proa de la maestra
    assert m(r.il_ap, "m^4") == pytest.approx(
        m(r.il, "m^4") + m(r.area, "m^2") * m(r.xf, "m") ** 2)


def test_simpson_error_decreases():
    # y = sin(πx/L)·5: el error de I_T baja al refinar.
    import math

    def it(n):
        y = [5 * math.sin(math.pi * i / n) for i in range(n + 1)]
        return m(naval.waterplane(y, 60 / n).it, "m^4")

    exact = 2 / 3 * 125 * 60 * 4 / (3 * math.pi)
    assert abs(it(12) - exact) < abs(it(4) - exact)
    assert it(24) == pytest.approx(exact, rel=1e-4)


# --- Volúmenes ---

def test_waterlines_volume_wedge():
    # A_w(z) = 100·z: ∇ = 100·T²/2 y KB = 2T/3, exactos con Simpson.
    r = naval.waterlines_volume([100 * z for z in range(0, 7)], 1)
    assert m(r.volume, "m^3") == pytest.approx(100 * 36 / 2)
    assert m(r.kb, "m") == pytest.approx(4)
    assert m(r.draft, "m") == 6


def test_sections_volume_simpson38():
    r = naval.sections_volume([0, 30, 50, 50, 30, 0, 0], 10, rule="3/8")
    assert r.rule_name == "Simpson 3/8"
    assert [row[3] for row in r.rows] == [1, 3, 3, 2, 3, 3, 1]
    assert m(r.lcb_mid, "m") < 0          # el volumen está a popa de la maestra


# --- Errores ---

def test_odd_intervals_say_where():
    with pytest.raises(ValueError, match="Flotación.*par"):
        naval.waterplane([1, 2, 3, 4], 5)
    with pytest.raises(ValueError, match="Cuaderna 0.*par"):
        naval.hydrostatics([[1, 1, 1, 1]] * 3, 10, 1)


@pytest.mark.parametrize("args, message", [
    (([[1, 2], [1]], 1, 1), "matriz"),
    (([[1, -2], [1, 2]], 1, 1), "negativos"),
    (([[1, 2], [1, 2]], 1, 1, 0, 0, "gauss"), "Regla desconocida"),
    (([[1, 2], [1, 2]], "3 kg", 1), "hx"),
])
def test_bad_inputs(args, message):
    with pytest.raises(ValueError, match=message):
        naval.hydrostatics(*args)


def test_zero_area():
    with pytest.raises(ValueError, match="cero"):
        naval.waterplane([0, 0, 0], 1)


# --- Formato ---

def test_format_waterplane():
    text = format_result(naval.waterplane([0, 3, 5, 6, 5, 3, 0], 10))
    assert text.startswith("A_F = 453.33 m², XF = 30 m")
    assert "f(Iₜ)" in text and "Σ" in text
    assert "0 m desde la maestra" in text and "e-15" not in text


def test_format_hydrostatics_summary():
    r = naval.hydrostatics(BARGE, 10, 2)
    assert short_result(r) == "∇ = 16000 m³, Δ = 16400 t, KB = 4 m, KM_T = 8.1667 m  (Simpson 1/3) …"
    text = format_result(r)
    for piece in ("TPC", "20.5 t/cm", "BM_L", "Áreas de las cuadernas", "Áreas de las flotaciones"):
        assert piece in text


def test_format_volumes():
    assert format_result(naval.waterlines_volume([0, 100, 200], 1)).startswith("∇ = 200 m³, KB")
    assert "LCB" in format_result(naval.sections_volume([0, 30, 0], 10))
