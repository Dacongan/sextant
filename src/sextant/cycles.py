"""Ciclos termodinámicos: equipos unidos por tuberías.

Un equipo (Device) tiene una entrada y una salida. Una tubería (Pipe) va de un equipo a otro, en el
sentido del fluido, y es un estado: lleva su número y los datos que se conozcan de él.

    cycle = Cycle(
        devices=[Device("pump", "B", eta="0.8"), Device("boiler", "Caldera"),
                 Device("turbine", "T", eta="0.85"), Device("condenser", "Cond")],
        pipes=[Pipe("Cond", "B", x="0"), Pipe("B", "Caldera"),
               Pipe("Caldera", "T", P="80 [bar]", T="480 [C]"), Pipe("T", "Cond", P="0.08 [bar]")],
        fluid="Water", power="100 [MW]")
    check(cycle)          # lo que esté mal unido o mal escrito es un ValueError que dice dónde
    numbered(cycle)       # las tuberías con su número, siguiendo el fluido

Sin start o sin end, la tubería viene de fuera o sale fuera: un ciclo abierto. Los datos son el texto
que escribe el usuario; datum() lo pasa a como se escribe en la Hoja. Las ecuaciones salen de
cycle_equations.py y se resuelven en cycle_solver.py. Funciones puras: aquí no se dibuja ni se calcula.
"""

import re
from collections.abc import Sequence
from typing import NamedTuple

from sextant.drawing import Point
from sextant.i18n import tr


# --- El modelo ---

class Device(NamedTuple):
    """Un equipo. De sus datos solo se usan los de su tipo (KINDS)."""
    kind: str
    name: str
    at: Point = (0, 0)            # su sitio en el dibujo
    eta: str = ""                 # rendimiento isentrópico
    W: str = ""                   # potencia: positiva si la da el fluido
    Q: str = ""                   # calor: positivo si entra en el fluido
    incompressible: bool = False  # de una bomba: el trabajo ideal es v·ΔP, y no h2s − h1


class Pipe(NamedTuple):
    """Una tubería y su estado."""
    start: str = ""               # el equipo del que sale
    end: str = ""                 # el equipo al que llega
    number: int = 0               # 0: se numera sola
    P: str = ""
    T: str = ""
    x: str = ""
    h: str = ""
    s: str = ""
    m: str = ""


class Cycle(NamedTuple):
    devices: Sequence[Device]
    pipes: Sequence[Pipe]
    fluid: str = "Water"
    ideal: bool = False           # gas ideal con cp variable, en lugar del fluido real
    cp: str = ""                  # con cp y gamma, un gas perfecto: cp constante, como en clase
    gamma: str = ""
    power: str = ""               # potencia neta
    eta: str = ""                 # rendimiento del ciclo
    EER: str = ""
    COP: str = ""


class Kind(NamedTuple):
    """Una fila de la tabla de equipos."""
    label: str
    role: str                     # "work", "heat" o "valve"
    sign: int                     # el signo normal de su trabajo o de su calor
    data: tuple[str, ...]         # los datos que admite


KINDS = {
    "turbine": Kind(tr("turbina"), "work", 1, ("eta", "W")),
    "compressor": Kind(tr("compresor"), "work", -1, ("eta", "W")),
    "pump": Kind(tr("bomba"), "work", -1, ("eta", "W")),
    "boiler": Kind(tr("caldera"), "heat", 1, ("Q",)),
    "reheater": Kind(tr("recalentador"), "heat", 1, ("Q",)),
    "evaporator": Kind(tr("evaporador"), "heat", 1, ("Q",)),
    "condenser": Kind(tr("condensador de vapor"), "heat", -1, ("Q",)),
    "cooler": Kind(tr("enfriador"), "heat", -1, ("Q",)),
    "valve": Kind(tr("válvula"), "valve", 0, ()),
}
PIPE_DATA = ("P", "T", "x", "h", "s", "m")
CYCLE_DATA = ("power", "eta", "EER", "COP", "cp", "gamma")
RESERVED = ("neto", "ent", "net", "in")     # w_neto y q_ent son del ciclo entero, en los dos idiomas

# La unidad de cada dato si se escribe solo el número; vacía si no lleva.
UNITS = {"P": "bar", "T": "C", "x": "", "h": "kJ/kg", "s": "kJ/kg-K", "m": "kg/s", "eta": "", "W": "kW",
         "Q": "kW", "power": "kW", "EER": "", "COP": "", "cp": "kJ/kg-K", "gamma": ""}
DATUM = re.compile(r"\s*([-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?)\s*(?:\[([^\[\]]+)\]|([^\s\d\[\]][^\[\]]*))?\s*")


# --- Los datos ---

def datum(field: str, text: str) -> str:
    """Un dato como va en la Hoja: ("P", "80") → '80 [bar]'; ("eta", "85 %") → '85 [%]'"""
    from sextant.modules.units import parse_unit

    match = DATUM.fullmatch(text)
    if not match:
        raise ValueError(tr("«{}» no se entiende: escribe un número y su unidad, como 80 [bar]", text))
    number, unit = match[1].replace(",", "."), (match[2] or match[3] or "").strip()
    usual = UNITS[field]
    unit = unit or usual
    if parse_unit(unit or "%").dimensionality != parse_unit(usual or "%").dimensionality:
        raise ValueError(tr("«{}» no es una unidad de {}", unit, field) if usual else
                         tr("«{}»: {} no lleva unidad", text, field))
    return f"{number} [{unit}]" if unit else number


def is_gas(cycle: Cycle) -> bool:
    """True si es un gas ideal, con cp variable o constante: no tiene título x."""
    return cycle.ideal or bool(cycle.cp or cycle.gamma)


def _between_0_and_1(field: str, text: str) -> None:
    code = datum(field, text)
    value = float(code.split()[0]) / (100 if "%" in code else 1)
    if not (0 < value <= 1 if field == "eta" else 0 <= value <= 1):
        raise ValueError(tr("{} va de 0 a 1 (o en %): {}", "η" if field == "eta" else "x", text))


# --- Unir y numerar ---

def pipe_title(pipe: Pipe, number: int) -> str:
    """'tubería 3 (Caldera → T)'"""
    return tr("tubería {} ({} → {})", number, pipe.start or tr("fuera"), pipe.end or tr("fuera"))


def device_title(device: Device) -> str:
    """'turbina T'"""
    return f"{KINDS[device.kind].label} {device.name}"


def _check_joints(cycle: Cycle) -> None:
    """Cada equipo, con una entrada y una salida, y todo en un solo circuito."""
    if not cycle.devices:
        raise ValueError(tr("El ciclo no tiene ningún equipo"))
    names = [device.name for device in cycle.devices]
    for device in cycle.devices:
        if device.kind not in KINDS:
            raise ValueError(tr("Este Sextant no conoce el equipo «{}»", device.kind))
        if not re.fullmatch(r"\w{1,20}", device.name):
            raise ValueError(tr("El nombre de un equipo solo lleva letras, números y _: «{}»", device.name))
        if device.name in RESERVED:
            raise ValueError(tr("Un equipo no se puede llamar «{}»: es el nombre de un resultado", device.name))
        if names.count(device.name) > 1:
            raise ValueError(tr("Hay dos equipos que se llaman «{}»", device.name))
        arriving = sum(pipe.end == device.name for pipe in cycle.pipes)
        leaving = sum(pipe.start == device.name for pipe in cycle.pipes)
        if arriving != 1 or leaving != 1:
            raise ValueError(tr("{}: tiene que tener una tubería de entrada y una de salida, y tiene {} y {}",
                                device_title(device), arriving, leaving))
    for pipe in cycle.pipes:
        for name in (pipe.start, pipe.end):
            if name and name not in names:
                raise ValueError(tr("Una tubería va a «{}», que no es ningún equipo", name))
        if not pipe.start and not pipe.end:
            raise ValueError(tr("Hay una tubería que no está unida a ningún equipo"))


def in_order(cycle: Cycle) -> list[Pipe]:
    """Las tuberías siguiendo el fluido: desde la que viene de fuera o, si no, la que entra en la bomba o en el compresor."""
    following = {pipe.start: pipe for pipe in cycle.pipes if pipe.start}
    first = next((pipe for pipe in cycle.pipes if not pipe.start), None)
    for kind in ("pump", "compressor"):
        name = next((device.name for device in cycle.devices if device.kind == kind), None)
        first = first or next((pipe for pipe in cycle.pipes if name and pipe.end == name), None)
    pipe = first or cycle.pipes[0]
    found = []
    while pipe is not None and pipe not in found:
        found.append(pipe)
        pipe = following.get(pipe.end)
    return found


def numbered(cycle: Cycle) -> list[tuple[int, Pipe]]:
    """[(número, tubería)] siguiendo el fluido. Las que no llevan número toman el siguiente que esté libre."""
    pipes = in_order(cycle)
    taken = {pipe.number for pipe in pipes if pipe.number}
    free = iter(n for n in range(1, 2 * len(pipes) + 1) if n not in taken)
    return [(pipe.number or next(free), pipe) for pipe in pipes]


def around(cycle: Cycle) -> dict[str, tuple[int, int]]:
    """{equipo: (número de la tubería que entra, número de la que sale)}"""
    pipes = numbered(cycle)
    return {device.name: (next(n for n, pipe in pipes if pipe.end == device.name),
                          next(n for n, pipe in pipes if pipe.start == device.name))
            for device in cycle.devices}


# --- Comprobar ---

def check(cycle: Cycle) -> None:
    """Lanza un ValueError que dice qué está mal unido o mal escrito. Si faltan o sobran datos lo dice cycle_solver."""
    _check_joints(cycle)
    if not re.fullmatch(r"[\w .()&+-]{1,80}", cycle.fluid):
        raise ValueError(tr("«{}» no es el nombre de un fluido", cycle.fluid))
    pipes = numbered(cycle)
    if len(pipes) < len(cycle.pipes):
        raise ValueError(tr("Hay dos circuitos separados: cada ciclo va en su archivo"))
    pump = next((device for device in cycle.devices if device.kind == "pump"), None)
    if pump and is_gas(cycle):
        raise ValueError(tr("{}: una bomba no mueve un gas: pon un compresor", device_title(pump)))
    numbers = [n for n, _ in pipes]
    for n, pipe in pipes:
        if numbers.count(n) > 1 or n < 0:
            raise ValueError(tr("Hay dos tuberías con el número {}", n))
        if is_gas(cycle) and pipe.x:
            raise ValueError(tr("{}: un gas ideal no tiene título x", pipe_title(pipe, n)))
    if bool(cycle.cp) != bool(cycle.gamma):
        raise ValueError(tr("Un gas con cp constante necesita los dos datos: cp y gamma"))
    owners = [(pipe_title(pipe, n), pipe, PIPE_DATA) for n, pipe in pipes]
    owners += [(device_title(device), device, ("eta", "W", "Q")) for device in cycle.devices]
    owners.append((tr("ciclo"), cycle, CYCLE_DATA))
    for title, owner, fields in owners:
        for field in fields:
            text = getattr(owner, field)
            if not text:
                continue
            if isinstance(owner, Device) and field not in KINDS[owner.kind].data:
                raise ValueError(tr("{}: no lleva el dato {}", title, field))
            try:
                datum(field, text)
                if field in ("eta", "x"):
                    _between_0_and_1(field, text)
                if field == "gamma" and float(datum(field, text)) <= 1:
                    raise ValueError(tr("γ tiene que ser mayor que 1: {}", text))
                if field == "cp" and float(datum(field, text).split()[0]) <= 0:
                    raise ValueError(tr("cp tiene que ser mayor que 0: {}", text))
            except ValueError as error:
                raise ValueError(f"{title}: {error}") from None
