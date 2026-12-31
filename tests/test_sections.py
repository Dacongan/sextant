"""Secciones: los problemas resueltos de clase, las fórmulas conocidas y una integración numérica hecha aparte."""

import math
import random

import numpy as np
import pytest

from sextant import config
from sextant.format import format_result, short_result
from sextant.latex import module_latex, prepare_export, solve_if_needed
from sextant.modules import sections as m
from sextant.modules.units import Q_
from sextant.report import check_folder, export_folder
from sextant.sheet import evaluate_sheet
from test_latex import compile_tex, needs_latex


def cm(value):
    return Q_(value, "cm")


def mm(value):
    return Q_(value, "mm")


def line(text: str):
    """El resultado de la última línea de una hoja."""
    result = evaluate_sheet(text)[0][-1]
    assert result.error is None, result.error
    return result.value


def error(text: str) -> str:
    return evaluate_sheet(text)[0][-1].error


def check(s, digits=4, **expected):
    """Compara lo que da una sección con lo del problema, en su unidad."""
    for name, value in expected.items():
        assert getattr(s, name).magnitude == pytest.approx(value, rel=10**-digits), name


# --- Los problemas de clase (tema 2), resueltos a mano ---

TEE = (m.rectangle(cm(12), cm(1)), m.rectangle(cm(0.5), cm(19)))


def test_tee_of_problem_3():
    s = m.section(*TEE)
    check(s, A=21.5, yc=4.919, Iz=817.02, Iy=144.20)
    assert s.Izy.magnitude == 0 and str(s.A.units) == "centimeter ** 2"
    # La comprobación del problema: respecto al borde de arriba, 1337.17 cm⁴.
    assert (s.Iz + s.A * s.yc**2).magnitude == pytest.approx(1337.17, abs=0.01)
    assert s.W1.magnitude == pytest.approx(817.02 / 4.9186, rel=1e-4)
    assert s.W2.magnitude == pytest.approx(817.02 / (20 - 4.9186), rel=1e-4)


def test_angle_of_example_1():
    """La L de 30 × 20 × 4 cm: el signo de I_zy y el ángulo, con z a la derecha e y hacia arriba."""
    s = line("s = seccion(poligono([0 0; 4 0; 4 26; 20 26; 20 30; 0 30] [cm]))")
    check(s, A=184, yc=30 - 10.478, Iz=16139.25, Iy=5699.25, Izy=-5426.09, I1=18448.58, I2=3389.92)
    assert s.theta.magnitude == pytest.approx(23.05, abs=0.01)


def test_zed_of_example_3():
    s = m.section(m.rectangle(mm(15), mm(200)), m.rectangle(mm(75), mm(15), x=mm(-45), y=mm(7.5)),
                  m.rectangle(mm(75), mm(15), x=mm(45), y=mm(192.5)))
    check(s, digits=3, A=5250, yc=100, Iz=29.29e6, Iy=5.667e6, Izy=-9.366e6, I1=32.56e6, I2=2.405e6)
    assert s.theta.magnitude == pytest.approx(19.2, abs=0.01)


@pytest.mark.parametrize("pieces, expected", [
    # problema 5: alas de 6 × 1 cm, altura total 12 cm y alma de 0.5 cm
    ((m.rectangle(cm(6), cm(1)), m.rectangle(cm(0.5), cm(10)), m.rectangle(cm(6), cm(1))),
     {"A": 17, "yc": 6, "Iz": 405.67, "Iy": 36.10}),
    # problema 10: doble T asimétrica, 200 × 20 arriba, alma de 10 × 240 y 80 × 40 mm abajo
    ((m.rectangle(cm(20), cm(2)), m.rectangle(cm(1), cm(24)), m.rectangle(cm(8), cm(4))),
     {"A": 96, "yc": 13.25, "Iz": 14186, "Iy": 1506}),
    # tema 8, problema 9: alas de 300 × 20 y alma de 560 × 10 mm
    ((m.rectangle(mm(300), mm(20)), m.rectangle(mm(10), mm(560)), m.rectangle(mm(300), mm(20))),
     {"A": 17600, "yc": 300, "Iz": 1.156e9, "W1": 3.853e6, "W2": 3.853e6}),
])
def test_built_up_beams(pieces, expected):
    check(m.section(*pieces), digits=3.5, **expected)


def test_channel_on_its_side_of_problem_4():
    """La U de 30 × 10 cm, alas de 2 y alma de 5 cm, con el alma en vertical a la derecha."""
    s = m.section(m.rectangle(cm(25), cm(2), x=cm(-2.5), y=cm(1)), m.rectangle(cm(5), cm(10), x=cm(12.5), y=cm(5)),
                  m.rectangle(cm(25), cm(2), x=cm(-2.5), y=cm(9)))
    check(s, A=150, yc=5, Iz=2050, Iy=12812.5)       # allí, los ejes z e y están cambiados
    assert 15 - s.xc.magnitude == pytest.approx(12.5)


def test_first_moment_of_the_plate_girder():
    """Tema 8, problema 9: Q del ala y Q máximo, y las tensiones con ellos."""
    s = m.section(m.rectangle(mm(300), mm(20)), m.rectangle(mm(10), mm(560)), m.rectangle(mm(300), mm(20)))
    flange, middle = s.Q(mm(20)), s.Q()
    assert flange.Q.magnitude == pytest.approx(1.740e6) and middle.Q.magnitude == pytest.approx(2.132e6)
    assert (flange.b1.magnitude, flange.b2.magnitude) == pytest.approx((300, 10))
    assert flange.b.magnitude.tolist() == pytest.approx([300, 10])        # los dos, el de encima y el de debajo
    assert middle.b.magnitude == pytest.approx(10) and not middle.jump and middle.neutral
    shear = Q_(107910, "N")
    assert (shear * middle.Q / (s.Iz * middle.b)).to("MPa").magnitude == pytest.approx(19.9, abs=0.05)
    assert (shear * flange.Q / s.Iz).to("N/mm").magnitude == pytest.approx(162, abs=0.5)
    assert (Q_(431640, "N*m") / s.W1).to("MPa").magnitude == pytest.approx(112.0, abs=0.1)


def test_channel_over_a_beam_hugs_its_flange():
    """Ejemplo 2.2: el UPN 180 se apoya por el alma en el IPN 300, y no por la punta de las alas.

    Con las medidas del prontuario y las alas paralelas sale un poco más que con sus tablas (13752.8 y 1801 cm⁴).
    """
    s = m.section(m.profile_u(mm(180), mm(70), mm(8), mm(11), mm(11), rotation=180),
                  m.profile_i(mm(300), mm(125), mm(10.8), mm(16.2), mm(10.8)))
    assert s.h.magnitude == pytest.approx(308) and s.parts[1].y == pytest.approx(158)
    assert 1.01 < s.Iz.to("cm^4").magnitude / 13752.8 < 1.03
    assert 1.05 < s.Iy.to("cm^4").magnitude / 1801 < 1.08


# --- Fórmulas conocidas ---

def test_circle_tube_and_triangle():
    check(m.section(m.circle(cm(10))), 9, A=math.pi * 25, yc=5, Iz=math.pi * 1e4 / 64, Iy=math.pi * 1e4 / 64)
    check(m.section(m.tube(cm(10), mm(5))), 9, A=math.pi * (100 - 81) / 4, Iz=math.pi * (1e4 - 9**4) / 64)
    check(m.section(m.triangle(cm(6), cm(9))), 9, A=27, yc=6, Iz=6 * 9**3 / 36, Iy=9 * 6**3 / 48)
    assert m.section(m.circle(cm(10))).theta.magnitude == 0           # todos los ejes son principales


def test_rectangle_first_moment_is_the_class_formula():
    """Q = b/2·(h²/4 − y²), con y desde el eje neutro, y b·h²/8 como mucho"""
    s = m.section(m.rectangle(cm(4), cm(10)))
    for height in (0, 1.3, 5, 8.2, 10):
        assert s.Q(cm(height)).Q.magnitude == pytest.approx(4 / 2 * (25 - (height - 5)**2), abs=1e-9)
    assert s.Q().Q.magnitude == pytest.approx(4 * 100 / 8)
    assert s.Q(mm(50)).Q.magnitude == pytest.approx(50)               # la altura, en la unidad que sea
    assert s.Q(0).Q.magnitude == 0 and s.Q(cm(10)).b.magnitude == pytest.approx(4)


def test_rolled_beam_with_its_fillets():
    """IPE 300, 300 × 150 × 7.1 × 10.7 y r = 15: con los radios sale lo que publican los fabricantes."""
    s = m.section(m.profile_i(mm(300), mm(150), mm(7.1), mm(10.7), mm(15)))
    assert s.A.to("cm^2").magnitude == pytest.approx(53.8, abs=0.05)
    assert s.Iz.to("cm^4").magnitude == pytest.approx(8356, abs=1)
    assert s.W1.to("cm^3").magnitude == pytest.approx(557.1, abs=0.1)
    under = s.Q(mm(10.7))                                             # justo debajo del ala, el alma y sus radios
    assert (under.b1.magnitude, under.b2.magnitude) == pytest.approx((150, 7.1 + 2 * 15))
    bare = m.section(m.profile_i(mm(300), mm(150), mm(7.1), mm(10.7)))
    assert (s.A - bare.A).magnitude == pytest.approx((4 - math.pi) * 15**2)


def test_same_section_in_more_pieces_or_turned():
    whole = m.section(m.profile_i(mm(300), mm(150), mm(7.1), mm(10.7)))
    split = m.section(m.rectangle(mm(150), mm(10.7)), m.rectangle(mm(7.1), mm(100)), m.rectangle(mm(7.1), mm(178.6)),
                      m.rectangle(mm(150), mm(10.7)))
    turned = m.section(m.profile_i(mm(300), mm(150), mm(7.1), mm(10.7), rotation=90))
    check(split, 9, **{name: getattr(whole, name).magnitude for name in ("A", "yc", "Iz", "Iy", "W1", "W2")})
    check(turned, 9, A=whole.A.magnitude, Iz=whole.Iy.magnitude, Iy=whole.Iz.magnitude)
    assert split.Q().Q.magnitude == pytest.approx(whole.Q().Q.magnitude)


def test_hole_takes_away():
    s = m.section(m.rectangle(cm(20), cm(30)), m.rectangle(cm(16), cm(26), y=cm(15), hole=True))
    check(s, 9, A=184, yc=15, Iz=(20 * 30**3 - 16 * 26**3) / 12, Iy=(30 * 20**3 - 26 * 16**3) / 12)
    assert s.Q().b.magnitude == pytest.approx(4)                     # las dos almas
    assert [p.hole for p in s.parts] == [False, True] and s.parts[1].A == pytest.approx(-416)
    filled = m.section(m.rectangle(cm(20), cm(30)), m.rectangle(cm(16), cm(26), y=cm(15), hole=True), m.circle(cm(5), y=cm(15)))
    assert filled.A.magnitude == pytest.approx(184 + math.pi * 25 / 4)       # dentro del hueco sí cabe algo


# --- Secciones al azar, frente a una suma de cuadraditos que no usa nada del módulo ---

def _in_rectangle(b, h):
    return lambda x, y: (abs(x) <= b / 2) & (abs(y) <= h / 2)


def _in_circle(d):
    return lambda x, y: x**2 + y**2 <= d**2 / 4


def _in_tube(d, t):
    return lambda x, y: (x**2 + y**2 <= d**2 / 4) & (x**2 + y**2 >= (d / 2 - t)**2)


def _in_triangle(b, h):
    return lambda x, y: (y <= h / 3) & (abs(x) <= b / 2 * (y + 2 * h / 3) / h) & (y >= -2 * h / 3)


def _in_i(h, b, tw, tf, r):
    def inside(x, y):
        x, y = abs(x), abs(y)
        web, flange = (x <= tw / 2) & (y <= h / 2), (x <= b / 2) & (y <= h / 2) & (y >= h / 2 - tf)
        corner = (x <= tw / 2 + r) & (y >= h / 2 - tf - r) & (y <= h / 2 - tf)
        return web | flange | corner & ((x - tw / 2 - r)**2 + (y - h / 2 + tf + r)**2 >= r**2)
    return inside


def _in_u(h, b, tw, tf, r):
    """La U como la letra, desde el centro del canto del alma."""
    def inside(x, y):
        x = abs(x)
        web, flange = (x <= h / 2) & (y <= 0) & (y >= -tw), (x <= h / 2) & (x >= h / 2 - tf) & (y <= 0) & (y >= -b)
        corner = (x <= h / 2 - tf) & (x >= h / 2 - tf - r) & (y <= -tw) & (y >= -tw - r)
        return web | flange | corner & ((x - h / 2 + tf + r)**2 + (y + tw + r)**2 >= r**2)
    return inside


def _grid(inside, box, n=1200):
    """Un punto al azar de cada cuadradito, si cae dentro, y el área de los cuadraditos.

    Al azar, y no en el centro: así un borde recto no deja fuera de golpe toda una fila.
    """
    (x0, x1), (y0, y1) = box
    row, column = np.mgrid[:n, :n] + np.random.default_rng(n).random((2, n, n))
    x, y = x0 + (x1 - x0) * column / n, y0 + (y1 - y0) * row / n
    mask = inside(x, y)
    return x[mask], y[mask], (x1 - x0) * (y1 - y0) / n**2


def _random_piece(rnd):
    """(la pieza del módulo, la función que dice si un punto está dentro, su tamaño)."""
    kind = rnd.choice(["rectangle", "circle", "tube", "triangle", "i", "u"])
    turn = rnd.choice([0, 90, 180, 270, rnd.uniform(-180, 180)])
    a, b = rnd.uniform(4, 12), rnd.uniform(4, 12)
    if kind == "circle":
        return (lambda **place: m.circle(cm(a), **place)), _in_circle(a), a
    if kind == "tube":
        return (lambda **place: m.tube(cm(a), cm(a / 6), **place)), _in_tube(a, a / 6), a
    if kind in ("rectangle", "triangle"):
        inside = _in_rectangle(a, b) if kind == "rectangle" else _in_triangle(a, b)
        return (lambda **place: getattr(m, kind)(cm(a), cm(b), rotation=turn, **place)), _turned(inside, turn), math.hypot(a, b) * 1.4
    sizes = (a, b, b / 6, a / 7, a / 12)
    make, inside = (m.profile_i, _in_i(*sizes)) if kind == "i" else (m.profile_u, _in_u(*sizes))
    if kind == "u":              # su centroide, también con los cuadraditos
        _, y, _ = _grid(inside, ((-a / 2, a / 2), (-b, 0)))
        inside = _shifted(inside, 0, -y.mean())
    return (lambda **place: make(*map(cm, sizes), rotation=turn, **place)), _turned(inside, turn), math.hypot(a, b) * 1.6


def _turned(inside, degrees):
    """Girada en sentido antihorario tal como se ve, con la y hacia abajo."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return lambda x, y: inside(x * c - y * s, x * s + y * c)


def _shifted(inside, dx, dy):
    return lambda x, y: inside(x - dx, y - dy)


@pytest.mark.parametrize("seed", range(24))
def test_random_sections_against_a_numerical_integration(seed):
    rnd = random.Random(seed)
    pieces, dots, floor = [], [], 0.0        # dots: los cuadraditos de cada pieza, (x, y, área)
    for _ in range(rnd.randint(1, 4)):
        make, inside, size = _random_piece(rnd)
        x, y = rnd.uniform(-6, 6), floor + size / 2
        floor += size                       # separadas: así seguro que no se pisan
        pieces.append(make(x=cm(x), y=cm(y)))
        dots.append(_grid(_shifted(inside, x, y), ((x - size / 2, x + size / 2), (y - size / 2, y + size / 2))))
    if rnd.random() < 0.6:                  # una placa con un agujero redondo descentrado
        width, high, d = rnd.uniform(8, 14), rnd.uniform(6, 10), rnd.uniform(1, 4)
        at = (rnd.uniform(-1, 1), floor + high / 2 + rnd.uniform(-0.9, 0.9))
        pieces += [m.rectangle(cm(width), cm(high), y=cm(floor + high / 2)), m.circle(cm(d), x=cm(at[0]), y=cm(at[1]), hole=True)]
        plate, hole = _shifted(_in_rectangle(width, high), 0, floor + high / 2), _shifted(_in_circle(d), *at)
        dots.append(_grid(lambda x, y: plate(x, y) & ~hole(x, y), ((-width / 2, width / 2), (floor, floor + high))))
    s = m.section(*pieces)

    x, y = (np.concatenate([dot[k] for dot in dots]) for k in (0, 1))
    dot = np.concatenate([np.full(len(d[0]), d[2]) for d in dots])
    top = pieces[0].y.magnitude - s.parts[0].y          # donde queda el borde de arriba, con las y que se han dado
    A = dot.sum()
    xc, yc = (x * dot).sum() / A, (y * dot).sum() / A
    dx, dy = x - xc, y - yc
    Iz, Iy, Izy = (float((f * dot).sum()) for f in (dy**2, dx**2, -dx * dy))
    size = Iz + Iy
    assert s.A.magnitude == pytest.approx(A, rel=2e-3)
    assert s.xc.magnitude == pytest.approx(xc, abs=0.01) and s.yc.magnitude + top == pytest.approx(yc, abs=0.01)
    for name, value in (("Iz", Iz), ("Iy", Iy), ("Izy", Izy)):
        assert getattr(s, name).magnitude == pytest.approx(value, abs=2e-3 * size), name
    principal = np.linalg.eigvalsh([[Iz, -Izy], [-Izy, Iy]])
    assert sorted((s.I1.magnitude, s.I2.magnitude)) == pytest.approx(principal, abs=2e-3 * size)
    # En el eje del ángulo θ, la inercia es la mayor.
    angle = s.theta.to("rad").magnitude
    assert float(((dy * math.cos(angle) + dx * math.sin(angle))**2 * dot).sum()) == pytest.approx(principal[1], abs=2e-3 * size)
    for part in (0.2, 0.45, 0.7):           # Q de la parte de encima, y el ancho
        height = part * s.h.magnitude
        cut = s.Q(cm(height))
        above = y < height + top
        assert cut.Q.magnitude == pytest.approx(float((-dy * dot)[above].sum()), abs=2e-3 * A * s.h.magnitude)
        assert cut.A.magnitude == pytest.approx(dot[above].sum(), abs=2e-3 * A)


# --- Apilar, errores y casos raros ---

def test_pieces_go_up_until_they_touch():
    side_by_side = m.section(m.rectangle(cm(2), cm(10), x=cm(-5)), m.rectangle(cm(2), cm(6), x=cm(5)), m.rectangle(cm(12), cm(1)))
    assert [p.y for p in side_by_side.parts] == pytest.approx([5, 3, 10.5])        # la segunda, al borde de arriba
    round_in_vee = m.section(m.polygon(Q_([[-5, 0], [5, 0], [5, 5], [0, 0.001], [-5, 5]], "cm")), m.circle(cm(2)))
    assert round_in_vee.parts[1].y == pytest.approx(0.001 + math.sqrt(2), abs=1e-3)       # toca los dos lados inclinados
    over = m.section(m.rectangle(cm(4), cm(4)), m.rectangle(cm(8), cm(1), y=cm(-0.5)))
    assert over.moved and over.yc.magnitude == pytest.approx((8 * 0.5 + 16 * 3) / 24)
    assert "desde el borde de arriba de la sección" in format_result(over)


def test_units_can_be_mixed():
    s = m.section(m.rectangle(cm(12), mm(10)), m.rectangle(mm(5), Q_(0.19, "m")))
    check(s, 9, Iz=m.section(*TEE).Iz.magnitude)
    assert s.parts[1].name == "rectángulo 5 × 190 mm"


@pytest.mark.parametrize("text, expected", [
    ("rectangulo(12, 1)", "b no puede ser «12»: lleva una unidad como [cm]. Se escribe así: rectangulo(12 [cm], 1 [cm])"),
    ("rectangulo(12 [cm])", "A la función le faltan datos: h. Se escribe así: rectangulo(12 [cm], 1 [cm])"),
    ("rectangulo(12 [cm], -1 [cm])", "h tiene que ser mayor que 0"),
    ("tubo(10 [cm], 5 [cm])", "El espesor del tubo tiene que ser menor que su radio"),
    ("seccion(3 [cm])", "El dato 1 no es una pieza"),
    ("seccion()", "Pon al menos una pieza"),
    ("seccion(rectangulo(2 [cm], 2 [cm]), rectangulo(1 [cm], 1 [cm], y=1 [cm]))", "Las piezas 1 y 2 se pisan"),
    ("seccion(rectangulo(2 [cm], 2 [cm]), circulo(1 [cm], y=1.8 [cm], hueco=True))", "El hueco 2 se sale del material"),
    ("seccion(rectangulo(2 [cm], 2 [cm]), circulo(1 [cm], hueco=True))", "Di a qué altura está el centro del hueco"),
    ("seccion(circulo(1 [cm], y=1 [cm], hueco=True))", "Una sección no puede ser solo huecos"),
    ("seccion(circulo(1 [cm])).Q(2 [cm])", "va de 0 a 1 cm"),
    ("poligono([0 0; 1 1; 2 2] [cm])", "no encierra ningún área"),
    ("poligono([0 0; 4 3; 4 0; 0 5] [cm])", "se cruza a sí mismo"),
    ("poligono([0 0; 1 1; 2 0])", "Las esquinas van en una matriz con dos columnas"),
    ("perfil_I(7.1 [mm], 10.7 [mm], 300 [mm], 150 [mm])", "Las medidas del perfil no casan"),
    ("rectangulo(2 [cm], 1 [cm], giro=1 [cm])", "El giro no puede ser"),
])
def test_errors_say_what_to_write(text, expected):
    assert expected in error(text)


# --- El CSV de perfiles del usuario ---

ROW = "IPE 300,I,300,150,7.1,10.7,15\n"


def catalog(text: str, name="perfiles.csv"):
    config.CONFIG.parent.mkdir(parents=True, exist_ok=True)
    (config.CONFIG.parent / name).write_text(text, encoding="utf-8")


def test_your_own_catalog():
    assert "No tienes un CSV de perfiles" in error("perfil('IPE 300')")
    catalog("nombre,tipo,h,b,tw,tf,r\n" + ROW + "UPN 180,U,180,70,8,11,11\n")
    drawn = m.section(m.profile_i(mm(300), mm(150), mm(7.1), mm(10.7), mm(15)))
    found = line("seccion(perfil('ipe300'))")
    check(found, 9, Iz=drawn.Iz.magnitude, A=drawn.A.magnitude)
    assert found.parts[0].name == "IPE 300"
    assert line("seccion(perfil('UPN 180', giro=180), perfil('IPE 300'))").h.magnitude < 370
    assert "Tiene 2 perfiles: IPE 300, UPN 180" in error("perfil('HEB 100')")


def test_tapered_flanges_are_announced():
    """Los IPN y los UPN tienen las alas inclinadas: se avisa en la línea y en LaTeX, y también si no se sabe."""
    def warning(text: str) -> str:
        return evaluate_sheet(text)[0][-1].warning or ""

    tapered, unknown = "tiene las alas inclinadas y aquí se calcula", "No se sabe si"
    for name in ("IPN 300", "upn180"):                 # sin CSV no hay perfil, pero el aviso ya sale
        assert "No tienes un CSV" in error(f"perfil('{name}')") and tapered in error(f"perfil('{name}')")
    assert "inclinadas" not in error("perfil('IPE 300')")
    catalog("nombre,tipo,h,b,tw,tf,r\n" + ROW + "UPN 180,U,180,70,8,11,11\nMi viga,I,300,150,7,10,15\nArmada,I,300,150,7,10,0\n")
    both = "seccion(perfil('UPN 180', giro=180), perfil('IPE 300'))"
    for text in (both, f"{both}.Iy", f"I = {both}.Iy", "perfil('UPN 180')"):      # también si solo se usa un número
        assert "UPN 180 " + tapered in warning(text) and "entre un 15 y un 18 %" in warning(text), text
        assert "IPE" not in warning(text)
    assert unknown in warning("seccion(perfil('Mi viga'))")
    assert unknown in warning("perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])")
    for text in ("seccion(perfil('Armada'))", "seccion(perfil('IPE 300'))", "perfil_I(300 [mm], 150 [mm], 7 [mm], 10 [mm])"):
        assert not warning(text), text
    assert "alas inclinadas" in prepare_export(both, "viga.tex").tex


def test_catalog_from_a_spreadsheet_in_spanish():
    """Con «;» y coma decimal, como lo guarda Excel en español, y con las unidades en la cabecera."""
    catalog("Nombre;Tipo;h [mm];b [mm];tw [mm];tf [mm];r [mm]\nIPE 300;I;300;150;7,1;10,7;15\nLiso;I;100;50;5;5;\n", "profiles.csv")
    assert line("seccion(perfil('IPE 300'))").A.magnitude == pytest.approx(5381.2, abs=0.1)
    assert line("seccion(perfil('Liso'))").A.magnitude == pytest.approx(2 * 250 + 90 * 5)
    # Y con las letras de Windows, que no son UTF-8.
    (config.CONFIG.parent / "profiles.csv").write_bytes("nombre;tipo;h;b;tw;tf;r\nViga pequeña;I;100;50;5;5;0\n".encode("cp1252"))
    assert line("seccion(perfil('Viga pequeña'))").h.magnitude == pytest.approx(100)


def test_report_notices_a_change_in_your_catalog(tmp_path):
    """`sextant informe --check`: si cambia el CSV de perfiles, la hoja que los usa hay que exportarla otra vez."""
    catalog("nombre,tipo,h,b,tw,tf,r\n" + ROW)
    (tmp_path / "viga.sx").write_text("s = seccion(perfil('IPE 300'))\nA = s.A\n", encoding="utf-8")
    (tmp_path / "otra.sx").write_text("A = 2 [cm]\n", encoding="utf-8")
    export_folder(tmp_path)
    assert not check_folder(tmp_path)
    catalog("nombre,tipo,h,b,tw,tf,r\n" + ROW.replace("7.1", "7.2"))
    assert [name for name, _ in check_folder(tmp_path)] == ["viga.sx"]


def test_wrong_catalog():
    catalog("nombre,h,b\nIPE 300,300,150\n")
    assert "La primera línea tiene que ser: nombre,tipo,h,b,tw,tf,r" in error("perfil('IPE 300')")
    catalog("nombre,tipo,h,b,tw,tf,r\nRaro,Z,300,150,7.1,10.7,15\n")
    assert "La fila de Raro" in error("perfil('Raro')")


# --- En la Hoja ---

def test_what_the_sheet_shows():
    s = m.section(*TEE)
    text = format_result(s)
    assert short_result(s) == "sección de 2 piezas · A = 21.5 cm² · I_z = 817.02 cm⁴ …"
    assert "y_c  4.9186 cm desde arriba" in text and "I_z  817.02 cm⁴" in text
    assert "y_c = ΣA·y / ΣA = 105.75 / 21.5 = 4.9186 cm" in text
    assert "I_z = Σ(I propio + A·d_y²) = 286.79 + 530.23 = 817.02 cm⁴" in text
    drawing = [row for row in text.split("\n") if any("\u2800" < char <= "\u28ff" for char in row)]
    assert len(drawing) == 11 and sum("●" in row for row in text.split("\n")) == 1
    cut = format_result(s.Q(cm(1)))
    assert cut.startswith("Q = 53.023 cm³ · b = 12 cm justo encima y 0.5 cm justo debajo\na 1 cm de arriba")
    assert "I_zy" not in text and "flexión esviada" in format_result(line("seccion(poligono([0 0; 4 0; 4 26; 20 26; 20 30; 0 30] [cm]))"))


def test_big_numbers_go_with_a_power_of_ten():
    text = format_result(m.section(m.rectangle(mm(300), mm(20)), m.rectangle(mm(10), mm(560)), m.rectangle(mm(300), mm(20))))
    assert "I_z  1.1559·10⁹ mm⁴" in text and "I propio [10⁹ mm⁴]" in text and "e+" not in text


def test_names_are_still_free_for_variables():
    """Una hoja guardada con una variable que se llama como una de estas funciones sigue igual."""
    assert line("seccion = 3 [m^2]\ntubo = 2\nperfil = tubo*seccion").magnitude == 6
    assert line("section = section(circle(10 [cm]))\nsection.A").magnitude == pytest.approx(78.54, abs=0.01)


def test_uncertainty_goes_through():
    results = evaluate_sheet("b = 12 ± 0.1 [cm]\ns = seccion(rectangulo(b, 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))\nW = s.W2")[0]
    wider = m.section(m.rectangle(cm(12.1), cm(1)), TEE[1]).W2 - m.section(*TEE).W2
    assert results[-1].uncertainty.u == pytest.approx(wider.magnitude, rel=0.02)


def test_solving_for_a_size():
    """Ctrl+R: qué canto necesita un rectángulo de 10 cm de ancho para W = 1000 cm³ (b·h²/6)"""
    _, report = solve_if_needed("h ~ 20 [cm]\ns = seccion(rectangulo(10 [cm], h))\ns.W1 = 1000 [cm^3]", solve=True)
    assert report.values["h"].to("cm").magnitude == pytest.approx(math.sqrt(600), rel=1e-6)


# --- LaTeX ---

SHEET = """s = seccion(rectangulo(12 [cm], 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))
q = s.Q(1 [cm])
c = seccion(perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm], giro=180), perfil_I(300 [mm], 125 [mm], 10.8 [mm], 16.2 [mm], 10.8 [mm]))
z = seccion(rectangulo(15 [mm], 200 [mm]), rectangulo(75 [mm], 15 [mm], x=45 [mm], y=7.5 [mm]), rectangulo(75 [mm], 15 [mm], x=-45 [mm], y=192.5 [mm]))
t = tubo(10 [cm], 5 [mm])
seccion(t)
seccion(rectangulo(20 [cm], 30 [cm]), circulo(8 [cm], y=15 [cm], hueco=True))"""


def test_latex_has_the_drawing_and_the_table():
    title, blocks = module_latex(m.section(*TEE))
    text = "\n".join(blocks)
    assert title == "\\text{sección de 2 piezas}"
    assert "\\begin{tikzpicture}" in text and "\\toprule" in text
    assert "\\frac{\\num{105.75}}{\\num{21.5}}" in text and "\\num{286.79} + \\num{530.23}" in text


@pytest.mark.parametrize("document", [True, False])
def test_tikz_only_when_it_is_needed(tmp_path, document):
    with_it = prepare_export(SHEET, tmp_path / "a.tex", document).tex
    without = prepare_export("a = 2 [cm]", tmp_path / "b.tex", document).tex
    assert "siunitx, tikz}" in with_it and "tikz" not in without


@needs_latex
def test_the_sheet_compiles(tmp_path):
    path = tmp_path / "s.tex"
    path.write_text(prepare_export(SHEET, path, document=True).tex, encoding="utf-8")
    assert compile_tex(path) == ""


@needs_latex
@pytest.mark.parametrize("babel", ["\\usepackage[spanish]{babel}", "\\usepackage[french]{babel}", "\\usepackage[ngerman]{babel}", ""])
def test_the_drawing_compiles_in_your_document(tmp_path, babel):
    """babel convierte < > \" : en atajos, y TikZ no los entiende: el dibujo no los usa."""
    (tmp_path / "s.tex").write_text(prepare_export(SHEET, tmp_path / "s.tex").tex, encoding="utf-8")
    main = tmp_path / "main.tex"
    main.write_text("\\documentclass{article}\n\\usepackage[T1]{fontenc}\n" + babel
                    + "\n\\usepackage{amsmath, booktabs, graphicx, siunitx, tikz}\n\\begin{document}\n\\input{s}\n\\end{document}\n",
                    encoding="utf-8")
    assert compile_tex(main) == ""
