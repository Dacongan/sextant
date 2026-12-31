"""Tensiones en un punto: planos inclinados, círculo de Mohr, tensiones principales, Von Mises y Tresca.

El estado es de tensión plana, con el convenio de clase:

    σ, positiva a tracción · τ_xy, positiva si sube en la cara derecha · ángulos, en sentido antihorario desde el eje x
    τ_φ, la del plano girado φ, positiva hacia la derecha de su normal: tiende a girar la pieza en sentido horario

Con ese τ_φ hacia arriba, girar φ en la pieza es girar 2φ en el círculo, en el mismo sentido. La tercera tensión
principal, perpendicular al papel, vale 0 y cuenta: si σ₁ y σ₂ tienen el mismo signo, la τ máxima y Tresca salen de ella.

También da el estado de un punto de una viga, y busca el de mayor Von Mises. Cómo se enseña es cosa de stresses_format.py.
"""

import math
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.beams import _amount, _exact, _shown, length_text, sides
from sextant.modules.units import Q_

CATEGORY = tr("Tensiones")
CATEGORY_ORDER = 83

MOHR_EXAMPLE = "mohr(80 [MPa], -20 [MPa], 30 [MPa])"
LIMIT_EXAMPLE = "mohr(80 [MPa], -20 [MPa], 30 [MPa], sigma_e=275 [MPa], gamma_M=1.05)"
POINT_EXAMPLE = tr("v.mohr(3 [m], 5 [cm]), con y desde arriba; o v.mohr(), el punto con mayor Von Mises")

TINY = 1e-12           # diferencia que ya no cuenta, en proporción a la tensión más grande
FIBRES = 13            # fibras que se miran entre cada dos esquinas de la sección
# El signo de τ_xy en una viga, en un solo sitio. V positivo baja por la cara derecha del trozo y τ_xy es positiva si sube.
SHEAR_SIGN = -1


# --- El estado de un punto ---

def mohr(sx: float, sy: float = 0, txy: float = 0, sigma_e: float | None = None, gamma_M: float | None = None) -> SimpleNamespace:
    """Círculo de Mohr: tensiones principales, τ máxima, Von Mises y Tresca con σ_x, σ_y y τ_xy (+ si sube en la cara derecha)"""
    given = [_amount(value, name, "MPa", MOHR_EXAMPLE) for value, name in ((sx, "σ_x"), (sy, "σ_y"), (txy, "τ_xy"))]
    unit = str(next((q.units for q in given if q.magnitude), given[0].units))
    return _state(*(q.to(unit).magnitude for q in given), unit, *read_limit(sigma_e, gamma_M, LIMIT_EXAMPLE))


def read_limit(sigma_e, gamma_M, example: str) -> tuple:
    """(σ_e, γ_M), comprobados; None el que no se dé."""
    if gamma_M is not None and (sigma_e is None or not float(gamma_M) > 0):
        raise ValueError(tr("gamma_M es un número mayor que 0 y va con el límite elástico: sigma_e=275 [MPa], gamma_M=1.05"))
    if sigma_e is not None:
        sigma_e = _amount(sigma_e, "sigma_e", "MPa", example)
        if sigma_e.magnitude <= 0:
            raise ValueError(tr("{} tiene que ser mayor que 0", "sigma_e"))
    return sigma_e, None if gamma_M is None else float(gamma_M)


def _turned(angle: float) -> float:
    """El mismo plano, con su ángulo entre −90° (sin él) y 90°."""
    return angle - 180 * math.ceil((angle - 90) / 180 - 1e-12) + 0.0


def _state(sx: float, sy: float, txy: float, unit: str, sigma_e=None, gamma_M=None) -> SimpleNamespace:
    """Todo lo que se sabe de un estado de tensión plana, con números en `unit`."""
    size = max(abs(sx), abs(sy), abs(txy))
    clean = lambda value: 0.0 if abs(value) <= TINY * size else float(value)
    center, radius = clean((sx + sy) / 2), clean(math.hypot((sx - sy) / 2, txy))
    s1, s2 = clean(center + radius), clean(center - radius)
    theta = _turned(math.degrees(math.atan2(2 * txy, sx - sy)) / 2) if radius else 0.0
    largest, smallest = max(s1, s2, 0.0), min(s1, s2, 0.0)       # la tercera principal vale 0
    absolute = (largest - smallest) / 2
    vm = math.sqrt(max(sx**2 - sx * sy + sy**2 + 3 * txy**2, 0.0))

    m = SimpleNamespace(stress="state", unit=unit, center=center, radius=radius, point=None, gamma_M=gamma_M, sigma_e=sigma_e,
                        outside=absolute > radius * (1 + 1e-9), theta=Q_(theta, "deg"))
    for name, value in (("sigma_x", sx), ("sigma_y", sy), ("tau_xy", txy), ("sigma1", s1), ("sigma2", s2), ("tau_plane", radius),
                        ("tau_max", absolute), ("sigma_vm", vm), ("sigma_tresca", 2 * absolute)):
        setattr(m, name, Q_(float(value), unit))
    if sigma_e is not None:
        limit = sigma_e.to(unit).magnitude
        m.sigma_adm = Q_(limit / (gamma_M or 1), unit)
        if size:
            m.eta_vm, m.eta_tresca = limit / vm, limit / (2 * absolute)
    m.plane = lambda angle: _plane(m, angle)
    return m


def on_plane(m: SimpleNamespace, angle: float) -> tuple[float, float]:
    """(σ_φ, τ_φ) en el plano cuya normal está a `angle` grados del eje x."""
    sx, sy, txy = (q.magnitude for q in (m.sigma_x, m.sigma_y, m.tau_xy))
    c, s = math.cos(math.radians(2 * angle)), math.sin(math.radians(2 * angle))
    return (sx + sy) / 2 + (sx - sy) / 2 * c + txy * s, (sx - sy) / 2 * s - txy * c


def _plane(m: SimpleNamespace, angle) -> SimpleNamespace:
    try:
        angle = float(angle.to("deg").magnitude if getattr(angle, "units", None) else angle)
    except Exception:
        raise ValueError(tr("{} no puede ser «{}»: lleva una unidad como [{}]. Se escribe así: {}",
                            tr("El ángulo"), _shown(angle), "deg", f"m.{tr('plano')}(25)")) from None
    size = max(abs(q.magnitude) for q in (m.sigma_x, m.sigma_y, m.tau_xy))
    sigma, tau = (0.0 if abs(value) <= TINY * size else value for value in on_plane(m, angle))
    return SimpleNamespace(stress="plane", state=m, angle=Q_(angle, "deg"), sigma=Q_(sigma, m.unit), tau=Q_(tau, m.unit))


# --- Un punto de una viga ---

def _fibre(r: SimpleNamespace, y: float, Q: float, b: float, side: str = "") -> SimpleNamespace:
    """Una fibra en las unidades de la viga: lo que multiplica a M y a V para dar σ_x y τ_xy. side: '', 'above' o 'below'."""
    s, to = r.sec, lambda q, n: float(q.to(f"{r.data.unit}**{n}").magnitude)
    I, long = to(s.Iz, 4), to(Q_(1, s.unit), 1)
    Q = Q if abs(Q) > 1e-9 * s.axes.A * s.axes.h else 0.0
    return SimpleNamespace(y=y, side=side, Q=Q, b=b, bending=(y - s.axes.y) * long / I,
                           shear=SHEAR_SIGN * Q * long**2 / (I * b) if Q else 0.0)


def _fibres_at(r: SimpleNamespace, y: float | None) -> list[SimpleNamespace]:
    """La fibra a esa altura desde arriba; donde el ancho cambia de golpe, dos: justo encima y justo debajo. None: el eje neutro."""
    cut = r.sec.Q(None if y is None else Q_(y, r.sec.unit))
    Q, widths = abs(cut.Q.magnitude), (cut.b1.magnitude, cut.b2.magnitude)
    if not cut.jump:
        widths = widths[:1]
    if min(widths) <= 0 and Q > 1e-9 * r.sec.axes.A * r.sec.axes.h:
        return []                                        # dos piezas que solo se tocan en un punto
    return [_fibre(r, float(cut.at.magnitude), Q, b, side) for b, side in zip(widths, ("above", "below") if cut.jump else ("",))]


def _at_point(r: SimpleNamespace, x: float, forces: tuple, fibre: SimpleNamespace) -> SimpleNamespace:
    """El estado de una fibra con N, V y M. Con y hacia arriba desde el centroide: σ_x = N/A − M·y/I y τ_xy = −V·Q/(I·b)."""
    d, (N, V, M) = r.data, forces
    area = r.sec.A.to(f"{d.unit}**2").magnitude
    stress = [float(Q_(value, f"{d.force}/{d.unit}**2").to("MPa").magnitude) for value in (N / area + M * fibre.bending, V * fibre.shear)]
    m = _state(stress[0], 0.0, stress[1], "megapascal", r.sigma_e, r.gamma_M)
    m.point = SimpleNamespace(beam=r, x=x, y=fibre.y, side=fibre.side, N=N, V=V, M=M, Q=fibre.Q, b=fibre.b)
    if getattr(r, "notice", None):
        m.notice = r.notice
    return m


def beam_point(r: SimpleNamespace, x: float | None = None, y: float | None = None) -> SimpleNamespace:
    """v.mohr(x, y): el estado de un punto de la viga, con y desde arriba. Sin datos, el de mayor Von Mises.

    Donde la sección cambia de ancho, el resultado lleva dos: encima y debajo. Donde saltan N, V o M, izquierda y derecha.
    """
    if x is None and y is None:
        return r.worst_point
    if x is None or y is None:
        raise ValueError(tr("Faltan datos del punto: {}", POINT_EXAMPLE))
    d, s = r.data, r.sec
    place = _exact(_amount(x, "x", "m", POINT_EXAMPLE), d.unit)
    if not 0 <= place <= d.L:
        raise ValueError(tr("x = {} está fuera de la viga, que va de 0 a {}", _shown(x), length_text(d, d.L)))
    fibres = _fibres_at(r, _amount(y, "y", "cm", POINT_EXAMPLE).to(s.unit).magnitude)
    if not fibres:
        raise ValueError(tr("A esa altura las piezas solo se tocan en un punto: no hay ancho que resista el cortante"))
    left, right = zip(*((float(a), float(b)) for a, b in (sides(r.pieces, name, place) for name in "NVM")))

    def across(forces: tuple) -> SimpleNamespace:
        states = [_at_point(r, float(place), forces, fibre) for fibre in fibres]
        return states[0] if len(states) == 1 else SimpleNamespace(stress="pair", names=("above", "below"), above=states[0], below=states[1])

    if left == right:
        return across(left)
    return SimpleNamespace(stress="pair", names=("left", "right"), left=across(left), right=across(right))


def _peaks(r: SimpleNamespace, fibre: SimpleNamespace) -> list[tuple[float, float, tuple]]:
    """[(Von Mises al cuadrado, x, (N, V, M))] de una fibra, en cada tramo: en sus extremos y donde la derivada se anula."""
    import numpy as np
    from numpy.polynomial import polynomial as poly

    area, found = r.sec.A.to(f"{r.data.unit}**2").magnitude, []
    for piece in r.pieces:
        N, V, M = ([float(c) for c in getattr(piece, name)] for name in "NVM")
        sigma = poly.polyadd([c / area for c in N], [c * fibre.bending for c in M])
        tau = [c * fibre.shear for c in V]
        squared = poly.polyadd(poly.polymul(sigma, sigma), 3 * poly.polymul(tau, tau))
        a, b = float(piece.a), float(piece.b)
        slope = np.trim_zeros(poly.polyder(squared), "b")
        inside = [x.real for x in (poly.polyroots(slope) if len(slope) > 1 else ()) if abs(x.imag) < 1e-6 * b and a < x.real < b]
        for x in (a, *sorted(inside), b):
            found.append((float(poly.polyval(x, squared)), x, tuple(float(poly.polyval(x, law)) for law in (N, V, M))))
    return found


def worst_point(r: SimpleNamespace) -> SimpleNamespace:
    """El punto de la viga con mayor Von Mises: una fibra extrema, el eje neutro o, en una doble T, donde el alma toca el ala."""
    import numpy as np

    s, best = r.sec, (-1.0, 0.0, (), None)

    def look(heights) -> None:
        nonlocal best
        for y in heights:
            for fibre in _fibres_at(r, y):
                for size, x, forces in _peaks(r, fibre):
                    # Solo gana si es mayor de verdad: con dos iguales, el primero desde arriba y desde la izquierda.
                    if size > best[0] * (1 + 1e-9):
                        best = (size, x, forces, fibre)

    corners = [float(y) for y in s.levels]
    look([*corners, None])
    for low, high in zip(corners, corners[1:]):
        look(np.linspace(low, high, FIBRES)[1:-1])
    # Y más de cerca: en un acuerdo, el peor punto cae entre dos de esas fibras.
    step = max(high - low for low, high in zip(corners, corners[1:]) if low <= best[3].y <= high) / (FIBRES - 1)
    for _ in range(4):
        look(np.linspace(max(best[3].y - step, 0), min(best[3].y + step, s.axes.h), 9))
        step /= 4
    _, x, forces, fibre = best
    return _at_point(r, x, forces, fibre)
