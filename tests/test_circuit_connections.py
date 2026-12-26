"""Tests de circuit_connections.py: ningún cambio suelta ni une algo que no toque, y si no, se dice."""

import random

import pytest
from test_circuit_edit import random_circuit, together

from sextant.circuit_connections import check_connections
from sextant.circuit_edit import centre, duplicate, insert, move, move_group, put, rotate, rotate_group, stretch, turn_to
from sextant.circuits import Branch, Circuit, Device, nodes


def wire(start, end) -> Branch:
    return Branch("wire", start, end)


def resistor(start, end, n=1) -> Branch:
    return Branch("resistor", start, end, f"R_{n}")


LOOP = Circuit([
    Branch("voltage source", (0, 0), (0, 3), "V_1"), resistor((0, 3), (3, 3)), wire((3, 3), (3, 0)), wire((3, 0), (0, 0)),
])


# --- Los casos al azar ---

# Cada uno perdía una conexión, buscados entre 215 000 cambios (generados como en test_groups_never_disconnect).
LOSING = [12830, 17092, 24599, 47943, 58583, 63748, 73502, 79064, 80021]


def random_changes(seed: int):
    """Tres cambios de un grupo al azar: (antes, grupo, después, grupo después)"""
    chance = random.Random(seed)
    circuit = random_circuit(chance)
    count = len(circuit.elements)
    for _ in range(3):
        group = set(chance.sample(range(count), chance.randint(1, count)))
        if chance.random() < 0.4:
            yield circuit, group, *rotate_group(circuit, group, centre(circuit, group))
        else:
            yield circuit, group, *move_group(circuit, group, chance.randint(-4, 4) / 2, chance.randint(-4, 4) / 2)


def loses(before: Circuit, after: Circuit) -> bool:
    """Lo mismo que mira check_connections, contado de otra manera."""
    was, now = together(before), together(after)
    return any(was[a] == was[b] and now[a] != now[b] for a in was for b in was)


@pytest.mark.parametrize("seed", LOSING)
def test_the_random_changes_that_lost_a_connection_are_refused(seed):
    lost = 0
    for before, group, after, now in random_changes(seed):
        try:
            if not loses(before, after):
                continue
        except ValueError:                # ha caído encima de otro: el editor lo avisa
            continue
        lost += 1
        with pytest.raises(ValueError, match="solt"):
            check_connections(before, group, after, now)
    assert lost


def test_random_changes_are_seldom_refused():
    done = refused = 0
    for seed in range(400):
        for before, group, after, now in random_changes(seed):
            done += 1
            try:
                check_connections(before, group, after, now)
            except ValueError:
                refused += 1
    assert done == 1200 and refused < 12


# --- Lo que se rechaza ---

def test_a_wire_that_shorts_an_element():
    """Al girar el cable elegido, el de fuera se estira y pasa por los dos lados de R_1."""
    circuit = Circuit([resistor((2, 0), (4, 0)), wire((0, 0), (0, 2))])
    shorted = circuit._replace(elements=[circuit.elements[0], wire((2, 0), (2, 1)), wire((2, 1), (4, 1)),
                                         wire((4, 1), (4, 0))])
    with pytest.raises(ValueError, match="Así, R_1 quedaría en corto"):
        check_connections(circuit, {0}, shorted, {0})


def test_a_wire_that_ends_on_the_wrong_side():
    circuit = Circuit([Branch("inductor", (3.5, 5), (1.5, 5), "L_1"), wire((1.5, 5), (3, 8))])
    moved, now = insert(*move_group(circuit, {0}, -1, 2))         # el cable pasa por encima y se corta
    with pytest.raises(ValueError, match="Así, L_1 se soltaría de cable"):
        check_connections(circuit, {0}, moved, now)


def test_what_hangs_from_the_middle_of_a_wire():
    circuit = Circuit([resistor((0, 0), (2, 0)), wire((2, 0), (6, 0)), resistor((4, 0), (4, -2), 2)])
    dropped = circuit._replace(elements=[circuit.elements[0], wire((2, 0), (3, 0)), circuit.elements[2]])
    with pytest.raises(ValueError, match="Así, R_1 se soltaría de R_2"):
        check_connections(circuit, {1}, dropped, {1}, freed=("end", (3, 0)))
    for which, point, straight in (("end", (8, 0), False), ("end", (6, 3), False), ("end", (7, 2), True),
                                   ("end", (3, 0), False), ("start", (0, 3), False)):
        after, now = stretch(circuit, 1, which, point, straight)      # al alargarlo, R_2 sigue colgando
        check_connections(circuit, {1}, after, {now}, freed=(which, point))
        assert len(nodes(after)) == (4 if which == "start" else 3)


def test_a_stretched_diagonal_joins_what_it_passes_over():
    circuit = Circuit([Device("ground", (0, 0)), wire((0, 0), (6, 6)),
                       resistor((4, 2), (6, 2)), resistor((4, 0), (4, -2), 2)])
    moved, now = move(circuit, 0, 2, -2)      # la diagonal pasa ahora por (4, 2)
    with pytest.raises(ValueError, match="Así, .* se uniría con"):
        check_connections(circuit, {0}, moved, {now})


# --- Lo que se permite ---

def test_moving_turning_and_landing_on_something():
    for dx, dy in ((0, 2), (-3, 0), (1, 1)):
        after, now = move(LOOP, 1, dx, dy)
        check_connections(LOOP, {1}, after, {now})
    after, now = rotate(LOOP, 1, (0, 3))
    check_connections(LOOP, {1}, after, {now})
    after, now = turn_to(LOOP, 1, (0, 3), 37)
    check_connections(LOOP, {1}, after, {now})
    loose = Circuit([*LOOP.elements, resistor((6, 0), (8, 0), 2)])
    after, now = move(loose, 4, -3, 0)        # su terminal cae en la esquina: se conecta ahí
    check_connections(loose, {4}, after, {now})
    assert len(nodes(after)) == len(nodes(loose)) - 1


def test_dropping_an_element_on_a_wire_cuts_it():
    circuit = Circuit([*LOOP.elements, resistor((6, 0), (6, 2), 2)])
    after, now = insert(*move_group(circuit, {4}, -3, 0.5))
    assert len(nodes(after)) == 3
    check_connections(circuit, {4}, after, now)
    copy, now = insert(*duplicate(circuit, {4}, -3, 0.5))
    check_connections(circuit, {4}, copy, now, copied=True)


def test_copies_keep_what_they_had_inside():
    group = {0, 1, 2, 3}
    for dx, dy in ((5, 0), (3, 0), (0, -3)):      # suelta, y tocando el original por un lado
        copy, now = duplicate(LOOP, group, dx, dy)
        check_connections(LOOP, group, copy, now, copied=True)
    copy, now = duplicate(LOOP, group, 5, 0)
    broken = copy._replace(elements=[e for k, e in enumerate(copy.elements) if k != max(now)])
    with pytest.raises(ValueError, match="se soltaría de"):
        check_connections(LOOP, group, broken._replace(elements=[*broken.elements, wire((20, 20), (21, 20))]),
                          now, copied=True)


def test_the_stretched_end_lets_go():
    after, now = stretch(LOOP, 1, "end", (3, 5))
    check_connections(LOOP, {1}, after, {now}, freed=("end", (3, 5)))
    assert len(nodes(after)) == 3
    after, now = stretch(LOOP, 2, "start", (5, 4))
    check_connections(LOOP, {2}, after, {now}, freed=("start", (5, 4)))


def test_symbols_and_grounds():
    circuit, _ = put(LOOP, "ground", (3, 0))
    circuit, _ = put(circuit, "ground", (8, 0))
    after, now = move(circuit, 5, 0, 2)
    check_connections(circuit, {5}, after, {now})
    copy, new = duplicate(circuit, {5}, 2, 0)     # otra tierra: el mismo nudo
    check_connections(circuit, {5}, copy, new, copied=True)
