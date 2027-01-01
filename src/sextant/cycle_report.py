"""La solución de un ciclo en texto: los estados, los equipos y el ciclo entero. No sabe nada de Textual."""

from sextant.cycle_equations import HEAT_IN, NET_POWER, NET_WORK
from sextant.cycle_solver import Solution, balance
from sextant.cycles import KINDS, device_title
from sextant.format import EMPTY, cell, columns, is_quantity, number, pretty_name, quantity_text
from sextant.i18n import tr
from sextant.modules.units import with_unit

STATE_COLUMNS = [("P", "bar"), ("T", "degC"), ("h", "kJ/kg"), ("s", "kJ/(kg*K)")]


def _amount(value, unit: str) -> str:
    return number(float(value.to(unit).magnitude))


def _power_unit(solution: Solution) -> str:
    """kW o, si alguna potencia pasa de 10 000 kW, MW."""
    largest = max((abs(solution.values[f"{'W' if KINDS[d.kind].role == 'work' else 'Q'}_{d.name}"].to("kW").magnitude)
                   for d in solution.cycle.devices if KINDS[d.kind].sign), default=0)
    return "MW" if largest >= 10_000 else "kW"


def states_table(solution: Solution) -> str:
    """Una fila por tubería: P, T, h, s y el título o la fase."""
    rows = [["", "P [bar]", "T [°C]", "h [kJ/kg]", "s [kJ/kg·K]", "x"]]
    for n, _, state in solution.states:
        quality = getattr(state, "x", None)
        rows.append([str(n), *(cell(getattr(state, field).to(unit)) for field, unit in STATE_COLUMNS),
                     cell(quality) if quality is not None else getattr(state, "phase", EMPTY)])
    return columns(rows, right=True)


def devices_table(solution: Solution) -> str:
    """Una fila por equipo: su trabajo o su calor, por kg y en total si hay caudal, y su rendimiento."""
    values, flow = solution.values, "m" in solution.values
    unit = _power_unit(solution) if flow else ""
    rows = [[tr("equipo"), "", "kJ/kg", *([unit] if flow else []), "η"]]
    for device in solution.cycle.devices:
        kind = KINDS[device.kind]
        if kind.role == "valve":
            continue
        letter = "w" if kind.role == "work" else "q"
        row = [device_title(device), letter.upper() if flow else letter, _amount(values[f"{letter}_{device.name}"], "kJ/kg")]
        if flow:
            row.append(_amount(values[f"{letter.upper()}_{device.name}"], unit))
        efficiency = values.get(f"eta_{device.name}")
        rows.append([*row, "" if efficiency is None else _ratio(efficiency)])
    return columns(rows)


def _ratio(value) -> str:
    return number(float(value.to("dimensionless").magnitude if is_quantity(value) else value))


def cycle_rows(solution: Solution) -> list[tuple[str, str]]:
    """[(nombre, valor)] del ciclo entero: η o EER y COP, caudal, potencia neta y balance."""
    values, rows = solution.values, []
    if "eta" in values:
        rows.append(("η", quantity_text(with_unit(values["eta"], "%"))))
    if "EER" in values:
        rows.append((tr("EER (frío)"), _ratio(values["EER"])))
    if "COP" in values:
        rows.append((tr("COP (calor)"), _ratio(values["COP"])))
    if "m" in values:
        rows.append(("ṁ", f"{_amount(values['m'], 'kg/s')} kg/s"))
        if NET_POWER in values:
            unit = _power_unit(solution)
            rows.append((pretty_name(NET_POWER), f"{_amount(values[NET_POWER], unit)} {unit}"))
    for name in (NET_WORK, HEAT_IN):
        if name in values:
            rows.append((pretty_name(name), f"{_amount(values[name], 'kJ/kg')} kJ/kg"))
    heat, work, change = balance(solution)
    left = heat - work - change
    size = max(abs(heat), abs(work), abs(change), 1e-9)
    mark = "✓" if abs(left) <= 1e-6 * size else "✗"
    rows.append(("Σq − Σw" if solution.states[0][1].start else tr("Σq − Σw − Δh"), f"{number(0.0 if mark == '✓' else left)} kJ/kg {mark}"))
    return rows


def report(solutions: list[Solution]) -> str:
    """Todo lo que se sabe del ciclo, en texto."""
    parts = []
    for k, solution in enumerate(solutions, 1):
        cycle, state = solution.cycle, solution.states[0][2]
        kind = tr("gas con cp constante") if cycle.cp else tr("gas ideal") if cycle.ideal else tr("fluido real")
        heading = tr("{} · {} · referencia {}", state.fluid, kind, state.reference)
        if len(solutions) > 1:
            heading = tr("Solución {} de {}", k, len(solutions)) + "\n" + heading
        if solution.found:
            heading += "\n" + tr("Buscado: {}", solution.found)
        parts += [heading, states_table(solution), devices_table(solution), columns([list(row) for row in cycle_rows(solution)])]
        if solution.warnings:
            parts.append("\n".join(f"⚠ {warning}" for warning in solution.warnings))
    return "\n\n".join(parts)
