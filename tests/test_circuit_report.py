"""El texto de la solución de un circuito y la pantalla que la enseña (Ctrl+R en el editor)."""

import asyncio
from pathlib import Path

import pytest
from textual.widgets import Input, Static

from sextant.circuit_file import read_circuit
from sextant.circuit_report import polar_text, real_text, rect_text, results, steps
from sextant.circuit_solver import solve
from sextant.circuits import Branch, Circuit, Device, circuit_latex
from sextant.tui.app import SextantApp
from sextant.tui.circuit_draw import View, draw, fit, number_nodes
from sextant.tui.circuit_results import CircuitResults
from sextant.tui.circuit_view import CircuitScreen
from sextant.tui.key_bar import KeyBar

EXAMPLES = Path(__file__).parent.parent / "examples"
PAIRS = {"two_meshes": "dos_mallas", "phasors": "fasores", "thevenin": "thevenin", "three_phase": "trifasica"}
TWO_MESHES = read_circuit(EXAMPLES / "dos_mallas.sxc")
PHASORS = read_circuit(EXAMPLES / "fasores.sxc")


def lines_of(text: str) -> list[str]:
    return [" ".join(line.split()) for line in text.splitlines()]


def test_numbers():
    assert real_text(0.0123, "A") == "12.3 mA" and real_text(-1500, "W") == "-1.5 kW" and real_text(0, "V") == "0 V"
    assert real_text(999.9999, "V") == "1 kV"
    assert rect_text(3 - 4j, "Ω") == "(3 - 4j) Ω" and rect_text(1e-14 + 2j, "Ω") == "2j Ω"
    assert polar_text(3 + 4j, "V") == "5 ∠ 53.13° V" and polar_text(0, "V") == "0 ∠ 0.00° V"


def test_dc_results():
    text = lines_of(results(solve(TWO_MESHES), 100))
    assert text[0] == "Corriente continua" and "V(2) 5.7143 V R₁, R₃, R₂" in text      # 40/7 V
    assert "V₂ · fuente de tensión continua · + en el nudo 3, − en el 0 · I positiva si sale por el +" in text
    assert "P = 3.5714 W absorbe" in text and "P = -21.429 W cede" in text and "P 21.429 W 21.429 W 0 W" in text
    assert not any("∠" in line or line.startswith(("S =", "Q ")) for line in text)


def test_ac_results():
    text = lines_of(results(solve(PHASORS)))
    assert text[0] == "Corriente alterna · valores eficaces · f = 50 Hz · ω = 314.16 rad/s"
    assert "I = (6.6332 - 3.1938j) A = 7.362 ∠ -25.71° A" in text
    assert "Q = -1.6619 kVAr cede" in text and "Q = 2.3965 kVAr absorbe" in text and "P = 0 W ni absorbe ni cede" in text
    assert "Q 2.3965 kVAr 2.3965 kVAr 0 VAr" in text


def test_steps_go_in_order():
    text = lines_of(steps(solve(PHASORS)))
    titles = [line for line in text if line[:2] in ("1.", "2.", "3.", "4.")]
    assert titles == ["1. CORRIENTES DE CADA NUDO", "2. ECUACIONES QUE AÑADEN LAS FUENTES DE TENSIÓN", "3. SISTEMA", "4. SOLUCIÓN"]
    assert text.index("−I(V₁) + Y(R₁)·(V(1) − V(2)) + Y(C₁)·V(1) = 0") < text.index("V₁: V(1) = 230 V")
    assert "Y(R₁)·(V(2) − V(1)) + Y(L₁)·V(2) = 0" in text
    assert "Z(L₁) = jωL = 15.708j Ω Y(L₁) = 1/Z = -63.662j mS" in text
    assert "I(V₁) la corriente de V₁, del nudo 0 al 1 por dentro del elemento" in text
    assert "V(1) V(2) I(V₁)" in text and "0.1+0.03142j -0.1 -1 = 0" in text


def test_steps_of_dependent_sources_and_windings():
    loop = [Branch("ac voltage source", (0, 0), (0, 3), "V_1", "10 [V]"), Branch("wire", (0, 3), (3, 3)),
            Branch("resistor", (3, 3), (3, 0), "R_1", "5 [Ω]", voltage="U_x", current="I_x"), Branch("wire", (0, 0), (3, 0)),
            Branch("resistor", (9, 3), (9, 0), "R_2", "4 [Ω]"), Branch("wire", (6, 3), (9, 3)), Branch("wire", (3, 0), (6, 0)),
            Branch("wire", (6, 0), (9, 0)), Device("ground", (0, 0))]

    def equations(kind, gain, control):
        return lines_of(steps(solve(Circuit([*loop, Branch(kind, (6, 0), (6, 3), "F_1", gain, control=control)]))))

    assert "I(F₁) = 3·Y(R₁)·V(1)" in equations("current-controlled current source", "3", "I_x")
    assert "I(F₁) = 3 S·V(1)" in equations("voltage-controlled current source", "3 [S]", "U_x")
    assert "F₁: V(2) = 3·V(1)" in equations("voltage-controlled voltage source", "3", "U_x")
    assert "F₁: V(2) = 3 Ω·Y(R₁)·V(1)" in equations("current-controlled voltage source", "3 [Ω]", "I_x")


@pytest.mark.parametrize("english, spanish", PAIRS.items())
def test_example_circuits(english, spanish):
    circuit = read_circuit(EXAMPLES / f"{spanish}.sxc")
    assert read_circuit(EXAMPLES / "en" / f"{english}.sxc") == circuit
    assert "✓" in results(solve(circuit)) and circuit_latex(circuit)
    assert len(list(EXAMPLES.glob("*.sxc"))) == len(PAIRS) == len(list((EXAMPLES / "en").glob("*.sxc")))


def test_every_node_is_numbered_on_the_drawing():
    nodes = [node.points for node in solve(PHASORS).nodes]
    for columns, rows in ((60, 40), (76, 6), (30, 12)):
        view = View(*fit(PHASORS, columns, rows), columns, rows)
        cells = draw(PHASORS, view, {"data": 1, "active": 2, "faint": 3, "dim": 4, "error": 5})
        number_nodes(cells, view, nodes, 2)
        text = "\n".join("".join(map(chr, row)) for row in cells.chars)
        assert all(text.count(f"({n})") == 1 for n in range(len(nodes))), text


# --- La pantalla ---

def run(circuit: Circuit, steps_, size=(140, 40)):
    async def test():
        app = SextantApp("circuits")
        async with app.run_test(size=size) as pilot:
            await pilot.pause()
            editor = app.screen
            editor.load(circuit, None)
            await pilot.pause()
            try:
                await pilot.press("ctrl+r")
                await pilot.pause()
                await steps_(app, editor, pilot)
            finally:
                editor.drop_copy()
    asyncio.run(test())


def report(app) -> str:
    return str(app.screen.query_one("#report", Static).render())


def test_ctrl_r_shows_results_and_steps():
    async def steps_(app, editor, pilot):
        assert isinstance(app.screen, CircuitResults) and "TENSIONES DE LOS NUDOS" in report(app)
        assert not app.screen.query_one("#frequency").has_class("visible")      # en continua no hace falta
        await pilot.press("p")
        assert "3. SISTEMA" in report(app)
        await pilot.press("p")
        assert "BALANCE DE POTENCIAS" in report(app)
        await pilot.press("escape")
        assert app.screen is editor and editor.circuit == TWO_MESHES
    run(TWO_MESHES, steps_)


@pytest.mark.parametrize("size", [(80, 24), (140, 40)])
def test_frequency_boxes_fill_each_other(size):
    async def steps_(app, editor, pilot):
        f, w = app.screen.query_one("#f", Input), app.screen.query_one("#w", Input)
        assert "Falta la frecuencia" in report(app) and f.has_focus
        await pilot.press(*"50")
        assert w.value == "314.16" and editor.circuit.frequency == ""
        await pilot.press("enter")
        assert "f = 50 Hz" in report(app) and editor.circuit.frequency == "50 [Hz]" and editor.changed
        await pilot.press("f", "tab")
        w.value = ""
        await pilot.press(*"100")
        assert f.value == "15.915"
        await pilot.press("enter")
        assert "ω = 100 rad/s" in report(app) and editor.circuit.frequency == "100 [rad/s]"
        await pilot.press("f")            # vuelve a la casilla que se escribió
        assert w.has_focus
        w.value = "50 [Hz]"
        await pilot.pause()
        await pilot.press("enter")
        assert "va en la casilla de f" in report(app) and editor.circuit.frequency == "100 [rad/s]"
        await pilot.press("escape")
        await pilot.pause()
        assert app.screen is editor
        await pilot.press("ctrl+z")
        assert editor.circuit.frequency == "50 [Hz]"
    run(PHASORS._replace(frequency=""), steps_, size)


def test_errors_stay_in_the_editor():
    async def steps_(app, editor, pilot):
        assert isinstance(app.screen, CircuitScreen)
        assert "No se ha resuelto: Falta la tierra" in str(editor.query_one("#circuit-message", Static).render())
    run(Circuit([e for e in TWO_MESHES.elements if e.kind != "ground"]), steps_)


def test_the_foot_solves_with_a_click():
    async def steps_(app, editor, pilot):
        await pilot.press("escape")
        assert ("^r", "Resolver", "screen.solve") in editor.query_one("#circuit-keys", KeyBar).keys
        await pilot.click("#circuit-keys", offset=(2, 0))
        await pilot.pause()
        assert isinstance(app.screen, CircuitResults)
        await pilot.click(app.screen.query_one(KeyBar), offset=(2, 0))      # «p Pasos»
        await pilot.pause()
        assert "3. SISTEMA" in report(app)
    run(TWO_MESHES, steps_)


@pytest.mark.parametrize("columns", [80, 100, 130, 153, 200])
@pytest.mark.parametrize("circuit", [TWO_MESHES, PHASORS])
def test_the_text_fits_without_scrolling_sideways(columns, circuit):
    async def steps_(app, editor, pilot):
        await pilot.pause()
        area = app.screen.query_one("ReportArea")
        assert area.max_scroll_x == 0
        assert " ".join(report(app).split()).count("I positiva si sale por el +") == len(
            [e for e in circuit.elements if "source" in e.kind])
        await pilot.press("p")
        await pilot.pause()
        assert area.max_scroll_x == 0
    run(circuit, steps_, (columns, 40))


def test_long_lines_are_folded():
    solution = solve(TWO_MESHES)
    for width in (30, 60, 72, 85):
        assert max(map(len, results(solution, width).splitlines())) <= width
        assert results(solution, width).replace("·", "").split() == results(solution, 200).replace("·", "").split()
    assert "V₁ · fuente de tensión continua · + en el nudo 1, − en el 0\n    I positiva si sale por el +" in results(solution, 72)
