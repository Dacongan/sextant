"""Estructuras: el modelo, las cotas, la escala, los errores y los archivos .sxe. Todas son inventadas."""
import json
import math
from pathlib import Path

import pytest

from sextant.structure_file import FORMAT, parse_structure, read_structure, structure_text, write_structure
from sextant.structures import (
    KINDS, Mark, Span, Structure, check, circle, dimension_text, dimensions, distance, drawn_length, path, read_scale, touches, warnings,
)

FOLDER = Path(__file__).parent.parent / "examples"
BEAM = Span("bar", (0, 0), (6, 0))
SUPPORTS = [Mark("pinned support", (0, 0)), Mark("roller support", (6, 0))]


def bar(a, b) -> Span:
    return Span("bar", a, b)


def load(a, b, text="q", **options) -> Span:
    return Span("distributed load", a, b, text, **options)


def beam(*elements, **options) -> Structure:
    return Structure([BEAM, *SUPPORTS, *elements], **options)


def every_kind() -> Structure:
    """Una estructura con todos los elementos, y con todos los campos distintos de los de siempre."""
    return Structure([
        bar((0, 0), (0, 3)), bar((0, 3), (4, 3)), bar((4, 3), (7, 1.5)), Span("tie", (0, 0), (4, 3)),
        Span("circular arch", (7, 1.5), (11, 1.5), rise=1.2), Span("parabolic arch", (11, 1.5), (15, 1.5), rise=1.5),
        Mark("node", (0, 0), text="A"), Mark("node", (4, 3), text="B1"), Mark("node", (7, 1.5), text="C'"),
        Mark("hinge", (4, 3)), Mark("fixed support", (0, 0)), Mark("roller support", (11, 1.5), 20),
        Mark("pinned support", (15, 1.5)), Mark("force", (2, 3), -60, "P = 12.5 [kN]", push=True),
        Mark("weight", (5.5, 2.25), text="G"), Mark("moment", (0, 1), text="M_0 = 3 [kN·m]", clockwise=True),
        load((0, 3), (4, 3), "q_1 = 4 [kN/m]", q1=0.25, q2=0.75, height=1.1), load((0, 0), (0, 3), "w", flipped=True, q1=0),
        load((4, 3), (7, 1.5), "g", direction="vertical"), load((7, 1.5), (11, 1.5), "s", direction="projected"),
        Span("dimension", (0, 0), (4, 3), "L_1", direction="x", offset=0.8), Span("dimension", (4, 3), (7, 1.5), "d"),
        Mark("angle", (0, 0), 0, "36.9 [deg]", sweep=36.87), Span("guide", (0, 0), (2, 0)),
    ], scale="1 cm = 2 m", notation="xy", legend=False)


def test_every_kind_is_valid():
    structure = every_kind()
    check(structure)
    assert {e.kind for e in structure.elements} == set(KINDS)


# --- Geometría ---

def test_circular_arch_goes_through_its_ends_and_its_crown():
    arch = Span("circular arch", (0, 0), (4, 0), rise=2)
    centre, radius, first, sweep = circle(arch)
    assert centre == pytest.approx((2, 0)) and radius == pytest.approx(2)
    assert abs(first) == pytest.approx(180) and sweep == pytest.approx(-180)
    points = path(arch, 32)
    assert points[0] == pytest.approx((0, 0), abs=1e-9) and points[-1] == pytest.approx((4, 0), abs=1e-9)
    assert max(y for _, y in points) == pytest.approx(2)


def test_parabolic_arch_is_a_parabola():
    # y = 4·f·x·(L − x)/L²
    for x, y in path(Span("parabolic arch", (1, 1), (9, 1), rise=3), 16):
        assert y == pytest.approx(1 + 4 * 3 * (x - 1) * (9 - x) / 8**2)


@pytest.mark.parametrize("kind", ["circular arch", "parabolic arch"])
def test_a_point_is_on_an_arch_only_if_it_is_on_its_line(kind):
    arch = Span(kind, (0, 0), (6, 0), rise=-1.5)
    assert touches((3, -1.5), arch) and not touches((3, 0), arch) and not touches((3, 1.5), arch)


# --- La escala ---

@pytest.mark.parametrize("text, expected", [
    ("1 cm = 2 m", (2, "m")), ("1cm=0.5m", (0.5, "m")), ("2 cm = 1 m", (0.5, "m")), ("1 [cm] = 50 [mm]", (50, "mm")),
])
def test_scale(text, expected):
    assert read_scale(text) == expected


@pytest.mark.parametrize("text", ["2 m", "1 cm = 2 kN", "1 cm = m", "1 cm = 0 m", "1 m = 2 cm", "1 cm = 2 nada"])
def test_wrong_scale_says_how_it_is_written(text):
    with pytest.raises(ValueError, match="1 cm = 2 m"):
        check(beam(scale=text))


def test_automatic_dimensions_carry_their_number_with_a_scale():
    dimension = Span("dimension", (0, 0), (3, 4))
    assert dimension_text(dimension, "1 cm = 2 m") == "10 [m]"
    assert dimension_text(dimension._replace(direction="x"), "1 cm = 2 m") == "6 [m]"
    assert dimension_text(Span("dimension", (0, 0), (4, 4)), "1 cm = 1 m") == "5.657 [m]"
    assert dimension_text(dimension._replace(text="L"), "1 cm = 2 m") == "L"


def test_proposed_dimensions():
    points = [Mark("force", (2, 0), -90, "P")]
    with_scale = dimensions(beam(*points, scale="1 cm = 2 m"))
    assert [dimension_text(d, "1 cm = 2 m") for d in with_scale] == ["4 [m]", "8 [m]"]
    letters = [d.text for d in dimensions(beam(*points))]
    assert len(letters) == 2 and letters[0] != letters[1] and all(t.startswith("L") for t in letters)
    assert sum(drawn_length(d) for d in with_scale) == pytest.approx(distance(BEAM.start, BEAM.end))


def test_equal_lengths_share_their_letter():
    assert [d.text for d in dimensions(beam(Mark("force", (3, 0), -90, "P")))] == ["L", "L"]


def test_proposed_dimensions_do_not_repeat_the_written_ones():
    written = Span("dimension", (0, 0), (6, 0), "L")
    assert dimensions(beam(written)) == []


@pytest.mark.parametrize("text, count", [("12 [m]", 0), ("L = 12 [m]", 0), ("1200 [cm]", 0), ("L", 0), ("10 [m]", 1), ("3a = 11.9 [m]", 1)])
def test_a_written_dimension_that_does_not_match_the_scale_is_a_warning(text, count):
    structure = beam(Span("dimension", (0, 0), (6, 0), text), scale="1 cm = 2 m")
    check(structure)                      # no es un error
    found = warnings(structure)
    assert len(found) == count
    if found:
        assert "cota" in found[0] and "1 cm = 2 m" in found[0] and "12 m" in found[0]


def test_without_scale_there_are_no_warnings():
    assert warnings(beam(Span("dimension", (0, 0), (6, 0), "99 [m]"))) == []


# --- Lo que está mal puesto ---

@pytest.mark.parametrize("structure, words", [
    (Structure([]), "vacía"),
    (Structure([Mark("node", (0, 0), text="A")]), "ninguna barra"),
    (beam(Mark("roller support", (3, 2))), "apoyo móvil.*suelto"),
    (beam(Mark("fixed support", (3, 0.2))), "empotramiento.*suelto"),
    (beam(Mark("hinge", (3, 1))), "rótula.*en el aire"),
    (Structure([BEAM, SUPPORTS[0], Mark("hinge", (6, 0))]), "rótula.*extremo libre"),
    (beam(Mark("force", (3, 1), -90, "P_2")), "fuerza «P_2».*no toca ninguna barra"),
    (beam(Mark("weight", (7, 0), text="G")), "peso «G».*no toca"),
    (beam(Mark("moment", (3, -1), text="M")), "momento «M».*no toca"),
    (beam(load((1, 1), (4, 1), "q_3")), "carga repartida «q_3».*no toca ninguna barra"),
    (beam(load((4, 0), (8, 0), "q_3")), "carga repartida «q_3».*se sale"),
    (Structure([Span("parabolic arch", (0, 0), (6, 1), rise=2)]), "arco parabólico.*misma altura"),
    (Structure([Span("circular arch", (0, 0), (6, 0), rise=0)]), "arco de circunferencia.*flecha"),
    (beam(bar((2, 0), (9, 0))), "barra.*encima de otra"),
    (beam(Mark("pinned support", (0, 0))), "apoyo fijo.*ya hay otro"),
    (beam(Mark("node", (0, 0), text="A"), Mark("node", (6, 0), text="A")), "nudo «A».*ya está puesta"),
    (beam(Mark("node", (0, 0), text="\\input")), "nudo.*letras y números"),
    (beam(Span("dimension", (0, 0), (6, 0))), "cota.*no tiene texto"),
    (beam(Mark("force", (3, 0), -90, "P = 3 [nada]")), "fuerza.*unidad \\[nada\\]"),
    (beam(Mark("force", (3, 0), -90, "P = 3 kN")), "fuerza.*corchetes"),
    (beam(load((0, 0), (6, 0), q1=0, q2=0)), "carga repartida.*intensidad"),
    (beam(Mark("force", (math.inf, 0))), "fuerza.*número"),
    (Structure([Span("tie", (0, 0), (6, 0)), bar((0, 0), (3, 2)), Mark("force", (3, 0), -90, "P")]), "fuerza.*tirante"),
    (Structure([bar((0, 0), (0, 4)), load((0, 0), (0, 4), direction="projected")]), "carga.*misma vertical"),
    (Structure([bar((0, 0), (0, 4)), load((0, 0), (0, 4), direction="vertical")]), "carga.*barra vertical"),
    (beam(notation="zz"), "zz"),
])
def test_what_is_badly_placed_says_which_element_it_is(structure, words):
    with pytest.raises(ValueError, match=f"(?s){words}"):
        check(structure)


def test_a_hinge_at_a_supported_end_is_valid():
    check(beam(Mark("hinge", (0, 0))))


def test_a_load_can_go_over_two_bars_in_line():
    check(Structure([bar((0, 0), (3, 0)), bar((3, 0), (6, 0)), load((1, 0), (5, 0))]))


# --- Archivos .sxe ---

def test_every_field_comes_back_the_same(tmp_path):
    written = write_structure(tmp_path / "todo", every_kind())
    assert written.name == "todo.sxe" and read_structure(written) == every_kind()


def test_the_scale_is_always_in_the_file():
    data = json.loads(structure_text(beam()))
    assert data["sextant_structure"] == FORMAT == 1 and data["scale"] == ""


@pytest.mark.parametrize("change, words", [
    (lambda data: data.update(sextant_structure=99), "versión|nuev"),
    (lambda data: data.update(scale=3), "dañado"),
    (lambda data: data.update(notation="ab"), "dañado"),
    (lambda data: data["elements"][0].update(kind="grúa"), "grúa"),
    (lambda data: data["elements"][0].update(start=[0]), "start"),
    (lambda data: data["elements"][0].pop("end"), "elemento 1"),
    (lambda data: data["elements"][1].update(angle="mucho"), "angle"),
])
def test_a_damaged_or_newer_file_is_not_opened(change, words):
    data = json.loads(structure_text(beam()))
    change(data)
    with pytest.raises(ValueError, match=words):
        parse_structure(json.dumps(data))


def test_another_kind_of_file_is_not_a_structure():
    for text in ("", "{}", "x = 3", '{"sextant_circuit": 1, "elements": []}'):
        with pytest.raises(ValueError):
            parse_structure(text)


# --- Los ejemplos ---

EXAMPLES = {"viga": "beam", "portico": "frame", "arco": "arch"}


@pytest.mark.parametrize("spanish, english", EXAMPLES.items())
def test_examples_are_well_built_and_alike_in_both_languages(spanish, english):
    structure = read_structure(FOLDER / f"{spanish}.sxe")
    check(structure)
    assert warnings(structure) == [] and dimensions(structure) == []
    assert structure == read_structure(FOLDER / "en" / f"{english}.sxe")


def test_there_is_a_test_for_every_example():
    assert {p.stem for p in FOLDER.rglob("*.sxe")} == {*EXAMPLES, *EXAMPLES.values()}


@pytest.mark.parametrize("page", ["estructuras.md", "en/structures.md"])
def test_the_file_of_the_manual_is_valid(page):
    text = (FOLDER.parent / "docs" / page).read_text(encoding="utf-8")
    structure = parse_structure(text.split("```json\n")[1].split("```")[0])
    check(structure)
    assert warnings(structure) == []
    assert all(f"`{kind}`" in text for kind in KINDS)
