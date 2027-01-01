"""Una viga del editor de estructuras enviada a la Hoja: se resuelve allí y da lo que sale a mano."""

import math
import os
import random
import subprocess
import sys
from pathlib import Path

import pytest

from sextant.sheet import evaluate_sheet
from sextant.structure_edit import mirror_group
from sextant.structure_file import read_structure
from sextant.structure_sheet import sheet_lines
from sextant.structures import Mark, Span, Structure

EXAMPLES = Path(__file__).parent.parent / "examples"
BAR = Span("bar", (0, 0), (6, 0))
ENDS = [Mark("pinned support", (0, 0)), Mark("roller support", (6, 0))]
TWO_METRES = "1 cm = 2 m"


def point(x, text="P = 12 [kN]", angle=-90) -> Mark:
    return Mark("force", (x, 0), angle, text)


def spread(a, b, text="q = 6 [kN/m]", **options) -> Span:
    return Span("distributed load", (a, 0), (b, 0), text, **options)


def cota(a, b, text) -> Span:
    return Span("dimension", (a, -1), (b, -1), text)


def call(*elements, scale="1 cm = 1 m", sheet="") -> str:
    """Lo que va en la última línea: viga(...)"""
    return sheet_lines(Structure([BAR, *elements], scale=scale), sheet)[0].splitlines()[-1]


def solved(text: str, name="v"):
    results, session = evaluate_sheet(text)
    assert not [r.error for r in results if r.error], text
    return session[name]


def size(v, name) -> float:
    """Un resultado en SI; sin fuerzas horizontales, la viga no tiene HA."""
    return getattr(v, name).to_base_units().magnitude if hasattr(v, name) else 0.0


def refused(*elements, scale="1 cm = 1 m", bars=(BAR,)) -> str:
    with pytest.raises(ValueError) as error:
        sheet_lines(Structure([*bars, *elements], scale=scale))
    return str(error.value)


# --- El ejemplo del manual, con sus reacciones a mano ---

def test_example_matches_the_hand_calculation():
    text, missing = sheet_lines(read_structure(EXAMPLES / "viga.sxe"))
    assert not missing and "B es C en el dibujo" in text
    assert text.splitlines()[-4:] == [
        "q = 6 [kN/m]", "P = 15 [kN]", "M = 8 [kN·m]",
        "v = viga(7 [m], apoyo(0 [m]), apoyo(5 [m]), repartida(0.4*q, 0 [m], 3 [m], q2=q), carga(P, 4 [m], angulo=30), "
        "momento(-M, 7 [m]))"]
    v = solved(text)
    # ΣM en A: 2.4·3·1.5 + ½·3.6·3·2 + 15·cos 30°·4 − 8 = R_B·5; ΣF = 0 y ΣF_x = 0
    down = 15 * 3**0.5 / 2
    right = (10.8 + 10.8 + 4 * down - 8) / 5
    assert v.RB.to("kN").magnitude == pytest.approx(right)
    assert v.RA.to("kN").magnitude == pytest.approx(7.2 + 5.4 + down - right)
    assert v.HA.to("kN").magnitude == pytest.approx(-7.5)


# --- Los signos ---

@pytest.mark.parametrize("angle, expected", [
    (-90, "carga(P, 2 [m])"), (90, "carga(-P, 2 [m])"), (-60, "carga(P, 2 [m], angulo=30)"), (-120, "carga(P, 2 [m], angulo=-30)"),
    (60, "carga(-P, 2 [m], angulo=-30)"), (120, "carga(-P, 2 [m], angulo=30)"), (0, "carga(P, 2 [m], angulo=90)"),
    (180, "carga(P, 2 [m], angulo=-90)"), (270, "carga(P, 2 [m])")])
def test_forces_push_where_they_point(angle, expected):
    assert expected in call(*ENDS, point(2, angle=angle))
    v = solved(sheet_lines(Structure([BAR, *ENDS, point(2, angle=angle)], scale="1 cm = 1 m"))[0])
    assert size(v, "RA") + size(v, "RB") == pytest.approx(-12000 * math.sin(math.radians(angle)), abs=1e-6)
    assert size(v, "HA") == pytest.approx(-12000 * math.cos(math.radians(angle)), abs=1e-6)


@pytest.mark.parametrize("load, expected", [
    (spread(0, 6), "repartida(q)"), (spread(6, 0), "repartida(-q)"), (spread(6, 0, flipped=True), "repartida(q)"),
    (spread(0, 6, flipped=True), "repartida(-q)"), (spread(6, 0, direction="vertical"), "repartida(q)"),
    (spread(6, 0, direction="projected"), "repartida(q)"), (spread(0, 6, direction="vertical", flipped=True), "repartida(-q)"),
    (spread(1, 4, q1=0), "repartida(0, 1 [m], 4 [m], q2=q)"), (spread(4, 1, q1=0, flipped=True), "repartida(q, 1 [m], 4 [m], q2=0)"),
    (spread(1, 4, q1=0.5, q2=0.5), "repartida(q, 1 [m], 4 [m])"), (spread(1, 4, q2=0.25), "repartida(q, 1 [m], 4 [m], q2=0.25*q)"),
    (spread(1, 4, "6 [kN/m]", flipped=True), "repartida(-6 [kN/m], 1 [m], 4 [m])")])
def test_distributed_loads(load, expected):
    assert expected in call(*ENDS, load)


def test_weight_and_moments():
    line = call(*ENDS, Mark("weight", (3, 0), text="G = 5 [kN]"), Mark("moment", (1, 0), text="M = 3 [kN·m]"),
                Mark("moment", (2, 0), text="M", clockwise=True))
    assert "momento(-M, 1 [m]), momento(M, 2 [m]), carga(G, 3 [m])" in line


# --- Apoyos y rótulas ---

@pytest.mark.parametrize("marks, expected", [
    ([("pinned support", 0), ("roller support", 6)], "apoyo(0 [m]), apoyo(6 [m])"),
    ([("roller support", 0), ("pinned support", 6)], "apoyo(0 [m]), apoyo(6 [m], fijo=True)"),
    ([("pinned support", 0), ("pinned support", 6)], "apoyo(0 [m], fijo=True), apoyo(6 [m], fijo=True)"),
    ([("fixed support", 0), ("roller support", 6)], "empotrado(0 [m]), apoyo(6 [m])"),
    ([("fixed support", 0), ("pinned support", 6)], "empotrado(0 [m]), apoyo(6 [m], fijo=True)"),
    ([("roller support", 0), ("fixed support", 6)], "apoyo(0 [m]), empotrado(6 [m])"),
    ([("fixed support", 0), ("hinge", 3), ("roller support", 6)], "empotrado(0 [m]), apoyo(6 [m]), rotula(3 [m])"),
    ([("fixed support", 0), ("hinge", 0), ("roller support", 6)], "apoyo(0 [m]), apoyo(6 [m])")])
def test_supports(marks, expected):
    assert f"viga(6 [m], {expected}, carga(" in call(*(Mark(kind, (x, 0)) for kind, x in marks), point(2))


def test_rollers_hold_from_above_too():
    assert "apoyo(6 [m])" in call(ENDS[0], Mark("roller support", (6, 0), 180), point(2))


# --- Las medidas y las letras ---

def test_sizes_come_from_the_dimensions_and_then_from_the_scale():
    assert "viga(12 [m], apoyo(0 [m]), apoyo(12 [m]), carga(P, 4 [m]))" in call(*ENDS, point(2), scale=TWO_METRES)
    text = sheet_lines(Structure([BAR, *ENDS, point(2), cota(0, 2, "a = 3 [m]"), cota(2, 6, "5 [m]")]))[0]
    assert "a = 3 [m]" in text and "viga(5 [m] + a, apoyo(0 [m]), apoyo(5 [m] + a), carga(P, a))" in text
    assert solved(text).RB.to("kN").magnitude == pytest.approx(12 * 3 / 8)
    assert "carga(P, 6 [m] - 2 [m])" not in call(*ENDS, point(2), cota(0, 6, "6 [m]"), cota(2, 6, "4 [m]"), scale="")
    assert "carga(P, 2 [m])" in call(*ENDS, point(2), cota(0, 6, "6 [m]"), cota(2, 6, "4 [m]"), scale="")
    assert "carga(P, 600 [cm] - 4 [m])" in call(*ENDS, point(2), cota(0, 6, "600 [cm]"), cota(2, 6, "4 [m]"), scale="")
    assert "viga(3*a, " in call(*ENDS, point(2), cota(0, 2, "a = 1 [m]"), cota(2, 4, "a"), cota(4, 6, "a"), scale="")


def test_a_letter_without_a_number_waits_for_it_in_the_sheet():
    text, missing = sheet_lines(Structure([BAR, *ENDS, spread(0, 6, "q"), point(3, "qL/2"), Mark("moment", (6, 0), text="qL^2/8"),
                                           cota(0, 3, "L/2"), cota(3, 6, "L/2"), cota(0, 6, "L")]))
    assert missing == ["L", "q"] and "// L =  [m]\n// q =  [kN/m]\n" in text
    assert "carga(q*L/2, L/2)" in text and "momento(-(q*L^2/8), L)" in text
    assert [r.error for r in evaluate_sheet(text)[0] if r.error] == ["Nombre desconocido: L"]
    v = solved(text.replace("// L = ", "L = 4").replace("// q = ", "q = 2"))
    # R_B·4 = 2·4·2 + 4·2 − 4
    assert v.RB.to("kN").magnitude == pytest.approx(5) and v.RA.to("kN").magnitude == pytest.approx(7)


def test_values_that_depend_on_others():
    text, missing = sheet_lines(Structure([BAR, *ENDS, point(3, "P = 2qa"), spread(0, 6, "q = 3 [kN/m]"), cota(0, 6, "2a = 5 [m]"),
                                           cota(0, 3, "a")]))
    assert not missing and text.index("q = 3") < text.index("P = 2*q*a") and "a = (5 [m])/2" in text
    assert solved(text).RA.to("kN").magnitude == pytest.approx((3 * 5 + 15) / 2)


def test_a_unit_inside_a_formula_is_only_for_its_number():
    text, _ = sheet_lines(Structure([BAR, *ENDS, point(2), cota(0, 2, "a = 2 [m]"), cota(0, 6, "b = a + 1 [m] + 3 [m]")]))
    assert "b = a+(1 [m])+(3 [m])" in text and solved(text).RB.to("kN").magnitude == pytest.approx(12 * 2 / 6)


def test_names_never_step_on_the_sheet():
    sheet = "q = 3 [m]\nP = 1\nv = 2\n"
    text, _ = sheet_lines(Structure([BAR, *ENDS, point(2), spread(0, 6), point(4, "P' = 2 [kN]"), point(5, "I = 1 [kN]")],
                                    scale=TWO_METRES), sheet)
    assert "q_2 = 6 [kN/m]" in text and "P_2 = 12 [kN]" in text and "P_p = 2 [kN]" in text and "I_2 = 1 [kN]" in text
    assert solved(sheet + text, "v_2").RA.to("kN").magnitude > 0
    again, _ = sheet_lines(Structure([BAR, *ENDS, point(2)], scale=TWO_METRES), sheet + text)
    assert "P_3 = 12 [kN]" in again and again.splitlines()[-1].startswith("v_3 = ")


# --- El mismo dibujo, hecho de otra manera ---

def test_drawn_in_any_order_gives_the_same():
    """Barras, cargas y cotas de izquierda a derecha o al revés, y la viga en uno o en varios trozos."""
    dice = random.Random(5)
    for _ in range(25):
        cut, a, b = dice.choice([2, 3]), 1, dice.choice([4, 5])
        q1, q2 = dice.choice([(1, 1), (0, 1), (1, 0.5)])
        marks = [*ENDS, point(4, angle=dice.choice([-90, -45, 90])), Mark("moment", (2, 0), text="M = 2 [kN·m]")]
        one = [BAR, *marks, spread(a, b, q1=q1, q2=q2), cota(0, a, "1 [m]"), cota(a, b, f"{b - a} [m]"), cota(b, 6, f"{6 - b} [m]")]
        two = [Span("bar", (6, 0), (cut, 0)), Span("bar", (0, 0), (cut, 0)), *marks, spread(b, a, q1=q2, q2=q1, flipped=True),
               cota(a, 0, "1 [m]"), cota(b, a, f"{b - a} [m]"), cota(6, b, f"{6 - b} [m]")]
        dice.shuffle(two)
        v, w = (solved(sheet_lines(Structure(elements, scale="1 cm = 1 m"))[0]) for elements in (one, two))
        for name in ("RA", "RB", "HA", "Mmax"):
            assert size(v, name) == pytest.approx(size(w, name)), name


def test_a_mirrored_beam_swaps_its_reactions():
    beam = Structure([BAR, *ENDS, point(2), spread(3, 6, q1=0)], scale="1 cm = 1 m")
    mirrored, _ = mirror_group(beam, set(range(len(beam.elements))), (3, 0))
    v, w = solved(sheet_lines(beam)[0]), solved(sheet_lines(mirrored)[0])
    assert w.RA.magnitude == pytest.approx(v.RB.magnitude) and w.RB.magnitude == pytest.approx(v.RA.magnitude)


# --- Lo que no se envía, y por qué ---

def test_only_a_straight_beam():
    only = "a la Hoja solo va una viga recta y horizontal"
    assert refused(*ENDS, point(2), bars=[BAR, Span("bar", (6, 0), (6, 3))]) == f"barra de (6, 0) a (6, 3): {only}"
    assert only in refused(*ENDS, point(2), bars=[BAR, Span("tie", (0, 0), (3, 2))])
    assert only in refused(Mark("pinned support", (0, 0)), bars=[Span("circular arch", (0, 0), (6, 0))])
    with pytest.raises(ValueError, match=only):
        sheet_lines(read_structure(EXAMPLES / "portico.sxe"))
    assert "está separada de la otra barra" in refused(*ENDS, point(2), bars=[BAR, Span("bar", (7, 0), (9, 0))])


@pytest.mark.parametrize("elements, message", [
    ([point(2)], "la viga no tiene apoyos"),
    (ENDS, "la viga no tiene cargas"),
    ([ENDS[0], Mark("roller support", (6, 0), 30), point(2)], "apoyo móvil en (6, 0): está girado"),
    ([Mark("fixed support", (3, 0)), point(2)], "empotramiento en (3, 0): a la Hoja solo va"),
    ([*ENDS, Mark("hinge", (3, 0)), point(2)], "es un mecanismo"),
    ([*ENDS, Mark("hinge", (3, 0)), point(2, "P")], "es un mecanismo"),
    ([Mark("roller support", (0, 0)), ENDS[1], point(2)], "Todos los apoyos son deslizantes"),
    ([Mark("fixed support", (0, 0)), Mark("hinge", (3, 0)), ENDS[1], Mark("moment", (3, 0), text="M")], "justo en una rótula"),
    ([*ENDS, point(2, "")], "fuerza en (2, 0): falta su valor, o una letra"),
    ([*ENDS, point(2, "P =")], "falta su valor, o una letra"),
    ([*ENDS, point(2, "P = 5")], "su valor lleva una unidad como [kN]"),
    ([*ENDS, point(2, "P = 5 [m]"), spread(0, 6, "q")], "su valor lleva una unidad como [kN]"),
    ([*ENDS, point(2, "P = 1 000 [N]")], "sin espacios: 1000"),
    ([*ENDS, point(2), point(3, "P = 4 [kN]")], "la letra P ya tiene otro valor en el dibujo"),
    ([*ENDS, point(2, "P = 2F"), point(3, "F = P/3")], "depende de sí misma"),
    ([*ENDS, point(2), cota(0, 6, "L = 9 [m]")], "con la escala"),
])
def test_what_is_wrong_is_said(elements, message):
    assert message in refused(*elements)


def test_missing_and_contradictory_sizes():
    assert "No se sabe cuánto mide la viga" in refused(*ENDS, point(2), cota(0, 2, "a"), scale="")
    assert "está fuerza «P = 12 [kN]» en (2, 0): falta una cota" in refused(*ENDS, point(2), cota(0, 6, "L"), scale="")
    parts = [cota(0, 2, "a = 3 [m]"), cota(2, 6, "b = 4 [m]")]
    assert "no cuadra con las demás cotas" in refused(*ENDS, point(2), *parts, cota(0, 6, "L = 8 [m]"), scale="")
    assert "en otro orden" in refused(*ENDS, point(2), point(3, "F"), cota(0, 2, "5 [m]"), cota(0, 6, "7 [m]"), cota(3, 6, "3 [m]"), scale="")
    assert "en otro orden" in refused(*ENDS, point(2), cota(0, 6, "L"), cota(2, 6, "L"), scale="")
    assert "viga(7.01 [m]" in call(*ENDS, point(2), cota(0, 2, "2.34 [m]"), cota(2, 6, "4.67 [m]"), scale="")


# --- En inglés ---

def test_in_english():
    code = ("from sextant.structure_sheet import sheet_lines; from sextant.sheet import evaluate_sheet; from sextant.structures import *;"
            "t, _ = sheet_lines(Structure([Span('bar', (0, 0), (6, 0)), Mark('roller support', (0, 0)), Mark('pinned support', (6, 0)),"
            " Mark('force', (2, 0), -60, 'P = 3 [kN]')], scale='1 cm = 1 m')); print(t); assert not any(r.error for r in evaluate_sheet(t)[0])")
    shown = subprocess.run([sys.executable, "-c", code], env={**os.environ, "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8"},
                           capture_output=True, encoding="utf-8")
    assert "v = beam(6 [m], support(0 [m]), support(6 [m], pinned=True), load(P, 2 [m], angle=30))" in shown.stdout, shown.stderr
