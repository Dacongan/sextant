"""Resolver un ciclo: escribe su hoja (cycle_equations.py), la resuelve la Hoja y se comprueba.

1. missing_and_extra() mira, sin calcular nada, si hay tantas ecuaciones como incógnitas, y qué dato
   falta o sobra.
2. Si los datos son los de siempre (presiones, temperaturas, rendimientos), la hoja se resuelve paso a
   paso, sin iterar.
3. Si no (se da el rendimiento y se busca una presión), se cambia ese dato por uno de los de siempre y
   se prueban valores hasta que el dato cuadra. Con cada solución como valor inicial se resuelve la hoja
   de verdad. Si hay más de una, se dan todas.

Ningún resultado sale sin comprobar: el residuo de cada ecuación, el balance y el segundo principio.
"""

import math
import re
from types import SimpleNamespace
from typing import NamedTuple

from sextant.cycle_equations import NET_WORK, Equation, equations, has_flow, pressures, sheet_text
from sextant.cycles import (
    KINDS, UNITS, Cycle, Device, around, check, datum, device_title, is_gas, numbered, pipe_title,
)
from sextant.format import is_quantity, short_result
from sextant.i18n import tr
from sextant.sheet import solve_sheet
from sextant.solver import unknowns

TOLERANCE = 1e-7        # residuo relativo máximo de una ecuación
LOSS = 1e-6             # kJ/kg·K que puede bajar la entropía solo por redondeo
POINTS = 25             # valores que se prueban de la incógnita en la búsqueda

# Valores que se prueban de cada dato que se puede buscar, en su unidad de siempre.
SEARCH = {"P": (0.01, 1000), "T": (-60, 1200), "x": (0, 1), "eta": (0.05, 1)}


class Solution(NamedTuple):
    cycle: Cycle
    text: str                      # la hoja que se ha resuelto
    values: dict                   # {nombre de la hoja: valor}
    states: list                   # [(número, tubería, estado)]
    warnings: list[str]
    found: str = ""                # «P_2 = 51.122 bar» si se ha buscado


# --- Contar: qué falta y qué sobra ---

def _names(equation: Equation) -> set[str]:
    sides = (re.sub(r"\[[^\]]*\]", "", side) for side in (equation.left, equation.right))   # sin las unidades
    return {name for side in sides for name in unknowns(side.strip(), {})}


def _count(cycle: Cycle) -> tuple[int, int]:
    """(incógnitas que se quedan sin ecuación, ecuaciones que sobran)"""
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching

    used = [_names(equation) for equation in equations(cycle)]
    names = sorted(set().union(*used))
    table = csr_matrix(np.array([[name in found for name in names] for found in used], dtype=int))
    solved = int((maximum_bipartite_matching(table, perm_type="column") >= 0).sum())
    return len(names) - solved, len(used) - solved


def _with(cycle: Cycle, owner, field: str, text: str) -> Cycle:
    """El ciclo con un dato cambiado. owner: número de tubería, nombre de equipo o None si es del ciclo."""
    if owner is None:
        return cycle._replace(**{field: text})
    if isinstance(owner, str):
        return cycle._replace(devices=[device._replace(**{field: text}) if device.name == owner else device
                                       for device in cycle.devices])
    pipe = dict(numbered(cycle))[owner]
    return cycle._replace(pipes=[p._replace(**{field: text}) if p is pipe else p for p in cycle.pipes])


def _title(cycle: Cycle, owner, field: str) -> str:
    """'la presión de la tubería 4 o 5', 'η de la turbina T'"""
    if owner is None:
        return {"power": tr("la potencia neta"), "eta": tr("el rendimiento del ciclo")}.get(field, field)
    if isinstance(owner, str):
        device = next(d for d in cycle.devices if d.name == owner)
        return tr("{}: {}", device_title(device), "η" if field == "eta" else field)
    pipes = dict(numbered(cycle))
    if field == "P":
        same = pressures(cycle)
        together = [str(n) for n in pipes if same[n] == same[owner]]
        if len(together) > 1:
            return tr("P, igual en las tuberías {}", ", ".join(together))
    return f"{pipe_title(pipes[owner], owner)}: {field}"


def _candidates(cycle: Cycle) -> list[tuple[object, str]]:
    """Los datos que se podrían dar y no están, primero los más normales."""
    pipes, same = dict(numbered(cycle)), pressures(cycle)
    known = {same[n] for n, pipe in pipes.items() if pipe.P}
    found = [(n, "P") for n in pipes if same[n] == n and n not in known]
    found += [(d.name, "eta") for d in cycle.devices if "eta" in KINDS[d.kind].data and not d.eta]
    found += [(n, field) for field in ("T", "x") for n, pipe in pipes.items()
              if not getattr(pipe, field) and not (field == "x" and is_gas(cycle))]
    return found


def missing_and_extra(cycle: Cycle) -> tuple[int, list, int, list]:
    """(cuántos datos faltan, los que valdrían, cuántos sobran, los que se pueden quitar). Los datos: (dueño, campo)."""
    missing, extra = _count(cycle)
    give, drop = [], []
    if missing:
        for owner, field in _candidates(cycle):
            if _count(_with(cycle, owner, field, "1"))[0] < missing:
                give.append((owner, field))
    if extra:
        for equation in equations(cycle):
            if equation.datum:
                less = _count(_with(cycle, *equation.datum, ""))
                if less[1] < extra and less[0] <= missing:
                    drop.append(equation.datum)
        # Mejor los que dejan un ciclo que sale paso a paso.
        drop = [datum_ for datum_ in drop if _step_by_step(_with(cycle, *datum_, ""))] or drop
    return missing, give, extra, drop


def data_message(cycle: Cycle) -> str:
    """Qué dato falta o sobra, en una lista; vacío si están justos."""
    missing, give, extra, drop = missing_and_extra(cycle)
    lines = []
    if missing:
        lines.append(tr("Falta 1 dato. Con cualquiera de estos basta:") if missing == 1 else
                     tr("Faltan {} datos. Elige entre estos:", missing))
        lines += [f"  · {_title(cycle, *datum_)}" for datum_ in give]
    if extra:
        lines.append(tr("Sobra 1 dato. Quita uno de estos:") if extra == 1 else
                     tr("Sobran {} datos. Quita de entre estos:", extra))
        lines += [f"  · {_title(cycle, *datum_)}" for datum_ in drop]
    return "\n".join(lines)


# --- Resolver ---

def _step_by_step(cycle: Cycle) -> bool:
    """True si cada variable sale de las anteriores, sin iterar dentro de un estado ni de un bloque."""
    known, left = set(), list(equations(cycle))

    def solves(equation: Equation) -> bool:
        """Con lo que ya se sabe queda una incógnita y se puede despejar. Un estado, solo hacia delante."""
        new = _names(equation) - known
        if len(new) != 1:
            return False
        name, = new
        is_state = re.fullmatch(r"e\d+s?", name) or "'" in equation.right
        return not is_state or name == equation.left

    while left:
        ready = next((equation for equation in left if solves(equation)), None)
        if ready is None:
            return False
        known |= _names(ready)
        left.remove(ready)
    return True


def _solve(text: str) -> SimpleNamespace:
    """La hoja resuelta: values y el mayor residuo. Un error dice el apartado, y no la línea: esa hoja no se ve."""
    try:
        _, session, report = solve_sheet(text)
    except ValueError as error:
        if not getattr(error, "line", None):
            raise
        before = text.splitlines()[:error.line]
        part = next(line.strip('"') for line in reversed(before) if line.startswith('"'))
        raise ValueError(f"{part}: {str(error).split(': ', 1)[-1]}") from None
    worst = max((residual for _, residual in report.residuals), default=0.0)
    return SimpleNamespace(values=session, worst=worst)


def _solve_cycle(cycle: Cycle, guesses: dict | None = None) -> SimpleNamespace:
    """La hoja de un ciclo, resuelta. Con cp constante, los estados se montan con sus variables."""
    solved = _solve(sheet_text(cycle, guesses))
    if cycle.cp:
        same, values = pressures(cycle), solved.values
        for n in same:
            values[f"e{n}"] = SimpleNamespace(
                fluid=cycle.fluid, reference="h = cp·T", T=values[f"T_{n}"].to("degC"), P=values[f"P_{same[n]}"],
                h=values[f"h_{n}"], s=values[f"s_{n}"])
    return solved


def _variable(cycle: Cycle, owner, field: str) -> str:
    """El nombre en la hoja de un dato: (3, "P") → 'P_2' si la 3 tiene la presión de la 2."""
    marked = _with(cycle, owner, field, "1")
    return next(e.left for e in equations(marked) if e.datum == (owner, field))


def _plain(value, field: str) -> float:
    """Un valor en la unidad de siempre de su dato: 5e5 Pa → 5 (bar)"""
    from sextant.modules.units import parse_unit

    return float(value.to(parse_unit(UNITS[field] or "1") if UNITS[field] else "dimensionless").magnitude
                 if is_quantity(value) else value)


def _grid(field: str) -> list[float]:
    low, high = SEARCH[field]
    steps = [k / (POINTS - 1) for k in range(POINTS)]
    if field == "P":
        return [low * (high / low) ** step for step in steps]
    return [low + (high - low) * step for step in steps]


def _refined(miss, grid: list[float]) -> list[tuple[float, float]]:
    """[(valor, miss(valor))] con más puntos donde se puede escapar una solución: junto al borde de lo
    posible y donde `miss` casi llega a 0 y da la vuelta, que puede esconder dos."""
    from scipy.optimize import minimize_scalar

    points = [(value, miss(value)) for value in grid]
    for (a, miss_a), (b, miss_b) in list(zip(points, points[1:])):
        if math.isnan(miss_a) != math.isnan(miss_b):
            good, bad = (b, a) if math.isnan(miss_a) else (a, b)
            for _ in range(15):
                middle = (good + bad) / 2
                good, bad = (good, middle) if math.isnan(miss(middle)) else (middle, bad)
            points.append((good, miss(good)))
    points.sort(key=lambda point: point[0])
    for (a, miss_a), (_, miss_b), (c, miss_c) in list(zip(points, points[1:], points[2:])):
        if miss_a * miss_b > 0 and miss_b * miss_c > 0 and abs(miss_b) <= min(abs(miss_a), abs(miss_c)):
            side = math.copysign(1, miss_b)
            turn = minimize_scalar(lambda value: side * miss(value), bounds=(a, c), method="bounded").x
            points.append((turn, miss(turn)))
    return sorted(points, key=lambda point: point[0])


def _swaps(cycle: Cycle):
    """(dato que se quita, dato que se pone) con los que el ciclo sale paso a paso. Solo se busca un dato."""
    candidates = _candidates(cycle)
    for equation in equations(cycle):
        if equation.datum:
            less = _with(cycle, *equation.datum, "")
            for new in candidates:
                other = _with(less, *new, "1")
                if _count(other) == (0, 0) and _step_by_step(other):
                    yield equation.datum, new


def _search(cycle: Cycle) -> list[tuple[SimpleNamespace, str, dict]]:
    """Las soluciones de un ciclo que no sale paso a paso: [(solución, lo buscado, valores iniciales)]"""
    from scipy.optimize import brentq

    for given, new in _swaps(cycle):
        less, target_name = _with(cycle, *given, ""), _variable(cycle, *given)
        target = _plain(_solve(f"q = {datum(given[1], _text_of(cycle, *given))}").values["q"], given[1])
        solved = {}

        def miss(value: float) -> float:
            """Lo que se aparta el dato si la incógnita vale `value`; nan si ese ciclo no puede ser."""
            trial = _with(less, *new, f"{value:.15g}")
            try:
                solved[value] = values = _solve_cycle(trial).values
                return _plain(values[target_name], given[1]) - target if not _impossible(trial, values) else math.nan
            except Exception:       # fuera del rango de CoolProp, división por cero...
                return math.nan

        points = _refined(miss, _grid(new[1]))
        found = []
        for (a, miss_a), (b, miss_b) in zip(points, points[1:]):
            if math.isnan(miss_a) or math.isnan(miss_b) or miss_a * miss_b > 0 or miss_a == 0 and found:
                continue
            try:
                root = brentq(miss, a, b, xtol=1e-12, rtol=1e-12)
            except ValueError:      # un punto de en medio no puede ser
                continue
            miss(root)
            if root not in solved:
                continue
            guesses = {name: _guess(value) for name, value in solved[root].items() if _is_number(value)}
            wanted = set().union(*(_names(e) for e in equations(cycle)))
            guesses = {name: guess for name, guess in guesses.items() if name in wanted}
            try:
                real = _solve_cycle(cycle, guesses)
            except ValueError:
                continue
            if real.worst <= TOLERANCE:
                name = _variable(less, *new)
                found.append((real, f"{name} = {short_result(solved[root][name])}", guesses))
        if found:
            return found
    return []


def _text_of(cycle: Cycle, owner, field: str) -> str:
    if owner is None:
        return getattr(cycle, field)
    if isinstance(owner, str):
        return getattr(next(d for d in cycle.devices if d.name == owner), field)
    return getattr(dict(numbered(cycle))[owner], field)


def _is_number(value) -> bool:
    return isinstance(getattr(value, "magnitude", value), (int, float)) and not isinstance(value, bool)


def _guess(value) -> str:
    return f"{float(value.magnitude):.15g} [{value.units:~C}]" if is_quantity(value) and not value.dimensionless \
        else f"{float(getattr(value, 'magnitude', value)):.15g}"


def _impossible(cycle: Cycle, values: dict) -> list[str]:
    """Lo que no puede ser: un equipo que baja la entropía o que trabaja al revés."""
    sides, found = around(cycle), []
    for device in cycle.devices:
        kind, title = KINDS[device.kind], device_title(device)
        a, b = (values[f"e{n}"] for n in sides[device.name])
        if kind.role != "heat":
            loss = (b.s - a.s).to("kJ/(kg*K)").magnitude
            if loss < -LOSS:
                found.append(tr("{}: la entropía baja {:.3g} kJ/kg·K sin ceder calor: con estos datos es imposible", title, -loss))
        if kind.role == "valve" and b.P > a.P * (1 + 1e-9):
            found.append(tr("{}: la presión sube, y una válvula solo la baja", title))
        if kind.sign:
            flow = values[f"{'w' if kind.role == 'work' else 'q'}_{device.name}"].to("kJ/kg").magnitude
            if flow * kind.sign < -1e-9:
                found.append({
                    "turbine": tr("{}: consume trabajo en lugar de darlo", title),
                    "condenser": tr("{}: toma calor en lugar de cederlo", title),
                    "cooler": tr("{}: toma calor en lugar de cederlo", title),
                }.get(device.kind, tr("{}: da trabajo en lugar de consumirlo", title) if kind.role == "work" else
                      tr("{}: cede calor en lugar de tomarlo", title)))
    return found


def _warnings(cycle: Cycle, values: dict) -> list[str]:
    """Lo imposible y lo que no suele ser lo que se quiere."""
    found, sides = _impossible(cycle, values), around(cycle)
    for device in cycle.devices:
        quality = getattr(values[f"e{sides[device.name][0]}"], "x", None)
        if device.kind == "pump" and quality is not None and quality > 1e-6:
            found.append(tr("{}: le entra vapor (x = {:.3g}), y una bomba solo mueve líquido", device_title(device), quality))
    for n, _ in numbered(cycle):
        warning = getattr(values[f"e{n}"], "ideal_warning", None) or getattr(values[f"e{n}"], "warning", None)
        if warning and warning not in found:
            found.append(warning)
    return found


def solve_cycle(cycle: Cycle) -> list[Solution]:
    """Las soluciones del ciclo: una o, si se busca un dato que se cumple de varias formas, todas.

    Lanza un ValueError si algo está mal unido, si faltan o sobran datos o si no hay solución.
    """
    check(cycle)
    message = data_message(cycle)
    if message:
        raise ValueError(message)
    if _step_by_step(cycle):
        found = [(_solve_cycle(cycle), "", {})]
    elif next(_swaps(cycle), None) is None:
        raise ValueError(tr("Con estos datos hay que buscar dos incógnitas a la vez, y Sextant solo busca una: "
                            "cambia un resultado (η, x, W...) por una presión, una temperatura o un rendimiento"))
    else:
        found = _search(cycle)
    found = [(solved, name, guesses) for solved, name, guesses in found if solved.worst <= TOLERANCE]
    if not found:
        raise ValueError(tr("No se ha encontrado ninguna solución con estos datos. Comprueba que son posibles "
                            "o da una presión, una temperatura o un rendimiento en lugar de un resultado"))
    return [Solution(cycle, sheet_text(cycle, guesses), solved.values,
                     [(n, pipe, solved.values[f"e{n}"]) for n, pipe in numbered(cycle)],
                     _warnings(cycle, solved.values), name) for solved, name, guesses in found]


def balance(solution: Solution) -> tuple[float, float, float]:
    """(ΣQ, ΣW, lo que sale menos lo que entra) por kg, en kJ/kg. En un ciclo cerrado, lo último es 0."""
    values, cycle = solution.values, solution.cycle
    heat, work = (sum(values[f"{letter}_{d.name}"].to("kJ/kg").magnitude for d in cycle.devices
                      if KINDS[d.kind].role == role) for letter, role in (("q", "heat"), ("w", "work")))
    first, last = solution.states[0], solution.states[-1]
    change = 0.0 if first[1].start else (last[2].h - first[2].h).to("kJ/kg").magnitude
    return heat, work, change
