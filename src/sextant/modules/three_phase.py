"""Trifásica con fasores: una carga en estrella o en triángulo, equilibrada o no, y sus condensadores.

La red es una estrella de tres fuentes. Los nombres sin prima son de su lado, y los de la carga la llevan:

    N ─ U_RN ─ R ── Z_L ── R' ── Z_R ── N'          U_XY = V_X − V_Y

Así, U_RN es la tensión de fase de la red; U_R'N', la que hay en la impedancia Z_R, y U_NN', la del neutro
de la red respecto al de la carga. Con la línea ideal, R y R' son el mismo punto. En Python no se puede
escribir la prima, y es una p: c.URNp es U_R'N'.

No hay fórmulas propias de circuitos: se monta el circuito, con sus tres fases aunque sea equilibrado, y lo
resuelve circuit_solver.py, que comprueba la solución. S = U·I*, con valores eficaces.
"""

import cmath
import math
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.units import Q_

CATEGORY = tr("Trifásica")
CATEGORY_ORDER = 35

PHASES, SIDES = ("R", "S", "T"), ("RS", "ST", "TR")
LOADS = {"estrella": "star", "star": "star", "triangulo": "delta", "triángulo": "delta", "delta": "delta"}
SEQUENCES = {"directa": 1, "direct": 1, "positive": 1, "inversa": -1, "inverse": -1, "negative": -1}
VOLTAGES = {"linea": "line", "línea": "line", "line": "line", "fase": "phase", "phase": "phase"}
ORIGINS = {side: side for side in ("ST", "RS")}
NATURES = {"i": 1, "c": -1}

# Cómo se escriben: lo enseña el error si falta un dato o van en otro orden.
EXAMPLE = tr("trifasica(400 [V], [10, 8+6j, 5-5j] [ohm])")
COMPENSATE_EXAMPLE = tr("compensar(20 [kW], 0.95, 50 [Hz], tension=400 [V], desde=0.7)")
NOT_A_LOAD = tr("compensar pide el resultado de trifasica(...) o la potencia activa, como 20 [kW]")


# --- Leer los datos ---

def _choice(options: dict, value: str, name: str, shown: str):
    """El valor de un dato que solo puede ser una de unas palabras."""
    if not isinstance(value, str) or value not in options:
        raise ValueError(tr("{} no puede ser «{}»: escribe {}", name, value, shown))
    return options[value]


def _number(value, unit: str, name: str, example: str = EXAMPLE) -> complex:
    """Un dato en su unidad del SI; un número solo ya está en ella. Sin unidad, `unit` es ''."""
    if getattr(getattr(value, "magnitude", value), "free_symbols", None):
        # Con una incógnita sin valor no hay circuito: con TypeError, Ctrl+R pasa a resolver con números.
        raise TypeError(tr("{} tiene que ser un número, no una expresión con {}", name, value))
    try:
        value = value.to(unit).magnitude if hasattr(value, "units") else value
        found = complex(value)
    except Exception:        # otra unidad, un texto, un símbolo...
        if not unit:
            raise ValueError(tr("{} no puede ser «{}»: es un número sin unidad. Se escribe así: {}",
                                name, value, example)) from None
        raise ValueError(tr("{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}",
                            name, value, unit, example)) from None
    if not cmath.isfinite(found):
        raise ValueError(tr("{} no puede ser infinito", name))
    return found


def _positive(value, unit: str, name: str, example: str = EXAMPLE) -> float:
    found = _number(value, unit, name, example)
    if found.imag or found.real <= 0:
        raise ValueError(tr("{} tiene que ser un número mayor que 0", name))
    return found.real


def _impedances(Z, names: tuple) -> dict[str, complex]:
    """{"R": 10, "S": 8+6j...}: tres impedancias, o una para las tres fases."""
    matrix = getattr(Z, "magnitude", Z)
    if hasattr(matrix, "shape"):              # [10 8+6j 5-5j] [ohm], al estilo MATLAB
        unit = getattr(Z, "units", "ohm")
        Z = [Q_(complex(z), unit) for z in matrix]
    values = list(Z) if isinstance(Z, (list, tuple)) else [Z] * 3
    if len(values) != 3:
        raise ValueError(tr("Da una impedancia, igual en las tres fases, o tres: [Z_{}, Z_{}, Z_{}]", *names))
    found = {name: _number(z, "ohm", f"Z_{name}") for name, z in zip(names, values)}
    for name, z in found.items():
        if not z:
            raise ValueError(tr("Z_{} vale 0: sería un cortocircuito", name))
    return found


def _network(U: float, sequence: int, origin: str, voltage: str) -> dict[str, complex]:
    """Las tensiones de la red, {"RN": ..., "RS": ...}, con `origin` a 0°."""
    a = complex(-0.5, -sequence * math.sqrt(3) / 2)          # 1∠−120° en la directa
    line = {"RS": 1, "ST": a, "TR": a * a}
    turn = (U if voltage == "line" else abs(U * (1 - a))) / line[origin]
    found = {side: turn * factor for side, factor in line.items()}
    first = found["RS"] / (1 - a)             # U_RS = U_RN − U_SN, y U_SN = a·U_RN
    return found | {"RN": first, "SN": a * first, "TN": a * a * first}


# --- El circuito ---

def _polar(z: complex, unit: str) -> str:
    """Una cantidad como la lee circuit_solver.py, sin redondear: '230.94∠90.0 [V]'"""
    return f"{abs(z)!r}∠{math.degrees(cmath.phase(z))!r} [{unit}]"


def _solve(data: SimpleNamespace, battery: tuple[str, float] | None = None) -> dict[str, tuple]:
    """Monta la red, la línea, la carga y los condensadores, y da (V, I, S absorbida) de cada elemento.

    `battery` es ("delta", C) o ("star", C), con C en faradios: tres condensadores iguales junto a la carga.
    """
    from sextant.circuit_solver import solve
    from sextant.circuits import Branch, Circuit, Device

    N = (0, 0)
    near = {"R": (3, 9), "S": (3, 6), "T": (3, 3)}
    far = near if not data.line else {phase: (6, y) for phase, (_, y) in near.items()}
    star = N if data.neutral == 0 else (9, 1)             # N'
    added = [Branch("ac voltage source", N, near[x], f"U_{x}N", _polar(data.network[f"{x}N"], "V")) for x in PHASES]
    if data.line:
        added += [Branch("impedance", near[x], far[x], f"L_{x}", _polar(data.line, "ohm")) for x in PHASES]
    if data.load == "delta":
        added += [Branch("impedance", far[a], far[b], f"Z_{a}{b}", _polar(data.Z[a + b], "ohm")) for a, b in SIDES]
    else:
        added += [Branch("impedance", far[x], star, f"Z_{x}", _polar(data.Z[x], "ohm")) for x in PHASES]
        if data.neutral:
            added.append(Branch("impedance", star, N, "Z_N", _polar(data.neutral, "ohm")))
        if star != N:
            added.append(Branch("voltmeter", N, star, "U_NN'"))
    if battery:
        shape, C = battery
        ends = [(far[a], far[b], a + b) for a, b in SIDES] if shape == "delta" else [(far[x], (12, 2), x) for x in PHASES]
        added += [Branch("capacitor", start, end, f"C_{name}", f"{C!r} [F]") for start, end, name in ends]
    frequency = f"{data.f!r} [Hz]" if battery else ""
    solution = solve(Circuit([Device("ground", N)], frequency=frequency), added, ac=True)
    return {part.label: (solution.voltages[k], solution.currents[k], solution.power(k))
            for k, part in enumerate(solution.parts)}


def _sum(values) -> complex:
    """La suma, sin el resto de redondeo de lo que se anula."""
    values = list(values)
    total, size = sum(values), sum(map(abs, values))
    return complex(*(0.0 if abs(x) <= 1e-12 * size else x for x in (total.real, total.imag)))


def power_factor(S: complex) -> float:
    """cos φ = P/|S|, y 0 si no hay potencia"""
    return S.real / abs(S) if S else 0.0


def _result(data: SimpleNamespace, battery: tuple[str, float] | None = None) -> SimpleNamespace:
    """Todas las tensiones, corrientes y potencias, con su unidad. S es la de la carga y sus condensadores."""
    found = _solve(data, battery)
    delta, net = data.load == "delta", data.network
    values = {f"U{name}": net[name] for name in ("RN", "SN", "TN", *SIDES)}
    amps = {f"I{x}": found[f"U_{x}N"][1] for x in PHASES}
    names = SIDES if delta else PHASES
    if delta:
        values |= {f"U{side}p": found[f"Z_{side}"][0] for side in SIDES}
        amps |= {f"I{side}": found[f"Z_{side}"][1] for side in SIDES}
    else:
        across = {x: found[f"Z_{x}"][0] for x in PHASES}
        values |= {f"U{x}Np": across[x] for x in PHASES} | {f"U{a}{b}p": across[a] - across[b] for a, b in SIDES}
        values["UNN"] = found["U_NN'"][0] if "U_NN'" in found else 0j
        amps["IN"] = found["Z_N"][1] if data.neutral else _sum(amps.values()) if data.neutral == 0 else 0j
    powers = {f"S{name}": found[f"Z_{name}"][2] for name in names}
    capacitors = [part for label, part in found.items() if label.startswith("C_")]
    bank = _sum(s for _, _, s in capacitors)
    S, Sg = _sum([*powers.values(), bank]), _sum(-found[f"U_{x}N"][2] for x in PHASES)
    result = SimpleNamespace(
        three_phase="load", data=data, battery=battery, names=names, bank=bank,
        bank_voltage=max((abs(v) for v, _, _ in capacitors), default=0.0),
        losses={"line": _sum(found[f"L_{x}"][2] for x in PHASES) if data.line else 0j,
                "neutral": found["Z_N"][2] if data.neutral else 0j},
        pf=power_factor(S), S=Q_(S, "volt_ampere"), P=Q_(S.real, "watt"), Q=Q_(S.imag, "VAr"),
        Sg=Q_(Sg, "volt_ampere"), Pg=Q_(Sg.real, "watt"), Qg=Q_(Sg.imag, "VAr"))
    for numbers, unit in ((values, "volt"), (amps, "ampere"), (powers, "volt_ampere")):
        for name, value in numbers.items():
            setattr(result, name, Q_(complex(value), unit))
    return result


def three_phase(U: float, Z: complex, load: str = tr("estrella"), neutral: complex | None = None, line: complex = 0,
                sequence: str = tr("directa"), voltage: str = tr("linea"), origin: str = "ST") -> SimpleNamespace:
    """Carga trifásica en estrella o en triángulo, equilibrada o no: tensiones, corrientes y potencias"""
    shape = _choice(LOADS, load, tr("La carga"), tr("'estrella' o 'triangulo'"))
    direct = _choice(SEQUENCES, sequence, tr("La secuencia"), tr("'directa' o 'inversa'"))
    given = _choice(VOLTAGES, voltage, tr("La tensión"), tr("'linea' o 'fase'"))
    _choice(ORIGINS, origin, tr("El origen de ángulos"), tr("'ST' o 'RS'"))
    if neutral is not None:
        if shape == "delta":
            raise ValueError(tr("Una carga en triángulo no tiene neutro: quita ese dato"))
        neutral = _number(neutral, "ohm", tr("La impedancia del neutro"))
    size = _positive(U, "V", tr("La tensión"))
    data = SimpleNamespace(load=shape, sequence=direct, origin=origin, voltage=given, U=size, neutral=neutral,
                           line=_number(line, "ohm", tr("La impedancia de la línea")),
                           Z=_impedances(Z, SIDES if shape == "delta" else PHASES),
                           network=_network(size, direct, origin, given), f=None)
    return _result(data)


def is_balanced(data: SimpleNamespace) -> bool:
    """True si las tres impedancias son iguales."""
    first, *others = data.Z.values()
    return all(abs(z - first) <= 1e-9 * abs(first) for z in others)


# --- Condensadores ---

def _frequency(f) -> float:
    """En Hz. [rad/s] es la pulsación; para Pint son lo mismo, y el 2π se quita aquí."""
    size = _positive(f, "Hz", tr("La frecuencia"), COMPENSATE_EXAMPLE)
    return size / (2 * math.pi) if "radian" in str(getattr(f, "units", "")) else size


def _pf(value, name: str) -> float:
    found = _number(value, "", name, COMPENSATE_EXAMPLE)
    if found.imag or not 0 < found.real <= 1:
        raise ValueError(tr("{} tiene que ir de 0 a 1. Se escribe así: {}", name, COMPENSATE_EXAMPLE))
    return found.real


def _complex_power(P: float, pf: float, sign: int) -> complex:
    """S = P + jQ con ese cos φ: inductiva si sign es 1 y capacitiva si es −1."""
    return P / pf * cmath.exp(1j * sign * math.acos(pf))


def _from_power(P, voltage, from_pf) -> SimpleNamespace:
    """La carga equilibrada en estrella que consume P con ese cos φ inductivo."""
    if voltage is None or from_pf is None:
        raise ValueError(tr("Con la potencia hacen falta la tensión de línea y el cos φ que hay ahora. "
                            "Se escribe así: {}", COMPENSATE_EXAMPLE))
    size = _positive(voltage, "V", tr("La tensión"), COMPENSATE_EXAMPLE)
    S = _complex_power(_positive(P, "W", tr("La potencia"), COMPENSATE_EXAMPLE), _pf(from_pf, tr("El cos φ que hay ahora")), 1)
    # En cada fase, S/3 = U·I* y Z = U/I, con U a 0°.
    phase = size / math.sqrt(3)
    current = (S / 3 / phase).conjugate()
    return three_phase(size, phase / current)


def compensate(load: SimpleNamespace, pf: float, f: float, voltage: float | None = None, from_pf: float | None = None,
               nature: str = "i") -> SimpleNamespace:
    """Condensadores en triángulo y en estrella para llegar a un cos φ, y el circuito resuelto con ellos"""
    sign = _choice(NATURES, nature, tr("El carácter"), tr("'i' (inductivo) o 'c' (capacitivo)"))
    target, frequency = _pf(pf, tr("El cos φ")), _frequency(f)
    if getattr(load, "three_phase", None) == "load":
        if voltage is not None or from_pf is not None:
            raise ValueError(tr("La carga ya lleva su tensión y su cos φ: quita tension y desde"))
        if load.battery:
            raise ValueError(tr("Esa carga ya lleva condensadores: usa la de antes de ponerlos"))
        before = load
    elif hasattr(load, "units") or isinstance(load, (int, float)):
        before = _from_power(load, voltage, from_pf)
    else:
        raise ValueError(NOT_A_LOAD)

    S = before.S.magnitude
    if S.real <= 1e-9 * abs(S):
        raise ValueError(tr("La carga no consume potencia activa: no tiene un cos φ que corregir"))
    wanted = _complex_power(S.real, target, sign)
    bank = 1j * (wanted - S).imag             # lo que ponen los condensadores: P no cambia
    if S.imag < -1e-9 * abs(S) and bank.imag >= 0:
        raise ValueError(tr("La carga ya es capacitiva, con cos φ = {}: los condensadores no lo mejoran",
                            f"{before.pf:.3f}"))
    if bank.imag >= -1e-9 * abs(S):
        raise ValueError(tr("La carga ya tiene cos φ = {}: no hacen falta condensadores", f"{before.pf:.3f}"))

    # En cada condensador del triángulo, I = Y·U y S = U·I* = Y*·|U|². Los tres suman `bank`.
    data = SimpleNamespace(**vars(before.data) | {"f": frequency})
    squares = sum(abs(getattr(before, f"U{side}p").magnitude) ** 2 for side in SIDES)
    admittance = (bank / squares).conjugate()
    C = admittance.imag / (2 * math.pi * frequency)
    after, star = _result(data, ("delta", C)), _result(data, ("star", 3 * C))      # Kennelly: Z_λ = Z_Δ/3
    if abs(after.S.magnitude - star.S.magnitude) > 1e-6 * abs(after.S.magnitude):
        raise ValueError(tr("Las dos baterías no dan lo mismo: no se enseña ningún resultado. Es un fallo de Sextant"))
    result = SimpleNamespace(three_phase="battery", before=before, after=after, star=star, target=target, sign=sign, f=frequency,
                             wanted=wanted, bank=bank, CD=Q_(C * 1e6, "microfarad"), CY=Q_(3 * C * 1e6, "microfarad"),
                             Qc=Q_(after.bank.imag, "VAr"), pf=after.pf)
    result.notice = " · ".join(_warnings(result)) or None
    return result


def _warnings(r: SimpleNamespace) -> list[str]:
    """Lo que hay que saber antes de fiarse de la batería."""
    found, S = [], r.after.S.magnitude
    if S.imag < -1e-9 * abs(S):
        found.append(tr("La instalación pasa a ser capacitiva: cede reactiva a la red"))
    if not is_balanced(r.after.data):
        found.append(tr("La carga es desequilibrada: la batería corrige el cos φ del conjunto, no el de cada fase"))
        phases = [x for x in PHASES if _seen(r.after, x).imag < -1e-9 * abs(S) and _seen(r.before, x).imag >= 0]
        if phases:
            found.append(tr("Fases que la red ve ya capacitivas: {}", ", ".join(phases)))
    if abs(r.after.pf - r.target) > 5e-4:
        found.append(tr("El cos φ queda en {} y no en {}: con los condensadores cambia la tensión de la carga",
                        f"{r.after.pf:.3f}", f"{r.target:g}"))
    return found


def _seen(r: SimpleNamespace, phase: str) -> complex:
    """La potencia que da la red por una fase: U_RN·I_R*"""
    return getattr(r, f"U{phase}N").magnitude * getattr(r, f"I{phase}").magnitude.conjugate()
