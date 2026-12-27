"""Archivos .sxc: un circuito vuelve idéntico, y uno dañado o más nuevo ni se abre ni se pisa."""

import asyncio
import json
import math
import os

import pytest
from conftest import wait_until
from textual.widgets import Input, Static, TextArea

from sextant import recovery
from sextant.circuit_file import FORMAT, circuit_path, circuit_text, parse_circuit, read_circuit, write_circuit
from sextant.circuits import KINDS, Branch, Circuit, Device, nodes, terminals
from sextant.tui.app import SextantApp
from sextant.tui.dialogs import Dialog

R = Branch("resistor", (0, 0), (3, 0), "R_1", "10 [Ω]")
SOURCE = Branch("voltage source", (0, 0), (0, 3), "V_1", "12 [V]")
ONE = Circuit([R])


def every_kind() -> Circuit:
    """Todos los tipos de elemento, con todos sus campos distintos del valor por defecto."""
    elements = []
    for k, (kind, row) in enumerate(KINDS.items()):
        if row.terminals:
            elements += [Device(kind, (k, 0.5), 37.5, f"Q{k}", "100", True, "2", 20.5, "50 [mH]", "20 [mH]", True, True),
                         Device(kind, (k, -4))]
        else:
            elements += [Branch(kind, (k, 0.1 + 0.2), (k, 1 / 3), f"X_{k}", "230∠30° [V]", "U_ñ", "I_1", True, True,
                                True, "value", True, "closed", "U_x", "2 [V]", "3 [A]"), Branch(kind, (0, -k), (3, -k))]
    for element in elements[::2]:         # que no se quede fuera ningún campo nuevo
        plain = type(element)("", *element[1:3])
        assert all(a != b for a, b in zip(element[3:], plain[3:])), element
    return Circuit([*elements, Branch("wire", f"Q{list(KINDS).index('npn')}.C", (0, 0))], "american", "european")


# --- El archivo ---

def test_every_kind_of_element_comes_back_the_same(tmp_path):
    circuit = every_kind()
    assert {e.kind for e in circuit.elements} == set(KINDS)
    path = write_circuit(tmp_path / "todo", circuit)
    assert path.name == "todo.sxc" and read_circuit(path) == circuit
    write_circuit(path, read_circuit(path))
    assert read_circuit(path) == circuit


def test_one_element_per_line_and_only_what_matters():
    lines = circuit_text(ONE).splitlines()
    assert lines[1] == '"sextant_circuit": 1,'
    assert lines[6] == '{"kind": "resistor", "start": [0, 0], "end": [3, 0], "name": "R_1", "value": "10 [Ω]"}'
    assert parse_circuit(circuit_text(Circuit([]))) == Circuit([])


def test_a_circuit_with_errors_is_saved_too(tmp_path):
    twice = Circuit([R, R])
    assert read_circuit(write_circuit(tmp_path / "a.sxc", twice)) == twice


def test_notepad_and_extension(tmp_path):
    path = tmp_path / "a.sxc"
    path.write_bytes(b"\xef\xbb\xbf" + circuit_text(ONE).replace("\n", "\r\n").encode())
    assert read_circuit(path) == ONE
    assert circuit_path("filtro.v2").name == "filtro.v2.sxc"


def changed(**fields) -> str:
    """Un archivo bueno con algún campo de su único elemento cambiado."""
    data = json.loads(circuit_text(ONE))
    data["elements"][0] |= fields
    return json.dumps(data)


GOOD = circuit_text(ONE)
DAMAGED = {
    "empty": "", "cut": GOOD[:-20], "sheet": "a = 1\n", "other json": "[1, 2]", "nested": "[" * 100_000,
    "no version": GOOD.replace("sextant_circuit", "x"), "text version": GOOD.replace(": 1,", ': "1",'),
    "true version": GOOD.replace(": 1,", ": true,"), "no elements": '{"sextant_circuit": 1}',
    "style": GOOD.replace("european", "klingon"), "element": GOOD.replace('{"kind"', '7, {"kind"'),
    "no end": GOOD.replace('"end": [3, 0], ', ""), "field": changed(color="red"), "nan": changed(start=[0, float("nan")]),
    "infinite": changed(start=[0, float("inf")]), "far": changed(end=[1e300, 0]), "three": changed(end=[1, 2, 3]),
    "point": changed(end=[True, 0]), "name": changed(name=3), "flag": changed(voltage_arrow="yes"),
    "label": changed(label="x"), "device": changed(kind="ground"), "unknown": changed(kind="flux capacitor"),
    "list": changed(label=[]),
}


@pytest.mark.parametrize("name", DAMAGED)
def test_damaged_files_have_a_clear_error(name):
    with pytest.raises(ValueError, match="dañado|no conoce"):
        parse_circuit(DAMAGED[name])


def test_a_newer_format_is_not_opened():
    with pytest.raises(ValueError, match=f"formato {FORMAT + 1}, de un Sextant más nuevo"):
        parse_circuit(GOOD.replace(": 1,", f": {FORMAT + 1},"))


# --- En el editor ---

def run(steps, path=None, tool="circuits"):
    async def test():
        app = SextantApp(tool, None if path is None else str(path))
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            await steps(app, pilot)
    asyncio.run(test())


def message(app) -> str:
    return str(app.get_screen("circuits").query_one("#circuit-message", Static).render())


async def answer(pilot, app, key: str) -> None:
    await wait_until(pilot, lambda: isinstance(app.screen, Dialog) and app.screen.focused)
    dialog = app.screen
    dialog.query_one(f"#{key}").press()
    await wait_until(pilot, lambda: app.screen is not dialog)
    await pilot.pause()


async def write_name(pilot, app, name) -> None:
    app.screen.query_one("#circuit-file", Input).value = str(name)
    await pilot.press("enter")
    await pilot.pause()


async def draw_resistor(pilot) -> None:
    await pilot.press("r", "enter", "escape")


def copies() -> list:
    return sorted(recovery.folder(circuits=True).glob("*.json"))


def test_save_and_open(tmp_path):
    async def steps(app, pilot):
        screen = app.screen
        await draw_resistor(pilot)
        assert screen.changed and len(copies()) == 1
        await pilot.press("ctrl+s")
        await write_name(pilot, app, tmp_path / "uno")
        assert not screen.changed and not copies() and "Guardado" in message(app)
        assert read_circuit(tmp_path / "uno.sxc") == screen.circuit
        await pilot.press("tab", "x", "ctrl+s")            # ya tiene nombre: no pregunta
        await pilot.pause()
        assert read_circuit(tmp_path / "uno.sxc").elements[0].start == (1, 0)
        write_circuit(tmp_path / "dos.sxc", Circuit([SOURCE]))
        await pilot.press("backspace", "ctrl+o")
        await write_name(pilot, app, tmp_path / "dos")
        await answer(pilot, app, "cancel")
        assert screen.circuit.elements == [] and screen.path.name == "uno.sxc"
        await pilot.press("enter")
        await answer(pilot, app, "discard")
        assert screen.circuit == Circuit([SOURCE]) and screen.path.name == "dos.sxc" and not copies()
        await pilot.press("ctrl+z")
        assert "nada que deshacer" in message(app)
    run(steps)


@pytest.mark.parametrize("text", [GOOD[:-20], GOOD.replace(": 1,", ": 99,")], ids=["damaged", "newer"])
@pytest.mark.parametrize("from_terminal", [False, True])
def test_a_file_that_cannot_be_opened_is_never_overwritten(tmp_path, text, from_terminal):
    path = tmp_path / "malo.sxc"
    path.write_text(text, encoding="utf-8")

    async def steps(app, pilot):
        screen = app.screen
        if not from_terminal:
            await pilot.press("ctrl+o")
            await write_name(pilot, app, path)
            await pilot.press("escape")
        else:
            assert "No se ha abierto" in message(app)
        assert screen.path is None and screen.circuit.elements == []
        await draw_resistor(pilot)
        await pilot.press("ctrl+s")                         # pide un nombre, y no propone el del dañado
        assert screen.asking == "save" and "malo" not in screen.query_one("#circuit-file", Input).value
        await write_name(pilot, app, path)
        await answer(pilot, app, "other")
        assert path.read_text(encoding="utf-8") == text
        await pilot.press("escape")
        screen.drop_copy()
    run(steps, path if from_terminal else None)


def test_a_file_changed_outside_is_not_overwritten_without_asking(tmp_path):
    path = write_circuit(tmp_path / "a.sxc", ONE)

    async def steps(app, pilot):
        screen = app.screen
        assert screen.circuit == ONE
        path.write_text("otra cosa", encoding="utf-8")
        await pilot.press("tab", "x", "ctrl+s")
        await wait_until(pilot, lambda: isinstance(app.screen, Dialog))
        assert "ha cambiado" in str(app.screen.query_one("#dialog-title").render())
        assert path.read_text(encoding="utf-8") == "otra cosa"
        await answer(pilot, app, "overwrite")
        assert read_circuit(path) == screen.circuit
    run(steps, path)


def test_opening_every_kind_of_element_changes_nothing(tmp_path):
    """Un "Q1.C" pasa a ser su punto, pero abrir un archivo no es cambiarlo."""
    path = write_circuit(tmp_path / "todo.sxc", every_kind())
    before = path.read_bytes()

    async def steps(app, pilot):
        screen = app.screen
        assert len(screen.circuit.elements) == len(every_kind().elements) and not screen.changed
        assert "●" not in str(screen.query_one("#circuit-body").border_title) and not copies()
        app.export_screenshot()
        await pilot.press("tab", "escape", "f")
        assert not screen.changed and not copies()
    run(steps, path)
    assert path.read_bytes() == before


def test_a_terminal_that_does_not_exist_is_said(tmp_path):
    path = write_circuit(tmp_path / "a.sxc", Circuit([Branch("wire", (0, 0), "Q9.C")]))

    async def steps(app, pilot):
        assert "No se ha abierto" in message(app) and "Q9" in message(app) and app.screen.path is None
    run(steps, path)


def test_a_turned_transistor_stays_connected(tmp_path):
    """Un NPN a 37° con un cable en cada terminal: guardar, abrir, mover, guardar y volver a abrir."""
    q = Device("npn", (0, 0), 37, "Q1")
    start = Circuit([q, Branch("wire", "Q1.C", (0, 5)), Branch("wire", (-4, 0), "Q1.B"), Branch("wire", "Q1.E", (3, -3)),
                     Branch("resistor", (0, 5), (3, 5), "R_1"), Branch("resistor", (-6, 0), (-4, 0), "R_2"),
                     Branch("resistor", (3, -3), (5, -3), "R_3")])
    path = write_circuit(tmp_path / "q.sxc", start)

    def connected(circuit: Circuit) -> list[bool]:
        """Si cada terminal de Q1 está en el mismo nudo que su resistencia."""
        spots = terminals(next(e for e in circuit.elements if e.name == "Q1"))
        ends = {e.name: (e.start, e.end) for e in circuit.elements if e.kind == "resistor"}
        near = lambda point, group: any(math.dist(point, other) < 1e-6 for other in group)
        return [any(near(spots[name], group) and near(end, group) for group in nodes(circuit))
                for name, end in (("C", ends["R_1"][0]), ("B", ends["R_2"][1]), ("E", ends["R_3"][0]))]

    assert connected(start) == [True] * 3

    def session(*keys):
        async def steps(app, pilot):
            screen = app.screen
            assert not screen.changed and connected(screen.circuit) == [True] * 3
            await pilot.press("tab")
            assert screen.circuit.elements[screen.picked].name == "Q1"
            await pilot.press(*keys)
            assert screen.changed and connected(screen.circuit) == [True] * 3
            await pilot.press("ctrl+s")
            assert not screen.changed
        run(steps, path)
        assert connected(read_circuit(path)) == [True] * 3

    session("m", "right", "down", "enter")
    session("m", *["left"] * 5, "up", "enter")
    session("g")
    assert read_circuit(path).elements[0].angle == 127


def test_a_new_name_from_the_terminal(tmp_path):
    async def steps(app, pilot):
        await draw_resistor(pilot)
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert len(read_circuit(tmp_path / "nuevo.sxc").elements) == 1
    run(steps, tmp_path / "nuevo.sxc")


def test_save_errors_are_said(tmp_path):
    async def steps(app, pilot):
        await draw_resistor(pilot)
        await pilot.press("ctrl+s")
        await write_name(pilot, app, tmp_path / "no_existe" / "a.sxc")
        assert "No se pudo guardar" in message(app) and app.screen.changed and copies()
        app.screen.drop_copy()
    run(steps)


@pytest.mark.parametrize("choice", ["cancel", "discard", "save"])
def test_quit_with_changes_asks(tmp_path, choice):
    path = write_circuit(tmp_path / "a.sxc", ONE)

    async def steps(app, pilot):
        await pilot.press("tab", "x", "escape", "escape")   # de vuelta en la Hoja
        assert app.screen is app.default_screen
        await pilot.press("ctrl+q")
        await answer(pilot, app, choice)
        await wait_until(pilot, lambda: app._exit == (choice != "cancel"))
        assert (read_circuit(path) == ONE) == (choice != "save")
        assert bool(copies()) == (choice == "cancel")
        app.get_screen("circuits").drop_copy()
    run(steps, path)


def test_quit_asks_for_the_circuit_and_for_the_sheet(tmp_path):
    async def steps(app, pilot):
        await draw_resistor(pilot)
        await pilot.press("escape")
        app.query_one(TextArea).load_text("a = 1")
        await pilot.press("ctrl+q")
        await answer(pilot, app, "save")                    # sin nombre: lo pide y después sigue saliendo
        await write_name(pilot, app, tmp_path / "a.sxc")
        await answer(pilot, app, "discard")
        await wait_until(pilot, lambda: app._exit)
        assert len(read_circuit(tmp_path / "a.sxc").elements) == 1
    run(steps)


# --- Copia de recuperación ---

def leave_copy(circuit: Circuit, path=None, saved: str = "") -> None:
    lock = recovery.new_lock(circuits=True)
    recovery.write_copy(lock, path, circuit_text(circuit), saved)
    recovery.release(lock)


def test_recover_a_circuit(tmp_path):
    path = write_circuit(tmp_path / "a.sxc", ONE)
    leave_copy(Circuit([R, SOURCE]), path, circuit_text(ONE))
    assert recovery.find_copies() == []                     # un Sextant sin editor no la ve como hoja

    async def steps(app, pilot):
        await wait_until(pilot, lambda: isinstance(app.screen, Dialog))
        assert "2 elementos: R_1, V_1" in str(app.screen.query_one("#dialog-text").render())
        await answer(pilot, app, "recover")
        screen = app.screen
        assert screen.circuit == Circuit([R, SOURCE]) and screen.changed and copies()
        assert read_circuit(path) == ONE                    # el archivo no se toca
        await pilot.press("ctrl+s")
        await pilot.pause()
        assert read_circuit(path) == Circuit([R, SOURCE]) and not copies()
    run(steps, tool="")


def test_recovered_circuit_does_not_overwrite_a_newer_file(tmp_path):
    path = write_circuit(tmp_path / "a.sxc", Circuit([SOURCE]))
    leave_copy(Circuit([R, SOURCE]), path, circuit_text(ONE))

    async def steps(app, pilot):
        await wait_until(pilot, lambda: isinstance(app.screen, Dialog))
        assert "ha cambiado después de esta copia" in str(app.screen.query_one("#dialog-text").render())
        await answer(pilot, app, "recover")
        await pilot.press("ctrl+s")
        await answer(pilot, app, "other")
        assert read_circuit(path) == Circuit([SOURCE])
        app.screen.drop_copy()
    run(steps, path)


@pytest.mark.parametrize("choice, left", [("discard", 0), ("later", 1)])
def test_discard_or_leave_the_copy(choice, left):
    leave_copy(ONE)

    async def steps(app, pilot):
        await answer(pilot, app, choice)
        assert len(copies()) == left
    run(steps, tool="")


def test_a_sheet_and_a_circuit_are_offered_one_after_the_other():
    lock = recovery.new_lock()
    recovery.write_copy(lock, None, "a = 1", "")
    recovery.release(lock)
    leave_copy(ONE)

    async def steps(app, pilot):
        await answer(pilot, app, "recover")
        assert app.query_one(TextArea).text == "a = 1"
        await answer(pilot, app, "recover")
        assert app.screen.circuit == ONE
        app.screen.drop_copy()
        app.query_one("SheetTab").drop_copy()
    run(steps, tool="")


def test_a_newer_copy_stays_where_it_is():
    lock = recovery.new_lock(circuits=True)
    recovery.write_copy(lock, None, GOOD.replace(": 1,", ": 99,"), "")
    recovery.release(lock)

    async def steps(app, pilot):
        await answer(pilot, app, "recover")
        assert "más nuevo" in message(app) and len(copies()) == 1 and app.screen.lock is None
    run(steps, tool="")


@pytest.mark.skipif(os.name == "nt", reason="en Windows se bloquea de otra manera")
def test_without_a_place_for_the_copy_you_can_go_on():
    folder = recovery.folder(circuits=True)
    folder.parent.mkdir(parents=True)
    folder.write_text("aquí no cabe una carpeta", encoding="utf-8")

    async def steps(app, pilot):
        await draw_resistor(pilot)
        assert "sin copia de recuperación" in str(app.screen.query_one("#circuit-body").border_title)
        assert len(app.screen.circuit.elements) == 1
    run(steps)
