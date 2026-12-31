"""Trifásica: problemas de clase, un cálculo por mallas aparte y la compensación con condensadores.

El cálculo por mallas no usa nada de Sextant. Convenio: U_XY = V_X − V_Y, y con prima, el lado de la carga.
"""

import cmath
import math
import random
from pathlib import Path

import numpy as np
import pytest

from sextant.circuit_file import read_circuit
from sextant.circuit_solver import solve
from sextant.evaluator import evaluate
from sextant.format import format_result, short_result
from sextant.menu import signature_hint
from sextant.modules import three_phase as module
from sextant.modules.three_phase import PHASES, SIDES, compensate, three_phase
from sextant.modules.three_phase_format import latex_result
from sextant.modules.units import Q_
from sextant.sheet import evaluate_sheet, result_text, solve_sheet

UNBALANCED = [10, 8 + 6j, 5 - 5j]


def volts(U: float):
    return Q_(U, "volt")


def polar(size: float, degrees: float) -> complex:
    return cmath.rect(size, math.radians(degrees))


def check(result, **expected):
    """Cada valor, (módulo, ángulo en grados), con las cifras que dan los apuntes."""
    for name, (size, angle) in expected.items():
        value = getattr(result, name).magnitude
        assert value == pytest.approx(polar(size, angle), abs=6e-4 * size), name


def calculate(code: str):
    return evaluate(code, {})


def last(text: str):
    """El resultado de la última línea de una hoja sin errores."""
    results, _ = evaluate_sheet(text)
    assert [r.error for r in results if r.error] == []
    return results[-1]


# --- El cálculo por mallas, aparte ---

def sources(U: float, sequence: int = 1, origin: str = "ST") -> list[complex]:
    """[U_RN, U_SN, U_TN], con los ángulos escritos a mano: U_ST a 0° pone U_RN a ±90°."""
    first = {("ST", 1): 90, ("ST", -1): -90, ("RS", 1): -30, ("RS", -1): 30}[origin, sequence]
    return [polar(U / math.sqrt(3), first - sequence * 120 * k) for k in range(3)]


def solve_meshes(loops, impedances, emf) -> np.ndarray:
    """Corriente de cada rama: B·Z·Bᵀ·i = B·E, con una fila de B por malla."""
    B, Z = np.array(loops, dtype=complex), np.diag(np.array(impedances, dtype=complex))
    return B.T @ np.linalg.solve(B @ Z @ B.T, B @ np.array(emf, dtype=complex))


def star_by_meshes(E, Z, line=0, neutral=None) -> np.ndarray:
    """I_R, I_S, I_T: dos mallas entre fases y, con neutro, otra que vuelve por él."""
    loops, impedances, emf = [[1, -1, 0], [0, 1, -1]], [z + line for z in Z], list(E)
    if neutral is not None:
        loops = [[*loop, 0] for loop in loops] + [[0, 0, 1, 1]]
        impedances, emf = [*impedances, neutral], [*emf, 0]
    return solve_meshes(loops, impedances, emf)[:3]


def delta_by_meshes(E, Z, line=0) -> np.ndarray:
    """I_R, I_S, I_T, I_RS, I_ST, I_TR: dos mallas por la red y la del triángulo."""
    loops = [[1, -1, 0, 1, 0, 0], [0, 1, -1, 0, 1, 0], [0, 0, 0, 1, 1, 1]]
    return solve_meshes(loops, [line] * 3 + list(Z), [*E, 0, 0, 0])


def random_impedance(rng) -> complex:
    return complex(rng.uniform(0.5, 40), rng.uniform(-30, 30))


@pytest.mark.parametrize("seed", range(40))
def test_random_loads_against_meshes(seed):
    rng = random.Random(seed)
    U, sequence, origin = rng.uniform(100, 1000), rng.choice([1, -1]), rng.choice(["ST", "RS"])
    E, Z = sources(U, sequence, origin), [random_impedance(rng) for _ in PHASES]
    line = rng.choice([0, complex(rng.uniform(0.01, 1), rng.uniform(0, 1))])
    options = {"line": line, "sequence": "directa" if sequence == 1 else "inversa", "origin": origin}

    for neutral in (None, 0, complex(rng.uniform(0.1, 3), rng.uniform(0, 2))):
        found, I = three_phase(volts(U), Z, neutral=neutral, **options), star_by_meshes(E, Z, line, neutral)
        assert [getattr(found, f"I{x}").magnitude for x in PHASES] == pytest.approx(list(I), rel=1e-9)
        assert found.IN.magnitude == pytest.approx(sum(I), abs=1e-9 * max(abs(I)))
        # V_N − V_N' = Z·I + Z_L·I − E en cualquier fase
        assert found.UNN.magnitude == pytest.approx((Z[0] + line) * I[0] - E[0], abs=1e-8 * U)
        powers(found, sum(z * abs(i) ** 2 for z, i in zip(Z, I)), sum(e * i.conjugate() for e, i in zip(E, I)))

    found, I = three_phase(volts(U), Z, "triangulo", **options), delta_by_meshes(E, Z, line)
    assert [getattr(found, f"I{x}").magnitude for x in (*PHASES, *SIDES)] == pytest.approx(list(I), rel=1e-9)
    powers(found, sum(z * abs(i) ** 2 for z, i in zip(Z, I[3:])), sum(e * i.conjugate() for e, i in zip(E, I)))


def powers(found, load: complex, network: complex):
    """La potencia de la carga y la de la red, y su diferencia, que es la de la línea y el neutro."""
    size = abs(network)
    assert found.S.magnitude == pytest.approx(load, abs=1e-9 * size)
    assert found.Sg.magnitude == pytest.approx(network, abs=1e-9 * size)
    assert sum(found.losses.values()) == pytest.approx(network - load, abs=1e-8 * size)
    assert found.P.magnitude == found.S.magnitude.real and found.Q.magnitude == found.S.magnitude.imag


# --- Problemas de clase ---

def test_star_and_delta_in_parallel_inverse_sequence():
    """400 V, inversa: una estrella de 17,32 + 10j Ω y un triángulo de 7,07 + 7,07j Ω."""
    star = three_phase(volts(400), polar(20, 30), sequence="inversa")
    delta = three_phase(volts(400), polar(10, 45), load="triangulo", sequence="inversa")
    check(delta, IRS=(40, -165), IST=(40, -45), ITR=(40, 75))
    total = [(getattr(star, f"I{x}") + getattr(delta, f"I{x}")).magnitude for x in PHASES]
    assert total == pytest.approx([polar(80.50, a) for a in (-132.87, -12.87, 107.13)], abs=0.02)
    S = (star.S + delta.S).magnitude / 1000
    assert S == pytest.approx(40.87 + 37.95j, abs=0.01)
    assert module.power_factor(S) == pytest.approx(0.733, abs=5e-4)


def test_delta_behind_a_line():
    """400 V, directa, línea de 0,2 + 0,4j Ω y triángulo de 24 + 18j Ω."""
    c = three_phase(volts(400), 24 + 18j, load="triangulo", line=0.2 + 0.4j)
    check(c, IR=(22.20, 52.03), IS=(22.20, -67.97), IT=(22.20, 172.03), IRS=(12.82, 82.03),
          IST=(12.82, -37.97), ITR=(12.82, -157.97), URSp=(384.5, 118.90))
    assert c.S.magnitude / 1000 == pytest.approx(11.83 + 8.87j, abs=0.005)
    assert c.Sg.magnitude / 1000 == pytest.approx(12.13 + 9.46j, abs=0.01)
    assert c.losses["line"] / 1000 == pytest.approx(0.30 + 0.59j, abs=0.005)
    assert c.pf == pytest.approx(0.8) and module.power_factor(c.Sg.magnitude) == pytest.approx(0.788, abs=5e-4)


@pytest.mark.parametrize("sequence, expected", [
    ("directa", {"IRS": -36.87, "IST": -156.87, "ITR": 83.13, "IR": -66.87, "IS": 173.13, "IT": 53.13}),
    ("inversa", {"IRS": -36.87, "IST": 83.13, "ITR": -156.87, "IR": -6.87, "IS": 113.13, "IT": -126.87}),
])
def test_both_sequences_with_u_rs_at_zero(sequence, expected):
    """380 V, triángulo de 10∠36,87° Ω y U_RS a 0°."""
    c = three_phase(volts(380), polar(10, 36.8699), load="triangulo", sequence=sequence, origin="RS")
    check(c, **{name: (38 if len(name) == 3 else 65.82, angle) for name, angle in expected.items()})


def test_generator_line_and_star():
    """400 V en el generador, línea de 0,05 + 0,3j Ω y estrella de 4,5 + 9j Ω; y con otra línea, a 440 V."""
    c = three_phase(volts(400), 4.5 + 9j, line=0.05 + 0.3j)
    assert abs(c.IR.magnitude) == pytest.approx(22.31, abs=0.01)
    assert c.S.magnitude / 1000 == pytest.approx(6.72 + 13.43j, abs=0.01)
    assert c.Sg.magnitude / 1000 == pytest.approx(6.79 + 13.88j, abs=0.01)
    assert abs(c.URSp.magnitude) == pytest.approx(388.75, abs=0.05)
    c = three_phase(volts(440), 4.5 + 9j, line=0.5 + 3j)
    assert abs(c.IR.magnitude) == pytest.approx(19.54, abs=0.01)
    assert abs(c.URSp.magnitude) == pytest.approx(340.6, abs=0.1)


def test_unbalanced_star_without_neutral():
    c = three_phase(volts(400), UNBALANCED)
    check(c, IR=(33.54, 87.83), IS=(21.30, -39.90), IT=(26.54, -131.57),
          URNp=(335.41, 87.83), USNp=(212.98, -3.03), UTNp=(187.66, -176.57))
    assert c.S.magnitude == pytest.approx(18400 - 800j, abs=1)
    assert c.IN.magnitude == 0


def test_neutral_voltage_and_its_sign():
    """U_NN' = V_N − V_N', con N en la red y N' en la carga; al revés, U_N'N, cambia de signo.

    A mano, por el método de los nudos: V_N' = ΣE·Y/ΣY = 104,9949 ∠ −96,94° V respecto a N. Con dos
    decimales es 104,99; 105,00 salía de redondear dos veces (104,9949 → 104,995 → 105,00).
    """
    c = three_phase(volts(400), UNBALANCED)
    E, Y = sources(400), [1 / z for z in UNBALANCED]
    load_neutral = sum(e * y for e, y in zip(E, Y)) / sum(Y)
    assert abs(load_neutral) == pytest.approx(104.9949, abs=5e-5)
    assert math.degrees(cmath.phase(load_neutral)) == pytest.approx(-96.94, abs=0.005)
    assert c.UNN.magnitude == pytest.approx(-load_neutral)
    check(c, UNN=(104.9949, 83.06))
    # Las tres fases dicen lo mismo: U_R'N' = U_RN + U_NN'
    for x in PHASES:
        assert getattr(c, f"U{x}Np").magnitude == pytest.approx((getattr(c, f"U{x}N") + c.UNN).magnitude)
    text = format_result(c)
    assert "U_NN' = 104.99 ∠ 83.06° V" in text and "104.99 ∠ -96.94° V" in text and "105" not in text


def test_unbalanced_star_with_neutral_and_delta():
    c = three_phase(volts(400), UNBALANCED, neutral=0)
    check(c, IR=(23.094, 90), IS=(23.094, -66.87), IT=(32.660, -105), IN=(29.697, -88.81))
    assert c.S.magnitude == pytest.approx(14933 - 2133j, abs=1) and c.UNN.magnitude == 0
    d = three_phase(volts(400), UNBALANCED, load="triangulo")
    check(d, IRS=(40, 120), IST=(40, -36.87), ITR=(56.569, -75), IR=(95.767, 111.21), IS=(78.376, -48.43),
          IT=(35.217, -119.53))


# --- Convenios ---

def test_origin_only_turns_the_angles():
    a, b = (three_phase(volts(400), UNBALANCED, neutral=1, line=0.1j, origin=origin) for origin in ("ST", "RS"))
    assert a.UST.magnitude == pytest.approx(400) and b.URS.magnitude == pytest.approx(400)
    for name in ("IR", "IS", "IT", "IN", "UNN", "URNp"):
        assert getattr(b, name).magnitude == pytest.approx(getattr(a, name).magnitude * polar(1, -120))
    assert b.S.magnitude == pytest.approx(a.S.magnitude)


def test_phase_voltage_and_default_origin():
    a = three_phase(volts(400), UNBALANCED)
    b = three_phase(volts(400 / math.sqrt(3)), UNBALANCED, voltage="fase")
    assert a.data.origin == "ST" and a.IS.magnitude == pytest.approx(b.IS.magnitude)
    assert "U_F = 230.94 V" in format_result(b)


def test_balanced_load_does_not_move_the_neutral():
    c = three_phase(volts(400), 8 + 6j, line=0.1)
    assert abs(c.UNN.magnitude) < 1e-9 and "U_NN' = 0" in format_result(c)
    assert "equilibrada" in format_result(c) and "desequilibrada" not in format_result(c)


# --- En la Hoja ---

def test_in_the_sheet():
    text = ("Z_R = 10 [ohm]\nZ_S = 8 + 6j [ohm]\nZ_T = 5 - 5j [ohm]\n"
            "c = trifasica(400 [V], [Z_R, Z_S, Z_T])\n")
    assert abs(last(text + "c.IR").value.magnitude) == pytest.approx(33.5406, abs=1e-3)
    assert "18.417 kVA" in short_result(last(text).value)
    assert result_text(last(text + "c.Q")).endswith("VAr")
    matrix = last("c = trifasica(400 [V], [10, 8+6j, 5-5j])").value       # sin unidad, en ohmios
    assert matrix.S.magnitude == pytest.approx(18400 - 800j)
    assert last("trifasica(0.4 [kV], 10 [ohm]).P").value.to("kW").magnitude == pytest.approx(16)


def test_uncertainty_sweep_and_solver():
    measured = last("U = 400 ± 4 [V]\nP = trifasica(U, 10 [ohm]).P")
    assert measured.uncertainty.u == pytest.approx(2 * 4 / 400 * 16000)       # P va con U²
    results, _, _ = solve_sheet("R = 10 [ohm]\nP = trifasica(400 [V], R).P\nbarrido(R, 10 [ohm], 20 [ohm], P, n=3)")
    assert results[-1].error is None and "3 puntos" in format_result(results[-1].value)
    _, session, _ = solve_sheet("trifasica(400 [V], R).P = 8 [kW]\nR ~ 15 [ohm]")
    assert session["R"].to("ohm").magnitude == pytest.approx(20)


def test_spanish_and_english_names():
    one = calculate("three_phase(400, 10, load='delta', sequence='negative', voltage='line', origin='RS')")
    two = calculate("trifasica(400, 10, carga='triangulo', secuencia='inversa', tension='linea', origen='RS')")
    assert one.IR.magnitude == two.IR.magnitude
    assert "carga: str" in signature_hint("trifasica") and "fp: float" in signature_hint("compensar")


@pytest.mark.parametrize("call, message", [
    ("trifasica(400, 10, carga='poligono')", "La carga no puede ser «poligono»"),
    ("trifasica(400, 10, secuencia='RST')", "La secuencia no puede ser"),
    ("trifasica(400, 10, origen='RN')", "El origen de ángulos"),
    ("trifasica(400, 10, tension='eficaz')", "La tensión no puede ser"),
    ("trifasica(400, [10, 20])", "o tres: [Z_R, Z_S, Z_T]"),
    ("trifasica(400, [10, 20], carga='triangulo')", "o tres: [Z_RS, Z_ST, Z_TR]"),
    ("trifasica(400, [10, 0, 5])", "Z_S vale 0"),
    ("trifasica(-400, 10)", "La tensión tiene que ser un número mayor que 0"),
    ("trifasica(unidad(400, 'A'), 10)", "La tensión no puede ser «400 A»: lleva una unidad como [V]"),
    ("trifasica(400, 10, carga='triangulo', neutro=0)", "no tiene neutro"),
    ("trifasica(400, inf)", "Z_R no puede ser infinito"),
    ("compensar(20000, 0.95, 50)", "hacen falta la tensión de línea"),
    ("compensar('x', 0.95, 50)", "compensar pide el resultado de trifasica"),
    ("compensar(trifasica(400, 3+4j), 1.2, 50)", "El cos φ tiene que ir de 0 a 1"),
    ("compensar(trifasica(400, 3+4j), 0.95, 0)", "La frecuencia tiene que ser"),
    ("compensar(trifasica(400, 3+4j), 0.95, 50, tension=400)", "ya lleva su tensión"),
    ("compensar(trifasica(400, 3+4j), 0.5, 50)", "ya tiene cos φ = 0.600"),
    ("compensar(trifasica(400, 3-4j), 0.95, 50)", "ya es capacitiva"),
    ("compensar(trifasica(400, 4j), 0.95, 50)", "no consume potencia activa"),
])
def test_clear_errors(call, message):
    with pytest.raises(ValueError) as error:
        calculate(call)
    assert message in str(error.value)


@pytest.mark.parametrize("call, found", [
    ("compensar(30 [kW], 0.7, 0.95, 400 [V], 50 [Hz])", "El cos φ que hay ahora no puede ser «50 Hz»: es un número sin unidad"),
    ("compensar(0.95, 30 [kW], 50 [Hz], 400 [V], 0.7)", "El cos φ no puede ser «30 kW»"),
    ("compensar(30 [kW], 0.95, 400 [V], 50 [Hz], 0.7)", "La frecuencia no puede ser «400 V»: lleva una unidad como [Hz]"),
    ("compensar(400 [V], 0.95, 50 [Hz], 30 [kW], 0.7)", "La tensión no puede ser «30 kW»: lleva una unidad como [V]"),
    ("compensar(30 [kW], 95, 50 [Hz], 400 [V], 0.7)", "El cos φ tiene que ir de 0 a 1"),
    ("compensar(30 [kW], 0.95, 50 [Hz], 400 [V])", "hacen falta la tensión de línea y el cos φ que hay ahora"),
    ("compensar(30 [kW], 0.95)", "A la función le faltan datos: f"),
    ("compensar(30 [kW])", "A la función le faltan datos: fp, f"),
    ("compensar(30 [kW], 0.95, 50 [Hz], 0.7, tension=400 [V])", "El dato «tension» está dos veces"),
    ("compensar(30 [kW], cosfi=0.95, f=50 [Hz])", "La función no tiene ningún dato llamado «cosfi»"),
    ("trifasica(10 [ohm], 400 [V])", "La tensión no puede ser «10 Ω»: lleva una unidad como [V]"),
    ("trifasica(400 [V])", "A la función le faltan datos: Z"),
    ("trifasica(400 [V], 10 [V])", "Z_R no puede ser «10 V»: lleva una unidad como [ohm]"),
])
def test_a_wrong_call_shows_a_good_one(call, found):
    """Con los datos en otro orden, o si falta uno, el error enseña una llamada que funciona."""
    error = evaluate_sheet(call)[0][0].error
    text, example = error.split(". Se escribe así: ")
    assert text.startswith((found, "Con la potencia " + found))
    assert example.startswith(call.split("(")[0])
    assert evaluate_sheet(example)[0][0].error is None


# --- Condensadores ---

@pytest.mark.parametrize("P, now, target, U, f", [(20e3, 0.7, 0.95, 400, 50), (3e3, 0.5, 1, 230, 60)])
def test_battery_against_the_class_formula(P, now, target, U, f):
    """C_Δ = P(tan φ₁ − tan φ₂)/(3·ω·U_L²) y C_λ = P(tan φ₁ − tan φ₂)/(ω·U_L²)."""
    Qc = P * (math.tan(math.acos(now)) - math.tan(math.acos(target)))
    b = compensate(Q_(P, "watt"), target, Q_(f, "Hz"), voltage=volts(U), from_pf=now)
    assert b.CD.to("farad").magnitude == pytest.approx(Qc / (3 * 2 * math.pi * f * U ** 2))
    assert b.CY.to("farad").magnitude == pytest.approx(Qc / (2 * math.pi * f * U ** 2))
    assert b.Qc.magnitude == pytest.approx(-Qc) and b.pf == pytest.approx(target) and b.notice is None
    assert b.before.pf == pytest.approx(now) and b.before.P.magnitude == pytest.approx(P)
    # La corriente baja en la misma proporción que |S|
    assert abs(b.after.IR.magnitude) == pytest.approx(P / target / math.sqrt(3) / U)


@pytest.mark.parametrize("seed", range(10))
def test_battery_is_checked_by_meshes(seed):
    """Los condensadores en paralelo con cada lado del triángulo, resueltos por mallas, dan el cos φ pedido."""
    rng = random.Random(seed)
    Z, line, target = [complex(rng.uniform(5, 20), rng.uniform(15, 30)) for _ in SIDES], 0, rng.uniform(0.9, 0.99)
    b = compensate(three_phase(volts(400), Z, load="triangulo", line=line), target, Q_(50, "Hz"))
    admittance = 2j * math.pi * 50 * b.CD.to("farad").magnitude
    I = delta_by_meshes(sources(400), [1 / (1 / z + admittance) for z in Z], line)
    S = sum(e * i.conjugate() for e, i in zip(sources(400), I))
    assert S.real / abs(S) == pytest.approx(target) and S.imag > 0
    assert [getattr(b.after, f"I{x}").magnitude for x in PHASES] == pytest.approx(list(I[:3]))
    assert b.star.S.magnitude == pytest.approx(b.after.S.magnitude)
    assert "desequilibrada" in b.notice


def test_battery_behind_a_line():
    """Con línea sube la tensión de la carga. Equilibrada, el cos φ no cambia, porque Z y C ven la misma."""
    b = compensate(three_phase(volts(400), 24 + 18j, load="triangulo", line=0.2 + 0.4j), 0.95, Q_(50, "Hz"))
    assert b.pf == pytest.approx(0.95) and b.notice is None
    assert abs(b.after.URSp.magnitude) > abs(b.before.URSp.magnitude)
    assert abs(b.after.losses["line"]) < abs(b.before.losses["line"])
    assert "cos φ de la red" in format_result(b)


def test_battery_warnings():
    leading = last("b = compensar(20 [kW], 0.95, 50 [Hz], tension=400 [V], desde=0.7, caracter='c')")
    assert "pasa a ser capacitiva" in leading.warning and leading.value.after.Q.magnitude < 0
    phases = last("b = compensar(trifasica(400 [V], [10, 8+6j, 5+5j]), 0.99, 50 [Hz])")
    assert "desequilibrada" in phases.warning and "ya capacitivas: R" in phases.warning
    assert last("b = compensar(20 [kW], 0.95, 50 [Hz], tension=400 [V], desde=0.7)").warning is None


def test_battery_frequency_and_fields():
    a = calculate("compensar(20000, 0.95, 50, tension=400, desde=0.7)")
    b = compensate(Q_(20, "kW"), 0.95, Q_(100 * math.pi, "rad/s"), voltage=volts(400), from_pf=0.7)
    assert a.CD.magnitude == pytest.approx(b.CD.magnitude)
    assert calculate("compensar(20000, 0.95, 50, tension=400, desde=0.7).despues.fp") == pytest.approx(0.95)
    text = format_result(a)
    assert "C_Δ = 91.716 µF · C_λ = 275.15 µF · cos φ = 0.95 (i)" in text and "✓" in text


# --- Los pasos y LaTeX ---

def test_steps_on_the_screen():
    text = format_result(three_phase(volts(400), UNBALANCED))
    assert "I_R = (U_RN − U_N'N)/Z_R = (335.41 ∠ 87.83° V)/(10 Ω) = 33.541 ∠ 87.83° A" in text
    assert "S = S_R + S_S + S_T = (18.4 - 0.8j) kVA" in text
    assert "+ U_TN/Z_T)/(1/Z_R + 1/Z_S + 1/Z_T)" in text
    delta = format_result(three_phase(volts(400), UNBALANCED, load="triangulo"))
    assert "I_R = I_RS − I_TR = 95.767 ∠ 111.21° A" in delta


def test_latex_has_the_same_numbers():
    formula, blocks = latex_result(three_phase(volts(400), UNBALANCED))
    text = "\n".join(blocks)
    assert r"\overline{S}" in formula and r"\toprule" in text and r"\overline{U}_{N'N}" in text
    assert r"\num{104.99}" in text and r"\num{33.541}" in text and "U_ST" not in text
    formula, blocks = latex_result(compensate(Q_(20, "kW"), 0.95, 50, voltage=volts(400), from_pf=0.7))
    assert r"C_{\Delta}" in formula and r"\overline{Y}_{\Delta}" in "\n".join(blocks)


# --- El circuito de ejemplo ---

def test_example_circuit_is_the_same_load():
    """El circuito dibujado, con su tensión de fase redondeada, da lo mismo que trifasica()."""
    solution = solve(read_circuit(Path(__file__).parents[1] / "examples" / "trifasica.sxc"))
    currents = {part.label: solution.currents[k] for k, part in enumerate(solution.parts)}
    c = three_phase(volts(400), UNBALANCED)
    for x in PHASES:
        assert currents[f"Z_{x}"] == pytest.approx(getattr(c, f"I{x}").magnitude, rel=1e-5)
