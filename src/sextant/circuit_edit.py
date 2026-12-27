"""Editar un circuito: añadir, mover, girar, alargar y borrar.

Cada función recibe un Circuit y devuelve otro nuevo, junto con el puesto del elemento tocado, o
con los puestos, si es un grupo: deshacer es volver al circuito anterior. Mover y girar no desconectan nunca: los cables se
estiran y, si hace falta, aparece uno nuevo. Alargar sí suelta el extremo que se mueve.

Los elementos van sobre la cuadrícula, salvo los girados con un ángulo exacto: el extremo que queda
suelto es también un punto al que ir. Aquí un extremo es siempre un punto: by_points() cambia los
"Q1.C" de un archivo por el sitio donde está ese terminal.
"""

import heapq
import itertools
import math
import re
from collections.abc import Callable, Sequence

from sextant.circuit_shapes import RADIUS, parts
from sextant.circuits import (
    KINDS, MIN_LENGTH, TOLERANCE, Branch, Circuit, Device, End, Point, _check_not_on, _check_not_over, check, describe,
    distance, inside, local, position, state_of, terminals, turn,
)
from sextant.i18n import tr

GRID = 0.5            # cm entre dos puntos de la cuadrícula
DETOUR = 3            # cm que se puede apartar un cable para no tocar nada
LENGTH = 2            # cm que mide un elemento recién puesto
# Por qué letra empieza el nombre automático. Los nudos, las tierras y los aparatos de medida no llevan.
NAMES = {"resistor": "R", "impedance": "Z", "capacitor": "C", "inductor": "L", "npn": "Q",
         "voltage source": "V", "ac voltage source": "V", "current source": "I", "ac current source": "I",
         "variable resistor": "R", "potentiometer": "R", "thermistor": "R", "photoresistor": "R", "varistor": "R",
         "polarized capacitor": "C", "variable capacitor": "C", "variable inductor": "L",
         "coupled inductors": "M", "transformer": "T", "battery": "V", "generator": "G",
         "voltage-controlled voltage source": "V", "current-controlled voltage source": "V",
         "voltage-controlled current source": "I", "current-controlled current source": "I",
         "switch": "S", "push button": "S", "no contact": "S", "nc contact": "S", "changeover switch": "S",
         "fuse": "F", "lamp": "H", "motor": "M",
         **dict.fromkeys(("diode", "led", "zener", "schottky", "photodiode"), "D"), "thyristor": "T", "triac": "T",
         **dict.fromkeys(("pnp", "nmos", "pmos", "njfet", "pjfet", "igbt"), "Q"), "op amp": "A"}
SUPPLIES = {"positive supply": "V_CC", "negative supply": "V_EE"}   # todas igual: son el mismo nudo


def ends(element: Branch | Device) -> list[Point]:
    """Los puntos donde se conecta un elemento."""
    if isinstance(element, Branch):
        return [element.start, element.end]
    return [_exact(point) for point in terminals(element).values()]


def by_points(circuit: Circuit) -> Circuit:
    """El mismo circuito, con un punto donde había un "Q1.C". ValueError si ese terminal no existe."""
    def point(end: End) -> Point:
        return _exact(position(end, circuit)) if isinstance(end, str) else end

    return circuit._replace(elements=[
        e._replace(start=point(e.start), end=point(e.end)) if isinstance(e, Branch) else e for e in circuit.elements])


def snap(point: Point) -> Point:
    """El punto de la cuadrícula más cercano: (1.2, 0.4) → (1.0, 0.5)"""
    return tuple(round(value / GRID) * GRID for value in point)


def _exact(point: Point) -> Point:
    """Sin los restos de los redondeos: (0.30000000000000004, 2.999999999) → (0.3, 3.0)"""
    return tuple(near if abs(value - near) < TOLERANCE else round(value, 9) for value, near in zip(point, snap(point)))


def loose_ends(circuit: Circuit, skip: set[int] = frozenset()) -> list[Point]:
    """Los extremos que no están en la cuadrícula, sin los de los elementos `skip`."""
    return [p for k, e in enumerate(circuit.elements) if k not in skip
            for p in ends(e) if not isinstance(p, str) and p != snap(p)]


def hook(circuit: Circuit, point: Point, skip: set[int] = frozenset()) -> Point:
    """El punto de la cuadrícula o el extremo suelto más cercano: donde se engancha el ratón."""
    return min([snap(point), *loose_ends(circuit, skip)], key=lambda p: math.dist(p, point))


def step(circuit: Circuit, point: Point, dx: int, dy: int, skip: set[int] = frozenset()) -> Point:
    """A dónde lleva una flecha: al punto siguiente de la cuadrícula o a un extremo suelto que haya antes."""
    axis, way = (0, dx) if dx else (1, dy)
    lines = point[axis] / GRID
    line = (math.floor(lines) + 1 if way > 0 else math.ceil(lines) - 1) * GRID
    before = [p for p in loose_ends(circuit, skip) if abs(p[1 - axis] - point[1 - axis]) <= GRID / 2
              and 0 < (p[axis] - point[axis]) * way <= (line - point[axis]) * way]
    if before:
        return min(before, key=lambda p: abs(p[axis] - point[axis]))
    side = snap(point)[1 - axis]
    return (side, line) if axis else (line, side)


def find(circuit: Circuit, point: Point, reach: float, first: int | None = None) -> int | None:
    """El elemento más cercano a un punto, a menos de `reach` cm. Si vale, el `first`."""
    away = [min(distance(point, part.start, part.end) for part in _solid([e])) for e in circuit.elements]
    if first is not None and away[first] <= reach:
        return first
    return min((k for k in range(len(away)) if away[k] <= reach), key=away.__getitem__, default=None)


def terminal_at(circuit: Circuit, point: Point, reach: float) -> Point | None:
    """El terminal más cercano a un punto, a menos de `reach` cm (menos en un elemento corto)."""
    near = []
    for e in circuit.elements:
        limit = min(reach, math.dist(e.start, e.end) / 4) if isinstance(e, Branch) else reach
        near += [(math.dist(p, point), p) for p in ends(e) if math.dist(p, point) <= limit]
    return min(near)[1] if near else None


def touched(circuit: Circuit, point: Point, skip: set[int] = frozenset()) -> bool:
    """True si algo que acabe en ese punto queda conectado: hay un terminal o pasa un cable."""
    return any(point in ends(e) or e.kind == "wire" and inside(point, e.start, e.end)
               for k, e in enumerate(circuit.elements) if k not in skip)


def joined(circuit: Circuit, picked: set[int]) -> list[Point]:
    """Los terminales de unos elementos que están conectados con los demás."""
    return [p for k in picked for p in ends(circuit.elements[k]) if touched(circuit, p, picked)]


def check_place(circuit: Circuit, picked: set[int]) -> None:
    """Lanza un ValueError si unos elementos no pueden estar donde están, por los que hay alrededor."""
    for k in picked:
        element = circuit.elements[k]
        for n, other in enumerate(circuit.elements):
            if n in picked:
                continue
            if element.kind == other.kind and isinstance(element, Device) and math.dist(element.at, other.at) < TOLERANCE:
                raise ValueError(tr("{}: ahí ya hay uno igual", describe(element)))
            if any(_crosses(a, b) for a in _symbol(element) for b in _symbol(other)):
                raise ValueError(tr("{}: ahí se cruza con {}", describe(element), describe(other)))
            for a, b in ((element, other), (other, element)):
                if b.kind != "wire":
                    _check_not_on(a, b, circuit)
                    _check_not_over(a, b, circuit)


def _symbol(element: Branch | Device) -> list[Branch]:
    """El símbolo de un elemento, sin sus patillas, para saber si se cruza con otro. Un cable no tiene."""
    if isinstance(element, Device):
        return _solid([element]) if len(KINDS[element.kind].terminals) > 1 else []
    if element.kind == "wire":
        return []
    (x1, y1), (x2, y2) = element.start, element.end
    x, y, part = (x1 + x2) / 2, (y1 + y2) / 2, MIN_LENGTH / 2 / math.dist(element.start, element.end)
    return [Branch(element.kind, (x - (x2 - x1) * part, y - (y2 - y1) * part),
                   (x + (x2 - x1) * part, y + (y2 - y1) * part))]


# --- Cables ---

def _touches(point: Point, element: Branch | Device) -> bool:
    return point in ends(element) or isinstance(element, Branch) and inside(point, element.start, element.end)


def _solid(elements: Sequence[Branch | Device]) -> list[Branch]:
    """Los elementos como los ve un cable que los rodea: un símbolo de un punto son sus trazos."""
    found = []
    for e in elements:
        if isinstance(e, Branch):
            found.append(e)
        elif e.kind in ("npn", "pnp"):
            base, collector, emitter = ends(e)
            found += [Branch(e.kind, collector, emitter), Branch(e.kind, base, e.at)]
        elif len(KINDS[e.kind].terminals) > 1:
            found += [Branch(e.kind, *(_exact(local(e, p)) for p in pair)) for pair in _segments(e)]
        else:
            net = KINDS[e.kind].net
            tip = 0 if not net else 0.5 if e.kind == "positive supply" else -0.5
            found.append(Branch(e.kind, e.at, _exact(local(e, (0, tip)))))
    return found


def _segments(device: Device) -> list[tuple[Point, Point]]:
    """Los tramos rectos de un símbolo hecho con trazos, sin girar. Un círculo es una cruz."""
    pairs = [((-0.45, 0), (0.45, 0))] if "A1" in KINDS[device.kind].terminals else []     # de una bobina a la otra
    for part in parts(device, state_of(device)):
        if part.what == "circle":
            pairs += [((-RADIUS, 0), (RADIUS, 0)), ((0, -RADIUS), (0, RADIUS))]
        pairs += zip(part.points, part.points[1:])
    return pairs


def _side(a: Point, b: Point, c: Point) -> float:
    """Positivo si c queda a la izquierda de a → b; 0 si los tres están en línea."""
    return round((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]), 6)


def _crosses(a: Branch, b: Branch) -> bool:
    return (_side(a.start, a.end, b.start) * _side(a.start, a.end, b.end) < 0
            and _side(b.start, b.end, a.start) * _side(b.start, b.end, a.end) < 0)


def _overlaps(a: Branch, b: Branch) -> bool:
    """True si comparten un trozo, y no solo un punto."""
    if _side(a.start, a.end, b.start) or _side(a.start, a.end, b.end):
        return False
    shared = {p for p in (a.start, a.end) if _touches(p, b)} | {p for p in (b.start, b.end) if _touches(p, a)}
    return len(shared) > 1


def _trouble(path: Sequence[Point], others: list[Branch]) -> int:
    """Cuánto estorba un cable: conexiones que nadie ha pedido y elementos que pisa."""
    total, others = 0, _solid(others)
    for wire in _wires(path):
        for other in others:
            total += sum(inside(end, wire.start, wire.end) for end in (other.start, other.end))
            total += (3 if other.kind == "wire" else 10) * _overlaps(wire, other)
            total += 5 * (other.kind != "wire" and _crosses(wire, other))
    return total + sum(_touches(corner, other) for corner in path[1:-1] for other in others)


def _wires(path: Sequence[Point], current: str = "") -> list[Branch]:
    """Los cables que unen una lista de puntos; el primero lleva el nombre de la corriente."""
    points = _corners(path)
    return [Branch("wire", a, b, current="" if k else current) for k, (a, b) in enumerate(zip(points, points[1:]))]


def _elbows(start: Point, end: Point) -> list[list[Point]]:
    """Los dos caminos con codo de un punto a otro; si están en línea, el recto."""
    if start[0] == end[0] or start[1] == end[1]:
        return [[start, end]]
    return [[start, (end[0], start[1]), end], [start, (start[0], end[1]), end]]


def _route(start: Point, end: Point, others: list[Branch], straight: bool = False) -> list[Point]:
    """El camino de un cable: recto, o con el codo que menos estorbe."""
    return [start, end] if straight else _best(_elbows(start, end), others)


def _best(paths: list[list[Point]], others: list[Branch]) -> list[Point]:
    """El camino que menos estorba. Si estorban todos, busca un rodeo."""
    best = min(paths, key=lambda path: _trouble(path, others))
    return _around(best[0], best[-1], others) or best if _trouble(best, others) else best


def _around(start: Point, end: Point, others: list[Branch]) -> list[Point] | None:
    """El camino más corto por la cuadrícula que no toca nada (A*), o None si no lo hay.

    Solo puede cruzar otro cable de frente. Cada giro cuenta como un rodeo de 1 cm. A las líneas de
    la cuadrícula se añaden las que pasan por los extremos sueltos.
    """
    others = _solid(others)
    known = {point for e in others for point in (e.start, e.end)}
    lines = []
    for k in (0, 1):
        low, high = min(start[k], end[k]) - DETOUR, max(start[k], end[k]) + DETOUR
        grid = {n * GRID for n in range(math.ceil(low / GRID), math.floor(high / GRID) + 1)}
        lines.append(sorted(grid | {p[k] for p in (start, end, *known) if low <= p[k] <= high}))
    after = [dict(zip(line, line[1:])) for line in lines]
    before = [dict(zip(line[1:], line)) for line in lines]
    boxes = [[(min(e.start[k], e.end[k]) - TOLERANCE, max(e.start[k], e.end[k]) + TOLERANCE) for k in (0, 1)]
             for e in others]
    found: dict[Point, list[Branch]] = {}

    def under(point: Point) -> list[Branch]:
        """Lo que hay en un punto. Se guarda: por cada uno se pasa varias veces."""
        if point not in found:
            x, y = point
            found[point] = [e for e, ((x1, x2), (y1, y2)) in zip(others, boxes)
                            if x1 <= x <= x2 and y1 <= y <= y2 and _touches(point, e)]
        return found[point]

    def left(point: Point) -> float:
        """Lo que falta como poco. Se mira antes lo que parece más corto y, si empatan, lo más cercano."""
        return abs(point[0] - end[0]) + abs(point[1] - end[1])

    first = (start, (0, 0))
    costs, came, order = {first: 0.0}, {}, itertools.count()
    waiting = [(left(start), left(start), next(order), first)]
    done = set()
    while waiting:
        *_, state = heapq.heappop(waiting)
        here, way = state
        if here == end:
            path = [here]
            while state in came:
                state = came[state]
                path.append(state[0])
            return path[::-1]
        if state in done:
            continue
        done.add(state)
        crossing = here != start and under(here)
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            along = (after if dx + dy > 0 else before)[0 if dx else 1].get(here[0 if dx else 1])
            turning = way not in ((dx, dy), (0, 0))
            if along is None or crossing and turning:
                continue
            there = (along, here[1]) if dx else (here[0], along)
            if there != end and (there in known or any(
                    e.kind != "wire" or not _side(e.start, e.end, (e.start[0] + dx, e.start[1] + dy))
                    for e in under(there))):
                continue
            new, cost = (there, (dx, dy)), costs[state] + math.dist(here, there) + turning
            if cost < costs.get(new, math.inf):
                costs[new], came[new] = cost, state
                heapq.heappush(waiting, (cost + left(there), left(there), next(order), new))
    return None


def _corners(path: Sequence[Point]) -> list[Point]:
    """El camino sin los puntos repetidos ni los que quedan en mitad de un tramo recto."""
    points = [p for k, p in enumerate(path) if k == 0 or p != path[k - 1]]
    return [p for k, p in enumerate(points)
            if k in (0, len(points) - 1) or points[k - 1] == points[k + 1]
            or not inside(p, points[k - 1], points[k + 1])]


def _tidy(elements: list[Branch | None], picked: set[int]) -> tuple[list[Branch | None], set[int]]:
    """Junta en uno los cables que se pisan, y los que siguen en línea sin nada más en su unión.

    Los de un grupo no se juntan con los de fuera: el grupo tiene que seguir siendo el mismo.
    """
    for a, first in enumerate(elements):
        for b, second in enumerate(elements):
            if a >= b or not first or not second or first.kind != "wire" or second.kind != "wire" \
                    or first.current and second.current or not _in_line(first, second, elements) \
                    or len(picked) > 1 and (a in picked) != (b in picked):
                continue
            keep = second if second.current else first      # el que da el sentido
            points = [first.start, first.end, second.start, second.end]
            start, end = max(((p, q) for p in points for q in points), key=lambda pair: math.dist(*pair))
            if (end[0] - start[0]) * (keep.end[0] - keep.start[0]) \
                    + (end[1] - start[1]) * (keep.end[1] - keep.start[1]) < 0:
                start, end = end, start
            merged = list(elements)
            merged[a], merged[b] = Branch("wire", start, end, current=keep.current), None
            return _tidy(merged, picked - {b} | {a} if b in picked else picked)
    return elements, picked


def _in_line(a: Branch, b: Branch, elements: list[Branch | None]) -> bool:
    if _side(a.start, a.end, b.start) or _side(a.start, a.end, b.end):
        return False
    if _overlaps(a, b):                   # salvo que un extremo conecte con otro cable que cruza
        return not any(inside(point, e.start, e.end) for e in elements if isinstance(e, Branch) and e not in (a, b)
                       for point in (a.start, a.end, b.start, b.end))
    return any(sum(_touches(point, e) for e in elements if e) == 2
               for point in {a.start, a.end} & {b.start, b.end})


def _cut(elements: list[Branch | None], new: Branch | Device) -> list[Branch | None]:
    """Un elemento puesto encima de un cable lo corta: si no, el cable lo dejaría en corto.

    Uno que une dos terminales sin pasar por encima del símbolo es a propósito, y se queda.
    """
    result = []
    for wire in elements:
        on = [p for p in ends(new) if _touches(p, wire)] if wire and wire.kind == "wire" \
            and not isinstance(wire.start, str) and not isinstance(wire.end, str) else []
        on.sort(key=lambda p: math.dist(p, wire.start))
        if len(on) > 1 and _runs_over(Branch("wire", on[0], on[-1]), new):
            pieces = _wires([wire.start, on[0]]) + _wires([on[-1], wire.end])
            if pieces:
                pieces[0] = pieces[0]._replace(current=wire.current)
            result += [pieces[0] if pieces else None]      # en su puesto; el otro trozo, al final
            elements = elements + pieces[1:]
        else:
            result.append(wire)
    return result + elements[len(result):]


def _runs_over(wire: Branch, element: Branch | Device) -> bool:
    """True si un cable pasa por encima de un símbolo."""
    try:
        check(Circuit([element._replace(control="") if isinstance(element, Branch) else element, wire]))
    except ValueError:
        return True
    return False


def _finish(circuit: Circuit, elements: list[Branch | None], picked: set[int]) -> tuple[Circuit, set[int]]:
    return _without_gaps(circuit, *_tidy(elements, picked))


def _without_gaps(circuit: Circuit, elements: list, picked: set[int]) -> tuple[Circuit, set[int]]:
    """Quita los huecos (None) de los elementos que ya no están y junta los extremos casi iguales."""
    kept = circuit._replace(elements=[e for e in elements if e])
    seen = [p for e in kept.elements if isinstance(e, Device) for p in ends(e)]    # los símbolos mandan
    same = {}
    for point in loose_ends(kept):
        same[point] = next((p for p in seen if math.dist(p, point) < TOLERANCE), point)
        seen.append(same[point])
    if any(old != new for old, new in same.items()):
        kept = kept._replace(elements=[
            e if isinstance(e, Device) else e._replace(start=same.get(e.start, e.start), end=same.get(e.end, e.end))
            for e in kept.elements])
    return kept, {k - elements[:k].count(None) for k in picked}


def _only(circuit: Circuit, picked: set[int]) -> tuple[Circuit, int]:
    return circuit, *picked


# --- Operaciones ---

def add(circuit: Circuit, kind: str, start: Point, end: Point, straight: bool = False) -> tuple[Circuit, int]:
    """Añade un elemento con su nombre (R_1, V_1, I_1...), o un cable, con codo si hace falta."""
    elements = list(circuit.elements)
    if kind == "wire":
        check(Circuit([Branch(kind, start, end)]))
        elements += _wires(_route(start, end, elements, straight))
    else:
        new = Branch(kind, start, end, _name_for(kind, elements))
        check(Circuit([new]))             # demasiado corto, o sin longitud
        elements = [*_cut(elements, new), new]
    return _only(*_finish(circuit, elements, {len(elements) - 1}))


def put(circuit: Circuit, kind: str, at: Point, angle: float = 0, mirrored: bool = False) -> tuple[Circuit, int]:
    """Pone un elemento entero, centrado en un punto, con su longitud normal y girado."""
    if not KINDS[kind].terminals:
        x, y = turn((LENGTH / 2, 0), angle)
        return add(circuit, kind, _exact((at[0] - x, at[1] - y)), _exact((at[0] + x, at[1] + y)))
    new = Device(kind, at, angle, _name_for(kind, circuit.elements), mirrored=mirrored)
    elements = [*_cut(list(circuit.elements), new), new]
    return _only(*_finish(circuit, elements, {len(elements) - 1}))


def _name_for(kind: str, elements: Sequence[Branch | Device]) -> str:
    """El primer nombre libre para un elemento nuevo: R_1, R_2... Las alimentaciones comparten el suyo."""
    if kind in SUPPLIES:
        return SUPPLIES[kind]
    if kind not in NAMES:
        return ""
    used = {e.name for e in elements}
    return next(name for n in range(1, len(elements) + 2) if (name := f"{NAMES[kind]}_{n}") not in used)


def insert(circuit: Circuit, picked: set[int]) -> tuple[Circuit, set[int]]:
    """Si unos elementos han caído encima de un cable, lo corta y quedan intercalados en él."""
    elements = list(circuit.elements)
    for k in picked:
        if elements[k].kind != "wire":
            elements = _cut(elements, elements[k])
    return (circuit, picked) if elements == list(circuit.elements) else _finish(circuit, elements, picked)


def delete(circuit: Circuit, *picked: int) -> Circuit:
    return circuit._replace(elements=[e for k, e in enumerate(circuit.elements) if k not in picked])


def replace(circuit: Circuit, index: int, new: Branch | Device) -> Circuit:
    """Cambia los datos de un elemento sin moverlo.

    Si cambia el nombre de su tensión o de su corriente, las fuentes que controla lo siguen.
    """
    old, renamed = circuit.elements[index], {}
    if isinstance(new, Branch):
        for what in ("voltage", "current"):
            before, after = getattr(old, what), getattr(new, what)
            if before and after and before != after:
                renamed[what, before] = after
    elements = [new if k == index else e for k, e in enumerate(circuit.elements)]
    return circuit._replace(elements=[
        e._replace(control=renamed[KINDS[e.kind].control, e.control])
        if isinstance(e, Branch) and (KINDS[e.kind].control, e.control) in renamed else e for e in elements])


def next_state(circuit: Circuit, index: int) -> Circuit:
    """Abre o cierra un contacto, o pasa un conmutador al otro lado."""
    element = circuit.elements[index]
    states = KINDS[element.kind].states
    after = states[(states.index(state_of(element)) + 1) % len(states)]
    return replace(circuit, index, element._replace(state="" if after == states[0] else after))


def flip_dot(circuit: Circuit, index: int, winding: str = "secondary") -> Circuit:
    """Pasa el punto de polaridad de una bobina, "primary" o "secondary", a su otro extremo."""
    element, field = circuit.elements[index], f"{winding}_dot_down"
    return replace(circuit, index, element._replace(**{field: not getattr(element, field)}))


def swap(circuit: Circuit, index: int) -> Circuit:
    """Invierte los extremos: una fuente cambia de polaridad, y una corriente, de sentido.

    En un transformador o unas bobinas acopladas, lo que se invierte es el punto del secundario.
    """
    element = circuit.elements[index]
    if isinstance(element, Device):
        return flip_dot(circuit, index)
    return replace(circuit, index, element._replace(start=element.end, end=element.start))


def flip_label(circuit: Circuit, index: int) -> Circuit:
    """Pasa el nombre y el valor al otro lado, y la tensión al contrario. Los signos no cambian."""
    element = circuit.elements[index]
    return replace(circuit, index, element._replace(label_reversed=not element.label_reversed))


def move(circuit: Circuit, index: int, dx: float, dy: float) -> tuple[Circuit, int]:
    """Mueve un elemento y se lleva sus conexiones."""
    return _only(*move_group(circuit, {index}, dx, dy))


def move_group(circuit: Circuit, picked: set[int], dx: float, dy: float) -> tuple[Circuit, set[int]]:
    """Mueve varios elementos a la vez: entre ellos no cambia nada, y los cables de fuera se estiran."""
    return _change(circuit, picked, lambda point: (point[0] + dx, point[1] + dy))


def rotate(circuit: Circuit, index: int, pivot: Point) -> tuple[Circuit, int]:
    """Gira un elemento 90° en sentido antihorario alrededor de uno de sus extremos."""
    return _only(*rotate_group(circuit, {index}, pivot))


def rotate_group(circuit: Circuit, picked: set[int], pivot: Point, way: int = 1) -> tuple[Circuit, set[int]]:
    """Gira varios elementos 90° alrededor de un punto: en sentido antihorario o, con way = -1, al revés."""
    return _change(circuit, picked, lambda point: (pivot[0] - way * (point[1] - pivot[1]),
                                                   pivot[1] + way * (point[0] - pivot[0])))


def mirror_group(circuit: Circuit, picked: set[int], pivot: Point) -> tuple[Circuit, set[int]]:
    """Refleja unos elementos de izquierda a derecha, como en un espejo de pie que pasa por un punto."""
    return _change(circuit, picked, lambda point: (2 * pivot[0] - point[0], point[1]))


def angle_of(element: Branch | Device) -> float:
    """El ángulo de `start` a `end`, o el de un símbolo, en grados, de 0 a 360 y en sentido antihorario."""
    if isinstance(element, Device):
        return element.angle % 360
    (x1, y1), (x2, y2) = element.start, element.end
    return round(math.degrees(math.atan2(y2 - y1, x2 - x1)), 6) % 360


def turn_to(circuit: Circuit, index: int, pivot: Point, angle: float) -> tuple[Circuit, int]:
    """Gira un elemento alrededor de un punto hasta un ángulo exacto, sin cambiar su longitud."""
    element = circuit.elements[index]
    if isinstance(element, Device):
        away = angle - element.angle
    else:
        (x1, y1), (x2, y2) = element.start, element.end
        away = angle - math.degrees(math.atan2(y2 - y1, x2 - x1))

    def turned(point: Point) -> Point:
        x, y = turn((point[0] - pivot[0], point[1] - pivot[1]), away)
        return pivot[0] + x, pivot[1] + y

    return _only(*_change(circuit, {index}, turned))


def centre(circuit: Circuit, picked: set[int]) -> Point:
    """El centro de unos elementos, ajustado a la cuadrícula. Un símbolo solo gira sobre su punto.

    Para dar varios giros seguidos hay que usar siempre el mismo: si el grupo mide un número impar
    de pasos, su centro cae entre dos puntos, y después de girar el ajuste podría dar el otro.
    """
    if len(picked) == 1 and isinstance(circuit.elements[min(picked)], Device):
        return circuit.elements[min(picked)].at
    points = [p for k in picked for p in ends(circuit.elements[k])]
    return snap(tuple((min(p[k] for p in points) + max(p[k] for p in points)) / 2 for k in (0, 1)))


def in_box(circuit: Circuit, a: Point, b: Point) -> set[int]:
    """Los elementos que caben enteros en el recuadro de esquinas a y b."""
    low, high = ([pick(a[k], b[k]) for k in (0, 1)] for pick in (min, max))
    return {n for n, e in enumerate(circuit.elements)
            if all(low[k] <= point[k] <= high[k] for point in ends(e) for k in (0, 1))}


def duplicate(circuit: Circuit, picked: set[int], dx: float, dy: float) -> tuple[Circuit, set[int]]:
    """Copia unos elementos, desplazados, con nombres libres: R_1 → R_2.

    La copia conserva sus conexiones: si se copian Q1 y un cable a "Q1.C", el cable nuevo va a
    "Q2.C". Si Q1 no se copia, el cable acaba en un punto. Con lo demás solo conecta si lo toca.
    Una fuente dependiente pasa a depender de la copia de lo que la controla, si también se copia.
    """
    originals = [circuit.elements[k] for k in sorted(picked)]
    used = {name for e in circuit.elements for name in _names(e)}
    names = {"": ""} | {e.name: e.name for e in originals if KINDS[e.kind].net == "supply"}
    for name in (name for e in originals for name in _names(e)):
        if name not in names:
            names[name] = _free_name(name, used)
            used.add(names[name])
    devices = {e.name for e in originals if isinstance(e, Device)}

    def shifted(end: End) -> End:
        if isinstance(end, str) and end.partition(".")[0] in devices:
            name, _, terminal = end.partition(".")
            return f"{names[name]}.{terminal}"
        x, y = position(end, circuit)
        return _exact((x + dx, y + dy))

    elements, copies = list(circuit.elements), []
    for e in originals:
        if isinstance(e, Device):
            copies.append(e._replace(at=shifted(e.at), name=names[e.name]))
            elements = _cut(elements, copies[-1])
        else:
            copies.append(e._replace(start=shifted(e.start), end=shifted(e.end), name=names[e.name],
                                     voltage=names[e.voltage], current=names[e.current],
                                     control=names.get(e.control, e.control)))
            if e.kind != "wire":
                elements = _cut(elements, copies[-1])
    count = len(elements)
    return _without_gaps(circuit, elements + copies, set(range(count, count + len(copies))))


def _names(element: Branch | Device) -> list[str]:
    """Los nombres que lleva un elemento, el suyo y los de su tensión y su corriente."""
    names = [element.name] if isinstance(element, Device) else [element.name, element.voltage, element.current]
    return [name for name in names if name]


def _free_name(name: str, used: set[str]) -> str:
    """El siguiente nombre que no está cogido: R_1 → R_2, Q9 → Q10, E → E_2"""
    base, number = re.fullmatch(r"(.*?)(\d*)", name).groups()
    number = int(number) if number else 1
    base = base if base != name else name + "_"
    return next(new for new in (f"{base}{number + n}" for n in range(1, len(used) + 2)) if new not in used)


def stretch(circuit: Circuit, index: int, which: str, point: Point, straight: bool = False) -> tuple[Circuit, int]:
    """Lleva un extremo ("start" o "end") a otro punto; lo que hubiera conectado ahí se queda.

    Si algo acaba a mitad de un cable, solo se mueve el tramo que va detrás.
    """
    old, elements = circuit.elements[index], list(circuit.elements)
    new = old._replace(**{which: point})
    check(Circuit([new]))
    tees = _tees(old, elements) if new.kind == "wire" else []
    if tees:
        end = getattr(old, which)
        tee = min(tees, key=lambda p: math.dist(p, end))
        elements[index] = _between(old, _far(old, end), tee)
        elements += [Branch("wire", tee, point)] if straight else _wires(_route(tee, point, elements))
    elif new.kind == "wire" and not straight:
        others = elements[:index] + elements[index + 1:]
        elements[index], *rest = _wires(_route(new.start, new.end, others), new.current)
        elements += rest
    else:
        elements[index] = new
    return _only(*_finish(circuit, elements, {index}))


def _placed(element: Branch | Device, place: Callable[[Point], Point]) -> Branch | Device:
    """El elemento en su nuevo sitio. Un símbolo gira lo mismo que giren los puntos, y se refleja con ellos."""
    (x, y), right, up = place((0, 0)), place((1, 0)), place((0, 1))
    reflected = (right[0] - x) * (up[1] - y) < (right[1] - y) * (up[0] - x)
    if isinstance(element, Branch):       # el texto va a un lado de su sentido, que también se refleja
        return element._replace(start=_exact(place(element.start)), end=_exact(place(element.end)),
                                label_reversed=element.label_reversed != (reflected and element.kind != "wire"))
    away = round(math.degrees(math.atan2(right[1] - y, right[0] - x)), 9)
    if reflected:                         # reflejar algo girado es girar al revés lo reflejado
        away -= 180 + 2 * element.angle
    angle = round((element.angle + away) % 360, 9) % 360 if away else element.angle
    return element._replace(at=_exact(place(element.at)), angle=angle, mirrored=element.mirrored != reflected)


def _change(circuit: Circuit, picked: set[int], place: Callable[[Point], Point]) -> tuple[Circuit, set[int]]:
    """Lleva unos elementos a otro sitio, `place(punto)`, y detrás, todo lo que tenían conectado."""
    elements, contacts, moved = list(circuit.elements), {}, set()
    waiting = set(picked)
    while waiting:
        for k in sorted(waiting, key=lambda k: isinstance(elements[k], Branch)):     # antes, los símbolos
            old = circuit.elements[k]
            elements[k] = _placed(old, place)
            contacts = dict(zip(ends(old), ends(elements[k]))) | contacts
            if isinstance(old, Branch):       # al mismo punto exacto que lo que tenga conectado
                elements[k] = elements[k]._replace(start=contacts[old.start], end=contacts[old.end])
        moved |= waiting
        for k in waiting:                 # también lo que acababa a mitad de un cable
            old = circuit.elements[k]
            for point in (p for n, e in enumerate(circuit.elements) if n not in moved for p in ends(e)):
                if old.kind == "wire" and point not in contacts and inside(point, old.start, old.end) \
                        and not _touches(point, elements[k]):
                    contacts[point] = _exact(place(point))
        # Un cable entre dos puntos que se mueven va con ellos, y puede llevar algo a la mitad.
        waiting = {k for k, e in enumerate(circuit.elements)
                   if k not in moved and e.kind == "wire" and e.start in contacts and e.end in contacts}
    # Solo lo que ya estaba: los cables que van saliendo no cuentan.
    attached = {at: [k for k, e in enumerate(circuit.elements) if k not in picked and _touches(at, e)]
                for at in contacts}
    if not any(attached.values()):        # suelto, y puesto sobre un cable
        for k in picked:
            if elements[k].kind != "wire":
                elements = _cut(elements, elements[k])
    left = {at: [k for k in found if k not in moved] for at, found in attached.items()}
    # Primero, donde solo sale un cable nuevo. Los que se estiran, después, y no lo sueltan.
    for at in sorted(contacts, key=lambda at: len(left[at]) == 1 and _ends_at(at, elements[left[at][0]])):
        if at != contacts[at]:
            _pull(elements, left[at], at, contacts[at], picked)
    return _finish(circuit, elements, picked)


def _ends_at(point: Point, element: Branch | Device) -> bool:
    return element.kind == "wire" and point in (element.start, element.end)


def _pull(elements: list[Branch | None], attached: list[int], at: Point, to: Point, fixed: set[int]) -> None:
    """Lo que estaba conectado en `at` tiene que llegar a `to`, sin tocar los `fixed`. Cambia la lista."""
    still = [k for k in attached if elements[k] and _touches(at, elements[k])]
    if not still:
        return
    k = still[0]
    wire = elements[k]
    if len(still) > 1 or wire.kind != "wire" or inside(at, wire.start, wire.end):
        if any(elements[n].kind == "wire" and _touches(to, elements[n]) for n in still):
            return                        # sigue sobre el mismo cable
        others = [e for e in elements if e]
        elements += _wires(_route(at, to, others))
        return
    # Un solo cable: se estira. Si acababa en una esquina, la esquina se desliza con él.
    far = _far(wire, at)
    tees = _tees(wire, elements)
    if tees:                              # solo se estira el último tramo: el resto sujeta lo demás
        tee = min(tees, key=lambda point: math.dist(point, at))
        elements[k] = _between(wire, far, tee)
        wire, far, k = Branch("wire", tee, at), tee, len(elements)
        elements.append(wire)
    if to == far:
        elements[k] = None
        return
    others = [e for n, e in enumerate(elements) if e and n != k]
    upright, level = at[0] == far[0], at[1] == far[1]
    if not upright and not level:
        elements[k] = _between(wire, far, to)
        return
    meeting = [n for n, e in enumerate(elements) if e and n != k and _touches(far, e)]
    slid = (far[0], to[1]) if level else (to[0], far[1])
    if len(meeting) == 1 and meeting[0] not in fixed and slid != far:
        other = elements[meeting[0]]
        if other.kind == "wire" and far in (other.start, other.end):
            beyond = _far(other, far)
            rest = [e for e in others if e is not other]
            shifted = _between(other, beyond, slid)
            if beyond[not level] == far[not level] and beyond != slid and not _trouble([beyond, slid, to], rest) \
                    and all(_touches(point, shifted) for point in _tees(other, elements)):
                elements[meeting[0]] = shifted
                elements[k] = wire._replace(start=slid, end=to) if wire.start == far \
                    else wire._replace(start=to, end=slid)
                return
    path = _best(_elbows(far, to), others)
    pieces = _wires(path if wire.start == far else path[::-1], wire.current)
    elements[k] = pieces[0]
    elements += pieces[1:]


def _tees(wire: Branch, elements: list[Branch | None]) -> list[Point]:
    """Los puntos donde otros elementos acaban a mitad de un cable."""
    return [p for e in elements if e for p in ends(e) if inside(p, wire.start, wire.end)]


def _far(wire: Branch, end: Point) -> Point:
    """El otro extremo de un cable."""
    return wire.end if wire.start == end else wire.start


def _between(wire: Branch, fixed: Point, to: Point) -> Branch:
    """El cable con un extremo fijo y el otro en `to`, sin cambiar su sentido."""
    return wire._replace(end=to) if wire.start == fixed else wire._replace(start=to)
