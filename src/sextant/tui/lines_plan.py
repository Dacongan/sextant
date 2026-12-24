"""Plano de formas: longitudinal, horizontal y transversal (caja de cuadernas).

Disposición europea: proa a la derecha y cuadernas numeradas desde popa (la 0). En la caja,
las de popa a la izquierda de crujía y las de proa a la derecha.

Cada vista es una lista de trazos en metros y otra de rótulos; naval_view.py las coloca en
la pantalla. En cada una salen como curvas las líneas que en las otras dos son rectas.
"""

from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.naval import buttock

GRID, CURVE, MAIN = 0, 1, 2   # niveles: cuadrícula, curvas y contorno (ver ship_render.paint)
STEPS = (0.1, 0.2, 0.25, 0.5, 1, 2, 2.5, 5, 10)
FEWEST = 5                    # como mucho, este número de longitudinales


def distances(ship) -> list[float]:
    """Separaciones de crujía de las longitudinales, en números redondos: 2, 4 y 6 m."""
    half = ship.beam / 2
    step = next((s for s in STEPS if half / s <= FEWEST), half / FEWEST)
    return [step * k for k in range(1, FEWEST + 1) if step * k < 0.98 * half]


def view(name: str, width: tuple, height: tuple) -> SimpleNamespace:
    """Una vista vacía: sus límites en metros y las listas de trazos y rótulos.

    strokes: (familia, número, puntos, nivel); labels: (texto, punto, sitio, familia, números).
    El sitio es «below», «above», «left» o «on».
    """
    return SimpleNamespace(name=name, width=width, height=height, strokes=[], labels=[])


def profile(ship, form) -> SimpleNamespace:
    """Longitudinal: las longitudinales (L) vistas de costado, con el contorno de crujía."""
    v = view(tr("Longitudinal"), (0, ship.length), (0, ship.top))
    for i, x in enumerate(ship.xs):
        v.strokes.append(("station", i, [(x, 0), (x, ship.top)], GRID))
        v.labels.append((str(i), (x, 0), "below", "station", (i,)))
    for j, z in enumerate(ship.zs):
        v.strokes.append(("waterline", j, [(0, z), (ship.length, z)], GRID))
        v.labels.append((f"{z:g}", (0, z), "left", "waterline", (j,)))
    for k, distance in enumerate(distances(ship), start=1):
        for piece in buttock(form, distance):
            v.strokes.append(("buttock", k, piece, CURVE))
            for point, inside in ((piece[0], 0.06), (piece[-1], 0.94)):
                if 0 < point[0] < ship.length:
                    v.labels.append((f"L{k}", point, "above", "buttock", (k,)))
                else:   # llega al espejo: el rótulo va sobre la curva
                    point = piece[round(inside * (len(piece) - 1))]
                    v.labels.append((f"L{k}", point, "on", "buttock", (k,)))
    v.strokes.append(("draft", 0, [(0, ship.draft), (ship.length, ship.draft)], CURVE))
    for piece in buttock(form, 1e-3 * ship.beam):   # crujía: codaste, quilla y roda
        ends = [(piece[0][0], ship.top), *piece, (piece[-1][0], ship.top)]
        v.strokes.append(("outline", 0, ends + ends[:1], MAIN))
    return v


def plan(ship, form) -> SimpleNamespace:
    """Horizontal: las líneas de agua (LA) de la banda de babor, desde arriba."""
    v = view(tr("Horizontal"), (0, ship.length), (0, ship.beam / 2))
    for i, x in enumerate(ship.xs):
        v.strokes.append(("station", i, [(x, 0), (x, ship.beam / 2)], GRID))
        v.labels.append((str(i), (x, 0), "below", "station", (i,)))
    for k, y in enumerate(distances(ship), start=1):
        v.strokes.append(("buttock", k, [(0, y), (ship.length, y)], GRID))
        v.labels.append((f"L{k}", (0, y), "left", "buttock", (k,)))
    v.strokes.append(("outline", 0, [(0, 0), (ship.length, 0)], MAIN))
    # Rótulos cerca de popa y de proa, donde más se separan las curvas.
    columns = [round(share * (len(form.x) - 1)) for share in (0.14, 0.86)]
    for j, z in enumerate(ship.zs):
        curve = form.y[:, j * form.each_z]
        points = [(0, 0), *zip(form.x, curve), (ship.length, 0)]
        family, level = ("outline", MAIN) if j == len(ship.zs) - 1 else ("waterline", CURVE)
        v.strokes.append((family, j, points, level))
        for column in columns:
            v.labels.append((f"{z:g}", (form.x[column], curve[column]), "on", family, (j,)))
    v.strokes.append(("draft", 0, list(zip(form.x, level_at(form, ship.draft))), CURVE))
    return v


def body(ship, form) -> SimpleNamespace:
    """Transversal: caja de cuadernas, con popa a la izquierda y proa a la derecha."""
    half = ship.beam / 2
    v = view(tr("Transversal"), (-half, half), (0, ship.top))
    for j, z in enumerate(ship.zs):
        v.strokes.append(("waterline", j, [(-half, z), (half, z)], GRID))
        v.labels.append((f"{z:g}", (-half, z), "left", "waterline", (j,)))
    for k, y in enumerate(distances(ship), start=1):
        for side in (-1, 1):
            v.strokes.append(("buttock", k, [(side * y, 0), (side * y, ship.top)], GRID))
            v.labels.append((f"L{k}", (side * y, 0), "below", "buttock", (k,)))
    v.strokes.append(("draft", 0, [(-half, ship.draft), (half, ship.draft)], GRID))
    v.strokes.append(("outline", 0, [(0, 0), (0, ship.top)], MAIN))
    middle, ends = (len(ship.xs) - 1) / 2, {}
    for i in range(len(ship.xs)):
        curve = form.y[i * form.each_x]
        for side in ([-1] if i < middle else [1] if i > middle else [-1, 1]):
            v.strokes.append(("station", i, [(0, 0), *zip(side * curve, form.z)], CURVE))
            ends.setdefault((side, round(side * curve[-1], 3)), []).append(i)
    # Las que acaban en el mismo sitio (cuerpo cilíndrico) comparten rótulo: 3·4·5·6.
    for (_, y), numbers in ends.items():
        v.labels.append(("·".join(map(str, numbers)), (y, ship.top), "above", "station",
                         tuple(numbers)))
    return v


def halves(v: SimpleNamespace, x: float) -> list:
    """Parte una vista en dos por la posición x: popa y proa."""
    return [piece_of(v, tr("popa"), v.width[0], x), piece_of(v, tr("proa"), x, v.width[1])]


def piece_of(v: SimpleNamespace, end: str, start: float, stop: float) -> SimpleNamespace:
    """El trozo de una vista entre dos posiciones, con sus rótulos."""
    piece = view(f"{v.name} · {end}", (start, stop), v.height)
    for family, number, points, level in v.strokes:
        piece.strokes += [(family, number, part, level) for part in clip(points, start, stop)]
    for text, (x, z), side, family, numbers in v.labels:
        if side == "left":
            x = start   # las alturas se repiten a la izquierda de cada trozo
        if start <= x <= stop:
            piece.labels.append((text, (x, z), side, family, numbers))
    return piece


def clip(points: list, start: float, stop: float) -> list:
    """Los tramos de una línea quebrada que caen entre dos posiciones x."""
    pieces = []
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        if max(x0, x1) < start or min(x0, x1) > stop:
            continue
        ends = []
        for x, z in ((x0, z0), (x1, z1)):
            inside = min(max(x, start), stop)
            if inside != x:
                z = z0 + (inside - x0) / (x1 - x0) * (z1 - z0)
            ends.append((inside, z))
        if pieces and pieces[-1][-1] == ends[0]:
            pieces[-1].append(ends[1])
        else:
            pieces.append(ends)
    return pieces


def level_at(form, z: float):
    """Semimangas a una altura."""
    return form.y[:, abs(form.z - z).argmin()]
