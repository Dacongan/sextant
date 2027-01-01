"""Tests del resolvedor de sistemas (solver.solve_system): bloques, unidades, complejos y errores."""

import pytest

from sextant.modules.units import Q_
from sextant.sheet import replace_units
from sextant.solver import _bare_name, blocks, solve_system, split_equation, system_unknowns


def equations(text: str) -> list[tuple[int, str, str]]:
    """Una ecuación por línea, con los corchetes traducidos como lo hará la Hoja."""
    found = []
    for line, code in enumerate(text.strip().splitlines(), 1):
        left, right = split_equation(code)
        whole = _bare_name(left) is not None   # «W = m*(h1 - h2) [kW]»: la unidad es de todo
        found.append((line, replace_units(left, whole=False), replace_units(right, whole=whole)))
    return found


def solve(text: str, **options):
    return solve_system(equations(text), **options)


def m(q, unit: str) -> float:
    return q.to(unit).magnitude


# --- Bloques ---

def test_linear_system():
    r = solve("x + y = 3\nx - y = 1")
    assert r.values["x"] == pytest.approx(2) and r.values["y"] == pytest.approx(1)
    assert r.blocks == [(["x", "y"], [1, 2], "scipy root")]
    assert r.solved == {1: "x", 2: "y"} or r.solved == {1: "y", 2: "x"}


def test_any_order_and_minimal_blocks():
    text = """c = a + b
a = 2 [m]
b^2 = a*3 [m]
d*c = 10 [m^2]
x^2 + y^2 = 25
x*y = 12"""
    eqs = equations(text)
    order = blocks(eqs, system_unknowns(eqs, {}))
    sizes = [len(names) for _, names in order]
    assert sorted(sizes) == [1, 1, 1, 1, 2]
    names = [n for _, ns in order for n in ns]
    assert names.index("a") < names.index("b") < names.index("c") < names.index("d")

    r = solve(text, guesses={"x": 4})
    assert m(r.values["b"], "m") == pytest.approx(6 ** 0.5)
    assert m(r.values["d"], "m") == pytest.approx(10 / (2 + 6 ** 0.5))
    assert r.values["x"] == pytest.approx(4) and r.values["y"] == pytest.approx(3)
    assert max(res for _, res in r.residuals) < 1e-8


def test_reserved_name_assigned_by_a_line_is_an_unknown():
    r = solve("F = m_1*g\ng = 9.8\nm_1 = 2")
    assert r.values["F"] == pytest.approx(19.6)


def test_definition_used_backwards():
    # Como en EES: a = b + c sirve también para sacar c si a se conoce por otra línea.
    r = solve("a = b + c\n2*a = 10\nb = 2")
    assert r.values["a"] == pytest.approx(5) and r.values["c"] == pytest.approx(3)


def test_definition_cycle_is_iterated():
    r = solve("a = b + 1\nb = 2*a")
    assert r.values["a"] == pytest.approx(-1) and r.values["b"] == pytest.approx(-2)


# --- Termo dentro de las ecuaciones ---

def test_rankine_turbine_with_states():
    r = solve("""h2 = estado('Water', P=P2, s=s1).h
s1 = estado('Water', P=P1, T=T1).s
P1 = 10 [bar]
T1 = 300 [C]
P2 = 0.1 [bar]
W = m*(h1 - h2) [kW]
h1 = estado('Water', P=P1, T=T1).h
3 [MW] = m*(h1 - h2)""")
    assert m(r.values["h1"], "kJ/kg") == pytest.approx(3051.6324, rel=1e-5)   # NIST, ver test_validation.py
    assert m(r.values["W"], "kW") == pytest.approx(3000)
    assert m(r.values["m"], "kg/s") == pytest.approx(3000 / m(r.values["h1"] - r.values["h2"],
                                                             "kJ/kg"))


def test_unknown_inside_a_state_starts_in_the_unit_of_its_argument():
    text = "estado('Water', P=P1, T=T2).h = 3051.6 [kJ/kg]\nP1 = 10 [bar]"
    for guesses in ({"T2": Q_(200, "degC")}, {}):   # T=... va en °C: no hace falta valor inicial
        r = solve(text, guesses=guesses)
        assert f"{r.values['T2'].units}" == "degree_Celsius"
        assert m(r.values["T2"], "degC") == pytest.approx(300, abs=0.1)


@pytest.mark.parametrize("text, unit", [
    ("s1 = 7.8 [kJ/kg/K]\nestado('Water', P=q, T=440 [C]).s = s1", "bar"),          # sola
    ("s1 = 7.8 [kJ/kg/K]\ne = estado('Water', P=q, T=440 [C])\ne.s = s1", "bar"),   # en un bloque
    ("s1 = 7.8 [kJ/kg/K]\nstate('Water', P=q, T=440 [C]).s = s1", "bar"),           # en inglés
    ("gas_ideal('Air', P=q, T=300 [C]).s = 4.2 [kJ/kg/K]", "bar"),
    ("sat(P=q).hfg = 2000 [kJ/kg]", "bar"),
    ("aire(T=q, HR=50).h = 50 [kJ/kg]", "degC"),
])
def test_unknown_argument_comes_out_with_its_unit(text, unit):
    """P4 salía «5.823», sin unidad, o pedía un valor inicial en °C para una presión."""
    from sextant.solver import relative_residual

    r = solve(text)
    assert r.values["q"].units == Q_(1, unit).units
    line, left, right = equations(text)[-1]
    assert relative_residual(left, right, r.values) < 1e-8


def test_unit_deduced_from_another_equation_is_kept():
    # P2 se resta a una presión: su unidad sale de ahí, como antes, y no de estado(P=P2).
    r = solve("h2 = estado('Water', P=P2, T=440 [C]).h\nW = 5 [m^3/kg]*(P2 - 1 [bar])\nW = h2")
    assert m(r.values["W"], "kJ/kg") == pytest.approx(m(r.values["h2"], "kJ/kg"))
    assert m(r.values["P2"], "bar") == pytest.approx(7.7059, abs=1e-3)


def test_without_solution_from_the_start_asks_for_a_guess_in_its_unit():
    # El agua no llega a ese calor latente a ninguna presión: falla en cualquier sistema.
    with pytest.raises(ValueError, match=r"q ~ … \[bar\]"):
        solve("sat(P=q).hfg = 9000 [kJ/kg]")
    r = solve("estado('Water', P=5 [bar], h=h2).s = 7.5 [kJ/kg/K]", guesses={"h2": Q_(2900, "kJ/kg")})
    assert r.values["h2"].units == Q_(1, "kJ/kg").units and m(r.values["h2"], "kJ/kg") > 2700


def test_state_object_inside_a_block():
    # e es un estado (no un número): se calcula, no se itera.
    r = solve("e = estado('Water', P=10 [bar], T=T2)\ne.h = 3051.6 [kJ/kg]",
              guesses={"T2": Q_(250, "degC")})
    assert m(r.values["T2"], "degC") == pytest.approx(300, abs=0.1)
    assert m(r.values["e"].h, "kJ/kg") == pytest.approx(3051.6)


def test_guess_and_limits_with_states():
    r = solve("s1 = estado('Water', P=10 [bar], T=300 [C]).s\n"
              "estado('Water', P=P2, s=s1).h = 2300 [kJ/kg]",
              guesses={"P2": Q_(0.5, "bar")}, limits={"P2": (Q_(0.01, "bar"), Q_(5, "bar"))})
    assert 0.01 < m(r.values["P2"], "bar") < 5


# --- Complejos ---

def test_ac_circuit_complex_unknowns():
    r = solve("""V = 230
Z1 = 10 + 5j
Z2 = -8j
Z3 = 4
V = Z1*I1 + Z3*(I1 - I2)
0 = Z2*I2 + Z3*(I2 - I1)""")
    i1, i2 = r.values["I1"], r.values["I2"]
    assert 230 == pytest.approx((10 + 5j) * i1 + 4 * (i1 - i2))
    assert abs(-8j * i2 + 4 * (i2 - i1)) < 1e-9
    assert "complejo" in r.blocks[-1][2]


def test_ac_circuit_with_units_deduces_amperes():
    r = solve("""V = 230 [V]
(10 + 5j) [ohm]*I1 + 4 [ohm]*(I1 - I2) = V
0 [V] = -8j [ohm]*I2 - 4 [ohm]*(I1 - I2)""")
    assert r.values["I1"].units == Q_(1, "A").units
    assert r.values["I1"].magnitude == pytest.approx(16.34015 - 4.20883j, abs=1e-4)


# --- Unidades, límites y valores iniciales ---

def test_unit_attached_to_the_unknown():
    r = solve("P*V_1 [L] = 2 [kJ]\nP = 2 [bar]")
    assert r.values["V_1"].units == Q_(1, "L").units
    assert r.values["V_1"].magnitude == pytest.approx(10)


def test_limits_choose_the_root():
    assert solve("x^2 = 4", limits={"x": (None, 0)}).values["x"] == pytest.approx(-2)
    assert solve("x^2 = 4", guesses={"x": -1}).values["x"] == pytest.approx(-2)
    r = solve("x^2 + y = 4\nx - y = 2", limits={"x": (0, None)})
    assert r.values["x"] == pytest.approx(2) and r.values["y"] == pytest.approx(0, abs=1e-9)
    assert "límites" in r.blocks[0][2]


def test_guess_for_a_name_that_is_not_an_unknown():
    with pytest.raises(ValueError, match="no es una incógnita"):
        solve("x = 2", guesses={"y": 1})


# --- Errores ---

def test_too_many_equations():
    with pytest.raises(ValueError, match=r"3 ecuaciones y 2 incógnitas: sobran ecuaciones \(líneas 3\)"):
        solve("x + y = 3\nx - y = 1\n2*x = 4")


def test_too_few_equations():
    with pytest.raises(ValueError, match="faltan ecuaciones para z"):
        solve("x + y + z = 3\nx - y = 1")


def test_units_that_do_not_match_say_the_line():
    with pytest.raises(ValueError, match="Línea 3: las unidades no cuadran: m frente a s") as info:
        solve("a = 2 [m]\nb = 3 [s]\nc = a + b")
    assert info.value.line == 3


def test_block_that_does_not_converge():
    with pytest.raises(ValueError, match=r"no converge"):
        solve("x^2 + y^2 = -1\nx = y")


def test_matrix_in_the_sheet_does_not_break_the_system():
    # Antes: «Línea 1: Sintaxis no válida», porque las incógnitas se buscaban sin traducir la matriz.
    eqs = [(1, "Y", "[1 2; 3 4]"), (2, "x", "2"), (3, "z*x", "10")]
    assert system_unknowns(eqs, {}) == ["Y", "x", "z"]
    values = solve_system(eqs).values
    assert values["Y"][1, 0] == 3 and values["z"] == pytest.approx(5)


def test_split_equation_ignores_equals_inside_double_quoted_text():
    code = 'r = edo("y\'\' + 4*y = 0", "y(0)=1, y\'(0)=0")'
    assert split_equation(code) == ("r", 'edo("y\'\' + 4*y = 0", "y(0)=1, y\'(0)=0")')


# --- Residuos ---

def test_wrong_solution_has_a_large_residual(monkeypatch):
    """Si un bloque saliera mal resuelto, el residuo lo delata."""
    monkeypatch.setattr("sextant.solver._solve_block",
                        lambda *args: ({"x": 5.0, "y": 1.0}, "prueba"))
    r = solve("x + y = 3\nx - y = 1\nphi [deg] = x")
    residuals = dict(r.residuals)
    assert residuals[1] == pytest.approx(0.5) and residuals[2] == pytest.approx(0.75)
    assert residuals[3] < 1e-9


BALANCE = """m = 77.39 [kg/s]
h1 = 3349.63 [kJ/kg]
m*(h1 - h2) - W = 0 [kW]
W = 0.1374*m*(h2 + h3)
h3 = 0.713*h2 + W/m/7.3"""
STARTS = {"h2": Q_(2500, "kJ/kg"), "W": Q_(1000, "kW"), "h3": Q_(2000, "kJ/kg")}


def test_equation_equal_to_zero_is_compared_with_its_terms():
    """Antes, el error de redondeo se dividía entre sí mismo: residuo 1 en una ecuación bien resuelta."""
    assert max(residual for _, residual in solve(BALANCE, guesses=STARTS).residuals) < 1e-12


@pytest.mark.parametrize("equation", [
    "m*(h1 - h2) - W = 0 [kW]", "0 [kW] = m*(h1 - h2) - W", "-(W - m*(h1 - h2))/2 = 0 [kW]",
])
def test_equation_equal_to_zero_badly_solved_is_still_noticed(equation):
    from sextant.solver import TOLERANCE, relative_residual

    (_, left, right), = equations(equation)
    values = {"m": Q_(77.39, "kg/s"), "h1": Q_(3349.63, "kJ/kg"), "h2": Q_(2701.6, "kJ/kg")}
    exact = values["m"] * (values["h1"] - values["h2"])
    for error in (1e-6, 1e-3, 0.5):   # W con ese error relativo
        residual = relative_residual(left, right, values | {"W": exact * (1 + error)})
        assert residual > TOLERANCE and residual < 1
    assert relative_residual(left, right, values | {"W": exact}) < 1e-12
