"""Vigas: problemas resueltos en clase, casos con fórmula conocida y vigas al azar frente a elementos finitos."""

import math
import random
import re
import shutil
import subprocess
from types import SimpleNamespace

import numpy as np
import pytest
import sympy

from sextant.format import format_result
from sextant.latex import prepare_export, solve_if_needed
from sextant.modules import beams, beams_format
from sextant.modules.beams import beam, diagrams, distributed, fixed, hinge, load, moment, support
from sextant.modules.plot import export, plot
from sextant.modules.sections import profile_i, rectangle, section
from sextant.modules.units import Q_
from sextant.sheet import evaluate_sheet


def m(x):
    return Q_(x, "m")


def kN(x):
    return Q_(x, "kN")


def q(x):
    return Q_(x, "kN/m")


def kNm(x):
    return Q_(x, "kN*m")


def mm(x):
    return Q_(x, "mm")


E = Q_(210, "GPa")


@pytest.fixture(scope="module")
def girder():
    """La viga armada del problema 9 del tema 8: alas de 300 × 20 y alma de 560 × 10."""
    return section(rectangle(mm(300), mm(20)), rectangle(mm(10), mm(560)), rectangle(mm(300), mm(20)))


def value(quantity, unit):
    return quantity.to(unit).magnitude


def near(expected, rel=1e-9):
    return pytest.approx(expected, rel=rel, abs=1e-9)


# --- Problemas de clase ---

def test_uniform_and_point_load():
    v = beam(m(8), support(m(0)), support(m(8)), distributed(q(5)), load(kN(20), m(4)))
    assert value(v.RA, "kN") == near(30) and value(v.RB, "kN") == near(30)
    assert value(v.V(m(4)), "kN").tolist() == near([10, -10])          # el salto de la carga: los dos valores
    assert value(v.Mmax, "kN*m") == near(80) and value(v.xMmax, "m") == near(4)
    assert [p.V for p in v.pieces] == [[30, -5], [10, -5]]             # 30 − 5x
    assert [[float(c) for c in p.M] for p in v.pieces] == [[0, 30, -2.5], [80, 10, -2.5]]


def test_triangular_load_and_overhang():
    v = beam(m(8), support(m(0)), support(m(6)), distributed(q(0), m(0), m(6), q(12)), load(kN(10), m(8)))
    assert value(v.RA, "kN") == near(26 / 3) and value(v.RB, "kN") == near(112 / 3)
    assert value(v.Mmax, "kN*m") == near(-20) and value(v.xMmax, "m") == near(6)
    x, M = beams.largest(v.points["M"], 1)
    assert x == near(math.sqrt(26 / 3)) and M == near(17.009, rel=1e-4)


@pytest.fixture(scope="module")
def hinged():
    """El ejemplo de la rótula del tema 3, con las cargas inclinadas dadas por sus componentes."""
    one = load(kN(10), m(2), angle=math.degrees(math.atan2(6, 8)))
    two = load(kN(math.hypot(10, 10)), m(5), angle=-45)
    return beam(m(10), fixed(m(0)), hinge(m(4)), support(m(10)), one, two, distributed(q(5), m(6), m(10)), moment(kNm(12), m(10)))


def test_hinge_and_inclined_loads(hinged):
    v = hinged
    assert [value(getattr(v, name), unit) for name, unit in (("HA", "kN"), ("RA", "kN"), ("RB", "kN"), ("MA", "kN*m"))] == near([4, 21, 17, -68])
    assert [value(v.M(m(x)), "kN*m") for x in (0, 2, 4, 5, 6, 6.6, 10)] == near([-68, -26, 0, 13, 16, 16.9, -12])
    assert [value(v.N(m(x)), "kN") for x in (1, 3, 4.5, 7)] == near([-4, -10, -10, 0])
    assert [value(v.V(m(x)), "kN") for x in (1, 3, 5.5, 8)] == near([21, 13, 3, -7])
    # La rótula no interrumpe las leyes: el tramo de 2 a 5 m es uno solo.
    assert [(float(p.a), float(p.b)) for p in beams.merged(v.pieces, ("N", "V", "M"))] == [(0, 2), (2, 5), (5, 6), (6, 10)]


def test_plate_girder_stresses(girder):
    v = beam(m(4), fixed(m(0)), load(Q_(107910, "N"), m(4)), section=girder, sigma_e=Q_(265, "MPa"))
    assert abs(value(v.Mmax, "kN*m")) == near(431.64)
    assert value(v.sigma, "MPa") == near(112.0, rel=1e-3)
    assert value(v.tau, "MPa") == near(19.9, rel=1e-3)
    assert [value(f, "N/mm") for f in v.flows] == near([162.4, 162.4], rel=1e-3)
    assert v.eta == near(2.37, rel=3e-3)
    assert value(v.W, "mm**3") == near(431.64e6 / 265)


# --- Casos con fórmula conocida ---

def test_known_deflections(girder):
    EI = value(E * girder.Iz, "kN*m**2")
    common = {"section": girder, "E": E}
    v = beam(m(6), support(m(0)), support(m(6)), distributed(q(12)), **common)
    assert value(v.deflection, "m") == near(-5 * 12 * 6**4 / (384 * EI))
    assert value(v.slope(m(0)), "rad") == near(-12 * 6**3 / (24 * EI))
    v = beam(m(6), support(m(0)), support(m(6)), load(kN(10), m(3)), **common)
    assert value(v.deflection, "m") == near(-10 * 6**3 / (48 * EI)) and value(v.xdeflection, "m") == near(3)
    v = beam(m(3), fixed(m(0)), load(kN(10), m(3)), **common)
    assert value(v.deflection, "m") == near(-10 * 3**3 / (3 * EI))
    assert value(v.slope(m(3)), "rad") == near(-10 * 3**2 / (2 * EI))


def test_propped_cantilever():
    v = beam(m(8), fixed(m(0)), support(m(8)), distributed(q(6)))
    assert v.surplus == 1
    assert value(v.RA, "kN") == near(5 * 6 * 8 / 8) and value(v.RB, "kN") == near(3 * 6 * 8 / 8)
    assert value(v.MA, "kN*m") == near(-6 * 8**2 / 8)
    assert beams.largest(v.points["M"], 1) == near((5, 9 * 6 * 8**2 / 128))


def test_fixed_beam(girder):
    v = beam(m(6), fixed(m(0)), fixed(m(6)), distributed(q(12)), section=girder, E=E)
    assert v.surplus == 2 and v.across == 1
    assert value(v.MA, "kN*m") == near(-36) and value(v.MB, "kN*m") == near(-36)
    assert value(v.deflection, "m") == near(-12 * 6**4 / (384 * value(E * girder.Iz, "kN*m**2")))


def test_two_spans():
    v = beam(m(12), support(m(0)), support(m(6)), support(m(12)), distributed(q(10)))
    assert [value(R, "kN") for R in (v.RA, v.RB, v.RC)] == near([3 * 60 / 8, 10 * 60 / 8, 3 * 60 / 8])
    assert value(v.M(m(6)), "kN*m") == near(-10 * 6**2 / 8)


def test_axial_between_two_pinned_supports():
    v = beam(m(10), support(m(0), pinned=True), support(m(10), pinned=True), load(kN(30), m(4), angle=90))
    assert value(v.HA, "kN") == near(-18) and value(v.HB, "kN") == near(-12)
    assert value(v.N(m(2)), "kN") == near(18) and value(v.N(m(8)), "kN") == near(-12)
    assert value(v.RA, "kN") == near(0)            # a 90° no queda ningún resto vertical


# --- Al azar, frente a elementos finitos ---

def finite_elements(d) -> tuple:
    """(cortes, desplazamientos, fuerzas) con EI = 1: elementos de viga de Hermite entre cortes, sin nada de beams.py."""
    points = [float(x) for x in beams._cuts(d)]
    where = {x: n for n, x in enumerate(points)}
    extra = {float(x): 2 * len(points) + n for n, x in enumerate(d.hinges)}          # otro giro, a la derecha de cada rótula
    size = 2 * len(points) + len(extra)
    K, F = np.zeros((size, size)), np.zeros(size)
    for a, b in zip(points, points[1:]):
        h, rows = b - a, [2 * where[a], extra.get(a, 2 * where[a] + 1), 2 * where[b], 2 * where[b] + 1]
        K[np.ix_(rows, rows)] += np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h],
                                           [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]]) / h**3
        for l in d.loads:
            if l.kind == "distributed" and l.a <= a and b <= l.b:
                one, two = (float(l.q + (l.q2 - l.q) * (x - float(l.a)) / float(l.b - l.a)) for x in (a, b))
                F[rows] -= [h*(7*one + 3*two)/20, h*h*(3*one + 2*two)/60, h*(3*one + 7*two)/20, -h*h*(2*one + 3*two)/60]
    for l in d.loads:
        if l.kind == "load":
            F[2 * where[float(l.x)]] -= float(l.down)
        elif l.kind == "moment":
            F[2 * where[float(l.x)] + 1] -= float(l.M)
    held = [2 * where[float(s.x)] + k for s in d.supports for k in range(2 if s.fixed else 1)]
    free = [n for n in range(size) if n not in held]
    u = np.zeros(size)
    u[free] = np.linalg.solve(K[np.ix_(free, free)], F[free])
    return points, u, K @ u - F


def random_beam(seed: int) -> tuple:
    """(longitud, datos) de una viga que se sostiene, con cargas de todas las clases."""
    r = random.Random(seed)
    places, held = [((0, 12), ()), ((0, 5, 12), ()), ((0, 4, 9), ()), ((0, 12), (0,)), ((0, 7, 12), (0,)), ((0, 12), (0, 12)), ((0,), (0,)), ((2, 6, 9, 12), ())][seed % 8]
    items = [fixed(m(x)) if x in held else support(m(x)) for x in places]
    spare = len(places) + len(held) - 2
    inside = [x for x in range(1, 12) if x not in places]
    hinges = r.sample(inside, 1) if spare and seed % 3 else []
    items += [hinge(m(x)) for x in hinges]
    items += [load(kN(r.randint(-10, 30) or 5), m(r.choice([0, 3.5, *inside, 12]))) for _ in range(r.randint(1, 3))]
    a, b = sorted(r.sample(range(13), 2))
    items += [distributed(q(r.randint(1, 9)), m(a), m(b), q(r.randint(-5, 9))),
              moment(kNm(r.randint(5, 25) * r.choice([-1, 1])), m(r.choice([x for x in inside if x not in hinges])))]
    return m(12), items


@pytest.mark.parametrize("seed", range(24))
def test_random_beams_against_finite_elements(seed, girder):
    length, items = random_beam(seed)
    v = beam(length, *items, section=girder, E=E)
    points, u, forces = finite_elements(v.data)
    for (kind, x, _), found in zip(v.held, v.reactions):
        n = 2 * points.index(float(x))
        assert float(found) == near(forces[n] if kind == "R" else -forces[n + 1], rel=1e-6)
    EI, large = v.EI.magnitude, max(abs(u))
    for n, x in enumerate(points):
        assert value(v.v(m(x)), "m") * EI == pytest.approx(u[2 * n], abs=1e-6 * large)
        left = value(v.slope(m(x)), "rad")
        assert (left if np.ndim(left) == 0 else left[0]) * EI == pytest.approx(u[2 * n + 1], abs=1e-6 * large)


@pytest.mark.parametrize("seed", range(24))
def test_written_equations_hold(seed):
    """Cada ecuación de los pasos se cumple con los valores que da, y la compatibilidad también."""
    length, items = random_beam(seed)
    v = beam(length, *items)
    values = {f"{kind}{name}": value if kind == "R" or x == 0 else -value for (kind, x, name), value in zip(v.held, v.reactions)}
    checks = [(None, None), *((s.x, None) for s in v.data.supports),
              *((h, part) for h in v.data.hinges for part in ((0, h), (h, v.data.L)))]
    for about, part in checks:
        e = beams_format._equation(v, beams_format.TEXT, about, part)
        assert float(sum(c * values[name] for name, c in e.left.items()) - e.total) == pytest.approx(0, abs=1e-9)
    if v.surplus:
        found = beams.release(v)
        assert len(found.removed) == v.surplus
        for n in range(v.surplus):
            moved = sum(moves[n] for _, moves in found.loads) + sum(moves[n] * x for moves, x in zip(found.units, found.values))
            assert float(moved) == pytest.approx(0, abs=1e-9)


# --- Los signos, en un solo sitio ---

def test_one_constant_turns_every_sign(girder, monkeypatch):
    data = (m(8), fixed(m(0)), support(m(8)), distributed(q(5)))
    up = beam(*data, section=girder, E=E)
    text = format_result(up)
    assert value(up.deflection, "mm") < 0 and value(up.slope(m(8)), "rad") > 0
    assert "EI·v″ = M" in text and "positiva hacia arriba" in text and not diagrams(up).panels[-1].flip
    monkeypatch.setattr(beams, "UPWARD", -1)
    down = beam(*data, section=girder, E=E)
    other = format_result(down)
    assert value(down.deflection, "mm") == near(-value(up.deflection, "mm"))
    assert value(down.slope(m(8)), "rad") == near(-value(up.slope(m(8)), "rad"))
    assert "EI·v″ = −M" in other and "positiva hacia abajo" in other and diagrams(down).panels[-1].flip
    # Con palabras no cambia nada: la viga se mueve hacia el mismo sitio.
    pick = lambda text: [re.search(rf"^{name} .*$", text, re.M)[0] for name in ("flecha", "giro")]
    assert pick(text) == pick(other) and "hacia abajo" in pick(text)[0] and "antihorario" in pick(text)[1]


# --- Errores claros ---

@pytest.mark.parametrize("data, text", [
    ((support(m(0)), load(kN(1), m(3))), "gira a su alrededor"),
    ((load(kN(1), m(3)),), "no tiene apoyos"),
    ((support(m(0)), support(m(8)), hinge(m(3)), load(kN(1), m(2))), "es un mecanismo"),
    ((support(m(0)), support(m(4)), support(m(8)), hinge(m(1)), hinge(m(2)), load(kN(1), m(2))), "es un mecanismo"),
    ((fixed(m(0)), support(m(1)), hinge(m(3)), load(kN(1), m(6))), "un trozo se puede mover"),
    ((support(m(0), pinned=False), support(m(8), pinned=False), load(kN(1), m(3))), "se puede mover en horizontal"),
    ((support(m(0)), support(m(8)), load(kN(1), m(9))), "La carga de 1 kN está en x = 9 m, fuera de la viga"),
    ((support(m(0)), support(m(9)), load(kN(1), m(2))), "El apoyo está en x = 9 m, fuera"),
    ((support(m(0)), support(m(8)), distributed(q(2), m(3), m(12))), "fuera de la viga"),
    ((support(m(0)), support(m(8)), distributed(q(2), m(5), m(3))), "acabar a la derecha"),
    ((support(m(0)), support(m(0)), load(kN(1), m(2))), "dos apoyos en x = 0 m"),
    ((fixed(m(3)), load(kN(1), m(2))), "en un extremo de la viga"),
    ((support(m(0)), support(m(8)), hinge(m(8)), load(kN(1), m(2))), "está en un extremo"),
    ((support(m(0)), support(m(4)), support(m(8)), hinge(m(2)), moment(kNm(1), m(2))), "justo en la rótula"),
    ((support(m(0)), support(m(8))), "no tiene cargas"),
    ((support(m(0)), support(m(8)), kN(3)), "El dato 4 no es un vínculo"),
])
def test_clear_errors(data, text):
    with pytest.raises(ValueError, match=re.escape(text)):
        beam(m(8), *data)


@pytest.mark.parametrize("wrong, text", [
    (lambda: load(q(5), m(2)), "P no puede ser «5 kN/m»: lleva una unidad como [kN]"),
    (lambda: load(20, m(2)), "P no puede ser «20»"),
    (lambda: distributed(kN(5)), "q no puede ser «5 kN»: lleva una unidad como [kN/m]"),
    (lambda: moment(kN(5), m(1)), "M no puede ser «5 kN»: lleva una unidad como [kN·m]"),
    (lambda: support(kN(1)), "x no puede ser «1 kN»: lleva una unidad como [m]"),
    (lambda: beam(m(-2), support(m(0))), "La longitud tiene que ser mayor que 0"),
    (lambda: beam(m(8), support(m(0)), support(m(8)), distributed(q(1)), E=E), "Falta la sección"),
    (lambda: beam(m(8), support(m(0)), support(m(8)), distributed(q(1)), section=rectangle(mm(10), mm(20))), "el resultado de seccion"),
])
def test_wrong_units(wrong, text):
    with pytest.raises(ValueError, match=re.escape(text)):
        wrong()


def test_reading_a_law_outside_the_beam():
    v = beam(m(8), support(m(0)), support(m(8)), distributed(q(5)))
    with pytest.raises(ValueError, match="fuera de la viga"):
        v.M(m(9))


# --- Lo que se ve ---

def test_text_of_a_statically_determinate_beam():
    text = format_result(beam(m(8), support(m(0)), support(m(8)), distributed(q(5)), load(kN(20), m(4))))
    assert text.startswith("viga de 8 m, isostática · M máx = 80 kN·m en x = 4 m")
    for line in ("ΣM_A = 0: R_B·8 = 5·8·4 + 20·4 = 240  → R_B = 30 kN", "ΣF = 0:   R_A + R_B = 5·8 + 20 = 60  → R_A = 60 − 30 = 30 kN",
                 "0–4 m  30 − 5x  30x − 2.5x²", "4–8 m  10 − 5x  80 + 10x − 2.5x²", "tracciona abajo"):
        assert line in text


def test_text_of_the_class_method():
    """Quitar vínculos, superposición y compatibilidad."""
    text = format_result(beam(m(6), fixed(m(0)), fixed(m(6)), distributed(q(12))))
    for line in ("hiperestática de grado 3 (1 en horizontal)", "Sobran 2 vínculos: se quitan R_B, M_B y queda un voladizo", "1944 hacia abajo",
                 "flecha en B: 1944 − 72·R_B − 18·M_B = 0", "giro en B:   432 − 18·R_B − 6·M_B = 0", "R_B = 36 kN, M_B = −36 kN·m"):
        assert line in text
    text = format_result(beam(m(12), support(m(0)), support(m(6)), support(m(12)), distributed(q(10))))
    assert "Sobra 1 vínculo: se quita R_B y queda una viga isostática" in text


def test_no_maximum_where_the_shear_is_never_zero():
    """V = 69.6 − 13x + x² tiene raíces complejas: no es un máximo."""
    v = beam(m(12), support(m(0)), support(m(6)), support(m(12)), distributed(q(10), m(0), m(7), q(-4)), load(kN(10), m(8)),
             load(kN(15), m(8.6)), moment(kNm(-7), m(9.5)), distributed(q(3), m(5), m(12)))
    assert format_result(v).count("V = 0") == 1


def test_section_warnings_reach_the_beam():
    v = beam(m(6), support(m(0)), support(m(6)), distributed(q(5)), section=section(profile_i(mm(300), mm(150), mm(7.1), mm(10.7), mm(15))))
    assert "alas inclinadas" in v.notice


def test_sheet_in_two_languages():
    results = evaluate_sheet("v = viga(8 [m], apoyo(0 [m]), apoyo(8 [m]), carga(20 [kN], 4 [m], angulo=30))\nv.HA\n"
                             "w = beam(8 [m], support(0 [m]), support(8 [m]), load(20 [kN], 4 [m], angle=30))\nw.HA\ncarga = 3 [kN]\ncarga")[0]
    assert [r.error for r in results] == [None] * 6
    assert value(results[1].value, "kN") == near(-10) == value(results[3].value, "kN")
    assert value(results[5].value, "kN") == 3          # carga también puede ser una variable


def test_solver_finds_a_load_and_a_size():
    _, report = solve_if_needed("v = viga(6 [m], apoyo(0 [m]), apoyo(6 [m]), carga(P, 3 [m]))\nv.Mmax = 45 [kN*m]\nP ~ 10 [kN]", solve=True)
    assert value(report.values["P"], "kN") == near(30, rel=1e-6)
    _, report = solve_if_needed("s = seccion(rectangulo(b, 2*b))\nv = viga(6 [m], apoyo(0 [m]), apoyo(6 [m]), carga(20 [kN], 3 [m]), seccion=s)\n"
                                "v.sigma = 10 [MPa]\nb ~ 150 [mm]", solve=True)
    assert value(report.values["b"], "mm") == near((30e6 * 6 / 4 / 10) ** (1 / 3), rel=1e-6)          # W = b·(2b)²/6


# --- Los diagramas ---

def test_diagrams(hinged, girder):
    p = plot(hinged)
    assert [panel.name for panel in p.panels] == ["N", "V", "M"]
    assert [panel.flip for panel in p.panels] == [False, False, True]          # M, en el lado de la fibra traccionada
    assert p.panels[2].labels == ("x [m]", "M [kN·m]")
    assert {"-68", "-26", "13", "16.9", "-12"} <= {text for text, *_ in p.panels[2].marks}
    assert [text for text, *_ in p.panels[0].marks] == ["-10", "-4"]
    v = beam(m(8), support(m(0)), support(m(6)), load(kN(10), m(8)), section=girder, E=E)
    assert [panel.name for panel in plot(v).panels] == ["V", "M", "v"]
    assert plot(v).panels[-1].series[0].ys[-1] < 0          # el extremo libre no vuelve a 0


@pytest.mark.parametrize("seed", range(8))
def test_diagram_values_do_not_overlap(seed, girder):
    length, items = random_beam(seed)
    for panel in diagrams(beam(length, *items, section=girder, E=E)).panels:
        top = max(map(abs, panel.series[0].ys))
        boxes = []
        for text, x, y, side in panel.marks:
            start = {"left": x, "right": x - 1.2, "center": x - 0.6}[side]
            assert all(start >= other + 1.2 - 1e-9 or other >= start + 1.2 - 1e-9 or abs(y - height) >= 0.22 * top - 1e-9 for other, height in boxes), text
            boxes.append((start, y))


def test_diagrams_in_the_terminal():
    text = format_result(plot(beam(m(8), fixed(m(0)), support(m(8)), distributed(q(5)), load(kN(20), m(4)))))
    assert "V [kN]" in text and "M [kN·m]" in text and "38.75" in text
    lines = text.splitlines()
    assert next(n for n, line in enumerate(lines) if "-70" in line) < next(n for n, line in enumerate(lines) if "45" in line)      # −70, arriba


def test_exported_diagrams(tmp_path, hinged):
    path = tmp_path / "v.svg"
    assert export(plot(hinged), f"{path} coma") == str(path.resolve())
    text = path.read_text(encoding="utf-8")
    assert re.search(r'width="340\.\d+pt" height="306\.\d+pt"', text)          # 12 × 10.8 cm: tres diagramas de 3.6


def test_plot_needs_one_whole_beam(hinged):
    for wrong in ((hinged, hinged), (support(m(0)),)):
        with pytest.raises(ValueError, match="una sola viga entera"):
            plot(*wrong)


# --- LaTeX ---

SHEET = """s = seccion(rectangulo(300 [mm], 20 [mm]), rectangulo(10 [mm], 560 [mm]), rectangulo(300 [mm], 20 [mm]))
a = viga(8 [m], empotrado(0 [m]), apoyo(8 [m]), repartida(5 [kN/m]), carga(20 [kN], 4 [m]), seccion=s, E=210 [GPa], sigma_e=275 [MPa], gamma_M=1.05)
b = viga(10 [m], empotrado(0 [m]), rotula(4 [m]), apoyo(10 [m]), carga(10 [kN], 2 [m], angulo=30), repartida(-5 [kN/m], 6 [m], 10 [m], 3 [kN/m]), momento(12 [kN*m], 10 [m]))
c = viga(4000 [mm], empotrado(4000 [mm]), carga(107910 [N], 0 [mm]), carga(-20000 [N], 2000 [mm]), seccion=s, E=210 [GPa])"""

# Las macros que usa Sextant de resistencia_macros.sty, con sus argumentos y sin dibujar nada.
MACROS = r"""\ProvidesPackage{resistencia_macros}
\RequirePackage{tikz}
\usetikzlibrary{arrows.meta}
\tikzset{rm/punto/.style={}, rm/carga etiqueta/.style={}}
\newenvironment{diagrama}[1][1]{\begin{tikzpicture}[scale=#1]}{\end{tikzpicture}\typeout{CON MACROS}}
\NewDocumentCommand{\barra}{O{} m m}{\draw #2 -- #3;}
\NewDocumentCommand{\apoyoFijo}{O{} m}{\path #2;}
\NewDocumentCommand{\apoyoMovil}{O{} m}{\path #2;}
\NewDocumentCommand{\empotramiento}{O{} m}{\path #2;}
\NewDocumentCommand{\rotula}{O{} m}{\path #2;}
\NewDocumentCommand{\carga}{O{} m m m m m}{\path #2 #3; \pgfmathsetmacro{\total}{#4+#5}}
\NewDocumentCommand{\fuerza}{O{} m m m}{\pgfmathsetmacro{\total}{#3}\node at #2 {#4};}
\NewDocumentCommand{\momento}{O{} m m}{\node at #2 {#3};}
\NewDocumentCommand{\cota}{O{} m m m}{\path #2 #3 node {#4};}
\newcommand{\ejeD}[3]{\node at (#2,#1) {#3};}
\newcommand{\guia}[3]{\draw (#1,#2) -- (#1,#3);}
\newcommand{\valorD}[4][left]{\node[#1] at (#2,#3) {#4};}
\NewDocumentCommand{\caja}{O{0} m m}{\path #3;}
\NewDocumentCommand{\ley}{O{} m m m}{\path #2 #3; \draw plot[domain=0:1, samples=5] (\x, {0.001*(#4)});}
"""


def test_latex_carries_both_drawings(tmp_path):
    tex = prepare_export(SHEET, tmp_path / "v.tex", document=True).tex
    assert "\\IfFileExists{resistencia_macros.sty}{\\usepackage{resistencia_macros}}{}" in tex
    assert tex.count("\\ifcsname ley\\endcsname") == 3 == tex.count("\n\\else\n") == tex.count("\n\\fi\n")
    assert "\\ley[longitud=4, escala=0.0157143, lado=der]" in tex and "{-70 + 38.75*\\x - 2.5*\\x^2}" in tex
    assert "\\caja{flector-}" in tex and "\\caja{cortante+}" in tex
    assert "R_{B}\\cdot \\num{8}" in tex and "EI\\,v'' = M" in tex
    fragment = prepare_export(SHEET, tmp_path / "v.tex").tex
    assert re.search(r"% +\\usepackage\{.*tikz\}", fragment) and re.search(r"% +\\IfFileExists\{resistencia_macros", fragment)
    assert "resistencia_macros" not in prepare_export("a = 2 [m]", tmp_path / "w.tex").tex


def test_laws_that_pgf_can_compute():
    """pgf no admite números de más de 16383: con milímetros y newtons, la ley sale ya en cm."""
    v = beam(mm(4000), fixed(mm(0)), distributed(Q_(20, "N/mm")))
    for law, a, b in ((p.M, p.a, p.b) for p in v.pieces):
        long, text, scale = beams_format._pgf_law(law, a, b, 1, 1.1 / 160e6)
        assert (long, scale) == (1.0, 1.0)
        assert max(float(n) for n in re.findall(r"[\d.]+", re.sub(r"\^\d", "", text))) < 10


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
@pytest.mark.parametrize("macros", [False, True])
def test_beams_compile(tmp_path, macros):
    if macros:
        (tmp_path / "resistencia_macros.sty").write_text(MACROS, encoding="utf-8")
    (tmp_path / "v.tex").write_text(prepare_export(SHEET, tmp_path / "v.tex", document=True).tex, encoding="utf-8")
    done = subprocess.run(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "v.tex"], cwd=tmp_path,
                          capture_output=True, timeout=120)
    log = done.stdout.decode("utf-8", "replace")
    assert done.returncode == 0, log[-1500:]
    assert not macros or "CON MACROS" in log
    assert "Overfull" not in log


def test_items_alone_and_other_values():
    assert "va dentro de" in format_result(support(m(0)))
    assert beams_format.format_result(SimpleNamespace(other=1)) is None and beams_format.latex_result(3) is None


def test_viewer_offers_the_size_of_the_diagrams():
    from textual.widgets import Select

    from sextant.tui.plot_view import PlotApp
    from test_tui import run

    async def test():
        app = PlotApp(plot(beam(m(8), support(m(0)), support(m(8)), distributed(q(5)))))
        async with app.run_test(size=(100, 40)) as pilot:
            await pilot.pause()
            assert app.screen.query_one("#export-size", Select).value == "12x7.2"          # V y M, a 3.6 cm cada uno

    run(test)


def test_a_constant_stretch_has_its_number_only_once():
    r = beam(m(10), fixed(m(0)), hinge(m(4)), support(m(7)), support(m(10)), distributed(q(0), m(0), m(4), q(9)),
             load(kN(15), m(8.5)), moment(kNm(6), m(5.5)))
    shear = [text for text, *_ in plot(r).panels[0].marks]
    assert len(shear) == len(set(shear))


def test_a_number_the_curve_would_cross_goes_to_the_other_side_of_the_axis():
    r = beam(m(10), fixed(m(0)), hinge(m(4)), support(m(7)), support(m(10)), distributed(q(0), m(0), m(4), q(9)),
             load(kN(15), m(8.5), angle=30), moment(kNm(6), m(5.5)))
    height = {text: y for text, _, y, _ in plot(r).panels[2].marks}
    assert height["-10.349"] == pytest.approx(-10.349, rel=1e-4) and 0 < height["-4.3489"] < 1e-6
    tex = beams_format.drawing(r)
    assert "{$-\\num{4.3489}$}" in tex and "e-9" not in tex


def test_the_diagrams_do_not_change_the_next_plot():
    x = sympy.Symbol("x")
    before = format_result(plot(x**2, (x, 0, 3)))
    format_result(plot(beam(m(8), support(m(0)), support(m(8)), distributed(q(5)))))
    assert format_result(plot(x**2, (x, 0, 3))) == before


def test_the_two_numbers_of_a_jump_go_next_to_their_end():
    """Donde el cortante cambia de signo de golpe, cada número va junto a su extremo, y no al otro lado del eje."""
    r = beam(m(8), fixed(m(0)), support(m(8)), distributed(q(12)), load(kN(40), m(5)))
    jump = {text: (y, side) for text, x, y, side in plot(r).panels[0].marks if x == 5}
    assert jump == {"21.445": (near(21.445, rel=1e-4), "left"), "-18.555": (near(-18.555, rel=1e-4), "right")}


def test_a_distributed_load_does_not_cover_the_hinges():
    r = beam(m(8), fixed(m(0)), hinge(m(6)), support(m(8)), distributed(q(12)))
    tex = beams_format.picture(r)
    assert tex.index("fill=black!8") < tex.index("circle[radius=0.09]")
    tex = beams_format.class_picture(r)
    assert tex.index("\\carga[") < tex.index("\\rotula{")
