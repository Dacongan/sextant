"""Un ciclo escrito como una hoja de Sextant: sus datos y las ecuaciones de cada equipo.

equations(cycle) da la lista y sheet_text(cycle), la hoja, que se resuelve con Ctrl+R. Las variables
llevan el número de la tubería (P_3, T_3, h_3, e3) o el nombre del equipo (eta_T, w_T, W_T).

Cada estado se escribe con los dos datos que se conocen (P y T, P y x...) y, si no, con P y h, que
viene del equipo anterior. Así casi todos los ciclos se resuelven paso a paso, sin iterar.

Un gas con cp constante no llama a ninguna función: h = cp·T y las relaciones de clase, con T en kelvin.
"""

from typing import NamedTuple

from sextant.cycles import KINDS, UNITS, Cycle, around, datum, device_title, numbered
from sextant.i18n import tr

# Cómo se llaman en la hoja los resultados del ciclo entero.
NET_WORK, NET_POWER, HEAT_IN = tr("w_neto"), tr("W_neto"), tr("q_ent")


class Equation(NamedTuple):
    left: str
    right: str
    part: str                                  # el apartado de la hoja en el que va
    datum: tuple[object, str] | None = None    # (número de tubería, equipo o None si es del ciclo, campo)


def pressures(cycle: Cycle) -> dict[int, int]:
    """{tubería: la primera que tiene su misma presión}. En los equipos de calor no hay pérdida de presión,
    salvo que se escriba una presión distinta a cada lado."""
    pipes = dict(numbered(cycle))
    same = {n: n for n in pipes}
    for device in cycle.devices:
        if KINDS[device.kind].role != "heat":
            continue
        first, last = (same[n] for n in around(cycle)[device.name])
        written = [any(pipe.P for n, pipe in pipes.items() if same[n] == group) for group in (first, last)]
        if not all(written):
            same = {n: first if group == last else group for n, group in same.items()}
    order = list(pipes)
    return {n: next(k for k in order if same[k] == group) for n, group in same.items()}


def _perfect_gas_states(cycle: Cycle) -> list[Equation]:
    """Los estados con cp constante: h = cp·T, y s desde 0 °C y 1 bar."""
    same, found = pressures(cycle), []
    for n, _ in numbered(cycle):
        part = tr("Estado {}", n)
        found += [Equation(f"h_{n}", f"cp*T_{n}", part),
                  Equation(f"s_{n}", f"cp*ln(T_{n}/(273.15 [K])) - Rg*ln(P_{same[n]}/(1 [bar]))", part)]
    return [Equation("Rg", "cp*(gamma - 1)/gamma", tr("Gas"))] + found


def _state_equations(cycle: Cycle) -> list[Equation]:
    if cycle.cp:
        return _perfect_gas_states(cycle)
    function = "gas_ideal" if cycle.ideal else "estado"
    same, pipes = pressures(cycle), dict(numbered(cycle))
    found = []
    for n, pipe in pipes.items():
        part = tr("Estado {}", n)
        pressure = f"P_{same[n]}"
        given = [field for field in ("T", "x", "h", "s") if getattr(pipe, field)]
        known = any(other.P for k, other in pipes.items() if same[k] == same[n])
        if len(given) >= 2 and not known:
            inputs = {field: f"{field}_{n}" for field in given[:2]}
        else:
            inputs = {"P": pressure} | {field: f"{field}_{n}" for field in given[:1] or ["h"]}
        written = ", ".join(f"{field}={name}" for field, name in inputs.items())
        found.append(Equation(f"e{n}", f"{function}('{cycle.fluid}', {written})", part))
        if "P" not in inputs:
            found.append(Equation(pressure, f"e{n}.P", part))
        found += [Equation(f"{field}_{n}", f"e{n}.{field}", part)
                  for field in dict.fromkeys(["h", *given]) if field not in inputs]
    return found


def _device_equations(cycle: Cycle) -> list[Equation]:
    function = "gas_ideal" if cycle.ideal else "estado"
    same, sides = pressures(cycle), around(cycle)
    found = []
    for device in cycle.devices:
        name, role, part = device.name, KINDS[device.kind].role, device_title(device)
        (a, b) = sides[name]
        if role == "valve":
            found.append(Equation(f"h_{b}", f"h_{a}", part))
        elif role == "heat":
            found.append(Equation(f"q_{name}", f"h_{b} - h_{a}", part))
        else:
            if device.incompressible and device.kind == "pump":
                ideal = f"e{a}.v*(P_{same[b]} - P_{same[a]})"
            elif cycle.cp:
                found.append(Equation(f"T_{b}s", f"T_{a}*(P_{same[b]}/P_{same[a]})^((gamma - 1)/gamma)", part))
                ideal = f"(h_{a} - cp*T_{b}s)" if device.kind == "turbine" else f"(cp*T_{b}s - h_{a})"
            else:
                found.append(Equation(f"e{b}s", f"{function}('{cycle.fluid}', P=P_{same[b]}, s=e{a}.s)", part))
                ideal = f"(h_{a} - e{b}s.h)" if device.kind == "turbine" else f"(e{b}s.h - h_{a})"
            found.append(Equation(f"h_{b}", f"h_{a} - eta_{name}*{ideal}" if device.kind == "turbine"
                                  else f"h_{a} + {ideal}/eta_{name}", part))
            found.append(Equation(f"w_{name}", f"h_{a} - h_{b}", part))
    return found


def has_flow(cycle: Cycle) -> bool:
    """True si hay un caudal o una potencia: sin ellos, todo sale por kg de fluido."""
    return bool(cycle.power or any(pipe.m for pipe in cycle.pipes)
                or any(device.W or device.Q for device in cycle.devices))


def _names(cycle: Cycle, *kinds: str) -> list[str]:
    return [f"{'w' if KINDS[d.kind].role == 'work' else 'q'}_{d.name}" for d in cycle.devices if d.kind in kinds]


def _cycle_equations(cycle: Cycle) -> list[Equation]:
    part = tr("Ciclo")
    work = _names(cycle, "turbine", "compressor", "pump")
    hot = _names(cycle, "boiler", "reheater", "evaporator")
    found = [Equation(NET_WORK, " + ".join(work), part)] if work else []
    if hot:
        found.append(Equation(HEAT_IN, " + ".join(hot), part))
    if _names(cycle, "turbine"):
        if hot:
            found.append(Equation("eta", f"{NET_WORK}/{HEAT_IN}", part))
    elif work:                          # solo compresor: máquina frigorífica o bomba de calor
        if hot:
            found.append(Equation("EER", f"-{HEAT_IN}/{NET_WORK}", part))
        cold = _names(cycle, "condenser", "cooler")
        if cold:
            found.append(Equation("COP", f"({' + '.join(cold)})/{NET_WORK}", part))
    if has_flow(cycle):
        found += [Equation(f"{name[0].upper()}{name[1:]} [kW]", f"m*{name}", part)
                  for name in _names(cycle, *(kind for kind in KINDS if kind != "valve"))]
        if work:
            found.append(Equation(f"{NET_POWER} [kW]", f"m*{NET_WORK}", part))
    return found


def _kelvin(temperature: str) -> str:
    """'20 [C]' → '293.15 [K]': h = cp·T solo vale con la temperatura absoluta."""
    from sextant.modules.units import registry, parse_unit

    number, unit = temperature.rstrip("]").split(" [")
    return f"{registry().Quantity(float(number), parse_unit(unit)).to('K').magnitude:.15g} [K]"


def _data_equations(cycle: Cycle) -> list[Equation]:
    part, same = tr("Datos"), pressures(cycle)
    found = []
    for n, pipe in numbered(cycle):
        for field in ("P", "T", "x", "h", "s", "m"):
            if getattr(pipe, field):
                name = {"P": f"P_{same[n]}", "m": "m"}.get(field, f"{field}_{n}")
                value = datum(field, getattr(pipe, field))
                found.append(Equation(name, _kelvin(value) if cycle.cp and field == "T" else value, part, (n, field)))
    for device in cycle.devices:
        found += [Equation(f"{field}_{device.name}", datum(field, getattr(device, field)), part, (device.name, field))
                  for field in KINDS[device.kind].data if getattr(device, field)]
    names = {"cp": "cp", "gamma": "gamma", "power": NET_POWER, "eta": "eta", "EER": "EER", "COP": "COP"}
    found += [Equation(name, datum(field, getattr(cycle, field)), part, (None, field))
              for field, name in names.items() if getattr(cycle, field)]
    return found


def equations(cycle: Cycle) -> list[Equation]:
    """Los datos y las ecuaciones del ciclo, en el orden en que se leen."""
    return _data_equations(cycle) + _state_equations(cycle) + _device_equations(cycle) + _cycle_equations(cycle)


def sheet_text(cycle: Cycle, guesses: dict[str, str] | None = None) -> str:
    """El ciclo como una hoja, con cada apartado bajo su título. guesses: {nombre: valor inicial con su unidad}."""
    lines, part = [], None
    for equation in equations(cycle):
        if equation.part != part:
            part = equation.part
            lines.append(f'"{part}"')
        lines.append(f"{equation.left} = {equation.right}")
    if guesses:
        lines.append(f'"{tr("Valores iniciales")}"')
        lines += [f"{name} ~ {value}" for name, value in guesses.items()]
    return "\n".join(lines) + "\n"
