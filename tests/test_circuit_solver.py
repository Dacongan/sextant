"""El resolvedor de circuitos: casos hechos a mano, errores y un segundo cálculo, por mallas, al azar."""

import math
import random
from cmath import isclose

import numpy as np
import pytest

from sextant.circuit_file import circuit_text, parse_circuit
from sextant.circuit_solver import pulsation, read_frequency, solve
from sextant.circuits import KINDS, Branch, Circuit, Device, local

GROUND = Device("ground", (0, 0))
W50 = 100 * math.pi


def wire(*points, **more) -> list[Branch]:
    return [Branch("wire", a, b, **more) for a, b in zip(points, points[1:])]


def dc(value: str, **more) -> Branch:
    """Una fuente de continua a la izquierda, con el − en la tierra y el + arriba, en (0, 3)."""
    return Branch("voltage source", (0, 0), (0, 3), "V_1", f"{value} [V]", **more)


def ac(value: str) -> Branch:
    return Branch("ac voltage source", (0, 0), (0, 3), "V_1", f"{value} [V]")


def down(kind: str, x: float, name: str, value: str = "", **more) -> Branch:
    """Un elemento vertical, con su primer extremo arriba."""
    return Branch(kind, (x, 3), (x, 0), name, value, **more)


def solved(*elements, frequency: str = "", ground: bool = True):
    return solve(Circuit([*elements, *([GROUND] if ground else [])], frequency=frequency))


def of(solution, label: str):
    """La tensión, la corriente y la potencia de una rama."""
    k = [p.label for p in solution.parts].index(label)
    return solution.voltages[k], solution.currents[k], solution.power(k)


def at(solution, point) -> complex:
    """La tensión del nudo que pasa por un punto."""
    return next(v for node, v in zip(solution.nodes, solution.potentials)
                if any(math.dist(point, p) < 1e-6 for p in node.points))


def close(a, b) -> bool:
    return isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


# --- Continua ---

def test_divider():
    s = solved(dc("12"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [kΩ]"), down("resistor", 3, "R_2", "1 [kΩ]"),
               *wire((3, 0), (0, 0)))
    assert not s.ac and close(at(s, (3, 3)), 4)
    assert close(of(s, "R_1")[1], 0.004) and close(of(s, "R_2")[2], 0.016)
    assert close(of(s, "V_1")[1], 0.004) and close(of(s, "V_1")[2], -0.048)     # sale por el +: cede


def test_two_meshes():
    """10 V con 2 Ω y 5 V con 1 Ω sobre 4 Ω: V = (10/2 + 5/1)/(1/2 + 1/1 + 1/4) = 40/7 V"""
    s = solved(dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]"), down("resistor", 3, "R_3", "4 [Ω]"),
               Branch("resistor", (3, 3), (6, 3), "R_2", "1 [Ω]"),
               Branch("voltage source", (6, 0), (6, 3), "V_2", "5 [V]"), *wire((0, 0), (3, 0), (6, 0)))
    assert close(at(s, (3, 3)), 40 / 7) and close(of(s, "R_3")[1], 10 / 7)
    assert close(of(s, "V_2")[1], 5 - 40 / 7) and of(s, "V_2")[2].real > 0      # la de 5 V absorbe


def test_inductor_is_a_short_and_capacitor_is_open_in_dc():
    s = solved(dc("12"), Branch("inductor", (0, 3), (3, 3), "L_1", "1 [H]"), down("resistor", 3, "R_1", "6 [Ω]"),
               Branch("resistor", (3, 3), (6, 3), "R_2", "5 [Ω]"), down("capacitor", 6, "C_1", "1 [µF]"),
               *wire((0, 0), (3, 0), (6, 0)))
    assert of(s, "L_1")[:2] == (0, pytest.approx(2)) and of(s, "C_1")[1] == 0
    assert close(of(s, "C_1")[0], 12) and close(of(s, "R_2")[1], 0)


def test_measuring_and_contacts():
    s = solved(dc("12"), Branch("ammeter", (0, 3), (3, 3), "A_1"), Branch("switch", (3, 3), (6, 3), "S_1", state="closed"),
               Branch("fuse", (6, 3), (9, 3), "F_1", "10 [A]"), down("resistor", 9, "R_1", "4 [Ω]"),
               down("voltmeter", 6, "M_1"), Branch("switch", (3, 3), (3, 0), "S_2", state="open"),
               *wire((0, 0), (3, 0), (6, 0), (9, 0)))
    for name in ("A_1", "S_1", "F_1"):
        assert of(s, name)[0] == 0 and close(of(s, name)[1], 3)
    assert close(of(s, "M_1")[0], 12) and of(s, "M_1")[1] == 0 and of(s, "S_2")[1] == 0


@pytest.mark.parametrize("way", [1, -1])
def test_current_source_follows_its_arrow(way):
    """Con la flecha hacia arriba, entra en el nudo de arriba: +10 V en 5 Ω."""
    ends = ((0, 0), (0, 3))[::way]
    s = solved(Branch("current source", *ends, "I_1", "2 [A]"), down("resistor", 3, "R_1", "5 [Ω]"),
               *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
    assert close(at(s, (3, 3)), 10 * way) and close(of(s, "I_1")[1], 2) and close(of(s, "I_1")[2], -20)
    flipped = solved(Branch("current source", *ends, "I_1", "2 [A]", voltage_reversed=True),
                     down("resistor", 3, "R_1", "5 [Ω]"), *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
    assert close(at(flipped, (3, 3)), 10 * way)      # los signos de la tensión no cambian la flecha
    assert close(of(flipped, "I_1")[0], -of(s, "I_1")[0]) and close(of(flipped, "I_1")[2], -20)


def test_reversed_arrows_change_signs_but_not_power():
    base = down("resistor", 3, "R_1", "6 [Ω]")
    for v in (False, True):
        for i in (False, True):
            s = solved(dc("12"), base._replace(voltage_reversed=v, current_reversed=i), *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
            voltage, current, power = of(s, "R_1")
            assert close(voltage, -12 if v else 12) and close(current, -2 if i else 2) and close(power, 24)


def test_supplies_with_the_same_name_are_one_source():
    s = solved(Device("positive supply", (0, 3), name="V_CC", value="5 [V]"), Branch("resistor", (0, 3), (0, 0), "R_1", "10 [Ω]"),
               Device("positive supply", (4, 3), name="V_CC"), Branch("resistor", (4, 3), (4, 0), "R_2", "10 [Ω]"),
               Device("ground", (4, 0)))
    assert close(of(s, "V_CC")[1], 1) and close(of(s, "V_CC")[2], -5) and s.nodes[1].names == ["V_CC"]


def test_potentiometer_position_is_measured_from_a():
    pot = Device("potentiometer", (3, 3), name="P_1", value="100 [Ω]", position=20)
    a, b, w = (local(pot, KINDS["potentiometer"].terminals[t]) for t in "ABW")
    s = solved(dc("10"), pot, *wire((0, 3), a), *wire(b, (b[0], 0), (0, 0)))
    assert close(at(s, w), 8) and close(of(s, "P_1, A–W")[0], 2)


def test_changeover_and_wattmeter():
    switch = Device("changeover switch", (3, 3), name="S_1", state="2")
    c, one, two = (local(switch, KINDS["changeover switch"].terminals[t]) for t in ("C", "1", "2"))
    s = solved(dc("10"), switch, *wire((0, 3), c), Branch("resistor", two, (two[0], 0), "R_1", "5 [Ω]"), *wire((two[0], 0), (0, 0)))
    assert close(of(s, "S_1")[1], 2) and at(s, two) == pytest.approx(10)
    meter = Device("wattmeter", (3, 3), name="W_1")
    i1, i2, v1, v2 = (local(meter, KINDS["wattmeter"].terminals[t]) for t in ("I1", "I2", "V1", "V2"))
    s = solved(dc("10"), meter, *wire((0, 3), i1), *wire(i2, (8, i2[1])), Branch("resistor", (8, i2[1]), (8, 0), "R_1", "5 [Ω]"),
               *wire((8, 0), (0, 0)), *wire(v1, (0, 3)), *wire(v2, (v2[0], 0)))
    assert close(of(s, "W_1, corriente")[1], 2) and close(of(s, "W_1, tensión")[0], 10)


def test_named_wire_measures_its_current():
    s = solved(dc("12"), Branch("wire", (0, 3), (3, 3), current="I_a"), down("resistor", 3, "R_1", "6 [Ω]"), *wire((0, 0), (3, 0)))
    assert close(of(s, "I_a")[1], 2) and not s.notes
    doubled = solved(dc("12"), Branch("wire", (0, 3), (3, 3), current="I_a"), *wire((0, 3), (0, 5), (3, 5), (3, 3)),
                     down("resistor", 3, "R_1", "6 [Ω]"), *wire((0, 0), (3, 0)))
    assert "I_a" in doubled.notes[0] and close(of(doubled, "R_1")[1], 2)


# --- Alterna ---

def test_phasor_sheet_example():
    """Lo mismo que examples/fasores.sx: R-L en paralelo con C, 230 V y 50 Hz."""
    elements = [ac("230∠0°"), Branch("resistor", (3, 3), (6, 3), "R_1", "10 [Ω]"), down("inductor", 6, "L_1", "50 [mH]"),
                down("capacitor", 3, "C_1", "100 [µF]"), *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0), (6, 0))]
    s = solved(*elements, frequency="50 [Hz]")
    z1, z2 = 10 + 1j * W50 * 0.05, 1 / (1j * W50 * 1e-4)
    current = 230 / (z1 * z2 / (z1 + z2))
    assert close(of(s, "V_1")[1], current) and close(of(s, "R_1")[1], 230 / z1) and close(of(s, "C_1")[1], 230 / z2)
    assert close(-of(s, "V_1")[2], 230 * current.conjugate())
    same = solved(*elements, frequency=f"{W50!r} [rad/s]")
    assert np.allclose(s.potentials, same.potentials)


def test_reactive_power_signs():
    s = solved(ac("10∠30°"), down("inductor", 3, "L_1", "1 [H]"), down("capacitor", 6, "C_1", "0.5 [F]"),
               *wire((0, 3), (3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)), frequency="1 [rad/s]")
    assert close(of(s, "L_1")[2], 100j) and close(of(s, "C_1")[2], -50j) and close(of(s, "V_1")[2], -50j)


def _two_ports(device: Device, load: str = "8 [Ω]"):
    """Una fuente de 10 V en el primario y una resistencia de B1 a B2, con las dos mitades a tierra."""
    p = {name: local(device, point) for name, point in KINDS[device.kind].terminals.items()}
    return [ac("10∠0°"), device, *wire((0, 3), (p["A1"][0], 3), p["A1"]), *wire(p["A2"], (p["A2"][0], 0), (0, 0)),
            *wire(p["B1"], (8, p["B1"][1])), Branch("resistor", (8, p["B1"][1]), (8, p["B2"][1]), "R_1", load),
            *wire((8, p["B2"][1]), p["B2"]), Device("ground", p["B2"])]


@pytest.mark.parametrize("first, second, sign", [(False, False, 1), (True, True, 1), (True, False, -1), (False, True, -1)])
def test_transformer_ratio_and_dots(first, second, sign):
    """2:1 con 10 V: 5 V en el secundario, y 8 Ω se ven como 32 Ω desde el primario."""
    s = solved(*_two_ports(Device("transformer", (4, 1.5), name="T_1", value="2:1", primary_dot_down=first, secondary_dot_down=second)))
    assert close(of(s, "R_1")[0], 5 * sign) and close(of(s, "R_1")[1], 0.625 * sign)
    assert close(of(s, "T_1, primario")[1], 10 / 32) and close(of(s, "T_1, secundario")[1], -0.625 * sign)
    assert close(of(s, "T_1, primario")[2] + of(s, "T_1, secundario")[2], 0)


@pytest.mark.parametrize("first, second, sign", [(False, False, 1), (True, True, 1), (True, False, -1), (False, True, -1)])
def test_coupled_inductors_dots(first, second, sign):
    """Secundario casi abierto: I₁ = V/jωL₁ y V₂ = ±jωM·I₁ = ±V·M/L₁, con + si los puntos van al mismo lado."""
    device = Device("coupled inductors", (4, 1.5), name="M_1", value="2 [H]", primary="4 [H]", secondary="9 [H]",
                    primary_dot_down=first, secondary_dot_down=second)
    s = solved(*_two_ports(device, "1000 [MΩ]"), frequency="1 [rad/s]")
    assert abs(of(s, "R_1")[0] - 5 * sign) < 1e-6
    # Y con carga: Z vista = jωL₁ + (ωM)²/(R + jωL₂), sin que importen los puntos.
    s = solved(*_two_ports(device), frequency="1 [rad/s]")
    assert close(of(s, "M_1, primario")[1], 10 / (4j + 4 / (8 + 9j)))
    assert close(of(s, "R_1")[0], sign * 8 * 2j * of(s, "M_1, primario")[1] / (8 + 9j))


def test_coupled_inductors_in_series():
    """L = L₁ + L₂ + 2M si la corriente entra por los dos puntos, y − 2M si no."""
    for down_dot, total in ((False, 17), (True, 9)):
        device = Device("coupled inductors", (4, 1.5), name="M_1", value="2 [H]", primary="4 [H]", secondary="9 [H]",
                        secondary_dot_down=down_dot)
        p = {name: local(device, point) for name, point in KINDS["coupled inductors"].terminals.items()}
        s = solved(ac("10∠0°"), device, *wire((0, 3), (p["A1"][0], 3), p["A1"]), *wire(p["A2"], (3, -1), (6, -1), (6, p["B1"][1]), p["B1"]),
                   *wire(p["B2"], (p["B2"][0], 0), (0, 0)), frequency="1 [rad/s]")
        assert close(of(s, "M_1, primario")[1], 10 / (1j * total))


# --- Fuentes dependientes: 10 V sobre R_1 = 5 Ω (2 A), y la dependiente sobre R_2 = 4 Ω ---

@pytest.mark.parametrize("way", [1, -1])
@pytest.mark.parametrize("kind, gain, expected", [
    ("voltage-controlled voltage source", "3", 30), ("current-controlled voltage source", "3 [Ω]", 6),
    ("voltage-controlled current source", "3 [S]", 30 * 4), ("current-controlled current source", "3", 6 * 4)])
def test_dependent_sources(kind, gain, expected, way):
    """La de tensión pone el + en su `end`; la de corriente empuja hacia su `end`. Hacia arriba, + en R_2."""
    ends = ((6, 0), (6, 3))[::way]
    control = "U_x" if KINDS[kind].control == "voltage" else "I_x"
    elements = [dc("10"), down("resistor", 3, "R_1", "5 [Ω]", voltage="U_x", current="I_x"),
                Branch(kind, *ends, "F_1", gain, control=control), down("resistor", 9, "R_2", "4 [Ω]"),
                *wire((0, 3), (3, 3)), *wire((6, 3), (9, 3)), *wire((0, 0), (3, 0), (6, 0), (9, 0))]
    s = solved(*elements)
    assert close(at(s, (9, 3)), expected * way) and close(of(s, "R_2")[1], expected * way / 4)
    assert of(s, "F_1")[2].real < 0 and of(s, "F_1")[1].real > 0        # cede, y su corriente sale por el +
    # Dar la vuelta a la flecha del control cambia el signo de lo que da.
    for flag in ("voltage_reversed", "current_reversed"):
        turned = [elements[0], elements[1]._replace(**{flag: True}), *elements[2:]]
        sign = -1 if flag.startswith(KINDS[kind].control) else 1
        assert close(at(solved(*turned), (9, 3)), sign * expected * way)


def test_source_controlled_by_another_dependent_source():
    s = solved(dc("10"), down("resistor", 3, "R_1", "5 [Ω]", current="I_x"),
               Branch("current-controlled current source", (6, 0), (6, 3), "F_1", "3", control="I_x", current="I_y"),
               down("resistor", 9, "R_2", "4 [Ω]"),
               Branch("current-controlled current source", (12, 0), (12, 3), "F_2", "2", control="I_y"),
               down("resistor", 15, "R_3", "1 [Ω]"), *wire((0, 3), (3, 3)), *wire((6, 3), (9, 3)), *wire((12, 3), (15, 3)),
               *wire((0, 0), (3, 0), (6, 0), (9, 0), (12, 0), (15, 0)))
    assert close(of(s, "R_3")[1], 12)


# --- Errores ---

def _fails(text: str, *elements, **more) -> None:
    with pytest.raises(ValueError) as error:
        solved(*elements, **more)
    assert text in str(error.value), str(error.value)


def test_errors_say_what_is_wrong():
    loop = [down("resistor", 3, "R_1", "5 [Ω]"), *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0))]
    _fails("Falta la tierra", dc("1"), *loop, ground=False)
    _fails("ninguna fuente", *loop, down("resistor", 0, "R_2", "5 [Ω]"))
    _fails("Falta un valor: R_2", dc("1"), *loop, down("resistor", 6, "R_2"), *wire((3, 3), (6, 3)), *wire((3, 0), (6, 0)))
    _fails("No se resuelve: Q_1", dc("1"), *loop, Device("npn", (8, 8), name="Q_1"))
    _fails("de continua (V_1) y de alterna (V_2)", dc("1"), *loop, Branch("ac voltage source", (6, 0), (6, 3), "V_2", "1 [V]"))
    _fails("Falta la frecuencia: hace falta para L_1", ac("1"), *loop, down("inductor", 6, "L_1", "1 [H]"), *wire((3, 3), (6, 3)))
    _fails("no lleva ángulo", dc("1"), *loop, down("impedance", 6, "Z_1", "3+4j [Ω]"), *wire((3, 3), (6, 3)), *wire((3, 0), (6, 0)))
    transformer = _two_ports(Device("transformer", (4, 1.5), name="T_1", value="2:1"))
    _fails("no funciona en continua", dc("10"), *transformer[1:])


def test_no_unique_solution_says_why():
    ground = wire((0, 0), (3, 0), (6, 0))
    _fails("V_2 y V_1 son incompatibles", dc("12"), Branch("voltage source", (3, 0), (3, 3), "V_2", "10 [V]"),
           *wire((0, 3), (3, 3)), *ground)
    _fails("no se puede saber", dc("12"), Branch("voltage source", (3, 0), (3, 3), "V_2", "12 [V]"), *wire((0, 3), (3, 3)), *ground)
    _fails("V_1 está en cortocircuito", dc("12"), Branch("switch", (0, 3), (3, 3), "S_1", state="closed"),
           down("fuse", 3, "F_1"), *ground)
    _fails("circuito abierto: C_1 y C_2", dc("12"), Branch("capacitor", (0, 3), (3, 3), "C_1", "1 [F]"),
           down("capacitor", 3, "C_2", "1 [F]"), *ground)
    _fails("no fija la tensión: I_1 e I_2", Branch("current source", (0, 0), (0, 3), "I_1", "1 [A]"),
           Branch("current source", (3, 3), (3, 0), "I_2", "1 [A]"), *wire((0, 3), (3, 3)), *ground)
    _fails("Los nudos 2 y 3 (V_2 y R_2)", dc("12"), down("resistor", 3, "R_1", "1 [Ω]"), *wire((0, 3), (3, 3)), *ground,
           Branch("voltage source", (9, 0), (9, 3), "V_2", "1 [V]"), Branch("resistor", (9, 3), (12, 3), "R_2", "1 [Ω]"),
           *wire((12, 3), (12, 0), (9, 0)))
    isolated = _two_ports(Device("transformer", (4, 1.5), name="T_1", value="2:1"))
    _fails("necesita su tierra", *isolated[:-1])
    resonance = [Branch("ac current source", (0, 0), (0, 3), "I_1", "1 [A]"), down("capacitor", 3, "C_1", "1 [F]"),
                 down("inductor", 6, "L_1", "1 [H]"), *wire((0, 3), (3, 3), (6, 3)), *ground]
    _fails("Lo causan I_1, C_1 y L_1", *resonance, frequency="1 [rad/s]")
    solved(*resonance, frequency="1.001 [rad/s]")


def test_a_wrong_solution_is_never_shown():
    from sextant.circuit_solver import check_solution
    s = solved(dc("12"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]"), down("resistor", 3, "R_2", "1 [Ω]"), *wire((3, 0), (0, 0)))
    # Con R_2 = 3 Ω en la matriz, todo cuadra (también las potencias) menos la ley de R_2.
    wrong = s._replace(potentials=[0, 12, 7.2], voltages=[12, 4.8, 7.2], currents=[2.4, 2.4, 2.4])
    with pytest.raises(ValueError, match="R_2"):
        check_solution(wrong)


# --- Frecuencia ---

def test_frequency_and_pulsation_are_not_mixed():
    assert read_frequency("50", "Hz") == "50 [Hz]" and read_frequency(" 1,5 [kHz]", "Hz") == "1.5 [kHz]"
    assert read_frequency("314", "rad/s") == "314 [rad/s]" and read_frequency("", "Hz") == ""
    assert pulsation("50 [Hz]") == pytest.approx(W50) and pulsation("2 [kHz]") == pytest.approx(4000 * math.pi)
    assert pulsation("314 [rad/s]") == pytest.approx(314)
    for text, unit, why in (("314 [rad/s]", "Hz", "casilla de ω"), ("50 [Hz]", "rad/s", "casilla de f"), ("0", "Hz", "mayor que 0"),
                            ("-5", "Hz", "mayor que 0"), ("5 [V]", "Hz", "no es de frecuencia"), ("abc", "Hz", "un número")):
        with pytest.raises(ValueError, match=why):
            read_frequency(text, unit)


def test_frequency_is_saved_with_the_circuit():
    circuit = Circuit([ac("1"), GROUND], frequency="50 [Hz]")
    assert parse_circuit(circuit_text(circuit)) == circuit
    assert "frequency" not in circuit_text(circuit._replace(frequency=""))


# --- Al azar, contra un cálculo por mallas ---

def by_meshes(size: int, branches: list[dict]) -> list[tuple[complex, complex]]:
    """La tensión y la corriente de cada rama, de `a` a `b`, por corrientes de malla.

    No comparte nada con el resolvedor: ni nudos, ni admitancias, ni matriz. Cada rama fuera de un
    árbol cierra una malla; en cada malla, las tensiones suman 0 o, si la cierra una fuente de
    corriente, su corriente es la conocida. Un transformador añade una incógnita, la tensión U de su
    secundario, y una ecuación, la de sus corrientes: ("U", factor) y ("ratio", rama, factor).
    """
    count = len(branches)
    tree, group = [], list(range(size))
    for k in sorted(range(count), key=lambda k: "I" in branches[k]):      # las de corriente, fuera del árbol
        a, b = (group[branches[k][end]] for end in "ab")
        if a != b:
            assert "I" not in branches[k], "corte de fuentes de corriente"
            group = [a if g == b else g for g in group]
            tree.append(k)
    links = [k for k in range(count) if k not in tree]
    loops = np.zeros((len(links), count))
    for row, k in enumerate(links):
        ways = {branches[k]["b"]: []}     # de b a `a` por el árbol: cierra la malla
        while branches[k]["a"] not in ways:
            for t in tree:
                a, b = branches[t]["a"], branches[t]["b"]
                for here, there, sign in ((a, b, 1), (b, a, -1)):
                    if here in ways and there not in ways:
                        ways[there] = [*ways[here], (t, sign)]
        for t, sign in [(k, 1), *ways[branches[k]["a"]]]:
            loops[row, t] = sign
    # V = Z·I + E en las ramas que no son de corriente.
    Z, E = np.zeros((count, count), complex), np.zeros(count, complex)
    for k, branch in enumerate(branches):
        for other, value in branch.get("Z", {}).items():
            Z[k, other] = value
        E[k] = branch.get("E", 0)
    ideal = [k for k, branch in enumerate(branches) if "ratio" in branch]
    D, C = np.zeros((count, len(ideal))), np.zeros((len(ideal), count))
    for n, k in enumerate(ideal):         # V_k = r·U, V_otra = U; r·I_k + I_otra = 0
        other, ratio = branches[k]["ratio"]
        D[k, n], D[other, n], C[n, k], C[n, other] = ratio, 1, ratio, 1
    total = len(links) + len(ideal)
    matrix, known = np.zeros((total, total), complex), np.zeros(total, complex)
    matrix[len(links):, :len(links)] = C @ loops.T
    for row, k in enumerate(links):
        if "I" in branches[k]:            # I_k − Σ ganancia·I_control = lo conocido
            matrix[row, row], known[row] = 1, branches[k]["I"]
            for other, gain in branches[k].get("by", {}).items():
                matrix[row, :len(links)] -= gain * loops[:, other]
        else:
            matrix[row, :len(links)], known[row] = loops[row] @ Z @ loops.T, -loops[row] @ E
            matrix[row, len(links):] = loops[row] @ D
    solution = np.linalg.solve(matrix, known)
    currents = loops.T @ solution[:len(links)]
    voltages = Z @ currents + E + D @ solution[len(links):]
    # La tensión de las de corriente, con las demás de su malla.
    for row, k in enumerate(links):
        if "I" in branches[k]:
            voltages[k] = -sum(loops[row, t] * voltages[t] for t in tree)
    return list(zip(voltages, currents))


def random_case(rng: random.Random, alternating: bool):
    """Un circuito al azar en una rejilla de 3×3 nudos y lo mismo, sin dibujo, para by_meshes."""
    spots = [(3 * i, 3 * j) for j in range(3) for i in range(3)]
    pairs = [(a, b) for a in range(9) for b in range(9) if a < b and math.dist(spots[a], spots[b]) == 3]
    rng.shuffle(pairs)
    # Un árbol de impedancias asegura que hay solución; lo demás puede ser cualquier cosa.
    group, chosen = list(range(9)), []
    for a, b in pairs:
        solid = group[a] != group[b]
        if solid:
            group = [group[a] if g == group[b] else g for g in group]
        if solid or rng.random() < 0.8:
            chosen.append((a, b, solid))
    if all(solid for *_, solid in chosen):      # sin sitio para una fuente
        return random_case(rng, alternating)
    w = rng.uniform(1, 50) if alternating else 0
    kinds = ["resistor", "resistor", *(["impedance", "inductor", "capacitor"] if alternating else [])]
    elements, branches, impedances = [], [], []
    sources = [n for n, (*_, solid) in enumerate(chosen) if not solid]
    for n, (a, b, solid) in enumerate(chosen):
        if rng.random() < 0.5:
            a, b = b, a
        value, angle = rng.uniform(1, 20), rng.uniform(-180, 180) if alternating else 0
        phasor = value * complex(math.cos(math.radians(angle)), math.sin(math.radians(angle)))
        written, prefix = f"{value!r}∠{angle!r}°" if alternating else f"{value!r}", "ac " if alternating else ""
        kind = rng.choice(kinds) if solid or n != sources[0] and rng.random() < 0.3 else rng.choice(
            ["voltage source", "current source"])
        flags = {"voltage_reversed": rng.random() < 0.3, "current_reversed": rng.random() < 0.3}
        if kind == "voltage source":
            # En serie con una resistencia, para que no pueda chocar con otra: la mitad del tramo cada una.
            (x1, y1), (x2, y2) = spots[a], spots[b]
            middle = ((x1 + x2) / 2, (y1 + y2) / 2)
            size = 9 + sum(branch.get("extra", False) for branch in branches)
            r = rng.uniform(1, 9)
            elements += [Branch(prefix + kind, spots[a], middle, f"V_{n}", written + " [V]"),
                         Branch("resistor", middle, spots[b], f"R_{n}", f"{r!r} [Ω]")]
            branches += [{"a": a, "b": size, "E": -phasor, "extra": True}, {"a": size, "b": b, "Z": {len(branches) + 1: r}}]
            impedances.append(len(branches) - 1)
        elif kind == "current source":
            elements.append(Branch(prefix + kind, spots[a], spots[b], f"I_{n}", written + " [A]"))
            branches.append({"a": a, "b": b, "I": phasor})
        else:
            text, z = {"resistor": (f"{value!r} [Ω]", value), "inductor": (f"{value!r} [H]", 1j * w * value),
                       "capacitor": (f"{value!r} [F]", 1 / (1j * w * value) if w else 0),
                       "impedance": (f"{value!r}+{value / 2!r}j [Ω]", value * (1 + 0.5j))}[kind]
            elements.append(Branch(kind, spots[a], spots[b], f"Z_{n}", text, voltage=f"U_{n}", current=f"J_{n}", **flags))
            impedances.append(len(branches))
            branches.append({"a": a, "b": b, "Z": {len(branches): z}})
    # Hasta dos fuentes dependientes de corriente, en lugar de una independiente (si queda alguna).
    currents = [k for k, branch in enumerate(branches) if "I" in branch]
    named = [k for k in impedances if elements[k].current]
    for k in currents[1:3]:
        control, gain, by_voltage = rng.choice(named), rng.uniform(-0.5, 0.5), rng.random() < 0.5
        e = elements[control]
        kind = f"{'voltage' if by_voltage else 'current'}-controlled current source"
        elements[k] = Branch(kind, elements[k].start, elements[k].end, elements[k].name,
                             f"{gain!r}" + (" [S]" if by_voltage else ""), control=e.voltage if by_voltage else e.current)
        flipped = e.voltage_reversed if by_voltage else e.current_reversed
        factor = branches[control]["Z"][control] if by_voltage else 1
        branches[k].update(I=0, by={control: gain * factor * (-1 if flipped else 1)})
    # Y lo mismo con las de tensión: todas menos la primera, a veces.
    for k in [k for k, branch in enumerate(branches) if "E" in branch][1:]:
        if rng.random() < 0.6:
            control, gain, by_voltage = rng.choice(named), rng.uniform(-0.9, 0.9), rng.random() < 0.5
            e = elements[control]
            elements[k] = Branch(f"{'voltage' if by_voltage else 'current'}-controlled voltage source", elements[k].start,
                                 elements[k].end, elements[k].name, f"{gain!r}" + ("" if by_voltage else " [Ω]"),
                                 control=e.voltage if by_voltage else e.current)
            flipped = e.voltage_reversed if by_voltage else e.current_reversed
            factor = branches[control]["Z"][control] if by_voltage else 1
            branches[k].update(E=0, Z={control: -gain * factor * (-1 if flipped else 1)})
    size = 9 + sum(branch.get("extra", False) for branch in branches)
    for n in range(2 if alternating else 0):    # bobinas acopladas y transformador, con cables largos hasta la rejilla
        if rng.random() < 0.4:
            continue
        flags = {"primary_dot_down": rng.random() < 0.5, "secondary_dot_down": rng.random() < 0.5, "mirrored": rng.random() < 0.5}
        same = -1 if flags["primary_dot_down"] != flags["secondary_dot_down"] else 1
        place = (12.31 if n else -6.37, rng.uniform(1, 5)), rng.choice((0, 90, 180, 33))
        a1, a2, b1, b2 = rng.sample(range(9), 4)
        first = len(branches)
        if n:
            l1, l2 = rng.uniform(1, 9), rng.uniform(1, 9)
            m = rng.uniform(0.1, 0.9) * math.sqrt(l1 * l2)
            device = Device("coupled inductors", *place, "M_1", f"{m!r} [H]", primary=f"{l1!r} [H]", secondary=f"{l2!r} [H]", **flags)
            branches += [{"a": a1, "b": a2, "Z": {first: 1j * w * l1, first + 1: same * 1j * w * m}},
                         {"a": b1, "b": b2, "Z": {first + 1: 1j * w * l2, first: same * 1j * w * m}}]
        else:
            ratio = round(rng.uniform(0.2, 5), 3)
            device = Device("transformer", *place, "T_1", f"{ratio}:1", **flags)
            branches += [{"a": a1, "b": a2, "ratio": (first + 1, same * ratio)}, {"a": b1, "b": b2}]
        for name, spot in zip(("A1", "A2", "B1", "B2"), (a1, a2, b1, b2)):
            elements.append(Branch("wire", local(device, KINDS[device.kind].terminals[name]), spots[spot]))
        elements.append(device)
    elements.append(Device("ground", spots[rng.randrange(9)]))
    return Circuit(elements, frequency=f"{w!r} [rad/s]" if w else ""), size, branches


@pytest.mark.parametrize("alternating", [False, True])
def test_random_circuits_against_meshes(alternating):
    rng, compared, kinds = random.Random(5), 0, set()
    for _ in range(150):
        circuit, size, branches = random_case(rng, alternating)
        expected = by_meshes(size, branches)
        s = solve(circuit)
        scale = max(abs(x) for pair in expected for x in pair)
        named = {}
        for k, part in enumerate(s.parts):
            named.setdefault(part.owner, []).append(k)
        order = [k for owner in sorted(named) for k in named[owner]]
        assert len(order) == len(branches)
        for k, (v, i) in zip(order, expected):
            e = circuit.elements[s.parts[k].owner]
            # `expected` va de `start` a `end`; el dibujo pone el + en `end` en las fuentes.
            plus_at_start = isinstance(e, Device) or (not KINDS[e.kind].source) != e.voltage_reversed
            along = isinstance(e, Device) or not e.current_reversed
            assert abs(s.voltages[k] - (v if plus_at_start else -v)) < 1e-7 * scale, e
            assert abs(s.currents[k] - (i if along else -i)) < 1e-7 * scale, e
            compared += 1
            kinds.add(e.kind)
        assert abs(sum(s.power(k) for k in order)) < 1e-7 * scale ** 2
    assert compared > 1500 and {kind for kind in KINDS if KINDS[kind].control} <= kinds
    assert not alternating or {"coupled inductors", "transformer"} <= kinds


# --- Circuitos sin corriente: lo que solo es redondeo es 0, y no hace saltar las comprobaciones ---

def quiet_case(rng: random.Random, alternating: bool) -> Circuit:
    """Un circuito al azar en el que no circula nada: cada fuente vale lo que ya hay entre sus extremos."""
    spots = [(4 * i, 4 * j) for j in range(3) for i in range(3)]
    size = 10 ** rng.uniform(-3, 5)

    def pick() -> complex:
        return complex(rng.uniform(-size, size), rng.uniform(-size, size) if alternating else 0)

    potentials = [pick() for _ in spots]
    elements = [Device("ground", spots[4])]
    for a, b in [(a, b) for a in range(9) for b in range(9) if a < b and math.dist(spots[a], spots[b]) == 4]:
        n = len(elements)
        if rng.random() < 0.5:
            a, b = b, a
        middle = tuple((x + y) / 2 for x, y in zip(spots[a], spots[b]))
        step = potentials[b] - potentials[a]
        value = f"{step.real!r}{step.imag:+}j [V]" if alternating else f"{step.real!r} [V]"
        if "e" in value.partition("+")[0][1:] or "e" in value:       # 1e-05 no vale en la forma a + bj
            value = f"{step.real:.17f}{step.imag:+.17f}j [V]" if alternating else f"{step.real:.17f} [V]"
        resistance = f"{10 ** rng.uniform(-6, 6)!r} [Ω]"
        elements += [Branch("ac voltage source" if alternating else "voltage source", spots[a], middle, f"V_{n}", value),
                     Branch("resistor", middle, spots[b], f"R_{n}", resistance)]
    return Circuit(elements)


@pytest.mark.parametrize("alternating", [False, True])
def test_random_circuits_without_current(alternating):
    rng = random.Random(8)
    for _ in range(100):
        s = solve(quiet_case(rng, alternating))
        assert not any(s.currents), max(map(abs, s.currents))
        assert not any(s.power(k) for k in range(len(s.parts)))


VALUES = [(v, r, c) for v in ("12", "0.3", "230", "7.77", "1e-6", "1e5") for r in ("10", "0.1", "3.3e6", "1e-6") for c in ("1", "47")]


@pytest.mark.parametrize("v, r, c", VALUES)
def test_no_current(v, r, c):
    side, back = Branch("resistor", (0, 3), (3, 3), "R_1", f"{r} [Ω]"), wire((3, 0), (0, 0))
    s = solved(dc(v), side, down("capacitor", 3, "C_1", f"{c} [µF]"), *back)
    assert s.currents == [0, 0, 0] and close(of(s, "C_1")[0], float(v))
    s = solved(dc(v), side, Branch("voltage source", (3, 0), (3, 3), "V_2", f"{v} [V]"), *back)
    assert s.currents == [0, 0, 0]
    s = solved(ac(f"{v}∠{c}°"), side, Branch("ac voltage source", (3, 0), (3, 3), "V_2", f"{v}∠{c}° [V]"), *back)
    assert s.currents == [0, 0, 0]
    # Una fuente dependiente sin nada conectado a ella.
    for kind, gain in (("voltage-controlled voltage source", c), ("current-controlled voltage source", f"{c} [Ω]")):
        control = "U_x" if kind.startswith("voltage") else "I_x"
        s = solved(dc(v), down("resistor", 3, "R_1", f"{r} [Ω]", voltage="U_x", current="I_x"),
                   Branch(kind, (6, 0), (6, 3), "F_1", gain, control=control), Branch("resistor", (6, 3), (9, 3), "R_2", "5 [Ω]"),
                   *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0), (6, 0)))
        assert of(s, "F_1")[1] == of(s, "R_2")[1] == 0 and of(s, "R_1")[1] != 0


@pytest.mark.parametrize("a, b, k", [("0.1", "0.3", 2), ("1e-3", "7", 3), ("330", "470", 7), ("1.1e6", "0.7", 9)])
def test_balanced_bridge(a, b, k):
    """R₁/R₂ = R₃/R₄: por el amperímetro no pasa nada, y por las ramas, sí."""
    def bridge(last: float):
        return solved(dc("12"), down("resistor", 3, "R_1", f"{a} [Ω]"), Branch("resistor", (3, 0), (3, -3), "R_2", f"{b} [Ω]"),
                      down("resistor", 6, "R_3", f"{float(a) * k!r} [Ω]"),
                      Branch("resistor", (6, 0), (6, -3), "R_4", f"{float(b) * k * last!r} [Ω]"),
                      Branch("ammeter", (3, 0), (6, 0), "A_1"), *wire((0, 3), (3, 3), (6, 3)),
                      *wire((0, 0), (0, -3), (3, -3), (6, -3)))
    assert of(bridge(1), "A_1")[:2] == (0, 0)
    assert of(bridge(1 + 1e-6), "A_1")[1] != 0       # si no está equilibrado del todo, se ve


def test_microamps_next_to_kiloamps():
    """12 V con 1 mΩ (12 kA) y, al lado, 12 MΩ con un amperímetro (1 µA) y 12 TΩ (1 pA)."""
    s = solved(dc("12"), down("resistor", 3, "R_1", "1 [mΩ]"), Branch("ammeter", (3, 3), (6, 3), "A_1"),
               down("resistor", 6, "R_2", "12 [MΩ]"), Branch("resistor", (0, 3), (0, 6), "R_3", "12e6 [MΩ]"),
               Branch("ammeter", (0, 6), (-3, 6), "A_2"), Branch("wire", (-3, 6), (-3, 0)), Branch("wire", (-3, 0), (0, 0)),
               *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0), (6, 0)))
    assert close(of(s, "R_1")[1], 12000)
    for name, current in (("A_1", 1e-6), ("R_2", 1e-6), ("A_2", 1e-12), ("R_3", 1e-12)):
        assert abs(of(s, name)[1] / current - 1) < 1e-9, name
    from sextant.circuit_report import results
    assert "P = 12 µW  absorbe" in results(s) and "P = 12 pW  absorbe" in results(s)
