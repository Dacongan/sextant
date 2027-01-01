"""Pandeo por flexión de una barra comprimida: Euler, Johnson-Ostenfeld y Eurocódigo 3, en los dos planos.

    plano xy: la barra se flexiona alrededor del eje z de la sección, con I_z
    plano xz: alrededor del eje y, con I_y

Los datos que cambian de un plano a otro van por parejas, en ese orden: beta=(1, 0.5), L=(6 [m], 3 [m]), curva=('b', 'c').
Si los ejes z e y no son los principales, la barra pandea alrededor de estos, con I₁ e I₂.

Euler vale si σ_E ≤ σ_e/2. Si no, Johnson-Ostenfeld, que nunca pasa de σ_e. Cómo se enseña es cosa de buckling_format.py.
"""

import math
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.beams import _amount
from sextant.modules.units import Q_

CATEGORY = tr("Pandeo")
CATEGORY_ORDER = 84

BUCKLING_EXAMPLE = tr("pandeo(s, 4 [m], 210 [GPa], 275 [MPa], apoyos='empotrada-libre'), con s = seccion(…)")
# Los cuatro casos de Euler. En cualquier orden: 'libre-empotrada' es lo mismo.
SUPPORTS = {frozenset({"fixed", "free"}): 2.0, frozenset({"pinned"}): 1.0, frozenset({"fixed", "pinned"}): 0.7, frozenset({"fixed"}): 0.5}
ENDS = {"empotrada": "fixed", "empotrado": "fixed", "fixed": "fixed", "libre": "free", "free": "free",
        "articulada": "pinned", "articulado": "pinned", "pinned": "pinned"}
ONE_WORD = {"biarticulada": "pinned", "biempotrada": "fixed"}
SUPPORT_NAMES = tr("'empotrada-libre' (β = 2), 'biarticulada' (1), 'empotrada-articulada' (0.7) y 'biempotrada' (0.5)")
# El factor de imperfección α de cada curva: EN 1993-1-1:2005, tabla 6.1. La curva la elige el usuario, con la tabla 6.2.
CURVES = {"a0": 0.13, "a": 0.21, "b": 0.34, "c": 0.49, "d": 0.76}


def _pair(value) -> tuple:
    """(el del plano xy, el del plano xz)"""
    values = tuple(value) if isinstance(value, (tuple, list)) else (value, value)
    if len(values) != 2:
        raise ValueError(tr("Un dato distinto en cada plano va por parejas: (el del plano xy, el del plano xz)"))
    return values


def _beta_of(supports) -> float:
    """El β de unos apoyos por su nombre: 'empotrada-libre' → 2"""
    text = str(supports).strip().lower().replace("–", "-").replace(" ", "")
    ends = [ONE_WORD[text]] if text in ONE_WORD else [ENDS.get(end) for end in text.split("-")]
    beta = SUPPORTS.get(frozenset(ends)) if len(ends) == 2 or text in ONE_WORD else None
    if beta is None:
        raise ValueError(tr("No conozco los apoyos «{}». Son {}", supports, SUPPORT_NAMES))
    return beta


def _beta(value) -> float:
    try:
        beta = float(value)
    except (TypeError, ValueError):
        if getattr(value, "free_symbols", None):
            raise TypeError(tr("{} tiene que ser un número, no una expresión con {}", "beta", value)) from None
        beta = 0.0
    if not (beta > 0 and math.isfinite(beta)):
        raise ValueError(tr("beta es un número mayor que 0. Por su nombre, apoyos=: {}", SUPPORT_NAMES))
    return beta


def _positive(value, name: str, unit: str):
    found = _amount(value, name, unit, BUCKLING_EXAMPLE)
    if found.magnitude <= 0:
        raise ValueError(tr("{} tiene que ser mayor que 0", name))
    return found


def _curve_name(value) -> str:
    name = str(value).strip().lower().replace("₀", "0").replace("_", "")
    if name not in CURVES:
        raise ValueError(tr("No conozco la curva «{}»: son a0, a, b, c y d. Se elige con la tabla 6.2 del Eurocódigo 3", value))
    return name


def buckling(section: SimpleNamespace, L: float, E: float, sigma_e: float, beta: float = 1, supports: str | None = None,
             N: float | None = None, curve: str | None = None, gamma_M1: float = 1.05) -> SimpleNamespace:
    """Pandeo de una barra comprimida: esbeltez, carga crítica de Euler, Johnson-Ostenfeld y, con curva='a', Eurocódigo 3"""
    if getattr(section, "section", None) != "whole":
        raise ValueError(tr("La sección tiene que ser el resultado de seccion(…). Se escribe así: {}", BUCKLING_EXAMPLE))
    lengths = [_positive(value, "L", "m") for value in _pair(L)]
    E, sigma_e = _positive(E, "E", "GPa"), _positive(sigma_e, "sigma_e", "MPa")
    if supports is not None and beta != 1:
        raise ValueError(tr("Pon beta o apoyos, pero no los dos"))
    betas = [_beta_of(value) for value in _pair(supports)] if supports is not None else [_beta(value) for value in _pair(beta)]
    curves = None if curve is None else [_curve_name(value) for value in _pair(curve)]
    if not float(gamma_M1) > 0:
        raise ValueError(tr("{} tiene que ser mayor que 0", "gamma_M1"))

    r = SimpleNamespace(buckling="whole", sec=section, E=E, sigma_e=sigma_e, gamma_M1=float(gamma_M1), curves=curves, skew=bool(section.axes.Izy),
                        N=None if N is None else abs(_amount(N, "N", "kN", BUCKLING_EXAMPLE)).to("kN"), mixed=False)
    unit, a = str(lengths[0].units), section.axes
    data = [(length.to(unit).magnitude, b) for length, b in zip(lengths, betas)]
    names = (("xy", "z", a.Iz), ("xz", "y", a.Iy))
    if r.skew:
        # Los apoyos no van con los ejes principales. Con el mayor L_k y la peor curva en los dos, el resultado queda del lado de la seguridad.
        names = (("1", "1", a.I1), ("2", "2", a.I2))
        r.mixed = not math.isclose(data[0][0] * data[0][1], data[1][0] * data[1][1]) or bool(curves) and curves[0] != curves[1]
        data = [max(data, key=lambda pair: pair[0] * pair[1])] * 2
        curves = curves and [max(curves, key=CURVES.get)] * 2
    r.lambda_lim = math.pi * math.sqrt((E / sigma_e).to("").magnitude)
    r.planes = [_plane(r, *name, *pair, unit) for name, pair in zip(names, data)]
    r.worst = max(r.planes, key=lambda p: p.slenderness * (1 + 1e-9 * (p is r.planes[0])))
    r.same = math.isclose(*(p.slenderness for p in r.planes), rel_tol=1e-9)
    _capacity(r)
    if curves:
        _eurocode(r, curves)
    if not r.skew:
        r.xy, r.xz = r.planes
    if notes := [note for note in (getattr(section, "notice", None), _mixed_note() if r.mixed else None) if note]:
        r.notice = " · ".join(notes)
    return r


def _mixed_note() -> str:
    from sextant.modules.buckling_format import MIXED

    return MIXED


def _plane(r: SimpleNamespace, name: str, axis: str, inertia: float, L: float, beta: float, unit: str) -> SimpleNamespace:
    """Un plano de pandeo: su longitud, su radio de giro, su esbeltez y su carga de Euler."""
    s = r.sec
    p = SimpleNamespace(buckling="plane", name=name, axis=axis, beta=beta, L=Q_(L, unit), Lk=Q_(beta * L, unit), I=Q_(float(inertia), f"{s.unit}**4"),
                        i=Q_(math.sqrt(inertia / s.axes.A), s.unit))
    p.slenderness = float((p.Lk / p.i).to("").magnitude)
    p.sigma_E = (math.pi**2 * r.E / p.slenderness**2).to("MPa")
    p.Pcr = (p.sigma_E * s.A).to("kN")
    return p


def _capacity(r: SimpleNamespace) -> None:
    """La tensión y la carga con las que pandea, y con qué fórmula. zone: 'euler', 'between' (vale según los problemas) o 'short'."""
    worst, limit = r.worst, r.sigma_e.to("MPa")
    euler, half = worst.sigma_E.magnitude, limit.magnitude / 2
    near = 1 + 1e-9
    r.zone = "euler" if euler <= half * near else "between" if euler <= 2 * half * near else "short"
    r.slenderness, r.sigma_E, r.Pcr = worst.slenderness, worst.sigma_E, worst.Pcr
    r.sigma_c = worst.sigma_E if r.zone == "euler" else Q_(2 * half * (1 - 2 * half / (4 * euler)), "MPa")
    r.Pc, r.Ny = ((stress * r.sec.A).to("kN") for stress in (r.sigma_c, limit))
    if r.N is not None and r.N.magnitude:
        r.n = float((r.Pc / r.N).magnitude)


def reduction(slenderness: float, alpha: float) -> tuple[float, float]:
    """(Φ, χ) del Eurocódigo 3 con la esbeltez reducida; hasta 0.2 no hay reducción."""
    phi = 0.5 * (1 + alpha * (slenderness - 0.2) + slenderness**2)
    return phi, 1.0 if slenderness <= 0.2 else min(1.0, 1 / (phi + math.sqrt(phi**2 - slenderness**2)))


def _eurocode(r: SimpleNamespace, curves: list) -> None:
    """χ en cada plano y la resistencia a pandeo, con la menor."""
    for p, curve in zip(r.planes, curves):
        p.curve, p.alpha = curve, CURVES[curve]
        p.reduced = p.slenderness / r.lambda_lim
        p.phi, p.chi = reduction(p.reduced, p.alpha)
        p.Nb = p.chi * r.Ny / r.gamma_M1
    r.weakest = min(r.planes, key=lambda p: p.chi)
    r.chi, r.Nb = r.weakest.chi, r.weakest.Nb
    if r.N is not None:
        r.usage = float((r.N / r.Nb).magnitude)


# --- La curva σ–λ ---

CLOSE = 0.12           # parte del ancho de la gráfica en la que dos textos se pisarían

def curve_plot(r: SimpleNamespace) -> SimpleNamespace:
    """La tensión crítica frente a la esbeltez, con la barra marcada en cada plano."""
    import numpy as np

    limit, square = r.sigma_e.to("MPa").magnitude, math.pi**2 * r.E.to("MPa").magnitude
    joint = math.sqrt(2) * r.lambda_lim
    last = max(1.8 * r.lambda_lim, 1.15 * max(p.slenderness for p in r.planes))
    line = lambda xs, ys, style, label, tex: SimpleNamespace(kind="line", style=style, label=label, tex=tex, xs=list(map(float, xs)), ys=list(map(float, ys)))
    short, long = np.linspace(0, joint, 80), np.linspace(joint, last, 120)
    euler = np.linspace(r.lambda_lim / math.sqrt(1.35), joint, 60)
    xs = np.concatenate([short, long[1:]])
    series = [line(xs, np.concatenate([limit * (1 - limit * short**2 / (4 * square)), square / long[1:]**2]), "main", tr("Euler y Johnson-Ostenfeld"),
                   tr("Euler y Johnson-Ostenfeld")),
              line(euler, square / euler**2, "guide", "", ""), line([0, last], [limit, limit], "faint", "", ""),
              line([r.lambda_lim] * 2, [0, limit], "faint", "", ""), line([joint] * 2, [0, limit / 2], "faint", "", "")]
    for name in dict.fromkeys(p.curve for p in r.planes) if hasattr(r, "chi") else ():
        ys = [limit * reduction(x / r.lambda_lim, CURVES[name])[1] for x in xs]
        label = tr("Eurocódigo 3, curva {}, sin γ_M1", name)
        series.append(line(xs, ys, "main", label, label.replace("γ_M1", "$\\gamma_{M1}$")))
    planes = r.planes[:1] if r.same else r.planes
    heights = [min(p.sigma_E.magnitude, limit * (1 - limit / (4 * p.sigma_E.magnitude))) if p.sigma_E.magnitude > limit / 2 else p.sigma_E.magnitude
               for p in planes]
    series.append(SimpleNamespace(kind="points", style="dots", label=tr("la barra"), tex=tr("la barra"), xs=[p.slenderness for p in planes], ys=heights))
    top = 1.35 * limit
    texts = [] if r.same else [(tr("eje {}", p.name) if r.skew else tr("plano {}", p.name), p.slenderness, y) for p, y in zip(planes, heights)]
    if len(texts) == 2 and abs(texts[0][1] - texts[1][1]) < CLOSE * last:          # dos puntos casi juntos: un solo texto, de izquierda a derecha
        one, two = sorted(planes, key=lambda p: p.slenderness)
        texts = [(tr("ejes {} y {}", one.name, two.name) if r.skew else tr("planos {} y {}", one.name, two.name), *max(text[1:] for text in texts))]
    before = 0 if joint - r.lambda_lim > CLOSE * last else 0.075 * last            # sin sitio entre las dos rayas: λ_lím, a la izquierda de la suya
    marks = [(tr("λ_lím"), max(r.lambda_lim - before, 0), 0.02 * top), (tr("√2·λ_lím"), joint, 0.02 * top), ("σ_e", 0.01 * last, limit)]
    in_tex = [f"$\\lambda_{{\\mathrm{{{tr('lím')}}}}}$", f"$\\sqrt{{2}}\\,\\lambda_{{\\mathrm{{{tr('lím')}}}}}$", "$\\sigma_e$"]
    return SimpleNamespace(dim=2, labels=("λ", "σ [MPa]"), tex_labels=("$\\lambda$", "$\\sigma$ [MPa]"), series=series, view=None, file="",
                           xlim=(0.0, last), ylim=(0.0, top), texts=texts + marks,
                           tex_texts=texts + [(tex, x, y) for tex, (_, x, y) in zip(in_tex, marks)])
