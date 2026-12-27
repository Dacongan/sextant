"""Editar un circuito: cada operación, con coordenadas conocidas, y que mover no desconecte nunca."""

import math
import random

import pytest

from sextant.circuit_edit import (
    add, angle_of, by_points, centre, check_place, delete, duplicate, ends, find, hook, in_box, insert, joined, mirror_group,
    move, move_group, put, rotate, rotate_group, snap, step, stretch, swap, terminal_at, turn_to,
)
from sextant.circuit_solver import solve
from sextant.circuits import KINDS, Branch, Circuit, Device, check, nodes, terminals
from sextant.tui.circuit_draw import strokes

EMPTY = Circuit([])
R = Branch("resistor", (0, 0), (2, 0), "R_1")


def wire(start, end, current="") -> Branch:
    return Branch("wire", start, end, current=current)


def wires(circuit: Circuit) -> set[frozenset]:
    return {frozenset((e.start, e.end)) for e in circuit.elements if e.kind == "wire"}


def spans(*pairs) -> set[frozenset]:
    return {frozenset(pair) for pair in pairs}


def together(circuit: Circuit) -> dict:
    """En qué nudo eléctrico está cada extremo de cada elemento con nombre."""
    groups = nodes(circuit)
    return {(e.name, which): next(k for k, group in enumerate(groups)
                                  if any(math.dist(getattr(e, which), point) < 1e-6 for point in group))
            for e in circuit.elements if e.name for which in ("start", "end")}


# --- Reflejar ---

DEVICES = [name for name, kind in KINDS.items() if kind.terminals]


@pytest.mark.parametrize("angle", [0, 37, 90, 180, 270])
@pytest.mark.parametrize("kind", DEVICES)
def test_mirror_a_symbol(kind, angle):
    """Sus terminales y sus trazos quedan como en un espejo, y al volver a reflejarlo queda igual."""
    old = Device(kind, (2, 1), angle, "A")
    circuit, chosen = mirror_group(Circuit([old]), {0}, old.at)
    new = circuit.elements[0]
    assert new.mirrored and new.at == old.at and new.angle == -angle % 360
    for name, (x, y) in terminals(old).items():
        assert terminals(new)[name] == pytest.approx((4 - x, y))
    for before, after in zip(strokes(old), strokes(new), strict=True):
        assert after == [pytest.approx((4 - x, y)) for x, y in before]
    assert mirror_group(circuit, chosen, old.at)[0].elements == [old]


def test_an_op_amp_with_the_plus_on_top_and_the_output_on_the_right():
    circuit = Circuit([Device("op amp", (0, 0), 0, "U_1")])
    circuit, _ = mirror_group(circuit, {0}, (0, 0))
    circuit, _ = rotate_group(*rotate_group(circuit, {0}, (0, 0)), (0, 0))
    assert {name: pytest.approx(p) for name, p in terminals(circuit.elements[0]).items()} == {
        "P": (-1, 0.5), "N": (-1, -0.5), "OUT": (1, 0)}


def test_mirror_a_group_keeps_the_text_and_the_values():
    """El nombre de la resistencia sigue arriba, y el circuito entero, reflejado, da las mismas tensiones y corrientes."""
    circuit = Circuit([
        Branch("voltage source", (0, 0), (0, 3), "V_1", "10 [V]"), R._replace(start=(0, 3), end=(3, 3), value="2 [Ω]"),
        Device("transformer", (4, 2), 0, "T_1", "2:1"), wire((3, 1), (3, 0)), wire((3, 0), (0, 0)),
        Branch("resistor", (5, 3), (5, 1), "R_2", "3 [Ω]"), Device("ground", (0, 0)), Device("ground", (5, 1))], frequency="50 [Hz]")
    circuit = circuit._replace(elements=[e._replace(kind="ac voltage source") if e.name == "V_1" else e for e in circuit.elements])
    everything = set(range(len(circuit.elements)))
    after, _ = mirror_group(circuit, everything, (2, 0))
    assert (after.elements[1].start, after.elements[1].end, after.elements[1].label_reversed) == ((4, 3), (1, 3), True)
    was, now = solve(circuit), solve(after)
    assert now.currents == pytest.approx(was.currents) and abs(was.currents[0]) > 0.1


# --- Añadir ---

def test_names_count_up():
    circuit = EMPTY
    for kind, y in (("resistor", 0), ("resistor", 1), ("voltage source", 2), ("ac voltage source", 3),
                    ("current source", 4)):
        circuit, picked = add(circuit, kind, (0, y), (2, y))
        assert picked == len(circuit.elements) - 1
    assert [e.name for e in circuit.elements] == ["R_1", "R_2", "V_1", "V_2", "I_1"]
    circuit, _ = add(delete(circuit, 0), "resistor", (0, 0), (2, 0))
    assert circuit.elements[-1].name == "R_1"       # el que ha quedado libre


@pytest.mark.parametrize("end, valid", [((1, 0), False), ((0.5, 1), False), ((1, 1), True), ((1.5, 0), True)])
def test_shortest_element(end, valid):
    """El símbolo más largo de circuitikz mide 1.12 cm: con menos de 1.2 cm no se deja poner."""
    if valid:
        assert add(EMPTY, "resistor", (0, 0), end)[0].elements
        return
    with pytest.raises(ValueError, match="demasiado corto"):
        add(EMPTY, "resistor", (0, 0), end)
    with pytest.raises(ValueError, match="demasiado corto"):
        stretch(Circuit([R]), 0, "end", end)


def test_a_wire_has_no_minimum():
    assert add(EMPTY, "wire", (0, 0), (0.5, 0))[0].elements == [wire((0, 0), (0.5, 0))]
    with pytest.raises(ValueError, match="mismo punto"):
        add(EMPTY, "wire", (0, 0), (0, 0))


def test_elbow_and_straight_wire():
    assert wires(add(EMPTY, "wire", (0, 0), (2, 1))[0]) == spans(((0, 0), (2, 0)), ((2, 0), (2, 1)))
    assert wires(add(EMPTY, "wire", (0, 0), (2, 1), straight=True)[0]) == spans(((0, 0), (2, 1)))


def test_the_elbow_avoids_other_elements():
    """El primer codo pasaría por encima de R_1: va por el otro lado."""
    circuit, _ = add(Circuit([R]), "wire", (0, 0), (2, 1))
    assert wires(circuit) == spans(((0, 0), (0, 1)), ((0, 1), (2, 1)))


def test_wires_in_line_become_one():
    circuit, picked = add(Circuit([wire((0, 0), (2, 0), "I_1")]), "wire", (2, 0), (5, 0))
    assert circuit.elements == [wire((0, 0), (5, 0), "I_1")] and picked == 0


def test_an_element_on_a_wire_cuts_it():
    circuit, picked = add(Circuit([wire((0, 0), (6, 0))]), "resistor", (2, 0), (4, 0))
    assert wires(circuit) == spans(((0, 0), (2, 0)), ((4, 0), (6, 0)))
    assert circuit.elements[picked].name == "R_1"
    assert len(nodes(circuit)) == 2


# --- Mover, girar y alargar ---

def test_move_stretches_the_wires():
    circuit = Circuit([R, wire((2, 0), (5, 0))])
    assert wires(move(circuit, 0, 1, 0)[0]) == spans(((3, 0), (5, 0)))
    assert wires(move(circuit, 0, 0, 1)[0]) == spans(((2, 1), (2, 0)), ((2, 0), (5, 0)))


def test_move_slides_the_corner():
    circuit = Circuit([R, wire((2, 0), (5, 0)), wire((5, 0), (5, -3))])
    assert wires(move(circuit, 0, 0, 1)[0]) == spans(((2, 1), (5, 1)), ((5, 1), (5, -3)))


def test_move_away_from_another_element_leaves_a_wire():
    circuit = Circuit([R, Branch("resistor", (2, 0), (4, 0), "R_2")])
    moved, picked = move(circuit, 1, 1, 0)
    assert moved.elements[picked] == Branch("resistor", (3, 0), (5, 0), "R_2")
    assert wires(moved) == spans(((2, 0), (3, 0)))


def test_a_straight_wire_stays_straight():
    circuit = Circuit([R, wire((2, 0), (4, 1))])
    assert wires(move(circuit, 0, 0, -1)[0]) == spans(((2, -1), (4, 1)))


def test_move_a_wire_with_a_branch_on_it():
    circuit = Circuit([wire((0, 0), (4, 0)), Branch("resistor", (1, 0), (1, -2), "R_1")])
    moved, _ = move(circuit, 0, 0, 1)
    assert wires(moved) == spans(((0, 1), (4, 1)), ((1, 0), (1, 1)))


def test_rotate_around_an_end():
    circuit, picked = rotate(Circuit([R, wire((0, 0), (0, -2))]), 0, (2, 0))
    assert (circuit.elements[picked].start, circuit.elements[picked].end) == ((2, -2), (2, 0))
    assert wires(circuit) == spans(((0, -2), (2, -2)))
    whole = Circuit([R])
    for _ in range(4):
        whole, _ = rotate(whole, 0, (2, 0))
    assert whole == Circuit([R])


def test_stretch_lets_go_of_the_end():
    circuit = Circuit([R, wire((2, 0), (5, 0))])
    longer, _ = stretch(circuit, 0, "end", (1, 2))
    assert longer.elements == [R._replace(end=(1, 2)), wire((2, 0), (5, 0))]
    assert wires(stretch(circuit, 1, "end", (5, 1))[0]) == spans(((2, 0), (5, 0)), ((5, 0), (5, 1)))
    assert wires(stretch(circuit, 1, "end", (5, 1), straight=True)[0]) == spans(((2, 0), (5, 1)))


def test_swap_reverses_a_source():
    source = Branch("voltage source", (0, 0), (0, 3), "V_1", "12 [V]")
    assert swap(Circuit([source]), 0).elements == [source._replace(start=(0, 3), end=(0, 0))]


def test_an_element_hidden_by_another_is_an_error():
    for other in (R._replace(name="R_2"), wire((-1, 0), (3, 0))):
        with pytest.raises(ValueError, match="pasa por encima de R_"):
            check(Circuit([R, other]))


def random_circuit(chance: random.Random) -> Circuit:
    """Un circuito válido hecho al azar, con cables, derivaciones y elementos que se tocan."""
    circuit, points = EMPTY, []
    for _ in range(chance.randint(3, 8)):
        start = chance.choice(points) if points and chance.random() < 0.75 \
            else (chance.randint(0, 12) / 2, chance.randint(0, 10) / 2)
        if chance.random() < 0.5:
            kind, end = "wire", (chance.randint(0, 12) / 2, chance.randint(0, 10) / 2)
        else:
            dx, dy = chance.choice([(1.5, 0), (0, 1.5), (2, 0), (0, -3)])
            kind, end = "resistor", (start[0] + dx, start[1] + dy)
        try:
            new, _ = add(circuit, kind, start, end, chance.random() < 0.15)
            check(new)
        except ValueError:
            continue
        circuit = new
        points += [start, end]
    return circuit


def test_moving_and_rotating_never_disconnect():
    checked = 0
    for seed in range(250):
        chance = random.Random(seed)
        circuit = random_circuit(chance)
        before = together(circuit)
        for k, element in enumerate(circuit.elements):
            if chance.random() < 0.7:
                new, picked = move(circuit, k, chance.randint(-4, 4) / 2, chance.randint(-4, 4) / 2)
            else:
                new, picked = rotate(circuit, k, chance.choice([element.start, element.end]))
            assert new.elements[picked].kind == element.kind and new.elements[picked].name == element.name
            try:
                after = together(new)
            except ValueError:            # ha caído encima de otro: el editor lo avisa
                continue
            checked += 1
            for a in before:
                for b in before:
                    assert before[a] != before[b] or after[a] == after[b], (seed, k, a, b)
    assert checked > 500


# --- Grupos ---

LOOP = Circuit([
    Branch("voltage source", (0, 0), (0, 3), "V_1"),
    Branch("resistor", (0, 3), (3, 3), "R_1", voltage="U_1", current="I_1"),
    wire((3, 3), (3, 0), "I_1"),
    wire((3, 0), (0, 0)),
])


def spans_of(circuit: Circuit, picked) -> set[tuple]:
    """Dónde está cada elemento de un grupo; un cable, sin mirar su sentido."""
    return {(e.kind, e.name, frozenset((e.start, e.end)) if e.kind == "wire" else (e.start, e.end))
            for e in (circuit.elements[k] for k in picked)}


def test_move_a_group():
    circuit = Circuit([*LOOP.elements, wire((3, 3), (6, 3)), Branch("resistor", (6, 3), (6, 0), "R_2")])
    moved, picked = move_group(circuit, {0, 1, 2, 3}, 0, 1)
    assert picked == {0, 1, 2, 3}
    assert [(e.start, e.end) for e in moved.elements[:4]] \
        == [((x1, y1 + 1), (x2, y2 + 1)) for (x1, y1), (x2, y2) in ((e.start, e.end) for e in LOOP.elements)]
    assert moved.elements[5] == circuit.elements[5]                # lo de fuera no se mueve
    assert spans(((6, 3), (6, 4)), ((3, 4), (6, 4))) <= wires(moved) or \
        spans(((3, 4), (3, 3)), ((3, 3), (6, 3))) <= wires(moved)  # y el cable se estira


@pytest.mark.parametrize("size", [3, 2.5, 2])
def test_four_turns_leave_a_group_where_it_was(size):
    """También con un número impar de pasos, cuando el centro cae entre dos puntos de la cuadrícula."""
    circuit = Circuit([Branch("resistor", (0, 0), (size, 0), "R_1"), wire((size, 0), (size, 1)),
                       Branch("resistor", (size + 2, 1), (size + 4, 1), "R_2")])
    pivot = centre(circuit, {0, 1})
    assert pivot == snap(pivot)
    turned, picked = rotate_group(circuit, {0, 1}, pivot)
    assert turned.elements != circuit.elements
    for _ in range(3):
        turned, picked = rotate_group(turned, picked, pivot)
    assert turned == circuit and picked == {0, 1}


def test_a_group_does_not_merge_with_the_wires_outside():
    circuit = Circuit([R, wire((2, 0), (3, 0)), wire((3, 1), (3, 4)), wire((5, 0), (6, 0))])
    moved, picked = move_group(circuit, {0, 1}, 2, 0)
    assert spans_of(moved, picked) == {("resistor", "R_1", ((2, 0), (4, 0))), ("wire", "", frozenset({(4, 0), (5, 0)}))}


def test_duplicate_gives_free_names():
    circuit = Circuit([*LOOP.elements, Branch("resistor", (9, 0), (9, 3), "R_2", current="E")])
    copy, picked = duplicate(circuit, {0, 1, 2, 3}, 0, 5)
    assert copy.elements[:5] == circuit.elements and picked == {5, 6, 7, 8}
    assert [(e.name, e.voltage, e.current) for e in copy.elements[5:]] \
        == [("V_2", "", ""), ("R_3", "U_2", "I_2"), ("", "", "I_2"), ("", "", "")]
    groups, together_copy = nodes(copy), nodes(LOOP)
    assert len(groups) == 2 * len(together_copy) + 2               # nada nuevo conectado
    assert duplicate(copy, {4}, 0, 0)[0].elements[-1].current == "E_2"
    assert duplicate(Circuit([Device("npn", (0, 0), name="Q9")]), {0}, 5, 0)[0].elements[1].name == "Q10"


def test_duplicate_keeps_the_wires_to_a_terminal():
    """Un cable a Q1.C pasa a Q2.C en la copia, también con el transistor girado y reflejado."""
    circuit = Circuit([
        Device("npn", (0, 0), 37, "Q1", mirrored=True), wire("Q1.C", (0, 5)), Branch("resistor", (0, 5), (3, 5), "R_1"),
        wire((-4, 0), "Q1.B"), Device("terminal", (0, -3)), wire((0, -3), "Q1.E"),
    ])
    copy, picked = duplicate(circuit, set(range(6)), 10, 0)
    new = [copy.elements[k] for k in sorted(picked)]
    assert (new[0].name, new[0].at, new[0].angle, new[0].mirrored) == ("Q2", (10, 0), 37, True)
    assert (new[1].start, new[3].end, new[5].end) == ("Q2.C", "Q2.B", "Q2.E")
    shift = {frozenset((round(x + 10, 6), round(y, 6)) for x, y in group) for group in nodes(circuit)}
    same = {frozenset((round(x, 6), round(y, 6)) for x, y in group) for group in nodes(circuit)}
    assert {frozenset((round(x, 6), round(y, 6)) for x, y in group) for group in nodes(copy)} == shift | same
    alone = duplicate(circuit, {1}, 1, 0)[0].elements[-1]          # sin el transistor, acaba en un punto
    assert alone.end == (1, 5) and alone.start[0] == pytest.approx(nodes_end(circuit)[0] + 1)


def nodes_end(circuit: Circuit):
    from sextant.circuits import position
    return position("Q1.C", circuit)


def test_a_copy_on_a_wire_cuts_it():
    circuit = Circuit([R, wire((0, 3), (6, 3))])
    copy, picked = duplicate(circuit, {0}, 2, 3)
    assert wires(copy) == spans(((0, 3), (2, 3)), ((4, 3), (6, 3))) and [copy.elements[k].name for k in picked] == ["R_2"]


def test_elements_in_a_box():
    assert in_box(LOOP, (4, 4), (-1, 2)) == {1}                    # enteros, y desde cualquier esquina
    assert in_box(LOOP, (-1, -1), (4, 4)) == {0, 1, 2, 3}


def test_groups_never_disconnect():
    checked = exact = 0
    for seed in range(40):
        chance = random.Random(1000 + seed)
        circuit = random_circuit(chance)
        before, count = together(circuit), len(circuit.elements)
        for _ in range(4):
            group = set(chance.sample(range(count), chance.randint(min(2, count), count)))
            turning = chance.random() < 0.4
            if turning:
                pivot = centre(circuit, group)
                new, picked = rotate_group(circuit, group, pivot)
                back, again = new, picked
                for _ in range(3):
                    back, again = rotate_group(back, again, pivot)
                if len(again) == len(group):      # si no, se han juntado dos cables del propio grupo
                    exact += 1
                    assert spans_of(back, again) == spans_of(circuit, group), seed
            else:
                dx, dy = chance.randint(-4, 4) / 2, chance.randint(-4, 4) / 2
                new, picked = move_group(circuit, group, dx, dy)
            assert {e.name for e in circuit.elements if e.name} == {e.name for e in new.elements if e.name}
            try:
                after = together(new)
            except ValueError:            # ha caído encima de otro: el editor lo avisa
                continue
            checked += 1
            for a in before:
                for b in before:
                    assert before[a] != before[b] or after[a] == after[b], (seed, group, a, b)
    assert checked > 80 and exact > 15


# --- Ángulo exacto ---

TIP = (2.598076211, 1.5)      # 3 cm a 30°


def test_exact_angle():
    circuit, _ = turn_to(Circuit([R._replace(end=(3, 0))]), 0, (0, 0), 30)
    assert circuit.elements == [R._replace(end=TIP)]
    assert angle_of(circuit.elements[0]) == pytest.approx(30, abs=1e-5)
    back, _ = turn_to(circuit, 0, (0, 0), 0)
    assert back.elements == [R._replace(end=(3, 0))]                # de vuelta en la cuadrícula, sin restos
    other, _ = turn_to(Circuit([R._replace(end=(3, 0))]), 0, (3, 0), 90)    # alrededor de su extremo final
    assert other.elements == [R._replace(start=(3, -3), end=(3, 0))]
    for angle in (-45, 405, 720.5):
        turned, _ = turn_to(circuit, 0, (0, 0), angle)
        assert math.dist(*turned.elements[0][1:3]) == pytest.approx(3)
        assert angle_of(turned.elements[0]) == pytest.approx(angle % 360, abs=1e-5)


def test_exact_angle_takes_its_wires():
    circuit = Circuit([R._replace(end=(3, 0)), wire((3, 0), (6, 0)), wire((6, 0), (6, -2))])
    turned, _ = turn_to(circuit, 0, (0, 0), 30)
    assert turned.elements[0].end == TIP and len(nodes(turned)) == 2


def test_the_cursor_goes_to_loose_ends():
    circuit = Circuit([R._replace(end=TIP)])
    assert step(circuit, (2.5, 1.5), 1, 0) == TIP and step(circuit, TIP, 1, 0) == (3, 1.5)
    assert step(circuit, (3, 1.5), -1, 0) == TIP and step(circuit, TIP, -1, 0) == (2.5, 1.5)
    assert step(circuit, (2.5, 1), 0, 1) == TIP and step(circuit, TIP, 0, 1) == (2.5, 2)
    assert step(circuit, (2.5, 1.5), 1, 0, skip={0}) == (3, 1.5)
    assert step(circuit, (0, 0), 1, 0) == (0.5, 0) and step(circuit, (0, 0), 0, -1) == (0, -0.5)
    assert hook(circuit, (2.6, 1.45)) == TIP and hook(circuit, (2.52, 1.5)) == (2.5, 1.5)


def test_a_wire_from_a_loose_end():
    circuit = Circuit([R._replace(end=TIP), Branch("resistor", (3, 0), (3, 3), "R_2")])
    joined, _ = add(circuit, "wire", TIP, (5, 1))                   # rodea R_2, y conecta de verdad
    assert len(nodes(joined)) == 4
    assert all(a[0] == b[0] or a[1] == b[1] for a, b in map(tuple, wires(joined)))


def test_exact_angles_never_disconnect():
    checked = 0
    for seed in range(120):
        chance = random.Random(5000 + seed)
        circuit = random_circuit(chance)
        count = len(circuit.elements)
        for _ in range(3):
            before, k = together(circuit), chance.randrange(count)
            element = circuit.elements[k]
            if chance.random() < 0.5:
                circuit, _ = turn_to(circuit, k, chance.choice([element.start, element.end]), chance.uniform(0, 360))
            else:
                group = {k, chance.randrange(count)}
                circuit, _ = move_group(circuit, group, chance.randint(-4, 4) / 2, chance.uniform(-2, 2))
            count = len(circuit.elements)
            try:
                after = together(circuit)
            except ValueError:            # ha caído encima de otro: el editor lo avisa
                break
            checked += 1
            assert all(before[a] != before[b] or after[a] == after[b] for a in before for b in before), seed
    assert checked > 150


def test_find_and_snap():
    circuit = Circuit([R, wire((2, 0), (2, 3))])
    assert find(circuit, (1, 0.2), 0.35) == 0
    assert find(circuit, (2.1, 2), 0.35) == 1
    assert find(circuit, (1, 1), 0.35) is None
    assert find(circuit, (2, 0), 0.35, first=1) == 1     # en la unión, el que ya estaba elegido
    assert snap((1.2, 0.4)) == (1, 0.5)


# --- Símbolos de un punto, y elementos enteros ---

def test_put_a_whole_element():
    circuit = EMPTY
    for k, kind in enumerate(k for k in KINDS if k != "wire"):
        circuit, picked = put(circuit, kind, (4 * k, 0), 90)
        assert circuit.elements[picked].kind == kind and all(p == snap(p) for p in ends(circuit.elements[picked]))
    check(circuit)
    assert [e.name for e in circuit.elements] \
        == ["R_1", "Z_1", "C_1", "L_1", "V_1", "V_2", "I_1", "I_2", "", "", "", "Q_1",
            "", "", "", "V_CC", "V_EE", "R_2", "R_3", "R_4", "R_5", "R_6", "C_2", "C_3", "L_2", "M_1", "T_1",
            "V_3", "G_1", "V_4", "V_5", "I_3", "I_4", "S_1", "S_2", "S_3", "S_4", "S_5", "F_1", "", "", "", "",
            "H_1", "M_2", "D_1", "D_2", "D_3", "D_4", "D_5", "T_2", "T_3", "Q_2", "Q_3", "Q_4", "Q_5", "Q_6", "Q_7", "A_1"]
    assert put(EMPTY, "resistor", (1, 0))[0].elements == [R]
    assert put(EMPTY, "resistor", (0, 1), 90)[0].elements == [R._replace(start=(0, 0), end=(0, 2))]


@pytest.mark.parametrize("kind", [k for k in KINDS if k != "wire"])
@pytest.mark.parametrize("length", [1.5, 2, 2.5, 3])
@pytest.mark.parametrize("upright", [False, True])
def test_turning_90_stays_on_the_grid(kind, length, upright):
    """También cuando el centro cae entre dos puntos. Con cuatro giros vuelve a su sitio."""
    if KINDS[kind].terminals:
        circuit = Circuit([Device(kind, (length, 1), 90 * upright, "X")])
    else:
        circuit = Circuit([Branch(kind, (0, 0), (0, length) if upright else (length, 0), "X")])
    pivot = centre(circuit, {0})
    turned, picked = circuit, {0}
    for quarter in range(1, 5):
        turned, picked = rotate_group(turned, picked, pivot)
        assert all(p == snap(p) for p in ends(turned.elements[0]))
        assert angle_of(turned.elements[0]) == (90 * upright + 90 * quarter) % 360
    assert turned == circuit


def test_an_element_on_a_wire_goes_into_it():
    wired = Circuit([wire((0, 0), (6, 0), "I_1")])
    circuit, picked = put(wired, "capacitor", (3, 0))
    assert wires(circuit) == spans(((0, 0), (2, 0)), ((4, 0), (6, 0)))
    assert set(joined(circuit, {picked})) == {(2, 0), (4, 0)} and len(nodes(circuit)) == 2
    # Un transistor, por su colector y su emisor.
    circuit, picked = put(Circuit([wire((0, -3), (0, 3))]), "npn", (0, 0))
    assert wires(circuit) == spans(((0, -3), (0, -1)), ((0, 1), (0, 3))) and len(nodes(circuit)) == 3
    # Y también al mover uno que ya tenía sus cables.
    loose = Circuit([wire((0, 0), (6, 0)), R._replace(start=(2, 3), end=(4, 3)), wire((4, 3), (4, 5))])
    circuit, picked = insert(*move_group(loose, {1}, 0, -3))
    check(circuit)
    assert spans(((0, 0), (2, 0)), ((4, 0), (6, 0))) <= wires(circuit) and set(joined(circuit, picked)) == {(2, 0), (4, 0)}


def test_a_node_a_ground_or_a_terminal_does_not_cut_the_wire():
    for kind in ("node", "ground", "terminal"):
        circuit, picked = put(Circuit([wire((0, 0), (6, 0))]), kind, (3, 0))
        assert wires(circuit) == spans(((0, 0), (6, 0))) and joined(circuit, {picked}) == [(3, 0)]
        assert len(nodes(circuit)) == 1


def test_where_an_element_cannot_be():
    circuit = Circuit([R, Device("node", (5, 0)), Device("npn", (0, 5))])
    for kind, at in (("resistor", (1, 0)), ("resistor", (2, 0)), ("node", (5, 0)), ("ground", (1, 0)),
                     ("resistor", (-0.5, 5.5))):
        new, picked = put(circuit, kind, at)
        with pytest.raises(ValueError):
            check_place(new, {picked})
    new, picked = put(circuit, "capacitor", (1, 0), 90)            # en cruz sobre R_1
    with pytest.raises(ValueError, match="se cruza con R_1"):
        check_place(new, {picked})
    for kind, at in (("resistor", (3, 0)), ("ground", (5, 0)), ("terminal", (0, 0)), ("resistor", (1, 2))):
        new, picked = put(circuit, kind, at)
        check_place(new, {picked})


def test_terminals_near_a_point():
    circuit = Circuit([R, Device("npn", (6, 0))])
    assert terminal_at(circuit, (2.2, 0.2), 0.35) == (2, 0) and terminal_at(circuit, (1, 0), 0.35) is None
    assert terminal_at(circuit, (6.1, 1.1), 0.35) == (6, 1)
    assert find(circuit, (6, 0.5), 0.35) == 1 and find(circuit, (5.4, 0), 0.35) == 1


def test_names_of_terminals_become_points():
    circuit = Circuit([Device("npn", (0, 0), 37, "Q1"), wire("Q1.C", (0, 5))])
    points = by_points(circuit)
    assert points.elements[1].start == ends(points.elements[0])[1] and len(nodes(points)) == len(nodes(circuit))
    assert by_points(points) == points
    copy, picked = duplicate(points, {0, 1}, 5, 0)                 # y la copia conserva su conexión
    assert joined(copy, {2}) == [ends(copy.elements[2])[1]] and copy.elements[2].name == "Q2"


def test_a_wire_goes_around_a_transistor():
    circuit, _ = add(Circuit([Device("npn", (0, 0), name="Q1")]), "wire", (-1, 0), (0, 1))
    assert wires(circuit) == spans(((-1, 0), (-1, 1)), ((-1, 1), (0, 1)))


def test_symbols_never_disconnect():
    """Con tierras, nudos, terminales y transistores a cualquier ángulo: mover y girar no sueltan nada."""
    checked = 0
    for seed in range(150):
        chance = random.Random(9000 + seed)
        circuit = random_circuit(chance)
        circuit, q = put(circuit, "npn", (9, 2), chance.choice([0, 90, 37, 201.5]))
        spots = [p for e in circuit.elements if e.name.startswith("R") for p in ends(e)] or [(0, 0)]
        for point in ends(circuit.elements[q]):
            try:
                new, _ = add(circuit, "wire", point, chance.choice(spots), chance.random() < 0.2)
                check(new)
                circuit = new
            except ValueError:
                continue
        for kind in ("ground", "node", "terminal"):
            circuit, _ = put(circuit, kind, chance.choice(spots))
        for _ in range(4):
            before = [{k for k, e in enumerate(circuit.elements) if e.kind != "wire" for p in ends(e)
                       if any(math.dist(p, other) < 1e-6 for other in group)} for group in nodes(circuit)]
            names = [(e.kind, e.name) for e in circuit.elements if e.kind != "wire"]
            order = [k for k, e in enumerate(circuit.elements) if e.kind != "wire"]
            group = set(chance.sample(order, chance.randint(1, 2)))
            if chance.random() < 0.4:
                new, _ = rotate_group(circuit, group, centre(circuit, group))
            elif chance.random() < 0.3:
                k = min(group)
                new, _ = turn_to(circuit, k, ends(circuit.elements[k])[0], chance.uniform(0, 360))
            else:
                new, _ = move_group(circuit, group, chance.randint(-4, 4) / 2, chance.randint(-4, 4) / 2)
            assert [(e.kind, e.name) for e in new.elements if e.kind != "wire"] == names
            try:
                groups = nodes(new)
            except ValueError:            # ha caído encima de otro: el editor no lo deja ahí
                break
            place = dict(zip(order, (k for k, e in enumerate(new.elements) if e.kind != "wire")))
            for old in before:
                assert not old or any(all(any(math.dist(p, q) < 1e-6 for p in ends(new.elements[place[k]]) for q in now)
                                          for k in old) for now in groups), (seed, old)
            checked, circuit = checked + 1, new
    assert checked > 200
