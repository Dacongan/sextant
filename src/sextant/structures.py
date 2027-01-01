"""Estructuras planas: vigas, pórticos y arcos con sus apoyos y sus cargas.

Una estructura es una lista de elementos sobre un papel, en centímetros:

- Span: lo que va de un punto a otro (barra, arco, carga repartida, cota...).
- Mark: lo que va en un punto (nudo, apoyo, rótula, fuerza, momento...).

Nada guarda a qué barra pertenece: una carga o un apoyo es de la barra sobre la que está. KINDS es la
tabla de todos los elementos.

    structure = Structure([
        Span("bar", (0, 0), (6, 0)),
        Mark("node", (0, 0), text="A"),
        Mark("pinned support", (0, 0)),
        Mark("roller support", (6, 0)),
        Span("distributed load", (0, 0), (6, 0), "q = 10 [kN/m]"),
        Mark("force", (3, 0), angle=-90, text="P"),
    ], scale="1 cm = 2 m")
    check(structure)               # lo que esté mal puesto es un ValueError con el nombre del elemento
    dimensions(structure)          # las cotas que le faltan
    warnings(structure)            # las cotas escritas que no cuadran con la escala

El dibujo es esquemático si no lleva escala. Dónde va cada cosa en el papel lo decide
structure_layout.py, y el código LaTeX sale de structure_latex.py. Funciones puras: aquí no se dibuja
en la terminal ni se escribe ningún archivo.
"""

import math
import re
from collections.abc import Sequence
from typing import NamedTuple

from sextant.drawing import LIMIT, Point
from sextant.i18n import tr

TOUCH = 0.02            # cm: un punto a menos de esto de una barra está en ella
SHORTEST = 0.2          # cm de la barra o la cota más corta


# --- El modelo ---

class Span(NamedTuple):
    """Un elemento entre dos puntos."""
    kind: str
    start: Point
    end: Point
    text: str = ""                # lo que se escribe a su lado: "q = 10 [kN/m]", "2a = 5 [m]"
    rise: float = 1               # de un arco: su flecha en cm, a la izquierda de start → end; negativa, a la derecha
    q1: float = 1                 # de una carga: su intensidad en `start` y en `end`, de 0 a 1
    q2: float = 1
    direction: str = "normal"     # de una carga: una de LOADS; de una cota: una de DIMENSIONS
    flipped: bool = False         # al otro lado: una carga, a la derecha de start → end; una cota, a la izquierda
    height: float = 0.7           # de una carga: cm de la intensidad 1
    offset: float = 0             # de una cota: los cm que se separa, como poco


class Mark(NamedTuple):
    """Un elemento en un punto. Los ángulos van en grados y en sentido antihorario."""
    kind: str
    at: Point
    angle: float = 0              # de un apoyo, su giro; de una fuerza, hacia dónde apunta
    text: str = ""
    push: bool = False            # de una fuerza: sale del punto, en lugar de llegar a él
    clockwise: bool = False       # de un momento
    sweep: float = 45             # de un ángulo: lo que abarca desde `angle`


class Structure(NamedTuple):
    elements: Sequence[Span | Mark]
    scale: str = ""               # "1 cm = 2 m"; vacía si el dibujo es esquemático
    notation: str = "xz"          # V_z y M_y; con "xy", V_y y M_z
    legend: bool = True           # la leyenda con el criterio de signos


class Kind(NamedTuple):
    """Una fila de la tabla de elementos."""
    label: str
    shape: type                   # Span o Mark
    role: str = ""                # "member" si resiste; "support" si sujeta; "load" si carga


KINDS = {
    "bar": Kind(tr("barra"), Span, "member"),
    "tie": Kind(tr("tirante"), Span, "member"),
    "circular arch": Kind(tr("arco de circunferencia"), Span, "member"),
    "parabolic arch": Kind(tr("arco parabólico"), Span, "member"),
    "node": Kind(tr("nudo"), Mark),
    "hinge": Kind(tr("rótula"), Mark),
    "pinned support": Kind(tr("apoyo fijo"), Mark, "support"),
    "roller support": Kind(tr("apoyo móvil"), Mark, "support"),
    "fixed support": Kind(tr("empotramiento"), Mark, "support"),
    "force": Kind(tr("fuerza"), Mark, "load"),
    "weight": Kind(tr("peso"), Mark, "load"),
    "moment": Kind(tr("momento"), Mark, "load"),
    "distributed load": Kind(tr("carga repartida"), Span, "load"),
    "dimension": Kind(tr("cota"), Span),
    "angle": Kind(tr("ángulo"), Mark),
    "guide": Kind(tr("línea de guía"), Span),
}
ARCHES = ("circular arch", "parabolic arch")
LOADS = ("normal", "vertical", "projected")      # perpendicular; vertical, por metro de barra; o por metro en horizontal
DIMENSIONS = ("normal", "x", "y")                # paralela a sus dos puntos, horizontal o vertical
NOTATIONS = ("xz", "xy")


# --- Geometría ---

def distance(a: Point, b: Point) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def direction(a: Point, b: Point) -> float:
    """El ángulo de a → b, en grados."""
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def along(a: Point, b: Point, t: float) -> Point:
    """El punto a una fracción t del camino de a → b."""
    return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t


def polar(centre: Point, angle: float, size: float) -> Point:
    """El punto a una distancia y un ángulo (en grados) de otro."""
    return centre[0] + size * math.cos(math.radians(angle)), centre[1] + size * math.sin(math.radians(angle))


def crown(arch: Span) -> Point:
    """La clave de un arco: el punto que más se separa de la recta entre sus extremos."""
    return polar(along(arch.start, arch.end, 0.5), direction(arch.start, arch.end) + 90, arch.rise)


def circle(arch: Span) -> tuple[Point, float, float, float]:
    """(centro, radio, ángulo de `start`, ángulo que recorre) de un arco de circunferencia."""
    half, rise = distance(arch.start, arch.end) / 2, abs(arch.rise)
    radius = (half**2 + rise**2) / (2 * rise)
    centre = polar(crown(arch), direction(crown(arch), along(arch.start, arch.end, 0.5)), radius)
    sweep = math.degrees(2 * math.atan2(half, radius - rise))
    return centre, radius, direction(centre, arch.start), -sweep if arch.rise > 0 else sweep


def path(member: Span, count: int = 48) -> list[Point]:
    """Los puntos por los que pasa una barra o un arco, de `start` a `end`."""
    if member.kind == "circular arch":
        centre, radius, first, sweep = circle(member)
        return [polar(centre, first + sweep * k / count, radius) for k in range(count + 1)]
    if member.kind == "parabolic arch":
        top = crown(member)
        return [(member.start[0] + (member.end[0] - member.start[0]) * k / count,
                 top[1] + (member.start[1] - top[1]) * (2 * k / count - 1) ** 2) for k in range(count + 1)]
    return [member.start, member.end]


def gap(point: Point, a: Point, b: Point) -> float:
    """Lo que hay de un punto al segmento a-b."""
    size = distance(a, b)
    t = 0 if size == 0 else ((point[0] - a[0]) * (b[0] - a[0]) + (point[1] - a[1]) * (b[1] - a[1])) / size**2
    return distance(point, along(a, b, min(1, max(0, t))))


def touches(point: Point, member: Span) -> bool:
    """True si el punto está en la barra."""
    if member.kind == "parabolic arch" and abs(member.end[0] - member.start[0]) > TOUCH:
        # La cuerda entre dos puntos se aparta de la curva: se mira la curva.
        low, high = sorted((member.start[0], member.end[0]))
        t = (point[0] - member.start[0]) / (member.end[0] - member.start[0])
        top = crown(member)[1]
        return low - TOUCH <= point[0] <= high + TOUCH \
            and abs(top + (member.start[1] - top) * (2 * t - 1) ** 2 - point[1]) <= TOUCH
    if member.kind == "circular arch":
        centre, radius, first, sweep = circle(member)
        turned = (direction(centre, point) - first) * (1 if sweep > 0 else -1) % 360
        on_it = turned <= abs(sweep) or min(distance(point, member.start), distance(point, member.end)) <= TOUCH
        return abs(distance(centre, point) - radius) <= TOUCH and on_it
    return gap(point, member.start, member.end) <= TOUCH


def members(structure: Structure) -> list[Span]:
    return [e for e in structure.elements if KINDS[e.kind].role == "member"]


def same(a: Point, b: Point) -> bool:
    return distance(a, b) <= TOUCH


def ends_at(point: Point, structure: Structure) -> list[Span]:
    """Las barras que tienen un extremo en ese punto."""
    return [m for m in members(structure) if same(point, m.start) or same(point, m.end)]


# --- Nombres en los mensajes ---

def _coordinate(value: float) -> str:
    return f"{round(value, 3) + 0:.3f}".rstrip("0").rstrip(".")


def point_text(point: Point) -> str:
    return f"({_coordinate(point[0])}, {_coordinate(point[1])})"


def describe(element: Span | Mark) -> str:
    """Cómo se llama un elemento en un mensaje: 'fuerza «P» en (3, 0)' o 'barra de (0, 0) a (6, 0)'"""
    label = KINDS[element.kind].label
    if element.text:
        label = tr("{} «{}»", label, element.text)
    if isinstance(element, Mark):
        return tr("{} en {}", label, point_text(element.at))
    return tr("{} de {} a {}", label, point_text(element.start), point_text(element.end))


# --- Los textos ---
#
# Se escriben como en la Hoja, con las unidades entre corchetes: "q = 10 [kN/m]", "2a = 5 [m]", "P", "qL^2/8".
# Detrás puede ir un comentario entre comillas, que sale tal cual: 'q = 10 [kN/m] "en horizontal"'.

NUMBER = r"\d+(?:\.\d+)?"
TOKEN = re.compile(rf"\s*(?:(?P<number>{NUMBER})|(?P<name>[^\W\d_]\w*'*)|\[(?P<unit>[^\[\]]+)\]|(?P<sign>[-−+*·/^()=]))")
COMMENT = re.compile(r'(?P<formula>[^"]*)(?:"(?P<words>[^"]*)")?\s*')
POWERS = {ord(small): f"^{number}" for number, small in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹")}
LETTER = re.compile(r"[A-Za-z][A-Za-z0-9]{0,5}'{0,2}")     # la de un nudo es también su nombre en TikZ


def read_text(text: str) -> tuple[list[tuple[str, str]], str]:
    """('q = 10 [kN/m] "viento"') → ([('name', 'q'), ('sign', '='), ('number', '10'), ('unit', 'kN/m')], 'viento')

    Lanza un ValueError si hay algo que no se entiende.
    """
    match = COMMENT.fullmatch(text.translate(POWERS))
    if match is None:
        raise ValueError(tr("las comillas del comentario no están cerradas"))
    formula, found, position = match["formula"].rstrip(), [], 0
    while position < len(formula):
        token = TOKEN.match(formula, position)
        if token is None:
            raise ValueError(tr("no se entiende «{}»", formula[position:].strip()))
        if token.lastgroup == "name" and found and found[-1][0] == "number" and formula[position].isspace():
            raise ValueError(tr("la unidad va entre corchetes, {} [{}], y el producto, junto: {}{}",
                                found[-1][1], token["name"], found[-1][1], token["name"]))
        found.append((token.lastgroup, token[token.lastgroup]))
        position = token.end()
    return found, (match["words"] or "").strip()


def length_written(text: str) -> tuple[float, float, str] | None:
    """Lo que dice medir una cota, en metros, con el margen de su última cifra y cómo está escrito.

    '2a = 5.5 [m]' → (5.5, 0.05, '5.5 m'); None si no acaba en un número con su unidad.
    """
    from sextant.modules.units import parse_unit

    found = re.search(rf"(?:^|=)\s*({NUMBER})\s*\[([^\[\]]+)\]\s*$", text.partition('"')[0].rstrip())
    if found is None:
        return None
    unit = parse_unit(found[2])
    decimals = len(found[1].partition(".")[2])
    if not unit.is_compatible_with("m"):
        return None
    metres = lambda value: (value * unit).to("m").magnitude
    return metres(float(found[1])), metres(0.5 * 10**-decimals), f"{found[1]} {found[2]}"


# --- La escala ---

SCALE = re.compile(rf"\s*({NUMBER})\s*\[?cm\]?\s*=\s*({NUMBER})\s*(?:\[([^\[\]]+)\]|([^\W\d]+))\s*")


def read_scale(text: str) -> tuple[float, str]:
    """(unidades por centímetro, unidad) de una escala: '1 cm = 2 m' → (2.0, 'm')"""
    from sextant.modules.units import parse_unit

    match = SCALE.fullmatch(text)
    wrong = tr("La escala «{}» no se entiende. Escríbela como 1 cm = 2 m", text)
    if match is None or not float(match[1]) or not float(match[2]):
        raise ValueError(wrong)
    unit = match[3] or match[4]
    try:
        if not parse_unit(unit).is_compatible_with("m"):
            raise ValueError(wrong)
    except Exception:
        raise ValueError(wrong) from None
    return float(match[2]) / float(match[1]), unit


def drawn_length(dimension: Span) -> float:
    """Los cm que abarca una cota en el dibujo."""
    dx, dy = abs(dimension.end[0] - dimension.start[0]), abs(dimension.end[1] - dimension.start[1])
    return {"x": dx, "y": dy}.get(dimension.direction, math.hypot(dx, dy))


def dimension_text(dimension: Span, scale: str) -> str:
    """El texto de una cota: el que lleva escrito o, si no lleva, su número según la escala."""
    if dimension.text or not scale:
        return dimension.text
    factor, unit = read_scale(scale)
    return f"{_four_digits(drawn_length(dimension) * factor)} [{unit}]"


def _four_digits(value: float) -> str:
    """Hasta cuatro cifras, sin exponente: 5.65685 → '5.657'; 12000 → '12000'"""
    decimals = max(0, 3 - math.floor(math.log10(abs(value))))
    text = f"{value:.{decimals}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def warnings(structure: Structure) -> list[str]:
    """Las cotas escritas que no cuadran con la escala."""
    if not structure.scale:
        return []
    from sextant.modules.units import parse_unit

    factor, unit = read_scale(structure.scale)
    found = []
    for e in structure.elements:
        written = length_written(e.text) if e.kind == "dimension" and e.text else None
        if written is None:
            continue
        real = (drawn_length(e) * factor * parse_unit(unit)).to("m").magnitude
        if abs(real - written[0]) > max(written[1], real * 1e-3):
            found.append(tr("{}: dice {}, pero con la escala {} mide {} {}", describe(e), written[2],
                            structure.scale.strip(), _four_digits(drawn_length(e) * factor), unit))
    return found


# --- Revisión ---

def check(structure: Structure) -> None:
    """Lanza un ValueError si hay algo mal puesto. Dice qué elemento es y por qué no vale."""
    if not structure.elements:
        raise ValueError(tr("La estructura está vacía"))
    if structure.notation not in NOTATIONS:
        raise ValueError(tr("La notación «{}» no existe: es xz o xy", structure.notation))
    if structure.scale:
        read_scale(structure.scale)
    for element in structure.elements:
        _check_element(element)
    if not members(structure):
        raise ValueError(tr("La estructura no tiene ninguna barra"))
    _check_members(structure)
    _check_repeated(structure)
    for element in structure.elements:
        if isinstance(element, Mark):
            _check_mark_place(element, structure)
        elif element.kind == "distributed load":
            _check_load_place(element, structure)
        elif element.kind == "dimension" and not element.text and not structure.scale:
            raise ValueError(tr("{}: no tiene texto. Escríbelo, o ponle una escala al dibujo", describe(element)))


def _check_element(element: Span | Mark) -> None:
    """Lo que se puede revisar de un elemento sin mirar los demás."""
    kind = KINDS.get(element.kind)
    if kind is None or not isinstance(element, kind.shape):
        raise ValueError(tr("No hay ningún elemento de tipo «{}»", element.kind))
    who = describe(element)
    points = (element.at,) if isinstance(element, Mark) else (element.start, element.end)
    numbers = [n for point in points for n in point] + [v for v in element if isinstance(v, (int, float))]
    if not all(math.isfinite(n) and abs(n) <= LIMIT for n in numbers):
        raise ValueError(tr("{}: tiene un número que no vale", who))
    if element.kind == "node":
        if not LETTER.fullmatch(element.text):
            raise ValueError(tr("{}: el nombre de un nudo son letras y números sin tilde, como A, B1 o A'", who))
    elif element.text:
        try:
            _check_text(element.text)
        except ValueError as error:
            raise ValueError(tr("{}: {}", who, error)) from None
    if isinstance(element, Mark):
        if element.kind == "angle" and not 1 <= abs(element.sweep) <= 360:
            raise ValueError(tr("{}: abarca entre 1° y 360°", who))
        return
    length = drawn_length(element) if element.kind == "dimension" else distance(element.start, element.end)
    if length < SHORTEST:
        raise ValueError(tr("{}: mide menos de {} cm", who, SHORTEST))
    options = {"distributed load": LOADS, "dimension": DIMENSIONS}.get(element.kind, ("normal",))
    if element.direction not in options:
        raise ValueError(tr("{}: la dirección «{}» no vale: {}", who, element.direction, ", ".join(options)))
    if element.kind in ARCHES:
        _check_arch(element, who)
    if element.kind == "distributed load":
        if not (0 <= element.q1 <= 1 and 0 <= element.q2 <= 1 and element.q1 + element.q2 > 0):
            raise ValueError(tr("{}: la intensidad va de 0 a 1 en cada extremo, y no puede ser 0 en los dos", who))
        if not 0.3 <= element.height <= 5:
            raise ValueError(tr("{}: el alto de la carga va de 0.3 a 5 cm", who))


def _check_text(text: str) -> None:
    """Lanza un ValueError si un texto o una de sus unidades no se entienden."""
    from sextant.modules.units import parse_unit

    for what, written in read_text(text)[0]:
        if what == "unit":
            try:
                parse_unit(written)
            except Exception:
                raise ValueError(tr("no conozco la unidad [{}]", written)) from None


def _check_arch(arch: Span, who: str) -> None:
    if arch.kind == "parabolic arch" and abs(arch.start[1] - arch.end[1]) > 1e-6:
        raise ValueError(tr("{}: sus dos extremos tienen que estar a la misma altura. El arco parabólico es "
                            "simétrico, con la clave en el centro", who))
    if abs(arch.rise) < 0.1:
        raise ValueError(tr("{}: la flecha tiene que ser de 0.1 cm o más. Con menos, es una barra", who))
    if abs(arch.rise) > 5 * distance(arch.start, arch.end):
        raise ValueError(tr("{}: la flecha es demasiado grande para sus extremos", who))


def _check_members(structure: Structure) -> None:
    """Ninguna barra encima de otra."""
    straight = [m for m in members(structure) if m.kind not in ARCHES]
    for number, a in enumerate(straight):
        for b in straight[:number]:
            shared = [p for p in (a.start, a.end) if touches(p, b)] + [p for p in (b.start, b.end) if touches(p, a)]
            if any(distance(p, q) > 2 * TOUCH for p in shared for q in shared):
                raise ValueError(tr("{}: está encima de otra, {}", describe(a), describe(b)))
    curved = [m for m in members(structure) if m.kind in ARCHES]
    for number, a in enumerate(curved):
        for b in curved[:number]:
            if all(touches(p, b) for p in path(a, 8)):
                raise ValueError(tr("{}: está encima de otra, {}", describe(a), describe(b)))


def _check_repeated(structure: Structure) -> None:
    """Un solo apoyo, una sola rótula y una sola letra en cada punto, y ninguna letra dos veces."""
    marks = [e for e in structure.elements if isinstance(e, Mark)]
    for what in ("support", "hinge", "node"):
        group = [e for e in marks if what in (e.kind, KINDS[e.kind].role)]
        for number, a in enumerate(group):
            for b in group[:number]:
                if same(a.at, b.at):
                    raise ValueError(tr("{}: en ese punto ya hay otro, {}", describe(a), describe(b)))
                if what == "node" and a.text == b.text:
                    raise ValueError(tr("{}: la letra ya está puesta en {}", describe(a), point_text(b.at)))


def _check_mark_place(mark: Mark, structure: Structure) -> None:
    """Cada cosa, en una barra. Las letras y los ángulos pueden ir donde se quiera."""
    if mark.kind in ("node", "angle"):
        return
    who, on = describe(mark), [m for m in members(structure) if touches(mark.at, m)]
    if not on:
        raise ValueError({
            "hinge": tr("{}: está en el aire, no toca ninguna barra", who),
            "support": tr("{}: está suelto, no toca ninguna barra", who),
        }.get(mark.kind if mark.kind == "hinge" else KINDS[mark.kind].role, tr("{}: no toca ninguna barra", who)))
    ending = ends_at(mark.at, structure)
    if mark.kind == "hinge":
        held = any(KINDS[e.kind].role == "support" and same(e.at, mark.at) for e in structure.elements)
        if len(on) == 1 and ending and not held:
            raise ValueError(tr("{}: está en el aire, en el extremo libre de {}. Una rótula une dos barras",
                                who, describe(on[0])))
    elif all(m.kind == "tie" for m in on) and not ending:
        raise ValueError(tr("{}: un tirante solo se carga o se apoya en sus extremos", who))


def _check_load_place(load: Span, structure: Structure) -> None:
    """Una carga repartida tiene que tener barra debajo de punta a punta."""
    who = describe(load)
    bars = [m for m in members(structure) if m.kind != "tie"]
    points = [along(load.start, load.end, k / 24) for k in range(25)]
    if load.direction == "projected":
        if abs(load.start[0] - load.end[0]) < SHORTEST:
            raise ValueError(tr("{}: en proyección horizontal, sus extremos no pueden estar en la misma vertical", who))
        covered = [(min(x for x, _ in path(m)), max(x for x, _ in path(m))) for m in bars]
        under = [any(low - TOUCH <= x <= high + TOUCH for low, high in covered) for x, _ in points]
        if not any(touches(load.start, m) for m in bars) or not any(touches(load.end, m) for m in bars):
            under = [False]
    else:
        under = [any(touches(p, m) for m in bars if m.kind == "bar") for p in points]
        if not all(under) and any(touches(load.start, m) and touches(load.end, m) for m in bars if m.kind in ARCHES):
            raise ValueError(tr("{}: sobre un arco, la carga va en proyección horizontal", who))
    if not any(under):
        raise ValueError(tr("{}: no toca ninguna barra", who))
    if not all(under):
        raise ValueError(tr("{}: se sale de la barra", who))
    if load.direction == "vertical" and abs(load.start[0] - load.end[0]) < SHORTEST:
        raise ValueError(tr("{}: una carga vertical no cabe a lo largo de una barra vertical", who))


# --- Las cotas que faltan ---

def dimensions(structure: Structure) -> list[Span]:
    """Las cotas que le faltan a una estructura: una fila debajo y otra a la derecha, sin repetir ninguna.

    Van de un punto importante al siguiente. Con escala salen sin texto, que es como se pide su número;
    sin ella, con una letra: L si todas miden lo mismo y L_1, L_2... si no.
    """
    check(structure)
    points = [p for m in members(structure) for p in (m.start, m.end, *([crown(m)] if m.kind in ARCHES else []))]
    points += [e.at for e in structure.elements if isinstance(e, Mark) and e.kind not in ("node", "angle")]
    points += [p for e in structure.elements if e.kind == "distributed load" for p in (e.start, e.end)]
    written = [e for e in structure.elements if e.kind == "dimension"]
    found = []
    for axis, name in enumerate("xy"):
        rows: dict[float, Point] = {}
        for p in points:                       # de cada vertical, el punto más bajo; de cada horizontal, el de más a la derecha
            key = next((k for k in rows if abs(k - p[axis]) <= TOUCH), p[axis])
            best = rows.get(key, p)
            rows[key] = min(p, best, key=lambda q: q[1]) if axis == 0 else max(p, best, key=lambda q: q[0])
        ordered = [rows[key] for key in sorted(rows)]
        taken = [sorted((d.start[axis], d.end[axis])) for d in written if abs(d.start[axis] - d.end[axis]) > TOUCH
                 and (d.direction == name or d.direction == "normal" and abs(d.start[1 - axis] - d.end[1 - axis]) <= TOUCH)]
        found += [Span("dimension", a, b, direction=name) for a, b in zip(ordered, ordered[1:])
                  if b[axis] - a[axis] >= SHORTEST
                  and not any(abs(a[axis] - low) <= TOUCH and abs(b[axis] - high) <= TOUCH for low, high in taken)]
    if structure.scale:
        return found
    sizes = sorted({round(drawn_length(d), 2) for d in found})
    names = {size: "L" if len(sizes) == 1 else f"L_{number}" for number, size in enumerate(sizes, 1)}
    return [d._replace(text=names[round(drawn_length(d), 2)]) for d in found]
