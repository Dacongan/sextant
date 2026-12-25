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


# --- Curva GZ a grandes ángulos ---

# Pontón de 100 × 20 m, puntal 12 m y calado 6 m: la cubierta y el pantoque se mojan a la vez.
DEPTH, DRAFT = 12, 6
PONTOON = [[B / 2] * 7 for _ in range(11)]
BM = B ** 2 / (12 * DRAFT)


def degrees(q) -> float:
    return m(q, "degree")


@pytest.mark.parametrize("rule", ["simpson", "trapecios"])
def test_pontoon_follows_the_wall_sided_formula(rule):
    r = naval.righting_curve(PONTOON, 10, 2, DRAFT, 7, rule=rule)
    gm = DRAFT / 2 + BM - 7
    assert m(r.gm, "m") == pytest.approx(gm)
    assert m(r.volume, "m^3") == pytest.approx(L * B * DRAFT)
    assert m(r.displacement, "t") == pytest.approx(1.025 * L * B * DRAFT)
    assert degrees(r.deck) == pytest.approx(math.degrees(math.atan(6 / 10)))
    for heel in range(int(degrees(r.deck)) + 1):   # hasta que se moja la cubierta
        a = math.radians(heel)
        assert r.arms[heel] == pytest.approx(
            math.sin(a) * (gm + BM * math.tan(a) ** 2 / 2), abs=1e-9)


def test_pontoon_on_its_side():
    # A 90° y con medio volumen sumergido, B queda a medio puntal: GZ = D/2 − KG.
    for kg in (4, 7):
        arms = naval.righting_curve(PONTOON, 10, 2, DRAFT, kg).arms
        assert arms[90] == pytest.approx(DEPTH / 2 - kg)


def test_small_angles_agree_with_initial_stability():
    hull = [[0.5, 2, 3, 3.4, 3.5], [1, 3, 4, 4.5, 4.7], [0.2, 1, 2, 2.6, 3]]
    curve = naval.righting_curve(hull, 10, 1, 2, 2)
    H = naval.hydrostatics(naval.below_draft(hull, 1, 2), 10, 1)
    # El volumen y el GM difieren un poco: en altura, uno va con Simpson y el otro no.
    assert m(curve.volume, "m^3") == pytest.approx(m(H.volume, "m^3"), rel=0.01)
    assert m(curve.gm, "m") == pytest.approx(m(naval.stability(H, 2).gm, "m"), rel=0.02)
    for heel in (1, 2):
        assert curve.arms[heel] == pytest.approx(
            m(curve.gm, "m") * math.sin(math.radians(heel)), rel=0.01)


def test_displacement_is_the_same_at_every_heel():
    # Casco en V con y = z: la parte sumergida es un triángulo de área T² con el vértice en la
    # quilla. Con KG = 0, GZ es la distancia de la quilla a la vertical de su centro.
    r = naval.righting_curve([[0, 1, 2, 3, 4, 5, 6]] * 3, 10, 1, 2, 0)
    assert m(r.volume, "m^3") == pytest.approx(20 * 2 ** 2)
    for heel in (5, 15, 25):
        low, high = (1 / math.tan(math.radians(45 + sign * heel)) for sign in (-1, 1))
        height = math.sqrt(2 * 2 ** 2 / (low + high))      # de la quilla al agua
        assert heel < degrees(r.deck)
        assert r.arms[heel] == pytest.approx(height * (low - high) / 3)


def test_angle_of_loll():
    # GM < 0 en un pontón: se queda quieto donde tan²φ = −2·GM/BM.
    kg = DRAFT / 2 + BM + 0.2
    r = naval.righting_curve(PONTOON, 10, 2, DRAFT, kg)
    assert m(r.gm, "m") == pytest.approx(-0.2)
    assert degrees(r.loll) == pytest.approx(math.degrees(math.atan(math.sqrt(0.4 / BM))), abs=1e-3)
    assert degrees(r.vanish) > degrees(r.loll)
    assert "Escora de equilibrio" in format_result(r)


def test_maximum_vanishing_angle_and_areas():
    r = naval.righting_curve(PONTOON, 10, 2, DRAFT, 7)
    assert r.loll is None
    assert m(r.gz_max, "m") >= max(r.arms) and 39 < degrees(r.heel_max) < 41
    assert r.arms[75] > 0 > r.arms[76] and 75 < degrees(r.vanish) < 76
    # Área exacta de la fórmula de costados verticales entre 0 y 30°.
    gm, a = m(r.gm, "m"), math.radians(30)
    x = sympy.Symbol("x")
    exact = sympy.integrate(sympy.sin(x) * (gm + BM * sympy.tan(x) ** 2 / 2), (x, 0, a))
    assert m(r.area30, "m*rad") == pytest.approx(float(exact), rel=1e-5)
    assert m(r.area30 + r.area30_40, "m*rad") == pytest.approx(m(r.area40, "m*rad"))


def test_curve_without_vanishing_angle_or_without_righting_arm():
    low = naval.righting_curve(PONTOON, 10, 2, DRAFT, 1)
    assert low.vanish is None and low.area_total is None
    assert "no se anula antes de 90°" in format_result(low)
    high = naval.righting_curve(PONTOON, 10, 2, DRAFT, 30)
    assert high.loll is None and m(high.gz_max, "m") == 0
    assert "sin brazo adrizante" in short_result(high)


def test_imo_criteria():
    # MSC.267(85), parte A, 2.2: 0.055, 0.09 y 0.03 m·rad, 0.2 m, 25° y 0.15 m.
    good = naval.righting_curve(PONTOON, 10, 2, DRAFT, 7).criteria
    assert [least.magnitude for _, _, least, _ in good] == [0.055, 0.09, 0.03, 0.2, 25, 0.15]
    assert all(fine for *_, fine in good)
    bad = naval.righting_curve(PONTOON, 10, 2, DRAFT, DRAFT / 2 + BM - 0.1).criteria
    assert bad[-1][-1] is False                      # GM = 0.1 m
    text = format_result(naval.righting_curve(PONTOON, 10, 2, DRAFT, 30))
    assert "NO cumple" in text and "MSC.267(85)" in text and "imo.org" in text
    assert "no conoce el ángulo de inundación" in text


def test_curve_warns_about_the_deck():
    assert "solo vale si esa flotación es la cubierta" in format_result(
        naval.righting_curve(PONTOON, 10, 2, DRAFT, 7))


@pytest.mark.parametrize("draft", [0, -1, 12, 15])
def test_curve_needs_freeboard(draft):
    with pytest.raises(ValueError, match="entre 0 y 12 m"):
        naval.righting_curve(PONTOON, 10, 2, draft, 7)


def test_curve_accepts_units_and_any_draft():
    r = naval.righting_curve(sympy.Matrix(PONTOON), Q_(10, "m"), "200 cm", "550 cm", Q_(7, "m"))
    assert m(r.volume, "m^3") == pytest.approx(L * B * 5.5)
    with pytest.raises(ValueError, match="KG"):
        naval.righting_curve(PONTOON, 10, 2, DRAFT, "6 kg")
    with pytest.raises(ValueError, match="Cuadernas"):
        naval.righting_curve(PONTOON[:-1], 10, 2, DRAFT, 7)      # Simpson 1/3 con n impar
    with pytest.raises(ValueError, match="volumen es cero"):
        naval.righting_curve([[0, 0, 0, 1]] * 3, 10, 1, 2, 1)


def test_righting_plot(tmp_path):
    r = naval.righting_curve(PONTOON, 10, 2, DRAFT, 7)
    p = naval.righting_plot(r, str(tmp_path / "gz.pdf"))
    assert (tmp_path / "gz.pdf").read_bytes().startswith(b"%PDF")
    assert [name for name, _, _ in p.texts] == ["GZ máx.", "anulación"]
    assert len(p.series[1].xs) == 91 and "anulación" in format_result(p)
    with pytest.raises(ValueError, match="curva_gz"):
        naval.righting_plot(naval.stability(naval.hydrostatics(BARGE, 10, 2), 6))


def test_curve_in_the_sheet_with_uncertainty_in_both_languages():
    from sextant.sheet import evaluate_sheet, result_text

    text = ("Y = [10 10 10 10 10 10 10; 10 10 10 10 10 10 10; 10 10 10 10 10 10 10]\n"
            "KG = 7.0 ± 0.1 [m]\n"
            "G = {}(Y, hx=50 [m], hz=2 [m], T=6 [m], kg=KG)\nG.gm")
    for name in ("curva_gz", "gz_curve"):
        results, _ = evaluate_sheet(text.format(name))
        assert [r.error for r in results if r.error] == []
        assert "1.56 ± 0.10 m" in result_text(results[3])   # GM = KM − KG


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
