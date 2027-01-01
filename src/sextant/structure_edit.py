"""Editar una estructura: poner, mover, girar, reflejar, alargar, duplicar y borrar.

Son funciones puras: cada una recibe una Structure y devuelve otra, sin tocar la primera. La pantalla es
tui/structure_view.py.

Nada guarda a qué barra pertenece, así que al mover una barra hay que llevarse lo que tiene encima:

- Las barras que se juntan en un punto siguen juntas: si se mueve un nudo, se estiran todas.
- Lo que está en una barra conserva su posición en ella: lo que estaba a un tercio sigue a un tercio.
"""

import math
from collections.abc import Callable
from itertools import count

from sextant.drawing import GRID, Point, snap, turn
from sextant.i18n import tr
from sextant.structure_shapes import shapes
from sextant.structures import (
    ARCHES, DIMENSIONS, KINDS, LOADS, TOUCH, Mark, Span, Structure, _check_element, _check_members, _check_repeated, along, circle,
    describe, dimensions, direction, distance, ends_at, gap, path, same, touches,
)

NEAR = 0.4              # cm a los que una barra atrae al cursor
PULL = 0.15             # cuánto más cerca tiene que estar la cuadrícula para ganar a una barra
TEXTS = {"distributed load": "q", "force": "P", "weight": "G", "moment": "M"}     # lo que pone cada carga nueva
JOINTS = ("node", "hinge")                                # moverlos mueve el nudo entero
Joints = list[tuple[Point, Point]]                        # puntos que cambian de sitio: (antes, después)
Riders = dict[int, tuple[Span, Callable[[Point], Point]]]     # barras que cambian: (antes, a dónde va cada punto suyo)


def is_member(element: Span | Mark) -> bool:
    return KINDS[element.kind].role == "member"


def ends(element: Span | Mark) -> list[Point]:
    return [element.at] if isinstance(element, Mark) else [element.start, element.end]


def _tidy(point: Point) -> Point:
    """Sin los restos de los redondeos: (2.9999999, 0) → (3.0, 0.0)"""
    return round(point[0], 4) + 0.0, round(point[1], 4) + 0.0


def _with(structure: Structure, new: dict[int, Span | Mark]) -> Structure:
    return structure._replace(elements=[new.get(k, e) for k, e in enumerate(structure.elements)])


# --- Los puntos de una barra ---

def fraction(member: Span, point: Point) -> float:
    """En qué parte de una barra está un punto suyo: 0 en `start` y 1 en `end`."""
    if same(point, member.start) or same(point, member.end):
        return 0 if same(point, member.start) else 1
    if member.kind == "circular arch":
        centre, _, first, sweep = circle(member)
        return (direction(centre, point) - first) * (1 if sweep > 0 else -1) % 360 / abs(sweep)
    (x1, y1), (x2, y2) = member.start, member.end
    if member.kind == "parabolic arch" and abs(x2 - x1) > TOUCH:
        return (point[0] - x1) / (x2 - x1)
    size = distance(member.start, member.end) ** 2
    return ((point[0] - x1) * (x2 - x1) + (point[1] - y1) * (y2 - y1)) / size if size else 0


def point_on(member: Span, t: float) -> Point:
    """El punto que está en esa parte de una barra."""
    if t in (0, 1):
        return member.end if t else member.start
    if member.kind in ARCHES:
        size = 1000
        return _tidy(along(*(path(member, size)[min(int(t * size) + k, size)] for k in (0, 1)), t * size % 1))
    return _tidy(along(member.start, member.end, t))


def stops(member: Span) -> list[Point]:
    """Donde se para el cursor en una barra: extremos, centro, tercios y cada 0.5 cm."""
    size = distance(member.start, member.end)
    if member.kind == "circular arch":
        _, radius, _, sweep = circle(member)
        size = radius * math.radians(abs(sweep))
    parts = {0, 1, 1 / 2, 1 / 3, 2 / 3, *(k * GRID / size for k in range(1, math.ceil(size / GRID - 1e-9)))}
    return [point_on(member, t) for t in sorted(parts)]


def _moving(structure: Structure, chosen: set[int]) -> set[int]:
    """Las barras que se mueven o se estiran con unos elementos."""
    points = [p for k in chosen for p in ends(structure.elements[k])
              if is_member(structure.elements[k]) or structure.elements[k].kind in JOINTS]
    return {k for k, e in enumerate(structure.elements) if is_member(e) and any(same(p, q) for p in ends(e) for q in points)}


def _stops(structure: Structure, skip: set[int]) -> list[Point]:
    moving = _moving(structure, skip) if skip else set()
    return [p for k, e in enumerate(structure.elements) if is_member(e) and k not in moving for p in stops(e)]


# --- Dónde está cada cosa ---

def hook(structure: Structure, point: Point, skip: set[int] = frozenset(), pull: float = PULL) -> Point:
    """A dónde va el ratón: a un punto de una barra cercana o, si no hay, a la cuadrícula."""
    grid = snap(point)
    near = min((p for p in _stops(structure, skip) if math.dist(p, point) <= NEAR), key=lambda p: math.dist(p, point),
               default=grid)
    return near if math.dist(near, point) - pull <= math.dist(grid, point) else grid


def step(structure: Structure, point: Point, dx: int, dy: int, skip: set[int] = frozenset()) -> Point:
    """A dónde lleva una flecha: al punto siguiente de la cuadrícula o a uno de una barra que haya antes.

    Si el cursor está en una barra inclinada menos de 45° hacia ese lado, la sigue.
    """
    axis, way = (0, dx) if dx else (1, dy)
    ahead = lambda p: (p[axis] - point[axis]) * way
    moving = _moving(structure, skip) if skip else set()
    bars = [e for k, e in enumerate(structure.elements) if is_member(e) and k not in moving]
    along_it = [p for bar in bars if touches(point, bar) for p in stops(bar)
                if 0.01 < ahead(p) <= GRID + 0.01 and abs(p[1 - axis] - point[1 - axis]) < ahead(p) - 0.01]
    lines = point[axis] / GRID
    line = (math.floor(lines + 1e-6) + 1 if way > 0 else math.ceil(lines - 1e-6) - 1) * GRID
    crossed = [p for bar in bars for p in stops(bar)
               if 0.01 < ahead(p) <= (line - point[axis]) * way + 1e-6 and abs(p[1 - axis] - point[1 - axis]) < GRID / 2 - 0.01]
    if along_it or crossed:
        return min(along_it or crossed, key=ahead)
    side = snap(point)[1 - axis]
    return (side, line) if axis else (line, side)


def find(structure: Structure, point: Point, reach: float, first: int | None = None) -> int | None:
    """El elemento que se ve más cerca de un punto, a menos de `reach` cm. A la misma distancia, `first`."""
    away = []
    for element, shape in zip(structure.elements, shapes(structure)):
        near = [gap(point, a, b) for line in shape.lines for a, b in zip(line, line[1:])]
        near += [math.dist(point, shape.at)] if element.kind in JOINTS else []
        near += [math.dist(point, element.at) + 0.05] if isinstance(element, Mark) else []
        away.append(min(near, default=math.inf))
    best = min(away, default=math.inf)
    if best > reach:
        return None
    if first is not None and away[first] <= best + 0.06:
        return first
    # A la vez, antes lo que va encima de la barra que la barra.
    rank = lambda k: isinstance(structure.elements[k], Span) + 2 * (structure.elements[k].kind in ("node", "dimension"))
    return min((k for k in range(len(away)) if away[k] <= best + 0.06), key=rank)


def terminal_at(structure: Structure, point: Point, reach: float) -> Point | None:
    """El extremo de barra que hay en un punto: de ahí sale otra. Está más cerca que `reach`, para poder coger un apoyo."""
    near = [(math.dist(p, point), p) for e in structure.elements if is_member(e) for p in ends(e)]
    return min((pair for pair in near if pair[0] <= 0.6 * reach), default=(0, None))[1]


def joined(structure: Structure, picked: set[int]) -> list[Point]:
    """Los puntos de unos elementos que están en una barra de las demás."""
    others = [e for k, e in enumerate(structure.elements) if k not in picked and is_member(e)]
    return [p for k in picked for p in ends(structure.elements[k]) if any(touches(p, m) for m in others)]


def centre(structure: Structure, picked: set[int]) -> Point:
    """El centro de unos elementos, ajustado a la cuadrícula. Un símbolo solo gira sobre su punto."""
    if len(picked) == 1 and isinstance(structure.elements[min(picked)], Mark):
        return structure.elements[min(picked)].at
    points = [p for k in picked for p in ends(structure.elements[k])]
    return snap(tuple((min(p[k] for p in points) + max(p[k] for p in points)) / 2 for k in (0, 1)))


def in_box(structure: Structure, a: Point, b: Point) -> set[int]:
    """Los elementos que caben enteros en el recuadro de esquinas a y b."""
    low, high = ([pick(a[k], b[k]) for k in (0, 1)] for pick in (min, max))
    return {n for n, e in enumerate(structure.elements) if all(low[k] <= p[k] <= high[k] for p in ends(e) for k in (0, 1))}


def check_place(before: Structure, after: Structure) -> None:
    """Lanza un ValueError si un cambio deja algo que no puede ser: una barra encima de otra, dos apoyos juntos...

    Lo que solo está sin acabar, como un apoyo sin barra, no cuenta. Y si ya estaba mal, se deja arreglar.
    """
    def solid(structure: Structure) -> None:
        for element in structure.elements:
            _check_element(element)
        _check_members(structure)
        _check_repeated(structure)

    try:
        solid(before)
    except ValueError:
        return
    solid(after)


# --- Poner ---

def _free(name: str, structure: Structure) -> str:
    """'P' → 'P', o 'P_2' si ya hay una."""
    used = {e.text.partition("=")[0].strip() for e in structure.elements}
    return next(n for n in (name, *(f"{name}_{k}" for k in range(2, len(used) + 3))) if n not in used)


def next_letter(used: set[str]) -> str:
    """La primera letra de nudo que no está usada: A, B... Z, A1, B1..."""
    return next(letter + (str(n) if n else "") for n in count() for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                if letter + (str(n) if n else "") not in used)


def _letters(structure: Structure) -> set[str]:
    return {e.text for e in structure.elements if e.kind == "node"}


def usual_angle(structure: Structure, kind: str, at: Point) -> float:
    """El ángulo de un elemento recién puesto: una fuerza, hacia abajo, y un empotramiento, al otro lado de su barra."""
    if kind == "force":
        return -90
    bars = ends_at(at, structure) if kind == "fixed support" else []
    if not bars:
        return 0
    points = path(bars[0], 16)
    points = points if same(points[0], at) else points[::-1]
    return _angle(direction(points[0], points[1]) - 90)


def _angle(angle: float) -> float:
    """El mismo ángulo, entre -180 y 180: 270 → -90"""
    angle = round(angle % 360, 4)
    return angle - 360 if angle > 180 else angle


def put(structure: Structure, kind: str, at: Point, turned: float = 0) -> tuple[Structure, int]:
    """Pone un elemento de un punto, girado `turned` desde su ángulo de siempre. Devuelve también su posición."""
    text = next_letter(_letters(structure)) if kind == "node" else _free(TEXTS[kind], structure) if kind in TEXTS else ""
    angle = _angle(usual_angle(structure, kind, at) + turned) if turns(kind) else 0
    return structure._replace(elements=[*structure.elements, Mark(kind, at, angle, text)]), len(structure.elements)


def add(structure: Structure, kind: str, start: Point, end: Point) -> tuple[Structure, int]:
    """Pone un elemento de un punto a otro. Los arcos salen hacia arriba, y las cargas, encima de su barra."""
    size, left = distance(start, end), end[0] < start[0] - 1e-9
    new = Span(kind, start, end)
    if kind in ARCHES:
        rise = round(size / (2 if kind == "circular arch" else 4), 4)
        new = new._replace(rise=-rise if left else rise)
    elif kind == "distributed load":
        on_arch = any(e.kind in ARCHES and touches(start, e) and touches(end, e) for e in structure.elements)
        new = new._replace(text=_free("q", structure), direction="projected" if on_arch else "normal",
                           flipped=left and not on_arch)
    elif kind == "dimension" and not structure.scale:
        new = new._replace(text=_free("L", structure))
    return structure._replace(elements=[*structure.elements, new]), len(structure.elements)


def add_dimensions(structure: Structure) -> tuple[Structure, set[int]]:
    """Pone las cotas que faltan y dice cuáles son. Lanza un ValueError si la estructura no está bien."""
    found, size = dimensions(structure), len(structure.elements)
    return structure._replace(elements=[*structure.elements, *found]), set(range(size, size + len(found)))


# --- Lo que va con cada barra ---

def _reshaped(member: Span, start: Point, end: Point) -> Span:
    """La barra con otros extremos. Un arco conserva su forma: la flecha crece con la luz, y nunca llega a 0."""
    old, new = distance(member.start, member.end), distance(start, end)
    same_size = member.kind not in ARCHES or abs(old - new) < 1e-3
    rise = member.rise if same_size else round(member.rise * new / old, 4) or member.rise
    return member._replace(start=start, end=end, rise=rise)


def _rider(old: Span, new: Span) -> tuple[Span, Callable[[Point], Point]]:
    """A dónde va cada punto de una barra que cambia: a la misma parte de la nueva."""
    return old, lambda p: point_on(new, fraction(old, p))


def _follow(structure: Structure, new: dict[int, Span | Mark], joints: Joints, riders: Riders) -> Structure:
    """Aplica unos cambios y lleva detrás lo demás: las barras que llegan a esos puntos y lo que va en ellas.

    `new` son los elementos que ya han cambiado; `joints`, los nudos que se mueven, y `riders`, las barras.
    """
    joints, riders, done = list(joints), dict(riders), set(new)

    def where(point: Point) -> Point:
        for old, moved in joints:
            if same(point, old):
                return moved
        return next((go(point) for member, go in riders.values() if touches(point, member)), point)

    for _ in structure.elements:                          # cada vuelta arrastra las barras que tocan a otra que se ha movido
        before = dict(new)
        for k, e in enumerate(structure.elements):
            if k in done or not is_member(e):
                continue
            start, end = where(e.start), where(e.end)
            if (start, end) != (e.start, e.end):
                new[k] = _reshaped(e, start, end)
                riders[k] = _rider(e, new[k])
                joints += [pair for pair in ((e.start, start), (e.end, end)) if not any(same(pair[0], p) for p, _ in joints)]
        if new == before:
            break
    still = [e for k, e in enumerate(structure.elements) if is_member(e) and k not in new]

    def carried(point: Point) -> Point:
        """Lo que está en una barra que no se ha movido se queda, salvo que se haya movido el nudo."""
        fixed = not any(same(point, old) for old, _ in joints) and any(touches(point, m) for m in still)
        return point if fixed else where(point)

    for k, e in enumerate(structure.elements):
        if k not in new and not is_member(e):
            new[k] = e._replace(at=carried(e.at)) if isinstance(e, Mark) else e._replace(start=carried(e.start), end=carried(e.end))
    return _with(structure, new)


def _carry(structure: Structure, chosen: set[int], move: Callable[[Point], Point],
           change: Callable[[Span | Mark], Span | Mark] = lambda e: e) -> tuple[Structure, set[int]]:
    """Lleva unos elementos a otro sitio, enteros, con lo que tienen encima. `change` les cambia lo demás (el ángulo...)."""
    elements = structure.elements
    bars = [elements[k] for k in chosen if is_member(elements[k])]
    loads = {k for k, e in enumerate(elements) if e.kind == "distributed load"
             and any(touches(e.start, m) and touches(e.end, m) for m in bars)}
    new, joints = {}, []
    for k in chosen | loads:
        e = elements[k]
        placed = e._replace(at=move(e.at)) if isinstance(e, Mark) else e._replace(start=move(e.start), end=move(e.end))
        new[k] = change(placed)
        if is_member(e) or e.kind in JOINTS and ends_at(e.at, structure):
            joints += [(p, move(p)) for p in ends(e)]
    return _follow(structure, new, joints, {k: (elements[k], move) for k in chosen if is_member(elements[k])}), chosen


# --- Mover, girar y reflejar ---

def move_group(structure: Structure, chosen: set[int], dx: float, dy: float) -> tuple[Structure, set[int]]:
    """Mueve unos elementos. Con la letra o la rótula de un nudo se mueve el nudo, con todas sus barras."""
    return _carry(structure, chosen, lambda p: _tidy((p[0] + dx, p[1] + dy)))


def turns(kind: str) -> bool:
    """True si un símbolo tiene ángulo."""
    return KINDS[kind].role == "support" or kind in ("force", "angle")


def _about(pivot: Point, angle: float) -> Callable[[Point], Point]:
    def move(point: Point) -> Point:
        x, y = turn((point[0] - pivot[0], point[1] - pivot[1]), angle)
        return _tidy((pivot[0] + x, pivot[1] + y))
    return move


def rotate_group(structure: Structure, chosen: set[int], pivot: Point, way: int = 1) -> tuple[Structure, set[int]]:
    """Gira unos elementos 90° alrededor de un punto. ValueError si es un símbolo que no tiene giro."""
    def change(e: Span | Mark) -> Span | Mark:
        if isinstance(e, Mark):
            return e._replace(angle=_angle(e.angle + 90 * way)) if turns(e.kind) else e
        return e._replace(direction={"x": "y", "y": "x"}.get(e.direction, e.direction))

    _only_if(structure, chosen, turns, tr("{}: no tiene giro"))
    return _carry(structure, chosen, _about(pivot, 90 * way), change)


def mirror_group(structure: Structure, chosen: set[int], pivot: Point) -> tuple[Structure, set[int]]:
    """Refleja unos elementos de izquierda a derecha. Una barra se recorre después al revés, para que nada cambie de lado."""
    def change(e: Span | Mark) -> Span | Mark:
        if isinstance(e, Span):
            return e._replace(start=e.end, end=e.start, q1=e.q2, q2=e.q1)
        if e.kind == "moment":
            return e._replace(clockwise=not e.clockwise)
        if not turns(e.kind):
            return e
        return e._replace(angle=_angle({"force": 180 - e.angle, "angle": 180 - e.angle - e.sweep}.get(e.kind, -e.angle)))

    _only_if(structure, chosen, lambda kind: turns(kind) or kind == "moment", tr("{}: reflejado queda igual"))
    return _carry(structure, chosen, lambda p: _tidy((2 * pivot[0] - p[0], p[1])), change)


def _only_if(structure: Structure, chosen: set[int], able: Callable[[str], bool], why: str) -> None:
    """Lanza un ValueError si lo elegido es un solo símbolo al que eso no le hace nada."""
    element = structure.elements[min(chosen)]
    if len(chosen) == 1 and isinstance(element, Mark) and not able(element.kind):
        raise ValueError(why.format(describe(element)))


def angle_of(element: Span | Mark) -> float:
    """El ángulo que se ve: el de un símbolo, o hacia dónde va una barra."""
    return _angle(element.angle if isinstance(element, Mark) else direction(element.start, element.end))


def turn_to(structure: Structure, index: int, pivot: Point, angle: float) -> Structure:
    """Deja un elemento con ese ángulo; una barra gira alrededor de `pivot`."""
    element = structure.elements[index]
    if isinstance(element, Mark):
        return _with(structure, {index: element._replace(angle=_angle(angle))})
    return _carry(structure, {index}, _about(pivot, angle - direction(element.start, element.end)))[0]


# --- Alargar y cambiar ---

def stretch(structure: Structure, index: int, which: str, to: Point) -> Structure:
    """Lleva a otro punto un extremo, `start` o `end`. Si es de una barra, va el nudo entero."""
    element = structure.elements[index]
    return replace(structure, index, element._replace(**{which: to}))


def replace(structure: Structure, index: int, new: Span | Mark) -> Structure:
    """Cambia un elemento por otro del mismo tipo. Si cambia de sitio o de forma, lleva lo que va con él."""
    old = structure.elements[index]
    joints = [(p, q) for p, q in zip(ends(old), ends(new)) if p != q]
    if not is_member(old):
        joints = joints if old.kind in JOINTS and ends_at(ends(old)[0], structure) else []
        return _follow(structure, {index: new}, joints, {})
    if new.rise == old.rise:
        new = _reshaped(old, new.start, new.end)._replace(**{name: value for name, value in new._asdict().items()
                                                            if name not in ("start", "end", "rise")})
    return _follow(structure, {index: new}, joints, {index: _rider(old, new)})


def swap(structure: Structure, index: int) -> Structure:
    """Invierte un elemento: el sentido de una barra, de una fuerza o de un momento, o la subida de una carga."""
    e = structure.elements[index]
    if e.kind == "distributed load":
        return _with(structure, {index: e._replace(q1=e.q2, q2=e.q1)})
    if is_member(e):
        return _with(structure, {index: e._replace(start=e.end, end=e.start, rise=-e.rise if e.kind in ARCHES else e.rise)})
    if e.kind == "moment":
        return _with(structure, {index: e._replace(clockwise=not e.clockwise)})
    if e.kind == "force":
        return _with(structure, {index: e._replace(angle=_angle(e.angle + 180))})
    raise ValueError(tr("{}: no se puede invertir", describe(e)))


def flip(structure: Structure, index: int) -> Structure:
    """Pasa al otro lado una carga, una cota, una fuerza o la curva de un arco."""
    e = structure.elements[index]
    if e.kind in ("distributed load", "dimension"):
        return _with(structure, {index: e._replace(flipped=not e.flipped)})
    if e.kind == "force":
        return _with(structure, {index: e._replace(push=not e.push)})
    if e.kind in ARCHES:
        return replace(structure, index, e._replace(rise=-e.rise))
    raise ValueError(tr("{}: no tiene otro lado", describe(e)))


def next_direction(structure: Structure, index: int) -> Structure:
    """Cambia la dirección de una carga o de una cota por la siguiente que quepa."""
    e = structure.elements[index]
    options = {"distributed load": LOADS, "dimension": DIMENSIONS}.get(e.kind)
    if options is None:
        raise ValueError(tr("{}: no tiene dirección", describe(e)))
    place = options.index(e.direction)
    for name in options[place + 1:] + options[:place]:
        try:
            _check_element(e._replace(direction=name))
        except ValueError:                                # una cota horizontal no mide nada en vertical
            continue
        return _with(structure, {index: e._replace(direction=name)})
    return structure


# --- Duplicar y borrar ---

def duplicate(structure: Structure, chosen: set[int], dx: float, dy: float) -> tuple[Structure, set[int]]:
    """Copia unos elementos, desplazados. Los nudos copiados llevan la letra siguiente."""
    used, copies = _letters(structure), []
    for k in sorted(chosen):
        e = structure.elements[k]
        copy = e._replace(**{name: _tidy((getattr(e, name)[0] + dx, getattr(e, name)[1] + dy))
                             for name in (("at",) if isinstance(e, Mark) else ("start", "end"))})
        if e.kind == "node":
            copy = copy._replace(text=next_letter(used))
            used.add(copy.text)
        copies.append(copy)
    size = len(structure.elements)
    return structure._replace(elements=[*structure.elements, *copies]), set(range(size, size + len(copies)))


def delete(structure: Structure, *picked: int) -> Structure:
    """Borra unos elementos y, con las barras, lo que se queda sin ninguna debajo."""
    gone = [structure.elements[k] for k in picked if is_member(structure.elements[k])]
    left = [e for k, e in enumerate(structure.elements) if k not in picked]
    bars = [e for e in left if is_member(e)]
    lost = lambda p: any(touches(p, m) for m in gone) and not any(touches(p, m) for m in bars)
    return structure._replace(elements=[e for e in left if is_member(e) or not any(
        lost(p) for p in (*ends(e), *([along(e.start, e.end, 0.5)] if e.kind == "distributed load" else [])))])
