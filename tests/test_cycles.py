"""Ciclos: el modelo, los archivos .sxt, los datos que faltan o sobran y la solución frente a CoolProp. Los datos son inventados."""
import random
from pathlib import Path

import pytest
from test_i18n import english
from typer.testing import CliRunner

from sextant.cli import app
from sextant.cycle_equations import sheet_text
from sextant.cycle_file import FORMAT, cycle_text, parse_cycle, read_cycle, write_cycle
from sextant.cycle_report import report
from sextant.cycle_solver import _with, balance, data_message, missing_and_extra, solve_cycle
from sextant.cycles import Cycle, Device, Pipe, check, datum, numbered
from sextant.sheet import read_sheet, solve_sheet

FOLDER = Path(__file__).parent.parent / "examples"
REHEAT = read_cycle(FOLDER / "rankine_recalentamiento.sxt")
COLD = read_cycle(FOLDER / "frigorifico.sxt")
GAS = read_cycle(FOLDER / "brayton.sxt")


def change(cycle: Cycle, *changes) -> Cycle:
    """El ciclo con varios datos cambiados: (número de tubería, equipo o None, campo, texto)."""
    for one in changes:
        cycle = _with(cycle, *one)
    return cycle


def solved(cycle: Cycle):
    solution, = solve_cycle(cycle)
    return solution


def kj(value) -> float:
    return value.to("kJ/kg").magnitude


def rankine(P, T, condenser, eta_t=1.0, eta_p=1.0, power="") -> Cycle:
    """Un Rankine simple: presiones en bar y T en °C."""
    return Cycle([Device("pump", "B", eta=f"{eta_p}"), Device("boiler", "Cal"), Device("turbine", "T", eta=f"{eta_t}"),
                  Device("condenser", "Con")],
                 [Pipe("Con", "B", x="0"), Pipe("B", "Cal"), Pipe("Cal", "T", P=f"{P}", T=f"{T}"),
                  Pipe("T", "Con", P=f"{condenser}")], power=power)


# --- El modelo ---

def test_numbers_follow_the_fluid():
    """El 1 entra en la bomba o en el compresor, y se puede cambiar."""
    assert [(n, pipe.end) for n, pipe in numbered(REHEAT)] == \
        [(1, "B"), (2, "Caldera"), (3, "TA"), (4, "Rec"), (5, "TB"), (6, "Cond")]
    assert [(n, pipe.end) for n, pipe in numbered(COLD)] == [(1, "C"), (2, "Cond"), (3, "V"), (4, "Evap")]
    other = COLD._replace(pipes=[pipe._replace(number=1) if pipe.end == "V" else pipe for pipe in COLD.pipes])
    assert [(n, pipe.end) for n, pipe in numbered(other)] == [(2, "C"), (3, "Cond"), (1, "V"), (4, "Evap")]
    assert solved(other).values["EER"] == pytest.approx(solved(COLD).values["EER"])


@pytest.mark.parametrize("field, text, code", [
    ("P", "80", "80 [bar]"), ("P", "8 MPa", "8 [MPa]"), ("P", "0,08 [bar]", "0.08 [bar]"), ("T", "-10", "-10 [C]"),
    ("eta", "85 %", "85 [%]"), ("eta", "0.85", "0.85"), ("x", "0", "0"), ("power", "1e2 [MW]", "1e2 [MW]"),
])
def test_datum(field, text, code):
    assert datum(field, text) == code


@pytest.mark.parametrize("cycle, message", [
    (Cycle([], []), "no tiene ningún equipo"),
    (COLD._replace(pipes=COLD.pipes[:-1]), "tiene que tener una tubería de entrada y una de salida"),
    (COLD._replace(pipes=[*COLD.pipes, Pipe("C", "Otro")]), "tiene que tener una tubería"),
    (COLD._replace(devices=[*COLD.devices, COLD.devices[0]]), "dos equipos que se llaman «C»"),
    (COLD._replace(devices=[*COLD.devices, *(Device("valve", n) for n in "ab")],
                   pipes=[*COLD.pipes, Pipe("a", "b"), Pipe("b", "a")]), "dos circuitos separados"),
    (COLD._replace(fluid="agua')"), "no es el nombre de un fluido"),
    (Cycle([Device("valve", "neto")], [Pipe("", "neto"), Pipe("neto", "")]), "es el nombre de un resultado"),
    (change(COLD, (1, "T", "-10 [bar]")), r"tubería 1 \(Evap → C\): «bar» no es una unidad de T"),
    (change(COLD, (1, "T", "__import__('os')")), "no se entiende"),
    (change(COLD, (1, "x", "1.2")), "x va de 0 a 1"),
    (change(COLD, ("C", "eta", "80")), "compresor C: η va de 0 a 1"),
    (change(COLD, ("V", "Q", "3 kW")), "válvula V: no lleva el dato Q"),
    (change(GAS, (1, "x", "1")), "un gas ideal no tiene título"),
])
def test_bad_cycles_say_what_is_wrong(cycle, message):
    with pytest.raises(ValueError, match=message):
        check(cycle)


# --- Los archivos ---

@pytest.mark.parametrize("cycle", [REHEAT, COLD, GAS])
def test_file_round_trip(cycle, tmp_path):
    assert parse_cycle(cycle_text(cycle)) == cycle
    assert read_cycle(write_cycle(tmp_path / "ciclo", cycle)) == cycle
    assert (tmp_path / "ciclo.sxt").exists()


@pytest.mark.parametrize("old, new, message", [
    ('"sextant_cycle": 1', f'"sextant_cycle": {FORMAT + 1}', "de un Sextant más nuevo"),
    ('"sextant_cycle": 1', '"sextant_circuit": 1', "no es un ciclo"),
    ('"kind": "valve"', '"kind": "magnet"', "no conoce: «magnet»"),
    ('"eta": "0.8"', '"eta": 0.8', "tiene mal el campo «eta»"),
    ('"T": "40 [C]"', '"Z": "40 [C]"', "tiene mal el campo «Z»"),
    ('"fluid": "R134a"', '"fluid": 3', "no es un ciclo"),
])
def test_damaged_files(old, new, message):
    text = cycle_text(COLD)
    assert old in text
    with pytest.raises(ValueError, match=message):
        parse_cycle(text.replace(old, new))


# --- La solución ---

def test_rankine_gives_the_same_as_the_sheet():
    _, sheet, _ = solve_sheet(read_sheet(FOLDER / "rankine.sx")[0])
    values = solved(rankine(30, 350, 0.1, power="50 [MW]")).values
    assert 100 * values["eta"].to("").magnitude == pytest.approx(sheet["eta"].to("percent").magnitude, rel=1e-9)
    assert values["m"].to("kg/s").magnitude == pytest.approx(sheet["m"].to("kg/s").magnitude, rel=1e-9)
    assert values["e4"].x == pytest.approx(sheet["e4"].x, rel=1e-9)


def test_brayton_gives_the_same_as_the_sheet():
    _, sheet, _ = solve_sheet(read_sheet(FOLDER / "brayton.sx")[0])
    values = solved(GAS).values
    assert 100 * values["eta"].to("").magnitude == pytest.approx(sheet["eta"].to("percent").magnitude, rel=1e-9)
    assert kj(values["w_neto"]) == pytest.approx(kj(sheet["w_neto"]), rel=1e-9)
    assert values["e4"].T.to("K").magnitude == pytest.approx(sheet["e4"].T.to("K").magnitude, rel=1e-9)


@pytest.mark.parametrize("seed", range(12))
def test_rankine_with_reheat_against_coolprop(seed):
    """El mismo ciclo, calculado a mano con PropsSI."""
    from CoolProp.CoolProp import PropsSI

    rng = random.Random(seed)
    P3, P4 = rng.uniform(60, 160), rng.uniform(5, 30)
    T3, T5, P6 = rng.uniform(400, 560), rng.uniform(400, 560), rng.uniform(0.05, 0.5)
    eta, pump = rng.uniform(0.75, 0.95), rng.uniform(0.6, 0.9)
    cycle = change(REHEAT, (3, "P", f"{P3!r} [bar]"), (3, "T", f"{T3!r} [C]"), (4, "P", f"{P4!r} [bar]"), (5, "T", f"{T5!r} [C]"),
                   (6, "P", f"{P6!r} [bar]"), ("TA", "eta", repr(eta)), ("TB", "eta", repr(eta)), ("B", "eta", repr(pump)))

    def water(output, *given):
        return PropsSI(output, *given, "Water")

    def after(h, s, P, eta):
        return h - eta * (h - water("H", "P", P * 1e5, "S", s))

    h1, s1 = (water(o, "P", P6 * 1e5, "Q", 0) for o in "HS")
    h2 = h1 + (water("H", "P", P3 * 1e5, "S", s1) - h1) / pump
    h3, s3 = (water(o, "P", P3 * 1e5, "T", T3 + 273.15) for o in "HS")
    h4 = after(h3, s3, P4, eta)
    h5, s5 = (water(o, "P", P4 * 1e5, "T", T5 + 273.15) for o in "HS")
    h6 = after(h5, s5, P6, eta)
    net, heat = h3 - h4 + h5 - h6 - (h2 - h1), h3 - h2 + h5 - h4

    solution = solved(cycle)
    assert solution.warnings == []
    assert [kj(state.h) for _, _, state in solution.states] == pytest.approx([h / 1000 for h in (h1, h2, h3, h4, h5, h6)], rel=1e-6)
    assert float(solution.values["eta"]) == pytest.approx(net / heat, rel=1e-6)
    assert solution.values["m"].to("kg/s").magnitude == pytest.approx(100e6 / net, rel=1e-6)


@pytest.mark.parametrize("seed", range(12))
def test_refrigeration_against_coolprop(seed):
    from CoolProp.CoolProp import PropsSI

    rng = random.Random(seed)
    fluid = rng.choice(["R134a", "Ammonia", "R290"])
    cold, hot, eta = rng.uniform(-30, 5), rng.uniform(25, 55), rng.uniform(0.65, 0.95)
    cycle = change(COLD, (1, "T", f"{cold!r}"), (3, "T", f"{hot!r}"), ("C", "eta", repr(eta)))._replace(fluid=fluid)
    h1, s1 = (PropsSI(o, "T", cold + 273.15, "Q", 1, fluid) for o in "HS")
    h3, P3 = (PropsSI(o, "T", hot + 273.15, "Q", 0, fluid) for o in "HP")
    work = (PropsSI("H", "P", P3, "S", s1, fluid) - h1) / eta

    values = solved(cycle).values
    assert float(values["EER"]) == pytest.approx((h1 - h3) / work, rel=1e-6)
    assert float(values["COP"]) == pytest.approx(float(values["EER"]) + 1, rel=1e-9)
    assert values["W_C"].to("kW").magnitude == pytest.approx(-12 * work / (h1 - h3), rel=1e-6)


@pytest.mark.parametrize("cycle", [REHEAT, COLD, GAS])
def test_energy_balance(cycle):
    heat, work, change_ = balance(solved(cycle))
    assert heat - work - change_ == pytest.approx(0, abs=1e-6)
    assert (change_ == 0) == (cycle is not GAS)       # el de gas es abierto: los gases salen calientes


def test_pump_with_incompressible_work():
    """Con v·ΔP sale casi lo mismo que con h2s."""
    simple = REHEAT._replace(devices=[REHEAT.devices[0]._replace(incompressible=True), *REHEAT.devices[1:]])
    a, b = solved(simple).values, solved(REHEAT).values
    v = b["e1"].v.to("m^3/kg").magnitude
    assert kj(a["w_B"]) == pytest.approx(-v * (80 - 0.08) * 100 / 0.8, rel=1e-9)
    assert kj(a["w_B"]) != kj(b["w_B"]) and kj(a["w_B"]) == pytest.approx(kj(b["w_B"]), rel=0.01)


def test_pressure_loss_when_both_sides_are_written():
    solution = solved(change(REHEAT, (2, "P", "85 [bar]")))
    assert [round(state.P.to("bar").magnitude, 6) for _, _, state in solution.states] == [0.08, 85, 80, 7, 7, 0.08]


def test_the_sheet_of_a_cycle_solves_on_its_own():
    """El texto de la hoja, tal cual, da lo mismo en la Hoja."""
    _, sheet, _ = solve_sheet(solved(REHEAT).text)
    assert float(sheet["eta"]) == pytest.approx(0.350565, abs=1e-6)


# --- Buscar un dato ---

@pytest.mark.parametrize("cycle, pipe, field, result", [
    (REHEAT, 3, "P", (None, "eta")), (REHEAT, 3, "T", ("TA", "W")), (REHEAT, 4, "P", (6, "x")),
    (COLD, 1, "T", (None, "EER")), (COLD, 3, "T", (None, "COP")), (GAS, 2, "P", (None, "eta")),
])
def test_search_gives_back_the_datum_that_was_removed(cycle, pipe, field, result):
    """Se quita un dato, se da a cambio un resultado y tiene que volver a salir."""
    owner, name = result
    first = solved(cycle)
    value = first.values[name if owner is None else f"{name}_{owner}"] if name != "x" else first.states[owner - 1][2].x
    text = f"{value.to('kW').magnitude!r} [kW]" if name == "W" else repr(float(value))
    state = first.states[pipe - 1][2]
    found = solve_cycle(change(cycle, (pipe, field, ""), (owner, name, text)))
    unit = {"P": "bar", "T": "degC"}[field]
    values = [getattr(solution.states[pipe - 1][2], field).to(unit).magnitude for solution in found]
    assert any(value == pytest.approx(getattr(state, field).to(unit).magnitude, rel=1e-5) for value in values)
    assert all(solution.found and not solution.warnings for solution in found)


def test_search_gives_every_solution():
    """El rendimiento sube y luego baja con la presión de recalentamiento: hay dos que dan el mismo."""
    found = solve_cycle(change(REHEAT, (4, "P", ""), (None, "eta", "0.35")))
    assert len(found) == 2
    assert all(float(solution.values["eta"]) == pytest.approx(0.35, rel=1e-9) for solution in found)
    assert "Solución 2 de 2" in report(found)


def test_search_without_solution_says_so():
    with pytest.raises(ValueError, match="No se ha encontrado ninguna solución"):
        solve_cycle(change(REHEAT, (3, "P", ""), (None, "eta", "0.9")))
    with pytest.raises(ValueError, match="dos incógnitas a la vez"):
        solve_cycle(change(REHEAT, (3, "P", ""), (4, "P", ""), (None, "eta", "0.355"), (6, "x", "0.97")))


# --- Datos que faltan o sobran ---

def written(cycle: Cycle) -> list[tuple]:
    """Los datos que hacen falta: sin el caudal ni la potencia, el ciclo sale por kg."""
    found = [(n, field) for n, pipe in numbered(cycle) for field in ("P", "T", "x") if getattr(pipe, field)]
    return found + [(device.name, "eta") for device in cycle.devices if device.eta]


CASES = [(cycle, datum_) for cycle in (REHEAT, COLD, GAS) for datum_ in written(cycle)]


@pytest.mark.parametrize("cycle, removed", CASES, ids=lambda v: str(v) if isinstance(v, tuple) and len(v) == 2 else "")
def test_removing_a_datum_suggests_it(cycle, removed):
    missing, give, extra, _ = missing_and_extra(change(cycle, (*removed, "")))
    assert (missing, extra) == (1, 0)
    owner, field = removed
    # Una presión se propone en la primera tubería que la comparte.
    assert removed in give or field == "P" and any(name == "P" for _, name in give)


@pytest.mark.parametrize("cycle, added", [
    (REHEAT, (3, "x", "1")), (REHEAT, (4, "T", "200")), (REHEAT, (1, "m", "80")), (REHEAT, (None, "eta", "0.35")),
    (COLD, (3, "P", "10")), (COLD, (None, "EER", "3")), (GAS, (2, "T", "300")),
])
def test_an_extra_datum_is_pointed_out(cycle, added):
    more = change(cycle, added)
    missing, _, extra, drop = missing_and_extra(more)
    assert (missing, extra) == (0, 1) and added[:2] in drop
    with pytest.raises(ValueError, match="Sobra 1 dato"):
        solve_cycle(more)


def test_message_of_a_missing_datum():
    message = data_message(change(REHEAT, (4, "P", "")))
    assert message.startswith("Falta 1 dato") and "P, igual en las tuberías 4, 5" in message


# --- Lo imposible ---

@pytest.mark.parametrize("changes, message", [
    ([(4, "P", "90")], "turbina TA: consume trabajo"),
    ([("TA", "eta", ""), (4, "T", "160")], "turbina TA: la entropía baja"),
    ([(1, "x", "0.1")], "bomba B: le entra vapor"),
    ([(5, "T", "170")], "recalentador Rec: cede calor"),
])
def test_impossible_cycles_are_warned(changes, message):
    solution = solved(change(REHEAT, *changes))
    assert any(message in warning for warning in solution.warnings)
    assert f"⚠ {solution.warnings[0]}" in report([solution])


def test_errors_say_the_part_and_not_a_line():
    with pytest.raises(ValueError, match="Estado 1: ") as error:
        solve_cycle(change(COLD, (1, "T", "150")))    # por encima del punto crítico
    assert "Línea" not in str(error.value)
    with pytest.raises(ValueError, match="Fluido"):
        solve_cycle(COLD._replace(fluid="Xyz"))


# --- La terminal ---

def test_solve_command():
    result = CliRunner().invoke(app, ["solve", str(FOLDER / "rankine_recalentamiento.sxt")])
    assert result.exit_code == 0
    for text in ("35.057 %", "77.39 kg/s", "turbina TA", "0.99642", "✓"):
        assert text in result.stdout


def test_solve_command_errors(tmp_path):
    path = write_cycle(tmp_path / "ciclo", change(COLD, (1, "T", "")))
    result = CliRunner().invoke(app, ["solve", str(path)])
    assert result.exit_code == 1 and "Falta 1 dato" in result.output
    path.write_text("nada", encoding="utf-8")
    result = CliRunner().invoke(app, ["solve", str(path)])
    assert result.exit_code == 1 and "no se pudo abrir" in result.output
    assert CliRunner().invoke(app, ["solve", str(tmp_path / "no.sxt")]).exit_code == 1


@pytest.mark.parametrize("name, spanish", [("rankine_reheat", "rankine_recalentamiento"), ("refrigeration", "frigorifico"), ("brayton", "brayton")])
def test_english_examples_give_the_same(name, spanish):
    import re

    text = english("solve", str(FOLDER / "en" / f"{name}.sxt"))
    numbers = re.findall(r"\d+\.\d+", text)
    assert numbers == re.findall(r"\d+\.\d+", report(solve_cycle(read_cycle(FOLDER / f"{spanish}.sxt"))))
    assert "capacitor" not in text and sheet_text(REHEAT)


# --- Gas con cp constante ---

INTERCOOLED = Cycle(
    [Device("compressor", "C1", eta="0.82"), Device("cooler", "Int"), Device("compressor", "C2", eta="0.82"),
     Device("boiler", "Cal"), Device("turbine", "T", eta="0.88"), Device("cooler", "Enf")],
    [Pipe("Enf", "C1", P="1 [bar]", T="17 [C]", m="5 [kg/s]"), Pipe("C1", "Int", P="3 [bar]"), Pipe("Int", "C2", T="290.15 [K]"),
     Pipe("C2", "Cal", P="9 [bar]"), Pipe("Cal", "T", T="1100 [K]"), Pipe("T", "Enf")],
    fluid="Air", cp="1.005", gamma="1.4")


def test_constant_cp_gives_the_formulas_of_class():
    k, T1, T5 = 0.4 / 1.4, 290.15, 1100
    T2 = T1 + T1 * (3 ** k - 1) / 0.82
    T6 = T5 - 0.88 * T5 * (1 - 9 ** -k)
    net, heat = (T5 - T6) - 2 * (T2 - T1), T5 - T2
    solution = solved(INTERCOOLED)
    assert [state.T.to("K").magnitude for _, _, state in solution.states] == pytest.approx([T1, T2, T1, T2, T5, T6], rel=1e-9)
    assert float(solution.values["eta"]) == pytest.approx(net / heat, rel=1e-9)
    assert solution.values["W_neto"].to("kW").magnitude == pytest.approx(5 * 1.005 * net, rel=1e-9)
    assert solution.warnings == [] and balance(solution)[2] == 0
    text = report([solution])
    assert "gas con cp constante" in text and "enfriador Int" in text
    assert parse_cycle(cycle_text(INTERCOOLED)) == INTERCOOLED


def test_constant_cp_searches_and_counts_too():
    value = float(solved(INTERCOOLED).values["eta"])
    found = solve_cycle(change(INTERCOOLED, (5, "T", ""), (None, "eta", repr(value))))
    assert any(s.states[4][2].T.to("K").magnitude == pytest.approx(1100, rel=1e-6) for s in found)
    assert (5, "T") in missing_and_extra(change(INTERCOOLED, (5, "T", "")))[1]


@pytest.mark.parametrize("cycle, message", [
    (INTERCOOLED._replace(gamma=""), "necesita los dos datos"),
    (INTERCOOLED._replace(gamma="0.9"), "γ tiene que ser mayor que 1"),
    (INTERCOOLED._replace(cp="-1"), "cp tiene que ser mayor que 0"),
    (change(INTERCOOLED, (1, "x", "1")), "no tiene título"),
    (REHEAT._replace(cp="1", gamma="1.4"), "una bomba no mueve un gas"),
])
def test_bad_gas(cycle, message):
    with pytest.raises(ValueError, match=message):
        check(cycle)
