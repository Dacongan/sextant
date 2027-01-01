"""Cómo se muestra un estado de tensiones: sus valores, los pasos, el círculo de Mohr y el cuadradito girado.

El dibujo se describe una sola vez, en scene(): líneas, flechas, puntos y textos, en cm. De ahí salen el de la terminal
y el que se exporta (plot_format.py y plot.py) y el de LaTeX (picture()).
"""

import math
import re
from types import SimpleNamespace

from sextant.format import columns, number
from sextant.i18n import tr
from sextant.modules.beams_format import (
    TEXT, Step, Style, _label, _signed, _size, _text, _tex_steps, _tex_style, _tex_values, _tex_words, _text_steps, _units, _where,
)
from sextant.modules.units import Q_

SPAN, SMALLEST = 5.0, 1.0      # cm entre los extremos del dibujo del círculo, y su radio más pequeño
SIDE, GAP, LONG = 0.7, 0.12, 0.6       # cm: medio lado del cuadradito, hueco hasta la flecha y largo de la flecha

SENSE = (tr("X, la cara derecha; Y, la de arriba"), tr("τ, hacia arriba si gira la pieza en sentido horario:"),
         tr("girar φ en la pieza es girar 2φ en el círculo, en el mismo sentido"))
POINT_NOTE = tr("y, desde el centroide y hacia arriba; V positivo baja por la cara derecha, al revés que τ_xy")
CORNERS = {"above": tr("justo encima"), "below": tr("justo debajo"), "left": tr("justo a la izquierda"), "right": tr("justo a la derecha")}


# --- Los valores ---

def _stress(q) -> str:
    return f"{_text(q.magnitude)} {_label(str(q.units))}"


def _degrees(angle: float) -> str:
    return f"{_text(round(angle, 2))}°"


def _across(angle: float) -> float:
    """El plano perpendicular, con su ángulo entre −90° y 90°."""
    return angle - 90 if angle > 0 else angle + 90


def shear_plane(m: SimpleNamespace) -> float:
    """El plano donde τ_φ es máxima y positiva: 45° más allá del de σ₁, en sentido antihorario."""
    from sextant.modules.stresses import _turned

    return _turned(m.theta.magnitude + 45)


def _shear_sense(value: float) -> str:
    return tr("sube en la cara derecha") if value > 0 else tr("baja en la cara derecha") if value < 0 else ""


def _outside_note(m: SimpleNamespace) -> str:
    """Por qué la τ máxima absoluta no es la del plano."""
    name = "σ₁" if m.sigma1.magnitude > 0 else "σ₂"
    return tr("fuera del plano: {} frente a la tercera principal, que vale 0", name)


def _values(m: SimpleNamespace) -> list[list[str]]:
    """[(nombre, valor, explicación)]"""
    theta = m.theta.magnitude
    rows = [["σ_x", _stress(m.sigma_x), ""], ["σ_y", _stress(m.sigma_y), ""], ["τ_xy", _stress(m.tau_xy), _shear_sense(m.tau_xy.magnitude)]]
    if m.radius:
        rows += [["σ₁", _stress(m.sigma1), tr("a {} del eje x", _degrees(theta))], ["σ₂", _stress(m.sigma2), tr("a {} del eje x", _degrees(_across(theta)))],
                 [tr("τ máx en el plano"), _stress(m.tau_plane), tr("a {} y {} del eje x", *map(_degrees, sorted((shear_plane(m), _across(shear_plane(m))))))]]
    else:
        rows += [["σ₁", _stress(m.sigma1), tr("en todas las direcciones")], ["σ₂", _stress(m.sigma2), tr("en todas las direcciones")],
                 [tr("τ máx en el plano"), _stress(m.tau_plane), ""]]
    rows.append([tr("τ máx absoluta"), _stress(m.tau_max), _outside_note(m) if m.outside else tr("la misma")])
    rows += [["σ_VM", _stress(m.sigma_vm), "Von Mises"], ["σ_Tresca", _stress(m.sigma_tresca), tr("Tresca: 2·τ máx absoluta")]]
    if hasattr(m, "eta_vm"):
        rows += [["η_VM", _text(m.eta_vm), verdict(m, m.sigma_vm)], ["η_Tresca", _text(m.eta_tresca), verdict(m, m.sigma_tresca)]]
    return rows


def verdict(m: SimpleNamespace, stress) -> str:
    """'σ_e = 275 MPa y γ_M = 1.05: cumple'"""
    limit = f"σ_e = {_stress(m.sigma_e)}"
    if m.gamma_M is None:
        return tr("frente a {}", limit)
    return tr("{} y γ_M = {}: {}", limit, number(m.gamma_M), tr("cumple") if stress <= m.sigma_adm else tr("NO cumple"))


def place_text(p: SimpleNamespace) -> str:
    """'en x = 3 m, a 15 mm de arriba (justo debajo)'"""
    s = p.beam.sec
    high = tr("arriba") if p.y == 0 else tr("abajo") if p.y == s.axes.h else tr("en el eje neutro") if p.y == s.axes.y else \
        tr("a {} de arriba", _size(Q_(p.y, s.unit)))
    return f"{_where(p.beam, p.x)}, {high}" + (f" ({CORNERS[p.side]})" if p.side else "")


# --- Los pasos ---

def _sum(first: float, second: float, w: Style) -> str:
    """'80 − 20', '80 + 30'"""
    return _signed([(first, w.num(abs(first))), (second, w.num(abs(second)))], w)


def point_step(m: SimpleNamespace, w: Style) -> Step:
    """De N, V y M a σ_x y τ_xy, en un punto de una viga."""
    p, unit = m.point, m.unit
    r, s = p.beam, p.beam.sec
    u = _units(r)
    size = lambda value, power: w.qty(value, _label(f"{s.unit}**{power}"))
    height = 0.0 if abs(s.axes.y - p.y) < 1e-9 * s.axes.h else s.axes.y - p.y                  # hacia arriba
    inertia = size(s.axes.Iz, 4)
    sigma, tau = w.name("σ", "x"), w.name("τ", "xy")
    bending = w.over(f"{w.name('M', '')}{w.times}{w.name('y', '')}", w.name("I", "z"))
    formula, numbers = [(-1, bending)], [(-p.M * height, w.over(f"{w.qty(abs(p.M), u.M)}{w.by}{size(abs(height), 1)}", inertia))]
    if p.N:
        formula.insert(0, (1, w.over(w.name("N", ""), w.name("A", ""))))
        numbers.insert(0, (p.N, w.over(w.qty(abs(p.N), u.F), size(s.axes.A, 2))))
    numbers = [term for term in numbers if term[0]]
    rows = [[w.name("y", ""), size(height, 1)],
            [sigma, _signed(formula, w), *([_signed(numbers, w)] if numbers else []), w.qty(m.sigma_x.magnitude, _label(unit))]]
    shear = w.over(f"{w.name('V', '')}{w.times}{w.name('Q', '')}", f"{w.name('I', 'z')}{w.times}{w.name('b', '')}")
    if p.Q and p.V:
        numbers = [_signed([(-p.V, w.over(f"{w.qty(abs(p.V), u.F)}{w.by}{size(p.Q, 3)}", f"{inertia}{w.by}{size(p.b, 1)}"))], w)]
    else:
        numbers = []
    rows.append([tau, _signed([(-1, shear)], w), *numbers, w.qty(m.tau_xy.magnitude, _label(unit))])
    return Step(tr("El punto, {}", place_text(p)), rows, None, (POINT_NOTE,))


def vm_row(m: SimpleNamespace, w: Style) -> list[str]:
    """Von Mises, con σ_x, σ_y y τ_xy; sin σ_y, la fórmula corta."""
    x, y, t = (q.magnitude for q in (m.sigma_x, m.sigma_y, m.tau_xy))
    sx, sy, txy = w.name("σ", "x"), w.name("σ", "y"), w.name("τ", "xy")
    three = lambda text: f"{w.num(3)}{w.times}{text}"
    signed = lambda value: w.num(value) if value >= 0 else f"({w.num(value)})"
    formula, numbers = [(1, w.square(sx))], [(1, w.square(signed(x)))]
    if y:
        formula += [(-1, f"{sx}{w.times}{sy}"), (1, w.square(sy))]
        numbers += [(-1, f"{signed(x)}{w.times}{signed(y)}"), (1, w.square(signed(y)))]
    formula.append((1, three(w.square(txy))))
    numbers.append((1, three(w.square(signed(t)))))
    return [w.name("σ", "VM"), w.root(_signed(formula, w)), w.root(_signed(numbers, w)), w.qty(m.sigma_vm.magnitude, _label(m.unit))]


def _steps(m: SimpleNamespace, w: Style) -> list[Step]:
    unit = _label(m.unit)
    x, y, t = (q.magnitude for q in (m.sigma_x, m.sigma_y, m.tau_xy))
    s1, s2, R, C, theta = m.sigma1.magnitude, m.sigma2.magnitude, m.radius, m.center, m.theta.magnitude
    sx, sy, txy, one, two = w.name("σ", "x"), w.name("σ", "y"), w.name("τ", "xy"), w.name("σ", "1"), w.name("σ", "2")
    steps = [point_step(m, w)] if m.point else []

    half = w.over(_signed([(1, sx), (-1, sy)], w), w.num(2))
    steps.append(Step(tr("Centro y radio del círculo"), [
        ["C", w.over(_signed([(1, sx), (1, sy)], w), w.num(2)), w.over(_sum(x, y, w), w.num(2)), w.qty(C, unit)],
        ["R", w.root(f"{w.square(half)} + {w.square(txy)}"), w.root(f"{w.square(w.num(abs(x - y) / 2))} + {w.square(w.num(abs(t)))}"), w.qty(R, unit)]]))
    if not R:
        steps.append(Step(tr("El círculo es un punto: todas las direcciones son principales y en ningún plano del papel hay τ"),
                          [[one, two, "C", w.qty(C, unit)]]))
    else:
        steps.append(Step(tr("Tensiones principales"), [[one, "C + R", _sum(C, R, w), w.qty(s1, unit)],
                                                        [two, f"C {w.minus} R", _sum(C, -R, w), w.qty(s2, unit)]]))
        double, angle = f"{w.num(2)}{w.times}{w.name('θ', 'p')}", w.name("θ", "p")
        tangent = w.tan + w.group(double)
        if abs(x - y) <= 1e-12 * R:
            rows = [[double, w.degrees(2 * theta), f"{w.then} {angle} = {w.degrees(theta)}"]]
            notes = (tr("σ_x = σ_y: X está justo encima o debajo del centro"),)
        else:
            rows = [[tangent, w.over(f"{w.num(2)}{w.times}{txy}", _signed([(1, sx), (-1, sy)], w)), w.num(2 * t / (x - y)),
                     f"{w.then} {double} = {w.degrees(2 * theta)}", f"{w.then} {angle} = {w.degrees(theta)}"]]
            notes = (tr("σ_x < σ_y: el ángulo es el del otro cuadrante"),) if x < y and t else ()
        steps.append(Step(tr("Dirección de σ₁, desde el eje x y en sentido antihorario"), rows, None, notes))

    absolute = w.name("τ", tr("máx"))
    rows = [[absolute, "R", w.qty(R, unit)]]
    if m.outside:
        low, high = min(s1, s2, 0.0), max(s1, s2, 0.0)
        rows = [[w.name("τ", tr("plano")), "R", w.qty(R, unit)],
                [absolute, w.over(_signed([(1, one), (-1, w.num(0))] if high else [(1, w.num(0)), (-1, two)], w), w.num(2)),
                 w.over(_sum(high, -low, w) if high and low else w.num(high - low), w.num(2)), w.qty(m.tau_max.magnitude, unit)]]
    steps.append(Step(tr("Tensión tangencial máxima, contando con que la tercera principal vale 0"), rows))
    steps.append(Step(tr("Tensiones equivalentes: Von Mises y Tresca"), [
        vm_row(m, w), [w.name("σ", "Tresca"), f"{w.num(2)}{w.times}{absolute}", w.qty(m.sigma_tresca.magnitude, unit)]]))
    if hasattr(m, "eta_vm"):
        limit = w.qty(m.sigma_e.magnitude, _label(str(m.sigma_e.units)))
        rows = [[w.name("η", name), w.over(w.name("σ", "e"), w.name("σ", name)), w.over(limit, w.qty(stress.magnitude, unit)), w.num(eta)]
                for name, stress, eta in (("VM", m.sigma_vm, m.eta_vm), ("Tresca", m.sigma_tresca, m.eta_tresca))]
        if m.gamma_M is not None:
            rows.append([w.name("σ", "adm"), w.over(w.name("σ", "e"), w.name("γ", "M")), w.over(limit, w.num(m.gamma_M)), w.qty(m.sigma_adm.magnitude, unit)])
        steps.append(Step(tr("Seguridad frente al límite elástico"), rows))
    return steps


# --- El dibujo: el círculo y, al lado, el cuadradito como está y girado ---

def scene(m: SimpleNamespace) -> SimpleNamespace:
    """Lo que se dibuja, en cm y con la y hacia arriba: líneas, flechas, puntos y textos."""
    out = SimpleNamespace(lines=[], arrows=[], dots=[], texts=[], box=None)
    right, high, low = _circle(out, m)
    x, far = right + 1.6, SIDE + GAP + LONG
    first = high - far - 0.8
    second = first - 2 * far - 1.7
    _element(out, m, x, first, 0.0, tr("como está"))
    _element(out, m, x, second, m.theta.magnitude, tr("girado {}", _degrees(m.theta.magnitude)) if m.radius else tr("igual, a cualquier ángulo"))
    low = min(low, second - far - 0.3)
    for n, text in enumerate(SENSE):
        out.texts.append(SimpleNamespace(plain=text, math=None, x=-1.9, y=low - 0.3 - 0.42 * n, side="left", role="note"))
    out.box = (-2.0, x + far + 1.0, low - 1.35, high + 0.2)
    return out


def _write(out: SimpleNamespace, plain: str, math_text: str | None, x: float, y: float, side: str = "center", role: str = "text") -> None:
    out.texts.append(SimpleNamespace(plain=plain, math=math_text, x=x, y=y, side=side, role=role))


def _arc(x: float, y: float, r: float, start: float, end: float, points: int = 72) -> list[tuple[float, float]]:
    angles = [math.radians(start + (end - start) * k / points) for k in range(points + 1)]
    return [(x + r * math.cos(a), y + r * math.sin(a)) for a in angles]


def _circle(out: SimpleNamespace, m: SimpleNamespace) -> tuple[float, float, float]:
    """El círculo con sus ejes. Devuelve hasta dónde llega: (a la derecha, arriba, abajo)."""
    s1, s2, R, C = m.sigma1.magnitude, m.sigma2.magnitude, m.radius, m.center
    x, t, theta = m.sigma_x.magnitude, m.tau_xy.magnitude, m.theta.magnitude
    first, last = min(s2, 0.0), max(s1, 0.0)
    scale = SPAN / (last - first) if last > first else 1.0
    broken = 0 < R * scale < SMALLEST                    # el origen queda muy lejos: el eje σ se corta
    if broken:
        scale = 1.6 / R
        place = lambda value: SPAN / 2 + 0.6 + (value - C) * scale
        axis = 0.0 if C > 0 else SPAN + 0.6
    else:
        place = lambda value: (value - first) * scale
        axis = place(0.0)
    r, c = R * scale, place(C)
    absolute = 0.0 if broken else m.tau_max.magnitude * scale
    top = max(r, absolute, 1.0)
    end = SPAN + 0.9

    out.lines += [([(-0.5, 0), (end, 0)], "axis"), ([(axis, -top - 0.35), (axis, top + 0.75)], "axis")]
    if broken:                                           # las dos rayitas de un eje cortado
        cut = axis + (0.45 if C > 0 else -0.45)
        out.lines += [([(cut + dx - 0.08, -0.16), (cut + dx + 0.08, 0.16)], "axis") for dx in (-0.06, 0.06)]
    unit = _label(m.unit)
    _write(out, "τ", "\\tau", axis - 0.22, top + 0.62)
    if m.outside and not broken:                         # el círculo de la tercera principal, que vale 0
        out.lines.append((_arc(place((first + last) / 2), 0, absolute, 0, 360), "guide"))
    # Los dos extremos del diámetro: X = (σ_x, −τ_xy) e Y = (σ_y, τ_xy). Los números de σ₁ y σ₂, al otro lado del eje.
    down = 1 if (t if x >= m.sigma_y.magnitude else -t) > 0 else -1
    _write(out, f"σ [{unit}]", f"\\sigma\\ [\\unit{{{_tex_unit(unit)}}}]", end - 0.35, -0.4 * down, "left")
    if r:
        out.lines.append((_arc(c, 0, r, 0, 360), "main"))
        ends = {"X": (place(x), -t * scale), "Y": (place(m.sigma_y.magnitude), t * scale)}
        out.lines.append((list(ends.values()), "accent"))
        for name, (px, py) in ends.items():
            out.dots.append((px, py, "accent"))
            ux, uy = (px - c) / r, py / r
            if abs(uy) < 0.2:                            # sobre el eje σ: al otro lado del número
                ux, uy = 0.7 * ux, down * (-1.2 if ux > 0 else 1.2)
            elif abs(ux) < 0.3:                          # arriba o abajo del todo: al lado de la τ máxima
                ux = 0.9 if _beside(place(0.0), c, broken)[0] == "right" else -0.9
            _write(out, name, name, px + 0.28 * ux, py + 0.28 * uy)
        _arc_2theta(out, c, r, theta)
        normal = (t * scale / r, abs(place(x) - c) / r)
        _write(out, "C", "C", c - 0.3 * abs(normal[0]) * (1 if normal[0] >= 0 else -1), -0.3 * max(normal[1], 0.75))
        _peaks(out, m, c, r, place, absolute, broken)
    else:
        out.dots.append((c, 0, "main"))
        if m.outside:
            _write(out, f"{tr('τ máx')} = {_text(m.tau_max.magnitude)}", f"\\tau_{{\\text{{{tr('máx')}}}}} = {_tex_num(m.tau_max.magnitude)}",
                   place((first + last) / 2) + 0.1, absolute + 0.28, "left")
    out.dots.append((c, 0, "main"))
    out.dots += [(place(value), 0, "main") for value in ({s1, s2} if r else ())]
    if r:
        _write(out, f"σ₁ = {_text(s1)}", f"\\sigma_1 = {_tex_num(s1)}", place(s1) + 0.1, 0.4 * down, "left")
        _write(out, f"σ₂ = {_text(s2)}", f"\\sigma_2 = {_tex_num(s2)}", place(s2) - 0.1, -0.4 * down, "right")
    else:
        _write(out, f"σ₁ = σ₂ = {_text(s1)}", f"\\sigma_1 = \\sigma_2 = {_tex_num(s1)}", c + 0.1, -0.35, "left")
    return end + 0.5, top + 0.9, -top - 0.75


def _arc_2theta(out: SimpleNamespace, c: float, r: float, theta: float) -> None:
    """El giro de X a σ₁ en el círculo: 2θ, en el mismo sentido que θ en la pieza."""
    if abs(theta) < 3:
        return
    near = 0.42 * r
    out.lines.append((_arc(c, 0, near, -2 * theta, 0, 24), "guide"))
    turn = 1 if theta > 0 else -1
    tip, back = (c + near, 0.0), math.radians(-turn * 90)
    for side in (-25, 25):
        a = back + math.radians(side)
        out.lines.append(([tip, (tip[0] + 0.2 * math.cos(a), tip[1] + 0.2 * math.sin(a))], "guide"))
    middle = math.radians(-theta)
    _write(out, "2θ", "2\\theta_p", c + (near + 0.32) * math.cos(middle), (near + 0.28) * math.sin(middle))


def _beside(axis: float, x: float, broken: bool) -> tuple[str, float]:
    """A qué lado de x va el número de la τ máxima, para no pisar el eje τ."""
    return ("right", -0.12) if not broken and axis - 2.2 < x < axis - 0.01 else ("left", 0.12)


def _peaks(out: SimpleNamespace, m: SimpleNamespace, c: float, r: float, place, absolute: float, broken: bool) -> None:
    """Los puntos más altos: la τ máxima del plano y, si es otra, la absoluta."""
    inside, value = _text(m.tau_plane.magnitude), _tex_num(m.tau_plane.magnitude)
    if m.outside:
        _write(out, tr("τ en el plano = {}", inside), f"\\tau_{{\\text{{{tr('plano')}}}}} = {value}", c, -r - 0.3)
        out.dots.append((c, -r, "main"))
        if not broken:
            x = place((min(m.sigma2.magnitude, 0.0) + max(m.sigma1.magnitude, 0.0)) / 2)
            out.dots.append((x, absolute, "guide"))
            _write(out, f"{tr('τ máx')} = {_text(m.tau_max.magnitude)}", f"\\tau_{{\\text{{{tr('máx')}}}}} = {_tex_num(m.tau_max.magnitude)}", x + 0.12, absolute + 0.28, "left")
        return
    out.dots.append((c, r, "main"))
    anchor, shift = _beside(place(0.0), c, broken)
    _write(out, f"{tr('τ máx')} = {inside}", f"\\tau_{{\\text{{{tr('máx')}}}}} = {value}", c + shift, r + 0.28, anchor)


def _element(out: SimpleNamespace, m: SimpleNamespace, x: float, y: float, angle: float, title: str) -> None:
    """El cuadradito girado `angle` grados con las tensiones de sus caras: flechas hacia donde van y su valor sin signo."""
    from sextant.modules.stresses import on_plane

    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    turned = lambda a, b: (x + a * c - b * s, y + a * s + b * c)
    out.lines.append(([turned(a, b) for a, b in ((-SIDE, -SIDE), (SIDE, -SIDE), (SIDE, SIDE), (-SIDE, SIDE), (-SIDE, -SIDE))], "main"))
    _write(out, title, None, x, y + SIDE + GAP + LONG + 0.75)
    size = max(abs(m.sigma1.magnitude), abs(m.sigma2.magnitude)) or 1.0
    (one, shear), (two, _) = on_plane(m, angle), on_plane(m, angle + 90)
    if angle:
        out.lines.append(([(x, y), (x + SIDE + GAP + LONG, y)], "guide"))        # el eje x, para ver el ángulo
    near, far = SIDE + GAP, SIDE + GAP + LONG
    for value, ends in ((one, ((1, 0), (-1, 0))), (two, ((0, 1), (0, -1)))):
        if abs(value) <= 1e-9 * size:
            continue
        for a, b in ends:
            inner, outer = turned(a * near, b * near), turned(a * far, b * far)
            out.arrows.append((inner, outer, "pull") if value > 0 else (outer, inner, "push"))
        a, b = ends[0]
        dx, dy = a * c - b * s, a * s + b * c            # hacia donde sale la flecha: el número, más lejos si va de lado
        beyond = far + 0.2 + 0.35 * abs(dx)
        _write(out, _text(abs(value)), _tex_num(abs(value)), x + dx * beyond, y + dy * beyond)
    if abs(shear) > 1e-9 * size:                         # τ_xy > 0: sube por la derecha y va a la derecha por arriba
        way, off, long = (1 if -shear > 0 else -1), SIDE + GAP / 2, 0.8 * SIDE
        for a, b, da, db in ((off, 0, 0, 1), (-off, 0, 0, -1), (0, off, 1, 0), (0, -off, -1, 0)):
            out.arrows.append((turned(a - da * long * way, b - db * long * way), turned(a + da * long * way, b + db * long * way), "shear"))
        _write(out, _text(abs(shear)), _tex_num(abs(shear)), *turned(SIDE + 0.45, SIDE + 0.3))


def mohr_plot(m: SimpleNamespace) -> SimpleNamespace:
    """El dibujo como gráfica: para el visor y para exportarlo."""
    drawn = scene(m)
    left, right, low, high = drawn.box
    names = [SimpleNamespace(kind="line", label=tr("círculo de Mohr"), tex="", xs=[], ys=[])]
    return SimpleNamespace(dim=2, labels=("σ", "τ"), series=names, scene=drawn, view=None, file="", size=(round(right - left, 1), round(high - low, 1)))


# --- En la pantalla ---

def _whole(m: SimpleNamespace) -> str:
    from sextant.modules.plot_format import scene_text

    title = f"σ₁ = {_stress(m.sigma1)} · σ₂ = {_stress(m.sigma2)} · σ_VM = {_stress(m.sigma_vm)}"
    lines = [title, *([place_text(m.point)] if m.point else []), "", columns(_values(m)), "", scene_text(scene(m)), *(f"  {text}" for text in SENSE), "", tr("PASOS"), *_text_steps(_steps(m, TEXT))]
    return "\n".join(lines).rstrip()


def leaves(value: SimpleNamespace, names: tuple = ()) -> list[tuple[tuple, SimpleNamespace]]:
    """[(('left', 'above'), estado)]: los estados de un punto donde algo cambia de golpe."""
    if value.stress != "pair":
        return [(names, value)]
    return [leaf for name in value.names for leaf in leaves(getattr(value, name), (*names, name))]


SIDES = {"above": tr("encima"), "below": tr("debajo"), "left": tr("izquierda"), "right": tr("derecha")}


def _pair_rows(value: SimpleNamespace) -> list[list[str]]:
    rows = [["", "σ_x", "τ_xy", "σ₁", "σ₂", "θ", "σ_VM", "σ_Tresca"]]
    return rows + [[" · ".join(SIDES[n] for n in names), *(_stress(q) for q in (m.sigma_x, m.tau_xy, m.sigma1, m.sigma2)), _degrees(m.theta.magnitude),
                    _stress(m.sigma_vm), _stress(m.sigma_tresca)] for names, m in leaves(value)]


def _pair_title(value: SimpleNamespace) -> str:
    m = max((m for _, m in leaves(value)), key=lambda m: m.sigma_vm.magnitude)
    return tr("{} estados en ese punto · el mayor σ_VM = {}", len(leaves(value)), _stress(m.sigma_vm))


def _pair(value: SimpleNamespace) -> str:
    names, _ = leaves(value)[0]
    ways = ".".join(SIDES[n] for n in names)
    return "\n".join([_pair_title(value), columns(_pair_rows(value)), tr("Cada uno, con su círculo y sus pasos: m.{}", ways)])


def _opposite(p: SimpleNamespace) -> str:
    """τ_φ con el signo de τ_xy, que es el contrario: '+30' si τ_φ vale −30."""
    return ("+" if p.tau.magnitude < 0 else "") + _text(-p.tau.magnitude)


def _plane_text(p: SimpleNamespace) -> str:
    way = tr("hacia la derecha de la normal") if p.tau.magnitude > 0 else tr("hacia la izquierda de la normal") if p.tau.magnitude < 0 else ""
    other = f" ({tr('en el convenio de τ_xy, {}', _opposite(p))})" if way else ""
    return tr("plano a {}", _degrees(p.angle.magnitude)) + f": σ_φ = {_stress(p.sigma)} · τ_φ = {_stress(p.tau)}{other}" + (f", {way}" if way else "")


def format_result(value) -> str | None:
    """Un estado de tensiones o un plano en texto; None si el valor no es de stresses.py."""
    kind = getattr(value, "stress", None) if isinstance(value, SimpleNamespace) else None
    return {"state": _whole, "plane": _plane_text, "pair": _pair}[kind](value) if kind else None


# --- LaTeX ---

def _tex_unit(unit: str) -> str:
    from sextant.latex import unit_latex

    return unit_latex(unit)


def _tex_num(value: float) -> str:
    return _tex_style().num(value)


COLORS = {"axis": "black", "main": "blue!60!black", "accent": "orange!80!black", "guide": "black!55", "pull": "blue!60!black",
          "push": "orange!80!black", "shear": "teal!70!black", "text": "black"}
PENS = {"axis": "thin", "main": "thick", "accent": "semithick", "guide": "thin, densely dashed"}


def picture(m: SimpleNamespace) -> str:
    """El círculo y los dos cuadraditos, en TikZ."""
    drawn = scene(m)
    point = lambda p: f"({p[0]:.3f}, {p[1]:.3f})"
    lines = []
    for points, role in drawn.lines:
        head = "-stealth, " if role == "axis" and len(points) == 2 and math.dist(*points) > 1 else ""
        joined = " -- ".join(map(point, points)) if len(points) < 9 or points[0] != points[-1] else " -- ".join(map(point, points[:-1])) + " -- cycle"
        lines.append(f"\\draw[{head}{PENS[role]}, {COLORS[role]}] {joined};")
    lines += [f"\\draw[-stealth, thick, {COLORS[role]}] {point(tail)} -- {point(tip)};" for tail, tip, role in drawn.arrows]
    lines += [f"\\fill[{COLORS[role]}] {point((x, y))} circle[radius=0.055];" for x, y, role in drawn.dots]
    anchors = {"left": "anchor=west, ", "right": "anchor=east, ", "center": ""}
    for t in drawn.texts:
        text = f"${t.math}$" if t.math else _tex_words(t.plain)
        lines.append(f"\\node[{anchors[t.side]}inner sep=1pt{', fill=white' if t.math else ''}] at {point((t.x, t.y))} {{{text}}};")
    return "\\begin{center}\n\\begin{tikzpicture}[font=\\footnotesize]\n" + "\n".join(lines) + "\n\\end{tikzpicture}\n\\end{center}"


def plain_math(tex: str) -> str:
    """La fórmula de un texto del dibujo para matplotlib, que no conoce siunitx: \\num{30} → 30."""
    tex = re.sub(r"\\num\{([^{}]*?)(?:e(-?\d+))?\}", lambda m: m[1] + (f"\\times 10^{{{m[2]}}}" if m[2] else ""), tex)
    tex = re.sub(r"\\unit\{([^{}]*)\}", r"\\mathrm{\1}", tex)
    return re.sub(r"\\text\{([^{}]*)\}", r"\\mathrm{\1}", tex)


def _pair_latex(value: SimpleNamespace) -> list[str]:
    from sextant.latex import table_tex

    w, rows = _tex_style(), []
    for names, m in leaves(value):
        numbers = [m.sigma_x, m.tau_xy, m.sigma1, m.sigma2, m.theta, m.sigma_vm, m.sigma_tresca]
        rows.append([_tex_words(" · ".join(SIDES[n] for n in names)), *(f"${w.num(q.magnitude)}$" for q in numbers)])
    unit = f" [$\\unit{{{_tex_unit(_label(leaves(value)[0][1].unit))}}}$]"
    head = ["", *(f"$\\{name}$" for name in ("sigma_x", "tau_{xy}", "sigma_1", "sigma_2")), "$\\theta_p$ [$\\unit{\\degree}$]", "$\\sigma_{\\text{VM}}$", "$\\sigma_{\\text{Tresca}}$"]
    return [table_tex([h + unit if h and "theta" not in h else h for h in head], rows, "l" + "r" * 7)]


def latex_result(value) -> tuple[str, list[str]] | None:
    """(el título, el dibujo, los valores y los pasos) en LaTeX; None si el valor no es de este módulo."""
    kind = getattr(value, "stress", None) if isinstance(value, SimpleNamespace) else None
    if kind is None:
        return None
    w = _tex_style()
    if kind == "plane":
        unit = _label(value.state.unit)
        tau = value.tau.magnitude
        other = f"\\ (\\text{{{_tex_words(tr('en el convenio de τ_xy, {}', ''))}}}{{{'+' if tau < 0 else ''}{w.num(-tau)}}})" if tau else ""
        return f"\\sigma_\\varphi = {w.qty(value.sigma.magnitude, unit)},\\quad \\tau_\\varphi = {w.qty(tau, unit)}{other}", []
    if kind == "pair":
        return f"\\text{{{_tex_words(_pair_title(value))}}}", _pair_latex(value)
    unit = _label(value.unit)
    title = f"\\sigma_1 = {w.qty(value.sigma1.magnitude, unit)},\\quad \\sigma_2 = {w.qty(value.sigma2.magnitude, unit)}"
    return title, [picture(value), _tex_values(_values(value)), *_tex_steps(_steps(value, w))]
