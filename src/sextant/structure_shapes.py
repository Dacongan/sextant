"""Lo que se ve de una estructura en la terminal: los trazos y el texto de cada elemento, en cm.

Aquí cada cosa va en su sitio de siempre, aunque pise algo, porque se calcula con cada movimiento del ratón.
En el papel nada se pisa: de eso se encarga structure_layout.py, que tarda más.
"""

import math
import re
from typing import NamedTuple

from sextant.drawing import Point
from sextant.structure_layout import AWAY, FORCE, LONGEST, SIDE, _below, _depth
from sextant.structures import (
    ARCHES, KINDS, Mark, Span, Structure, along, dimension_text, direction, distance, members, path, polar, same, touches,
)

THICK = 0.06            # lo que se separan las líneas de una barra, que son tres
ARROW = 0.17            # las puntas de flecha
GAP = 0.5               # entre dos flechas de una carga repartida
ROW = 0.55              # entre dos filas de cotas
TURN = (30, 330)        # un momento: de dónde a dónde va su arco, en grados
LETTER_WAYS = (-45, -135, 45, 135, -90, 90, 0, 180)     # dónde va la letra de un nudo, por orden
# Los apoyos sin girar, con su punto en (0, 0) y el suelo debajo.
GROUND = [[(x, 0), (x - 0.12, -0.12)] for x in (-0.3, -0.1, 0.1, 0.3)]
SUPPORTS = {
    "pinned support": [[(0, 0), (-0.3, -0.45), (0.3, -0.45), (0, 0)], [(-0.45, -0.45), (0.45, -0.45)],
                       *([(x, y - 0.45) for x, y in line] for line in GROUND)],
    "roller support": [[(0, 0), (-0.3, -0.42), (0.3, -0.42), (0, 0)], [(-0.45, -0.6), (0.45, -0.6)]],
    "fixed support": [[(-0.42, 0), (0.42, 0)], *GROUND],
}


class Shape(NamedTuple):
    lines: list[list[Point]]
    text: str = ""
    at: Point = (0, 0)            # dónde va el texto
    align: float = 0.5            # 0 empieza en `at`, 0.5 se centra y 1 acaba ahí


def shown(text: str) -> str:
    """Un texto como se lee: 'q = 10 [kN/m] "viento"' → 'q = 10 kN/m viento'"""
    return re.sub(r"\[([^\[\]]*)\]", r"\1", text).replace('"', "").strip()


def arrow(tail: Point, tip: Point) -> list[list[Point]]:
    """Una flecha de `tail` a `tip`."""
    return [[tail, tip], _head(tip, direction(tip, tail))]


def _head(tip: Point, back: float) -> list[Point]:
    return [polar(tip, back + 30, ARROW), tip, polar(tip, back - 30, ARROW)]


def _beside(way: float) -> float:
    """Cómo se alinea un texto que va al lado de algo, hacia `way`."""
    side = math.cos(math.radians(way))
    return 0.5 if abs(side) < 0.5 else 0 if side > 0 else 1


def shapes(structure: Structure) -> list[Shape]:
    """El trazo y el texto de cada elemento, en el orden de la estructura."""
    found = [_shape(e, structure) for e in structure.elements]
    for index, shape in _dimensions(structure, found).items():
        found[index] = shape
    return found


def _shape(element: Span | Mark, structure: Structure) -> Shape:
    if element.kind == "distributed load":
        return _load(element, structure)
    if element.kind == "guide":
        size = max(2, round(distance(element.start, element.end) / 0.3))
        return Shape([[along(element.start, element.end, (k + a) / size) for a in (0, 0.5)] for k in range(size)])
    if isinstance(element, Span):
        return _bar(element) if KINDS[element.kind].role == "member" else Shape([])
    if element.kind in SUPPORTS:
        turned = [[polar(polar(element.at, element.angle, x), element.angle + 90, y) for x, y in line]
                  for line in SUPPORTS[element.kind]]
        return Shape(turned)
    if element.kind in ("force", "weight"):
        return _force(element, structure)
    if element.kind == "moment":
        points = [polar(element.at, TURN[0] + (TURN[1] - TURN[0]) * k / 16, 0.45) for k in range(17)]
        points = points[::-1] if element.clockwise else points
        return Shape([points, _head(points[-1], direction(points[-1], points[-3]))], shown(element.text),
                     polar(element.at, 90, 0.75))
    if element.kind == "angle":
        points = [polar(element.at, element.angle + element.sweep * k / 12, 0.6) for k in range(13)]
        sides = [[element.at, polar(element.at, way, 0.9)] for way in (element.angle, element.angle + element.sweep)]
        middle = element.angle + element.sweep / 2
        return Shape([points, *sides], shown(element.text) or f"{abs(element.sweep):g}°", polar(element.at, middle, 0.85),
                     _beside(middle))
    if element.kind == "node":
        way = _letter_way(element, structure)
        return Shape([], element.text, polar(element.at, way, 0.35), _beside(way))
    return Shape([], "○", element.at)                     # una rótula


def _bar(member: Span) -> Shape:
    """Una barra, con tres líneas juntas para que se vea gruesa; un tirante, con una."""
    points = path(member, 32)
    if member.kind == "tie":
        return Shape([points])
    lines = [points]
    for side in (THICK, -THICK):
        ways = [direction(points[max(k - 1, 0)], points[min(k + 1, len(points) - 1)]) for k in range(len(points))]
        lines.append([polar(p, way + 90, side) for p, way in zip(points, ways)])
    return Shape(lines)


def _normal(load: Span) -> float:
    """Hacia qué lado de la barra está una carga repartida."""
    side = -90 if load.flipped else 90
    return direction(load.start, load.end) + side if load.direction == "normal" else side


def _load(load: Span, structure: Structure) -> Shape:
    a, b, normal = load.start, load.end, _normal(load)
    if load.direction == "projected":                     # recta, por encima (o por debajo) de todo su tramo
        low, high = sorted((a[0], b[0]))
        levels = [y for m in members(structure) for x, y in path(m) if low - 0.01 <= x <= high + 0.01] + [a[1], b[1]]
        level = (min if load.flipped else max)(levels)
        a, b = (a[0], level), (b[0], level)
    count = max(2, round(distance(a, b) / GAP))
    lines = []
    for k in range(count + 1):
        t = k / count
        size = load.height * (load.q1 + (load.q2 - load.q1) * t)
        if size > 0.2:                                    # las más cortas no caben
            tip = polar(along(a, b, t), normal, AWAY)
            lines += arrow(polar(tip, normal, size), tip)
    tops = [polar(p, normal, AWAY + load.height * q) for p, q in ((a, load.q1), (b, load.q2))]
    largest = 0.5 if load.q1 == load.q2 else 0 if load.q1 > load.q2 else 1
    return Shape([tops, *lines], shown(load.text), polar(along(*tops, largest), normal, 0.25), _beside(normal))


def _force(force: Mark, structure: Structure) -> Shape:
    """Una flecha que llega al punto o que sale de él. Si va a lo largo de su barra, a un lado."""
    angle, push = (-90, True) if force.kind == "weight" else (force.angle, force.push)
    way = angle if push else angle + 180
    foot, long = force.at, FORCE
    middle = polar(force.at, way, AWAY + FORCE / 2)
    if any(touches(middle, m) for m in members(structure)):
        foot = polar(force.at, angle + 90, SIDE)
    for load in structure.elements:                       # si cruza una carga repartida, sobresale
        if load.kind == "distributed load" and touches(force.at, Span("bar", load.start, load.end)):
            if math.cos(math.radians(way - _normal(load))) > 0.5:
                long = max(long, load.height * max(load.q1, load.q2) + 0.5)
    near, far = polar(foot, way, AWAY), polar(foot, way, AWAY + long)
    return Shape(arrow(near, far) if push else arrow(far, near), shown(force.text), polar(far, way, 0.25), _beside(way))


def _letter_way(node: Mark, structure: Structure) -> float:
    """Hacia dónde va la letra de un nudo: por donde haya menos cosas."""
    busy = []
    for e in structure.elements:
        if isinstance(e, Mark):
            if same(e.at, node.at):
                role = KINDS[e.kind].role
                busy += [e.angle - 90] if role == "support" else [e.angle + (0 if e.push else 180)] if e.kind == "force" else []
        elif KINDS[e.kind].role == "member" and touches(node.at, e):
            points = path(e, 8) if e.kind in ARCHES else [e.start, e.end]
            busy += [direction(node.at, p) for p in (points[0], points[-1]) if not same(p, node.at)]
        elif e.kind == "distributed load" and touches(node.at, Span("bar", e.start, e.end)):
            busy.append(_normal(e))
    near = lambda way: round(max((math.cos(math.radians(way - other)) for other in busy), default=0), 2)
    return min(LETTER_WAYS, key=near)


def _dimensions(structure: Structure, found: list[Shape]) -> dict[int, Shape]:
    """Las cotas, en filas: cada una, por fuera de lo que encuentra y de las cotas más cortas de su lado."""
    things = [[p for line in shape.lines for p in line] for shape in found if shape.lines]
    drawn, placed = {}, []                                # placed: (way, low, high, depth)
    dimensions = [(k, e) for k, e in enumerate(structure.elements) if e.kind == "dimension"]
    for index, d in sorted(dimensions, key=lambda pair: distance(pair[1].start, pair[1].end)):
        way = _below(d)
        low, high = sorted((_depth(d.start, way + 90), _depth(d.end, way + 90)))
        level = max(_depth(d.start, way), _depth(d.end, way)) + max(d.offset, 0.4)
        blocks = []
        for points in things:
            inside = [_depth(p, way) for p in points if low + 0.05 < _depth(p, way + 90) < high - 0.05]
            blocks += [(min(inside), max(inside) + 0.3)] if inside else []
        blocks += [(depth - ROW + 0.05, depth + ROW) for other, a, b, depth in placed
                   if abs((other - way + 180) % 360 - 180) < 1 and a < high - 0.05 and b > low + 0.05]
        for top, bottom in sorted(blocks):
            if top - 0.3 < level < bottom:
                level = bottom
        placed.append((way, low, high, level))
        a, b = (polar(p, way, level - _depth(p, way)) for p in (d.start, d.end))
        # De cada punto a su cota, una línea fina; si sale muy larga, solo su final.
        lines = [[polar(p, way, 0.14 if distance(p, q) < LONGEST else distance(p, q) - 0.5), polar(q, way, 0.1)]
                 for p, q in ((d.start, a), (d.end, b)) if distance(p, q) > 0.2]
        lines += [[a, b], _head(a, direction(a, b)), _head(b, direction(b, a))] if distance(a, b) > 0.02 else []
        try:
            text = shown(dimension_text(d, structure.scale))
        except ValueError:                                # la escala está mal escrita: ya lo dice la revisión
            text = ""
        drawn[index] = Shape(lines, text, along(a, b, 0.5) if _beside(way) == 0.5 else polar(along(a, b, 0.5), way, 0.2),
                             _beside(way))
    return drawn
