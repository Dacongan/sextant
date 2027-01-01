"""Tests de editar una estructura (structure_edit.py): que nada se suelte de su barra."""

import math
from pathlib import Path

import pytest

from sextant.structure_edit import (
    add, add_dimensions, angle_of, check_place, delete, duplicate, ends, find, flip, fraction, hook, in_box, is_member,
    joined, mirror_group, move_group, next_direction, next_letter, point_on, put, replace, rotate_group, step, stops, stretch,
    swap, terminal_at, turn_to,
)
from sextant.structure_file import read_structure
from sextant.structure_shapes import shapes, shown
from sextant.structures import ARCHES, KINDS, Mark, Span, Structure, check, members, touches

EXAMPLES = sorted((Path(__file__).parents[1] / "examples").glob("*.sxe"))
BEAM = Structure([
    Span("bar", (0, 0), (6, 0)), Mark("pinned support", (0, 0)), Mark("roller support", (6, 0)),
    Mark("force", (2, 0), -90, "P"), Span("distributed load", (3, 0), (6, 0), "q"), Mark("node", (0, 0), text="A"),
])
FRAME = Structure([
    Span("bar", (0, 0), (0, 4)), Span("bar", (0, 4), (6, 4)), Span("bar", (6, 4), (6, 0)),
    Mark("node", (0, 4), text="B"), Mark("fixed support", (0, 0)), Mark("roller support", (6, 0)),
    Mark("force", (2, 4), -90, "P"), Mark("force", (0, 2), 0, "H"),
])


def near(a, b) -> bool:
    return math.dist(a, b) < 1e-3


def on_bars(structure) -> list[bool]:
    """Qué puntos de lo que no es una barra están en alguna."""
    return [any(touches(p, m) for m in members(structure)) for e in structure.elements if not is_member(e) for p in ends(e)]


# --- Lo que va con cada barra ---

def test_a_beam_takes_everything_on_it():
    moved, chosen = move_group(BEAM, {0}, 1, 2)
    assert chosen == {0} and moved.elements[0] == Span("bar", (1, 2), (7, 2))
    assert [e.at for e in moved.elements if isinstance(e, Mark)] == [(1, 2), (7, 2), (3, 2), (1, 2)]
    assert moved.elements[4][1:3] == ((4, 2), (7, 2))


def test_what_was_at_a_third_stays_at_a_third():
    longer = stretch(BEAM, 0, "end", (9, 3))
    assert near(longer.elements[3].at, (3, 1)) and longer.elements[2].at == (9, 3)
    assert near(longer.elements[4].start, (4.5, 1.5)) and longer.elements[4].end == (9, 3)


def test_moving_a_joint_moves_all_its_bars():
    for moved in (stretch(FRAME, 0, "end", (0, 5)), stretch(FRAME, 1, "start", (0, 5)), move_group(FRAME, {3}, 0, 1)[0]):
        assert moved.elements[0].end == moved.elements[1].start == moved.elements[3].at == (0, 5)
        assert near(moved.elements[6].at, (2, 5 - 1 / 3)) and near(moved.elements[7].at, (0, 2.5))
        assert moved.elements[2] == FRAME.elements[2]


def test_moving_the_top_bar_stretches_the_columns():
    moved, _ = move_group(FRAME, {1}, 0, 1)
    assert [m[1:3] for m in members(moved)] == [((0, 0), (0, 5)), ((0, 5), (6, 5)), ((6, 5), (6, 0))]
    assert moved.elements[6].at == (2, 5) and moved.elements[4] == FRAME.elements[4]


def test_a_bar_that_ends_on_another_follows_it():
    tee = Structure([Span("bar", (0, 0), (6, 0)), Span("tie", (3, 0), (3, 4)), Mark("weight", (3, 2))])
    moved, _ = move_group(tee, {0}, 1, 1)
    assert moved.elements[1] == Span("tie", (4, 1), (3, 4)) and near(moved.elements[2].at, (3.5, 2.5))


def test_a_support_moves_alone():
    moved, _ = move_group(BEAM, {1}, 1, 0)
    assert moved.elements[1].at == (1, 0) and moved.elements[0] == BEAM.elements[0] and moved.elements[5] == BEAM.elements[5]


@pytest.mark.parametrize("kind", ARCHES)
def test_an_arch_keeps_its_shape_and_its_loads(kind):
    arch = Span(kind, (0, 0), (6, 0), rise=3)
    points = [point_on(arch, t) for t in (0.2, 0.5, 0.7)]
    assert all(touches(p, arch) for p in points) and all(
        abs(fraction(arch, p) - t) < 1e-3 for p, t in zip(points, (0.2, 0.5, 0.7)))
    wide = stretch(Structure([arch, *(Mark("force", p) for p in points)]), 0, "end", (9, 0))
    assert wide.elements[0].rise == 4.5 and all(on_bars(wide))
    down = flip(wide, 0)
    assert down.elements[0].rise == -4.5 and all(on_bars(down)) and down.elements[2].at[1] == pytest.approx(-4.5, abs=1e-3)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_nothing_falls_off_in_the_examples(path):
    """Mover, girar y reflejar cada ejemplo entero, y mover cada barra sola."""
    whole = read_structure(path)
    everything, was = set(range(len(whole.elements))), on_bars(whole)
    for change in (lambda s: move_group(s, everything, 1.5, -2), lambda s: mirror_group(s, everything, (1, 1))):
        changed, _ = change(whole)
        check(changed)
        assert on_bars(changed) == was
    assert mirror_group(mirror_group(whole, everything, (1, 1))[0], everything, (1, 1))[0] == whole
    for index, e in enumerate(whole.elements):
        if is_member(e):
            assert on_bars(move_group(whole, {index}, 0.5, 0.5)[0]) == was


def test_four_turns_and_two_mirrors_leave_it_as_it_was():
    everything, turned = set(range(len(FRAME.elements))), FRAME
    for _ in range(4):
        turned, _ = rotate_group(turned, everything, (3, 2))
        assert all(on_bars(turned))
    assert turned == FRAME
    once, _ = rotate_group(FRAME, everything, (3, 2))
    assert once.elements[6].angle == 0 and once.elements[4].angle == 90
    mirrored, _ = mirror_group(FRAME, everything, (3, 2))
    assert mirrored.elements[7] == Mark("force", (6, 2), 180, "H")


def test_turn_one_bar_to_an_angle():
    turned = turn_to(BEAM, 0, (0, 0), 30)
    assert angle_of(turned.elements[0]) == pytest.approx(30, abs=1e-2) and all(on_bars(turned))
    assert turned.elements[3].angle == -90                # la carga sigue vertical
    assert turn_to(BEAM, 3, (2, 0), 200).elements[3].angle == -160


@pytest.mark.parametrize("change", [rotate_group, mirror_group])
def test_symbols_that_do_not_turn(change):
    with pytest.raises(ValueError, match="nudo «A»"):
        change(BEAM, {5}, (0, 0))


# --- Poner, duplicar y borrar ---

def test_names_and_angles_come_alone():
    s, _ = put(BEAM, "node", (6, 0))
    s, _ = put(s, "force", (1, 0))
    assert s.elements[-2].text == "B" and s.elements[-1] == Mark("force", (1, 0), -90, "P_2")
    assert next_letter({"A", "B", "D"}) == "C" and next_letter(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ")) == "A1"
    bar = Structure([Span("bar", (0, 0), (4, 0))])
    for at, angle in (((0, 0), -90), ((4, 0), 90), ((2, 0), 0)):
        assert put(bar, "fixed support", at)[0].elements[-1].angle == angle
    assert put(FRAME, "fixed support", (6, 0))[0].elements[-1].angle == 0
    assert put(bar, "hinge", (2, 0), 90)[0].elements[-1].angle == 0


def test_spans_go_up_whichever_way_they_are_drawn():
    empty = Structure([])
    for a, b in (((0, 0), (4, 0)), ((4, 0), (0, 0))):
        for kind in ARCHES:
            arch = add(empty, kind, a, b)[0].elements[0]
            assert point_on(arch, 0.5)[1] > 0
        s, index = add(Structure([Span("bar", (0, 0), (4, 0))]), "distributed load", a, b)
        assert index == 1 and shapes(s)[1].at[1] > 0 and s.elements[1].text == "q"
    arch = add(empty, "parabolic arch", (0, 0), (4, 0))[0]
    assert add(arch, "distributed load", (0, 0), (4, 0))[0].elements[1].direction == "projected"
    assert add(arch, "dimension", (0, 0), (4, 0))[0].elements[1].text == "L"
    assert add(arch._replace(scale="1 cm = 2 m"), "dimension", (0, 0), (4, 0))[0].elements[1].text == ""


def test_duplicate_gives_new_letters():
    copied, chosen = duplicate(FRAME, {0, 3}, 2, 0)
    assert chosen == {8, 9} and copied.elements[8] == Span("bar", (2, 0), (2, 4)) and copied.elements[9].text == "A"


def test_deleting_a_bar_takes_what_it_held():
    assert delete(BEAM, 0) == Structure([])
    left = delete(FRAME, 1)
    assert [e.kind for e in left.elements] == ["bar", "bar", "node", "fixed support", "roller support", "force"]
    assert delete(BEAM, 3).elements == [e for k, e in enumerate(BEAM.elements) if k != 3]
    two = Structure([Span("bar", (0, 0), (2, 0)), Span("bar", (2, 0), (6, 0)), Span("distributed load", (0, 0), (6, 0))])
    assert delete(two, 1).elements == two.elements[:1]


def test_missing_dimensions():
    s, new = add_dimensions(BEAM)
    assert new == {6, 7, 8} and [e.text for e in s.elements[6:]] == ["L_2", "L_1", "L_3"]
    with pytest.raises(ValueError, match="está suelto"):
        add_dimensions(put(BEAM, "pinned support", (2, 3))[0])


# --- Cambiar ---

def test_swap_flip_and_direction():
    assert swap(BEAM, 0).elements[0] == Span("bar", (6, 0), (0, 0)) and swap(BEAM, 3).elements[3].angle == 90
    assert flip(BEAM, 3).elements[3].push and flip(BEAM, 4).elements[4].flipped
    assert next_direction(BEAM, 4).elements[4].direction == "vertical"
    level = add(BEAM, "dimension", (0, 0), (6, 0))[0]
    assert next_direction(level, 6).elements[6].direction == "x"
    assert next_direction(next_direction(level, 6), 6).elements[6].direction == "normal"      # en vertical no mide nada
    for change in (swap, flip, next_direction):
        with pytest.raises(ValueError, match="nudo «A»"):
            change(BEAM, 5)


def test_replace_one_value_or_its_place():
    assert replace(BEAM, 3, BEAM.elements[3]._replace(text="F")).elements[3].text == "F"
    assert replace(BEAM, 5, BEAM.elements[5]._replace(at=(0, 1))).elements[0].start == (0, 1)
    arch = Structure([Span("circular arch", (0, 0), (4, 0), rise=2), Mark("force", (2, 2))])
    assert near(replace(arch, 0, arch.elements[0]._replace(rise=1)).elements[1].at, (2, 1))


def test_what_cannot_be():
    with pytest.raises(ValueError, match="está encima de otra"):
        check_place(BEAM, add(BEAM, "bar", (1, 0), (3, 0))[0])
    twice = put(BEAM, "pinned support", (0, 0))[0]
    with pytest.raises(ValueError, match="ya hay otro"):
        check_place(BEAM, twice)
    check_place(BEAM, put(BEAM, "pinned support", (3, 3))[0])       # suelto: solo está sin acabar
    check_place(twice, put(twice, "hinge", (3, 0))[0])              # ya estaba mal: se deja arreglar


# --- El cursor ---

def test_hook_to_the_bar():
    bar = Structure([Span("bar", (0, 0), (4, 3))])
    assert hook(bar, (2.1, 1.4)) == (2, 1.5) and near(hook(bar, (1.3, 1.05)), (1.3333, 1))
    assert hook(bar, (2, 3.1)) == (2, 3) and hook(bar, (2.1, 1.4), {0}) == (2, 1.5)
    assert hook(Structure([Span("bar", (0, 0), (4, 0))]), (1.3, 0.1)) == (1.3333, 0)
    assert hook(bar, (0.5, 0)) == (0.5, 0) != hook(bar, (0.5, 0), pull=0.4)      # una carga busca más la barra


def test_arrows_stop_at_the_bar():
    bar, cursor, seen = Structure([Span("bar", (0, 0), (2, 0))]), (0, 0), []
    while cursor[0] < 2:
        cursor = step(bar, cursor, 1, 0)
        seen.append(cursor[0])
    assert seen == [0.5, 0.6667, 1, 1.3333, 1.5, 2]
    roof = Structure([Span("bar", (0, 0), (4, 2))])
    cursor = (0, 0)
    for _ in range(30):
        if cursor == (4, 2):
            break
        cursor = step(roof, cursor, 1, 0)
        assert touches(cursor, roof.elements[0])
    assert cursor == (4, 2) and step(roof, (0, 0), 1, 0, {0}) == (0.5, 0) and step(roof, (4, 2), 1, 0) == (4.5, 2)
    assert step(roof, (1.3333, 0.6667), 0, -1) == (1.5, 0.5)


def test_find_what_is_under_the_cursor():
    assert find(BEAM, (1, 0), 0.4) == 0 and find(BEAM, (0, -0.45), 0.4) == 1 and find(BEAM, (2, 0.6), 0.4) == 3
    assert find(BEAM, (4.5, 0.84), 0.4) == 4 and find(BEAM, (3, 3), 0.4) is None
    assert find(BEAM, shapes(BEAM)[5].at, 0.4) == 5
    assert find(BEAM, (0, 0), 0.1, 0) == 0 and find(BEAM, (0, 0), 0.1, 5) == 5 and find(BEAM, (0, 0), 0.1) == 1
    assert terminal_at(BEAM, (0.1, 0), 0.4) == (0, 0) and terminal_at(BEAM, (0, -0.25), 0.4) is None
    assert joined(FRAME, {0}) == [(0, 4)] and in_box(BEAM, (1, -1), (7, 1)) == {2, 3, 4}


def test_what_is_written():
    assert shown('q = 10 [kN/m] "viento"') == "q = 10 kN/m viento" and len(stops(Span("bar", (0, 0), (1, 0)))) == 5
    scaled = add_dimensions(BEAM._replace(scale="1 cm = 2 m"))[0]
    assert [s.text for s in shapes(scaled)[6:]] == ["4 m", "2 m", "6 m"]
    assert all(s.at[1] < -0.3 for s in shapes(scaled)[6:])


@pytest.mark.parametrize("kind", [k for k in KINDS if KINDS[k].shape is Span])
@pytest.mark.parametrize("end", [(0, 0), (0, 3), (1e-7, 3), (3, 0), (-2, -2)])
def test_an_impossible_shape_can_be_drawn(kind, end):
    """Mientras se arrastra un extremo se pasa por formas que no valen: salen en rojo, pero se dibujan."""
    odd = Span(kind, (0, 0), end, rise=1 if "arch" in kind else 0)
    marks = [Mark(k, (0, 0)) for k in KINDS if KINDS[k].shape is Mark]
    drawn = Structure([odd, *marks, Span("distributed load", (0, 0), end), Span("dimension", (0, 0), end)])
    assert len(shapes(drawn)) == len(drawn.elements)
    hook(drawn, (0.1, 0.1))
    step(drawn, (0, 0), 1, 0)
    find(drawn, (0.1, 0.1), 0.5)
    good = Structure([odd._replace(end=(3, 0)), Mark("force", (1.5, 1 if "arch" in kind else 0), -90)])
    for moved in (stretch(good, 0, "end", end), move_group(Structure([*good.elements, Span("bar", (0, 0), (0, -2))]), {2}, *end)[0]):
        assert shapes(moved)                              # también si se lleva un nudo hasta el otro
    if is_member(odd):
        assert 0 <= fraction(odd, (0.002, 0.002)) <= 1
