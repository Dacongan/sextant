"""Tensiones: apuntes de clase, casos límite, estados al azar frente a los autovalores y a un barrido de planos, y puntos de una viga."""

import math
import random
import shutil
import subprocess

import numpy as np
import pytest

from sextant.format import format_result
from sextant.latex import prepare_export, write_export
from sextant.modules import stresses
from sextant.modules.beams import beam, distributed, fixed, load, support
from sextant.modules.plot import plot
from sextant.modules.sections import circle, profile_i, rectangle, section
from sextant.modules.stresses import mohr, on_plane
from sextant.modules.stresses_format import latex_result, scene, shear_plane
from sextant.modules.units import Q_
from sextant.sheet import evaluate_sheet


def MPa(x):
    return Q_(x, "MPa")


def m(x):
    return Q_(x, "m")


def mm(x):
    return Q_(x, "mm")


def kN(x):
    return Q_(x, "kN")


def near(expected, rel=1e-9):
    return pytest.approx(expected, rel=rel, abs=1e-9)


def state(*stresses_, **limit):
    return mohr(*map(MPa, stresses_), **limit)


def numbers(s, *names):
    return [getattr(s, name).magnitude for name in names]


# --- Casos conocidos ---

def test_inclined_plane_of_the_class_notes():
    """Tema 4: 125 MPa de tracción y un plano a 25°."""
    p = state(125).plane(25)
    assert [p.sigma.magnitude, p.tau.magnitude] == near([102.67, 47.88], rel=1e-4)


def test_plane_says_tau_with_both_signs():
    """τ_φ sigue el convenio del tema 4, contrario al de τ_xy: se dicen los dos, en la pantalla y en LaTeX."""
    s = state(80, -20, 30)
    assert s.plane(0).tau.magnitude == near(-30)
    assert "τ_φ = −30 MPa (en el convenio de τ_xy, +30)" in format_result(s.plane(0))
    assert "τ_φ = 30 MPa (en el convenio de τ_xy, −30)" in format_result(s.plane(90))
    assert "convenio" not in format_result(state(80).plane(0))               # sin τ no hay signo que aclarar
    assert r"$\tau_{xy}$, }{+\num{30}}" in latex_result(s.plane(0))[0]
    # El segundo es la τ_xy de la pieza con el eje x girado: (σ_y − σ_x)/2·sen 2φ + τ_xy·cos 2φ
    turned = -50 * math.sin(math.radians(50)) + 30 * math.cos(math.radians(50))
    assert -s.plane(25).tau.magnitude == near(turned)


def test_general_state():
    s = state(80, -20, 30)
    assert numbers(s, "sigma1", "sigma2", "tau_plane", "tau_max", "sigma_vm", "sigma_tresca") == \
        near([88.3095, -28.3095, 58.3095, 58.3095, 105.3565, 116.6190], rel=1e-6)
    assert s.theta.magnitude == near(15.4819, rel=1e-5)
    assert not s.outside


def test_pure_shear():
    s = state(0, 0, 40)
    assert numbers(s, "sigma1", "sigma2", "theta", "tau_plane", "tau_max") == near([40, -40, 45, 40, 40])
    assert numbers(s, "sigma_vm", "sigma_tresca") == near([40 * math.sqrt(3), 80])
    assert state(0, 0, -40).theta.magnitude == near(-45)


def test_simple_tension_and_compression():
    s = state(125)
    assert numbers(s, "sigma1", "sigma2", "theta", "tau_max", "sigma_vm", "sigma_tresca") == near([125, 0, 0, 62.5, 125, 125])
    s = state(-125)
    assert numbers(s, "sigma1", "sigma2", "theta", "tau_max", "sigma_vm", "sigma_tresca") == near([0, -125, 90, 62.5, 125, 125])


@pytest.mark.parametrize("given", [(100, 60), (60, 100), (-100, -60)])
def test_out_of_plane_shear(given):
    """σ₁ y σ₂ del mismo signo: manda el mayor contra 0. Tresca es 100, y no 40."""
    s = state(*given)
    assert numbers(s, "tau_plane", "tau_max", "sigma_tresca") == near([20, 50, 100])
    assert s.outside and "fuera del plano" in format_result(s)


def test_circle_of_radius_zero():
    s = state(50, 50)
    assert numbers(s, "sigma1", "sigma2", "tau_plane", "tau_max", "sigma_vm", "sigma_tresca") == near([50, 50, 0, 25, 50, 50])
    assert all(s.plane(a).sigma.magnitude == near(50) and s.plane(a).tau.magnitude == 0 for a in (0, 17, 45, 90))
    text = format_result(s)
    assert "todas las direcciones son principales" in text and "nan" not in text
    # 0.1 + 0.2 no es 0.3 en el ordenador: el ruido no hace un círculo.
    assert state(0.1 + 0.2, 0.3).radius == 0


def test_no_stress_at_all():
    s = state(0, 0, 0, sigma_e=MPa(275))
    assert numbers(s, "sigma1", "sigma2", "sigma_vm", "sigma_tresca") == [0, 0, 0, 0]
    assert not hasattr(s, "eta_vm")
    assert "nan" not in format_result(s) and "inf" not in format_result(s)
    assert scene(s).lines


def test_safety_factors():
    s = state(80, -20, 30, sigma_e=MPa(275), gamma_M=1.05)
    assert [s.eta_vm, s.eta_tresca] == near([275 / 105.35653752852738, 275 / 116.61903789690601])
    assert s.sigma_adm.magnitude == near(275 / 1.05)
    assert "cumple" in format_result(s)
    assert "NO cumple" in format_result(state(300, 0, 0, sigma_e=MPa(275), gamma_M=1.05))


def test_result_in_the_given_unit():
    s = mohr(Q_(8, "kN/cm**2"), MPa(-20), MPa(30))
    assert str(s.sigma1.units) == str(Q_(1, "kN/cm**2").units)
    assert s.sigma1.to("MPa").magnitude == near(88.309518948)


# --- Al azar ---

def random_states(count=200):
    rng = random.Random(4)
    pick = lambda: rng.choice([0, rng.uniform(-300, 300), rng.uniform(-300, 300), rng.uniform(-300, 300)])
    return [(pick(), pick(), pick()) for _ in range(count)]


def test_random_states_against_the_eigenvalues():
    """Las principales, la τ máxima, Von Mises y Tresca, desde los autovalores del tensor de 3 × 3."""
    for x, y, t in random_states():
        s = state(x, y, t)
        values, vectors = np.linalg.eigh(np.array([[x, t], [t, y]]))
        assert numbers(s, "sigma2", "sigma1") == near(list(values), rel=1e-7)
        one, two, three = np.sort(np.linalg.eigvalsh(np.array([[x, t, 0], [t, y, 0], [0, 0, 0]])))[::-1]
        assert numbers(s, "tau_max", "sigma_tresca") == near([(one - three) / 2, one - three], rel=1e-7)
        assert s.sigma_vm.magnitude == near(math.sqrt(((one - two)**2 + (two - three)**2 + (three - one)**2) / 2), rel=1e-7)
        if s.radius > 1e-6:
            a, (vx, vy) = math.radians(s.theta.magnitude), vectors[:, 1]
            assert abs(math.cos(a) * vx + math.sin(a) * vy) == near(1)          # la misma dirección


def test_random_states_against_a_sweep_of_planes():
    """Un plano cada 0,1°, con el equilibrio de la cuña: ninguno pasa de σ₁, σ₂ ni τ máx, y alguno llega."""
    angles = np.radians(np.arange(0, 180, 0.1))
    normal = np.array([np.cos(angles), np.sin(angles)])
    right = np.array([np.sin(angles), -np.cos(angles)])            # a la derecha de la normal
    for x, y, t in random_states(60):
        s, tensor = state(x, y, t), np.array([[x, t], [t, y]])
        pull = tensor @ normal
        sigma, tau = (pull * normal).sum(axis=0), (pull * right).sum(axis=0)
        size = 1e-5 * max(s.radius, 1)                              # lo que se pierde por mirar cada 0,1°
        assert [sigma.max(), sigma.min(), tau.max()] == pytest.approx(numbers(s, "sigma1", "sigma2", "tau_plane"), abs=size)
        for n in (0, 251, 900, 1333):
            assert on_plane(s, n / 10) == near((sigma[n], tau[n]))
        if s.radius > 1:
            assert np.degrees(angles[sigma.argmax()]) == pytest.approx(s.theta.magnitude % 180, abs=0.051) or s.theta.magnitude % 180 > 179.9
            assert on_plane(s, shear_plane(s))[1] == near(s.radius)


def test_turning_on_the_circle_and_on_the_piece_goes_the_same_way():
    """El punto del plano φ es X girado 2φ en sentido antihorario, con τ hacia arriba."""
    for x, y, t in random_states(40):
        s = state(x, y, t)
        start = complex(x - s.center, -t)
        for angle in (10, 35, 80, -60):
            sigma, tau = on_plane(s, angle)
            turned = start * complex(math.cos(math.radians(2 * angle)), math.sin(math.radians(2 * angle)))
            assert [sigma - s.center, tau] == near([turned.real, turned.imag])


# --- En una viga ---

@pytest.fixture(scope="module")
def wood():
    return beam(m(4), support(m(0)), support(m(4)), load(kN(20), m(2)), section=section(rectangle(mm(100), mm(200))))


def test_principal_tension_goes_down_towards_the_middle(wood):
    """Viga apoyada con carga hacia abajo, junto al apoyo izquierdo y en el eje neutro: la tracción principal va a
    45° y baja hacia el centro; así se abren las grietas de cortante."""
    s = wood.mohr(m(0.5), mm(100))
    assert numbers(s, "sigma_x", "tau_xy") == near([0, -1.5 * 10e3 / 20e3])
    assert s.theta.magnitude == near(-45) and s.sigma1.magnitude == near(0.75)
    assert wood.mohr(m(3.5), mm(100)).theta.magnitude == near(45)      # al otro lado, también hacia el centro


def test_bending_sign(wood):
    """Con M positivo, tracción abajo y compresión arriba."""
    low, high = wood.mohr(m(1), mm(200)), wood.mohr(m(1), mm(0))
    sigma = 10e6 / (100 * 200**2 / 6)
    assert numbers(low, "sigma_x", "tau_xy", "theta") == near([sigma, 0, 0])
    assert numbers(high, "sigma_x", "tau_xy") == near([-sigma, 0])


def test_two_sides_where_the_shear_jumps(wood):
    both = wood.mohr(m(2), mm(50))
    assert both.left.tau_xy.magnitude == near(-both.right.tau_xy.magnitude) and both.left.tau_xy.magnitude < 0
    assert "2 estados" in format_result(both) and "izquierda" in format_result(both)
    with pytest.raises(ValueError, match="un solo estado"):
        plot(both)


@pytest.fixture(scope="module")
def girder():
    """Una doble T corta en voladizo: el punto peor está donde el alma toca el ala."""
    s = section(rectangle(mm(200), mm(15)), rectangle(mm(8), mm(370)), rectangle(mm(200), mm(15)))
    return beam(m(1), fixed(m(0)), load(kN(300), m(1)), section=s, sigma_e=MPa(355), gamma_M=1.05)


def test_two_sides_where_the_width_changes(girder):
    """Unión del ala y el alma: la misma σ_x, y τ inversamente proporcional al ancho."""
    both = girder.mohr(m(0), mm(15))
    I = girder.sec.Iz.to("mm**4").magnitude
    Q = 200 * 15 * 192.5
    assert both.names == ("above", "below")
    assert both.above.sigma_x.magnitude == near(both.below.sigma_x.magnitude) == near(300e6 * 185 / I)
    assert [both.above.tau_xy.magnitude, both.below.tau_xy.magnitude] == near([-300e3 * Q / (I * 200), -300e3 * Q / (I * 8)])
    cut = girder.sec.Q(mm(15))
    assert cut.jump and both.below.tau_xy.magnitude == near(-300e3 * cut.Q.to("mm**3").magnitude / (I * cut.b2.to("mm").magnitude))


def test_worst_point_is_not_the_extreme_fibre(girder):
    worst = girder.mohr()
    top = girder.mohr(m(0), mm(0))
    assert worst.point.y in (15, 385) and worst.point.side == ("below" if worst.point.y == 15 else "above")
    assert worst.sigma_vm > 1.05 * top.sigma_vm and girder.sigma_vm == worst.sigma_vm
    assert girder.eta_vm == near(355 / worst.sigma_vm.magnitude) and girder.eta_vm < girder.eta
    text = format_result(girder)
    assert "σ_VM máx" in text and "justo debajo" in text


SECTIONS = {
    "doble T": lambda: section(rectangle(mm(200), mm(15)), rectangle(mm(8), mm(370)), rectangle(mm(200), mm(15))),
    "perfil": lambda: section(profile_i(mm(300), mm(150), mm(7.1), mm(10.7), mm(15))),
    "te": lambda: section(rectangle(mm(150), mm(12)), rectangle(mm(10), mm(200))),
    "circulo": lambda: section(circle(mm(120))),
}


@pytest.mark.parametrize("name", SECTIONS)
@pytest.mark.parametrize("length", [0.4, 1.5, 6])
def test_worst_point_against_a_grid(name, length):
    """Una rejilla de 200 fibras y 60 cortes, con σ y τ calculadas aparte: ningún punto pasa del encontrado."""
    s = SECTIONS[name]()
    v = beam(m(length), fixed(m(0)), support(m(length)), distributed(Q_(30, "kN/m")), load(kN(80), m(0.6 * length), angle=20), section=s)
    found, h = v.sigma_vm.magnitude, s.axes.h
    A, I = s.A.to("mm**2").magnitude, s.Iz.to("mm**4").magnitude
    best = 0
    cuts = [(y, s.Q(Q_(y, s.unit))) for y in np.linspace(0, h, 200)]
    for x in np.linspace(0, length, 61):
        N, V, M = (np.atleast_1d(law(m(x)).magnitude).astype(float) for law in (v.N, v.V, v.M))
        for side in (0, -1):
            for y, cut in cuts:
                b = min(b for b in (cut.b1.to("mm").magnitude, cut.b2.to("mm").magnitude) if b > 0) if y not in (0, h) else 1
                sigma = N[side] * 1e3 / A + M[side] * 1e6 * (Q_(y - s.axes.y, s.unit).to("mm").magnitude) / I
                tau = V[side] * 1e3 * cut.Q.to("mm**3").magnitude / (I * b)
                best = max(best, math.sqrt(sigma**2 + 3 * tau**2))
    assert best <= found * (1 + 1e-9)
    assert best >= 0.97 * found


def test_known_errors(wood):
    for wrong, text in [(lambda: mohr(80), "unidad"), (lambda: state(80, gamma_M=1.05), "gamma_M"), (lambda: state(80, sigma_e=MPa(-1)), "mayor que 0"),
                        (lambda: wood.mohr(m(1)), "Faltan datos"), (lambda: wood.mohr(m(9), mm(1)), "fuera de la viga"),
                        (lambda: state(80).plane(Q_(3, "m")), "ángulo")]:
        with pytest.raises(ValueError, match=text):
            wrong()


# --- En la Hoja, dibujos y LaTeX ---

SHEET = """m = mohr(80 [MPa], -20 [MPa], 30 [MPa], sigma_e=275 [MPa], gamma_M=1.05)
s1 = m.sigma1
p = m.plano(25)
d = mohr(100 [MPa], 60 [MPa])
c = mohr(50 [MPa], 50 [MPa])
k = mohr(202 [MPa], 200 [MPa], 1 [MPa])
s = seccion(rectangulo(200 [mm], 15 [mm]), rectangulo(8 [mm], 370 [mm]), rectangulo(200 [mm], 15 [mm]))
v = viga(4 [m], apoyo(0 [m]), apoyo(4 [m]), carga(200 [kN], 1 [m]), seccion=s, sigma_e=275 [MPa])
q = v.mohr()
u = v.mohr(1 [m], 15 [mm])
g = u.izquierda.debajo.sigma_vm
plot(m)
"""


def test_sheet_in_two_languages():
    results, names = evaluate_sheet(SHEET, {})
    assert [r.error for r in results if r.error] == []
    assert names["p"].sigma.magnitude == near(85.12071377789631)
    assert names["g"].magnitude == near(names["u"].left.below.sigma_vm.magnitude)
    english = SHEET
    for spanish, word in {"plano": "plane", "seccion=": "section=", "seccion(": "section(", "rectangulo": "rectangle", "viga": "beam", "apoyo": "support",
                          "carga": "load", "izquierda": "left", "debajo": "below"}.items():
        english = english.replace(spanish, word)
    results, other = evaluate_sheet(english, {})
    assert [r.error for r in results if r.error] == [] and other["g"].magnitude == near(names["g"].magnitude)


def test_the_name_is_free_for_a_variable():
    results, names = evaluate_sheet("mohr = mohr(80 [MPa])\nx = mohr.sigma1", {})
    assert [r.error for r in results if r.error] == [] and names["x"].magnitude == near(80)


@pytest.mark.parametrize("given", [(80, -20, 30), (-30, 70, -45), (0, 0, 40), (100, 60, 0), (-100, -60, -15), (50, 50, 0), (202, 200, 1), (125, 0, 0), (0, 0, 0)])
def test_drawing_is_true_to_the_state(given, tmp_path):
    """X e Y en los extremos del diámetro, el cuadradito con las flechas hacia donde van, y todo dentro del dibujo."""
    s = state(*given)
    drawn = scene(s)
    left, right, low, high = drawn.box
    points = [p for line, _ in drawn.lines for p in line] + [p for arrow in drawn.arrows for p in arrow[:2]] + [(t.x, t.y) for t in drawn.texts]
    assert all(left <= x <= right and low <= y <= high for x, y in points)
    if s.radius:
        (one, two), = [line for line, role in drawn.lines if role == "accent"]
        way = complex(two[0] - one[0], two[1] - one[1])
        assert way / abs(way) == near(complex(given[1] - given[0], 2 * given[2]) / (2 * s.radius))
    x, y, t = given
    count = 4 * bool(t) + 2 * bool(x) + 2 * bool(y) + 2 * bool(s.sigma1.magnitude) + 2 * bool(s.sigma2.magnitude)
    assert len(drawn.arrows) == count
    assert sum(role == "pull" for *_, role in drawn.arrows) == 2 * sum(v > 0 for v in (x, y, s.sigma1.magnitude, s.sigma2.magnitude))
    if t:                      # τ_xy positiva sube por la cara derecha
        tail, tip, _ = max((a for a in drawn.arrows if a[2] == "shear"), key=lambda a: a[0][0] + a[1][0])
        assert (tip[1] - tail[1]) * t > 0
    assert (tmp_path / "m.svg").exists() or plot(s, file=str(tmp_path / "m.svg")).file
    assert len(format_result(plot(s)).split("\n")) < 45


def test_turned_square_shows_the_principal_stresses():
    drawn = scene(state(80, -20, 30))
    tail, tip, role = [a for a in drawn.arrows if a[2] == "pull"][-2]
    assert math.degrees(math.atan2(tip[1] - tail[1], tip[0] - tail[0])) == near(15.4819, rel=1e-5)
    assert {"88.31", "28.31"} <= {t.plain for t in drawn.texts}


def test_circle_is_round_in_the_terminal():
    """El mismo dibujo en una ventana ancha y en una alta: igual de redondo."""
    import plotext as plt

    from sextant.modules.plot_format import _draw_scene

    drawn = scene(state(80, -20, 30))
    for cols, rows in ((160, 40), (80, 60)):
        plt.clear_figure()
        limits = {}
        proxy = type("P", (), {"__getattr__": lambda self, name: (lambda *a, **k: limits.setdefault(name, a))})()
        _draw_scene(proxy, drawn, None, None, "default", (cols, rows))
        (x1, x2), (y1, y2) = limits["xlim"], limits["ylim"]
        assert 2 * (x2 - x1) / (cols - 2) == near((y2 - y1) / (rows - 2))
        assert x1 <= drawn.box[0] + 1e-9 and y2 >= drawn.box[3] - 1e-9


def test_no_arrow_loses_its_head_in_the_terminal():
    """Las puntas se dibujan al final: las de τ no tapan las de σ."""
    from sextant.modules.plot_format import _draw_scene

    drawn, calls = scene(state(80, -20, 30)), []
    proxy = type("P", (), {"__getattr__": lambda self, name: lambda *a, **k: calls.append((name, k.get("marker")))})()
    _draw_scene(proxy, drawn, None, None, "default", (150, 40))
    heads = [n for n, (name, marker) in enumerate(calls) if name == "scatter" and marker in "→↗↑↖←↙↓↘"]
    assert len(heads) == len(drawn.arrows) and min(heads) > max(n for n, (_, marker) in enumerate(calls) if marker == "braille")


@pytest.mark.latex
@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
def test_stresses_compile(tmp_path):
    write_export(prepare_export(SHEET, tmp_path / "m.tex", document=True))
    done = subprocess.run(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", "m.tex"], cwd=tmp_path,
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert done.returncode == 0, done.stdout[-3000:]
    assert "Overfull \\hbox" not in done.stdout, [line for line in done.stdout.split("\n") if "Overfull" in line]


def test_one_place_for_the_sign(monkeypatch, wood):
    monkeypatch.setattr(stresses, "SHEAR_SIGN", 1)
    assert wood.mohr(m(0.5), mm(100)).theta.magnitude == near(45)
