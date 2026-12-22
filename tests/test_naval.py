"""Tests de naval.py: gabarra con solución exacta, casco parabólico y errores."""

import math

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


# --- Estabilidad inicial ---

def test_barge_stability():
    H = naval.hydrostatics(BARGE, 10, 2)
    r = naval.stability(H, kg=6, heel=5)
    gm = T / 2 + B ** 2 / (12 * T) - 6
    assert r.state == "estable" and r.small
    assert m(r.gm, "m") == pytest.approx(gm)
    assert m(r.gz, "m") == pytest.approx(gm * math.sin(math.radians(5)))
    assert m(r.moment, "t*m") == pytest.approx(1.025 * L * B * T * gm * math.sin(math.radians(5)))


def test_stability_states_and_units():
    H = naval.hydrostatics(BARGE, 10, 2)
    assert naval.stability(H, 9).state == "inestable"
    assert naval.stability(H, H.kmt).state == "indiferente"
    assert m(naval.stability(H, "600 cm", Q_(0.1, "rad")).gz, "m") == pytest.approx(
        m(naval.stability(H, 6).gm, "m") * math.sin(0.1))
    assert not naval.stability(H, 6, 20).small


def test_stability_errors():
    H = naval.hydrostatics(BARGE, 10, 2)
    with pytest.raises(ValueError, match="hidrostaticas"):
        naval.stability(naval.waterplane([1, 2, 1], 1), 6)
    with pytest.raises(ValueError, match="90"):
        naval.stability(H, 6, 90)
    with pytest.raises(ValueError, match="KG"):
        naval.stability(H, "6 kg")


@pytest.mark.parametrize("heel", [4, -4])
def test_marks_agree_with_the_real_heeled_barge(heel):
    H = naval.hydrostatics(BARGE, 10, 2)
    E = naval.stability(H, 6, heel)
    p = naval.marks(H, E)
    assert p["G"][1] - p["Z"][1] == pytest.approx(m(E.gz, "m"))
    assert p["G"][2] == p["Z"][2]
    # Centro de carena exacto de la sección rectangular escorada (costados verticales).
    tan = math.tan(math.radians(heel))
    bm = B ** 2 / (12 * T)
    exact = naval.heeled((50, -bm * tan, T / 2 + bm * tan ** 2 / 2), T, heel)
    assert p["B"] == pytest.approx(exact, abs=0.01)


def test_heel_to_starboard_sinks_the_starboard_side():
    assert naval.heeled((0, -10, 8), 8, 5)[2] < 8 < naval.heeled((0, 10, 8), 8, 5)[2]
    assert naval.heeled((3, 1, 2), 8, 0) == (3, 1, 2)


def test_hull_and_the_part_below_the_draft():
    r = naval.hull(BARGE, 10, "200 cm", 4)
    assert (r.length, r.beam, r.draft, r.top) == (100, 20, 4, 8)
    assert (r.xs[-1], r.zs) == (100, [0, 2, 4, 6, 8])
    wet = naval.below_draft(BARGE, 2, 4)
    assert len(wet) == 11 and len(wet[0]) == 3
    assert m(naval.hydrostatics(wet, 10, 2).draft, "m") == 4


@pytest.mark.parametrize("draft", [0, 3, 10])
def test_draft_must_be_a_waterline(draft):
    with pytest.raises(ValueError, match="2, 4, 6, 8 m"):
        naval.below_draft(BARGE, 2, draft)


def test_format_stability():
    H = naval.hydrostatics(BARGE, 10, 2)
    assert short_result(naval.stability(H, 6)) == "GM = 2.1667 m, estable …"
    text = format_result(naval.stability(H, 6, 20))
    assert "GZ = " in text and "Aviso" in text


# --- Formas para los planos ---

def test_fair_goes_through_the_offsets():
    ship = naval.hull([[0, 1, 2], [1, 3, 4], [0, 1, 1.5]], 5, 1, 1)
    form = naval.fair(ship, 20, 10)
    for i, row in enumerate(ship.offsets):
        assert form.y[i * form.each_x, ::form.each_z] == pytest.approx(row)
    assert form.y[::form.each_x, 0] == pytest.approx([0, 1, 0]) and (form.y >= 0).all()


def test_buttock_of_a_wedge():
    # Cuña de 20 m con y = z en todas las cuadernas: a 1.5 m de crujía, z = 1.5.
    form = naval.fair(naval.hull([[0, 1, 2]] * 3, 10, 1, 1))
    (piece,) = naval.buttock(form, 1.5)
    assert (piece[0][0], piece[-1][0]) == (0, 20)
    assert [z for _, z in piece] == pytest.approx([1.5] * len(piece))
    assert naval.buttock(form, 2.5) == []


def test_buttock_leaves_through_the_deck():
    # Semimanga 4·x/10 hasta la mitad y simétrica: a 2 m, de x = 5 a x = 15.
    rows = [[4 * k / 10] * 3 for k in range(11)] + [[4 * k / 10] * 3 for k in range(9, -1, -1)]
    (piece,) = naval.buttock(naval.fair(naval.hull(rows, 1, 1, 1)), 2)
    assert (piece[0][0], piece[-1][0]) == pytest.approx((5, 15), abs=0.05)
