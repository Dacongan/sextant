"""Dibujo en 3D del casco para la pantalla naval: superficie sombreada y líneas de formas.

Cada carácter de la terminal son 2 × 4 puntos cuadrados. Las líneas se escriben en braille,
que los usa todos. El relleno, con los bloques de cuadrantes (▀ ▌ ▚…), que dan 2 × 2 zonas
de dos colores. Un mapa de profundidad (lo más cercano que hay en cada punto) decide qué
tapa a qué. Todo va con NumPy, sin bucles por punto, para que sea rápido.

Pasos: mesh() hace la superficie una vez por casco; scene() la proyecta cuando cambia la
vista; paint() le pone el agua y las líneas y da los caracteres con sus colores. Los planos
usan sheet() en lugar de scene(): es un papel en blanco.
"""

from math import ceil, cos, pi, radians, sin
from types import SimpleNamespace

from sextant.modules.naval import fair, heeled

# Colores de los materiales (RGB). Con un tema ANSI no se rellena nada: solo se ven las líneas.
STEEL = (188, 197, 206)        # obra muerta
ANTIFOULING = (178, 66, 50)    # obra viva
DECK = (112, 122, 126)
WATER = (24, 92, 148)
CREST = (120, 186, 214)

LIGHT = (-0.35, 0.65, 0.67)    # dirección de la luz, en los ejes de la pantalla
NEAREST = 3.0                  # margen de profundidad (en puntos) para ver una línea sobre su superficie
NONE = -1                      # color de una celda sin pintar


def camera(view: tuple):
    """Ejes de la pantalla (derecha, arriba, hacia el observador) con la vista (elev, azim)."""
    import numpy as np

    e, a = radians(view[0]), radians(view[1])
    return np.array([[-sin(a), cos(a), 0],
                     [-sin(e) * cos(a), -sin(e) * sin(a), cos(e)],
                     [cos(e) * cos(a), cos(e) * sin(a), sin(e)]])


def refine(grid, times: int, axis: int = 0):
    """Divide cada tramo de una malla en `times` partes iguales, a lo largo de un eje."""
    import numpy as np

    grid = np.moveaxis(grid, axis, 0)
    t = np.arange((len(grid) - 1) * times + 1) / times
    i = np.minimum(t.astype(int), len(grid) - 2)
    f = (t - i).reshape(-1, *[1] * (grid.ndim - 1))
    return np.moveaxis(grid[i] * (1 - f) + grid[i + 1] * f, 0, axis)


# --- Superficie ---

def mesh(ship) -> SimpleNamespace:
    """Casco adrizado, suavizado entre los puntos de la cartilla (solo para dibujarlo).

    parches: (lado, material, malla de puntos n × m × 3); líneas: (clase, lado, puntos).
    """
    import numpy as np

    form = fair(ship)
    x, y, z, kx, kz = form.x, form.y, form.z, form.each_x, form.each_z
    X, Z = np.meshgrid(x, z, indexing="ij")
    across = np.linspace(0, 1, 9)

    patches, lines = [], []
    for s in (1, -1):   # babor y estribor
        shell = np.stack([X, s * y, Z], axis=-1)
        patches.append((s, "hull", shell))
        top = shell[:, -1]
        patches.append((s, "deck", top[:, None] * [1, 0, 1] + top[:, None] * [0, 1, 0] * across[:, None]))
        for end in (shell[0], shell[-1]):   # espejos de popa y de proa
            patches.append((s, "hull", end[:, None] * [1, 0, 1]
                            + end[:, None] * [0, 1, 0] * across[:, None]))
        lines += [("station", s, shell[i]) for i in range(0, len(x), kx)]
        lines += [("waterline", s, shell[:, j]) for j in range(0, len(z) - 1, kz)]
        lines += [("waterline", s, shell[:, 0]), ("edge", s, top)]
        lines += [("edge", s, np.array([end[-1] * [1, 0, 1], end[-1]])) for end in (shell[0], shell[-1])]
        level = np.argmin(abs(z - ship.draft))
        lines.append(("draft", s, shell[:, level]))
    # Perfil de crujía: solo se ve en el corte.
    middle = np.array([[x[0], 0, z[0]], [x[-1], 0, z[0]], [x[-1], 0, z[-1]], [x[0], 0, z[-1]],
                       [x[0], 0, z[0]]])
    lines.append(("center", 0, middle))
    return SimpleNamespace(patches=patches, lines=lines, draft=ship.draft, length=ship.length,
                           xs=ship.xs, beam=ship.beam)


# --- Proyección ---

def scene(hull, view: tuple, heel: float, target: tuple, scale: float,
          columns: int, rows: int, cut: bool = False) -> SimpleNamespace:
    """Proyecta el casco: color y profundidad de cada punto. scale: metros por punto.

    Con cut, quita la banda que mira al observador, para ver el interior.
    """
    import numpy as np

    axes = camera(view)
    width, height = 2 * columns, 4 * rows
    near = 1 if sin(radians(view[1])) > 0 else -1

    def to_screen(points):
        """Puntos (…, 3) en metros → (derecha, abajo, profundidad) en puntos."""
        p = (np.asarray(points, dtype=float) - target) @ axes.T / scale
        return np.stack([p[..., 0] + width / 2, height / 2 - p[..., 1], p[..., 2]], axis=-1)

    def lean(points):
        """Los puntos del barco, escorados."""
        x, y, z = np.moveaxis(points, -1, 0)
        return np.stack(np.broadcast_arrays(*heeled((x, y, z), hull.draft, heel)), axis=-1)

    samples = []
    light = np.array(LIGHT) / np.linalg.norm(LIGHT)
    for band, material, points in hull.patches:
        if cut and band == near:
            continue
        screen = to_screen(lean(points))
        visible = ((screen[..., 0] > -1) & (screen[..., 0] < width)
                   & (screen[..., 1] > -1) & (screen[..., 1] < height))
        # Solo el trozo de malla cercano a la pantalla: con mucho zoom, el resto no cuesta.
        if not visible.any() and not (screen[..., :2].min(axis=(0, 1)) < 0).all():
            continue
        normal = np.cross(np.gradient(screen, axis=0), np.gradient(screen, axis=1))
        normal[..., 1] *= -1   # las filas crecen hacia abajo
        size = np.linalg.norm(normal, axis=-1, keepdims=True)
        normal = normal / np.where(size > 1e-12, size, 1)
        normal = np.where(normal[..., 2:] < 0, -normal, normal)   # la cara que se ve
        shade = 0.42 + 0.63 * np.clip(normal @ light, 0, 1)
        data = np.dstack([screen, shade, points[..., 2]])
        for axis in (0, 1):
            on = np.flatnonzero(visible.any(axis=1 - axis))
            if len(on):
                part = slice(max(on[0] - 1, 0), on[-1] + 2)
                data = data[part] if axis == 0 else data[:, part]
                visible = visible[part] if axis == 0 else visible[:, part]
        for axis in (0, 1):
            step = abs(np.diff(data[..., :2], axis=axis)).max(initial=0)
            data = refine(data, min(max(ceil(step * 1.25), 1), 80), axis)
        flat = data.reshape(-1, 5)
        inside = ((flat[:, 0] >= 0) & (flat[:, 0] < width) & (flat[:, 1] >= 0) & (flat[:, 1] < height))
        flat = flat[inside]
        paint_above = np.array(DECK if material == "deck" else STEEL)
        color = np.where(flat[:, 4:] < hull.draft - 1e-6, np.array(ANTIFOULING), paint_above) * flat[:, 3:4]
        samples.append((flat[:, :3], color))

    depth = np.full(height * width, -np.inf)
    color = np.zeros((height * width, 3))
    if samples:
        spots = np.concatenate([s[0] for s in samples])
        tones = np.concatenate([s[1] for s in samples])
        place = spots[:, 1].astype(int) * width + spots[:, 0].astype(int)
        np.maximum.at(depth, place, spots[:, 2])
        nearest = spots[:, 2] == depth[place]
        color[place[nearest]] = tones[nearest]
    lines = [(kind, to_screen(lean(points))) for kind, band, points in hull.lines
             if not (cut and band == near)]
    return SimpleNamespace(columns=columns, rows=rows, axes=axes, scale=scale, target=target,
                           to_screen=to_screen, lines=lines, view=view,
                           depth=depth.reshape(height, width),
                           color=color.reshape(height, width, 3))


def water(s, hull, phase: float) -> SimpleNamespace | None:
    """Plano del mar: dónde está (profundidad) y cuánto pinta en cada punto; None si va de canto."""
    import numpy as np

    if abs(s.view[0]) < 2:
        return None
    height, width = s.depth.shape
    right, up, eye = s.axes
    u = (np.arange(width) + 0.5 - width / 2)[None, :] * s.scale
    v = (height / 2 - np.arange(height) - 0.5)[:, None] * s.scale
    # Punto del rayo de cada punto que está a la altura del mar.
    d = (hull.draft - s.target[2] - v * up[2]) / eye[2]
    x = s.target[0] + u * right[0] + v * up[0] + d * eye[0]
    y = s.target[1] + u * right[1] + v * up[1] + d * eye[1]
    middle = (hull.xs[0] + hull.xs[-1]) / 2
    # Una pieza de mar rectangular, que se apaga solo en el borde.
    far = np.maximum(abs(x - middle) / (0.78 * hull.length), abs(y) / (0.42 * hull.length))
    strength = np.clip((1 - far) / 0.12, 0, 1)
    k = 2 * pi / hull.length
    # Olas largas, que cruzan el mar de lado a lado, con la cresta más clara.
    wave = np.sin(9 * k * x + 0.9 * np.sin(4 * k * y) + phase) * (0.75 + 0.25 * np.sin(6 * k * y - 2 * k * x))
    crest = np.clip((wave - 0.7) / 0.3, 0, 1)[..., None] * 0.45
    color = np.array(WATER) * (0.88 + 0.16 * wave[..., None])
    return SimpleNamespace(depth=d / s.scale + 0 * x, strength=strength,
                           color=color * (1 - crest) + np.array(CREST) * crest)


def sheet(columns: int, rows: int) -> SimpleNamespace:
    """Un papel en blanco del tamaño del dibujo, para los planos."""
    return SimpleNamespace(columns=columns, rows=rows)


# --- Caracteres ---

def pack(color):
    """RGB (…, 3) → un entero, con pocos tonos: así las celdas iguales se escriben juntas."""
    import numpy as np

    c = (np.clip(color, 0, 255) / 8).astype(int) * 8
    return c[..., 0] << 16 | c[..., 1] << 8 | c[..., 2]


def dots(points, columns: int, rows: int):
    """Puntos (derecha, abajo, profundidad) de una línea quebrada, sin saltos entre ellos."""
    import numpy as np

    points = np.asarray(points, dtype=float)
    width, height = 2 * columns, 4 * rows
    keep = ((points[:, 0] > -width) & (points[:, 0] < 2 * width)
            & (points[:, 1] > -height) & (points[:, 1] < 2 * height))
    if len(points) < 2 or not keep.any():
        return np.empty((0, 3))
    step = abs(np.diff(points[:, :2], axis=0)).max()
    fine = refine(points, min(max(ceil(1.1 * step), 1), 800))
    inside = (fine[:, 0] >= 0) & (fine[:, 0] < width) & (fine[:, 1] >= 0) & (fine[:, 1] < height)
    return fine[inside]


# Bit de cada punto de braille: [fila][columna].
BRAILLE = [[0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]]
# Bloques: qué cuadrantes (arriba izq., arriba der., abajo izq., abajo der.) van del primer color.
BLOCKS = {"▀": (1, 1, 0, 0), "▌": (1, 0, 1, 0), "▚": (1, 0, 0, 1), "▘": (1, 0, 0, 0),
          "▝": (0, 1, 0, 0), "▖": (0, 0, 1, 0), "▗": (0, 0, 0, 1)}


def blocks(color, rows: int, columns: int) -> tuple:
    """Imagen (4·filas × 2·columnas) → el bloque y los dos colores que mejor imitan cada celda.

    Devuelve también el color más extendido de la celda, para el fondo de las líneas.
    """
    import numpy as np

    quarters = (color[0::2] + color[1::2]) / 2
    quarters = quarters.reshape(rows, 2, columns, 2, 3).transpose(0, 2, 1, 3, 4)
    quarters = quarters.reshape(rows, columns, 4, 3)
    masks = np.array(list(BLOCKS.values()), dtype=float)
    first = np.einsum("bq,rcqk->rcbk", masks, quarters)
    second = quarters.sum(axis=2, keepdims=True) - first
    n = masks.sum(axis=1)[None, None, :, None]
    # El mejor reparto en dos grupos es el que deja menos diferencia dentro de cada uno.
    score = (first ** 2 / n + second ** 2 / (4 - n)).sum(axis=-1)
    best = score.argmax(axis=-1)[..., None, None]
    front = pack(np.take_along_axis(first / n, best, axis=2)[:, :, 0])
    back = pack(np.take_along_axis(second / (4 - n), best, axis=2)[:, :, 0])
    glyphs = np.array([ord(b) for b in BLOCKS])[best[..., 0, 0]]
    big = n[0, 0, :, 0][best[..., 0, 0]] > 2
    return np.where(front == back, ord(" "), glyphs), front, back, np.where(big, front, back)


def paint(s, hull=None, background: tuple = (0, 0, 0), lines: list = (),
          solid: bool = True, sea: bool = True, phase: float = 0.0) -> SimpleNamespace:
    """Caracteres y colores de cada celda: superficie, agua y líneas.

    lines: (puntos, color, si la tapa el casco, nivel). Van en braille; en cada celda solo
    queda el nivel más alto, así una curva no se mezcla con la cuadrícula (nivel 0, punteada).
    Los colores de lines son enteros RGB, o negativos para el puesto de una paleta.
    """
    import numpy as np

    shape = (s.rows, s.columns)
    chars = np.full(shape, ord(" "))
    front, back = np.full(shape, NONE), np.full(shape, NONE)

    def seen(spots):
        """Los puntos de una línea que el casco no tapa."""
        u, v = spots[:, 0].astype(int), spots[:, 1].astype(int)
        return spots[spots[:, 2] >= s.depth[v, u] - NEAREST]

    if solid:
        there = np.isfinite(s.depth)
        color = np.where(there[..., None], s.color, np.array(background, dtype=float))
        plane = water(s, hull, phase) if sea else None
        if plane is not None:
            over = plane.depth > s.depth   # el agua queda delante (sin casco, siempre)
            clear = np.where(there, 0.32, 1.0)   # a través del agua se ve la obra viva
            mix = np.where(over, plane.strength * clear, 0)[..., None]
            color = color * (1 - mix) + plane.color * mix
        chars, front, back, common = blocks(color, *shape)

    bits, level = np.zeros(shape, dtype=int), np.full(shape, -1)
    table = np.array(BRAILLE)
    for points, tone, hidden, rank in lines:
        spots = dots(points, s.columns, s.rows)
        if hidden and len(spots):
            spots = seen(spots)
        u, v = spots[:, 0].astype(int), spots[:, 1].astype(int)
        on = level[v // 4, u // 2] <= rank
        if rank == 0:
            on &= (u + v) % 4 == 0
        u, v = u[on], v[on]
        row, column = v // 4, u // 2
        bits[row, column] = np.where(level[row, column] < rank, 0, bits[row, column])
        np.bitwise_or.at(bits, (row, column), table[v % 4, u % 2])
        level[row, column], front[row, column] = rank, tone
    drawn = bits > 0
    chars[drawn] = 0x2800 + bits[drawn]
    if solid:
        back[drawn] = common[drawn]
    return SimpleNamespace(chars=chars, front=front, back=back)


def write(cells, text: str, column: float, row: float, tone: int, background: int = NONE) -> None:
    """Escribe un texto encima del dibujo (lo que no cabe se corta)."""
    column, row = int(column), int(row)
    if not 0 <= row < cells.chars.shape[0]:
        return
    for k, letter in enumerate(text, start=column):
        if 0 <= k < cells.chars.shape[1]:
            cells.chars[row, k], cells.front[row, k] = ord(letter), tone
            if background != NONE:
                cells.back[row, k] = background
