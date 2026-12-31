"""Secciones: área, centroide, inercias, módulos resistentes y momento estático Q.

Una sección es una lista de piezas (rectángulos, círculos, perfiles...), centradas y apiladas de arriba abajo:
cada una sube hasta tocar lo que ya hay. Con x e y, su centroide va donde se diga. Los ejes de las cuentas:

    x, hacia la derecha · y, hacia abajo desde el borde de arriba

I_z e I_y son respecto a los ejes que pasan por el centroide, horizontal y vertical. El signo de I_zy y el sentido
de los ejes principales son los de clase: z hacia la derecha, y hacia arriba y ángulos en sentido antihorario.

Cada pieza es su contorno, hecho de rectas y de arcos: así salen exactos los radios de acuerdo, los giros y los
huecos. Las integrales de área se pasan al contorno con el teorema de Green, y las de cada tramo las hace la
cuadratura de Gauss de NumPy. Dibujar es cosa de sections_format.py.
"""

import csv
import math
from pathlib import Path
from types import SimpleNamespace

from sextant import config
from sextant.i18n import tr
from sextant.modules.units import Q_

CATEGORY = tr("Secciones")
CATEGORY_ORDER = 82

TINY = 1e-9            # diferencia que ya no cuenta, en proporción al tamaño de la sección
NODES = 16             # puntos de Gauss de cada tramo: de sobra para media circunferencia
HEIGHTS = 9            # alturas en las que se mira, entre cada dos esquinas, si dos piezas se pisan

SECTION_EXAMPLE = tr("seccion(rectangulo(12 [cm], 1 [cm]), rectangulo(0.5 [cm], 19 [cm]))")
RECTANGLE_EXAMPLE = tr("rectangulo(12 [cm], 1 [cm])")
CIRCLE_EXAMPLE = tr("circulo(10 [cm])")
TUBE_EXAMPLE = tr("tubo(10 [cm], 5 [mm])")
TRIANGLE_EXAMPLE = tr("triangulo(6 [cm], 9 [cm])")
POLYGON_EXAMPLE = tr("poligono([0 0; 5 0; 0 8] [cm])")
PROFILE_I_EXAMPLE = tr("perfil_I(300 [mm], 150 [mm], 7.1 [mm], 10.7 [mm], 15 [mm])")
PROFILE_U_EXAMPLE = tr("perfil_U(180 [mm], 70 [mm], 8 [mm], 11 [mm], 11 [mm])")
PROFILE_EXAMPLE = tr("perfil('IPE 300')")
HOLE_EXAMPLE = tr("rectangulo(16 [cm], 26 [cm], y=15 [cm], hueco=True)")

CATALOGS = ("perfiles.csv", "profiles.csv")       # en la carpeta de configuración, junto a config.json
CATALOG_HEAD = tr("nombre,tipo,h,b,tw,tf,r")
# Los perfiles se dibujan con las alas de espesor constante. Por su nombre se sabe si las tienen así o inclinadas.
TAPERED, PARALLEL = ("IPN", "UPN"), ("IPE", "HE", "HL", "HD", "HP", "UPE")
CATALOG_NAMES = {"nombre": "name", "name": "name", "tipo": "kind", "type": "kind"}


# --- Contornos: tramos rectos y arcos, cada uno siempre hacia arriba o siempre hacia abajo ---

def _line(start: tuple, end: tuple) -> SimpleNamespace:
    return SimpleNamespace(kind="line", start=start, end=end)


def _arc(center: tuple, r: float, first: float, last: float) -> list[SimpleNamespace]:
    """Un arco entre dos ángulos en grados, partido donde la y cambia de sentido: en 90° y en 270°."""
    low, high = sorted((first, last))
    turns = [90 + 180 * k for k in range(math.floor(low / 180) - 1, math.ceil(high / 180) + 1)]
    angles = [low, *(a for a in turns if low + TINY < a < high - TINY), high]
    if first > last:
        angles.reverse()
    return [SimpleNamespace(kind="arc", center=center, r=r, first=math.radians(a), last=math.radians(b))
            for a, b in zip(angles, angles[1:])]


def _polyline(points: list) -> list[SimpleNamespace]:
    return [_line(a, b) for a, b in zip(points, [*points[1:], points[0]]) if a != b]


def _ends(part: SimpleNamespace) -> tuple[tuple, tuple]:
    """El primer punto y el último de un tramo."""
    if part.kind == "line":
        return part.start, part.end
    (x, y), r = part.center, part.r
    return tuple((x + r * math.cos(a), y + r * math.sin(a)) for a in (part.first, part.last))


def _moved(part: SimpleNamespace, scale: float = 1, turn: float = 0, dx: float = 0, dy: float = 0) -> SimpleNamespace:
    """El mismo tramo a otra escala, girado `turn` grados en sentido antihorario y desplazado."""
    angle = -math.radians(turn)                    # la y va hacia abajo: antihorario en el papel es negativo
    # Con 90°, 180° y 270°, exactos: si no, una recta horizontal dejaría de serlo por el redondeo.
    c, s = (round(math.cos(angle)), round(math.sin(angle))) if turn % 90 == 0 else (math.cos(angle), math.sin(angle))

    def place(point):
        x, y = point
        return scale * (x * c - y * s) + dx, scale * (x * s + y * c) + dy

    if part.kind == "line":
        return _line(place(part.start), place(part.end))
    return SimpleNamespace(kind="arc", center=place(part.center), r=scale * part.r,
                           first=part.first + angle, last=part.last + angle)


def _outline(parts: list, **move) -> list[SimpleNamespace]:
    """El contorno desplazado o girado. Un arco girado se vuelve a partir donde la y cambia de sentido."""
    found = []
    for part in parts:
        moved = _moved(part, **move)
        found += [moved] if moved.kind == "line" else _arc(moved.center, moved.r, math.degrees(moved.first),
                                                           math.degrees(moved.last))
    return found


def _cut(part: SimpleNamespace, y: float) -> float:
    """En qué fracción del tramo, de 0 a 1, se llega a esa altura."""
    (_, y0), (_, y1) = _ends(part)
    if part.kind == "line":
        return max(0.0, min(1.0, (y - y0) / (y1 - y0)))
    middle = (part.first + part.last) / 2          # el tramo está a un solo lado del centro
    rise = math.asin(max(-1.0, min(1.0, (y - part.center[1]) / part.r)))
    angle = rise if math.cos(middle) > 0 else math.pi - rise
    angle += 2 * math.pi * round((middle - angle) / (2 * math.pi))
    return (angle - part.first) / (part.last - part.first)


def _x_at(part: SimpleNamespace, y: float) -> float:
    """La x del tramo a esa altura."""
    t = _cut(part, y)
    if part.kind == "line":
        return part.start[0] + t * (part.end[0] - part.start[0])
    return part.center[0] + part.r * math.cos(part.first + t * (part.last - part.first))


def _integrals(parts: list, above: float = math.inf):
    """[A, ∫y, ∫x, ∫y², ∫x², ∫xy] de lo que encierra un contorno, por encima de la altura `above`.

    Por Green, ∫∫ f dA = ∮ F dy, con ∂F/∂x = f. Cortar por una horizontal no añade nada, porque en ella dy = 0:
    basta con quedarse con el trozo de cada tramo que está por encima.
    """
    import numpy as np

    nodes, weights = np.polynomial.legendre.leggauss(NODES)
    total = np.zeros(6)
    for part in parts:
        (_, y0), (_, y1) = _ends(part)
        if y0 == y1 and part.kind == "line" or min(y0, y1) >= above:
            continue
        start, end = 0.0, 1.0
        if max(y0, y1) > above:
            start, end = (0.0, _cut(part, above)) if y0 < y1 else (_cut(part, above), 1.0)
        t = start + (end - start) * (nodes + 1) / 2
        if part.kind == "line":
            (xa, ya), (xb, yb) = part.start, part.end
            x, y, slope = xa + t * (xb - xa), ya + t * (yb - ya), yb - ya
        else:
            sweep = part.last - part.first
            angle = part.first + t * sweep
            x, y = part.center[0] + part.r * np.cos(angle), part.center[1] + part.r * np.sin(angle)
            slope = part.r * np.cos(angle) * sweep
        dy = weights * (end - start) / 2 * slope
        total += [np.sum(f * dy) for f in (x, x * y, x**2 / 2, x * y**2, x**3 / 3, x**2 * y / 2)]
    return total


def _shape(parts: list, sign: int = 1) -> SimpleNamespace:
    """Un contorno cerrado con su signo: 1 si es material y −1 si es un hueco."""
    size = max(abs(v) for part in parts for end in _ends(part) for v in end)
    return SimpleNamespace(parts=parts, sign=sign, direction=1 if _integrals(parts)[0] > 0 else -1, size=size)


def _sum(shapes: list, above: float = math.inf):
    """Las integrales de varios contornos, restando los huecos."""
    return sum(s.sign * s.direction * _integrals(s.parts, above) for s in shapes)


def _crossings(shape: SimpleNamespace, y: float, side: int) -> list[float]:
    """Las x del contorno, de izquierda a derecha, justo por encima (side=−1) o justo por debajo (1) de esa altura."""
    found, just = [], y + side * TINY * shape.size
    for part in shape.parts:
        low, high = sorted(end[1] for end in _ends(part))
        if low < just <= high:
            found.append(_x_at(part, y))
    return sorted(found)


def _spans(shapes: list, y: float, side: int = 1) -> list[tuple[float, float]]:
    """Los trozos con material a esa altura, [(x0, x1), ...], sin los huecos."""
    ends = sorted((x, shape.sign * (1 if n % 2 == 0 else -1))
                  for shape in shapes for n, x in enumerate(_crossings(shape, y, side)))
    spans, depth, start = [], 0, 0.0
    for x, step in ends:
        if depth <= 0 < depth + step:
            start = x
        elif depth + step <= 0 < depth and x > start:
            if spans and abs(spans[-1][1] - start) <= TINY * max(1.0, abs(x)):       # dos piezas que se tocan
                start = spans.pop()[0]
            spans.append((start, x))
        depth += step
    return spans


def _levels(shapes: list) -> list[float]:
    """Las alturas de las esquinas, de arriba abajo y sin repetir."""
    ys = sorted(end[1] for shape in shapes for part in shape.parts for end in _ends(part))
    size = ys[-1] - ys[0]
    return [y for n, y in enumerate(ys) if n == 0 or y - ys[n - 1] > TINY * size]


# --- Leer los datos ---

def _distance(value, name: str, example: str) -> "pint.Quantity":
    """Una distancia con su unidad; un 0 no la necesita."""
    if getattr(getattr(value, "magnitude", value), "free_symbols", None):
        # Con una incógnita sin valor no hay sección: con TypeError, Ctrl+R pasa a resolver con números.
        raise TypeError(tr("{} tiene que ser un número, no una expresión con {}", name, value))
    if not hasattr(value, "units") and value == 0:
        return Q_(0.0, "mm")
    try:
        value.to("m")
        return Q_(float(value.magnitude), value.units)
    except Exception:         # sin unidad, otra unidad, un texto...
        raise ValueError(tr("{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}",
                            name, value, "cm", example)) from None


def _place(value, name: str, example: str) -> "pint.Quantity | None":
    """La x o la y de una pieza, o None si no se da."""
    return None if value is None else _distance(value, name, example)


def _degrees(value, example: str) -> float:
    """El giro en grados; un número solo ya son grados."""
    try:
        return float(value.to("deg").magnitude if getattr(value, "units", None) else value)
    except Exception:
        raise ValueError(tr("{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}",
                            tr("El giro"), value, "deg", example)) from None


def _sizes(example: str, **sizes) -> tuple[list[float], str]:
    """(las medidas en la unidad de la primera, esa unidad). `r` puede ser 0."""
    found = [_distance(value, name, example) for name, value in sizes.items()]
    for size, name in zip(found, sizes):
        if not math.isfinite(size.magnitude) or size.magnitude < 0 or not size.magnitude and name != "r":
            raise ValueError(tr("{} tiene que ser mayor que 0", name))
    unit = str(found[0].units)
    return [size.to(unit).magnitude for size in found], unit


def _size_text(unit: str, *values: float) -> str:
    """'12 × 1 cm'"""
    from sextant.format import number, unit_label

    return f"{' × '.join(number(value) for value in values)} {unit_label(Q_(1, unit).units)}"


def _flanges(name: str, r: float = 1) -> str:
    """Cómo son las alas de un perfil: 'tapered' (inclinadas), 'unknown' (no se sabe) o '' (de espesor constante)."""
    family = _plain(name).upper()
    if family.startswith(TAPERED):
        return "tapered"
    return "" if family.startswith(PARALLEL) or not r else "unknown"       # sin radio de acuerdo, son chapas soldadas


def _piece(name: str, outlines: list, unit: str, x, y, turn, hole: bool, example: str, flanges: str = "") -> SimpleNamespace:
    """Una pieza con su centroide en (0, 0), ya girada. `outlines`: el contorno y, si los tiene, sus huecos."""
    turn = _degrees(turn, example)
    shapes = [_shape(_outline(parts, turn=turn), -1 if n else 1) for n, parts in enumerate(outlines)]
    area, sy, sx, *_ = _sum(shapes)
    shapes = [_shape(_outline(s.parts, dx=-sx / area, dy=-sy / area), s.sign) for s in shapes]
    found = SimpleNamespace(section="piece", name=name, shapes=shapes, unit=unit, hole=bool(hole), turn=turn, flanges=flanges,
                            x=_place(x, "x", example), y=_place(y, "y", example))
    if flanges:
        from sextant.modules.sections_format import flange_notice

        found.notice = flange_notice([found])
    return found


# --- Piezas ---

def rectangle(b: float, h: float, x: float | None = None, y: float | None = None, rotation: float = 0,
              hole: bool = False) -> SimpleNamespace:
    """Pieza de una sección: rectángulo de base b y altura h"""
    (b, h), unit = _sizes(RECTANGLE_EXAMPLE, b=b, h=h)
    return _piece(tr("rectángulo {}", _size_text(unit, b, h)), [_polyline([(0, 0), (b, 0), (b, h), (0, h)])], unit,
                  x, y, rotation, hole, RECTANGLE_EXAMPLE)


def circle(d: float, x: float | None = None, y: float | None = None, hole: bool = False) -> SimpleNamespace:
    """Pieza de una sección: círculo de diámetro d"""
    (d,), unit = _sizes(CIRCLE_EXAMPLE, d=d)
    return _piece(tr("círculo Ø{}", _size_text(unit, d)), [_arc((0, 0), d / 2, 0, 360)], unit, x, y, 0, hole, CIRCLE_EXAMPLE)


def tube(d: float, t: float, x: float | None = None, y: float | None = None) -> SimpleNamespace:
    """Pieza de una sección: tubo de diámetro exterior d y espesor t"""
    (d, t), unit = _sizes(TUBE_EXAMPLE, d=d, t=t)
    if 2 * t >= d:
        raise ValueError(tr("El espesor del tubo tiene que ser menor que su radio"))
    return _piece(tr("tubo Ø{}", _size_text(unit, d, t)), [_arc((0, 0), d / 2, 0, 360), _arc((0, 0), d / 2 - t, 0, 360)],
                  unit, x, y, 0, False, TUBE_EXAMPLE)


def triangle(b: float, h: float, x: float | None = None, y: float | None = None, rotation: float = 0,
             hole: bool = False) -> SimpleNamespace:
    """Pieza de una sección: triángulo isósceles con la base b abajo y altura h"""
    (b, h), unit = _sizes(TRIANGLE_EXAMPLE, b=b, h=h)
    return _piece(tr("triángulo {}", _size_text(unit, b, h)), [_polyline([(b / 2, 0), (b, h), (0, h)])], unit,
                  x, y, rotation, hole, TRIANGLE_EXAMPLE)


def polygon(points: list, x: float | None = None, y: float | None = None, rotation: float = 0,
            hole: bool = False) -> SimpleNamespace:
    """Pieza de una sección: polígono por sus esquinas [x y; x y; ...], con la y hacia abajo"""
    wrong = ValueError(tr("Las esquinas van en una matriz con dos columnas, x e y, y su unidad. Se escribe así: {}",
                          POLYGON_EXAMPLE))
    rows = points.magnitude.tolist() if hasattr(getattr(points, "magnitude", None), "tolist") else points
    unit = str(points.units) if hasattr(points, "units") else ""
    try:
        if not unit:           # [[0, 0], [5, 0]] [cm]: cada fila lleva su unidad
            unit = str(rows[0].units)
            rows = [row.to(unit).magnitude.tolist() for row in rows]
        Q_(1, unit).to("m")
        unknown = [value for row in rows for value in row if getattr(value, "free_symbols", None)]
        corners = [] if unknown else [(float(a), float(b)) for a, b in rows]
    except Exception:
        raise wrong from None
    if unknown:
        raise TypeError(tr("{} tiene que ser un número, no una expresión con {}", tr("Cada esquina"), unknown[0]))
    outline = _polyline(corners)
    if len(outline) < 3 or abs(_integrals(outline)[0]) <= TINY * max(abs(v) for c in corners for v in c) ** 2:
        raise ValueError(tr("Ese polígono no encierra ningún área"))
    levels = _levels([_shape(outline)])
    for low, high in zip(levels, levels[1:]):
        for k in range(1, HEIGHTS + 1):
            middle = low + (high - low) * k / (HEIGHTS + 1)
            inside = sum(b - a for a, b in _spans([_shape(outline)], middle))
            wound = sum(_x_at(p, middle) * (1 if _ends(p)[1][1] > _ends(p)[0][1] else -1)
                        for p in outline if min(e[1] for e in _ends(p)) < middle < max(e[1] for e in _ends(p)))
            if abs(inside - abs(wound)) > 1e-6 * inside:
                raise ValueError(tr("El contorno del polígono se cruza a sí mismo: pon las esquinas en orden"))
    return _piece(tr("polígono de {} lados", len(outline)), [outline], unit, x, y, rotation, hole, POLYGON_EXAMPLE)


def _i_outline(h: float, b: float, tw: float, tf: float, r: float) -> list:
    """La doble T, en el sentido de las agujas del reloj desde la esquina de arriba a la izquierda."""
    if 2 * tf >= h or tw >= b or r > (b - tw) / 2 + TINY * b or r > (h - 2 * tf) / 2 + TINY * h:
        raise ValueError(tr("Las medidas del perfil no casan: van en este orden, h, b, tw (alma), tf (alas) y r. "
                            "Se escribe así: {}", PROFILE_I_EXAMPLE))
    side, web, low = b / 2, tw / 2, h - tf
    corners = [(-side, 0), (side, 0), (side, tf), (web + r, tf)], [(web + r, low), (side, low), (side, h), (-side, h),
               (-side, low), (-web - r, low)], [(-web - r, tf), (-side, tf), (-side, 0)]
    lines = [[_line(a, b) for a, b in zip(points, points[1:]) if a != b] for points in corners]
    webs = [[_line((web, tf + r), (web, low - r))], [_line((-web, low - r), (-web, tf + r))]]
    if not r:
        return [*lines[0], *webs[0], *lines[1], *webs[1], *lines[2]]
    if low - tf - 2 * r <= TINY * h:       # los dos radios se tocan: no queda alma recta
        webs = [[], []]
    return [*lines[0], *_arc((web + r, tf + r), r, 270, 180), *webs[0], *_arc((web + r, low - r), r, 180, 90), *lines[1],
            *_arc((-web - r, low - r), r, 90, 0), *webs[1], *_arc((-web - r, tf + r), r, 0, -90), *lines[2]]


def _u_outline(h: float, b: float, tw: float, tf: float, r: float) -> list:
    """La U como la letra: el alma abajo, de largo h, y las alas hacia arriba."""
    if 2 * tf >= h or tw >= b or r > (h - 2 * tf) / 2 + TINY * h or r > b - tw + TINY * b:
        raise ValueError(tr("Las medidas del perfil no casan: van en este orden, h, b, tw (alma), tf (alas) y r. "
                            "Se escribe así: {}", PROFILE_U_EXAMPLE))
    side, inner, floor = h / 2, h / 2 - tf, b - tw
    points = [(inner, floor - r), (inner, 0), (side, 0), (side, b), (-side, b), (-side, 0), (-inner, 0), (-inner, floor - r)]
    lines = [_line(p, q) for p, q in zip(points, points[1:]) if p != q]
    base = [_line((-inner + r, floor), (inner - r, floor))] if inner - r > TINY * h else []
    if not r:
        return [*lines, *base]
    return [*lines, *_arc((-inner + r, floor - r), r, 180, 90), *base, *_arc((inner - r, floor - r), r, 90, 0)]


def profile_i(h: float, b: float, tw: float, tf: float, r: float = 0, x: float | None = None, y: float | None = None,
              rotation: float = 0) -> SimpleNamespace:
    """Pieza de una sección: perfil en doble T (canto h, ancho b, alma tw, alas tf, radio de acuerdo r)"""
    sizes, unit = _sizes(PROFILE_I_EXAMPLE, h=h, b=b, tw=tw, tf=tf, r=r)
    return _piece(tr("perfil I {}", _size_text(unit, *sizes[:4])), [_i_outline(*sizes)], unit, x, y, rotation, False, PROFILE_I_EXAMPLE,
                  _flanges("", sizes[4]))


def profile_u(h: float, b: float, tw: float, tf: float, r: float = 0, x: float | None = None, y: float | None = None,
              rotation: float = 0) -> SimpleNamespace:
    """Pieza de una sección: perfil en U, puesto como la letra (canto h, ancho b, alma tw, alas tf, radio r)"""
    sizes, unit = _sizes(PROFILE_U_EXAMPLE, h=h, b=b, tw=tw, tf=tf, r=r)
    return _piece(tr("perfil U {}", _size_text(unit, *sizes[:4])), [_u_outline(*sizes)], unit, x, y, rotation, False, PROFILE_U_EXAMPLE,
                  _flanges("", sizes[4]))


# --- Los perfiles del usuario, en su CSV ---

def catalog_path() -> Path | None:
    """El CSV de perfiles de la carpeta de configuración, o None si no hay ninguno."""
    return next((path for path in (config.CONFIG.parent / name for name in CATALOGS) if path.is_file()), None)


def _plain(name: str) -> str:
    """'IPE 300' e 'ipe300' son el mismo perfil."""
    return "".join(str(name).split()).lower()


def read_catalog(path: Path) -> dict[str, dict[str, str]]:
    """{nombre sin espacios: su fila} del CSV. Con «;», la coma es decimal. Las medidas, en mm."""
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except UnicodeDecodeError:            # guardado por Excel en Windows
        lines = path.read_text(encoding="cp1252").splitlines()
    comma = bool(lines) and ";" in lines[0]
    rows = csv.DictReader(lines, delimiter=";" if comma else ",")
    heads = {head: head.split("[")[0].strip() for head in rows.fieldnames or [] if head}
    heads = {head: CATALOG_NAMES.get(name.lower(), name) for head, name in heads.items()}
    missing = [name for name in ("name", "kind", "h", "b", "tw", "tf", "r") if name not in heads.values()]
    if missing:
        raise ValueError(tr("A {} le faltan columnas. La primera línea tiene que ser: {}", path.name, CATALOG_HEAD))
    found = {}
    for row in rows:
        values = {heads[head]: (text or "").strip() for head, text in row.items() if head in heads}
        if comma:
            values = {name: text if name in ("name", "kind") else text.replace(",", ".") for name, text in values.items()}
        if values["name"]:
            found[_plain(values["name"])] = values
    return found


def profile(name: str, x: float | None = None, y: float | None = None, rotation: float = 0, file: str = "") -> SimpleNamespace:
    """Pieza de una sección: un perfil de tu CSV de perfiles, por su nombre: perfil('IPE 300')"""
    path = Path(file).expanduser() if file else catalog_path()
    if path is None:
        from sextant.modules.sections_format import flange_notice

        missing = tr("No tienes un CSV de perfiles. Créalo en {}, con las medidas en mm y esta primera línea: {}. "
                     "O escribe las medidas: {}", config.CONFIG.parent / tr("perfiles.csv"), CATALOG_HEAD, PROFILE_I_EXAMPLE)
        warned = flange_notice([SimpleNamespace(name=name, flanges="tapered")]) if _flanges(name) == "tapered" else None
        raise ValueError(". ".join(filter(None, [missing, warned])))
    if not path.is_file():
        raise ValueError(tr("No existe el archivo {}", path))
    rows = read_catalog(path)
    row = rows.get(_plain(name))
    if row is None:
        shown = ", ".join(row["name"] for row in list(rows.values())[:8])
        raise ValueError(tr("«{}» no está en {}. Tiene {} perfiles: {}", name, path.name, len(rows), shown + ("…" if len(rows) > 8 else "")))
    try:
        sizes = [float(row[key] or (0 if key == "r" else "")) for key in ("h", "b", "tw", "tf", "r")]
        outline = {"I": _i_outline, "H": _i_outline, "U": _u_outline}[row["kind"].upper()](*sizes)
    except (KeyError, ValueError):
        raise ValueError(tr("La fila de {} en {} no se entiende: el tipo es I o U, y h, b, tw, tf y r van en mm",
                            row["name"], path.name)) from None
    return _piece(row["name"], [outline], "millimeter", x, y, rotation, False, PROFILE_EXAMPLE,
                  _flanges(row["name"], sizes[4]))


# --- La sección ---

def _sides(shapes: list) -> tuple[float, float]:
    """La x de más a la izquierda y la de más a la derecha: las alturas de la sección girada 90°."""
    levels = _levels([SimpleNamespace(parts=_outline(s.parts, turn=90)) for s in shapes])
    return -levels[-1], -levels[0]


def _contact(above: list, piece: list) -> float | None:
    """Hasta qué altura sube el origen de una pieza para tocar lo que tiene encima; None si no tiene nada.

    Se miran las dos de lado, giradas 90°: lo que era una vertical es ahora una de las alturas de _spans().
    """
    import numpy as np

    upper, lower = ([_shape(_outline(s.parts, turn=90), s.sign) for s in shapes] for shapes in (above, piece))
    levels = sorted({*_levels(upper), *_levels(lower)})

    def gap(level: float, side: int) -> float:
        over, under = _spans(upper, level, side), _spans(lower, level, side)
        return over[-1][1] - under[0][0] if over and under else -math.inf

    found = -math.inf
    for low, high in zip(levels, levels[1:]):
        found = max(found, gap(low, 1), gap(high, -1))
        for _ in range(4):             # entre dos esquinas solo hay más si algo es curvo: se busca de cerca
            places = np.linspace(low, high, 33)
            gaps = [gap(place, 1) for place in places[1:-1]]
            best = int(np.argmax(gaps)) + 1
            found, low, high = max(found, gaps[best - 1]), places[best - 1], places[best + 1]
    return found if math.isfinite(found) else None


def _placed(pieces: list) -> tuple[list[SimpleNamespace], str]:
    """(cada pieza en su sitio, la unidad): centradas y subidas hasta tocar otra, salvo que digan su x o su y."""
    unit, placed = pieces[0].unit, []
    for piece in pieces:
        scale = Q_(1, piece.unit).to(unit).magnitude
        x = piece.x.to(unit).magnitude if piece.x is not None else 0.0
        shapes = [_shape(_outline(s.parts, scale=scale, dx=x), s.sign) for s in piece.shapes]
        if piece.y is not None:
            y = piece.y.to(unit).magnitude
        elif piece.hole:
            raise ValueError(tr("Di a qué altura está el centro del hueco, desde arriba. Se escribe así: {}", HOLE_EXAMPLE))
        else:
            above = [s for p in placed if not p.hole for s in p.shapes]
            y = _contact(above, shapes) if above else None
            if y is None:              # sin nada encima, hasta el borde de arriba
                y = -_levels(shapes)[0]
        sign = -1 if piece.hole else 1
        shapes = [_shape(_outline(s.parts, dy=y), sign * s.sign) for s in shapes]
        placed.append(SimpleNamespace(name=piece.name, hole=piece.hole, shapes=shapes, flanges=piece.flanges))
    return placed, unit


def _check_overlaps(placed: list) -> None:
    """ValueError si dos piezas se pisan o si un hueco se sale del material: el resultado estaría mal."""
    from sextant.format import number

    levels = _levels([s for p in placed for s in p.shapes])
    height = levels[-1] - levels[0]
    for low, high in zip(levels, levels[1:]):
        for k in range(1, HEIGHTS + 1):
            y = low + (high - low) * k / (HEIGHTS + 1)
            ends = sorted((x, s.sign * (-1) ** n, place) for place, p in enumerate(placed, 1)
                          for s in p.shapes for n, x in enumerate(_crossings(s, y, 1)))
            inside = dict.fromkeys(range(1, len(placed) + 1), 0)       # 1: dentro de la pieza; −1, del hueco
            for (x, step, n), (following, *_) in zip(ends, ends[1:]):
                inside[n] += step
                depth = sum(inside.values())
                if following - x < 1e-6 * height or depth in (0, 1):   # se tocan, y no se pisan
                    continue
                at = number(y - levels[0])
                if depth < 0:
                    hole = next(n for n, value in inside.items() if value < 0)
                    raise ValueError(tr("El hueco {} se sale del material a {} del borde de arriba", hole, at))
                raise ValueError(tr("Las piezas {} y {} se pisan a {} del borde de arriba: ahí el material contaría dos veces",
                                    *[n for n, value in inside.items() if value > 0][:2], at))


def _own(piece: SimpleNamespace) -> SimpleNamespace:
    """Área, centroide e inercias de una pieza respecto a sus propios ejes. En un hueco, todo negativo menos el centroide."""
    A, sy, sx, syy, sxx, sxy = _sum(piece.shapes)
    x, y = sx / A, sy / A
    return SimpleNamespace(name=piece.name, hole=piece.hole, A=A, x=x, y=y, Iz=syy - A * y**2, Iy=sxx - A * x**2,
                           Izy=A * x * y - sxy)      # con la y hacia arriba


def section(*pieces: SimpleNamespace) -> SimpleNamespace:
    """Sección de una o varias piezas: área, centroide, inercias con Steiner, módulos resistentes y Q"""
    if not pieces:
        raise ValueError(tr("Pon al menos una pieza. Se escribe así: {}", SECTION_EXAMPLE))
    for n, piece in enumerate(pieces, 1):
        if getattr(piece, "section", None) != "piece":
            raise ValueError(tr("El dato {} no es una pieza (rectangulo, circulo, tubo, triangulo, poligono o perfil). "
                                "Se escribe así: {}", n, SECTION_EXAMPLE))
    if all(piece.hole for piece in pieces):
        raise ValueError(tr("Una sección no puede ser solo huecos"))
    placed, unit = _placed(pieces)
    _check_overlaps(placed)
    top = _levels([s for p in placed for s in p.shapes])[0]
    moved = abs(top) > TINY
    if moved:                # una pieza por encima de y = 0: todo se mide desde el borde de arriba
        for piece in placed:
            piece.shapes = [_shape(_outline(s.parts, dy=-top), s.sign) for s in piece.shapes]
    shapes = [s for p in placed for s in p.shapes]
    levels = _levels(shapes)
    left, right = _sides(shapes)
    size = max(levels[-1], abs(left), abs(right))

    parts = [_own(piece) for piece in placed]
    A = sum(p.A for p in parts)
    x, y = (sum(p.A * getattr(p, axis) for p in parts) / A for axis in "xy")
    for p in parts:
        p.dx, p.dy = (0.0 if abs(d) < TINY * size else d for d in (p.x - x, p.y - y))
        p.x = 0.0 if abs(p.x) < TINY * size else p.x
        p.Izy = 0.0 if abs(p.Izy) < TINY * (abs(p.Iz) + abs(p.Iy)) else p.Izy
    x = 0.0 if abs(x) < TINY * size else x
    Iz, Iy = sum(p.Iz + p.A * p.dy**2 for p in parts), sum(p.Iy + p.A * p.dx**2 for p in parts)
    Izy = sum(p.Izy - p.A * p.dx * p.dy for p in parts)
    if abs(Izy) < TINY * (Iz + Iy):
        Izy = 0.0
    spread = math.hypot((Iz - Iy) / 2, Izy)
    if spread < TINY * (Iz + Iy):          # un círculo o un cuadrado: todos los ejes son principales
        spread = 0.0
    I1, I2 = (Iz + Iy) / 2 + spread, (Iz + Iy) / 2 - spread
    theta = (math.degrees(math.atan2(-2 * Izy, Iz - Iy)) / 2 if spread else 0.0) + 0.0      # sin −0
    height = levels[-1]

    found = SimpleNamespace(section="whole", unit=unit, parts=parts, pieces=placed, shapes=shapes, levels=levels, moved=moved, theta=Q_(theta, "deg"),
                            axes=SimpleNamespace(A=A, x=x, y=y, Iz=Iz, Iy=Iy, Izy=Izy, I1=I1, I2=I2, theta=theta, h=height, left=left, right=right))
    for name, value, power in (("A", A, 2), ("xc", x, 1), ("yc", y, 1), ("h", height, 1), ("Iz", Iz, 4), ("Iy", Iy, 4),
                               ("Izy", Izy, 4), ("I1", I1, 4), ("I2", I2, 4), ("W1", Iz / y, 3), ("W2", Iz / (height - y), 3),
                               ("iz", math.sqrt(Iz / A), 1), ("iy", math.sqrt(Iy / A), 1)):
        setattr(found, name, Q_(float(value), f"{unit}**{power}"))
    found.Q = lambda y=None: first_moment(found, y)
    if any(p.flanges for p in placed):
        from sextant.modules.sections_format import flange_notice

        found.notice = flange_notice(placed)
    return found


def first_moment(s: SimpleNamespace, y: float | None = None) -> SimpleNamespace:
    """Q a la altura y, desde arriba, con la parte de encima (sin y, en el eje neutro), y el ancho b en esa fibra.

    Si el ancho cambia de golpe a esa altura, b lleva los dos: el de justo encima (b1) y el de justo debajo (b2).
    """
    import numpy as np

    a = s.axes
    height = a.y if y is None else _place(y, "y", tr("s.Q(5 [cm])")).to(s.unit).magnitude
    # Una altura leída con otra unidad puede caer a un pelo de una esquina: es la esquina.
    height = next((level for level in s.levels if abs(level - height) <= TINY * a.h), height)
    if not 0 <= height <= a.h:
        raise ValueError(tr("La altura y se mide desde arriba y va de 0 a {}", _size_text(s.unit, a.h)))
    area, moment, *_ = _sum(s.shapes, above=height)
    size = abs(a.A) * a.h
    Q = a.y * area - moment
    Q = 0.0 if abs(Q) < TINY * size else float(Q)
    above, below = (sum(end - start for start, end in _spans(s.shapes, height, side)) for side in (-1, 1))
    jump = abs(above - below) > 1e-6 * max(above, below) and 0 < height < a.h
    if not jump:                 # en los dos bordes solo hay material a un lado
        above = below = max(above, below)
    unit = s.unit
    return SimpleNamespace(section="cut", unit=unit, neutral=y is None, jump=jump,
                           at=Q_(float(height), unit), Q=Q_(Q, f"{unit}**3"), A=Q_(float(area), f"{unit}**2"),
                           y=Q_(float(Q / area) if area > TINY * abs(a.A) else 0.0, unit),
                           b1=Q_(float(above), unit), b2=Q_(float(below), unit),
                           b=Q_(np.array([above, below]), unit) if jump else Q_(float(above), unit))
