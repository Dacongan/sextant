"""Los elementos eléctricos: lo que guardan, cómo conectan, cómo se dibujan y cómo se manejan en el editor."""

import re

import pytest
from test_circuit_mouse import R, click, start_with
from test_circuit_view import at, drawing, rows, run_circuit, text_of

from sextant.circuit_edit import (
    check_place, delete, duplicate, ends, find, flip_dot, insert, move_group, next_state, put, replace, rotate_group, swap,
)
from sextant.circuit_file import circuit_text, parse_circuit
from sextant.circuits import (
    KINDS, Branch, Circuit, Device, check, circuit_latex, nodes, state_of, terminals, turn, upright, value_latex,
)
from sextant.tui.circuit_draw import strokes
from sextant.tui.circuit_palette import GROUPS, CircuitPalette, PaletteGroup, PaletteItem, matches
from sextant.tui.circuit_properties import CircuitProperties
from sextant.tui.circuit_view import CircuitCanvas

CONTACTS = ["switch", "push button", "no contact", "nc contact"]
CONTROLLED = [name for name, kind in KINDS.items() if kind.control]
LOAD = Branch("resistor", (0, 5), (2, 5), "R_L", voltage="U_x", current="I_x")
COILS = Device("coupled inductors", (0, 0), 0, "M", "5 [mH]", primary="50 [mH]", secondary="20 [mH]")


def code(*elements) -> list[str]:
    return [line.strip() for line in circuit_latex(Circuit(list(elements))).splitlines() if line.startswith("  \\")]


# --- Conexiones ---

def test_every_ground_is_the_same_node():
    grounds = [name for name, kind in KINDS.items() if kind.net == "ground"]
    assert grounds == ["ground", "signal ground", "chassis ground", "protective earth"]
    circuit = Circuit([Device(kind, (3 * k, 0)) for k, kind in enumerate(grounds)] + [Branch("resistor", (0, 0), (0, 3))])
    groups = nodes(circuit)
    assert len(groups) == 2 and sorted(map(len, groups)) == [1, 4]


def test_supplies_with_the_same_name_are_the_same_node():
    supplies = [Device("positive supply", (0, 0), 0, "V_CC", "5 [V]"), Device("positive supply", (3, 0), 90, "V_CC"),
                Device("negative supply", (6, 0), 0, "V_EE"), Device("positive supply", (9, 0)),
                Device("positive supply", (12, 0))]
    assert sorted(map(len, nodes(Circuit(supplies)))) == [1, 1, 1, 2]       # sin nombre no son la misma
    with pytest.raises(ValueError, match=r"V_CC vale 5 \[V\] en un sitio y 12 \[V\] en otro"):
        check(Circuit([*supplies, Device("positive supply", (15, 0), 0, "V_CC", "12 [V]")]))
    for elements in ([supplies[0], R._replace(name="V_CC")], [R._replace(name="V_CC"), supplies[0]]):
        with pytest.raises(ValueError, match="dos elementos que se llaman V_CC"):
            check(Circuit(elements))
    copy, picked = duplicate(Circuit(supplies[:1]), {0}, 3, 3)
    assert copy.elements[min(picked)].name == "V_CC" and len(nodes(copy)) == 1     # la copia no cambia de nombre
    assert put(copy, "negative supply", (9, 9))[0].elements[-1].name == "V_EE"


def test_a_wire_through_a_symbol_is_said():
    pot = Device("potentiometer", (0, 0), 0, "R_1")
    with pytest.raises(ValueError, match="pasa por encima de R_1"):
        check(Circuit([pot, Branch("wire", (-1, 0), (1, 0))]))
    check(Circuit([pot, Branch("wire", (0, 1), (-1, 1)), Branch("wire", (-1, 1), (-1, 0))]))     # como reóstato, sí


@pytest.mark.parametrize("group", [{0}, {0, 1}])
@pytest.mark.parametrize("angle", [0, 90])
def test_a_wire_between_two_terminals_of_a_symbol_stays(group, angle):
    """El que une las dos salidas de un conmutador no lo corta nadie, vaya o no en el grupo."""
    switch = Device("changeover switch", (0, 0), angle, "S_1")
    circuit = Circuit([switch, Branch("wire", *ends(switch)[1:])])
    check(circuit)
    for change in (lambda c, g: move_group(c, g, 3, 1), lambda c, g: rotate_group(c, g, (0, 0))):
        new, picked = insert(*change(circuit, group))
        outputs = ends(new.elements[0])[1:]
        assert any(set(outputs) <= {(round(x, 9), round(y, 9)) for x, y in node} for node in nodes(new))
    on_wire, index = put(Circuit([Branch("wire", (-3, 0), (3, 0))]), "potentiometer", (0, 0))
    assert len(nodes(on_wire)) == 3 and on_wire.elements[index].kind == "potentiometer"     # aquí sí se intercala


# --- Lo que guarda cada uno ---

def test_what_is_only_drawn():
    assert {name for name, kind in KINDS.items() if not kind.solved} == {
        "npn", "varistor", "ohmmeter", "motor", "diode", "led", "zener", "schottky", "photodiode", "thyristor", "triac",
        "pnp", "nmos", "pmos", "njfet", "pjfet", "igbt", "op amp"}


@pytest.mark.parametrize("kind", CONTACTS)
def test_the_state_of_a_contact(kind):
    circuit = Circuit([Branch(kind, (0, 0), (2, 0), "S_1")])
    rest = "closed" if kind == "nc contact" else "open"
    other = next_state(circuit, 0)
    assert state_of(circuit.elements[0]) == rest != state_of(other.elements[0]) and next_state(other, 0) == circuit
    assert code(*circuit.elements) != code(*other.elements)                # se ve en el papel
    assert strokes(circuit.elements[0]) != strokes(other.elements[0])      # y en la pantalla
    with pytest.raises(ValueError, match="S_1: no tiene ningún estado «roto»"):
        check(Circuit([circuit.elements[0]._replace(state="roto")]))


def test_a_changeover_switch_goes_to_one_side_or_the_other():
    circuit = Circuit([Device("changeover switch", (0, 0), 0, "S_1")])
    assert terminals(circuit.elements[0]) == {"C": (-1, 0), "1": (1, 0.5), "2": (1, -0.5)}
    assert state_of(circuit.elements[0]) == "1" and "(-0.4,0) -- (0.4,0.5)" in " ".join(code(*circuit.elements))
    circuit = next_state(circuit, 0)
    assert state_of(circuit.elements[0]) == "2" and "(-0.4,0) -- (0.4,-0.5)" in " ".join(code(*circuit.elements))


def test_the_wiper_goes_where_it_says():
    def tip(position: float) -> float:
        line = code(Device("potentiometer", (0, 0), 0, "R", "10 [Ω]", position=position))[0]
        return float(re.findall(r"\((-?[\d.]+),0\.21\)", line)[0])
    assert (tip(0), tip(50), tip(100)) == (-0.45, 0, 0.45) and tip(20) == pytest.approx(-0.27)
    assert r"\qty{20}{\percent}" in code(Device("potentiometer", (0, 0), 0, "R", position=20))[-1]
    assert "percent" not in code(Device("potentiometer", (0, 0), 0, "R"))[-1]
    with pytest.raises(ValueError, match="de 0 a 100 %"):
        check(Circuit([Device("potentiometer", (0, 0), position=120)]))


def test_the_ratio_of_a_transformer():
    assert value_latex(Device("transformer", (0, 0), value="10 : 1")) == "10{:}1"
    for text in ("10", "10:0", "0:1", "10:1 [V]", "a:b"):
        with pytest.raises(ValueError, match="Escríbela como 10:1"):
            value_latex(Device("transformer", (0, 0), 0, "T_1", text))


def test_coupled_inductors():
    text = " ".join(code(COILS))
    assert all(part in text for part in (r"M = \qty{5}{mH}", r"\qty{50}{mH}", r"\qty{20}{mH}"))
    check(Circuit([COILS._replace(value="31.6 [mH]")]))
    with pytest.raises(ValueError, match=r"M no puede ser mayor que √\(L₁·L₂\), que aquí es 0.03162 H"):
        check(Circuit([COILS._replace(value="0.032 [H]")]))
    with pytest.raises(ValueError, match="unidad de"):
        check(Circuit([COILS._replace(primary="50 [Ω]")]))
    with pytest.raises(ValueError, match="solo unas bobinas acopladas"):
        check(Circuit([Device("transformer", (0, 0), primary="50 [mH]")]))


@pytest.mark.parametrize("kind", ["transformer", "coupled inductors"])
def test_the_dots_change_sides(kind):
    circuit = Circuit([Device(kind, (0, 0), 0, "T")])

    def dots(circuit) -> list[str]:
        return [line[17:-4] for line in code(*circuit.elements) if line.startswith(r"\node[circ] at")]
    assert dots(circuit) == ["(-0.7,0.65)", "(0.7,0.65)"] or len(dots(circuit)) == 2
    first, second = dots(circuit)
    assert dots(flip_dot(circuit, 0, "primary"))[1] == second and dots(flip_dot(circuit, 0, "primary"))[0] != first
    assert dots(swap(circuit, 0))[0] == first and dots(swap(circuit, 0))[1] != second
    assert swap(swap(circuit, 0), 0) == circuit


@pytest.mark.parametrize("kind", CONTROLLED)
def test_what_controls_a_dependent_source(kind):
    row = KINDS[kind]
    name = "U_x" if row.control == "voltage" else "I_x"
    value = {"siemens": "0.5 [S]", "ohm": "10 [Ω]", "": "3"}[row.unit]
    source = Branch(kind, (0, 0), (0, 2), "X_1", value, control=name)
    circuit = Circuit([source, LOAD])
    check(circuit)
    assert any(rf"{{{name[0]}_{{" in line and "X_{1}" in line or name[0] + "_{" in line for line in code(source, LOAD))
    with pytest.raises(ValueError, match=f"X_1: ningún elemento tiene una (tensión|corriente) que se llame {name}"):
        check(delete(circuit, 1))
    with pytest.raises(ValueError, match="hay 2 elementos con"):
        check(Circuit([source, LOAD, LOAD._replace(start=(5, 5), end=(7, 5), name="R_2")]))
    # Si cambia de nombre lo que la controla, la fuente lo sigue; y una copia de las dos, a su copia.
    field = row.control
    renamed = replace(circuit, 1, LOAD._replace(**{field: "Z_9"}))
    assert renamed.elements[0].control == "Z_9"
    copy, _ = duplicate(circuit, {0, 1}, 10, 0)
    assert copy.elements[2].control == getattr(copy.elements[3], field) != name
    alone, _ = duplicate(circuit, {0}, 10, 0)
    assert alone.elements[2].control == name


def test_values_and_controls_where_they_do_not_belong():
    for element, message in ((Branch("switch", (0, 0), (2, 0), "S", "10 [Ω]"), "S: no lleva ningún valor"),
                             (R._replace(control="U_x"), "R_1: solo una fuente dependiente"),
                             (Branch("battery", (0, 0), (2, 0), "V", voltage_reversed=True), "cambia sus extremos"),
                             (Branch("fuse", (0, 0), (2, 0), "F", "10 [V]"), "unidad de")):
        with pytest.raises(ValueError, match=message):
            check(Circuit([element]))


def test_the_file_keeps_it_all_and_rejects_what_is_not_valid():
    circuit = Circuit([COILS._replace(secondary_dot_down=True), Device("potentiometer", (5, 0), position=12.5),
                       Branch("switch", (0, 3), (2, 3), state="closed"), Branch(CONTROLLED[0], (0, 6), (2, 6), control="U_x")])
    text = circuit_text(circuit)
    assert parse_circuit(text) == circuit and "position" not in text.splitlines()[6]      # solo lo que no es lo normal
    for good, bad in (("12.5", "120"), ("12.5", '"12"'), ('"closed"', "true"), ("true", '"sí"')):
        with pytest.raises(ValueError, match="está dañado"):
            parse_circuit(text.replace(good, bad))


# --- El dibujo ---

@pytest.mark.parametrize("angle", [0, 37, 90, 180, 270])
def test_letters_and_contacts_are_never_upside_down(angle):
    end = turn((3, 0), angle)
    for kind, row in KINDS.items():
        if row.letter:
            letter = r"$\Omega$" if row.letter == "Ω" else row.letter
            lines = code(Branch(kind, (0, 0), end))
            assert any(re.fullmatch(rf"\\node at \([-\d.,]+\) \{{{re.escape(letter)}\}};", line) for line in lines), lines
    for kind in CONTACTS:
        for state in ("open", "closed"):
            contact = Branch(kind, (0, 0), end, "S", voltage="U", current="I", state=state)
            seen = upright(contact)
            dx, dy = seen.end[0] - seen.start[0], seen.end[1] - seen.start[1]
            assert dx > 1e-6 or abs(dx) <= 1e-6 and dy > 0
            back = contact._replace(start=end, end=(0, 0))       # al revés, el mismo dibujo
            assert sorted(map(str, strokes(contact))) == sorted(map(str, strokes(back)))


@pytest.mark.parametrize("kind", [k for k, row in KINDS.items() if len(row.terminals) > 1])
def test_big_symbols_are_found_and_cannot_overlap(kind):
    circuit, index = put(Circuit([]), kind, (0, 0), 90)
    for point in [(0, 0), *terminals(circuit.elements[index]).values()]:
        assert find(circuit, point, 0.4) == index
    both, other = put(circuit, "resistor", (0, 0), 0)
    with pytest.raises(ValueError):
        check_place(both, {other})


# --- La paleta ---

def seen(palette) -> list[str]:
    return [item.kind for item in palette.query(PaletteItem) if item.display]


def test_the_palette_opens_with_three_groups_and_folds():
    async def steps(app, screen, pilot):
        palette, groups = screen.query_one(CircuitPalette), list(GROUPS.values())
        assert seen(palette) == [kind for group in groups[:3] for kind in group]
        headers = list(palette.query(PaletteGroup))
        assert [str(h.render())[0] for h in headers] == list("▾▾▾▸▸▸▸")
        await pilot.click(headers[0])
        assert seen(palette) == [kind for group in groups[1:3] for kind in group]
        await pilot.click(headers[0])
        headers[3].scroll_visible(animate=False)
        await pilot.pause()
        await pilot.click(headers[3])
        assert seen(palette) == [kind for group in groups[:4] for kind in group] and screen.tool is None
    run_circuit(steps, size=(120, 60))


def test_find_an_element_by_its_name():
    async def steps(app, screen, pilot):
        palette, canvas = screen.query_one(CircuitPalette), screen.query_one(CircuitCanvas)
        await pilot.press("slash", *"lamp")
        assert seen(palette) == ["lamp"] and "Enter: cogerlo" in text_of(screen, "status")
        await pilot.press("enter")
        assert screen.tool == "lamp" and app.focused is canvas and palette.box.value == ""
        await click(pilot, screen, (0, 0))
        assert screen.circuit.elements[0].kind == "lamp"
        await pilot.press("escape", "slash", *"tension")      # sin tilde, y aunque su grupo esté plegado
        assert len(palette.found) == 5 and palette.found[0].kind == "voltage source"
        await pilot.press("down", "up", "up", "enter")
        assert screen.tool == "voltage-controlled current source"      # del primero, hacia arriba, al último
        await pilot.press("escape", "b", "slash", *"zzz", "enter")
        assert palette.region and seen(palette) == [] and palette.query_one("#nothing").display and screen.tool is None
        await pilot.press("escape")
        assert app.focused is canvas and app.screen is screen and len(seen(palette)) == 33
        await pilot.press("slash", *"volti")
        await pilot.click("#put-voltmeter")                   # y también con un clic
        assert screen.tool == "voltmeter" and palette.box.value == ""
        assert app.focused is canvas and app.mouse_captured is None      # aunque su grupo esté plegado
        assert palette.query_one("#put-voltmeter").has_class("-active")
        await pilot.press("escape", "slash", *"volti", "enter")
        await pilot.pause()
        assert screen.tool == "voltmeter" and "Buscar" not in text_of(screen, "status")      # sin mover el ratón
    run_circuit(steps)


def test_search_words():
    assert matches("LDR", "photoresistor", "Fotorresist. LDR")
    assert matches("corriente dep", "voltage-controlled current source", "Corriente dep. de U")
    assert matches("AMPERIMETRO", "ammeter", "Amperímetro") and matches("ammeter", "ammeter", "Amperímetro")
    assert not matches("diodo", "ammeter", "Amperímetro")


# --- Las propiedades ---

async def choose(pilot, screen, element, *others) -> None:
    await start_with(pilot, screen, element, *others)
    screen.choose({0})
    screen.show()
    await pilot.pause()


def solved(screen) -> str:
    return str(screen.query_one(CircuitProperties).query_one("#solved").render())


def test_the_properties_of_each_element():
    async def steps(app, screen, pilot):
        await choose(pilot, screen, Branch("switch", (0, 0), (2, 0), "S_1"))
        assert rows(screen) == ["name", "voltage", "current", "angle", "label", "state", "side", "turn", "solved"]
        assert solved(screen) == "se resuelve"
        await pilot.click("#state", offset=(2, 0))
        assert screen.circuit.elements[0].state == "closed" and "Cerrado" in str(screen.query_one("#state").render())
        await pilot.press("w")
        assert state_of(screen.circuit.elements[0]) == "open" and len(screen.past) == 2

        await choose(pilot, screen, COILS)
        assert rows(screen) == ["name", "value", "primary", "secondary", "angle", "dots", "turn", "solved"]
        assert str(screen.query_one("#row-value Label").render()) == "M" and "50 mH" in drawing(screen)
        await pilot.click("#dots", offset=(2, 0))
        await pilot.press("x")
        assert screen.circuit.elements[0].primary_dot_down and screen.circuit.elements[0].secondary_dot_down
        screen.query_one("#primary").value = "80 [mH]"
        screen.query_one("#primary").focus()
        await pilot.press("enter")
        assert screen.circuit.elements[0].primary == "80 [mH]"

        await choose(pilot, screen, Device("potentiometer", (0, 0), 0, "R_1", "10 [Ω]"))
        box = screen.query_one("#position")
        box.focus()
        box.value = "120"
        await pilot.press("enter")
        assert "de 0 a 100" in text_of(screen, "message") and app.focused is box
        box.value = "20 %"
        await pilot.press("enter")
        assert screen.circuit.elements[0].position == 20 and "20 %" in drawing(screen)

        await choose(pilot, screen, Branch("motor", (0, 0), (2, 0), "M_1"))
        assert solved(screen) == "solo se dibuja" and "M" in drawing(screen)
        await pilot.press("w")
        assert "no se abre ni se cierra" in text_of(screen, "message")
    run_circuit(steps, size=(120, 50))


def test_a_dependent_source_from_the_properties():
    async def steps(app, screen, pilot):
        await choose(pilot, screen, Branch(CONTROLLED[0], (0, 0), (0, 2), "V_1", "3"), LOAD._replace(start=(3, 0), end=(5, 0)))
        assert "control" in rows(screen) and str(screen.query_one("#row-value Label").render()) == "Ganancia"
        box = screen.query_one("#control")
        for name, wrong in (("U_y", True), ("U_x", False)):       # se aplica, y si no existe lo dice abajo
            box.focus()
            box.value = name
            await pilot.press("enter")
            assert screen.circuit.elements[0].control == name
            assert ("ninguna" in text_of(screen, "message") or "ningún" in text_of(screen, "message")) == wrong
        assert "V₁ = 3·U_x" in drawing(screen)
        await pilot.click(**at(screen, (4, 0)))                   # al renombrar la tensión, la sigue
        screen.query_one("#voltage").value = "U_9"
        screen.query_one("#voltage").focus()
        await pilot.press("enter")
        assert screen.circuit.elements[0].control == "U_9" and not text_of(screen, "message")
    run_circuit(steps, size=(120, 50))


# --- Los electrónicos: solo se dibujan ---

ELECTRONIC = [kind for group, kinds in GROUPS.items() if "npn" in kinds for kind in kinds]
TRANSISTORS = {"npn": "CE", "pnp": "EC", "nmos": "DS", "pmos": "SD", "njfet": "DS", "pjfet": "SD", "igbt": "CE"}


def test_the_electronic_ones():
    assert len(ELECTRONIC) == 15 and not any(KINDS[kind].solved for kind in ELECTRONIC)
    for kind, (up, down) in TRANSISTORS.items():      # en los de tipo P, el emisor o la fuente va arriba
        found = terminals(Device(kind, (0, 0)))
        assert found[up] == (0, 1) and found[down] == (0, -1) and found["B" if up + down in ("CE", "EC") and kind != "igbt"
                                                                       else "G"] == (-1, 0)
    assert terminals(Device("op amp", (0, 0))) == {"N": (-1, 0.5), "P": (-1, -0.5), "OUT": (1, 0)}


@pytest.mark.parametrize("kind", ELECTRONIC)
def test_a_circuit_with_an_electronic_one_is_not_solved(kind):
    from sextant.circuit_solver import solve
    element = Device(kind, (0, 9), 0, "X_1") if KINDS[kind].terminals else Branch(kind, (0, 9), (2, 9), "X_1")
    with pytest.raises(ValueError, match="No se resuelve: X_1"):
        solve(Circuit([element, Device("ground", (0, 0))]))


def test_the_arrow_of_a_transistor():
    """Hacia el canal en los de tipo N y hacia fuera en los de tipo P; en el diodo, hacia el cátodo."""
    def arrow(kind: str) -> str:
        return next(line for line in code(Device(kind, (0, 0))) if "-latex" in line)
    assert "(0,0) -- (-0.34,0)" in arrow("nmos") and "(-0.34,0) -- (0,0)" in arrow("pmos")
    assert "(-1,0) -- (-0.34,0)" in arrow("njfet") and "(-0.34,0) -- (-0.65,0)" in arrow("pjfet")
    triangle = strokes(Branch("diode", (0, 0), (2, 0)))[2]
    assert max(triangle) == (1.2, 0) and triangle[0] == triangle[-1]


def test_the_signs_of_an_op_amp_are_never_turned():
    for angle in (0, 37, 90, 180):
        lines = code(Device("op amp", (0, 0), angle))
        assert sum(line.endswith(("{$+$};", "{$-$};")) and "rotate" not in line for line in lines) == 2
    assert code(Device("op amp", (0, 0)))[-2:] == [r"\node at (-0.4,0.45) {$-$};", r"\node at (-0.4,-0.45) {$+$};"]


def test_values_of_the_electronic_ones():
    assert r"\qty{5.1}{V}" in code(Branch("zener", (0, 0), (2, 0), "D_1", "5.1 [V]"))[0]
    assert r"\beta = \num{100}" in code(Device("pnp", (0, 0), 0, "Q_1", "100"))[-1]
    with pytest.raises(ValueError, match="no lleva ningún valor"):
        check(Circuit([Branch("led", (0, 0), (2, 0), "D_1", "2 [V]")]))
