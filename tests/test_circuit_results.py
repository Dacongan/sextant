"""La pantalla de resultados: Thévenin, incógnita, valores sobre el dibujo, la Hoja y el .tex."""

import asyncio
import re
import shutil
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np
import pytest
from conftest import wait_until
from test_circuit_report import EXAMPLES, PHASORS, TWO_MESHES, report, run
from test_circuit_sheet import RESONANT
from test_circuit_solver import GROUND, ac, dc, down, solved, wire
from test_circuit_thevenin import divider
from textual.widgets import Input, Static

from sextant.circuit_file import circuit_text, parse_circuit, read_circuit
from sextant.circuit_report import as_text, real_text
from sextant.circuit_report_latex import report_file
from sextant.circuit_solver import solve
from sextant.circuit_thevenin import equivalents, killed, thevenin, thevenin_blocks, with_terminals
from sextant.circuit_unknown import answer_blocks, solve_circuit, unknown_blocks
from sextant.circuits import Branch, Circuit, check, circuit_latex, datum_text, read_datum
from sextant.tui import faults
from sextant.tui.circuit_draw import View, draw, fit, write_values
from sextant.tui.circuit_properties import CircuitProperties
from sextant.tui.circuit_results import CircuitResults, on_drawing


def message(app) -> str:
    return str(app.screen.query_one("#message", Static).render())


def drawing(app, name: str = "circuit") -> str:
    """Lo que se lee en un dibujo."""
    cells = app.screen.query_one(f"#{name}").cells
    return "\n".join("".join(map(chr, row)) for row in cells.chars)


# --- El modelo: un dato junto al nombre ---

def test_datum_is_written_next_to_the_name():
    assert read_datum("U_R = 12 [V]") == ("U_R", "12 [V]") and read_datum(" U_R ") == ("U_R", "")
    assert datum_text("U_R", "12 [V]") == "U_R = 12 [V]" and datum_text("U_R", "") == "U_R"
    circuit = divider(u="4 [V]")
    assert parse_circuit(circuit_text(circuit)) == circuit
    code = circuit_latex(circuit)
    assert "R_{2} = {?}" in code and "U_{2} = \\qty{4}{V}" in code


@pytest.mark.parametrize("element, text", [
    (Branch("resistor", (0, 0), (3, 0), "R_1", "2 [Ω]", voltage="U", voltage_value="4 [A]"), "tiene que llevar una unidad de"),
    (Branch("resistor", (0, 0), (3, 0), "R_1", "2 [Ω]", voltage_value="4 [V]"), "le falta el nombre, como en U_R = 12"),
    (Branch("wire", (0, 0), (3, 0), current="I", current_value="4 [A]"), "un cable no lleva datos"),
    (Branch("fuse", (0, 0), (3, 0), "F_1", "?"), "su valor no puede ser la incógnita")])
def test_wrong_data(element, text):
    with pytest.raises(ValueError, match=text):
        check(Circuit([element]))


def test_a_plain_number_has_no_prefix():
    assert real_text(0.6, "") == "0.6" and real_text(0.6, "V") == "600 mV" and real_text(1500, "") == "1500"


# --- Los textos ---

def test_thevenin_steps():
    text = " ".join(as_text(thevenin_blocks(thevenin(solve(TWO_MESHES), "R_3"))).split())
    for piece in ("La carga es R₃, y se quita", "V_th = 6.6667 V I_N = 10 A R_th = 666.67 mΩ", "1. CIRCUITO SIN LA CARGA",
                  "2. TENSIÓN EN VACÍO", "V_th = V(2) = 6.6667 V", "3. RESISTENCIA EQUIVALENTE", "I(A–B) = 1 A",
                  "R_th = V(2) / 1 A = 666.67 mΩ", "I_N = V_th / R_th = 10 A", "5. COMPROBACIÓN CON LA CARGA",
                  "V = 5.7143 V en el circuito entero V = V_th − R_th·I = 5.7143 V con el equivalente"):
        assert piece in text, piece


def test_steps_when_one_of_them_does_not_exist():
    source = solved(Branch("current source", (0, 0), (0, 3), "I_1", "2 [A]"), down("resistor", 3, "R_1", "5 [Ω]"),
                    *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
    text = " ".join(as_text(thevenin_blocks(thevenin(source, "R_1"))).split())
    assert "V_th = no existe I_N = 2 A R_th = infinita" in text and "2. CORRIENTE DE CORTOCIRCUITO" in text
    assert "No hay equivalente de Thévenin" in text and "I = I_N = 2 A con el equivalente" in text
    ideal = solved(dc("10"), down("resistor", 3, "R_1", "5 [Ω]"), *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
    text = " ".join(as_text(thevenin_blocks(thevenin(ideal, "R_1"))).split())
    assert "I_N = no existe R_th = 0 Ω" in text and "No hay equivalente de Norton" in text


def test_unknown_steps():
    answer = solve_circuit(RESONANT)
    text = " ".join(as_text(answer_blocks(RESONANT, answer.unknown) + unknown_blocks(RESONANT, answer.unknown)).split())
    for piece in ("L₁ = 49.274 mH solución 1 L₁ = 153.37 mH solución 2", "I₁ = 1·I(L₁)", "V(L₁) = Z·I(L₁) Z = jX",
                  "−0.0013408·X² + 0.085355·X − 1 = 0", "X = 15.48 Ω L = X/ω = 49.274 mH", "Las dos valen"):
        assert piece in text, piece


def test_the_difference_with_a_rounded_datum_is_shown():
    from test_circuit_thevenin import rl
    circuit = rl("?", "50 [mH]", voltage_value="120∠-58.6° [V]")
    text = as_text(answer_blocks(circuit, solve_circuit(circuit).unknown))
    assert "una diferencia de 87.507 mV, que cabe" in " ".join(text.split())


# --- Los dibujos ---

@pytest.mark.parametrize("circuit, load", [(TWO_MESHES, "R_3"), (TWO_MESHES, "2, 0"), (PHASORS, "R_1"), (PHASORS, "C_1")])
def test_every_drawing_is_a_valid_circuit(circuit, load):
    found = thevenin(solve(circuit), load)
    for drawn in (with_terminals(found.base, found.ends), with_terminals(killed(found.base), found.ends), *equivalents(found)):
        check(drawn)
        assert [e.name for e in drawn.elements if e.kind == "terminal"] == ["A", "B"]


def test_the_equivalents_solve_to_the_same():
    """Los circuitos dibujados, con la carga puesta entre sus terminales, dan lo mismo que el entero."""
    whole = solve(PHASORS)
    expected = abs(whole.voltages[[p.label for p in whole.parts].index("R_1")])
    for drawn in equivalents(thevenin(whole, "R_1")):
        loaded = drawn._replace(elements=[*drawn.elements, Branch("resistor", (4, 3), (4, 0), "R_L", "10 [Ω]"), GROUND])
        assert abs(solve(loaded).voltages[-1]) == pytest.approx(expected, rel=1e-3)


def test_values_on_the_drawing():
    """En continua, la flecha va en el sentido de verdad: I₂ sale negativa y su flecha se da la vuelta."""
    solution = solve(TWO_MESHES)
    names = [e.name for e in TWO_MESHES.elements]
    currents = {names[k]: (mark, text.strip()) for k, text, mark in on_drawing(solution, "currents")}
    voltages = {names[k]: (mark, text.strip()) for k, text, mark in on_drawing(solution, "voltages")}
    assert currents == {"V_1": ("↑", "2.143 A"), "R_1": ("→", "2.143 A"), "R_2": ("→", "714.3 mA"), "R_3": ("↓", "1.429 A"),
                        "V_2": ("↓", "714.3 mA")}
    assert voltages["V_1"] == ("↓", "10 V") and voltages["R_1"] == ("→", "4.286 V") and voltages["V_2"] == ("↓", "5 V")
    assert ("↓", "12.35∠-57.5° A") in [(mark, text.strip()) for _, text, mark in on_drawing(solve(PHASORS), "currents")]


def test_a_long_name_at_the_edge_is_not_cut():
    """Al encajar, el nombre de la fuente de la izquierda perdía el principio: «= 50 mA»."""
    from sextant.tui.circuit_draw import View, draw, fit
    circuit = Circuit([Branch("current source", (0, 0), (0, 3), "I_N", "50 [mA]"), *wire((0, 3), (4, 3)), *wire((0, 0), (4, 0)),
                       down("resistor", 4, "R_L", "123.45 [kΩ]")])
    tones = dict.fromkeys(("data", "faint", "active", "error"), 0)
    for columns in range(40, 120, 7):
        cells = draw(circuit, View(*fit(circuit, columns, 30), columns, 30), tones)
        text = "".join(map(chr, cells.chars.flatten()))
        assert "I_N" in text and "R_L" in text and ("50 mA" in text) == ("I_N = 50 mA" in text), columns


# --- La pantalla ---

def test_thevenin_on_screen():
    async def steps_(app, editor, pilot):
        await pilot.press("t", *"R_9", "enter")
        assert "ningún elemento que se llame R_9" in message(app) and app.screen.asking == "load"
        app.screen.query_one("#box", Input).value = "R_3"
        await pilot.press("enter")
        await pilot.pause()
        assert "EQUIVALENTE ENTRE A Y B" in report(app) and message(app) == ""
        assert "A" in drawing(app) and "R₃" not in drawing(app) and "V_th" in drawing(app, "equivalent")
        await pilot.press("p")
        await pilot.pause()
        assert "BALANCE DE POTENCIAS" in report(app) and "R₃" in drawing(app)
        await pilot.press("p", "p")
        assert "EQUIVALENTE ENTRE A Y B" in report(app)
        await pilot.press("t", "escape")
        assert isinstance(app.screen, CircuitResults) and not app.screen.asking
    run(TWO_MESHES, steps_)


def test_the_chosen_element_is_the_load():
    async def test():
        from sextant.tui.app import SextantApp
        app = SextantApp("circuits")
        async with app.run_test(size=(140, 40)) as pilot:
            await pilot.pause()
            editor = app.screen
            editor.load(TWO_MESHES, None)
            editor.choose({[e.name for e in TWO_MESHES.elements].index("R_3")})
            await pilot.press("ctrl+r")
            await pilot.pause()
            await pilot.press("t", "enter")
            await pilot.pause()
            assert "La carga es R₃" in report(app)
            editor.drop_copy()
    asyncio.run(test())


def test_the_drawing_shows_nodes_voltages_and_currents():
    async def steps_(app, editor, pilot):
        assert "(2)" in drawing(app)
        await pilot.press("d")
        assert "↓ 5.714 V" in drawing(app) and "(2)" not in drawing(app)
        await pilot.press("d")
        assert "↓ 1.429 A" in drawing(app)
        await pilot.press("d")
        assert "(2)" in drawing(app)
    run(TWO_MESHES, steps_, (160, 45))


def test_what_does_not_fit_is_said():
    async def steps_(app, editor, pilot):
        await pilot.press("d", "d")
        title = str(app.screen.query_one("#drawing").border_subtitle)
        assert re.fullmatch(r"\d no caben", title), title
    run(PHASORS, steps_, (80, 24))


def test_both_solutions_on_screen():
    async def steps_(app, editor, pilot):
        assert "Lo que sigue es de la solución 1" in report(app) and "185.76" in report(app)
        await pilot.press("n")
        assert "Lo que sigue es de la solución 2" in report(app)
        await pilot.press("p")
        assert "CÓMO SE HALLA LA INCÓGNITA" in report(app)
    run(RESONANT, steps_)


def test_send_to_the_sheet_and_solve_there():
    async def steps_(app, editor, pilot):
        sheet = app.query_one("SheetTab").editor
        sheet.text = "R_1 = 7 [Ω]"
        await pilot.press("h")
        assert "✓ Enviado a la Hoja" in message(app)
        assert sheet.text.startswith('R_1 = 7 [Ω]\n\n"Circuito') and "R_1_2 = 2 [Ω]" in sheet.text
    run(TWO_MESHES, steps_)


def test_save_the_solution_in_latex(tmp_path):
    path = tmp_path / "informe.tex"

    async def steps_(app, editor, pilot):
        for overwrite in (False, True):
            await pilot.press("ctrl+e")
            await pilot.pause()
            await pilot.press("right", "enter")          # documento completo
            await pilot.pause()
            app.screen.query_one("#box", Input).value = str(path.with_suffix(""))
            await pilot.press("enter")
            await pilot.pause()
            if overwrite:
                assert path.read_text(encoding="utf-8") == "mío"     # no se toca sin preguntar
                await pilot.press("right", "enter")
                await pilot.pause()
            assert "✓ Guardado en" in message(app)
            assert "\\begin{document}" in path.read_text(encoding="utf-8")
            path.write_text("mío", encoding="utf-8")
    run(TWO_MESHES, steps_)


def test_properties_take_a_datum():
    async def test():
        from sextant.tui.app import SextantApp
        app = SextantApp("circuits")
        async with app.run_test(size=(140, 45)) as pilot:
            await pilot.pause()
            editor = app.screen
            editor.load(divider(r2="3 [Ω]"), None)
            editor.choose({2})
            editor.show()
            await pilot.pause()
            box = editor.query_one(CircuitProperties)
            box.query_one("#voltage", Input).value = "U_2 = 4 [V]"
            box.query_one("#value", Input).value = "?"
            assert box.apply() == ""
            await pilot.pause()
            assert editor.circuit.elements[2].voltage_value == "4 [V]" and editor.circuit.elements[2].value == "?"
            assert box.query_one("#voltage", Input).value == "U_2 = 4 [V]"
            box.query_one("#voltage", Input).value = "U_2 = 4 [A]"
            assert "tiene que llevar una unidad de" in box.apply()
            editor.drop_copy()
    asyncio.run(test())


# --- LaTeX ---

REPORTS = {
    "mallas": (TWO_MESHES, "R_3"), "fasores": (PHASORS, "R_1"), "dos-soluciones": (RESONANT, ""),
    "incognita": (divider(u="4 [V]"), "R_1"),
    "norton": (Circuit([Branch("current source", (0, 0), (0, 3), "I_1", "2 [A]"), down("resistor", 3, "R_1", "5 [Ω]"),
                        *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)), GROUND]), "R_1"),
    "dependiente": (Circuit([ac("230∠30°"), Branch("impedance", (0, 3), (3, 3), "Z_1", "2 + 1j [Ω]", voltage="U_x"),
                             Branch("voltage-controlled current source", (3, 0), (3, 3), "G_1", "0.5 [S]", control="U_x"),
                             down("impedance", 6, "Z_2", "3 - 4j [Ω]"), *wire((3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)),
                             GROUND]), "Z_2"),
}


@pytest.mark.skipif(shutil.which("pdflatex") is None, reason="hace falta LaTeX")
def test_every_report_compiles(tmp_path):
    running = []
    for name, (circuit, load) in REPORTS.items():
        answer = solve_circuit(circuit)
        found = thevenin(answer.solutions[0], load) if load else None
        (tmp_path / f"{name}.tex").write_text(report_file(circuit, answer, found, document=True), encoding="utf-8")
        running.append((name, subprocess.Popen(["pdflatex", "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error",
                                                f"{name}.tex"], cwd=tmp_path, stdout=subprocess.DEVNULL)))
    for name, process in running:
        log = tmp_path / f"{name}.log"
        assert process.wait(timeout=120) == 0, (name, log.read_text(errors="replace")[-1500:])
        assert "Overfull" not in log.read_text(errors="replace"), name


def test_a_fragment_says_what_it_needs():
    text = report_file(TWO_MESHES, solve_circuit(TWO_MESHES))
    assert "\\begin{document}" not in text and "%     \\usepackage{amsmath, siunitx, booktabs, graphicx, circuitikz}" in text
    assert "\\qty{5.7143}{V}" in text and text.count("\\begin{circuitikz}") == 1


def test_examples_have_a_thevenin():
    found = thevenin(solve(read_circuit(EXAMPLES / "thevenin.sxc")), "R_L")
    assert found.voltage == pytest.approx(6) and found.impedance == pytest.approx(4)


# --- Un fallo de Sextant no cierra la app ---

def broken(*args, **kwargs):
    raise ZeroDivisionError("division by zero")


BUG = "es un fallo de Sextant, no tuyo (ZeroDivisionError: division by zero). El circuito sigue abierto"


@pytest.mark.parametrize("target, keys, text", [
    ("sextant.tui.circuit_results.solve_circuit", ["f", "enter"], "No se ha resuelto: "),
    ("sextant.tui.circuit_results.thevenin", ["t", *"R_1", "enter"], ""),
    ("sextant.tui.circuit_results.steps", ["p"], "No se puede enseñar: "),
    ("sextant.tui.circuit_results.on_drawing", ["d"], "No se puede dibujar: "),
    ("sextant.circuit_sheet.sheet_lines", ["h"], "No se ha enviado a la Hoja: "),
    ("sextant.circuit_report_latex.report_file", ["ctrl+e", "enter", "enter"], "No se ha guardado: "),
])
def test_a_bug_in_the_results_is_a_message(monkeypatch, tmp_path, target, keys, text):
    monkeypatch.chdir(tmp_path)

    async def steps_(app, editor, pilot):
        monkeypatch.setattr(faults, "RERAISE", False)
        monkeypatch.setattr(target, broken)
        for key in keys:
            await pilot.press(key)
            await pilot.pause()
        shown = " ".join(message(app).split())
        assert shown == (text + BUG)
        assert isinstance(app.screen, CircuitResults) and editor.circuit == PHASORS and not list(tmp_path.iterdir())
        while app.screen is not editor:
            await pilot.press("escape")
            await pilot.pause()
    run(PHASORS, steps_)


@pytest.mark.parametrize("target, keys, text", [
    ("solve_circuit", ["ctrl+r"], "No se ha resuelto: "), ("circuit_latex", ["ctrl+e"], "No se pudo guardar: "),
    ("circuit_latex", ["ctrl+l"], "No se ha copiado: "), ("compile_pdf", ["p"], "No hay vista previa: ")])
def test_a_bug_in_the_editor_is_a_message(monkeypatch, target, keys, text):
    async def steps_(app, editor, pilot):
        await pilot.press("escape")
        await pilot.pause()
        monkeypatch.setattr(faults, "RERAISE", False)
        monkeypatch.setattr(f"sextant.tui.circuit_view.{target}", broken)
        await pilot.press(*keys)
        await wait_until(pilot, lambda: editor.note == (text + BUG, "error"), seen=lambda: editor.note)
        assert app.screen is editor and editor.circuit == PHASORS
    run(PHASORS, steps_)


def test_a_bug_is_still_an_error_in_the_tests(monkeypatch):
    """Los demás tests no pueden dar por buena una pantalla que solo dice que hay un fallo."""
    assert faults.RERAISE
    with pytest.raises(ZeroDivisionError):
        faults.safely(broken)

    async def steps_(app, editor, pilot):
        monkeypatch.setattr("sextant.tui.circuit_results.steps", broken)
        await pilot.press("p")
        await pilot.pause()
    with pytest.raises(ZeroDivisionError):
        run(PHASORS, steps_)


@pytest.mark.parametrize("name", ["fasores", "dos_mallas", "thevenin"])
@pytest.mark.parametrize("size", [(60, 20), (76, 26), (100, 40), (160, 60)])
def test_a_value_is_next_to_its_own_element(name, size):
    circuit = read_circuit(EXAMPLES / f"{name}.sxc")
    solution, view = solve(circuit), View(*fit(circuit, *size), *size)
    middles = {k: view.cell(((e.start[0] + e.end[0]) / 2, (e.start[1] + e.end[1]) / 2))
               for k, e in enumerate(circuit.elements) if isinstance(e, Branch) and e.kind != "wire"}
    for what in ("voltages", "currents"):
        empty = draw(circuit, view, defaultdict(int))
        for k, text, mark in on_drawing(solution, what):
            cells = draw(circuit, view, defaultdict(int))
            if write_values(cells, view, circuit, [(k, text, mark)], 1):
                continue
            rows, columns = np.nonzero((cells.chars != empty.chars) & (cells.chars != ord(" ")))
            near = {n: np.hypot(columns - x, 2 * (rows - y)).min() for n, (x, y) in middles.items()}
            assert min(near, key=near.get) == k, (name, size, what, text)


def test_a_value_with_no_room_of_its_own_is_left_out():
    """Con otro elemento pegado a cada lado, no se escribe donde parecería del vecino."""
    circuit = Circuit([Branch("resistor", (x / 2, 1), (x / 2, 0), f"R_{x}", "1 [Ω]") for x in range(5)])
    view = View(1, 0.5, 4, 40, 12)
    assert write_values(draw(circuit, view, defaultdict(int)), view, circuit, [(2, " 1 V", "↓")], 1) == 1
