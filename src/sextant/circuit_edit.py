"""Editar un circuito: añadir, mover, girar, alargar y borrar.

Cada función recibe un Circuit y devuelve otro nuevo, junto con el puesto del elemento tocado:
deshacer es volver al circuito anterior. Mover y girar no desconectan nunca: los cables se
estiran y, si hace falta, aparece uno nuevo. Alargar sí suelta el extremo que se mueve.

De momento solo hay elementos de dos terminales (Branch) entre puntos de la cuadrícula.
"""

import heapq
import math
from collections.abc import Sequence

from sextant.circuits import KINDS, Branch, Circuit, Point, check, describe, distance, inside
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

    Solo puede cruzar otro cable de frente. Cada giro cuenta como un rodeo de 1 cm.
    """
    ends = {point for e in others for point in (e.start, e.end)}
    low, high = ([pick(start[k], end[k]) + side * DETOUR for k in (0, 1)] for pick, side in ((min, -1), (max, 1)))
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
        for dx, dy in ((GRID, 0), (0, GRID), (-GRID, 0), (0, -GRID)):
            there = here[0] + dx, here[1] + dy
            turning = way not in ((dx, dy), (0, 0))
            if under and turning or not all(low[k] <= there[k] <= high[k] for k in (0, 1)):
                continue
            if there != end and (there in ends or any(
                    _touches(there, e) and (e.kind != "wire" or not _side(e.start, e.end, (e.start[0] + dx, e.start[1] + dy)))
                    for e in others)):
                continue
            heapq.heappush(waiting, (cost + GRID + turning, [*path, there], (dx, dy)))
    return None


def _corners(path: Sequence[Point]) -> list[Point]:
    """El camino sin los puntos repetidos ni los que quedan en mitad de un tramo recto."""
    points = [p for k, p in enumerate(path) if k == 0 or p != path[k - 1]]
    return [p for k, p in enumerate(points)
            if k in (0, len(points) - 1) or points[k - 1] == points[k + 1]
            or not inside(p, points[k - 1], points[k + 1])]


def _tidy(elements: list[Branch | None], index: int) -> tuple[list[Branch | None], int]:
    """Junta en uno los cables que se pisan, y los que siguen en línea sin nada más en su unión."""
    for a, first in enumerate(elements):
        for b, second in enumerate(elements):
            if a >= b or not first or not second or first.kind != "wire" or second.kind != "wire" \
                    or first.current and second.current or not _in_line(first, second, elements):
                continue
            keep = second if second.current else first      # el que da el sentido
            ends = [first.start, first.end, second.start, second.end]
            start, end = max(((p, q) for p in ends for q in ends), key=lambda pair: math.dist(*pair))
            if (end[0] - start[0]) * (keep.end[0] - keep.start[0]) \
                    + (end[1] - start[1]) * (keep.end[1] - keep.start[1]) < 0:
                start, end = end, start
            merged = list(elements)
            merged[a], merged[b] = Branch("wire", start, end, current=keep.current), None
            return _tidy(merged, a if index == b else index)
    return elements, index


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
        if wire and wire.kind == "wire" and _touches(new.start, wire) and _touches(new.end, wire):
            near, far = sorted((new.start, new.end), key=lambda p: math.dist(p, wire.start))
            pieces = _wires([wire.start, near]) + _wires([far, wire.end])
            if pieces:
                pieces[0] = pieces[0]._replace(current=wire.current)
            result += [pieces[0] if pieces else None]      # en su puesto; el otro trozo, al final
            elements = elements + pieces[1:]
        else:
            result.append(wire)
    return result + elements[len(result):]


def _finish(circuit: Circuit, elements: list[Branch | None], index: int) -> tuple[Circuit, int]:
    elements, index = _tidy(elements, index)
    kept = [e for e in elements if e]
    return circuit._replace(elements=kept), index - elements[:index].count(None)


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
    return _finish(circuit, elements, len(elements) - 1)


def delete(circuit: Circuit, index: int) -> Circuit:
    return circuit._replace(elements=[e for k, e in enumerate(circuit.elements) if k != index])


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
    e = circuit.elements[index]
    return _change(circuit, index, e._replace(start=(e.start[0] + dx, e.start[1] + dy),
                                              end=(e.end[0] + dx, e.end[1] + dy)))


def rotate(circuit: Circuit, index: int, pivot: Point) -> tuple[Circuit, int]:
    """Gira un elemento 90° en sentido antihorario alrededor de uno de sus extremos."""
    def turned(point: Point) -> Point:
        return pivot[0] - (point[1] - pivot[1]), pivot[1] + (point[0] - pivot[0])

    e = circuit.elements[index]
    return _change(circuit, index, e._replace(start=turned(e.start), end=turned(e.end)))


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
    return _finish(circuit, elements, index)


def _change(circuit: Circuit, index: int, new: Branch) -> tuple[Circuit, int]:
    """Pone un elemento en otro sitio y lleva detrás todo lo que tenía conectado."""
    old, elements = circuit.elements[index], list(circuit.elements)
    elements[index] = new
    contacts = {old.start: new.start, old.end: new.end}
    if old.kind == "wire":                # también lo que acababa a mitad del cable
        length = math.dist(old.start, old.end)
        for other in circuit.elements:
            for point in (other.start, other.end):
                if inside(point, old.start, old.end) and not _touches(point, new):
                    part = math.dist(old.start, point) / length
                    contacts[point] = tuple(round(a + part * (b - a), 9) for a, b in zip(new.start, new.end))
    for k, other in enumerate(elements):  # un cable entre dos puntos que se mueven va con ellos
        if k != index and other.kind == "wire" and other.start in contacts and other.end in contacts:
            elements[k] = other._replace(start=contacts[other.start], end=contacts[other.end])
    moved = {index} | {k for k, e in enumerate(elements) if e is not circuit.elements[k]}
    # Solo lo que ya estaba: los cables que van saliendo no cuentan.
    attached = {at: [k for k, e in enumerate(circuit.elements) if k != index and _touches(at, e)]
                for at in contacts}
    if new.kind != "wire" and not any(attached.values()):
        elements = _cut(elements, new)    # suelto, y puesto sobre un cable
    for at, to in contacts.items():
        if at != to:
            _pull(elements, [k for k in attached[at] if k not in moved], at, to)
    return _finish(circuit, elements, index)


def _pull(elements: list[Branch | None], attached: list[int], at: Point, to: Point) -> None:
    """Lo que estaba conectado en `at` tiene que llegar a `to`. Cambia la lista."""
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
    if len(meeting) == 1 and slid != far:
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
