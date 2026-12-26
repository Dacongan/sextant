"""Editar un circuito: añadir, mover, girar, alargar y borrar.

Cada función recibe un Circuit y devuelve otro nuevo, junto con el puesto del elemento tocado, o
con los puestos, si es un grupo: deshacer es volver al circuito anterior. Mover y girar no desconectan nunca: los cables se
estiran y, si hace falta, aparece uno nuevo. Alargar sí suelta el extremo que se mueve.

De momento solo hay elementos de dos terminales (Branch). Van entre puntos de la cuadrícula, salvo
los girados con un ángulo exacto: el extremo que queda suelto es también un punto al que ir.
"""

import heapq
import math
import re
from collections.abc import Callable, Sequence

from sextant.circuits import (
    KINDS, TOLERANCE, Branch, Circuit, Device, End, Point, check, describe, distance, inside, position, turn,
)
from sextant.i18n import tr

GRID = 0.5            # cm entre dos puntos de la cuadrícula
DETOUR = 3            # cm que se puede apartar un cable para no tocar nada
NAMES = {"voltage": "V", "current": "I", "": "R"}   # por qué letra empieza el nombre automático


KNOWN = ("wire", "resistor", "voltage source", "ac voltage source", "current source", "ac current source")


def check_editable(circuit: Circuit) -> None:
    """Lanza un ValueError si hay algún elemento que el editor todavía no sabe dibujar."""
    for e in circuit.elements:
        if e.kind not in KNOWN or isinstance(e.start, str) or isinstance(e.end, str):
            raise ValueError(tr("tiene elementos que el editor todavía no dibuja: {}", describe(e)))


def snap(point: Point) -> Point:
    """El punto de la cuadrícula más cercano: (1.2, 0.4) → (1.0, 0.5)"""
    return tuple(round(value / GRID) * GRID for value in point)


def _exact(point: Point) -> Point:
    """Sin los restos de los redondeos: (0.30000000000000004, 2.999999999) → (0.3, 3.0)"""
    return tuple(near if abs(value - near) < TOLERANCE else round(value, 9) for value, near in zip(point, snap(point)))


def loose_ends(circuit: Circuit, skip: set[int] = frozenset()) -> list[Point]:
    """Los extremos que no están en la cuadrícula, sin los de los elementos `skip`."""
    return [p for k, e in enumerate(circuit.elements) if k not in skip and isinstance(e, Branch)
            for p in (e.start, e.end) if not isinstance(p, str) and p != snap(p)]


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
    away = [distance(point, e.start, e.end) for e in circuit.elements]
    if first is not None and away[first] <= reach:
        return first
    return min((k for k in range(len(away)) if away[k] <= reach), key=away.__getitem__, default=None)


# --- Cables ---

def _touches(point: Point, element: Branch) -> bool:
    return point in (element.start, element.end) or inside(point, element.start, element.end)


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
    total = 0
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
    """El camino más corto por la cuadrícula que no toca nada (Dijkstra), o None si no lo hay.

    Solo puede cruzar otro cable de frente. Cada giro cuenta como un rodeo de 1 cm. A las líneas de
    la cuadrícula se añaden las que pasan por los extremos sueltos.
    """
    ends = {point for e in others for point in (e.start, e.end)}
    lines = []
    for k in (0, 1):
        low, high = min(start[k], end[k]) - DETOUR, max(start[k], end[k]) + DETOUR
        grid = {n * GRID for n in range(math.ceil(low / GRID), math.floor(high / GRID) + 1)}
        lines.append(sorted(grid | {p[k] for p in (start, end, *ends) if low <= p[k] <= high}))
    after = [dict(zip(line, line[1:])) for line in lines]
    before = [dict(zip(line[1:], line)) for line in lines]
    waiting, seen = [(0.0, [start], (0.0, 0.0))], set()
    while waiting:
        cost, path, way = heapq.heappop(waiting)
        here = path[-1]
        if here == end:
            return path
        if (here, way) in seen:
            continue
        seen.add((here, way))
        under = [] if here == start else [e for e in others if _touches(here, e)]
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            along = (after if dx + dy > 0 else before)[0 if dx else 1].get(here[0 if dx else 1])
            turning = way not in ((dx, dy), (0, 0))
            if along is None or under and turning:
                continue
            there = (along, here[1]) if dx else (here[0], along)
            if there != end and (there in ends or any(
                    _touches(there, e) and (e.kind != "wire" or not _side(e.start, e.end, (e.start[0] + dx, e.start[1] + dy)))
                    for e in others)):
                continue
            heapq.heappush(waiting, (cost + math.dist(here, there) + turning, [*path, there], (dx, dy)))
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
            ends = [first.start, first.end, second.start, second.end]
            start, end = max(((p, q) for p in ends for q in ends), key=lambda pair: math.dist(*pair))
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
        return not any(inside(point, e.start, e.end) for e in elements if e and e not in (a, b)
                       for point in (a.start, a.end, b.start, b.end))
    return any(sum(_touches(point, e) for e in elements if e) == 2
               for point in {a.start, a.end} & {b.start, b.end})


def _cut(elements: list[Branch | None], new: Branch) -> list[Branch | None]:
    """Un elemento puesto encima de un cable lo corta: si no, el cable lo dejaría en corto."""
    result = []
    for wire in elements:
        if wire and wire.kind == "wire" and not isinstance(wire.start, str) and not isinstance(wire.end, str) \
                and _touches(new.start, wire) and _touches(new.end, wire):
            near, far = sorted((new.start, new.end), key=lambda p: math.dist(p, wire.start))
            pieces = _wires([wire.start, near]) + _wires([far, wire.end])
            if pieces:
                pieces[0] = pieces[0]._replace(current=wire.current)
            result += [pieces[0] if pieces else None]      # en su puesto; el otro trozo, al final
            elements = elements + pieces[1:]
        else:
            result.append(wire)
    return result + elements[len(result):]


def _finish(circuit: Circuit, elements: list[Branch | None], picked: set[int]) -> tuple[Circuit, set[int]]:
    return _without_gaps(circuit, *_tidy(elements, picked))


def _without_gaps(circuit: Circuit, elements: list, picked: set[int]) -> tuple[Circuit, set[int]]:
    """Quita los huecos (None) de los elementos que ya no están y junta los extremos casi iguales."""
    kept = circuit._replace(elements=[e for e in elements if e])
    seen: list[Point] = []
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
        used, letter = {e.name for e in elements}, NAMES[KINDS[kind].source]
        number = next(n for n in range(1, len(elements) + 2) if f"{letter}_{n}" not in used)
        new = Branch(kind, start, end, f"{letter}_{number}")
        check(Circuit([new]))             # demasiado corto, o sin longitud
        elements = [*_cut(elements, new), new]
    return _only(*_finish(circuit, elements, {len(elements) - 1}))


def delete(circuit: Circuit, *picked: int) -> Circuit:
    return circuit._replace(elements=[e for k, e in enumerate(circuit.elements) if k not in picked])


def replace(circuit: Circuit, index: int, new: Branch) -> Circuit:
    """Cambia los datos de un elemento sin moverlo."""
    return circuit._replace(elements=[new if k == index else e for k, e in enumerate(circuit.elements)])


def swap(circuit: Circuit, index: int) -> Circuit:
    """Invierte los extremos: una fuente cambia de polaridad, y una corriente, de sentido."""
    element = circuit.elements[index]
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


def rotate_group(circuit: Circuit, picked: set[int], pivot: Point) -> tuple[Circuit, set[int]]:
    """Gira varios elementos 90° en sentido antihorario alrededor de un punto."""
    return _change(circuit, picked, lambda point: (pivot[0] - (point[1] - pivot[1]), pivot[1] + (point[0] - pivot[0])))


def angle_of(element: Branch) -> float:
    """El ángulo de `start` a `end`, en grados, de 0 a 360 y en sentido antihorario."""
    (x1, y1), (x2, y2) = element.start, element.end
    return round(math.degrees(math.atan2(y2 - y1, x2 - x1)), 6) % 360


def turn_to(circuit: Circuit, index: int, pivot: Point, angle: float) -> tuple[Circuit, int]:
    """Gira un elemento alrededor de uno de sus extremos hasta un ángulo exacto, sin cambiar su longitud."""
    (x1, y1), (x2, y2) = circuit.elements[index].start, circuit.elements[index].end
    away = angle - math.degrees(math.atan2(y2 - y1, x2 - x1))

    def turned(point: Point) -> Point:
        x, y = turn((point[0] - pivot[0], point[1] - pivot[1]), away)
        return pivot[0] + x, pivot[1] + y

    return _only(*_change(circuit, {index}, turned))


def centre(circuit: Circuit, picked: set[int]) -> Point:
    """El centro de un grupo, ajustado a la cuadrícula.

    Para dar varios giros seguidos hay que usar siempre el mismo: si el grupo mide un número impar
    de pasos, su centro cae entre dos puntos, y después de girar el ajuste podría dar el otro.
    """
    points = [p for k in picked for p in (circuit.elements[k].start, circuit.elements[k].end)]
    return snap(tuple((min(p[k] for p in points) + max(p[k] for p in points)) / 2 for k in (0, 1)))


def in_box(circuit: Circuit, a: Point, b: Point) -> set[int]:
    """Los elementos que caben enteros en el recuadro de esquinas a y b."""
    low, high = ([pick(a[k], b[k]) for k in (0, 1)] for pick in (min, max))
    return {n for n, e in enumerate(circuit.elements)
            if all(low[k] <= point[k] <= high[k] for point in (e.start, e.end) for k in (0, 1))}


def duplicate(circuit: Circuit, picked: set[int], dx: float, dy: float) -> tuple[Circuit, set[int]]:
    """Copia unos elementos, desplazados, con nombres libres: R_1 → R_2.

    La copia conserva sus conexiones: si se copian Q1 y un cable a "Q1.C", el cable nuevo va a
    "Q2.C". Si Q1 no se copia, el cable acaba en un punto. Con lo demás solo conecta si lo toca.
    """
    originals = [circuit.elements[k] for k in sorted(picked)]
    used = {name for e in circuit.elements for name in _names(e)}
    names = {"": ""}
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
        else:
            copies.append(e._replace(start=shifted(e.start), end=shifted(e.end), name=names[e.name],
                                     voltage=names[e.voltage], current=names[e.current]))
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
    """Lleva un extremo ("start" o "end") a otro punto; lo que hubiera conectado ahí se queda."""
    new = circuit.elements[index]._replace(**{which: point})
    check(Circuit([new]))
    elements = list(circuit.elements)
    elements[index] = new
    if new.kind == "wire" and not straight:
        others = elements[:index] + elements[index + 1:]
        elements[index], *rest = _wires(_route(new.start, new.end, others), new.current)
        elements += rest
    return _only(*_finish(circuit, elements, {index}))


def _change(circuit: Circuit, picked: set[int], place: Callable[[Point], Point]) -> tuple[Circuit, set[int]]:
    """Lleva unos elementos a otro sitio, `place(punto)`, y detrás, todo lo que tenían conectado."""
    elements, contacts, moved = list(circuit.elements), {}, set()
    waiting = set(picked)
    while waiting:
        for k in waiting:
            old = circuit.elements[k]
            elements[k] = old._replace(start=_exact(place(old.start)), end=_exact(place(old.end)))
            contacts |= {old.start: elements[k].start, old.end: elements[k].end}
        moved |= waiting
        for k in waiting:                 # también lo que acababa a mitad de un cable
            old = circuit.elements[k]
            for point in (p for n, e in enumerate(circuit.elements) if n not in moved for p in (e.start, e.end)):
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


def _ends_at(point: Point, element: Branch) -> bool:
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
    return [p for e in elements if e for p in (e.start, e.end) if inside(p, wire.start, wire.end)]


def _far(wire: Branch, end: Point) -> Point:
    """El otro extremo de un cable."""
    return wire.end if wire.start == end else wire.start


def _between(wire: Branch, fixed: Point, to: Point) -> Branch:
    """El cable con un extremo fijo y el otro en `to`, sin cambiar su sentido."""
    return wire._replace(end=to) if wire.start == fixed else wire._replace(start=to)
