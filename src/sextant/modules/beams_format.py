"""Cómo se muestra una viga: sus valores, los pasos y, en LaTeX, el dibujo con los apoyos y las cargas.

Los pasos se escriben una sola vez: Style dice cómo se pone cada trozo, en la pantalla o en LaTeX.
"""

import math
import re
import unicodedata
from collections.abc import Callable
from types import SimpleNamespace
from typing import NamedTuple

from sextant.format import columns, number, unit_label
from sextant.i18n import tr
from sextant.modules import beams
from sextant.modules.beams import at, balance, couple_label, largest, merged, release, sides, turning_points
from sextant.modules.sections_format import _factor, _power
from sextant.modules.units import Q_

WIDTH = 84            # columnas de los pasos en la pantalla
UP_NOTE = tr("v, positiva hacia arriba, y el giro, en sentido antihorario: EI·v″ = M")
DOWN_NOTE = tr("v, positiva hacia abajo, y el giro, en sentido horario: EI·v″ = −M")


# --- Palabras y números ---

def _label(unit: str) -> str:
    return unit_label(Q_(1, unit).units).replace("⋅", "·")


def _units(r: SimpleNamespace) -> SimpleNamespace:
    """Las unidades de la viga, ya escritas: 'kN', 'm', 'kN·m', 'kN/m'."""
    d = r.data
    return SimpleNamespace(F=_label(d.force), L=_label(d.unit), M=couple_label(d), q=_label(f"{d.force}/{d.unit}"))


def _text(value: float) -> str:
    """Un número con el signo menos de imprenta y sin el ruido de las cuentas: '−2.5', '3.8532·10⁶'."""
    value = float(value)
    n = _factor(value) if abs(value) >= 1e5 or 0 < abs(value) < 1e-5 else 0
    return f"{number(value / 10**n)}{f'·{_power(n)}' if n else ''}".replace("-", "−")


def _where(r: SimpleNamespace, x: float) -> str:
    """'en A' si hay un apoyo; si no, 'en x = 4 m'."""
    d = r.data
    name = next((s.name for s in d.supports if abs(float(s.x) - x) <= 1e-9 * float(d.L)), None)
    return tr("en {}", name) if name else tr("en x = {}", f"{number(x)} {_label(d.unit)}")


def _up(v: float) -> str:
    """El sentido de una flecha, según el signo que dice beams.UPWARD."""
    return tr("hacia arriba") if v * beams.UPWARD > 0 else tr("hacia abajo")


def _turn(slope: float) -> str:
    return tr("en sentido antihorario") if slope * beams.UPWARD > 0 else tr("en sentido horario")


def _sign_note() -> str:
    return UP_NOTE if beams.UPWARD > 0 else DOWN_NOTE


def load_text(r: SimpleNamespace, l: SimpleNamespace) -> str:
    """'20 kN en x = 4 m', '5 kN/m en toda la viga', '12 kN·m horario en B'"""
    u = _units(r)
    if l.kind == "load":
        text = f"{_text(abs(l.P))} {u.F}{' ' + tr('hacia arriba') if l.P < 0 else ''} {_where(r, float(l.x))}"
        return tr("{}, a {}° de la vertical", text, _text(l.angle)) if l.angle else text
    if l.kind == "moment":
        way = tr("horario") if l.M > 0 else tr("antihorario")
        return f"{_text(abs(l.M))} {u.M} {way} {_where(r, float(l.x))}"
    size = f"{_text(l.q)} {u.q}" if l.q == l.q2 else tr("de {} a {}", _text(l.q), f"{_text(l.q2)} {u.q}")
    if l.a == 0 and l.b == r.data.L:
        return tr("{} en toda la viga", size)
    return tr("{} entre x = {} y {}", size, number(float(l.a)), f"{number(float(l.b))} {u.L}")


def _kind(r: SimpleNamespace) -> str:
    """'isostática' o 'hiperestática de grado 2'"""
    grade = r.surplus + r.across
    if not grade:
        return tr("isostática")
    text = tr("hiperestática de grado {}", grade)
    return tr("{} ({} en horizontal)", text, r.across) if r.across else text


def _title(r: SimpleNamespace) -> str:
    u = _units(r)
    return tr("viga de {}, {}", f"{_text(r.data.L)} {u.L}", _kind(r))


def _peak(r: SimpleNamespace, value: float) -> str:
    return tr("tracciona abajo") if value > 0 else tr("tracciona arriba")


# --- Los valores ---

def _values(r: SimpleNamespace) -> list[list[str]]:
    """[(nombre, valor, explicación)]"""
    u, d, rows = _units(r), r.data, []
    for s in d.supports:
        R = getattr(r, f"R{s.name}").magnitude
        rows.append([f"R_{s.name}", f"{_text(R)} {u.F}", _arrow(R, tr("hacia arriba"), tr("hacia abajo"))])
        if hasattr(r, f"H{s.name}"):
            H = getattr(r, f"H{s.name}").magnitude
            rows.append([f"H_{s.name}", f"{_text(H)} {u.F}", _arrow(H, tr("hacia la derecha"), tr("hacia la izquierda"))])
        if s.fixed:
            M = getattr(r, f"M{s.name}").magnitude
            clockwise = M if s.x == 0 else -M
            rows.append([f"M_{s.name}", f"{_text(M)} {u.M}", tr("{}; el empotramiento hace un momento {}", _peak(r, M),
                                                              tr("horario") if clockwise > 0 else tr("antihorario")) if M else ""])
    for sign, name in ((1, tr("M máx +")), (-1, tr("M máx −"))):
        x, M = largest(r.points["M"], sign)
        if M:
            rows.append([name, f"{_text(M)} {u.M}", f"{_where(r, x)}, {_peak(r, M)}"])
    if r.Vmax.magnitude:
        rows.append([tr("V máx"), f"{_text(r.Vmax.magnitude)} {u.F}", _where(r, r.xVmax.magnitude)])
    if r.Nmax.magnitude:
        rows.append([tr("N máx"), f"{_text(r.Nmax.magnitude)} {u.F}", tr("tracción") if r.Nmax.magnitude > 0 else tr("compresión")])
    if r.sec is not None:
        x, stress, side, *_ = r.worst
        rows.append([tr("σ máx"), _stress(r.sigma), tr("{}, {} ({})", _where(r, x), side, tr("tracción") if stress > 0 else tr("compresión"))])
        rows.append([tr("τ máx"), _stress(r.tau), _cut_place(r)])
        for (one, two, cut), flow in zip(r.joints, getattr(r, "flows", ())):
            rows.append(["f", f"{_text(flow.magnitude)} N/mm", tr("unión de las piezas {} y {}", one, two)])
    if hasattr(r, "eta"):
        rows.append(["η", _text(r.eta), _verdict(r)])
    if r.sec is not None:
        from sextant.modules.stresses_format import place_text, verdict

        m = r.worst_point
        rows.append([tr("σ_VM máx"), _stress(m.sigma_vm), place_text(m.point)])
        if hasattr(m, "eta_vm"):
            rows.append(["η_VM", _text(m.eta_vm), verdict(m, m.sigma_vm)])
    if r.elastic:
        v = r.deflection.magnitude
        if v:
            span = f"L/{number(round(float(Q_(float(d.L), d.unit).to('mm').magnitude) / abs(v)))}"
            rows.append([tr("flecha"), f"{_text(abs(v))} mm", f"{_up(v)}, {_where(r, r.xdeflection.magnitude)} ({span})"])
        x, slope = largest(r.points["slope"])
        if slope:
            slope /= r.EI.magnitude
            rows.append([tr("giro"), f"{_text(abs(slope))} rad", f"{_turn(slope)}, {_where(r, x)}"])
    return rows


def _arrow(value: float, positive: str, negative: str) -> str:
    return positive if value > 0 else negative if value < 0 else ""


def _stress(q) -> str:
    return f"{_text(q.to('MPa').magnitude)} MPa"


def _cut_place(r: SimpleNamespace) -> str:
    where = tr("en el eje neutro") if r.cut.neutral else tr("a {} de arriba", _size(r.cut.at))
    return tr("con V máx, {}", where)


def _verdict(r: SimpleNamespace) -> str:
    limit = f"σ_e = {_stress(r.sigma_e)}"
    if r.gamma_M is None:
        return tr("frente a {}", limit)
    fits = r.sigma <= r.sigma_adm
    return tr("{} y γ_M = {}: {}", limit, number(r.gamma_M), tr("cumple") if fits else tr("NO cumple"))


def _size(q) -> str:
    """'3.8532·10⁶ mm³'"""
    return f"{_text(q.magnitude)} {_label(str(q.units))}"


# --- Los pasos, en la pantalla y en LaTeX ---

class Style(NamedTuple):
    """Cómo se escribe cada trozo de una ecuación."""
    name: Callable[[str, str], str]       # ('R', 'A') → R_A
    num: Callable[[float], str]           # un número solo
    qty: Callable[[float, str], str]      # con su unidad
    over: Callable[[str, str], str]       # un cociente
    minus: str
    times: str
    by: str                               # el producto de dos cantidades con unidad
    then: str                             # «luego»
    power: Callable[[int], str]           # x, x², x³
    symbols: dict                         # σ, τ, |M|...
    words: Callable[[str], str]           # una frase dentro de una ecuación
    root: Callable[[str], str]
    square: Callable[[str], str]
    group: Callable                       # entre paréntesis, o entre corchetes con square=True
    pi: str
    tan: str
    degrees: Callable[[float], str]


SUPERSCRIPTS = {0: "", 1: "x", 2: "x²", 3: "x³", 4: "x⁴", 5: "x⁵"}
PLAIN_SYMBOLS = {"sum F": "ΣF", "sum H": "ΣF_x", "sum M": "ΣM_{}", "sigma": "σ", "tau": "τ", "|M|": "|M|", "|V|": "|V|", "A*": "A*·ȳ*",
                 "eta": "η", "vmax": tr("v máx"), "half": "½", "left": tr("(izq.)"), "right": tr("(der.)")}


def _grouped(text: str) -> str:
    return f"({text})" if re.search(r"[ ·/]", text) else text


def _plain_name(letter: str, name: str) -> str:
    """('R', 'A') → R_A; ('σ', '1') → σ₁"""
    return f"{letter}{name.translate(str.maketrans('12', '₁₂'))}" if letter == "σ" and name in ("1", "2") else f"{letter}_{name}".rstrip("_")


TEXT = Style(_plain_name, _text, lambda v, unit: f"{_text(v)} {unit}".rstrip(),
             lambda a, b: f"{_grouped(a) if ' + ' in a or ' − ' in a else a}/{_grouped(b)}", "−", "·", " · ", "→", SUPERSCRIPTS.get, PLAIN_SYMBOLS, str,
             lambda text: f"√({text})", lambda text: f"{_grouped(text)}²",
             lambda text, square=False: f"[{text}]" if square else f"({text})", "π", "tan", lambda v: f"{_text(v)}°")


class Step(NamedTuple):
    title: str
    rows: list                 # [[lado, lado, lado...]]: una ecuación por fila
    table: list | None = None  # o una tabla, con su cabecera
    notes: tuple = ()
    math: bool = False         # la tabla lleva fórmulas, menos en la primera columna


def _signed(terms: list[tuple[float, str]], w: Style) -> str:
    """[(1, 'a'), (-1, 'b')] → 'a − b'"""
    out = ""
    for sign, text in terms:
        out += (f" {w.minus if sign < 0 else '+'} " if out else w.minus if sign < 0 else "") + text
    return out or "0"


def _polynomial(law: list, w: Style) -> str:
    """'30x − 2.5x²'"""
    size = max((abs(float(c)) for c in law), default=0)
    terms = [(float(c), n) for n, c in enumerate(law) if abs(float(c)) > 1e-12 * size]
    return _signed([(c, w.num(abs(c)) + (w.power(n) or "") if n == 0 or round(abs(c), 12) != 1 else w.power(n)) for c, n in terms], w)


# --- Equilibrio ---

def _equation(r: SimpleNamespace, w: Style, about, part: tuple | None = None) -> SimpleNamespace:
    """ΣM = 0 respecto a `about`, o ΣF = 0 si es None, de toda la viga o de un trozo (de x a x): sus dos lados."""
    d = r.data
    low, high = part or (0, d.L)
    inside = lambda x: low <= x <= high
    left = {}
    for kind, x, name in r.held:
        if not inside(x):
            continue
        if kind == "R":
            left[f"R{name}"] = 1 if about is None else x - about
        elif about is not None:
            left[f"M{name}"] = -1 if x == 0 else 1          # M_A es el flector: a la izquierda, un momento horario
    right = []                                              # [(valor, texto)]
    for l in d.loads:
        if l.kind == "load" and inside(l.x) and l.down:
            right.append(_term(w, [abs(l.down)], None if about is None else l.x - about, l.down))
        elif l.kind == "moment" and about is not None and inside(l.x):
            right.append((l.M, w.num(abs(l.M))))
        elif l.kind == "distributed":
            right += [_term(w, factors, None if about is None else center - about, size)
                      for size, center, factors in _resultants(l, low, high)]
    return SimpleNamespace(left={name: c for name, c in left.items() if c}, right=[t for t in right if t and t[0]],
                           total=sum(t[0] for t in right if t))


def _term(w: Style, factors: list, arm, size) -> tuple:
    """(lo que vale, '5·8·4')"""
    shown = [w.symbols["half"] if f == "half" else w.num(f) for f in factors]
    if arm is None:
        return size, w.times.join(shown)
    return size * arm, w.times.join([*shown, w.num(abs(arm))])


def _resultants(l: SimpleNamespace, low, high) -> list[tuple]:
    """La carga repartida entre low y high como fuerzas: [(resultante, dónde, factores)]. Un trapecio son dos triángulos."""
    a, b = max(l.a, low), min(l.b, high)
    if a >= b:
        return []
    one, two = (l.q + (l.q2 - l.q) * (x - l.a) / (l.b - l.a) for x in (a, b))
    long = b - a
    if one == two:
        return [(one * long, (a + b) / 2, [abs(one), long])]
    return [(q * long / 2, center, [abs(q), long, "half"]) for q, center in ((one, a + long / 3), (two, a + 2 * long / 3)) if q]


def _balance_rows(r: SimpleNamespace, w: Style, known: dict) -> list:
    """Las ecuaciones de equilibrio en un orden en que cada una da una reacción. `known`: las que ya se saben."""
    d = r.data
    values = {f"{kind}{name}": value if kind == "R" or x == 0 else -value for (kind, x, name), value in zip(r.held, r.reactions)}
    options = [(w.symbols["sum F"], _equation(r, w, None))]
    for h in d.hinges:
        options += [(w.symbols["sum M"].format(w.words(f"{tr('rótula')} {w.symbols[side]}" if len(d.hinges) == 1 else f"x={number(float(h))} {w.symbols[side]}")), _equation(r, w, h, part))
                    for side, part in (("left", (0, h)), ("right", (h, d.L)))]
    options += [(w.symbols["sum M"].format(s.name), _equation(r, w, s.x)) for s in d.supports]
    known, rows = dict(known), []
    while pending := [name for name in values if name not in known]:
        single = next((o for o in options if sum(name in pending for name in o[1].left) == 1), None)
        if single is None:             # ninguna da una sola: las que quedan, a la vez
            for label, e in [o for o in options if any(name in pending for name in o[1].left)][:len(pending)]:
                rows.append([label, *_sides(e, w)])
            rows.append(["", ", ".join(f"{_shown_name(name, w)} = {_shown_value(r, name, values[name], w)}" for name in pending)])
            break
        label, e = single
        name = next(n for n in e.left if n in pending)
        rows.append([label, *_sides(e, w), _solved(r, e, name, known, values, w)])
        known[name] = values[name]
    return rows


def _shown_name(name: str, w: Style) -> str:
    return w.name(name[0], name[1:])


def _shown_value(r: SimpleNamespace, name: str, value, w: Style) -> str:
    u = _units(r)
    return w.qty(value, u.M if name[0] == "M" else u.F)


def _sides(e: SimpleNamespace, w: Style) -> list[str]:
    """['R_B·8', '5·8·4 + 20·4', '240']"""
    left = _signed([(c, _shown_name(n, w) + ("" if abs(c) == 1 else f"{w.times}{w.num(abs(c))}")) for n, c in e.left.items()], w)
    right = _signed(e.right, w)
    total = w.num(e.total)
    return [left, right] if right == total else [left, right, total]


def _solved(r: SimpleNamespace, e: SimpleNamespace, name: str, known: dict, values: dict, w: Style) -> str:
    """'→ R_A = 60 − 30 = 30 kN'"""
    others = [(-c * known[n], w.num(abs(c * known[n]))) for n, c in e.left.items() if n != name and known[n]]
    found = _shown_value(r, name, values[name], w)
    middle = f"{_signed(([(e.total, w.num(abs(e.total)))] if e.total else []) + others, w)} = " if others and abs(e.left[name]) == 1 and e.left[name] > 0 else ""
    return f"{w.then} {_shown_name(name, w)} = {middle}{found}"


def _axial_rows(r: SimpleNamespace, w: Style) -> list:
    pushes = [(-l.right, w.num(abs(l.right))) for l in r.data.loads if l.right]
    left = " + ".join(w.name("H", name) for name in r.horizontal)
    u, rows = _units(r), []
    if len(r.horizontal) == 1:
        (_, H), = r.horizontal.items()
        return [[w.symbols["sum H"], left, _signed(pushes, w), w.qty(H, u.F)] if len(pushes) > 1 else [w.symbols["sum H"], left, w.qty(H, u.F)]]
    rows.append([w.symbols["sum H"], left, _signed(pushes, w)])
    rows.append(["", ", ".join(f"{w.name('H', name)} = {w.qty(H, u.F)}" for name, H in r.horizontal.items())])
    return rows


# --- El resto de los pasos ---

def _steps(r: SimpleNamespace, w: Style) -> list[Step]:
    steps = _release_steps(r, w) if r.surplus else []
    known = {f"{kind}{name}": value if kind == "R" or x == 0 else -value
             for (kind, x, name), value in zip(release(r).removed, release(r).values)} if r.surplus else {}
    rows = _balance_rows(r, w, known)
    notes = (tr("Con momentos, antihorario positivo; M_A es el flector en A"),) if any(s.fixed for s in r.data.supports) else ()
    if any(l.right for l in r.data.loads):
        rows = _axial_rows(r, w) + rows
        if r.across:
            notes += (tr("El axil se reparte como en una barra biempotrada de EA constante"),)
    if rows:
        steps.append(Step(tr("Equilibrio"), rows, None, notes))
    steps.append(_laws_step(r, w))
    if r.sec is not None:
        steps += _stress_steps(r, w)
    if r.elastic:
        steps.append(_elastic_step(r, w))
    return steps


def _interval(r: SimpleNamespace, a, b) -> str:
    return f"{number(float(a))}–{number(float(b))} {_units(r).L}"


def _laws_step(r: SimpleNamespace, w: Style) -> Step:
    u = _units(r)
    names = ("N", "V", "M") if any(p.N[0] for p in r.pieces) else ("V", "M")
    units = {"N": u.F, "V": u.F, "M": u.M}
    table = [[tr("tramo"), *(f"{name} [{units[name]}]" for name in names)]]
    table += [[_interval(r, p.a, p.b), *(_polynomial(getattr(p, name), w) for name in names)] for p in merged(r.pieces, names)]
    rows = []
    for p in merged(r.pieces, ("M",)):           # los máximos de dentro de un tramo: donde V se anula
        for x, M in turning_points([p], "M")[1:-1]:
            rows.append([w.name("V", "") + " = 0", f"{w.then} {w.power(1)} = {w.qty(x, u.L)}", f"{w.name('M', '')} = {w.qty(M, u.M)}"])
    return Step(tr("Leyes, con x desde la izquierda"), rows, table, (), True)


def _stress_steps(r: SimpleNamespace, w: Style) -> list[Step]:
    u, s = _units(r), r.sec
    x, stress, side, M, N = r.worst
    top = side == tr("arriba")
    W, name = (s.W1, w.name("W", "1")) if top else (s.W2, w.name("W", "2"))
    bending = w.over(w.qty(abs(M), u.M), w.qty(W.magnitude, _label(str(W.units))))
    if N:
        sign = -M if top else M
        rows = [[w.symbols["sigma"], _signed([(1, w.over(w.name("N", ""), w.name("A", ""))), (-1 if top else 1, w.over(w.name("M", ""), name))], w),
                 _signed([(N, w.over(w.qty(abs(N), u.F), w.qty(s.A.magnitude, _label(str(s.A.units))))), (sign, bending)], w),
                 w.qty(r.sigma.magnitude * (1 if stress > 0 else -1), "MPa")]]
    else:
        rows = [[w.symbols["sigma"], w.over(w.symbols["|M|"], name), bending, w.qty(r.sigma.magnitude, "MPa")]]
    steps = [Step(tr("Tensión normal, en la fibra de {} {}", side, _where(r, x)), rows)]
    if r.sigma_e is not None:
        steps.append(_limit_step(r, w))

    V, I, cut = abs(r.Vmax), s.Iz, r.cut
    inertia = w.qty(I.magnitude, _label(str(I.units)))
    rows = [[w.name("Q", ""), w.symbols["A*"], f"{w.qty(cut.A.magnitude, _label(str(cut.A.units)))}{w.by}{w.qty(cut.y.magnitude, _label(str(cut.y.units)))}",
             w.qty(abs(cut.Q.magnitude), _label(str(cut.Q.units)))],
            [w.symbols["tau"], w.over(f"{w.symbols['|V|']}{w.times}{w.name('Q', '')}", f"{w.name('I', 'z')}{w.times}{w.name('b', '')}"),
             w.over(f"{w.qty(V.magnitude, u.F)}{w.by}{w.qty(abs(cut.Q.magnitude), _label(str(cut.Q.units)))}",
                    f"{inertia}{w.by}{w.qty(r.width.magnitude, _label(str(r.width.units)))}"), w.qty(r.tau.magnitude, "MPa")]]
    steps.append(Step(tr("Tensión tangencial con V máx, {}", tr("en el eje neutro") if cut.neutral else tr("a {} de arriba", _size(cut.at))), rows))
    if r.joints:
        rows = []
        for (one, two, joint), flow in zip(r.joints, r.flows):
            Q = w.qty(abs(joint.Q.magnitude), _label(str(joint.Q.units)))
            rows.append([w.name("f", f"{one}-{two}"), w.over(f"{w.symbols['|V|']}{w.times}{w.name('Q', '')}", w.name("I", "z")),
                         w.over(f"{w.qty(V.magnitude, u.F)}{w.by}{Q}", inertia), w.qty(flow.magnitude, "N/mm")])
        steps.append(Step(tr("Flujo rasante en cada unión, con el Q de la parte de encima"), rows))
    return [*steps, _worst_step(r, w)]


def _worst_step(r: SimpleNamespace, w: Style) -> Step:
    """El punto con mayor Von Mises, que no siempre está en la fibra extrema."""
    from sextant.modules.stresses_format import place_text, point_step, vm_row

    step = point_step(r.worst_point, w)
    return step._replace(title=tr("El punto con mayor Von Mises, {}", place_text(r.worst_point.point)), rows=[*step.rows, vm_row(r.worst_point, w)])


def _limit_step(r: SimpleNamespace, w: Style) -> Step:
    limit = w.qty(r.sigma_e.to("MPa").magnitude, "MPa")
    rows = [[w.symbols["eta"], w.over(w.name("σ", "e"), w.symbols["sigma"]), w.over(limit, w.qty(r.sigma.magnitude, "MPa")), w.num(r.eta)]] \
        if hasattr(r, "eta") else []
    allowed = w.qty(r.sigma_adm.to("MPa").magnitude, "MPa")
    if r.gamma_M is not None:
        rows.append([w.name("σ", "adm"), w.over(w.name("σ", "e"), w.name("γ", "M")), w.over(limit, w.num(r.gamma_M)), allowed])
    if not r.Nmax.magnitude:          # con axil, no basta con W
        rows.append([w.name("W", tr("mín")), w.over(w.symbols["|M|"], w.name("σ", "adm" if r.gamma_M is not None else "e")),
                     w.over(w.qty(abs(r.Mmax.magnitude), _units(r).M), allowed), w.qty(r.W.magnitude, _label(str(r.W.units)))])
    return Step(tr("Seguridad frente al límite elástico"), rows)


def _elastic_step(r: SimpleNamespace, w: Style) -> Step:
    square, cube = (couple_label(r.data, n) for n in (2, 3))
    table = [[tr("tramo"), f"EI·θ [{square}]", f"EI·v [{cube}]"]]
    table += [[_interval(r, p.a, p.b), _polynomial(p.slope, w), _polynomial(p.v, w)] for p in merged(r.pieces, ("slope", "v"))]
    x, v = r.xdeflection.magnitude, r.deflection.magnitude
    rows = [["EI", w.qty(r.EI.magnitude, square)],
            [w.symbols["vmax"], w.over(w.qty(v / r.millimeters, cube), "EI"), w.qty(v, "mm"), f"{w.then} {w.words(_up(v) + ', ' + _where(r, x))}"]]
    return Step(tr("Giros y flecha: se integra dos veces, con v = 0 en los apoyos"), rows, table, (_sign_note(),), True)


def _release_steps(r: SimpleNamespace, w: Style) -> list[Step]:
    """El método de clase: quitar vínculos, superposición y compatibilidad."""
    rel, u = release(r), _units(r)
    names = [_shown_name(f"{kind}{name}", TEXT) for kind, _, name in rel.removed]
    left = [s for s in r.data.supports if any(name == s.name for _, _, name in rel.kept)]
    kept = tr("un voladizo") if len(left) == 1 and not r.data.hinges else tr("una viga isostática")
    title = tr("Sobra 1 vínculo: se quita {} y queda {}", names[0], kept) if len(names) == 1 else \
        tr("Sobran {} vínculos: se quitan {} y queda {}", len(names), ", ".join(names), kept)
    first = Step(title, [])

    # Los movimientos: en mm y rad si se sabe EI; si no, multiplicados por EI, que se va de las ecuaciones.
    size = {"R": r.millimeters, "M": 1 / r.EI.magnitude} if r.elastic else {"R": 1, "M": 1}
    unit = {"R": "mm", "M": "rad"} if r.elastic else {kind: couple_label(r.data, n) for kind, n in (("R", 3), ("M", 2))}
    prefix = "" if r.elastic else "EI·"

    def moved(kind: str, value) -> str:          # sube, o gira en sentido antihorario, si es positivo
        value = float(value) * size[kind]
        if abs(value) < 1e-12:
            return "0"
        words = (tr("hacia arriba") if value > 0 else tr("hacia abajo")) if kind == "R" else \
            (tr("antihorario") if value > 0 else tr("horario"))
        return f"{_text(abs(value))} {words}"

    head = ["", *(f"{prefix}{tr('flecha en {}', name) if kind == 'R' else tr('giro en {}', name)} [{unit[kind]}]" for kind, _, name in rel.removed)]
    table = [head] + [[load_text(r, l), *(moved(kind, m) for (kind, *_), m in zip(rel.removed, moves))] for l, moves in rel.loads]
    totals = [sum(moves[n] for _, moves in rel.loads) for n in range(len(rel.removed))]
    if len(rel.loads) > 1:
        table.append([tr("todas las cargas"), *(moved(kind, m) for (kind, *_), m in zip(rel.removed, totals))])
    for (kind, x, name), moves in zip(rel.removed, rel.units):
        one = f"1 {u.F}" if kind == "R" else f"1 {u.M}"
        sense = "" if kind == "R" else " " + (tr("horario") if x == 0 else tr("antihorario"))
        table.append([f"{TEXT.name(kind, name)} = {one}{sense}", *(moved(k, m * _own_sign(kind, x)) for (k, *_), m in zip(rel.removed, moves))])
    second = Step(tr("Superposición: lo que se mueven esos puntos con cada carga, y con cada vínculo quitado haciendo 1"), [], table)

    rows = []
    for n, (kind, x, name) in enumerate(rel.removed):
        sign = -1 if totals[n] < 0 else 1          # el término de las cargas, siempre positivo
        terms = [(sign * totals[n], w.num(abs(float(totals[n]) * size[kind])))] if totals[n] else []
        for (k, place, other), moves in zip(rel.removed, rel.units):
            c = sign * moves[n] * _own_sign(k, place)
            if c:
                terms.append((c, f"{w.num(abs(float(c) * size[kind]))}{w.times}{w.name(k, other)}"))
        where = tr("flecha en {}", name) if kind == "R" else tr("giro en {}", name)
        rows.append([where, _signed(terms, w), "0"])
    solved = [f"{w.name(kind, name)} = {_shown_value(r, kind, value * _own_sign(kind, x), w)}" for (kind, x, name), value in zip(rel.removed, rel.values)]
    if len(rows) == 1:
        rows[0].append(f"{w.then} {solved[0]}")
    else:
        rows.append(["", ", ".join(solved)])
    third = Step(tr("Compatibilidad: con los vínculos puestos, esos puntos no se mueven"), rows)
    return [first, second, third]


def _own_sign(kind: str, x) -> int:
    """Beam trabaja con el momento horario; M_B, a la derecha, es el flector, que es el contrario."""
    return 1 if kind == "R" or x == 0 else -1


# --- En la pantalla ---

def _text_steps(steps: list[Step]) -> list[str]:
    lines = []
    for n, step in enumerate(steps, 1):
        lines.append(f"{n}. {step.title}")
        if step.table:
            lines += [f"   {line}" for line in columns(step.table).split("\n")]
        width = max((_letters(row[0]) for row in step.rows), default=0)
        for label, *parts in step.rows:
            if not label:
                lines.append(f"   {' = '.join(parts)}")
                continue
            whole = _joined(label, parts, width)
            if len(whole) > WIDTH and len(parts) > 2:
                lines += [_joined(label, parts[:-1], width), f"   {' ' * width}   {'' if parts[-1].startswith('→') else '= '}{parts[-1]}"]
            else:
                lines.append(whole)
        lines += [f"   ({note})" for note in step.notes]
        lines.append("")
    return lines


def _letters(text: str) -> int:
    """Las columnas de un texto: la raya de λ̄ no ocupa."""
    return sum(not unicodedata.combining(char) for char in text)


def _joined(label: str, parts: list[str], width: int) -> str:
    """'ΣM_A = 0:  R_B·8 = 240  →  R_B = 30 kN', o 'σ = |M|/W₁ = 20.76 MPa' si es una igualdad más."""
    text = " = ".join(p for p in parts if not p.startswith("→"))
    tail = "".join(f"  {p}" for p in parts if p.startswith("→"))
    if label.endswith(" = 0"):           # V = 0  →  x = 2.94 m, M = 17.01 kN·m
        return f"   {label}  {', '.join(parts)}"
    if label.startswith("Σ") or " " in label:
        return f"   {label}{' = 0' if label.startswith('Σ') else ''}:{' ' * (width - len(label))} {text}{tail}"
    return f"   {label}{' ' * (width - _letters(label))} = {text}{tail}"


def _checks(r: SimpleNamespace) -> str:
    found = ["ΣF = 0", "ΣM = 0"]
    if r.data.hinges:
        found.append(tr("M = 0 en las rótulas"))
    if r.elastic:
        found.append(tr("v = 0 en los apoyos"))
    return "✓ " + " · ".join(found)


def _whole(r: SimpleNamespace) -> str:
    u = _units(r)
    x, M = r.xMmax.magnitude, r.Mmax.magnitude
    lines = [f"{_title(r)} · {tr('M máx')} = {_text(M)} {u.M} {_where(r, x)}", "",
             tr("CARGAS") + ": " + "; ".join(load_text(r, l) for l in r.data.loads), "", columns(_values(r)), "", _checks(r), "",
             tr("PASOS"), *_text_steps(_steps(r, TEXT))]
    return "\n".join(lines).rstrip()


def _part(p: SimpleNamespace) -> str:
    """Un vínculo o una carga sueltos, que solo valen dentro de viga(…)."""
    return tr("para una viga: va dentro de {}", tr("viga(…)"))


def format_result(value) -> str | None:
    """Una viga, un vínculo o una carga en texto; None si el valor no es de beams.py."""
    kind = getattr(value, "beam", None) if isinstance(value, SimpleNamespace) else None
    return None if kind is None else _whole(value) if kind == "whole" else _part(value)


# --- LaTeX ---

PHRASES = {"EI·v″ = M": "EI\\,v'' = M", "EI·v″ = −M": "EI\\,v'' = -M", "σ_e": "\\sigma_e", "γ_M": "\\gamma_M", "γ_M1": "\\gamma_{\\text{M1}}",
           "σ_x": "\\sigma_x", "σ_y": "\\sigma_y", "τ_xy": "\\tau_{xy}", "σ₁": "\\sigma_1", "σ₂": "\\sigma_2", "σ_VM": "\\sigma_{\\text{VM}}", "η_VM": "\\eta_{\\text{VM}}",
           "σ_Tresca": "\\sigma_{\\text{Tresca}}", "η_Tresca": "\\eta_{\\text{Tresca}}",
           "2φ": "2\\varphi", "φ": "\\varphi", "σ_E": "\\sigma_E", "σ_c": "\\sigma_c", "P_cr": "P_{\\text{cr}}", "P_c": "P_c", "L_k": "L_k", "f_y": "f_y",
           tr("λ_lím"): f"\\lambda_{{\\text{{{tr('lím')}}}}}", "N_b,Rd": "N_{\\text{b,Rd}}", "I_z": "I_z", "I_y": "I_y", "I₁": "I_1", "I₂": "I_2",
           "σ_e·A": "\\sigma_e\\,A", "σ_e/2": "\\sigma_e/2", "√2": "\\sqrt{2}\\,", "λ̄": "\\bar{\\lambda}"}
SYMBOL = re.compile("(" + "|".join([*map(re.escape, sorted(PHRASES, key=len, reverse=True)), r"\b[RHM]_[A-Z]\b", r"\bEI\b"]) + ")")


GREEK = {"σ": "\\sigma", "γ": "\\gamma", "τ": "\\tau", "θ": "\\theta", "η": "\\eta", "λ": "\\lambda", "λ̄": "\\bar{\\lambda}", "β": "\\beta",
         "χ": "\\chi", "Φ": "\\Phi", "α": "\\alpha", "φ": "\\varphi"}


# Lo que se eleva al cuadrado sin más paréntesis: \tau_{xy}, \num{30}, (\num{-30})
SINGLE = re.compile(r"\\?\w+(\{[^{}]*\})?|\\bar\{\\\w+\}|\(\\num\{[^{}]*\}\)")


def _tex_name(letter: str, name: str) -> str:
    """('R', 'A') → R_A; ('W', 'mín') → W_{\\text{mín}}"""
    base = GREEK.get(letter, letter)
    if not name:
        return base
    if len(name) > 1 and not name[0].isdigit() and name != "xy":
        name = f"\\text{{{name}}}"
    return f"{base}_{{{name}}}"


def _tex_number(value: float) -> str:
    value = float(value)
    n = _factor(value) if abs(value) >= 1e5 or 0 < abs(value) < 1e-5 else 0
    return f"\\num{{{number(value / 10**n)}{f'e{n}' if n else ''}}}"


def _tex_style() -> Style:
    from sextant.latex import _with_unit, latex_text

    symbols = {"sum F": "\\sum F", "sum H": "\\sum F_x", "sum M": "\\sum M_{{{}}}", "sigma": "\\sigma", "tau": "\\tau", "|M|": "|M|",
               "|V|": "|V|", "A*": "A^{*}\\,\\bar{y}^{*}", "eta": "\\eta", "vmax": "v_{\\max}", "half": "\\tfrac{1}{2}", "left": tr("(izq.)"), "right": tr("(der.)")}
    return Style(_tex_name, _tex_number, lambda v, unit: _with_unit(_tex_number(v), unit), lambda a, b: f"\\frac{{{a}}}{{{b}}}",
                 "-", "\\cdot ", "\\cdot ", "\\Rightarrow", lambda n: ["", "x", "x^2", "x^3", "x^4", "x^5"][n], symbols,
                 lambda text: f"\\text{{{latex_text(text, numbers=True)}}}", lambda text: f"\\sqrt{{{text}}}",
                 lambda text: f"{text.strip()}^2" if SINGLE.fullmatch(text.strip()) else f"\\left({text}\\right)^2",
                 lambda text, square=False: f"\\left[{text}\\right]" if square else f"\\left({text}\\right)", "\\pi ", "\\tan",
                 lambda v: f"\\ang{{{number(v)}}}")


def _tex_words(text: str) -> str:
    """Una frase, con R_A, M_B y EI como en las fórmulas."""
    from sextant.latex import latex_text

    def one(piece: str) -> str:
        if not SYMBOL.fullmatch(piece):
            return latex_text(piece, numbers=True)
        return f"${PHRASES.get(piece, piece)}$"

    return "".join(map(one, SYMBOL.split(text)))


def _tex_head(text: str) -> str:
    """'M [kN·m]' → $M$ [\\unit{kN.m}]; 'EI·θ', como en las fórmulas."""
    from sextant.latex import unit_latex

    name, _, unit = text.partition(" [")
    names = {"N": "$N$", "V": "$V$", "M": "$M$", "I": "$I$", "i": "$i$", "EI·θ": "$EI\\,\\theta$", "EI·v": "$EI\\,v$"}
    shown = names.get(name) or _tex_words(name.replace("EI·", "EI · "))
    return f"{shown} [$\\unit{{{unit_latex(unit.rstrip(']'))}}}$]" if unit else shown


def _tex_row(row: list) -> list[str]:
    """Una ecuación en uno o dos renglones de align*."""
    label, *parts = row
    equal = [p for p in parts if not p.startswith("\\Rightarrow")]
    then = "".join(f"\\ {p}" for p in parts if p.startswith("\\Rightarrow"))
    if not label:
        return [f"& {' = '.join(parts)}"]
    if label.endswith(" = 0"):
        return [f"{label} &\\ " + ",\\quad ".join(parts)]
    if label.startswith("\\sum"):
        start = f"{label} = 0:\\quad &"
    elif " " in label and "\\" not in label:
        start = f"{_tex_label(label)}:\\quad &"
    else:
        start = f"{label} &= "
    body = " = ".join(equal)
    if _width(label + body + then) <= WIDE:
        return [f"{start}{body}{then}"]
    lines = []
    for n, part in enumerate(equal):
        joined = f"{lines[-1]} = {part}" if n else part
        if n == 0 or _width(joined) <= WIDE:
            lines[-1:] = [joined]
        else:
            lines += _tex_split(f"= {part}")
    lines = [start + lines[0], *(f"&{line}" for line in lines[1:])]
    if then and _width(lines[-1] + then) <= WIDE:
        return [*lines[:-1], lines[-1] + then]
    return [*lines, f"&{then}"] if then else lines


def _width(tex: str) -> int:
    """Lo que ocupa una fórmula, con sus potencias de 10 (107.91e3 sale como 107,91 × 10³) y el aire de sus signos."""
    from sextant.latex import _width as width

    return width(tex) + 4 * len(re.findall(r"[0-9]e-?[0-9]", tex)) + len(re.findall(r"\\cdot| [+=-] ", tex))


def _tex_split(text: str) -> list[str]:
    """Una suma larga en varios renglones, cortada delante de un + o un −."""
    lines = []
    for piece in re.split(r"(?= [+-] )", text):
        if lines and _width(lines[-1] + piece) <= WIDE:
            lines[-1] += piece
        else:
            lines.append(piece if not lines else f"\\quad{piece}")
    return lines


def _tex_label(text: str) -> str:
    return f"\\text{{{_tex_words(text)}}}"


def _tex_steps(steps: list[Step]) -> list[str]:
    from sextant.latex import table_tex

    blocks = []
    for n, step in enumerate(steps, 1):
        blocks.append(f"\\noindent\\textbf{{{n}.}} {_tex_words(step.title)}.")
        if step.table:
            head, *body = step.table
            rows = [[_tex_words(row[0]), *(f"${text}$" if step.math else _tex_words(text) for text in row[1:])] for row in body]
            blocks.append(table_tex([_tex_head(text) for text in head], rows, "l" * len(head)))
        if step.rows:
            lines = [line for row in step.rows for line in _tex_row(row)]
            blocks.append("\\begin{align*}\n" + " \\\\\n".join(lines) + "\n\\end{align*}")
        blocks += [f"\\noindent {_tex_words(note)}." for note in step.notes]
    return blocks


def _tex_values(values: list[list[str]]) -> str:
    """La tabla de valores: [(nombre, valor, explicación)]."""
    from sextant.latex import table_tex

    def value(text: str) -> str:
        from sextant.latex import _numbers, _with_unit

        size, _, unit = text.partition(" ")
        n = re.search("·10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)$", size)
        size = size.replace("−", "-")
        if n:
            size = f"{size[:n.start()]}e{n[1].translate(str.maketrans('⁻⁰¹²³⁴⁵⁶⁷⁸⁹', '-0123456789'))}"
        return f"${_with_unit(_numbers(size), unit)}$"

    names = {"f": "$f$", "η": "$\\eta$", "n": "$n$", "N/N_b,Rd": "$N/N_{\\text{b,Rd}}$"}
    rows = [[names.get(name) or _tex_words(name), value(size), _tex_words(note)] for name, size, note in values]
    return table_tex([_tex_words(tr("resultado")), _tex_words(tr("valor")), ""], rows, "lll")


def latex_result(value) -> tuple[str, list[str]] | None:
    """(el título, el dibujo, los valores y los pasos) en LaTeX; None si el valor no es de este módulo."""
    kind = getattr(value, "beam", None) if isinstance(value, SimpleNamespace) else None
    if kind is None:
        return None
    if kind != "whole":
        return f"\\text{{{_tex_words(_part(value))}}}", []
    return f"\\text{{{_tex_words(_title(value))}}}", [drawing(value), _tex_values(_values(value)), *_tex_steps(_steps(value, _tex_style()))]


# --- El dibujo de la viga ---
#
# Se escribe de dos maneras, y LaTeX elige al compilar. Si el documento carga resistencia_macros.sty, un paquete de
# macros de Resistencia de Materiales, salen la viga y los diagramas N, V y M con sus símbolos. Si no, la viga en TikZ.

LONG = 11.0           # cm de la viga en el papel
LOAD_HIGH = 0.8       # cm de la carga repartida más grande
ARROW = 1.0           # cm de la flecha de una carga puntual por encima de las repartidas
CLOSE = 1.7           # cm entre dos etiquetas para que no se pisen
LEVEL = 0.5           # cm que sube una etiqueta que se pisaría con otra
WIDE = 60             # lo que cabe en un renglón de los pasos, contado con _width
DIAGRAM = 1.1         # cm del valor más grande de cada diagrama
PGF_LIMIT = 5000      # pgf no sabe calcular con números de más de 16383


def drawing(r: SimpleNamespace) -> str:
    """Los dos dibujos, y la orden de LaTeX que elige uno."""
    return f"\\ifcsname ley\\endcsname % {tr('con resistencia_macros.sty')}\n{class_picture(r)}\n\\else\n{picture(r)}\n\\fi"


def _layout(r: SimpleNamespace) -> SimpleNamespace:
    """Dónde va cada cosa, en cm: las cargas repartidas, una encima de otra, y las etiquetas, sin pisarse."""
    d, w, u = r.data, _tex_style(), _units(r)
    place = lambda x: round(LONG * float(x) / float(d.L), 4)
    out = SimpleNamespace(place=place, spread=[], forces=[], moments=[], dimensions=[], cuts=[place(x) for x in beams._cuts(d)])
    point = sorted((l for l in d.loads if l.kind != "distributed"), key=lambda l: l.x)
    arrows = [place(l.x) for l in point if l.kind == "load"]
    most = max((max(abs(l.q), abs(l.q2)) for l in d.loads if l.kind == "distributed"), default=1)
    tops, labels = [], []
    height = lambda a, b: max((top for start, end, top in tops if start < b and a < end), default=0.0)

    def free(x: float, y: float) -> float:
        """La primera altura, desde y, en la que una etiqueta no pisa a otra."""
        while any(abs(x - other) < CLOSE and abs(y - level) < LEVEL - 0.01 for other, level in labels):
            y += LEVEL / 2
        labels.append((x, y))
        return y

    for a, b, q, q2 in (part for l in d.loads if l.kind == "distributed" for part in _one_way(l)):
        a, b = place(a), place(b)
        base = height(a, b)
        base += 0.4 if base else 0           # sitio para el valor de la de abajo
        one, two = (float(LOAD_HIGH * abs(value) / most) for value in (q, q2))
        if q == q2:                  # su valor, donde no lo cruce ninguna flecha
            spots = [a + (b - a) * k for k in (0.5, 0.25, 0.75, 0.375, 0.625, 0.125, 0.875)]
            tags = [(max(spots, key=lambda x: min([CLOSE / 2, *(abs(x - arrow) for arrow in arrows)])), one, q)]
        else:
            tags = [(x, tall, value) for x, tall, value in ((a + 0.6, one, q), (b - 0.6, two, q2)) if value]
        tags = [(x, base + tall + 0.22, w.qty(abs(value), u.q)) for x, tall, value in tags]
        out.spread.append(SimpleNamespace(a=a, b=b, base=base, one=one, two=two, up=q + q2 < 0, tags=tags))
        tops.append((a, b, base + max(one, two)))
        labels += [(x, y) for x, y, _ in tags]

    long = max((top for *_, top in tops), default=0.0) + ARROW          # todas las flechas, igual de altas
    for l in (l for l in point if l.kind == "load"):
        size = float((l.down**2 + l.right**2) ** 0.5)
        dx, dy = -float(l.right) / size, float(l.down) / size           # de la viga a la cola
        up = dy < 0                                                     # hacia arriba: sale de la viga
        dx, dy = (-dx, -dy) if up else (dx, dy)
        x = place(l.x)
        y = free(x + dx * long, dy * long + 0.25)
        out.forces.append(SimpleNamespace(x=x, dx=dx, dy=dy, up=up, long=long, y=y, text=w.qty(abs(l.P), u.F)))
    for l in (l for l in point if l.kind == "moment"):
        x = place(l.x)
        crossed = any(abs(x - arrow) < CLOSE / 2 for arrow in arrows)
        y = free(x, (long if crossed else max(height(x - 0.6, x + 0.6), 0.6)) + 0.25)
        out.moments.append(SimpleNamespace(x=x, clockwise=l.M > 0, y=y, text=w.qty(abs(l.M), u.M)))

    used, cuts = [], beams._cuts(d)          # used: hasta dónde llega lo escrito en cada renglón de cotas
    for a, b in zip(cuts, cuts[1:]):
        middle, half = (place(a) + place(b)) / 2, 0.1 * len(f"{number(float(b - a))} {u.L}") + 0.05
        row = next((n for n, end in enumerate(used) if middle - half > end), len(used))
        used[row:row + 1] = [middle + half]
        out.dimensions.append(SimpleNamespace(a=place(a), b=place(b), row=row, text=w.qty(b - a, u.L)))
    out.low = 0.38 * max(len(used) - 1, 0)
    return out


def _one_way(l: SimpleNamespace) -> list[tuple]:
    """[(a, b, q en a, q en b)]: una carga que cambia de sentido se dibuja como dos."""
    if l.q * l.q2 >= 0:
        return [(l.a, l.b, l.q, l.q2)]
    zero = l.a + (l.b - l.a) * l.q / (l.q - l.q2)
    return [(l.a, zero, l.q, 0), (zero, l.b, 0, l.q2)]


def picture(r: SimpleNamespace) -> str:
    """La viga con sus vínculos, sus cargas y sus cotas, en TikZ."""
    d, out = r.data, _layout(r)
    lines = [f"\\draw[line width=1.6pt] (0, 0) -- ({LONG:g}, 0);"]
    for s in d.supports:
        lines += _tex_support(s, out.place(s.x), left=s.x == 0)
    for l in out.spread:
        lines += _tex_distributed(l)
    lines += [f"\\draw[fill=white, thick] ({out.place(x)}, 0) circle[radius=0.09];" for x in d.hinges]      # encima de la carga, que si no la tapa
    lines += [f"\\node[fill=white, inner sep=1pt] at ({x:.3f}, {y:.3f}) {{${text}$}};" for l in out.spread for x, y, text in l.tags]
    for l in out.forces:
        tail, tip = (l.x + l.dx * l.long, l.dy * l.long), (l.x, 0.04)
        ends = " -- ".join(f"({x:.3f}, {y:.3f})" for x, y in ((tip, tail) if l.up else (tail, tip)))
        lines += [f"\\draw[-stealth, very thick] {ends};", f"\\node at ({tail[0]:.3f}, {l.y:.3f}) {{${l.text}$}};"]
        if l.y > tail[1] + 0.3:              # la etiqueta ha subido: un hilo hasta su flecha
            lines.append(f"\\draw[very thin] ({tail[0]:.3f}, {tail[1]:.3f}) -- ({tail[0]:.3f}, {l.y - 0.2:.3f});")
    for l in out.moments:                    # de izquierda a derecha por encima, horario
        a, b = (150, 30) if l.clockwise else (30, 150)
        lines += [f"\\draw[-stealth, thick] ({l.x}, 0) ++({a}:0.42) arc[start angle={a}, end angle={b}, radius=0.42];",
                  f"\\node at ({l.x}, {l.y:.3f}) {{${l.text}$}};"]
    for l in out.dimensions:
        lines += [f"\\draw[stealth-stealth, very thin] ({l.a}, -1) -- ({l.b}, -1);",
                  f"\\node[below, inner sep=2pt] at ({(l.a + l.b) / 2:.3f}, {-1 - 0.38 * l.row:.2f}) {{${l.text}$}};"]
    lines += [f"\\draw[very thin] ({x}, -0.9) -- ({x}, -1.1);" for x in out.cuts]
    return "\\begin{center}\n\\begin{tikzpicture}[font=\\small]\n" + "\n".join(lines) + "\n\\end{tikzpicture}\n\\end{center}"


def _tex_support(s: SimpleNamespace, x: float, left: bool) -> list[str]:
    """El empotramiento, una pared rayada; el apoyo, un triángulo, con ruedas si es deslizante."""
    if s.fixed:
        side = -1 if left else 1
        hatch = [f"({x}, {y:.2f}) -- ++({0.2 * side}, -0.15)" for y in (-0.45, -0.27, -0.09, 0.09, 0.27, 0.45)]
        return [f"\\draw[thick] ({x}, -0.5) -- ({x}, 0.5);", f"\\draw[thin] {' '.join(hatch)};",
                f"\\node at ({x + 0.45 * side:.3f}, 0) {{${s.name}$}};"]
    lines = [f"\\draw[thick, fill=white] ({x}, 0) -- ++(-0.22, -0.38) -- ++(0.44, 0) -- cycle;"]
    if s.pinned:
        hatch = [f"({x + dx:.2f}, -0.38) -- ++(-0.1, -0.12)" for dx in (-0.2, -0.08, 0.04, 0.16, 0.28)]
        lines += [f"\\draw[thick] ({x - 0.32:.2f}, -0.38) -- ({x + 0.32:.2f}, -0.38);", f"\\draw[thin] {' '.join(hatch)};"]
    else:
        lines += [f"\\draw ({x + dx:.2f}, -0.44) circle[radius=0.06];" for dx in (-0.13, 0.13)]
        lines.append(f"\\draw[thick] ({x - 0.32:.2f}, -0.5) -- ({x + 0.32:.2f}, -0.5);")
    return [*lines, f"\\node at ({x + 0.45:.2f}, -0.22) {{${s.name}$}};"]


def _tex_distributed(l: SimpleNamespace) -> list[str]:
    """La carga repartida: su contorno y una flecha cada medio centímetro."""
    count = max(2, round((l.b - l.a) / 0.5))
    lines = [f"\\draw[fill=black!8] ({l.a}, {l.base:.3f}) -- ({l.a}, {l.base + l.one:.3f}) -- "
             f"({l.b}, {l.base + l.two:.3f}) -- ({l.b}, {l.base:.3f}) -- cycle;"]
    for k in range(count + 1):
        x, tall = l.a + (l.b - l.a) * k / count, l.one + (l.two - l.one) * k / count
        if tall > 0.15:
            ends = (f"({x:.3f}, {l.base + tall:.3f})", f"({x:.3f}, {l.base + 0.02:.3f})")
            lines.append(f"\\draw[-stealth, thin] {' -- '.join(reversed(ends) if l.up else ends)};")
    return lines


# --- El mismo dibujo y los diagramas, con las macros de resistencia_macros.sty ---

def class_picture(r: SimpleNamespace) -> str:
    """La viga y, debajo, N, V, M y la deformada, con las macros de resistencia_macros.sty."""
    d, out = r.data, _layout(r)
    lines = [f"\\barra{{(0,0)}}{{({LONG:g},0)}}"]
    for s in d.supports:
        x = out.place(s.x)
        if s.fixed:
            side = -1 if s.x == 0 else 1
            lines += [f"\\empotramiento[angulo={90 * side}]{{({x},0)}}", f"\\node[rm/punto] at ({x + 0.5 * side:g},0) {{{s.name}}};"]
        else:
            lines += [f"\\apoyo{'Fijo' if s.pinned else 'Movil'}{{({x},0)}}", f"\\node[rm/punto] at ({x + 0.55:g},-0.3) {{{s.name}}};"]
    for l in out.spread:
        lines.append(f"\\carga[flechas={max(2, round((l.b - l.a) / 0.6))}{', estilo={{Stealth[length=2mm, width=1.6mm]}-}' if l.up else ''}]"
                     f"{{({l.a},{l.base:.3f})}}{{({l.b},{l.base:.3f})}}{{{l.one:.3f}}}{{{l.two:.3f}}}{{}}")
        lines += [f"\\node[rm/carga etiqueta] at ({x:.3f},{y + 0.2:.3f}) {{${text}$}};" for x, y, text in l.tags]
    lines += [f"\\rotula{{({out.place(x)},0)}}" for x in d.hinges]
    for l in out.forces:                     # el ángulo, hacia donde apunta; largo, el que deja libre su etiqueta
        tail = round(math.degrees(math.atan2(l.dy, l.dx)), 3)
        long = max(l.long, (l.y - 0.25) / l.dy if l.dy > 0.2 else l.long)
        way = f"empuja, largo={long:.2f}]{{({l.x},0)}}{{{tail:g}}}" if l.up else f"largo={long:.2f}]{{({l.x},0)}}{{{tail - 180:g}}}"
        lines.append(f"\\fuerza[{way}{{${l.text}$}}")
    for l in out.moments:
        lines.append(f"\\momento[{'horario' if l.clockwise else 'antihorario'}, etiqueta={{yshift={max(l.y - 0.85, 0):.2f}cm}}]"
                     f"{{({l.x},0)}}{{${l.text}$}}")
    for l in out.dimensions:
        shift = f", etiqueta={{yshift={-0.38 * l.row:.2f}cm}}" if l.row else ""
        lines.append(f"\\cota[desfase=-1.25{shift}]{{({l.a},0)}}{{({l.b},0)}}{{${l.text}$}}")

    y, diagrams = -1.6 - out.low, []
    for panel in beams.diagrams(r).panels:
        ys = panel.series[0].ys
        sign = -1 if panel.flip else 1
        size = DIAGRAM / (max(map(abs, ys)) or 1)
        y -= max(0, size * max(sign * value for value in ys)) + 0.45
        diagrams += _class_diagram(r, out, panel, y, size, sign)
        y -= max(0, -size * min(sign * value for value in ys)) + 0.4
    guides = [f"\\guia{{{x}}}{{-1.4}}{{{y + 0.2:.2f}}}" for x in out.cuts]
    return "\\begin{diagrama}\n" + "\n".join([*guides, *lines, *diagrams]) + "\n\\end{diagrama}"


def _class_diagram(r: SimpleNamespace, out: SimpleNamespace, panel: SimpleNamespace, y: float, size: float, sign: int) -> list[str]:
    r"""Un diagrama sobre su eje: una \ley por tramo, los valores y una cajita con el signo de cada zona."""
    lines = [f"\\ejeD{{{y:.3f}}}{{{LONG:g}}}{{{_tex_head(panel.labels[1])}}}"]
    unit = r.millimeters if panel.name == "v" else 1
    for p in merged(r.pieces, (panel.name,)):
        long, law, scale = _pgf_law(getattr(p, panel.name), p.a, p.b, unit, size)
        if law == "0":
            continue
        ends = [f"({out.place(x)},{y:.3f})" for x in (p.a, p.b)]
        if panel.name == "v":
            a, b = out.place(p.a), out.place(p.b)
            lines.append(f"\\draw[thick] plot[domain=0:{long:g}, samples=60] ({{{a} + {(b - a) / long:.6g}*\\x}}, {{{y:.3f} + {sign * scale:.6g}*({law})}});")
        else:
            lines.append(f"\\ley[longitud={long:g}, escala={scale:.6g}, lado={'izq' if sign > 0 else 'der'}]{{{ends[0]}}}{{{ends[1]}}}{{{law}}}")
    boxes = {"N": "axil", "V": "cortante", "M": "flector"}
    if panel.name in boxes:
        lines += [f"\\caja{{{boxes[panel.name]}{'+' if value > 0 else '-'}}}{{({x:.3f},{y + sign * size * value / 2:.3f})}}"
                  for x, value in _zones(r, out, panel, size * sign)]
    for text, x, value, side in panel.marks:
        up = sign * value >= 0
        where = ("above" if up else "below") + {"left": " right", "right": " left", "center": ""}[side]
        lines.append(f"\\valorD[{where}, inner sep=2pt]{{{out.place(x)}}}{{{y + sign * size * value:.3f}}}{{${_tex_words(text)}$}}")
    return lines


def _pgf_law(law: list, a, b, unit: float, scale: float) -> tuple[float, str, float]:
    """(longitud, '30 - 5*\\x', escala): la ley del tramo, con \\x desde su principio.

    Con números que pgf no admite, \\x va de 0 a 1 y la ley sale ya en cm.
    """
    size, count, first = b - a, len(law), unit
    shifted = [sum(law[n] * math.comb(n, k) * a ** (n - k) for n in range(k, count)) for k in range(count)]
    if sum(abs(float(c) * unit * float(size) ** k) for k, c in enumerate(shifted)) > PGF_LIMIT or float(size) ** max(count - 1, 1) > PGF_LIMIT:
        shifted, unit, size = [c * size**k for k, c in enumerate(shifted)], unit * scale, 1
    terms = [(float(c) * unit, k) for k, c in enumerate(shifted) if c]
    text = ""
    for c, k in terms:
        power = {0: "", 1: "*\\x"}.get(k, f"*\\x^{k}")
        text += f" {'-' if c < 0 else '+'} " if text else "-" if c < 0 else ""
        text += f"{abs(c):.8f}".rstrip("0").rstrip(".") + power
    return float(size), text or "0", scale if unit == first else 1.0


def _zones(r: SimpleNamespace, out: SimpleNamespace, panel: SimpleNamespace, size: float) -> list[tuple[float, float]]:
    """[(x en cm, valor)] donde cabe la cajita de cada zona del mismo signo: en su punto más alto, sin salirse ni pisar un número."""
    count, zones = 220, []
    away = lambda x: all(abs(x - cut) > 0.5 for cut in out.cuts)
    numbers = [(out.place(x) + {"left": 0.5, "right": -0.5, "center": 0}[side], size * value + (0.15 if size * value >= 0 else -0.15))
               for _, x, value, side in panel.marks]
    free = lambda x, value: all(abs(x - a) > 1 or abs(size * value / 2 - b) > 0.35 for a, b in numbers)
    for k in range(count + 1):
        x = r.data.L * k / count
        value = float(sides(r.pieces, panel.name, x)[1])
        if zones and value * zones[-1][-1][1] > 0:
            zones[-1].append((out.place(x), value))
        else:
            zones.append([(out.place(x), value)])
    found = []
    for zone in zones:
        inside = [(x, value) for x, value in zone if zone[0][0] + 0.5 <= x <= zone[-1][0] - 0.5 and abs(size * value) > 0.6 and free(x, value)]
        inside = [point for point in inside if away(point[0])] or inside       # mejor, lejos de los cortes
        if inside:
            found.append(max(inside, key=lambda point: round(abs(point[1] * size), 2)))
    return found
