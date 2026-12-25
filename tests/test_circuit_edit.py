"""Editar un circuito: cada operación, con coordenadas conocidas, y que mover no desconecte nunca."""

import math
import random

import pytest

from sextant.circuit_edit import add, delete, find, move, rotate, snap, stretch, swap
from sextant.circuits import Branch, Circuit, check, nodes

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


def test_find_and_snap():
    circuit = Circuit([R, wire((2, 0), (2, 3))])
    assert find(circuit, (1, 0.2), 0.35) == 0
    assert find(circuit, (2.1, 2), 0.35) == 1
    assert find(circuit, (1, 1), 0.35) is None
    assert find(circuit, (2, 0), 0.35, first=1) == 1     # en la unión, el que ya estaba elegido
    assert snap((1.2, 0.4)) == (1, 0.5)
