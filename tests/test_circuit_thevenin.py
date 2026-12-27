"""El equivalente de Thévenin y de Norton, y hallar un valor desconocido: a mano y con circuitos al azar."""

import cmath
import math
import random

import pytest
from test_circuit_solver import GROUND, ac, close, dc, down, random_case, solved, wire

from sextant.circuit_solver import amount, solve
from sextant.circuit_thevenin import thevenin
from sextant.circuit_unknown import precision, solve_circuit
from sextant.circuits import KINDS, Branch, Circuit

MESHES = [dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]", current="I_1"), down("resistor", 3, "R_3", "4 [Ω]"),
          Branch("resistor", (3, 3), (6, 3), "R_2", "1 [Ω]"), Branch("voltage source", (6, 0), (6, 3), "V_2", "5 [V]"),
          *wire((0, 0), (3, 0), (6, 0))]


# --- Thévenin y Norton ---

def test_by_hand():
    """Sin R₃: V = (10/2 + 5/1)/(1/2 + 1) = 20/3 V, R = 2 ∥ 1 = 2/3 Ω y I = 10/2 + 5/1 = 10 A."""
    found = thevenin(solved(*MESHES), "R_3")
    assert close(found.voltage, 20 / 3) and close(found.impedance, 2 / 3) and close(found.current, 10)
    # Entre los mismos nudos y con R₃ puesta: 40/7 V y 2 ∥ 1 ∥ 4 = 4/7 Ω. El primero es el +.
    found = thevenin(solved(*MESHES), "2, 0")
    assert close(found.voltage, 40 / 7) and close(found.impedance, 4 / 7)
    assert close(thevenin(solved(*MESHES), "0 2").voltage, -40 / 7)


def test_phasors_by_hand():
    """230 V con 10 Ω y una bobina de 10j Ω: entre los extremos de la bobina, V = 230 V y Z = 10 Ω."""
    s = solved(ac("230"), Branch("impedance", (0, 3), (3, 3), "Z_1", "10 [Ω]"), down("impedance", 3, "Z_2", "0 + 10j [Ω]"),
               down("resistor", 6, "R_1", "5 [Ω]"), *wire((3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)))
    found = thevenin(s, "R_1")
    assert close(found.voltage, 230 * 10j / (10 + 10j)) and close(found.impedance, 100j / (10 + 10j)) and close(found.current, 23)


def test_dependent_source_uses_a_test_source():
    """V₁ = 10 V, 2 Ω y una fuente de 3·I₁ entrando en la salida: V_th = 10 V y R_th = 2/(1 + 3) Ω."""
    s = solved(dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]", current="I_1"),
               Branch("current-controlled current source", (3, 0), (3, 3), "G_1", "3", control="I_1"),
               down("resistor", 6, "R_2", "7 [Ω]"), *wire((3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)))
    found = thevenin(s, "R_2")
    assert close(found.voltage, 10) and close(found.impedance, 0.5) and close(found.current, 20)


def test_only_one_of_them_may_exist():
    ideal = solved(dc("10"), down("resistor", 3, "R_1", "5 [Ω]"), *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
    found = thevenin(ideal, "R_1")
    assert found.voltage == 10 and found.impedance == 0 and found.current is None      # sin Norton
    source = solved(Branch("current source", (0, 0), (0, 3), "I_1", "2 [A]"), down("resistor", 3, "R_1", "5 [Ω]"),
                    *wire((0, 3), (3, 3)), *wire((0, 0), (3, 0)))
    found = thevenin(source, "R_1")
    assert found.voltage is None and found.impedance is None and close(found.current, 2)    # sin Thévenin


def test_a_circuit_without_sources_still_has_an_impedance():
    """Si se quita la única fuente, V_th es 0, y Z_th, lo que ve la fuente."""
    found = thevenin(solved(dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]"), down("resistor", 3, "R_2", "3 [Ω]"),
                            *wire((0, 0), (3, 0))), "V_1")
    assert found.voltage == 0 and found.current == 0 and close(found.impedance, 5)


@pytest.mark.parametrize("control, what", [("voltage", "U_L"), ("current", "I_L")])
def test_load_that_controls_a_source_cannot_be_removed(control, what):
    s = solved(dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]"),
               down("resistor", 3, "R_L", "3 [Ω]", voltage="U_L", current="I_L"),
               Branch(f"{control}-controlled current source", (6, 0), (6, 3), "G_1", "0.1" + (" [S]" if control == "voltage" else ""),
                      control=what), *wire((3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)))
    with pytest.raises(ValueError, match=f"G_1 depende de {what}, que es de R_L"):
        thevenin(s, "R_L")
    assert thevenin(s, "2, 0").impedance       # entre dos nudos no se quita nada


@pytest.mark.parametrize("text, message", [
    ("", "Escribe la carga"), ("R_9", "ningún elemento que se llame R_9"), ("7, 0", "ningún nudo 7. Hay del 0 al 3"),
    ("1, 1", "son el mismo"), ("1 2 3", "Escribe la carga")])
def test_what_is_written_wrong(text, message):
    with pytest.raises(ValueError, match=message):
        thevenin(solved(*MESHES), text)


def test_an_island_without_the_load():
    """La tierra solo se une al resto por la carga: por ella no pasa nada, y así lo dice el equivalente."""
    s = solved(Branch("voltage source", (3, 0), (0, 3), "V_1", "5 [V]"), Branch("resistor", (0, 3), (3, 3), "R_1", "1 [Ω]"),
               Branch("resistor", (3, 3), (3, 0), "R_2", "1 [Ω]"), Branch("resistor", (3, 0), (0, 0), "R_3", "1 [Ω]"))
    found = thevenin(s, "R_3")
    assert found.current == 0 and found.impedance is None and found.voltage is None


@pytest.mark.parametrize("alternating", [False, True])
def test_random_equivalents_feed_a_load_like_the_circuit(alternating):
    """Una resistencia nueva entre dos nudos recibe lo mismo del equivalente que del circuito entero."""
    rng, done, removed = random.Random(3), 0, 0
    while done < 60:
        circuit, *_ = random_case(rng, alternating)
        whole = solve(circuit)
        if len(whole.nodes) < 3:
            continue
        a, b = rng.sample(range(len(whole.nodes)), 2)
        found = thevenin(whole, f"{a}, {b}")
        load = 10 ** rng.uniform(-2, 3)
        points = [whole.nodes[n].points[0] for n in (a, b)]
        loaded = solve(circuit, [Branch("resistor", *points, "R_L", f"{load!r} [Ω]")]).voltages[-1]
        scale = max(abs(v) for v in whole.potentials) + abs(found.voltage)
        assert abs(loaded - found.voltage * load / (found.impedance + load)) < 1e-6 * scale
        done += 1
        # Y quitando un elemento: thevenin() ya compara la carga con el circuito entero.
        name = rng.choice([e.name for e in circuit.elements if e.kind in ("resistor", "inductor", "capacitor", "impedance")])
        try:
            thevenin(whole, name)
            removed += 1
        except ValueError as error:
            assert "depende de" in str(error) or "Sin la carga" in str(error), error
    assert removed > 30


# --- La incógnita ---

def rl(r: str, x: str, kind: str = "inductor", **data) -> Circuit:
    """230 V, 50 Hz, con R₁ y, en serie, una bobina o un condensador X₁."""
    first = Branch("resistor", (0, 3), (3, 3), "R_1", r, voltage="U_R", current="I", **data)
    return Circuit([ac("230"), first, down(kind, 3, "X_1", x), *wire((3, 0), (0, 0)), GROUND], frequency="50 [Hz]")


def divider(r1: str = "2 [Ω]", r2: str = "?", u: str = "", i: str = "") -> Circuit:
    return Circuit([dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", r1, current="I_1", current_value=i),
                    down("resistor", 3, "R_2", r2, voltage="U_2", voltage_value=u), *wire((3, 0), (0, 0)), GROUND])


@pytest.mark.parametrize("circuit, value", [
    (divider(u="4 [V]"), 4 / 3), (divider(i="2 [A]"), 3), (divider(r1="?", r2="4 [Ω]", u="8 [V]"), 1), (divider(u="4000 [mV]"), 4 / 3)])
def test_unknown_resistance_in_dc(circuit, value):
    answer = solve_circuit(circuit)
    assert len(answer.solutions) == 1 and close(answer.unknown.values[0], value)


def test_unknown_source_in_dc():
    circuit = divider(r2="3 [Ω]", u="6 [V]")
    circuit = circuit._replace(elements=[e._replace(value="?") if e.name == "V_1" else e for e in circuit.elements])
    assert close(solve_circuit(circuit).unknown.values[0], 10)


def test_magnitude_of_a_phasor():
    """|U_R| = 120 V: X = 10·√(230² − 120²)/120 = 16.351 Ω. La raíz negativa se descarta."""
    x = 10 * math.sqrt(230 ** 2 - 120 ** 2) / 120
    for kind, value in (("inductor", x / (100 * math.pi)), ("capacitor", 1 / (x * 100 * math.pi))):
        found = solve_circuit(rl("10 [Ω]", "?", kind, voltage_value="120 [V]")).unknown
        assert close(found.values[0], value) and len(found.values) == 1 and close(found.discarded[0], -x)


def test_two_solutions_are_both_shown():
    """Una L que resuena con C: hay una por debajo y otra por encima que dan la misma corriente."""
    circuit = Circuit([ac("230"), Branch("resistor", (0, 3), (3, 3), "R_1", "10 [Ω]", current="I", current_value="12 [A]"),
                       Branch("capacitor", (3, 3), (6, 3), "C_1", "100 [µF]"), down("inductor", 6, "L_1", "?"),
                       *wire((6, 0), (0, 0)), GROUND], frequency="50 [Hz]")
    answer = solve_circuit(circuit)
    xc, x = 1 / (100 * math.pi * 1e-4), math.sqrt((230 / 12) ** 2 - 100)
    assert [v.real for v in answer.unknown.values] == pytest.approx([(xc - x) / (100 * math.pi), (xc + x) / (100 * math.pi)])
    for s in answer.solutions:
        assert abs(s.currents[1]) == pytest.approx(12)
    # En el máximo, 23 A, son la misma; y 23.0 redondeado un poco por encima también vale.
    top = circuit._replace(elements=[e._replace(current_value="23 [A]") if e.name == "R_1" else e for e in circuit.elements])
    assert len(solve_circuit(top).solutions) == 1


def test_extra_angle_is_compared_with_the_digits_written():
    """R = 9.6066 Ω da 120∠−58.56° V. Con las cifras de una medida vale; un grado más allá, no."""
    for text in ("120∠-58.6° [V]", "120.0∠-58.56° [V]", "62.6-102.4j [V]"):
        found = solve_circuit(rl("?", "50 [mH]", voltage_value=text)).unknown
        assert found.values[0].real == pytest.approx(9.6066, rel=2e-3) and 0 < abs(found.found[0] - found.given) < 0.7
    with pytest.raises(ValueError, match="Ningún valor de R_1 hace que U_R sea 120∠-57.0° V. Lo más parecido"):
        solve_circuit(rl("?", "50 [mH]", voltage_value="120∠-57.0° [V]"))
    assert precision("12 [V]", "volt") == 0.5 and precision("12.0 [mA]", "ampere") == pytest.approx(5e-5)
    assert precision("8.32∠33.7° [V]", "volt") == pytest.approx(math.hypot(0.005, 8.32 * math.radians(0.05)))


def lc(shape: str, find: str, inductance: float = 0.2, capacitance: float = 47e-6) -> Circuit:
    """Una bobina y un condensador, sin resistencia: en serie con 10 V, en paralelo con 2 A, o con una fuente dependiente."""
    l, c = ("?" if find == "L_1" else f"{inductance!r} [H]"), ("?" if find == "C_1" else f"{capacitance!r} [F]")
    coil, plates = dict(name="L_1", value=l, voltage="U_L", current="I_L"), dict(name="C_1", value=c, voltage="U_C", current="I_C")
    if shape == "parallel":
        elements = [Branch("ac current source", (0, 0), (0, 3), "I_1", "2∠0° [A]"), Branch("inductor", (3, 3), (3, 0), **coil),
                    Branch("capacitor", (6, 3), (6, 0), **plates), *wire((0, 3), (3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0))]
    else:
        elements = [ac("10∠0°"), Branch("inductor", (0, 3), (3, 3), **coil), Branch("capacitor", (3, 3), (3, 0), **plates),
                    *wire((3, 0), (0, 0))]
    if shape == "dependent":
        elements += [Branch("voltage-controlled current source", (6, 0), (6, 3), "G_1", "0.05 [S]", control="U_L"),
                     *wire((3, 3), (6, 3)), *wire((3, 0), (6, 0))]
    return Circuit([*elements, GROUND], frequency="50 [Hz]")


def with_datum(circuit: Circuit, name: str, what: str, text: str) -> Circuit:
    return circuit._replace(elements=[e._replace(**{f"{what}_value": text}) if e.name == name else e for e in circuit.elements])


def test_resonance_is_not_a_solution():
    """10 V, L y 47 µF en serie, 50 Hz: I = 0.1922∠90° A es X_C − X_L = 52.03 Ω. En la resonancia, I es infinita."""
    circuit = with_datum(lc("series", "L_1"), "C_1", "current", "0.1922∠90° [A]")
    xc = 1 / (100 * math.pi * 47e-6)
    assert close(solve_circuit(circuit).unknown.values[0], (xc - 10 / 0.1922) / (100 * math.pi))
    circuit = with_datum(lc("series", "C_1"), "L_1", "current", "0.1922∠90° [A]")
    assert close(solve_circuit(circuit).unknown.values[0], 1 / (100 * math.pi * (20 * math.pi + 10 / 0.1922)))


@pytest.mark.parametrize("shape", ["series", "parallel", "dependent"])
def test_lc_circuits_are_found_again(shape):
    """Con todas las cifras vuelve a salir el valor. Redondeado, también o, si el dato no basta, lo dice."""
    rng, found, not_enough = random.Random(4), 0, 0
    for _ in range(150):
        values = 10 ** rng.uniform(-4, 0), 10 ** rng.uniform(-7, -3)
        find, name = rng.choice(["L_1", "C_1"]), rng.choice(["L_1", "C_1"])
        what, unit = rng.choice([("voltage", "V"), ("current", "A")])
        s = solve(lc(shape, "", *values))
        x = next(getattr(s, f"{what}s")[k] for k, part in enumerate(s.parts) if part.label == name)
        size, angle, wanted = abs(x), math.degrees(cmath.phase(x)), values[find == "C_1"]
        for text in (f"{size!r}∠{angle!r}°", repr(size), f"{size:.3e}∠{angle:.1f}°", f"{size:.3e}", f"{size:.1e}∠{angle:.0f}°"):
            circuit = with_datum(lc(shape, find, *values), name, what, f"{text} [{unit}]")
            try:
                unknown = solve_circuit(circuit).unknown
            except ValueError as error:       # nunca «ningún valor»: el que se ha borrado sirve
                assert "no basta para hallar" in str(error) or "no depende de" in str(error), (error, values, circuit)
                not_enough += "no basta" in str(error)
                continue
            away = min(abs(math.log(v.real / wanted)) for v in unknown.values)
            assert away < math.log(10) or unknown.fitting, (wanted, unknown)
            assert repr(size) not in text or away < 1e-3 or unknown.fitting, (wanted, unknown)
            found += 1
    assert found > 250 and (not_enough > 5 or shape != "dependent"), (found, not_enough)


def test_a_datum_that_is_not_enough():
    """Si el redondeo admite casi cualquier valor, no se da ninguno: se dice cuáles valdrían."""
    series = rl("1 [kΩ]", "?", current_value="0.230∠0.0° [A]")
    with pytest.raises(ValueError, match=r"^El dato I = 0.230∠0.0° A no basta para hallar X_1: con su redondeo, sirve cualquier "
                                         r"valor menor que \d"):
        solve_circuit(series)
    with pytest.raises(ValueError, match="El dato I_1 = 0.0 A no basta para hallar R_2: .* cualquier valor mayor que 19[0-9]"):
        solve_circuit(divider(i="0.0 [A]"))
    whole = divider(r1="1 [mΩ]", u="10 [V]")
    with pytest.raises(ValueError, match="no basta para hallar R_2"):
        solve_circuit(whole)
    # Un dato exacto da su valor, y se avisa de lo que pasa si está redondeado.
    exact = solve_circuit(divider(r1="990 [Ω]", i="0.01 [A]"))
    assert close(exact.unknown.values[0], 10) and exact.unknown.fitting == " menor que 1.01 kΩ"
    assert not solve_circuit(divider(r1="990 [Ω]", i="0.0100 [A]")).unknown.fitting


def test_the_nearest_value_is_the_nearest():
    """R de 0 a infinito en serie con 50 mH: U_R va de 0 a 230 V, y 240∠0° V se queda más cerca de 230 que de ningún otro."""
    with pytest.raises(ValueError, match="Lo más parecido que puede ser es 230"):
        solve_circuit(rl("?", "50 [mH]", voltage_value="240.0∠0.0° [V]"))


def test_unknown_impedance_needs_the_angle():
    with pytest.raises(ValueError, match=r"tiene que llevar su ángulo, como 12∠30° \[V\].*infinitas soluciones"):
        solve_circuit(rl("10 [Ω]", "?", "impedance", voltage_value="120 [V]"))
    with pytest.raises(ValueError, match=r"como 12∠30° \[A\]"):       # el ejemplo, en la unidad del dato
        solve_circuit(rl("10 [Ω]", "?", "impedance", current_value="2 [A]"))
    z = 5 + 12j
    u = 230 * 10 / (10 + z)
    text = f"{abs(u)!r}∠{math.degrees(cmath.phase(u))!r}° [V]"
    assert close(solve_circuit(rl("10 [Ω]", "?", "impedance", voltage_value=text)).unknown.values[0], z)


@pytest.mark.parametrize("circuit, message", [
    (divider(u="12 [V]"), "la ecuación da -12 Ω, y tiene que ser mayor que 0"),
    (divider(), "R_2 es la incógnita: falta un dato"),
    (divider(r2="3 [Ω]", u="6 [V]"), "U_2 lleva un dato, pero no hay ninguna incógnita"),
    (divider(r1="?", u="4 [V]"), "Hay 2 incógnitas"),
    (divider(u="4 [V]", i="3 [A]"), "Hay 2 datos"),
    (rl("?", "50 [mH]", voltage_value="231 [V]"), "Ningún valor de R_1 hace que U_R sea 231 V"),
    (rl("?", "50 [mH]", voltage_value="-120 [V]"), "un valor eficaz no puede ser negativo"),
    (divider(u="4∠30° [V]"), "en continua, un dato no lleva ángulo"),
])
def test_errors(circuit, message):
    with pytest.raises(ValueError, match=message):
        solve_circuit(circuit)


def test_a_datum_that_does_not_depend_on_it():
    circuit = Circuit([dc("10"), down("resistor", 3, "R_1", "5 [Ω]", current="I_1", current_value="2 [A]"),
                       down("resistor", 6, "R_2", "?"), *wire((0, 3), (3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)), GROUND])
    with pytest.raises(ValueError, match="I_1 no depende de R_2"):
        solve_circuit(circuit)


def test_a_datum_does_not_break_the_source_it_controls():
    """U_R = 4 V controla una fuente: sigue llamándose U_R."""
    circuit = Circuit([dc("10"), Branch("resistor", (0, 3), (3, 3), "R_1", "2 [Ω]"),
                       down("resistor", 3, "R_2", "?", voltage="U_R", voltage_value="4 [V]"),
                       Branch("voltage-controlled current source", (6, 0), (6, 3), "G_1", "0.5 [S]", control="U_R"),
                       *wire((3, 3), (6, 3)), *wire((0, 0), (3, 0), (6, 0)), GROUND])
    assert close(solve_circuit(circuit).unknown.values[0], 4 / 5)       # (10 − 4)/2 + 0.5·4 = 5 A


@pytest.mark.parametrize("alternating", [False, True])
def test_random_values_are_found_again(alternating):
    """Se borra un valor, se da una tensión o una corriente de la solución, y tiene que volver a salir."""
    rng, done, double = random.Random(9), 0, 0
    kinds = ("resistor", "inductor", "capacitor", "impedance", "voltage source", "current source", "ac voltage source",
             "ac current source")
    while done < 80:
        circuit, *_ = random_case(rng, alternating)
        s = solve(circuit)
        elements = list(circuit.elements)
        k = rng.choice([k for k, e in enumerate(elements) if e.kind in kinds])
        m = rng.choice([k for k, e in enumerate(elements) if isinstance(e, Branch) and e.current])
        what, unit = rng.choice([("voltage", "V"), ("current", "A")])
        x = next(getattr(s, f"{what}s")[n] for n, part in enumerate(s.parts) if part.owner == m)
        if abs(x) < 1e-6:
            continue
        original = elements[k].value
        phasor = alternating and ("source" in elements[k].kind or elements[k].kind == "impedance" or rng.random() < 0.3)
        text = f"{abs(x)!r}∠{math.degrees(cmath.phase(x))!r}°" if phasor else repr(abs(x)) if alternating else repr(x.real)
        elements[k] = elements[k]._replace(value="?")
        elements[m] = elements[m]._replace(**{f"{what}_value": f"{text} [{unit}]"})
        try:
            answer = solve_circuit(circuit._replace(elements=elements))
        except ValueError as error:
            assert "no depende de" in str(error), (error, circuit)
            continue
        wanted = amount(original, KINDS[elements[k].kind].unit)
        assert min(abs(v - wanted) for v in answer.unknown.values) < 1e-5 * abs(wanted), (wanted, answer.unknown)
        done += 1
        double += len(answer.solutions) > 1
    assert not alternating or double > 3
