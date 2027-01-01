"""Dónde va cada cosa en el dibujo de una estructura, para que nada se pise.

layout(structure) da los sitios, en centímetros, y de ahí salen los dos códigos LaTeX. Se hace por orden:
primero lo que no se puede mover (barras, apoyos y rótulas) y después cada cosa en el primer hueco libre:
cargas, fuerzas, momentos, textos, letras y cotas. Lo que no cabe donde se suele poner se aparta.

Lo ocupado son polígonos convexos: `solid`, lo que nadie puede pisar, y `lines`, las líneas finas, que solo
apartan a los textos. El tamaño de un texto se calcula a partir de sus letras, un poco por lo alto.
"""

import math
import re
from types import SimpleNamespace

from sextant.drawing import Point
from sextant.format import unit_label
from sextant.i18n import language, tr
from sextant.latex import latex_text, name_latex
from sextant.modules.units import parse_unit
from sextant.structures import (
    ARCHES, KINDS, Mark, Span, Structure, along, circle, crown, describe, dimension_text, direction, distance, members,
    path, polar, read_text, same, touches,
)

# Medidas en el papel, en cm.
HALF_BAR = 0.109        # medio grueso de una barra (6.2 pt)
AWAY = 0.14             # de la barra a la punta de una flecha
FORCE = 0.95            # una fuerza
ARROWS = 0.3            # entre dos flechas de una carga repartida
SIDE = 0.28             # lo que se aparta una fuerza que va a lo largo de su barra
ROW = 0.5               # entre dos filas de cotas
EDGE = 0.14             # de un punto a la línea fina de su cota
LONGEST = 3.0           # de un punto a su cota: si la línea fina sale más larga, se dibuja solo su final
ROOM = 0.05             # de un texto a lo que tiene al lado
AXES = 0.5              # los ejes de una barra
PAGE = 16.0             # el ancho de un folio con márgenes: si con la leyenda no cabe, va debajo
LEGEND = (8.9, 5.0)     # lo que ocupa, como mucho, la leyenda

Polygon = list[Point]


# --- Polígonos ---

def strip(a: Point, b: Point, half: float) -> Polygon:
    """Una línea gruesa, de a → b, con ese medio grueso."""
    angle = direction(a, b) + 90
    return [polar(a, angle, half), polar(b, angle, half), polar(b, angle, -half), polar(a, angle, -half)]


def box(centre: Point, wide: float, high: float) -> Polygon:
    x, y = centre
    return [(x - wide / 2, y - high / 2), (x + wide / 2, y - high / 2), (x + wide / 2, y + high / 2), (x - wide / 2, y + high / 2)]


def overlap(one: Polygon, other: Polygon) -> bool:
    """True si dos polígonos convexos se pisan. Si solo se tocan, no: hay una recta que los separa."""
    for polygon in (one, other):
        for (ax, ay), (bx, by) in zip(polygon, polygon[1:] + polygon[:1]):
            nx, ny = by - ay, ax - bx
            first, second = ([nx * x + ny * y for x, y in points] for points in (one, other))
            if (nx or ny) and (max(first) <= min(second) + 1e-9 or max(second) <= min(first) + 1e-9):
                return False
    return True


def is_free(polygon: Polygon, *occupied: list[Polygon]) -> bool:
    left, right = min(x for x, _ in polygon), max(x for x, _ in polygon)
    low, high = min(y for _, y in polygon), max(y for _, y in polygon)
    near = lambda other: (max(x for x, _ in other) > left and min(x for x, _ in other) < right
                          and max(y for _, y in other) > low and min(y for _, y in other) < high)
    return not any(near(other) and overlap(polygon, other) for group in occupied for other in group)


def steps(first: float, last: float, step: float) -> list[float]:
    return [first + step * k for k in range(int((last - first) / step + 1.001))]


# --- Los textos ---

EM = 0.0351             # cm de un punto de letra
WIDTHS = {"b": 0.56, "d": 0.56, "f": 0.6, "h": 0.58, "i": 0.35, "j": 0.47, "k": 0.56, "l": 0.32, "m": 0.88, "n": 0.61, "p": 0.56,
          "r": 0.48, "s": 0.47, "t": 0.39, "u": 0.58, "w": 0.75, "x": 0.57, "B": 0.81, "D": 0.86, "E": 0.8, "H": 0.91, "I": 0.52,
          "J": 0.65, "K": 0.92, "M": 1.08, "N": 0.91, "W": 1.09, "X": 0.91, "Y": 0.81, "=": 1.34, "+": 1.23, "-": 1.23,
          "(": 0.39, ")": 0.39, ",": 0.28, ".": 0.28, "'": 0.3, " ": 0.0}      # en emes, medidas con LaTeX
UNIT_SIGNS = {"²": "^{2}", "³": "^{3}", "⁴": "^{4}", "·": "{\\cdot}", "°": "^{\\circ}", "µ": "\\mu ", "μ": "\\mu ", "Ω": "\\Omega "}


def _ems(tex: str) -> float:
    """Lo que ocupa a lo ancho una fórmula, en emes. Los índices son más pequeños."""
    total, sizes, script = 0.0, [1.0], False
    for piece in re.findall(r"\\[a-zA-Z]+|\\.|.", tex):
        if piece in "_^":
            script = True
            continue
        if piece == "{":
            sizes.append(sizes[-1] * (0.72 if script else 1))
        elif piece == "}":
            sizes.pop()
        elif piece == "\\,":
            total += 0.17
        elif piece in ("\\cdot", "\\circ"):
            total += 0.5 * sizes[-1]
        elif not re.match(r"\\(math|text|dot|ddot|bar|hat)", piece):
            total += (0.72 if piece[0] == "\\" else WIDTHS.get(piece, 0.8 if piece.isupper() else 0.53)) * sizes[-1]
        script = False
    return total


def formula(text: str) -> str:
    """El LaTeX de un texto: 'q = 10 [kN/m]' → '$q = 10\\,\\mathrm{kN/m}$'. Solo necesita TikZ."""
    found, words = read_text(text)
    tex, before = "", ""
    for what, written in found:
        if what == "number":
            piece = written.replace(".", "{,}" if language() == "es" else ".")
        elif what == "name":
            piece = name_latex(written.rstrip("'")).replace("\\text{", "\\textnormal{") + "'" * written.count("'")
        elif what == "unit":
            label = unit_label(parse_unit(written))
            label = "".join(UNIT_SIGNS.get(c, c) for c in ("°" if label == "deg" else label))
            piece = ("" if label.startswith("^") else "\\,") + f"\\mathrm{{{label}}}"
        else:
            piece = {"=": " = ", "*": "\\,", "·": "\\cdot ", "−": "-"}.get(written, written)
        if before == "^" and what != "sign":
            piece = f"{{{piece}}}"
        elif before in ("name", "number", "unit") and what in ("name", "number"):
            piece = piece if before == "number" and what == "name" else "\\," + piece
        tex += piece
        before = written if what == "sign" else what
    return " ".join(part for part in (f"${tex.strip()}$" if tex else "", latex_text(words)) if part)


def measure(tex: str, size: float = 9, margin: float = 1.5) -> tuple[float, float]:
    """(ancho, alto) en cm de un texto ya en LaTeX, con el blanco que lleva alrededor (en puntos)."""
    math_part = tex[1:tex.index("$", 1)] if tex.startswith("$") else ""
    words = tex[len(math_part) + 2:] if math_part else tex
    return (EM * (size * (1.03 * _ems(math_part) + 0.53 * len(words)) + 2 * margin), EM * (size * 1.02 + 2 * margin))


def _clear(angle: float, wide: float, high: float) -> float:
    """Lo que tiene que separarse de un punto el centro de una caja, en esa dirección, para no taparlo."""
    cos, sin = abs(math.cos(math.radians(angle))), abs(math.sin(math.radians(angle)))
    return min(wide / 2 / cos if cos > 1e-6 else math.inf, high / 2 / sin if sin > 1e-6 else math.inf)


def find_place(spots: list[tuple[Point, float, float]], wide: float, high: float, *occupied: list[Polygon],
               start: float = 0.0) -> Point:
    """El centro del mejor hueco para una caja.

    spots: (punto del que sale, dirección, desventaja). Gana el que menos se aparta, contando la desventaja.
    """
    best = (math.inf, spots[0][0])
    for origin, angle, penalty in spots:
        for extra in steps(start, 4, 0.04):
            if extra + penalty >= best[0]:
                break
            centre = polar(origin, angle, extra + _clear(angle, wide, high))
            if is_free(box(centre, wide + 2 * ROOM, high + 2 * ROOM), *occupied):
                best = (extra + penalty, centre)
                break
    return best[1]


# --- Todo el dibujo ---

def layout(structure: Structure) -> SimpleNamespace:
    """Los sitios de todo lo que se dibuja. La estructura ya tiene que estar revisada con check()."""
    of = lambda *kinds: [e for e in structure.elements if e.kind in kinds]
    board = SimpleNamespace(solid=[], lines=[], loads=[], texts=[], bars=[])
    found = SimpleNamespace(structure=structure, board=board, members=members(structure),
                            supports=[e for e in structure.elements if KINDS[e.kind].role == "support"],
                            hinges=of("hinge"), guides=of("guide"), nodes=of("node"),
                            loads=[], forces=[], moments=[], angles=[], letters=[], dimensions=[], axes=[], legend=None)
    for member in found.members:
        points = path(member, 32)
        if member.kind != "tie":                 # cada punta sobresale medio grueso
            points = [polar(points[0], direction(points[1], points[0]), HALF_BAR), *points[1:-1],
                      polar(points[-1], direction(points[-2], points[-1]), HALF_BAR)]
        board.bars += [strip(a, b, 0.03 if member.kind == "tie" else HALF_BAR - 0.005) for a, b in zip(points, points[1:])]
    board.solid += board.bars
    for s in found.supports:
        wide, low = (0.45, 0.28) if s.kind == "fixed support" else (0.43, 0.6)
        board.solid.append([polar(polar(s.at, s.angle, x), s.angle + 90, y)
                            for x, y in ((-wide, -0.12), (wide, -0.12), (wide, -low), (-wide, -low))])
    board.solid += [box(h.at, 0.26, 0.26) for h in found.hinges]
    board.lines += [strip(g.start, g.end, 0.01) for g in found.guides]

    found.loads = [_place_load(e, found) for e in of("distributed load")]
    board.lines += _future_lines(of("dimension"), board)
    found.forces = [_place_force(e, found) for e in of("force", "weight")]
    found.moments = [_place_moment(e, board) for e in of("moment")]
    found.angles = [_place_angle(e, found) for e in of("angle")]
    found.letters = [_place_letter(e, found) for e in found.nodes]
    for force in found.forces:
        _write_force(force, board)
    for moment in found.moments:
        spots = [(moment.at, moment.middle + turn, abs(turn) / 400) for turn in range(-180, 180, 15)]
        _write(moment, moment.element.text, spots, board, start=moment.radius + 0.08)
    for load in found.loads:
        _write_load(load, board)
    for angle in found.angles:
        spots = [(angle.at, angle.first + angle.sweep * t, abs(t - 0.5) / 4) for t in (0.5, 0.35, 0.65)]
        _write(angle, angle.text, spots, board, start=angle.radius + 0.03, size=8)
    if structure.legend:
        found.axes = [_place_axes(member, board) for member in found.members if member.kind != "tie"]
    found.dimensions = _place_dimensions(of("dimension"), structure.scale, board)
    if structure.legend:
        found.legend = _place_legend(board)
    return found


def _write(item: SimpleNamespace, text: str, spots: list, board: SimpleNamespace, start: float = 0.0, size: float = 9) -> None:
    """Busca sitio para el texto de algo: le pone `tex` y `text_at`, el centro."""
    item.tex, item.text_at = formula(text) if text else "", None
    if item.tex:
        wide, high = measure(item.tex, size)
        item.text_at = find_place(spots, wide, high, board.solid, board.lines, start=start)
        _occupy(item.text_at, wide, high, item.element, board)


def _occupy(centre: Point, wide: float, high: float, element: Span | Mark, board: SimpleNamespace) -> None:
    board.solid.append(box(centre, wide, high))
    board.texts.append(SimpleNamespace(box=box(centre, wide, high), who=describe(element)))


# --- Cargas repartidas ---

def _place_load(load: Span, found: SimpleNamespace) -> SimpleNamespace:
    """La banda de una carga. Si no cabe en su lado se aparta y, si tampoco, va en el otro, tirando de la barra."""
    board, angle = found.board, direction(load.start, load.end)
    side = -1 if load.flipped else 1
    if load.direction == "normal":
        normal, near = angle + 90 * side, AWAY
    elif load.direction == "vertical":
        normal, near = 90 * side, AWAY / max(0.2, abs(math.cos(math.radians(angle))))
    else:
        normal, near = 90 * side, 2 * AWAY
    a, b = load.start, load.end
    if load.direction == "projected":           # recta y por encima (o por debajo) de todo lo que tiene en su tramo
        low, high = sorted((a[0], b[0]))
        heights = [y for m in found.members for x, y in path(m) if low - 0.01 <= x <= high + 0.01]
        level = max([*heights, a[1], b[1]]) if side > 0 else min([*heights, a[1], b[1]])
        a, b = (a[0], level), (b[0], level)

    def band(away: float, turned: float) -> Polygon:
        return [polar(a, turned, away), polar(a, turned, away + load.height * load.q1),
                polar(b, turned, away + load.height * load.q2), polar(b, turned, away)]

    def fits(away: float, turned: float) -> bool:
        cut = min(0.15, distance(a, b) / 4) / distance(a, b)       # en una esquina, la punta toca la otra barra: no cuenta
        (p, q, r, s) = band(away + 0.02, turned)
        return is_free([along(p, s, cut), along(q, r, cut), along(q, r, 1 - cut), along(p, s, 1 - cut)], board.solid, board.loads)

    away = next((d for d in steps(near, near + 1.8, 0.05) if fits(d, normal)), None)
    pull = away is None and load.direction != "projected" and fits(near, normal + 180)
    normal = normal + 180 if pull else normal
    away = near if away is None else away
    polygon = band(away, normal)
    count = _arrow_count(load, found)
    high = [load.height * (load.q1 + (load.q2 - load.q1) * k / count) for k in range(count + 1)]
    arrows = [k for k in range(count + 1) if high[k] > 0.2]          # las más cortas no caben
    board.solid.append(polygon)
    board.loads.append(polygon)
    ends = []
    if load.direction == "projected":            # de la carga a la barra, una línea de guía en cada punta
        ends = [(p, q) for p, q in ((load.start, polygon[0]), (load.end, polygon[3])) if distance(p, q) > 0.4]
        board.lines += [strip(p, q, 0.01) for p, q in ends]
    return SimpleNamespace(element=load, a=a, b=b, polygon=polygon, normal=normal, away=away, count=count, arrows=arrows, pull=pull, ends=ends)


def _arrow_count(load: Span, found: SimpleNamespace) -> int:
    """Cuántos huecos hay entre las flechas de una carga: el que mejor las aparta de las fuerzas que la cruzan."""
    size = distance(load.start, load.end)
    usual = max(2, round(size / ARROWS))
    crossing = [distance(load.start, e.at) / size for e in found.structure.elements if e.kind in ("force", "moment")
                and distance(load.start, e.at) + distance(e.at, load.end) < size + 0.05]
    crossing = [t for t in crossing if 0.02 < t < 0.98]
    nearest = lambda count: min([0.15, *(abs(t - k / count) * size for t in crossing for k in range(count + 1))])
    return max((n for n in range(max(2, usual - 2), usual + 3)), key=lambda n: (round(nearest(n), 2), -abs(n - usual)))


def _write_load(load: SimpleNamespace, board: SimpleNamespace) -> None:
    """Su texto: en el centro si es constante; si no, donde es más grande."""
    q1, q2 = load.element.q1, load.element.q2
    order = (0.5, 0.35, 0.65, 0.2, 0.8, 0.05, 0.95) if q1 == q2 else (1, 0.9, 0.75, 0.6, 0.45)
    order = [1 - t for t in order] if q1 > q2 else order
    top = lambda t: along(load.polygon[1], load.polygon[2], t)
    _write(load, load.element.text, [(top(t), load.normal, 0.06 * k) for k, t in enumerate(order)], board)


# --- Fuerzas, pesos y momentos ---

def _place_force(force: Mark, found: SimpleNamespace) -> SimpleNamespace:
    """Una flecha que no pisa nada. Si va a lo largo de su barra, se aparta a un lado; si cruza una carga, sobresale."""
    board = found.board
    weight = force.kind == "weight"
    angle = -90 if weight else force.angle
    parallel = lambda m: (m.kind in ("bar", "tie") and touches(force.at, m)
                          and abs((direction(m.start, m.end) - angle + 90) % 180 - 90) < 20)
    shifts = (0, SIDE, -SIDE, 1.5 * SIDE, -1.5 * SIDE, 2 * SIDE, -2 * SIDE) if any(map(parallel, found.members)) else (0,)
    fixed = [p for p in board.solid if p not in board.loads]
    best, cost = None, math.inf
    for push in (True,) if weight else (force.push, not force.push):
        for shift in shifts:
            for away in steps(AWAY, 2.5, 0.05):
                price = (0.9 if push != force.push and not weight else 0) + 1.2 * abs(shift) + away
                if price >= cost:
                    break
                foot = polar(force.at, angle + 90, shift)
                way = angle if push else angle + 180
                near = polar(foot, way, away)
                long = max(FORCE, _through(near, way, board.loads) + 0.5)
                line = strip(near, polar(near, way, long), 0.08)
                if is_free(line, fixed):
                    price += 0 if is_free(line, board.loads) else 0.3
                    if price < cost:
                        best, cost = SimpleNamespace(push=push, shift=shift, away=away, long=long, way=way, near=near, line=line), price
                    break
    if best is None:                             # no cabe en ningún sitio: donde se suele poner
        way = angle if force.push or weight else angle + 180
        near = polar(force.at, way, AWAY)
        best = SimpleNamespace(push=force.push or weight, shift=0, away=AWAY, long=FORCE, way=way, near=near,
                               line=strip(near, polar(near, way, FORCE), 0.08))
    board.solid.append(best.line)
    far = polar(best.near, best.way, best.long)
    return SimpleNamespace(element=force, at=force.at, angle=angle, weight=weight, far=far, **vars(best))


def _through(near: Point, way: float, loads: list[Polygon]) -> float:
    """Hasta dónde llega, en esa dirección, la última carga repartida que se atraviesa."""
    last = 0.0
    for size in steps(0.05, 3, 0.05):
        if not is_free(box(polar(near, way, size), 0.06, 0.06), loads):
            last = size
    return last


def _write_force(force: SimpleNamespace, board: SimpleNamespace) -> None:
    """Su texto: en la cola de la flecha (en la punta, si sale del punto) o a su lado."""
    spots = [(force.far, force.way, 0), (force.far, force.way + 90, 0.1), (force.far, force.way - 90, 0.1),
             (force.far, force.way + 45, 0.05), (force.far, force.way - 45, 0.05),
             *((polar(force.near, force.way, t * force.long), force.way + side, 0.12 + (1 - t) / 10)
               for t in (0.8, 0.6, 0.4) for side in (90, -90))]
    _write(force, force.element.text, spots, board)


def _place_moment(moment: Mark, board: SimpleNamespace) -> SimpleNamespace:
    """Una flecha curva alrededor del punto, por el lado en el que no hay nada."""
    best, cost = None, math.inf
    for radius in (0.42, 0.55, 0.65, 0.75):
        for half in (65, 50, 40):
            for turn in range(0, 360, 10):
                middle = 90 + turn
                points = [polar(moment.at, middle - half + 2 * half * k / 8, radius) for k in range(9)]
                arc = [strip(a, b, 0.1) for a, b in zip(points, points[1:])]
                hits = sum(not is_free(piece, board.solid) for piece in arc)
                price = 10 * hits + 1.5 * (radius - 0.42) + (65 - half) / 25 + min(turn, 360 - turn) / 200
                if price < cost:
                    best, cost = SimpleNamespace(radius=radius, half=half, middle=middle, arc=arc), price
    board.solid += best.arc + [box(moment.at, 0.1, 0.1)]
    first, last = best.middle - best.half, best.middle + best.half
    if moment.clockwise:
        first, last = last, first
    return SimpleNamespace(element=moment, at=moment.at, first=first, last=last, radius=best.radius, middle=best.middle)


# --- Ángulos, letras y ejes ---

def _place_angle(angle: Mark, found: SimpleNamespace) -> SimpleNamespace:
    """El arco de un ángulo, su texto (los grados, si no lleva otro) y una línea en cada lado en el que no hay barra."""
    board = found.board
    text = angle.text or f"{abs(angle.sweep):g} [°]"
    sides = []
    for way in (angle.angle, angle.angle + angle.sweep):
        tip = polar(angle.at, way, 0.5)
        drawn = [m for m in found.members if touches(tip, m)] + [g for g in found.guides if touches(tip, g)]
        drawn += [f for f in found.forces if same(f.at, angle.at) and abs((f.way - way + 180) % 360 - 180) < 1]
        if not drawn:
            sides.append(way)
    best, cost = 0.5, math.inf
    for radius in (0.5, 0.65, 0.8, 1.0, 1.2):
        inside = [polar(angle.at, angle.angle + angle.sweep * t, radius) for t in (0.2, 0.35, 0.5, 0.65, 0.8)]
        hits = sum(not is_free(box(p, 0.06, 0.06), board.solid) for p in inside)
        if hits < cost:
            best, cost = radius, hits
    points = [polar(angle.at, angle.angle + angle.sweep * k / 12, best) for k in range(13)]
    board.lines += [strip(a, b, 0.02) for a, b in zip(points, points[1:])]
    board.lines += [strip(angle.at, polar(angle.at, way, best + 0.35), 0.01) for way in sides]
    return SimpleNamespace(element=angle, at=angle.at, first=angle.angle, sweep=angle.sweep, radius=best, sides=sides, text=text)


def _place_letter(node: Mark, found: SimpleNamespace) -> SimpleNamespace:
    """La letra de un nudo, junto a él y, si puede ser, por donde no sale ninguna barra.

    Si el nudo no está en ninguna barra (el centro de un arco) lleva un punto.
    """
    board = found.board
    wide = EM * (9 * (0.86 * sum(c.isupper() for c in node.text) + 0.6 * sum(not c.isupper() for c in node.text)) + 2)
    high = EM * (9 * 0.75 + 2)
    dot = not any(touches(node.at, m) for m in found.members)
    if dot:
        board.solid.append(box(node.at, 0.1, 0.1))
    bars = [direction(node.at, p) for m in found.members for p in (m.start, m.end)
            if m.kind not in ARCHES and touches(node.at, m) and not same(node.at, p)]
    close = lambda way: 0.15 * sum(max(0, math.cos(math.radians(way - bar))) for bar in bars)
    ways = sorted(range(-180, 180, 15), key=lambda way: (way % 45 != 0, way > 0, abs(way + 45)))      # antes, debajo a la derecha
    spots = [(node.at, way, close(way) + (0.03 if way % 45 else 0)) for way in ways]
    centre = find_place(spots, wide, high, board.solid, board.lines, start=0.06)
    _occupy(centre, wide, high, node, board)
    return SimpleNamespace(element=node, at=node.at, text_at=centre, dot=dot)


def _place_axes(member: Span, board: SimpleNamespace) -> SimpleNamespace:
    """Los ejes de una barra: x, en el sentido en que se dibujó; z, girado 90° en sentido horario.

    Sin sitio cerca de la barra no se dibujan, porque no se sabría de cuál son.
    """
    points = path(member, 40)
    best, cost = None, math.inf
    for order, t in enumerate(sorted(range(3, 38, 2), key=lambda t: abs(t - 20))):
        here = along(*member[1:3], t / 40) if len(points) == 2 else points[t]
        way = direction(*(points if len(points) == 2 else (points[t - 1], points[t + 1])))
        for side in (1, -1):                     # al lado de z, o al otro
            for away in steps(0.22, 1.5, 0.06):
                price = away + 0.02 * order + (0 if side > 0 else 0.1)
                if price >= cost:
                    break
                corner = polar(polar(here, way - 90, away if side > 0 else -away - AXES - 0.3), way, -0.2)
                space = [polar(polar(corner, way, x), way - 90, z) for x, z in ((-0.06, -0.1), (0.8, -0.1), (0.8, 0.8), (-0.06, 0.8))]
                if is_free(space, board.solid, board.lines):
                    best, cost = SimpleNamespace(element=member, at=corner, angle=way, space=space), price
                    break
    if best is not None:
        board.solid.append(best.space)
    return best


# --- Cotas ---

def _below(dimension: Span) -> float:
    """Hacia dónde se aparta una cota: abajo si es horizontal, a la derecha si es vertical; en las demás, a la derecha de su sentido."""
    dx, dy = dimension.end[0] - dimension.start[0], dimension.end[1] - dimension.start[1]
    if dimension.direction == "x" or dimension.direction == "normal" and abs(dy) < 1e-6:
        way = -90
    elif dimension.direction == "y" or dimension.direction == "normal" and abs(dx) < 1e-6:
        way = 0
    else:
        way = direction(dimension.start, dimension.end) - 90
    return way + 180 if dimension.flipped else way


def _depth(point: Point, way: float) -> float:
    return point[0] * math.cos(math.radians(way)) + point[1] * math.sin(math.radians(way))


def _future_lines(dimensions: list[Span], board: SimpleNamespace) -> list[Polygon]:
    """Por dónde pasarán las líneas finas de las cotas, para que las letras no se pongan encima."""
    found = []
    for d in dimensions:
        way = _below(d)
        limit = max((_depth(p, way) for polygon in board.solid for p in polygon), default=0) + 0.3
        for p in (d.start, d.end):
            long = limit - _depth(p, way) if d.direction != "normal" else max(d.offset, 0.9)
            first = 0.12 if long < LONGEST else long - 1          # una muy larga solo dibuja su final
            if long > 0.15:
                found.append(strip(polar(p, way, first), polar(p, way, long), 0.01))
    return found


def _place_dimensions(dimensions: list[Span], scale: str, board: SimpleNamespace) -> list[SimpleNamespace]:
    """Las cotas, en filas: las que van seguidas comparten fila y las largas quedan por fuera de las cortas."""
    groups: dict[tuple, list[Span]] = {}
    for d in dimensions:
        way = _below(d)
        level = None if d.direction != "normal" else round(max(_depth(d.start, way), _depth(d.end, way)), 2)
        groups.setdefault((round(way, 2) % 360, d.offset, level), []).append(d)
    found = []
    for group in groups.values():
        way = _below(group[0])
        reach = lambda d: sorted((_depth(d.start, way + 90), _depth(d.end, way + 90)))
        rows: list[list[Span]] = []
        for d in sorted(group, key=lambda d: reach(d)[1] - reach(d)[0]):
            low, high = reach(d)
            row = next((r for r in rows if all(high <= reach(o)[0] + 0.02 or low >= reach(o)[1] - 0.02 for o in r)), None)
            rows.append([d]) if row is None else row.append(d)
        level = -math.inf
        for row in rows:
            base = max(_depth(p, way) for d in row for p in (d.start, d.end))
            level = max(level + ROW, base + max(group[0].offset, 0.4))
            for depth in steps(level, level + 6, 0.05):
                tries = [_dimension_at(d, scale, way, depth, board) for d in row]
                if all(t.fits for t in tries):
                    break
            level = depth
            for t in tries:
                _occupy(t.text_at, *t.size, t.element, board)
                board.solid.append(strip(t.a, t.b, 0.03))
                board.lines += [strip(p, q, 0.01) for p, q in t.edges]
            found += tries
    return found


def _edge_start(point: Point, end: Point, way: float, board: SimpleNamespace) -> float:
    """A cuánto de su punto empieza la línea fina de una cota: después de lo que se encuentra por el camino.

    Si no queda sitio, o si iría por dentro de una barra, empieza donde acaba: no se dibuja.
    """
    long = distance(point, end)
    start = EDGE if long < LONGEST else long - 0.5
    others = [p for p in board.solid if p not in board.bars]
    for size in steps(start, long, 0.05):
        if not is_free(box(polar(point, way, size), 0.05, 0.05), others):
            start = size + 0.1
    tips = [box(polar(point, way, size), 0.02, 0.02) for size in (start, long)]
    hidden = any(all(overlap(tip, bar) for tip in tips) for bar in board.bars)
    return long if hidden or long - start < 0.05 else start


def _dimension_at(d: Span, scale: str, way: float, depth: float, board: SimpleNamespace) -> SimpleNamespace:
    """Una cota a esa profundidad: su línea, las dos finas que la unen a sus puntos y su texto. `fits`, si no pisa nada."""
    a, b = (polar(p, way, depth - _depth(p, way)) for p in (d.start, d.end))
    starts = [_edge_start(p, q, way, board) for p, q in ((d.start, a), (d.end, b))]
    edges = [(polar(p, way, start), polar(q, way, 0.1)) for p, q, start in ((d.start, a, starts[0]), (d.end, b, starts[1]))
             if start < distance(p, q)]
    tex = formula(dimension_text(d, scale))
    wide, high = measure(tex, 8, 2)
    turned = math.radians(direction(a, b))
    needs = wide * abs(math.cos(turned)) + high * abs(math.sin(turned))
    inside = needs + 0.5 <= distance(a, b)
    line, cut = strip(a, b, 0.05), min(0.2, distance(a, b) / 4) / distance(a, b)
    fits = is_free(strip(along(a, b, cut), along(a, b, 1 - cut), 0.05), board.solid)       # las puntas pueden tocar la barra que acotan
    fits = fits and is_free(strip(a, b, 0.14), [p for p in board.solid if p not in board.bars])      # con aire para las flechas
    if inside:
        spots = [along(a, b, t) for t in (0.5, 0.35, 0.65) if min(t, 1 - t) * distance(a, b) >= needs / 2 + 0.2]
        fits = fits and is_free(box(spots[0], wide, high), board.solid)
        text_at = next((p for p in spots if is_free(box(p, wide, high), board.solid, board.lines)), spots[0])
    else:                                         # no cabe en la línea: el texto va por fuera
        text_at = find_place([(along(a, b, 0.5), way, 0)], wide, high, board.solid, board.lines, [line], start=0.02)
    return SimpleNamespace(element=d, a=a, b=b, way=way, starts=starts, edges=edges, tex=tex, size=(wide, high), text_at=text_at,
                           fits=fits)


# --- La leyenda ---

def _place_legend(board: SimpleNamespace) -> Point:
    """La esquina de arriba a la izquierda de la leyenda: a la derecha del dibujo o, si no cabe en un folio, debajo."""
    xs, ys = zip(*(p for polygon in board.solid for p in polygon))
    if max(xs) - min(xs) + 0.7 + LEGEND[0] <= PAGE:
        return max(xs) + 0.7, max(ys)
    return min(xs), min(ys) - 0.7
