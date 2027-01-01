"""Una viga recta del editor de estructuras, escrita en la Hoja como viga(...), para resolverla allí.

    q = 6 [kN/m]
    v = viga(7 [m], apoyo(0 [m]), apoyo(5 [m]), repartida(q, 0 [m], 3 [m]))

Van los datos con su nombre, y no solo los números: así se cambia uno y se recalcula. Las distancias
salen de las cotas escritas y, donde no las hay, de la escala. Una letra sin número va como letra, con
una línea para darle su valor. Lo que viga(...) no sabe resolver es un ValueError que dice por qué.
"""

import keyword
import math
import unicodedata
from collections import Counter
from collections.abc import Callable
from decimal import Decimal

from sextant.i18n import tr
from sextant.names import shown_name
from sextant.sheet import FreeNames, evaluate_sheet
from sextant.structures import KINDS, TOUCH, Mark, Span, Structure, check, describe, members, read_scale, read_text, same, warnings

UNITS = {"force": "kN", "weight": "kN", "distributed load": "kN/m", "moment": "kN·m", "dimension": "m"}
OTHER_ORDER = tr("Las cotas no cuadran con el dibujo: con ellas, las cosas quedan en otro orden")
Tokens = list[tuple[str, str]]          # un texto en trozos: [('number', '6'), ('unit', 'kN/m')]


def sheet_lines(structure: Structure, sheet: str = "") -> tuple[str, list[str]]:
    """(las líneas que se añaden a la hoja `sheet`, las letras a las que les falta su valor)"""
    check(structure)
    for warning in warnings(structure):
        raise ValueError(warning)
    left, right = _ends(structure)
    _check_marks(structure, left, right)
    values, known = _read_values(structure)
    written, used = _writer(values, known, sheet)
    place = _places(structure, left, values, written)
    beam = [place(right, tr("No se sabe cuánto mide la viga: falta una cota, o la escala del dibujo"))]
    beam += _supports(structure, left, right, place) + _loads(structure, left, right, place, lambda e: written(values[e]))
    data = [f"{used[name]} = {_code(known[name], used)}" for name in used if name in known]
    missing = [name for name in used if name not in known]
    result = FreeNames(sheet, set(used.values())).new("v")
    call = f"{result} = {shown_name('viga')}({', '.join(beam)})"

    _check_values(left, values, known)
    if missing:
        _check_drawn(structure, left, right)
    else:
        for line in evaluate_sheet("\n".join([*data, call]))[0]:
            if line.error:
                raise ValueError(line.error)
    lines = [f"// {text}" for text in _comments(structure, beam)]
    if missing:
        lines.append("// " + tr("Falta dar valor a estas letras: borra las dos barras y escribe su número"))
        lines += [f"// {used[name]} = {_unit_of(name, values)}".rstrip() for name in missing]
    return "\n".join([*lines, *data, call]) + "\n", [used[name] for name in missing]


def _writer(values: dict, known: dict[str, Tokens], sheet: str = "") -> tuple[Callable[[Tokens], str], dict[str, str]]:
    """(una función que escribe una fórmula del dibujo como en la Hoja, {letra que ha salido: su nombre en la hoja})"""
    letters = {name for tokens in [*values.values(), *known.values()] for what, name in tokens if what == "name"}
    names, used = FreeNames(sheet, {_plain(name) for name in letters}), {}

    def written(tokens: Tokens) -> str:
        for what, name in tokens:
            if what == "name" and name not in used:
                written(known.get(name, []))        # antes, las letras de las que depende
                used[name] = names.new(_plain(name), True)
        return _code(tokens, used)

    return written, used


# --- ¿Es una viga recta? ---

def _ends(structure: Structure) -> tuple[float, float]:
    """La x de los dos extremos de la viga. ValueError si no es una sola viga recta y horizontal."""
    only = tr("a la Hoja solo va una viga recta y horizontal")
    bars = members(structure)
    for bar in bars:
        if bar.kind != "bar" or abs(bar.start[1] - bar.end[1]) > TOUCH:
            raise ValueError(tr("{}: {}", describe(bar), only))
    bars = sorted(bars, key=lambda bar: min(bar.start[0], bar.end[0]))
    for one, two in zip(bars, bars[1:]):
        if not any(same(p, q) for p in (one.start, one.end) for q in (two.start, two.end)):
            raise ValueError(tr("{}: está separada de la otra barra; {}", describe(two), only))
    xs = [x for bar in bars for x, _ in (bar.start, bar.end)]
    return min(xs), max(xs)


def _marks(structure: Structure, *kinds: str) -> list[Mark]:
    """Los elementos de esos tipos o papeles, de izquierda a derecha."""
    return sorted((e for e in structure.elements if isinstance(e, Mark) and (e.kind in kinds or KINDS[e.kind].role in kinds)),
                  key=lambda e: e.at[0])


def _check_marks(structure: Structure, left: float, right: float) -> None:
    """Lo que viga(...) no admite, dicho con el nombre que tiene en el dibujo."""
    supports = _marks(structure, "support")
    if not supports:
        raise ValueError(tr("la viga no tiene apoyos"))
    if not any(KINDS[e.kind].role == "load" for e in structure.elements):
        raise ValueError(tr("la viga no tiene cargas"))
    for e in supports:
        if e.kind == "roller support" and abs((e.angle + 90) % 180 - 90) > 0.01:
            raise ValueError(tr("{}: está girado, y a la Hoja solo van los apoyos móviles que sujetan en vertical", describe(e)))
        if e.kind == "fixed support" and not _is_end(e, left, right):
            raise ValueError(tr("{}: a la Hoja solo va un empotramiento en un extremo de la viga", describe(e)))
    for hinge in _marks(structure, "hinge"):
        for moment in _marks(structure, "moment"):
            if same(hinge.at, moment.at):
                raise ValueError(tr("{}: está justo en una rótula. Ponlo un poco a un lado, para que se sepa cuál de los "
                                    "dos trozos lo lleva", describe(moment)))


def _is_end(mark: Mark, left: float, right: float) -> bool:
    return min(abs(mark.at[0] - left), abs(mark.at[0] - right)) <= TOUCH


# --- Los textos del dibujo ---

def _read_values(structure: Structure) -> tuple[dict, dict[str, Tokens]]:
    """({carga o cota: su valor}, {letra: lo que vale}). 'q = 6 [kN/m]' da el valor q, y que q son 6 kN/m."""
    texts = {e: read_text(e.text)[0] for e in structure.elements
             if KINDS[e.kind].role == "load" or e.kind == "dimension" and e.text and _is_horizontal(e)}
    alone = {name for tokens in texts.values() for what, name in tokens if what == "name"}
    values, known = {}, {}
    for e, tokens in texts.items():
        parts: list[Tokens] = [[]]
        for token in tokens:
            if token == ("sign", "="):
                parts.append([])
            else:
                parts[-1] += _split(token, alone)
        if not all(parts):
            raise ValueError(tr("{}: falta su valor, o una letra", describe(e)))
        first, value = parts[0], parts[-1]
        for (one, a), (two, b) in zip(value, value[1:]):
            if one == two == "number":
                raise ValueError(tr("{}: el número va seguido, sin espacios: {}{}", describe(e), a, b))
        values[e] = value
        if len(parts) == 1:
            continue
        name = first[-1][1]
        if [what for what, _ in first] == ["number", "name"]:      # 2a = 5 [m]: a vale la mitad
            value = [*(value if len(value) <= 2 else [("sign", "("), *value, ("sign", ")")]), ("sign", "/"), first[0]]
        elif [what for what, _ in first] != ["name"]:              # L/2 = 5 [m]: solo se usa el número
            continue
        if known.setdefault(name, value) != value:
            raise ValueError(tr("{}: la letra {} ya tiene otro valor en el dibujo", describe(e), name))
        values[e] = first
    _check_circles(known)
    return values, known


def _check_circles(known: dict[str, Tokens]) -> None:
    """Ninguna letra puede depender de sí misma: a = 2b y b = 3a."""
    def follow(name: str, before: tuple[str, ...]) -> None:
        if name in before:
            raise ValueError(tr("La letra {} depende de sí misma", name))
        for what, other in known.get(name, []):
            if what == "name":
                follow(other, (*before, name))

    for name in known:
        follow(name, ())


def _split(token: tuple[str, str], alone: set[str]) -> Tokens:
    """qL es q por L si las dos letras salen también por separado en el dibujo."""
    what, name = token
    if what == "name" and len(name) > 1 and all(letter in alone for letter in name):
        return [("name", letter) for letter in name]
    return [token]


def _plain(name: str) -> str:
    """Una letra del dibujo, como nombre de la Hoja: P' → P_p"""
    plain = unicodedata.normalize("NFKC", name.rstrip("'")) + ("_" + "p" * name.count("'") if "'" in name else "")
    return plain + "_" if keyword.iskeyword(plain) else plain


def _code(tokens: Tokens, used: dict[str, str]) -> str:
    """[('number', '2'), ('name', 'a')] → '2*a'"""
    pieces: Tokens = []
    for what, piece in tokens:
        if what == "unit" and pieces and pieces[-1][0] == "number":
            pieces[-1] = "amount", f"{pieces[-1][1]} [{piece}]"
        else:
            pieces.append((what, piece))
    text, before = "", ""
    for what, piece in pieces:
        if (what in ("number", "name", "amount") or piece == "(") and (before in ("number", "name", "amount", "unit", ")")):
            text += "*"
        if what == "amount" and len(pieces) > 1:       # en la Hoja, la unidad del final es la de toda la línea: a + (1 [m])
            text += f"({piece})"
        elif what == "unit":
            text += f" [{piece}]"
        else:
            text += used.get(piece, piece) if what == "name" else {"·": "*", "−": "-"}.get(piece, piece)
        before = piece if what == "sign" else what
    return text


def _times(factor: float, value: str) -> str:
    """-1 por '6 [kN]' → '-6 [kN]'; 0.4 por 'q' → '0.4*q'; 0.5 por 'q + p' → '0.5*(q + p)'"""
    if factor == 0:
        return "0"
    number = value.partition(" [")[0].replace(".", "", 1).isdigit()
    if factor == 1 or factor == -1 and (value.isidentifier() or number):
        return "-" * (factor < 0) + value
    sign = "-" if factor == -1 else f"{factor:.6g}*"
    return sign + (value if value.isidentifier() else f"({value})")


# --- Las distancias ---

def _is_horizontal(cota: Span) -> bool:
    """True si la cota mide una distancia a lo largo de la viga."""
    return abs(cota.start[0] - cota.end[0]) > TOUCH and (
        cota.direction == "x" or cota.direction == "normal" and abs(cota.start[1] - cota.end[1]) <= TOUCH)


def _steps(values: dict) -> list[tuple[float, float, int, Span]]:
    """Por dónde se puede ir de una x a otra: (desde, hasta, +1 o -1, cota)"""
    found = []
    for e in values:
        if e.kind == "dimension":
            a, b = sorted((e.start[0], e.end[0]))
            found += [(a, b, 1, e), (b, a, -1, e)]
    return found


def _routes(left: float, values: dict) -> list[tuple[float, list[tuple[int, Span]]]]:
    """[(x, las cotas que hay que sumar o restar para llegar a ella desde el extremo izquierdo)], con las menos posibles."""
    steps = _steps(values)
    routes = [(left, [])]
    for x, route in routes:             # crece mientras se recorre: primero, a lo que se llega con menos cotas
        for a, b, sign, cota in steps:
            if abs(a - x) <= TOUCH and not any(abs(b - there) <= TOUCH for there, _ in routes):
                routes.append((b, [*route, (sign, cota)]))
    return routes


def _places(structure: Structure, left: float, values: dict, written: Callable) -> Callable[[float, str], str]:
    """Una función que escribe a qué distancia del extremo izquierdo está una x; si no se sabe, ValueError con su texto."""
    routes = _routes(left, values)

    def place(x: float, unknown: str) -> str:
        if abs(x - left) <= TOUCH:
            return "0 [m]"
        route = next((route for there, route in routes if abs(there - x) <= TOUCH), None)
        if route is not None:
            text = _sum([(sign, values[cota], written) for sign, cota in route])
            if not text:                # L - L: dos puntos distintos del dibujo, en el mismo sitio
                raise ValueError(OTHER_ORDER)
            return text
        if not structure.scale:
            raise ValueError(unknown)
        factor, unit = read_scale(structure.scale)
        return f"{(x - left) * factor:.6g} [{unit}]"

    return place


def _sum(pieces: list[tuple[int, Tokens, Callable]]) -> str:
    """Suma de distancias: 3 [m], 1 [m] y a → '4 [m] + a'"""
    numbers, letters = Counter(), Counter()
    for sign, tokens, written in pieces:
        if [what for what, _ in tokens] == ["number", "unit"]:
            numbers[tokens[1][1]] += sign * Decimal(tokens[0][1])
        else:
            letters[written(tokens)] += sign
    terms = [(number, f"{abs(number):f} [{unit}]") for unit, number in numbers.items() if number]
    terms += [(count, _times(abs(count), text if abs(count) > 1 or not set(text) & set("+-") else f"({text})"))
              for text, count in letters.items() if count]
    terms.sort(key=lambda term: term[0] < 0)
    text = "".join((" - " if number < 0 else " + ") + term for number, term in terms)
    return text[3:] if text.startswith(" + ") else text.strip()


# --- Los datos de viga(...) ---

def _far(e: Span | Mark) -> str:
    return tr("No se sabe a qué distancia del extremo izquierdo está {}: falta una cota, o la escala del dibujo", describe(e))


def _supports(structure: Structure, left: float, right: float, place: Callable) -> list[str]:
    """Los apoyos y las rótulas: apoyo(0 [m]), empotrado(5 [m])..."""
    found, pinned = [], _pinned(structure, left, right)
    supports = _marks(structure, "support")
    usual = [k == 0 and None not in pinned for k in range(len(pinned))]       # lo que viga(...) supone si no se le dice nada
    for e, fixed in zip(supports, pinned):
        x = place(e.at[0], _far(e))
        if fixed is None:
            found.append(f"{shown_name('empotrado')}({x})")
            continue
        option = ""
        if pinned != usual and (fixed or not any(pinned) and None not in pinned):
            option = f", {shown_name('pinned')}={fixed}"
        found.append(f"{shown_name('apoyo')}({x}{option})")
    return found + [f"{shown_name('rotula')}({place(e.at[0], _far(e))})" for e in _marks(structure, "hinge") if not _is_end(e, left, right)]


def _pinned(structure: Structure, left: float, right: float) -> list[bool | None]:
    """De cada apoyo: True si es fijo, False si es móvil y None si es un empotramiento."""
    hinges = _marks(structure, "hinge")
    # Un empotramiento con una rótula en el mismo punto deja girar: es un apoyo fijo.
    return [None if e.kind == "fixed support" and not any(same(e.at, h.at) for h in hinges) else e.kind != "roller support"
            for e in _marks(structure, "support")]


def _loads(structure: Structure, left: float, right: float, place: Callable, value: Callable) -> list[str]:
    """Las cargas, de izquierda a derecha: repartida(q, 0 [m], 3 [m]), carga(P, 4 [m], angulo=30)..."""
    found = []
    for e in sorted((e for e in structure.elements if KINDS[e.kind].role == "load"),
                    key=lambda e: e.at[0] if isinstance(e, Mark) else min(e.start[0], e.end[0])):
        if e.kind == "distributed load":
            a, b, q1, q2 = _intensities(e)
            largest = max(abs(q1), abs(q2))             # el texto dice lo que vale donde es más grande
            where = "" if a - left <= TOUCH and right - b <= TOUCH else f", {place(a, _far(e))}, {place(b, _far(e))}"
            end = "" if q1 == q2 else f", q2={_times(q2 / largest, value(e))}"
            found.append(f"{shown_name('repartida')}({_times(q1 / largest, value(e))}{where}{end})")
        elif e.kind == "moment":
            found.append(f"{shown_name('momento')}({_times(1 if e.clockwise else -1, value(e))}, {place(e.at[0], _far(e))})")
        else:
            sign, angle = _slope(e)
            tilt = f", {shown_name('angle')}={angle:.6g}" if angle else ""
            found.append(f"{shown_name('carga')}({_times(sign, value(e))}, {place(e.at[0], _far(e))}{tilt})")
    return found


def _intensities(load: Span) -> tuple[float, float, float, float]:
    """(x izquierda, x derecha, intensidad en cada una), positiva hacia abajo."""
    rightwards = load.start[0] < load.end[0]
    # Perpendicular, la carga está a la izquierda de inicio → fin: dibujada hacia la izquierda, empuja desde abajo.
    down = load.flipped != (rightwards or load.direction != "normal")
    sign = 1 if down else -1
    ends = [(load.start[0], sign * load.q1), (load.end[0], sign * load.q2)]
    (a, q1), (b, q2) = ends if rightwards else ends[::-1]
    return a, b, q1, q2


def _slope(force: Mark) -> tuple[int, float]:
    """(signo, grados desde la vertical hacia la derecha) de una fuerza; con signo menos, hacia arriba."""
    angle = 0 if force.kind == "weight" else round((force.angle + 90 + 180) % 360 - 180, 6)
    if abs(angle) <= 90:
        return 1, angle
    return -1, angle - math.copysign(180, angle)


# --- Comprobaciones ---

def _check_values(left: float, values: dict, known: dict[str, Tokens]) -> None:
    """Cada valor con número lleva su unidad, y las cotas no se contradicen, tampoco las que no hacen falta."""
    written, used = _writer(values, known)
    formulas = [written(tokens) for tokens in values.values()]
    data = [f"{used[name]} = {_code(known[name], used)}" for name in used if name in known]
    lines = evaluate_sheet("\n".join([*data, *formulas]))[0][len(data):]
    sizes = {}
    for e, line in zip(values, lines):
        if line.error:                  # le falta el valor de alguna letra
            continue
        try:
            sizes[e] = line.value.to(UNITS[e.kind].replace("·", "*")).magnitude
        except Exception:
            raise ValueError(tr("{}: su valor lleva una unidad como [{}]", describe(e), UNITS[e.kind])) from None
    reached = sorted((x, sum(sign * sizes[cota] for sign, cota in route))
                     for x, route in _routes(left, {e: values[e] for e in sizes}))
    at = lambda x: next((size for there, size in reached if abs(there - x) <= TOUCH), None)
    for cota in (e for e in sizes if e.kind == "dimension"):
        a, b = sorted((cota.start[0], cota.end[0]))
        if at(a) is not None and abs(at(b) - at(a) - sizes[cota]) > 0.005 * abs(sizes[cota]):
            raise ValueError(tr("{}: no cuadra con las demás cotas", describe(cota)))
    if any(one >= two for (_, one), (_, two) in zip(reached, reached[1:])):
        raise ValueError(OTHER_ORDER)


def _check_drawn(structure: Structure, left: float, right: float) -> None:
    """Sin todos los números no se puede resolver: se mira si la viga se sujeta con las medidas del dibujo."""
    place = lambda x, unknown: f"{x - left:.6g} [m]"
    beam = [place(right, ""), *_supports(structure, left, right, place),
            *_loads(structure, left, right, place, lambda e: f"1 [{UNITS[e.kind]}]")]
    line = evaluate_sheet(f"{shown_name('viga')}({', '.join(beam)})")[0][0]
    if line.error:
        raise ValueError(line.error)


# --- Lo que se explica en la hoja ---

def _comments(structure: Structure, beam: list[str]) -> list[str]:
    """Las letras de los apoyos, si en el dibujo son otras, y qué significa el signo menos."""
    found = [tr("Viga del editor de estructuras")]
    letters = {e.at: e.text for e in _marks(structure, "node")}
    pairs = []
    for k, e in enumerate(_marks(structure, "support")):
        drawn = next((text for at, text in letters.items() if same(at, e.at)), None)
        name = chr(ord("A") + k) if k < 26 else f"A{k - 25}"
        if drawn and drawn != name:
            pairs.append(tr("{} es {} en el dibujo", name, drawn))
    if pairs:
        found.append(tr("Las letras de los apoyos van por orden: {}", ", ".join(pairs)))
    if any("(-" in text or "=-" in text for text in beam):
        found.append(tr("Con signo menos, lo que va hacia arriba o en sentido antihorario"))
    return found


def _unit_of(name: str, values: dict) -> str:
    """La unidad que se espera de una letra que va sola en una carga o en una cota: ' [m]'"""
    for e, tokens in values.items():
        if [piece for what, piece in tokens if what == "name"] == [name] and {what for what, _ in tokens} <= {"name", "number"}:
            return f" [{UNITS[e.kind]}]"
    return ""
