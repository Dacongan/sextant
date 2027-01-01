"""Vigas rectas: reacciones, leyes de N, V y M, tensiones, giros y flecha, también si son hiperestáticas.

Las cuentas las hace Beam, de SymPy, con fracciones exactas. Aquí se leen los datos, se comprueba que la viga se
sostiene y se pasa todo al convenio de clase:

    x, desde el extremo izquierdo · cargas, positivas hacia abajo · momentos aplicados, positivos en sentido horario
    N, positivo a tracción · V, si sube en la cara izquierda del corte · M, si tracciona la fibra de abajo

El axil no lo lleva Beam: se suma aparte. Cómo se enseña (los pasos, el dibujo, LaTeX) es cosa de beams_format.py.
"""

import math
from itertools import combinations
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.units import Q_

CATEGORY = tr("Vigas")
CATEGORY_ORDER = 82

# El signo de la flecha y del giro, en un solo sitio. Con 1, v es positiva hacia arriba, EI·v″ = M y el giro v′ es
# positivo en sentido antihorario. Con −1, v es positiva hacia abajo, EI·v″ = −M y el giro es positivo en sentido
# horario. De aquí salen los valores, los textos, el dibujo y el LaTeX.
UPWARD = 1
# Beam, con las fuerzas positivas hacia arriba, da V y M con el signo contrario al de clase.
FROM_BEAM = -1

BEAM_EXAMPLE = tr("viga(8 [m], apoyo(0 [m]), apoyo(8 [m]), carga(20 [kN], 4 [m]))")
SUPPORT_EXAMPLE = tr("apoyo(8 [m])")
FIXED_EXAMPLE = tr("empotrado(0 [m])")
HINGE_EXAMPLE = tr("rotula(4 [m])")
LOAD_EXAMPLE = tr("carga(20 [kN], 4 [m])")
DISTRIBUTED_EXAMPLE = tr("repartida(5 [kN/m], 0 [m], 8 [m])")
MOMENT_EXAMPLE = tr("momento(12 [kN*m], 3 [m])")
STEEL = tr("viga(…, seccion=s, E=210 [GPa])")


# --- Leer los datos ---

def _amount(value, name: str, unit: str, example: str) -> "pint.Quantity":
    """Una cantidad con su unidad; un 0 no la necesita."""
    if getattr(getattr(value, "magnitude", value), "free_symbols", None):
        # Con una incógnita sin valor no hay viga: con TypeError, Ctrl+R pasa a resolver con números.
        raise TypeError(tr("{} tiene que ser un número, no una expresión con {}", name, value))
    if not hasattr(value, "units") and value == 0:
        return Q_(0.0, unit)
    try:
        value.to(unit)
        found = Q_(float(value.magnitude), value.units)
    except Exception:         # sin unidad, otra unidad, un texto...
        raise ValueError(tr("{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}",
                            name, _shown(value), unit.replace("*", "·"), example)) from None
    if not math.isfinite(found.magnitude):
        raise ValueError(tr("{} tiene que ser un número finito", name))
    return found


def _shown(value) -> str:
    from sextant.format import format_result

    return format_result(value).split("\n")[0]


def _exact(value, unit: str):
    """La cantidad en esa unidad, como fracción: 0.1 [m] es 1/10 y no 0.1000000000000000055."""
    from sympy import Rational

    return Rational(f"{value.to(unit).magnitude:.15g}")


# --- Vínculos y cargas ---

def support(x: float, pinned: bool | None = None) -> SimpleNamespace:
    """Vínculo de una viga: apoyo en x. El primero es fijo y los demás, deslizantes; fijo=True lo cambia"""
    return SimpleNamespace(beam="support", x=_amount(x, "x", "m", SUPPORT_EXAMPLE), pinned=pinned)


def fixed(x: float) -> SimpleNamespace:
    """Vínculo de una viga: empotramiento, en uno de sus extremos"""
    return SimpleNamespace(beam="fixed", x=_amount(x, "x", "m", FIXED_EXAMPLE))


def hinge(x: float) -> SimpleNamespace:
    """Vínculo de una viga: rótula intermedia, donde M vale 0"""
    return SimpleNamespace(beam="hinge", x=_amount(x, "x", "m", HINGE_EXAMPLE))


def load(P: float, x: float, angle: float = 0) -> SimpleNamespace:
    """Carga de una viga: fuerza P hacia abajo en x; con angulo, inclinada esos grados desde la vertical hacia la derecha"""
    try:
        angle = float(angle.to("deg").magnitude if getattr(angle, "units", None) else angle)
    except Exception:
        raise ValueError(tr("{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}",
                            tr("El ángulo"), _shown(angle), "deg", tr("carga(20 [kN], 4 [m], angulo=30)"))) from None
    return SimpleNamespace(beam="load", P=_amount(P, "P", "kN", LOAD_EXAMPLE), x=_amount(x, "x", "m", LOAD_EXAMPLE), angle=angle)


def distributed(q: float, a: float | None = None, b: float | None = None, q2: float | None = None) -> SimpleNamespace:
    """Carga de una viga: repartida q hacia abajo, de a hasta b (o en toda la viga); con q2, trapecial de q a q2"""
    q = _amount(q, "q", "kN/m", DISTRIBUTED_EXAMPLE)
    return SimpleNamespace(beam="distributed", q=q, q2=q if q2 is None else _amount(q2, "q2", "kN/m", DISTRIBUTED_EXAMPLE),
                           a=None if a is None else _amount(a, "a", "m", DISTRIBUTED_EXAMPLE),
                           b=None if b is None else _amount(b, "b", "m", DISTRIBUTED_EXAMPLE))


def moment(M: float, x: float) -> SimpleNamespace:
    """Carga de una viga: momento M aplicado en x, positivo en sentido horario"""
    return SimpleNamespace(beam="moment", M=_amount(M, "M", "kN*m", MOMENT_EXAMPLE), x=_amount(x, "x", "m", MOMENT_EXAMPLE))


# --- Los datos de la viga, comprobados ---

def _force_unit(items: list) -> str:
    """La unidad de fuerza de los resultados: la de la primera carga puntual, o kN o N según las demás."""
    for item in items:
        if item.beam == "load" and item.P.magnitude:
            return str(item.P.units)
    units = [str((item.q if item.beam == "distributed" else item.M).units) for item in items if item.beam in ("distributed", "moment")]
    return "kilonewton" if not units or "kilo" in units[0] else "newton"


def _read(length, items: tuple) -> SimpleNamespace:
    """Los datos en fracciones exactas, todos en las mismas unidades. ValueError si algo no tiene sentido."""
    length = _amount(length, tr("La longitud"), "m", BEAM_EXAMPLE)
    if length.magnitude <= 0:
        raise ValueError(tr("{} tiene que ser mayor que 0", tr("La longitud")))
    for n, item in enumerate(items, 2):
        if getattr(item, "beam", None) not in ("support", "fixed", "hinge", "load", "distributed", "moment"):
            raise ValueError(tr("El dato {} no es un vínculo (apoyo, empotrado, rotula) ni una carga (carga, repartida, momento). "
                                "Se escribe así: {}", n, BEAM_EXAMPLE))
    unit, force = str(length.units), _force_unit(items)
    d = SimpleNamespace(L=_exact(length, unit), unit=unit, force=force, supports=[], hinges=[], loads=[])

    def place(value, what: str):
        x = _exact(value, unit)
        if not 0 <= x <= d.L:
            raise ValueError(tr("{} está en x = {}, fuera de la viga, que va de 0 a {}", what, _shown(value), _shown(length)))
        return x

    for item in items:
        if item.beam in ("support", "fixed"):
            x = place(item.x, tr("El apoyo") if item.beam == "support" else tr("El empotramiento"))
            if item.beam == "fixed" and x not in (0, d.L):
                raise ValueError(tr("El empotramiento tiene que estar en un extremo de la viga, y está en x = {}", _shown(item.x)))
            d.supports.append(SimpleNamespace(x=x, fixed=item.beam == "fixed", pinned=getattr(item, "pinned", True)))
        elif item.beam == "hinge":
            d.hinges.append(place(item.x, tr("La rótula")))
        elif item.beam == "load":
            P, x = _exact(item.P, force), place(item.x, tr("La carga de {}", _shown(item.P)))
            down, right = _components(P, item.angle)
            d.loads.append(SimpleNamespace(kind="load", P=P, x=x, angle=item.angle, down=down, right=right))
        elif item.beam == "moment":
            d.loads.append(SimpleNamespace(kind="moment", M=_exact(item.M, f"{force}*{unit}"),
                                           x=place(item.x, tr("El momento de {}", _shown(item.M))), right=0))
        else:
            what = tr("La carga repartida de {}", _shown(item.q))
            a, b = (default if value is None else place(value, what) for value, default in ((item.a, 0), (item.b, d.L)))
            if a >= b:
                raise ValueError(tr("{} tiene que acabar a la derecha de donde empieza: {}", what, DISTRIBUTED_EXAMPLE))
            d.loads.append(SimpleNamespace(kind="distributed", q=_exact(item.q, f"{force}/{unit}"), q2=_exact(item.q2, f"{force}/{unit}"),
                                           a=a, b=b, right=0))
    _check(d)
    return d


def _components(P, angle: float) -> tuple:
    """(lo que empuja hacia abajo, lo que empuja hacia la derecha)"""
    from sympy import Rational

    if angle % 90 == 0:                 # exactas: si no, una carga horizontal tendría un resto vertical
        turns = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[angle % 360]
        return P * turns[0], P * turns[1]
    a = math.radians(angle)
    return P * Rational(f"{math.cos(a):.15g}"), P * Rational(f"{math.sin(a):.15g}")


def _check(d: SimpleNamespace) -> None:
    """Nombra los apoyos A, B, C..., decide cuál es fijo y mira que nada caiga encima de lo que no debe."""
    if not any(_is_something(l) for l in d.loads):
        raise ValueError(tr("La viga no tiene cargas. Se escribe así: {}", BEAM_EXAMPLE))
    d.supports.sort(key=lambda s: s.x)
    d.hinges.sort()
    for places, text in (([s.x for s in d.supports], tr("Hay dos apoyos en x = {}")), (d.hinges, tr("Hay dos rótulas en x = {}"))):
        for one, two in zip(places, places[1:]):
            if one == two:
                raise ValueError(text.format(length_text(d, one)))
    for x in d.hinges:
        if x in (0, d.L):
            raise ValueError(tr("La rótula tiene que estar dentro de la viga, y está en un extremo: x = {}", length_text(d, x)))
        if any(l.kind == "moment" and l.x == x for l in d.loads):
            raise ValueError(tr("Hay un momento aplicado justo en la rótula de x = {}: ponlo un poco a un lado, "
                                "para que se sepa cuál de los dos trozos lo lleva", length_text(d, x)))
    for n, s in enumerate(d.supports):
        s.name = chr(ord("A") + n) if n < 26 else f"A{n - 25}"
    simple = [s for s in d.supports if not s.fixed]
    if any(s.pinned for s in simple):
        for s in simple:
            s.pinned = bool(s.pinned)
    else:      # sin decir nada: el primer apoyo es el fijo, si no hay un empotramiento que haga lo mismo
        free = not any(s.fixed for s in d.supports)
        for s in simple:
            s.pinned = free and s is simple[0] and s.pinned is None


def _is_something(l: SimpleNamespace) -> bool:
    """False si la carga vale 0."""
    return bool({"load": lambda: l.P, "moment": lambda: l.M, "distributed": lambda: l.q or l.q2}[l.kind]())


def length_text(d: SimpleNamespace, x) -> str:
    from sextant.format import number, unit_label

    return f"{number(float(x))} {unit_label(Q_(1, d.unit).units)}"


def couple_label(d: SimpleNamespace, power: int = 1) -> str:
    """'kN·m', o 'N·mm²' con power=2: la fuerza delante, como en clase."""
    from sextant.format import unit_label

    return f"{unit_label(Q_(1, d.force).units)}·{unit_label(Q_(1, d.unit).units)}{['', '', '²', '³'][power]}"


# --- Equilibrio ---

def links(d: SimpleNamespace) -> list[tuple]:
    """Lo que impiden los vínculos en vertical: ('R', x, 'A'), que suba o baje, y ('M', x, 'A'), que gire."""
    return [(kind, s.x, s.name) for s in d.supports for kind in (("R", "M") if s.fixed else ("R",))]


def balance(d: SimpleNamespace, held: list) -> "sympy.Matrix":
    """Lo que pone cada vínculo en ΣF = 0, en ΣM = 0 y en el M = 0 de cada rótula, una fila por ecuación."""
    from sympy import Matrix

    rows = [[int(kind == "R") for kind, *_ in held], [x if kind == "R" else -1 for kind, x, _ in held]]
    rows += [[0 if x > h else x - h if kind == "R" else -1 for kind, x, _ in held] for h in d.hinges]
    return Matrix(rows)


def _check_stable(d: SimpleNamespace, held: list) -> None:
    """ValueError si la viga se puede mover: faltan vínculos o están mal repartidos."""
    needed = 2 + len(d.hinges)
    if not held:
        raise ValueError(tr("La viga no tiene apoyos: se cae. Se escribe así: {}", BEAM_EXAMPLE))
    if len(held) < needed:
        missing = needed - len(held)
        if not d.hinges:
            raise ValueError(tr("Con un solo apoyo, la viga gira a su alrededor: es un mecanismo. Falta otro apoyo o un empotramiento"))
        raise ValueError(tr("La viga es un mecanismo: con {} rótulas hacen falta {} vínculos verticales y hay {}. Faltan {}",
                            len(d.hinges), needed, len(held), missing) if len(d.hinges) > 1 else
                         tr("La viga es un mecanismo: con una rótula hacen falta {} vínculos verticales y hay {}. Faltan {}",
                            needed, len(held), missing))
    if balance(d, held).rank() < needed:
        raise ValueError(tr("La viga es un mecanismo: los apoyos están mal repartidos y un trozo se puede mover. "
                            "Cada trozo entre rótulas tiene que estar sujeto"))
    if not any(s.fixed or s.pinned for s in d.supports):
        raise ValueError(tr("Todos los apoyos son deslizantes y la viga se puede mover en horizontal: uno tiene que ser fijo"))


def _solve(d: SimpleNamespace, held: list, loads: list) -> tuple[list, "Beam"]:
    """(lo que hace cada vínculo, la viga resuelta por SymPy con EI = 1).

    Fuerzas positivas hacia arriba y momentos en sentido horario. `loads`: las de _read(), o los propios vínculos
    quitados, ('R' o 'M', x, nombre), con valor 1.
    """
    from sympy import Symbol
    from sympy.physics.continuum_mechanics.beam import Beam

    beam, unknowns = Beam(d.L, 1, 1), []
    for n, (kind, x, _) in enumerate(held):
        unknowns.append(Symbol(f"{kind}{n}"))
        beam.apply_load(unknowns[-1], x, -1 if kind == "R" else -2)
    beam.bc_deflection = [(x, 0) for kind, x, _ in held if kind == "R"]
    beam.bc_slope = [(x, 0) for kind, x, _ in held if kind == "M"]
    for x in d.hinges:
        beam.apply_rotation_hinge(x)
    for l in loads:
        if isinstance(l, tuple):
            beam.apply_load(1, l[1], -1 if l[0] == "R" else -2)
        elif l.kind == "load":
            beam.apply_load(-l.down, l.x, -1)
        elif l.kind == "moment":
            beam.apply_load(l.M, l.x, -2)
        else:
            beam.apply_load(-l.q, l.a, 0, end=l.b)
            if l.q != l.q2:
                beam.apply_load(-(l.q2 - l.q) / (l.b - l.a), l.a, 1, end=l.b)
    beam.solve_for_reaction_loads(*unknowns)
    return [beam.reaction_loads[u] for u in unknowns], beam


def _horizontal(d: SimpleNamespace) -> dict:
    """{nombre: fuerza horizontal, positiva hacia la derecha} de los vínculos que la dan.

    Entre dos que sujetan, una carga se reparte como en una barra biempotrada de EA constante.
    """
    holding = [s for s in d.supports if s.fixed or s.pinned]
    found = {s.name: 0 for s in holding}
    for l in d.loads:
        if not l.right:
            continue
        left = [s for s in holding if s.x <= l.x]
        right = [s for s in holding if s.x > l.x]
        if left and right and left[-1].x < l.x:
            one, two = left[-1], right[0]
            found[one.name] -= l.right * (two.x - l.x) / (two.x - one.x)
            found[two.name] -= l.right * (l.x - one.x) / (two.x - one.x)
        else:
            found[(left[-1] if left else right[0]).name] -= l.right
    return found


# --- Las leyes: un polinomio por tramo, [término en 1, en x, en x²...] ---

def _law(expr, beam, x0) -> list:
    """Lo que vale una expresión de Beam en el tramo que empieza en x0."""
    import sympy as sp

    x = beam.variable
    terms = {f: (x - f.args[1]) ** f.args[2] if f.args[2] >= 0 and f.args[1] <= x0 else 0 for f in expr.atoms(sp.SingularityFunction)}
    return sp.Poly(sp.expand(expr.xreplace(terms)), x).all_coeffs()[::-1]


def _tidy(law: list, sign: int = 1) -> list:
    law = [sign * c for c in law]
    while len(law) > 1 and not law[-1]:
        law.pop()
    return law


def _cuts(d: SimpleNamespace) -> list:
    """Donde puede cambiar una ley: los extremos, los vínculos y las cargas."""
    places = {0, d.L, *(s.x for s in d.supports), *d.hinges}
    for l in d.loads:
        places |= {l.a, l.b} if l.kind == "distributed" else {l.x}
    return sorted(places)


def _pieces(d: SimpleNamespace, beam, horizontal: dict, elastic: bool) -> list[SimpleNamespace]:
    """Los tramos, con sus leyes N, V y M y, si se piden, las de EI·giro y EI·flecha con el signo de UPWARD."""
    cuts, found = _cuts(d), []
    shear, bending = beam.shear_force(), beam.bending_moment()
    slope, v = (beam.slope(), beam.deflection()) if elastic else (None, None)
    where = {s.name: s.x for s in d.supports}
    for a, b in zip(cuts, cuts[1:]):
        N = -sum(H for name, H in horizontal.items() if where[name] <= a) - sum(l.right for l in d.loads if l.right and l.x <= a)
        found.append(SimpleNamespace(a=a, b=b, N=[N], V=_tidy(_law(shear, beam, a), FROM_BEAM), M=_tidy(_law(bending, beam, a), FROM_BEAM)))
        if elastic:
            found[-1].slope, found[-1].v = _tidy(_law(slope, beam, a), UPWARD), _tidy(_law(v, beam, a), UPWARD)
    return found


def merged(pieces: list, names: tuple) -> list[SimpleNamespace]:
    """Los tramos, juntando los seguidos con las mismas leyes: una rótula no las interrumpe."""
    found = []
    for p in pieces:
        if found and all(getattr(found[-1], name) == getattr(p, name) for name in names):
            found[-1].b = p.b
        else:
            found.append(SimpleNamespace(**vars(p)))
    return found


def at(law: list, x):
    """El valor de una ley en x."""
    return sum(c * x**n for n, c in enumerate(law))


def sides(pieces: list, name: str, x) -> tuple:
    """(valor justo a la izquierda, valor justo a la derecha) de x; en un extremo, los dos son el de dentro."""
    left = next((p for p in pieces if p.a < x <= p.b), pieces[0])
    right = next((p for p in pieces if p.a <= x < p.b), pieces[-1])
    return at(getattr(left, name), x), at(getattr(right, name), x)


def turning_points(pieces: list, name: str) -> list[tuple[float, float]]:
    """[(x, valor)] donde una ley puede ser máxima: los dos lados de cada corte y donde su derivada se anula."""
    import numpy as np

    found = []
    for p in pieces:
        law = getattr(p, name)
        slope = [float(n * c) for n, c in enumerate(law)][1:]
        roots = np.roots(slope[::-1]) if any(slope[1:]) else []
        inside = [x.real for x in roots if abs(x.imag) < 1e-9 * float(p.b)]          # las complejas no son ningún punto
        inside = sorted(x for x in inside if float(p.a) < x < float(p.b))
        found += [(x if x in (p.a, p.b) else float(x), at(law, x)) for x in (p.a, *inside, p.b)]
    return [(float(x), float(value)) for x, value in found]


def largest(points: list[tuple[float, float]], sign: int = 0) -> tuple[float, float]:
    """El punto de mayor valor absoluto, el primero si hay varios; con sign, solo entre los de ese signo."""
    size = max((abs(v) if not sign else sign * v for _, v in points), default=0)
    return next(((x, v) for x, v in points if (abs(v) if not sign else sign * v) >= size * (1 - 1e-12) and size > 0), (points[0][0], 0.0))


# --- La viga ---

def beam(length: float, *items: SimpleNamespace, section: SimpleNamespace = None, E: float | None = None,
         sigma_e: float | None = None, gamma_M: float | None = None) -> SimpleNamespace:
    """Viga recta con sus vínculos y cargas: reacciones, N, V y M; con seccion, σ y τ, y con E, giros y flecha"""
    if section is not None and getattr(section, "section", None) != "whole":
        raise ValueError(tr("La sección tiene que ser el resultado de seccion(…). Se escribe así: {}", STEEL))
    if E is not None:
        E = _amount(E, "E", "GPa", STEEL)
        if E.magnitude <= 0:
            raise ValueError(tr("{} tiene que ser mayor que 0", "E"))
    if section is None and (E is not None or sigma_e is not None or gamma_M is not None):
        raise ValueError(tr("Falta la sección: sin ella no hay tensiones ni flecha. Se escribe así: {}", STEEL))
    d = _read(length, items)
    held = links(d)
    _check_stable(d, held)
    reactions, solved = _solve(d, held, d.loads)
    horizontal = _horizontal(d)
    elastic = section is not None and E is not None
    r = SimpleNamespace(beam="whole", data=d, held=held, reactions=reactions, horizontal=horizontal, elastic=elastic, sec=section,
                        pieces=_pieces(d, solved, horizontal, elastic), released=None,
                        surplus=len(held) - 2 - len(d.hinges), across=max(len(horizontal) - 1, 0))
    _check_balance(r)
    _attributes(r)
    if section is not None:
        _stresses(r, section, sigma_e, gamma_M)
    if elastic:
        _elastic(r, E)
    return r


def _check_balance(r: SimpleNamespace) -> None:
    """La viga entera, comprobada aparte: después del último corte, V y M tienen que valer lo que cierra el equilibrio."""
    d = r.data
    ending = [(kind, value) for (kind, x, _), value in zip(r.held, r.reactions) if x == d.L]
    loads = [l for l in d.loads if l.kind != "distributed" and l.x == d.L]
    force = sum(value for kind, value in ending if kind == "R") - sum(l.down for l in loads if l.kind == "load")
    turn = sum(value for kind, value in ending if kind == "M") + sum(l.M for l in loads if l.kind == "moment")
    N = sum(r.horizontal.get(s.name, 0) for s in d.supports if s.x == d.L) + sum(l.right for l in loads)
    last = r.pieces[-1]
    hinged = [at(p.M, x) for x in d.hinges for p in r.pieces if x in (p.a, p.b)]
    if at(last.V, d.L) + force != 0 or at(last.M, d.L) + turn != 0 or last.N[0] != N or any(hinged):
        raise ValueError(tr("Las cuentas de esta viga no cierran: es un fallo de Sextant, y no de tus datos"))


def _attributes(r: SimpleNamespace) -> None:
    """Los resultados con su unidad: RA, HA, MA, Mmax, xMmax, Vmax... y las funciones N(x), V(x) y M(x)."""
    d = r.data
    couple = f"{d.force}*{d.unit}"
    for (kind, x, name), value in zip(r.held, r.reactions):
        if kind == "R":
            setattr(r, f"R{name}", Q_(float(value), d.force))
        else:                  # M_A es el flector en el empotramiento, con su signo
            setattr(r, f"M{name}", Q_(float(value if x == 0 else -value), couple))
    if any(l.right for l in d.loads):
        for name, value in r.horizontal.items():
            setattr(r, f"H{name}", Q_(float(value), d.force))
    r.points = {name: turning_points(r.pieces, name) for name in ("N", "V", "M")}
    for name, unit in (("N", d.force), ("V", d.force), ("M", couple)):
        x, value = largest(r.points[name])
        setattr(r, f"{name}max", Q_(value, unit))
        setattr(r, f"x{name}max", Q_(x, d.unit))
        setattr(r, name, _reader(r, name, unit))


def _reader(r: SimpleNamespace, name: str, unit: str, size: float = 1):
    """La función que lee una ley: v.M(3 [m]). Donde salta, da los dos valores, el de la izquierda y el de la derecha."""
    def read(x):
        import numpy as np

        d = r.data
        found = _exact(_amount(x, "x", "m", f"v.{name}(3 [m])"), d.unit)
        if not 0 <= found <= d.L:
            raise ValueError(tr("x = {} está fuera de la viga, que va de 0 a {}", _shown(x), length_text(d, d.L)))
        left, right = (float(value) * size for value in sides(r.pieces, name, found))
        return Q_(left, unit) if left == right else Q_(np.array([left, right]), unit)
    return read


# --- Tensiones ---

def _stresses(r: SimpleNamespace, s: SimpleNamespace, sigma_e, gamma_M) -> None:
    """σ en las dos fibras extremas, τ con el Q de la sección y el flujo rasante entre piezas."""
    d = r.data
    A, W1, W2, I = (getattr(s, name).to(f"{d.unit}**{n}").magnitude for name, n in (("A", 2), ("W1", 3), ("W2", 3), ("Iz", 4)))
    stress = f"{d.force}/{d.unit}**2"
    # Donde σ puede ser máxima: los extremos de M. N solo salta en los cortes, que también están.
    spots = [(x, float(p.N[0]), M) for p in r.pieces for x, M in turning_points([p], "M")]
    places = [(x, N / A - M / W1, tr("arriba"), M, N) for x, N, M in spots] + [(x, N / A + M / W2, tr("abajo"), M, N) for x, N, M in spots]
    size = max(abs(place[1]) for place in places)
    r.worst = next(place for place in places if abs(place[1]) >= size * (1 - 1e-12))
    r.sigma, r.xsigma = Q_(size, stress).to("MPa"), Q_(r.worst[0], d.unit)
    pull, push = max(p[1] for p in places), min(p[1] for p in places)
    r.sigma_t, r.sigma_c = (Q_(value, stress).to("MPa") for value in (max(pull, 0.0), min(push, 0.0)))

    V = abs(r.Vmax)
    r.cut = _widest_shear(s)
    b = min(r.cut.b1, r.cut.b2)
    r.width = b
    r.tau = (V * abs(r.cut.Q) / (s.Iz * b)).to("MPa")
    r.joints = [(first, second, s.Q(Q_(y, s.unit))) for first, second, y in _joints(s)]
    flows = [(V * abs(cut.Q) / s.Iz).to("N/mm") for *_, cut in r.joints]
    if flows:
        r.f, r.flows = max(flows), flows

    from sextant.modules.stresses import beam_point, read_limit, worst_point

    r.sigma_e, r.gamma_M = read_limit(sigma_e, gamma_M, STEEL.replace("E=210 [GPa]", "sigma_e=275 [MPa]"))
    if r.sigma_e is not None:
        if size:
            r.eta = float((r.sigma_e / r.sigma).to("").magnitude)
        r.sigma_adm = r.sigma_e / (r.gamma_M or 1)
        r.W = (abs(r.Mmax) / r.sigma_adm).to(f"{s.unit}**3")
    from sextant.modules.sections_format import SKEW

    notes = [note for note in (getattr(s, "notice", None), SKEW if s.axes.Izy else None) if note]
    if notes:
        r.notice = " · ".join(notes)
    r.worst_point = worst_point(r)
    r.sigma_vm = r.worst_point.sigma_vm
    if hasattr(r.worst_point, "eta_vm"):
        r.eta_vm = r.worst_point.eta_vm
    r.mohr = lambda x=None, y=None: beam_point(r, x, y)


def _widest_shear(s: SimpleNamespace) -> SimpleNamespace:
    """El corte de la sección donde Q/b es mayor: el eje neutro, salvo que cerca haya una fibra más estrecha."""
    import numpy as np

    def size(cut) -> float:
        b = min(cut.b1, cut.b2).magnitude
        return abs(cut.Q.magnitude) / b if b > 0 else 0.0

    neutral = s.Q()
    heights = {y for low, high in zip(s.levels, s.levels[1:]) for y in np.linspace(low, high, 25)}
    cuts = [s.Q(Q_(float(y), s.unit)) for y in heights if 0 < y < s.axes.h]
    best = max(cuts, key=size, default=neutral)
    return best if size(best) > size(neutral) * (1 + 1e-6) else neutral


def _joints(s: SimpleNamespace) -> list[tuple[int, int, float]]:
    """[(pieza de arriba, pieza de abajo, y)]: donde una pieza se apoya entera sobre otra, de canto a canto."""
    from sextant.modules.sections import _levels

    ends = [(n, *(levels[0], levels[-1])) for n, piece in enumerate(s.pieces, 1) if not piece.hole for levels in [_levels(piece.shapes)]]
    near = 1e-9 * s.axes.h
    found = [(n, m, bottom) for n, _, bottom in ends for m, top, _ in ends if n != m and abs(bottom - top) <= near]
    return sorted(found, key=lambda joint: joint[2])


# --- La elástica ---

def _elastic(r: SimpleNamespace, E) -> None:
    """La flecha y el giro, con su signo: el que dice UPWARD."""
    d = r.data
    r.E = E
    r.EI = (E * r.sec.Iz).to(f"{d.force}*{d.unit}**2")
    size = 1 / r.EI.magnitude
    millimeters = float(Q_(1, d.unit).to("mm").magnitude)
    r.points["v"], r.points["slope"] = turning_points(r.pieces, "v"), turning_points(r.pieces, "slope")
    x, v = largest(r.points["v"])
    r.deflection, r.xdeflection = Q_(v * size * millimeters, "mm"), Q_(x, d.unit)
    r.slope, r.v = _reader(r, "slope", "rad", size), _reader(r, "v", "mm", size * millimeters)
    r.millimeters = size * millimeters          # de EI·v, en las unidades de la viga, a la flecha en mm


# --- Las hiperestáticas, con el método de clase: quitar vínculos, superposición y compatibilidad ---

def release(r: SimpleNamespace) -> SimpleNamespace:
    """Los vínculos que se quitan y lo que se mueven sus puntos, con EI = 1. Se calcula una vez, cuando hace falta.

    Se quitan primero los apoyos de en medio, luego los de los extremos y por último los empotramientos.
    """
    if r.released is not None:
        return r.released
    d, needed = r.data, 2 + len(r.data.hinges)
    inner = {s.name for s in d.supports[1:-1]}
    fixed_ones = {s.name for s in d.supports if s.fixed}
    order = sorted(range(len(r.held)), key=lambda n: (r.held[n][2] in fixed_ones, r.held[n][2] not in inner, -r.held[n][1], r.held[n][0] == "M"))
    for chosen in combinations(order, r.surplus):
        kept = [link for n, link in enumerate(r.held) if n not in chosen]
        if balance(d, kept).rank() == needed:
            break
    removed = [r.held[n] for n in chosen]

    def moves(loads: list) -> list:
        """Cuánto se mueve la viga en los vínculos quitados: sube, o gira en sentido antihorario."""
        _, solved = _solve(d, kept, loads)
        slope, v = solved.slope(), solved.deflection()
        cuts = _cuts(d)
        found = []
        for kind, x, _ in removed:
            start = max((a for a in cuts if a < x), default=0)          # el tramo de su izquierda
            found.append(at(_law(v if kind == "R" else slope, solved, start), x))
        return found

    working = [l for l in d.loads if l.kind != "load" or l.down]
    r.released = SimpleNamespace(removed=removed, kept=kept, loads=[(l, moves([l])) for l in working],
                                 units=[moves([link]) for link in removed],
                                 values=[r.reactions[n] for n in chosen])
    return r.released


# --- Los diagramas ---

SAMPLES = 40           # puntos de cada tramo
CM = (12.0, 3.6)       # ancho y alto de cada diagrama al exportar


def diagrams(r: SimpleNamespace) -> SimpleNamespace:
    """N (si la hay), V, M y la deformada (si hay E), una debajo de otra, para el visor de gráficas y para exportarlas."""
    from sextant.format import unit_label

    d = r.data
    label = lambda unit: unit_label(Q_(1, unit).units)
    laws = [("V", label(d.force), 1, False), ("M", couple_label(d), 1, True)]    # M, en el lado de la fibra traccionada
    if any(p.N[0] for p in r.pieces):
        laws.insert(0, ("N", label(d.force), 1, False))
    if r.elastic:
        laws.append(("v", "mm", r.millimeters, UPWARD < 0))
    panels = [_panel(r, name, unit, size, flip) for name, unit, size, flip in laws]
    return SimpleNamespace(dim=2, labels=panels[-1].labels, series=[p.series[0] for p in panels], panels=panels, view=None, file="",
                           size=(CM[0], CM[1] * len(panels)))


def _panel(r: SimpleNamespace, name: str, unit: str, size: float, flip: bool) -> SimpleNamespace:
    """Un diagrama: la curva, cerrada en los extremos salvo la deformada, y los valores que se escriben. flip: positivo hacia abajo."""
    from sextant.format import unit_label

    d, xs, ys = r.data, [], []
    for p in r.pieces:
        a, b, law = float(p.a), float(p.b), [float(c) for c in getattr(p, name)]
        places = [a, b] if len(law) < 3 and name != "v" else [a + (b - a) * k / SAMPLES for k in range(SAMPLES + 1)]
        xs += places
        ys += [size * at(law, x) for x in places]
    if name != "v":
        xs, ys = [0.0, *xs, float(d.L)], [0.0, *ys, 0.0]
    axis = f"x [{unit_label(Q_(1, d.unit).units)}]"
    return SimpleNamespace(
        dim=2, name=name, flip=flip, labels=(axis, f"{name} [{unit}]"), tex_labels=(axis.replace("x", "$x$", 1), f"${name}$ [{unit}]"),
        xlim=(0.0, float(d.L)), series=[SimpleNamespace(kind="line", label=name, tex=f"${name}$", xs=xs, ys=ys)],
        marks=_marks(r, name, size))


def _marks(r: SimpleNamespace, name: str, size: float) -> list[tuple[str, float, float, str]]:
    """[(valor, x, y, lado)] de los puntos importantes: los saltos, los extremos y las puntas. Ninguno repetido ni pisado."""
    from sextant.format import number

    points, L = [], float(r.data.L)
    for p in merged(r.pieces, (name,)):
        spots = turning_points([p], name)
        # Si la ley es constante, un solo número, en medio.
        points += spots if len(getattr(p, name)) > 1 else [((float(p.a) + float(p.b)) / 2, spots[0][1])]
    top = max(abs(y) for _, y in r.points[name])
    if not top:
        return []
    first = [largest(points, 1), largest(points, -1)]          # los dos máximos, siempre
    if name == "v":            # de la deformada, solo los extremos de la viga y donde la tangente es horizontal
        points = [r.points[name][0], r.points[name][-1], *(point for p in r.pieces for point in turning_points([p], name)[1:-1])]
    found = []
    for x, y in [point for point in first if point[1]] + sorted(points, key=lambda point: -abs(point[1])):
        if abs(y) < 0.02 * top:
            continue
        cut = next((c for c in _cuts(r.data) if abs(float(c) - x) < 1e-9 * L), None)
        left, right = (float(v) for v in sides(r.pieces, name, x if cut is None else cut))
        if abs(left - right) > 1e-9 * top:             # en un salto, cada número de su lado
            side = "right" if abs(left - y) < 1e-9 * top else "left"
            if left * right < 0 and _height(r, name, x, y, side, top) != y:      # ahí lo pisa la curva: al otro lado del salto no hay nada
                side = "left" if side == "right" else "right"
        else:                                          # en una cuesta, donde la curva no lo pisa
            before, after = (abs(float(sides(r.pieces, name, min(max(x + step, 0), L))[0])) - abs(y) for step in (-0.02 * L, 0.02 * L))
            side = "left" if before > 0 > after else "right" if after > 0 > before else "center"
        side = "left" if x < 0.04 * L else "right" if x > 0.96 * L else side
        span = {"left": (x, x + 0.1 * L), "right": (x - 0.1 * L, x), "center": (x - 0.05 * L, x + 0.05 * L)}[side]
        place = _height(r, name, x, y, side, top)
        if any(span[0] < end and start < span[1] and abs(place - height) < 0.22 * top for *_, height, _, (start, end) in found):
            continue
        flat = [p for p in merged(r.pieces, (name,)) if len(getattr(p, name)) == 1 and float(p.a) <= x <= float(p.b)]
        if any(abs(y - height) < 1e-9 * top and any(float(p.a) <= other <= float(p.b) for p in flat) for _, other, height, *_ in found):
            continue                                   # el mismo número, en el mismo tramo constante
        found.append((number(y * size), x, place, side, span))
    return [(text, x, y * size, side) for text, x, y, side, _ in found]


def _height(r: SimpleNamespace, name: str, x: float, y: float, side: str, top: float) -> float:
    """A qué altura va el número: en su punto o, si la curva sube por ese lado y lo pisaría, al otro lado del eje."""
    step = {"left": 0.05, "right": -0.05, "center": 0}[side] * float(r.data.L)
    beside = float(sides(r.pieces, name, min(max(x + step, 0), r.data.L))[0])
    return -1e-9 * y if beside * y > 0 and abs(beside) > abs(y) + 0.02 * top else y
