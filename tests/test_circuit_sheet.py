"""Un circuito enviado a la Hoja: se resuelve allí y tiene que dar lo mismo."""

import random
from pathlib import Path

import pytest
from test_circuit_solver import GROUND, ac, dc, down, random_case, wire
from test_circuit_thevenin import divider, rl

from sextant.circuit_file import read_circuit
from sextant.circuit_sheet import code, sheet_lines
from sextant.circuit_unknown import solve_circuit
from sextant.circuits import KINDS, Branch, Circuit, Device, local
from sextant.latex import solve_if_needed
from sextant.solver import si_value

EXAMPLES = Path(__file__).parent.parent / "examples"
RESONANT = Circuit([ac("230"), Branch("resistor", (0, 3), (3, 3), "R_1", "10 [Ω]", current="I_1", current_value="12 [A]"),
                    Branch("capacitor", (3, 3), (6, 3), "C_1", "100 [µF]"), down("inductor", 6, "L_1", "?"),
                    *wire((6, 0), (0, 0)), GROUND], frequency="50 [Hz]")


def check(circuit: Circuit, n: int = 0, sheet: str = "") -> dict:
    """Resuelve la hoja enviada y compara todas las tensiones de los nudos. Devuelve sus valores en SI."""
    answer = solve_circuit(circuit)
    solution = answer.solutions[n]
    text = sheet_lines(circuit, answer, n, sheet)
    results, report = solve_if_needed(sheet + text, solve=True)
    assert not [r.error for r in results if r.error], text
    values = {name: si_value(value) for name, value in report.values.items()}
    prefix = "V_n" if "V_n1" in text else "U_"
    scale = max(map(abs, solution.potentials)) or 1
    for k, v in enumerate(solution.potentials[1:], 1):
        assert abs(values[f"{prefix}{k}"] - v) < 1e-6 * scale, (k, v, values, text)
    return values


@pytest.mark.parametrize("name", ["dos_mallas", "fasores"])
def test_examples(name):
    circuit = read_circuit(EXAMPLES / f"{name}.sxc")
    values = check(circuit)
    answer = solve_circuit(circuit).solutions[0]
    for part, current in zip(answer.parts, answer.currents):      # y las corrientes con nombre
        element = circuit.elements[part.owner]
        if element.current and element.current in values:
            assert values[element.current] == pytest.approx(current)


def test_the_pulsation_is_in_rad_per_second():
    circuit = read_circuit(EXAMPLES / "fasores.sxc")
    text = sheet_lines(circuit, solve_circuit(circuit))
    assert "f = 50 [Hz]\nw = 2*pi*f [rad/s]\n" in text
    text = sheet_lines(circuit._replace(frequency="314 [rad/s]"), solve_circuit(circuit._replace(frequency="314 [rad/s]")))
    assert "w = 314 [rad/s]\n" in text and "Hz" not in text


@pytest.mark.parametrize("circuit", [divider(u="4 [V]"), divider(i="2 [A]"), rl("?", "50 [mH]", voltage_value="120 [V]"),
                                     rl("10 [Ω]", "?", "capacitor", voltage_value="120 [V]"),
                                     rl("10 [Ω]", "?", "impedance", voltage_value="120∠-30° [V]"),
                                     rl("?", "50 [mH]", voltage_value="120∠-58.6° [V]")])
def test_unknown(circuit):
    values = check(circuit)
    name = next(e.name for e in circuit.elements if e.value == "?")
    assert values[name] == pytest.approx(solve_circuit(circuit).unknown.values[0])


@pytest.mark.parametrize("n", [0, 1])
def test_the_solution_on_screen_goes_first_and_the_other_in_a_comment(n):
    values = check(RESONANT, n)
    unknown = solve_circuit(RESONANT).unknown
    assert values["L_1"] == pytest.approx(unknown.values[n].real)
    text = sheet_lines(RESONANT, solve_circuit(RESONANT), n)
    assert f"// La otra solución es L_1 = {('153.37', '49.274')[n]} mH" in text


def test_names_already_in_the_sheet_are_not_touched():
    sheet = "R_1 = 7 [Ω]\nU_1 = 3 [m]\nw = 5\n"
    values = check(read_circuit(EXAMPLES / "fasores.sxc"), sheet=sheet)
    assert values["R_1"] == 7 and values["R_1_2"] == 10 and values["U_1"] == 3 and values["w"] == 5
    # Enviarlo dos veces tampoco cambia lo primero.
    circuit = read_circuit(EXAMPLES / "dos_mallas.sxc")
    first = sheet_lines(circuit, solve_circuit(circuit))
    again = check(circuit, sheet=first)
    assert again["U_2"] == again["V_n2"]


def test_values_as_written():
    assert code("230∠30° [V]") == "rect(230 [V], 30)" and code("3 + 4j [Ω]") == "(3+4*j) [Ω]" and code("+5 [A]") == "5 [A]"
    assert code("0.5") == "0.5" and code("2j [Ω]") == "(2*j) [Ω]"


def test_devices_and_contacts():
    pot = Device("potentiometer", (3, 3), name="P_1", value="100 [Ω]", position=20)
    a, b, w = (local(pot, KINDS["potentiometer"].terminals[t]) for t in "ABW")
    check(Circuit([dc("10"), pot, *wire((0, 3), a), *wire(b, (b[0], 0), (0, 0)), GROUND]))
    check(Circuit([dc("12"), Branch("ammeter", (0, 3), (3, 3), "A_1"), Branch("fuse", (3, 3), (6, 3), "F_1", "10 [A]"),
                   down("resistor", 6, "R_1", "4 [Ω]"), down("voltmeter", 3, "M_1"), Branch("switch", (6, 3), (9, 3), "S_1", state="open"),
                   down("resistor", 9, "", "4 [Ω]"), *wire((0, 0), (3, 0), (6, 0), (9, 0)), GROUND]))


@pytest.mark.parametrize("alternating", [False, True])
def test_random_circuits(alternating):
    """Con fuentes dependientes, bobinas acopladas y transformadores."""
    rng = random.Random(21)
    for _ in range(40):
        check(random_case(rng, alternating)[0])
