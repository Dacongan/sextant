"""Dibujo en 3D del casco para la pantalla naval: superficie sombreada y líneas de formas.

Cada carácter de la terminal son 1 × 2 píxeles de color («▀» pinta dos) y 2 × 4 puntos de
braille para las líneas. Un mapa de profundidad (lo más cercano que hay en cada píxel)
decide qué tapa a qué. Todo va con NumPy, sin bucles por píxel, para que sea rápido.

Pasos: mesh() hace la superficie una vez por casco; scene() la proyecta cuando cambia la
vista; paint() le pone el agua y las líneas y da los caracteres con sus colores.
"""

from math import ceil, cos, radians, sin
from types import SimpleNamespace

from sextant.modules.naval import heeled

# Colores de los materiales (RGB). Con un tema ANSI no se rellena nada: solo se ven las líneas.
STEEL = (188, 197, 206)        # obra muerta
ANTIFOULING = (178, 66, 50)    # obra viva
DECK = (112, 122, 126)
WATER = (28, 96, 140)

LIGHT = (-0.35, 0.65, 0.67)    # dirección de la luz, en los ejes de la pantalla
NEAREST = 2.0                  # margen de profundidad (en píxeles) para ver una línea sobre su superficie
ALONG, UPWARDS = 72, 20        # tramos mínimos de la superficie, en x y en z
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
    from scipy.interpolate import PchipInterpolator

    kx = ceil(ALONG / (len(ship.xs) - 1))
    kz = ceil(UPWARDS / (len(ship.zs) - 1))
    x = refine(np.array(ship.xs, dtype=float), kx)
    z = refine(np.array(ship.zs, dtype=float), kz)
    # PCHIP pasa por todos los puntos y no ondula entre ellos.
    y = PchipInterpolator(ship.zs, np.array(ship.offsets, dtype=float), axis=1)(z)
    y = np.maximum(PchipInterpolator(ship.xs, y, axis=0)(x), 0)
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
    """Proyecta el casco: color y profundidad de cada píxel. scale: metros por píxel.

    Con cut, quita la banda que mira al observador, para ver el interior.
    """
    import numpy as np

    axes = camera(view)
    width, height = columns, 2 * rows
    near = 1 if sin(radians(view[1])) > 0 else -1

    def to_screen(points):
        """Puntos (…, 3) en metros → (columna, fila, profundidad) en píxeles."""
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
            data = refine(data, min(max(ceil(step * 1.3), 1), 60), axis)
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
        order = np.argsort(spots[:, 2])   # lo más cercano, lo último: es lo que queda
        spots, tones = spots[order], tones[order]
        place = spots[:, 1].astype(int) * width + spots[:, 0].astype(int)
        depth[place], color[place] = spots[:, 2], tones
    lines = [(kind, to_screen(lean(points))) for kind, band, points in hull.lines
             if not (cut and band == near)]
    return SimpleNamespace(columns=columns, rows=rows, axes=axes, scale=scale, target=target,
                           to_screen=to_screen, lines=lines, view=view,
                           depth=depth.reshape(height, width),
                           color=color.reshape(height, width, 3))


def water(s, hull, phase: float) -> SimpleNamespace | None:
    """Plano del mar: dónde está (profundidad) y cuánto pinta en cada píxel; None si va de canto."""
    import numpy as np

    if abs(s.view[0]) < 2:
        return None
    height, width = s.depth.shape
    right, up, eye = s.axes
    u = (np.arange(width) + 0.5 - width / 2)[None, :] * s.scale
    v = (height / 2 - np.arange(height) - 0.5)[:, None] * s.scale
    # Punto del rayo de cada píxel que está a la altura del mar.
    d = (hull.draft - s.target[2] - v * up[2]) / eye[2]
    x = s.target[0] + u * right[0] + v * up[0] + d * eye[0]
    y = s.target[1] + u * right[1] + v * up[1] + d * eye[1]
    middle = (hull.xs[0] + hull.xs[-1]) / 2
    far = ((x - middle) / (0.85 * hull.length)) ** 2 + (y / (0.5 * hull.length)) ** 2
    waves = np.sin(x * 25 / hull.length + 0.5 * np.sin(y * 20 / hull.length) + phase)
    strength = np.clip(1 - far, 0, 1) ** 0.5 * (0.5 + 0.12 * waves)
    return SimpleNamespace(depth=d / s.scale + 0 * x, strength=strength)


# --- Caracteres ---

def pack(color):
    """RGB (…, 3) → un entero, con pocos tonos: así las celdas iguales se escriben juntas."""
    import numpy as np

    c = (np.clip(color, 0, 255) / 8).astype(int) * 8
    return c[..., 0] << 16 | c[..., 1] << 8 | c[..., 2]


def dots(points, columns: int, rows: int):
    """Puntos de braille (columna, fila, profundidad) de una línea que pasa por `points`."""
    import numpy as np

    keep = ((points[:, 0] > -columns) & (points[:, 0] < 2 * columns)
            & (points[:, 1] > -2 * rows) & (points[:, 1] < 4 * rows))
    if len(points) < 2 or not keep.any():
        return np.empty((0, 3))
    step = abs(np.diff(points[:, :2], axis=0)).max()
    fine = refine(points, min(max(ceil(2.2 * step), 1), 400))
    u, v = fine[:, 0] * 2, fine[:, 1] * 2
    inside = (u >= 0) & (u < 2 * columns) & (v >= 0) & (v < 4 * rows)
    return np.column_stack([u, v, fine[:, 2]])[inside]


# Bit de cada punto de braille: [fila][columna].
BRAILLE = [[0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]]


def paint(s, hull, background: tuple, lines: list, solid: bool = True, sea: bool = True,
          phase: float = 0.0) -> SimpleNamespace:
    """Caracteres y colores de cada celda: superficie, agua y líneas.

    lines: (puntos en la pantalla, color, si la tapa el casco), de menos a más importante.
    Los colores son enteros RGB, o negativos para el que lleva la cuenta de una paleta.
    """
    import numpy as np

    shape = (s.rows, s.columns)
    chars = np.full(shape, ord(" "))
    front, back = np.full(shape, NONE), np.full(shape, NONE)
    if solid:
        there = np.isfinite(s.depth)
        color = np.where(there[..., None], s.color, np.array(background, dtype=float))
        plane = water(s, hull, phase) if sea else None
        if plane is not None:
            over = plane.depth > s.depth   # el agua queda delante (sin casco, siempre)
            mix = np.where(over, plane.strength, 0)[..., None]
            color = color * (1 - mix) + np.array(WATER) * mix
        cells = pack(color)
        top, bottom = cells[0::2], cells[1::2]
        chars[top != bottom] = ord("▀")
        front, back = top.copy(), bottom.copy()
        average = pack((color[0::2] + color[1::2]) / 2)

    bits = np.zeros(shape, dtype=int)
    table = np.array(BRAILLE)
    for points, tone, hidden in lines:
        spots = dots(points, s.columns, s.rows)
        if hidden and len(spots):
            row, column = (spots[:, 1] / 2).astype(int), (spots[:, 0] / 2).astype(int)
            spots = spots[spots[:, 2] >= s.depth[row, column] - NEAREST]
        if not len(spots):
            continue
        u, v = spots[:, 0].astype(int), spots[:, 1].astype(int)
        np.bitwise_or.at(bits, (v // 4, u // 2), table[v % 4, u % 2])
        front[v // 4, u // 2] = tone
    on = bits > 0
    chars[on] = 0x2800 + bits[on]
    if solid:
        back[on] = average[on]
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
