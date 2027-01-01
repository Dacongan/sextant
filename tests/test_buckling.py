"""Pandeo: los problemas del tema 9, casos límite, secciones giradas y la carga crítica frente a elementos finitos."""

import math
import re
import shutil
import subprocess

import numpy as np
import pytest

from sextant.format import format_result
from sextant.latex import prepare_export, solve_if_needed, write_export
from sextant.modules.beams import beam, fixed, load
from sextant.modules.buckling import CURVES, buckling, reduction
from sextant.modules.plot import plot
from sextant.modules.sections import polygon, profile_i, rectangle, section, tube
from sextant.modules.units import Q_
from sextant.sheet import evaluate_sheet

E, S275, S355 = Q_(210, "GPa"), Q_(275, "MPa"), Q_(355, "MPa")


def m(x):
    return Q_(x, "m")


def mm(x):
    return Q_(x, "mm")


def kN(x):
    return Q_(x, "kN")


def near(expected, rel=1e-3):
    return pytest.approx(expected, rel=rel)


def pipe(d, t):
    return section(tube(mm(d), mm(t)))


def heb(h, b, tw, tf, r):
    return section(profile_i(mm(h), mm(b), mm(tw), mm(tf), mm(r)))


HEB120 = (120, 120, 6.5, 11, 12)


# --- Problemas del tema 9 ---

@pytest.mark.parametrize("supports, beta, load_, slender, stress", [
    ("empotrada-libre", 2, 37.7, 269.2, 28.6), ("articulada-articulada", 1, 150.7, 134.6, 114.4),
    ("empotrada-articulada", 0.7, 307.7, 94.2, 233.4), ("empotrada-empotrada", 0.5, 603.0, 67.3, 457.5)])
def test_problem_1_four_supports(supports, beta, load_, slender, stress):
    p = buckling(pipe(88.9, 5), m(4), E, S275, supports=supports)
    assert p.xy.beta == beta
    assert [p.Pcr.magnitude, p.slenderness, p.sigma_E.magnitude, p.lambda_lim] == near([load_, slender, stress, 86.8], rel=2e-3)
    assert p.zone == {2: "euler", 1: "euler", 0.7: "between", 0.5: "short"}[beta]
    # Las dos maneras, solo entre los dos límites.
    assert ("de las dos maneras" in format_result(p)) == (beta == 0.7)
    assert (p.Pc.magnitude == near(p.Pcr.magnitude)) == (p.zone == "euler")


def test_problem_2_a_length_for_each_plane():
    p = buckling(heb(*HEB120), (m(6), m(3)), E, S275, N=kN(160))
    assert [p.xy.Pcr.magnitude, p.xz.Pcr.magnitude] == near([497.4, 732.3], rel=3e-3)
    assert [p.xy.slenderness, p.xz.slenderness] == near([119.0, 98.0], rel=3e-3)
    assert p.worst is p.xy and p.sigma_E.magnitude == near(146.3, rel=3e-3)
    assert p.zone == "between" and (p.Pcr / p.N).to("").magnitude == near(3.11, rel=3e-3)
    short = buckling(heb(*HEB120), m(2.5), E, S275)
    assert short.zone == "short" and [short.slenderness, short.sigma_E.magnitude] == near([81.7, 310], rel=3e-3)
    assert buckling(heb(160, 160, 8, 13, 15), m(6), E, S275).xz.Pcr.magnitude == near(511.8, rel=3e-3)


def test_problem_3_supports_for_each_plane():
    flat = section(rectangle(mm(22), mm(44)))
    p = buckling(flat, m(1.5), E, S275, beta=(1, 0.5), N=kN(40))
    assert [p.xy.Pcr.magnitude, p.xz.Pcr.magnitude] == near([143.9, 143.9])
    assert p.same and "los dos planos, igual" in format_result(p)
    assert p.slenderness == near(118.1) and (p.Pcr / p.N).to("").magnitude == near(3.60)
    named = buckling(flat, m(1.5), E, S275, supports=("biarticulada", "biempotrada"))
    assert [q.beta for q in named.planes] == [1, 0.5]
    turned = buckling(section(rectangle(mm(44), mm(22))), m(1.5), E, S275, beta=(1, 0.5))
    assert [turned.xy.Pcr.magnitude, turned.xz.Pcr.magnitude] == near([36.0, 575.4])


def test_problems_4_and_5():
    p = buckling(pipe(60.3, 4), m(2.5), E, S275)
    assert [p.Pcr.magnitude, p.slenderness] == near([93.4, 125.3]) and p.zone == "euler"
    p = buckling(pipe(48.3, 3.2), m(4), E, S275)
    assert [p.Pcr.magnitude, p.slenderness] == near([15.0, 250.2], rel=4e-3)
    assert buckling(pipe(48.3, 3.2), m(1.4), E, S275).slenderness == near(87.6)


@pytest.mark.parametrize("length, chi, resistance", [(4, 0.590, 526.7), (2, 0.906, 809.2), (8, 0.184, 164.2)])
def test_problem_6_eurocode(length, chi, resistance):
    p = buckling(pipe(139.7, 6.3), m(length), E, S355, curve="a", N=kN(450))
    assert [p.chi, p.Nb.magnitude] == near([chi, resistance], rel=3e-3)
    if length == 4:
        assert [p.Pcr.magnitude, p.slenderness, p.weakest.reduced, p.weakest.phi, p.usage] == near([762.5, 84.7, 1.109, 1.210, 0.854], rel=1e-3)
    assert ("NO cumple" in format_result(p)) == (length == 8)


def test_problem_7_a_curve_for_each_plane():
    p = buckling(heb(*HEB120), (m(6), m(3)), E, S275, curve=("b", "c"), N=kN(240))
    assert [p.xy.chi, p.xz.chi, p.Nb.magnitude] == near([0.394, 0.469, 350.9], rel=3e-3)
    p = buckling(heb(100, 100, 6, 10, 12), (m(6), m(3)), E, S275, curve=("b", "c"))
    assert [p.xy.chi, p.xz.chi, p.Nb.magnitude] == near([0.289, 0.362, 196.9], rel=4e-3)         # los apuntes parten de la i de catálogo, con tres cifras
    p = buckling(heb(*HEB120), m(2.5), E, S275, curve=("b", "c"))
    assert p.weakest is p.xz and [p.chi, p.Nb.magnitude] == near([0.575, 512.0], rel=3e-3)


@pytest.mark.parametrize("d, t, resistance", [(193.7, 6.3, 1068), (139.7, 8, 759), (168.3, 6.3, 863), (168.3, 8, 1078), (193.7, 8, 1340)])
def test_problem_8_choosing_a_tube(d, t, resistance):
    assert buckling(pipe(d, t), m(5), E, S355, beta=0.7, curve="a").Nb.magnitude == near(resistance, rel=2e-3)


def test_strut_of_chapter_9():
    p = buckling(pipe(114.3, 6.3), m(3.2), Q_(206, "GPa"), Q_(235, "MPa"), N=kN(250))
    assert [p.slenderness, p.sigma_E.magnitude, p.Pcr.magnitude] == near([83.7, 290, 621], rel=3e-3)
    assert [p.sigma_c.magnitude, p.Pc.magnitude, p.n] == near([187, 401, 1.60], rel=4e-3)
    p = buckling(pipe(114.3, 6.3), m(3.2), Q_(206, "GPa"), Q_(235, "MPa"), beta=0.7)
    assert [p.sigma_c.magnitude, p.Pc.magnitude] == near([212, 453], rel=4e-3)


def test_stiffener_of_chapter_9():
    """El longitudinal con su plancha asociada: la carga lo flexiona en su plano, así que el otro se deja muy corto."""
    s = section(rectangle(mm(10), mm(150)), rectangle(mm(600), mm(10)))
    p = buckling(s, (m(3.6), mm(100)), Q_(206, "GPa"), S355)
    assert [p.xy.I.to("cm**4").magnitude, p.xy.i.to("mm").magnitude, p.xy.slenderness] == near([1054, 37.5, 96], rel=3e-3)
    assert [p.sigma_E.magnitude, p.sigma_c.magnitude] == near([220, 212], rel=5e-3) and p.zone == "between"
    p = buckling(s, (m(7.2), mm(100)), Q_(206, "GPa"), S355)
    assert p.sigma_c.magnitude == near(55, rel=5e-3) and p.zone == "euler"


# --- Elementos finitos: la carga crítica, sin nada de buckling.py ---

def critical_load(EI: float, L: float, left: str, right: str, count: int = 24) -> float:
    """La menor N con det(K − N·G) = 0: elementos de viga de Hermite con su rigidez geométrica."""
    h, size = L / count, 2 * (count + 1)
    K, G = np.zeros((size, size)), np.zeros((size, size))
    for n in range(count):
        rows = np.arange(2 * n, 2 * n + 4)
        K[np.ix_(rows, rows)] += EI / h**3 * np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h], [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]])
        G[np.ix_(rows, rows)] += np.array([[36, 3*h, -36, 3*h], [3*h, 4*h*h, -3*h, -h*h], [-36, -3*h, 36, -3*h], [3*h, -h*h, -3*h, 4*h*h]]) / (30 * h)
    held = {"fixed": (0, 1), "pinned": (0,), "free": ()}
    gone = {*held[left], *(size - 2 + n for n in held[right])}
    free = [n for n in range(size) if n not in gone]
    loads = np.linalg.eigvals(np.linalg.solve(K[np.ix_(free, free)], G[np.ix_(free, free)])).real
    return 1 / loads.max()


@pytest.mark.parametrize("left, right, supports, rel", [
    ("fixed", "free", "empotrada-libre", 1e-5), ("pinned", "pinned", "biarticulada", 1e-5),
    ("fixed", "pinned", "empotrada-articulada", 3e-3),         # 0.7 es el redondeo de 0.6992
    ("fixed", "fixed", "biempotrada", 1e-4)])
@pytest.mark.parametrize("shape, length", [((88.9, 5), 4), ((193.7, 8), 7.5)])
def test_critical_load_against_finite_elements(left, right, supports, rel, shape, length):
    p = buckling(pipe(*shape), m(length), E, S275, supports=supports)
    EI = (E * p.xy.I).to("kN*m**2").magnitude
    assert p.Pcr.magnitude == near(critical_load(EI, length, left, right), rel=rel)


# --- Límites ---

@pytest.mark.parametrize("length", [0.001, 0.01, 0.1, 0.5, 1, 2, 3, 5, 10])
def test_a_short_bar_never_passes_the_yield_load(length):
    p = buckling(pipe(88.9, 5), m(length), E, S275, curve="a0")
    squash = (S275 * p.sec.A).to("kN").magnitude
    assert p.Pc.magnitude <= squash and p.Nb.magnitude <= squash / 1.05 * (1 + 1e-12)
    if length <= 0.01:
        assert p.Pc.magnitude == near(squash, rel=1e-5) and p.chi == 1


def test_both_formulas_meet():
    """En √2·λ_lím las dos dan σ_e/2, sin salto."""
    s = pipe(88.9, 5)
    i, limit = s.iz.to("m").magnitude, math.pi * math.sqrt(210e3 / 275)
    below, above = (buckling(s, m(math.sqrt(2) * limit * i * f), E, S275) for f in (1 - 1e-9, 1 + 1e-9))
    assert (below.zone, above.zone) == ("between", "euler")
    assert below.sigma_c.magnitude == near(137.5, rel=1e-6) and above.sigma_c.magnitude == near(137.5, rel=1e-6)
    assert buckling(s, m(limit * i * (1 - 1e-6)), E, S275).zone == "short"


def test_reduction_factor():
    assert reduction(0.2, 0.21)[1] == 1 and reduction(0.05, 0.76)[1] == 1
    for alpha in CURVES.values():
        values = [reduction(x, alpha)[1] for x in np.linspace(0, 3, 100)]
        assert all(a >= b for a, b in zip(values, values[1:])) and values[0] == 1
        assert values[-1] < 1 / 3**2                            # siempre por debajo de Euler
    assert reduction(0.20001, 0.76)[1] == near(1, rel=1e-4)       # sin salto


# --- Una sección sin simetría ---

def angle_section():
    """Un angular de 100 × 60 × 8."""
    return section(polygon(Q_([[0, 0], [60, 0], [60, 8], [8, 8], [8, 100], [0, 100]], "mm")))


def test_unsymmetrical_section_uses_the_least_principal_inertia():
    s = angle_section()
    p = buckling(s, m(2), E, S275)
    least = min(s.Iz, s.Iy)
    assert p.skew and s.I2 < 0.8 * least
    assert p.Pcr.magnitude == near((math.pi**2 * E * s.I2 / m(2)**2).to("kN").magnitude, rel=1e-9)
    assert not hasattr(p, "xy") and "eje principal 2" in format_result(p)
    assert not hasattr(p, "notice")


def test_rotated_axes_with_different_data_stay_on_the_safe_side():
    s = angle_section()
    p = buckling(s, (m(2), m(1)), E, S275, curve=("a", "c"))
    worst = buckling(s, m(2), E, S275, curve="c")
    assert p.Pc == worst.Pc and p.Nb == worst.Nb and "lado de la seguridad" in p.notice
    # La de verdad, con un modo senoidal en cada plano, queda por encima.
    Iz, Iy, Izy = (Q_(v, "mm**4").to("m**4").magnitude * 210e6 for v in (s.axes.Iz, s.axes.Iy, s.axes.Izy))
    assert p.Pcr.magnitude <= math.pi**2 * np.linalg.eigvalsh([[Iz, Izy], [Izy, Iy]]).min() / 2**2 * (1 + 1e-9)


# --- Datos ---

@pytest.mark.parametrize("names, beta", [
    (("empotrada-libre", "libre-empotrada", "fixed-free", "Empotrada - Libre"), 2), (("biarticulada", "articulada-articulada", "pinned-pinned"), 1),
    (("empotrada-articulada", "articulada-empotrada", "pinned-fixed"), 0.7), (("biempotrada", "empotrada-empotrada", "fixed-fixed"), 0.5)])
def test_supports_by_name(names, beta):
    assert {buckling(pipe(88.9, 5), m(4), E, S275, supports=name).xy.beta for name in names} == {beta}


@pytest.mark.parametrize("change, text", [
    ({"supports": "libre-libre"}, "No conozco los apoyos"), ({"supports": "empotrada"}, "No conozco los apoyos"), ({"supports": "colgada-libre"}, "No conozco"),
    ({"supports": "biarticulada", "beta": 2}, "no los dos"), ({"beta": 0}, "mayor que 0"), ({"beta": (1, 2, 3)}, "por parejas"),
    ({"curve": "e"}, "No conozco la curva"), ({"gamma_M1": 0}, "mayor que 0"), ({"L": m(-1)}, "mayor que 0"), ({"L": 4}, "unidad"),
    ({"E": Q_(210, "mm")}, "GPa"), ({"section": 3}, "seccion"), ({"sigma_e": Q_(0, "MPa")}, "mayor que 0|unidad")])
def test_clear_errors(change, text):
    data = {"section": pipe(88.9, 5), "L": m(4), "E": E, "sigma_e": S275} | change
    with pytest.raises(ValueError) as error:
        buckling(**data)
    assert re.search(text, str(error.value))


def test_compression_with_either_sign():
    one, two = (buckling(pipe(88.9, 5), m(4), E, S275, N=kN(n)) for n in (60, -60))
    assert one.zone == "euler" and one.n == two.n == near(150.7 / 60)
    assert not hasattr(buckling(pipe(88.9, 5), m(4), E, S275, N=kN(0)), "n")


def test_what_it_does_not_check_is_always_said():
    assert "abolladura" in format_result(buckling(pipe(88.9, 5), m(4), E, S275))


# --- En la Hoja, la curva y LaTeX ---

SHEET = """s = seccion(perfil_I(120 [mm], 120 [mm], 6.5 [mm], 11 [mm], 12 [mm]))
p = pandeo(s, (6 [m], 3 [m]), 210 [GPa], 275 [MPa], N=160 [kN], curva=('b', 'c'))
q = pandeo(s, 4 [m], 210 [GPa], 275 [MPa], apoyos='empotrada-libre')
a = p.xy.esbeltez
t = seccion(tubo(88.9 [mm], 5 [mm]))
r = pandeo(t, 0.1 [m], 210 [GPa], 275 [MPa], curva='a')
k = pandeo(t, 4 [m], 210 [GPa], 275 [MPa], beta=0.7)
u = seccion(poligono([0 0; 60 0; 60 8; 8 8; 8 100; 0 100] [mm]))
w = pandeo(u, (2 [m], 1 [m]), 210 [GPa], 275 [MPa])
plot(p)
"""


def test_sheet_in_two_languages():
    results, names = evaluate_sheet(SHEET, {})
    assert [r.error for r in results if r.error] == []
    assert names["a"] == near(119.0, rel=3e-3) and names["q"].xy.beta == 2
    english = SHEET
    for spanish, word in {"seccion": "section", "perfil_I": "profile_I", "pandeo": "buckling", "curva": "curve", "apoyos": "supports", "poligono": "polygon",
                          "empotrada-libre": "fixed-free", "esbeltez": "slenderness", "tubo": "tube"}.items():
        english = english.replace(spanish, word)
    results, other = evaluate_sheet(english, {})
    assert [r.error for r in results if r.error] == [] and other["a"] == names["a"]


def test_solver_finds_the_length():
    _, report = solve_if_needed("s = seccion(tubo(88.9 [mm], 5 [mm]))\np = pandeo(s, L, 210 [GPa], 275 [MPa])\np.Pcr = 100 [kN]\nL ~ 3 [m]", solve=True)
    assert report.values["L"].to("m").magnitude == near(4 * math.sqrt(150.7 / 100))


def test_curve(tmp_path):
    p = buckling(heb(*HEB120), (m(6), m(3)), E, S275, curve=("b", "c"))
    drawn = plot(p)
    curve, dots = drawn.series[0], drawn.series[-1]
    assert max(curve.ys) == near(275) and all(a >= b - 1e-9 for a, b in zip(curve.ys, curve.ys[1:]))
    assert dots.xs == near([p.xy.slenderness, p.xz.slenderness])
    assert dots.ys == near(list(np.interp(dots.xs, curve.xs, curve.ys)))
    assert len([s for s in drawn.series if "Eurocódigo" in s.label]) == 2
    assert plot(p, file=str(tmp_path / "p.pdf")).file
    with pytest.raises(ValueError, match="una sola barra"):
        plot(p, p)


def test_with_the_axial_force_of_a_beam():
    """N sale de la viga: v.Nmax, negativa a compresión."""
    s = pipe(88.9, 5)
    v = beam(m(2), fixed(m(0)), load(kN(50), m(2), angle=-90), section=s)
    p = buckling(s, m(2), E, S275, supports="empotrada-libre", N=v.Nmax)
    assert p.N.magnitude == near(50)


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
def test_buckling_compiles(tmp_path):
    write_export(prepare_export(SHEET, tmp_path / "p.tex", document=True))
    done = subprocess.run(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "p.tex"], cwd=tmp_path,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0, done.stdout[-3000:]
    assert "Overfull \\hbox" not in done.stdout, [line for line in done.stdout.split("\n") if "Overfull" in line]


def test_the_texts_of_the_curve_do_not_overlap():
    """Con dos esbelteces parecidas, un solo texto; con una barra muy larga, λ_lím al otro lado de su raya."""
    plate = section(rectangle(mm(200), mm(15)), rectangle(mm(8), mm(370)), rectangle(mm(200), mm(15)))
    close = plot(buckling(plate, (m(6), m(3)), E, S355, beta=(1, 0.5)))
    assert [text for text, *_ in close.texts][0] == "planos xz y xy" and len(close.texts) == 4
    apart = plot(buckling(plate, m(4), E, S275))
    assert [text for text, *_ in apart.texts][:2] == ["plano xy", "plano xz"]
    slender = buckling(plate, m(25), E, S275, supports="empotrada-libre")
    places = {text: x for text, x, _ in plot(slender).texts}
    assert places["√2·λ_lím"] - places["λ_lím"] > 0.1 * plot(slender).xlim[1]
