"""Hidrostática con datos tabulados, como en Teoría del Buque.

Las integrales se hacen con las reglas de clase de calculus.py (trapecios, Simpson 1/3
y Simpson 3/8), que dan los multiplicadores y las sumas de la tabla.

Convenios:
- x se mide en metros desde la perpendicular de popa; la primera cuaderna está en x0.
- z se mide en metros desde la quilla; la primera flotación está en z0.
- La maestra es el centro de las cuadernas; las distancias a la maestra son + hacia proa.
- y es positiva a babor; la escora es positiva a estribor.
- Las semimangas y las áreas son números en metros (m, m²). Los pasos h, x0, z0 aceptan
  también cantidades Pint de longitud. Los resultados salen como cantidades Pint.
"""

from math import cos, radians, sin
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules import calculus
from sextant.modules.units import Q_, quantity

CATEGORY = tr("Naval")
CATEGORY_ORDER = 80

RULES = {
    "simpson": calculus.simpson, "simpson13": calculus.simpson, "1/3": calculus.simpson,
    "simpson38": calculus.simpson38, "3/8": calculus.simpson38,
    "trapecios": calculus.trapezoid, "trapezoid": calculus.trapezoid,
}

SMALL_HEEL = 10   # grados: hasta aquí vale la estabilidad inicial, GZ = GM·sen φ
NEED_HYDROSTATICS = tr("Primero calcula H = hidrostaticas(...) y pásale H a estabilidad")
DRAFT_NOT_FOUND = tr("El calado debe coincidir con una flotación de la cartilla: {} m")
BAD_HEEL = tr("La escora debe estar entre −90° y 90°")
NEED_CURVE = tr("Primero calcula G = curva_gz(...) y pásale G a diagrama_gz")
NO_FREEBOARD = tr("El calado debe estar entre 0 y {} m, la última flotación de la cartilla: por "
                  "encima del calado hacen falta semimangas hasta la cubierta")
FINE = 120        # tramos en altura de cada cuaderna para la curva GZ
TABLE_STEP = 10   # grados entre las filas de la tabla de la curva GZ
IMO_CODE = tr("Código IS 2008 de la OMI, resolución MSC.267(85), parte A, 2.2")
IMO_URL = ("https://wwwcdn.imo.org/localresources/en/KnowledgeCentre/IndexofIMOResolutions/"
           "MSCResolutions/MSC.267(85).pdf")


# --- Datos de entrada ---

def _metres(value, name: str) -> float:
    """Longitud (número en m, texto "5 m" o cantidad Pint) → float en metros."""
    try:
        return float(quantity(value, "m").to("m").magnitude)
    except ValueError as error:
        raise ValueError(f"{name}: {error}") from None


def _values(data, name: str) -> list[float]:
    """Lista, tupla o fila/columna de la Hoja → lista de floats ≥ 0."""
    shape = getattr(data, "shape", None)
    if shape is not None and len(shape) == 2 and min(shape) > 1:
        raise ValueError(tr("{}: debe ser una fila o una columna, no una matriz", name))
    if hasattr(data, "tolist"):
        data = data.tolist()
    flat = []
    for v in data:
        flat.extend(v if isinstance(v, (list, tuple)) else [v])
    try:
        values = [float(v) for v in flat]
    except TypeError:
        raise ValueError(tr("{}: deben ser números en metros (sin unidades)", name)) from None
    if any(v < 0 for v in values):
        raise ValueError(tr("{}: no puede haber valores negativos", name))
    if any(v != v for v in values):       # un nan: una celda vacía de un CSV
        raise ValueError(tr("{}: falta algún valor", name))
    return values


def _offsets(data) -> list[list[float]]:
    """Cartilla de semimangas (filas = cuadernas, columnas = flotaciones) → lista de filas."""
    rows = data.tolist() if hasattr(data, "tolist") else [list(r) for r in data]
    if len(rows) < 2 or any(len(r) != len(rows[0]) for r in rows) or len(rows[0]) < 2:
        raise ValueError(tr("La cartilla tiene que ser una matriz de al menos 2 × 2 "
                            "(filas = cuadernas, columnas = flotaciones)"))
    return [_values(r, tr("Cuaderna {}", i)) for i, r in enumerate(rows)]


def _clean(value: float, scale: float) -> float:
    """0 si el valor es ruido de redondeo frente a la escala (la eslora o el calado)."""
    return 0.0 if abs(value) < 1e-9 * max(abs(scale), 1.0) else value


def _rule_function(rule: str):
    """Nombre de la regla → función de calculus.py."""
    key = rule.lower().replace(" ", "").replace("'", "").replace('"', "")
    if key not in RULES:
        raise ValueError(tr("Regla desconocida «{}». Usa simpson, simpson38 o trapecios", rule))
    return RULES[key]


def _integral(values: list[float], h: float, start: float, rule: str, what: str):
    """Regla de calculus.py sobre una lista de valores; el error dice qué se integraba."""
    try:
        return _rule_function(rule)(values, a=start, h=h)
    except ValueError as error:
        raise ValueError(f"{what}: {error}") from None


def _with_moment(values: list[float], h: float, start: float, rule: str, what: str):
    """∫f y ∫s·f con la misma regla, y la tabla (i, s, f, mult., mult.·f, s·mult.·f)."""
    first = _integral(values, h, start, rule, what)
    positions = [row[1] for row in first.rows]
    moment = _integral([s * v for s, v in zip(positions, values)], h, start, rule, what)
    rows = [(*row, moment_row[4]) for row, moment_row in zip(first.rows, moment.rows)]
    return first, moment, rows


# --- Funciones públicas ---

def waterplane(y: "list[float]", h: float, x0: float = 0, rule: str = "simpson") -> SimpleNamespace:
    """Flotación: área, centro de flotación XF e inercias con las semimangas de cada cuaderna"""
    y = _values(y, tr("Semimangas"))
    h, x0 = _metres(h, "h"), _metres(x0, "x0")
    area = _integral(y, h, x0, rule, tr("Flotación"))
    xs = [x for _, x, *_ in area.rows]
    moment = _integral([x * v for x, v in zip(xs, y)], h, x0, rule, tr("Flotación"))
    inertia = _integral([x * x * v for x, v in zip(xs, y)], h, x0, rule, tr("Flotación"))
    cubes = _integral([v ** 3 for v in y], h, x0, rule, tr("Flotación"))

    a = 2 * area.value
    if a == 0:
        raise ValueError(tr("El área de la flotación es cero: revisa las semimangas"))
    xf = 2 * moment.value / a
    midship = (xs[0] + xs[-1]) / 2
    il_ap = 2 * inertia.value                # respecto a la perpendicular de popa
    il_f = il_ap - a * xf ** 2                # Steiner: respecto al centro de flotación
    il_mid = il_f + a * (xf - midship) ** 2   # respecto a la maestra
    rows = [(i, x, v, m, fa, fm, fi, v ** 3, fc)
            for (i, x, v, m, fa), (*_, fm), (*_, fi), (*_, fc)
            in zip(area.rows, moment.rows, inertia.rows, cubes.rows)]
    return SimpleNamespace(
        naval="flotacion", rule_name=area.rule, factor=area.factor, n=area.n, h=Q_(h, "m"),
        rows=rows, sums=(area.sum, moment.sum, inertia.sum, cubes.sum),
        midship=Q_(midship, "m"),
        area=Q_(a, "m^2"), xf=Q_(xf, "m"), xf_mid=Q_(_clean(xf - midship, xs[-1]), "m"),
        it=Q_(2 / 3 * cubes.value, "m^4"), il_ap=Q_(il_ap, "m^4"),
        il=Q_(il_f, "m^4"), il_mid=Q_(il_mid, "m^4"),
    )


def sections_volume(areas: "list[float]", h: float, x0: float = 0,
                    rule: str = "simpson") -> SimpleNamespace:
    """Volumen de carena y LCB con las áreas de las cuadernas (curva de áreas)"""
    areas = _values(areas, tr("Áreas de las cuadernas"))
    h, x0 = _metres(h, "h"), _metres(x0, "x0")
    volume, moment, rows = _with_moment(areas, h, x0, rule, tr("Cuadernas"))
    if volume.value == 0:
        raise ValueError(tr("El volumen es cero: revisa las áreas"))
    lcb = moment.value / volume.value
    midship = (rows[0][1] + rows[-1][1]) / 2
    return SimpleNamespace(
        naval="cuadernas", rule_name=volume.rule, factor=volume.factor, n=volume.n,
        h=Q_(h, "m"), rows=rows, sums=(volume.sum, moment.sum), midship=Q_(midship, "m"),
        volume=Q_(volume.value, "m^3"), lcb=Q_(lcb, "m"),
        lcb_mid=Q_(_clean(lcb - midship, rows[-1][1]), "m"),
    )


def waterlines_volume(areas: "list[float]", h: float, z0: float = 0,
                      rule: str = "simpson") -> SimpleNamespace:
    """Volumen de carena y KB con las áreas de las flotaciones desde la quilla"""
    areas = _values(areas, tr("Áreas de las flotaciones"))
    h, z0 = _metres(h, "h"), _metres(z0, "z0")
    volume, moment, rows = _with_moment(areas, h, z0, rule, tr("Flotaciones"))
    if volume.value == 0:
        raise ValueError(tr("El volumen es cero: revisa las áreas"))
    return SimpleNamespace(
        naval="flotaciones", rule_name=volume.rule, factor=volume.factor, n=volume.n,
        h=Q_(h, "m"), rows=rows, sums=(volume.sum, moment.sum), draft=Q_(rows[-1][1], "m"),
        volume=Q_(volume.value, "m^3"), kb=Q_(moment.value / volume.value, "m"),
    )


def hydrostatics(offsets: "list[list[float]]", hx: float, hz: float, x0: float = 0,
                 z0: float = 0, rule: str = "simpson", rho: float = 1.025) -> SimpleNamespace:
    """Hidrostáticas con la cartilla de semimangas (filas = cuadernas, columnas = flotaciones)"""
    rows = _offsets(offsets)
    hx_m, hz_m = _metres(hx, "hx"), _metres(hz, "hz")
    x0_m, z0_m = _metres(x0, "x0"), _metres(z0, "z0")
    density = quantity(rho, "t/m^3").to("t/m^3")

    # Área de cada cuaderna (integrando en z) y de cada flotación (integrando en x).
    section_areas = [2 * _integral(r, hz_m, z0_m, rule, tr("Cuaderna {}", i)).value
                     for i, r in enumerate(rows)]
    columns = list(zip(*rows))
    waterline_areas = [2 * _integral(list(c), hx_m, x0_m, rule, tr("Flotación {}", j)).value
                       for j, c in enumerate(columns)]

    sections = sections_volume(section_areas, hx_m, x0_m, rule)
    waterlines = waterlines_volume(waterline_areas, hz_m, z0_m, rule)
    plane = waterplane(list(columns[-1]), hx_m, x0_m, rule)

    volume = sections.volume   # por cuadernas o por flotaciones da lo mismo con la misma regla
    bmt = (plane.it / volume).to("m")
    bml = (plane.il / volume).to("m")
    return SimpleNamespace(
        naval="hidrostaticas", rule_name=plane.rule_name, draft=waterlines.draft,
        sections=sections, waterlines=waterlines, waterplane=plane, rho=density,
        volume=volume, displacement=(density * volume).to("t"),
        kb=waterlines.kb, lcb=sections.lcb, lcb_mid=sections.lcb_mid,
        area=plane.area, xf=plane.xf, xf_mid=plane.xf_mid, it=plane.it, il=plane.il,
        bmt=bmt, bml=bml, kmt=waterlines.kb + bmt, kml=waterlines.kb + bml,
        tpc=(density * plane.area * Q_(1, "cm")).to("t") / Q_(1, "cm"),
    )


# --- Estabilidad inicial ---

def stability(H: SimpleNamespace, kg: float, heel: float = 0) -> SimpleNamespace:
    """Estabilidad inicial con el KG: GM, brazo GZ y momento adrizante para una escora en grados"""
    if getattr(H, "naval", None) != "hidrostaticas":
        raise ValueError(NEED_HYDROSTATICS)
    kg = Q_(_metres(kg, "KG"), "m")
    angle = quantity(heel, "degree").to("degree").magnitude
    if abs(angle) >= 90:
        raise ValueError(BAD_HEEL)
    gm = Q_(_clean((H.kmt - kg).magnitude, H.kmt.magnitude), "m")
    gz = gm * sin(radians(angle))
    state = "indiferente" if gm.magnitude == 0 else "estable" if gm.magnitude > 0 else "inestable"
    return SimpleNamespace(
        naval="estabilidad", state=state, kg=kg, kb=H.kb, bmt=H.bmt, kmt=H.kmt,
        gm=gm, gml=H.kml - kg, heel=Q_(angle, "degree"), gz=gz,
        displacement=H.displacement, moment=H.displacement * gz,   # en t·m
        small=abs(angle) <= SMALL_HEEL,
    )


# --- Estabilidad a grandes ángulos: la curva GZ ---

def righting_curve(offsets: "list[list[float]]", hx: float, hz: float, T: float, kg: float,
                   rule: str = "simpson", rho: float = 1.025) -> SimpleNamespace:
    """Curva GZ de 0° a 90° con la cartilla hasta la cubierta, el calado T y el KG"""
    import numpy as np
    from scipy.interpolate import CubicSpline
    from scipy.optimize import brentq

    ship = hull(offsets, hx, hz, T)
    kg = _metres(kg, "KG")
    if not 0 < ship.draft < ship.top:
        raise ValueError(NO_FREEBOARD.format(f"{ship.top:g}"))
    form = fair(ship, along=1, upwards=FINE)   # suavizada solo en altura
    y, z = _contours(form)
    weights = _weights(len(ship.xs), _metres(hx, "hx"), rule)

    def carried(angle: float, level: float) -> tuple[float, float]:
        """Volumen sumergido y su momento con esa escora (en radianes) y esa flotación."""
        areas, moments = _under_water(y * np.cos(angle) + z * np.sin(angle),
                                      z * np.cos(angle) - y * np.sin(angle) - level)
        return float(weights @ areas), float(weights @ moments)

    volume, _ = carried(0, ship.draft)
    if volume <= 0:
        raise ValueError(tr("El volumen es cero: revisa la cartilla y el calado"))

    def level(angle: float) -> float:
        """Altura de la flotación que mantiene el desplazamiento con esa escora."""
        heights = z * np.cos(angle) - y * np.sin(angle)
        return brentq(lambda value: carried(angle, value)[0] - volume,
                      heights.min(), heights.max(), xtol=1e-10)

    def arm(angle: float) -> float:
        """GZ = y_B·cos φ + (z_B − KG)·sen φ, con el barco sin trimado."""
        return carried(angle, level(angle))[1] / volume - kg * np.sin(angle)

    def deck_height(angle: float) -> float:
        """Lo que le falta al borde de la cubierta para tocar el agua."""
        return ship.top * np.cos(angle) - form.y[:, -1].max() * np.sin(angle) - level(angle)

    degrees = list(range(91))
    angles = np.radians(degrees)
    arms = [0.0] + [_clean(float(arm(a)), ship.beam) for a in angles[1:]]
    curve = CubicSpline(angles, arms)

    # GM = KB + BM − KG, con las mismas formas que la curva.
    at_draft = np.array([np.interp(ship.draft, form.z, row) for row in form.y])
    bm = float(weights @ (2 / 3 * at_draft ** 3)) / volume
    gm = _clean(_centre_height(form, weights, ship.draft, volume) + bm - kg, ship.top)

    slope = curve.derivative()
    tops = [a for a in (0.0, *slope.roots(extrapolate=False), angles[-1]) if np.isfinite(a)]
    highest = max(tops, key=curve)
    zeros = [a for a in curve.roots(extrapolate=False) if np.isfinite(a) and a > 1e-3]
    loll = next((a for a in zeros if slope(a) > 0), None) if gm < 0 else None
    vanish = next((a for a in zeros if slope(a) < 0), None)
    dry = [deck_height(a) for a in angles]
    wet = next((i for i, height in enumerate(dry) if height <= 0), None)
    deck = None if wet is None else brentq(deck_height, angles[wet - 1], angles[wet])

    def area(start: float, end: float):
        return Q_(float(curve.integrate(radians(start), radians(end))), "m*rad")

    def in_degrees(angle):
        return None if angle is None else Q_(float(np.degrees(angle)), "degree")

    result = SimpleNamespace(
        naval="curva_gz", rule_name=_rule_name(rule), draft=Q_(ship.draft, "m"), kg=Q_(kg, "m"),
        volume=Q_(volume, "m^3"),
        displacement=(quantity(rho, "t/m^3") * Q_(volume, "m^3")).to("t"),
        gm=Q_(gm, "m"), heels=degrees, arms=arms, rows=list(zip(degrees, arms))[::TABLE_STEP],
        gz_max=Q_(float(curve(highest)), "m"), heel_max=in_degrees(highest),
        loll=in_degrees(loll), vanish=in_degrees(vanish), deck=in_degrees(deck),
        area30=area(0, 30), area40=area(0, 40), area30_40=area(30, 40),
        area_total=None if vanish is None else area(0, np.degrees(vanish)))
    result.criteria = _imo_criteria(result)
    return result


def _contours(form: SimpleNamespace) -> tuple:
    """Contorno de cada cuaderna, con los dos costados: matrices y, z (una fila por cuaderna)."""
    import numpy as np

    heights = np.broadcast_to(form.z, form.y.shape)
    return (np.hstack([form.y, -form.y[:, ::-1]]), np.hstack([heights, heights[:, ::-1]]))


def _under_water(u, w) -> tuple:
    """Área sumergida de cada cuaderna y su momento ∫u dA, con el contorno en ejes del mar.

    u es horizontal, hacia la banda que se hunde, y w la altura sobre el agua. Por el teorema
    de Green, área = |∮w du| y momento = |∮u·w du|. El tramo que cierra la parte sumergida va
    por la superficie, donde w = 0: no aporta nada y no hace falta construirlo.
    """
    import numpy as np

    u2, w2 = np.roll(u, -1, axis=1), np.roll(w, -1, axis=1)
    crosses = u + (u2 - u) * w / np.where(w == w2, 1, w - w2)   # donde el lado corta el agua
    a = np.where((w > 0) & (w2 < 0), crosses, u)
    b = np.where((w < 0) & (w2 > 0), crosses, u2)
    p, q = np.minimum(w, 0), np.minimum(w2, 0)
    area = ((b - a) * (p + q) / 2).sum(axis=1)
    moment = ((b - a) * (2 * a * p + a * q + b * p + 2 * b * q) / 6).sum(axis=1)
    sign = np.where(area < 0, -1, 1)   # según el sentido en que se recorre el contorno
    return area * sign, moment * sign


def _weights(n: int, h: float, rule: str):
    """Lo que multiplica a cada cuaderna en la regla: el resultado de integrar un 1 en ella."""
    import numpy as np

    return np.array([_integral([float(i == k) for i in range(n)], h, 0, rule, tr("Cuadernas")).value
                     for k in range(n)])


def _rule_name(rule: str) -> str:
    """Nombre de la regla para enseñarlo: Simpson 1/3, Simpson 3/8 o Trapecios."""
    return _integral([0.0] * 7, 1, 0, rule, tr("Cuadernas")).rule


def _centre_height(form: SimpleNamespace, weights, draft: float, volume: float) -> float:
    """KB con el barco adrizado: ∫z·2y dz de cada cuaderna hasta el calado, entre el volumen."""
    import numpy as np

    z = np.append(form.z[form.z < draft], draft)
    y = np.array([np.interp(z, form.z, row) for row in form.y])
    a, b, p, q = z[:-1], z[1:], y[:, :-1], y[:, 1:]
    moments = ((b - a) * (2 * a * p + a * q + b * p + 2 * b * q) / 3).sum(axis=1)
    return float(weights @ moments) / volume


def _imo_criteria(r: SimpleNamespace) -> list[tuple]:
    """Criterios generales de la OMI (IMO_CODE): (nombre, valor, mínimo, si lo cumple)."""
    late = [arm for heel, arm in zip(r.heels, r.arms) if heel >= 30]
    if r.heel_max.magnitude >= 30:
        late.append(r.gz_max.magnitude)
    limits = [
        (tr("Área de 0° a 30°"), r.area30, Q_(0.055, "m*rad")),
        (tr("Área de 0° a 40°"), r.area40, Q_(0.09, "m*rad")),
        (tr("Área de 30° a 40°"), r.area30_40, Q_(0.03, "m*rad")),
        (tr("GZ máximo a 30° o más"), Q_(max(late), "m"), Q_(0.2, "m")),
        (tr("Escora del GZ máximo"), r.heel_max, Q_(25, "degree")),
        (tr("GM inicial"), r.gm, Q_(0.15, "m")),
    ]
    return [(name, value, least, bool(value >= least)) for name, value, least in limits]


def righting_plot(G: SimpleNamespace, file: str = "") -> SimpleNamespace:
    """Gráfica de la curva GZ con su máximo y su anulación; file="gz.pdf" la exporta"""
    if getattr(G, "naval", None) != "curva_gz":
        raise ValueError(NEED_CURVE)
    low, high = min(G.arms), max(G.gz_max.magnitude, 0)
    room = 0.2 * (high - low or 1)
    # Nombre, punto y altura del nombre: a distinta altura, para que no se pisen.
    marks = [(tr("GZ máx."), G.heel_max.magnitude, G.gz_max.magnitude, 0.6 * room)]
    if G.vanish is not None:
        marks.append((tr("anulación"), G.vanish.magnitude, 0.0, 0.1 * room))
    result = SimpleNamespace(
        dim=2, view=None, file="",
        labels=("φ [°]", "GZ [m]"), tex_labels=(r"$\varphi$ [°]", "$GZ$ [m]"),
        series=[SimpleNamespace(kind="line", style="guide", label="", tex="", xs=[0, 90], ys=[0, 0]),
                SimpleNamespace(kind="line", style="main", label="", tex="",
                                xs=[float(heel) for heel in G.heels], ys=list(G.arms)),
                SimpleNamespace(kind="points", style="dots", label="", tex="",
                                xs=[x for _, x, _, _ in marks], ys=[v for _, _, v, _ in marks])],
        texts=[(name, x, v + above) for name, x, v, above in marks],
        xlim=(0.0, 90.0), ylim=(low - room if low < 0 else 0.0, high + room),
        title=f"GZ · T = {G.draft.magnitude:g} m · KG = {G.kg.magnitude:g} m")
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result


# --- Geometría para dibujar el barco: puntos (x, y, z) en metros ---

def heeled(point: tuple, draft: float, heel: float) -> tuple:
    """Punto del barco → su sitio con el barco escorado (gira alrededor del eje de la flotación)."""
    x, y, z = point
    a = radians(heel)
    return (x, y * cos(a) - (z - draft) * sin(a),
            draft + y * sin(a) + (z - draft) * cos(a))


def below_draft(offsets: "list[list[float]]", hz: float, draft: float) -> list[list[float]]:
    """La cartilla hasta la flotación del calado: es la parte que entra en las hidrostáticas."""
    rows = _offsets(offsets)
    hz, draft = _metres(hz, "hz"), _metres(draft, tr("Calado"))
    last = round(draft / hz) if hz > 0 else 0
    if not 1 <= last < len(rows[0]) or abs(last * hz - draft) > 1e-6 * hz:
        heights = ", ".join(f"{j * hz:g}" for j in range(1, len(rows[0])))
        raise ValueError(DRAFT_NOT_FOUND.format(heights))
    return [row[: last + 1] for row in rows]


def hull(offsets: "list[list[float]]", hx: float, hz: float, draft: float) -> SimpleNamespace:
    """Casco para dibujarlo: posiciones de cuadernas y flotaciones, semimangas y calado.

    La cartilla puede seguir por encima del calado, hasta la cubierta: es la obra muerta.
    """
    rows = _offsets(offsets)
    hx, hz = _metres(hx, "hx"), _metres(hz, "hz")
    xs = [i * hx for i in range(len(rows))]
    zs = [j * hz for j in range(len(rows[0]))]
    return SimpleNamespace(xs=xs, zs=zs, offsets=rows, draft=_metres(draft, tr("Calado")), top=zs[-1],
                           length=xs[-1], beam=2 * max(max(row) for row in rows))


def fair(ship: SimpleNamespace, along: int = 72, upwards: int = 20) -> SimpleNamespace:
    """Formas suavizadas para dibujar: semimanga y[i, j] en cada x[i] y cada altura z[j].

    PCHIP pasa por todos los puntos de la cartilla y no ondula entre ellos. along y
    upwards son los tramos mínimos en cada dirección.
    """
    import numpy as np
    from scipy.interpolate import PchipInterpolator

    def split(values, pieces):
        """Los valores y puntos intermedios repartidos por igual en cada tramo."""
        each = -(-pieces // (len(values) - 1))
        steps = np.arange((len(values) - 1) * each + 1) / each
        return np.interp(steps, range(len(values)), values), each

    x, each_x = split(ship.xs, along)
    z, each_z = split(ship.zs, upwards)
    y = PchipInterpolator(ship.zs, np.array(ship.offsets, dtype=float), axis=1)(z)
    y = np.maximum(PchipInterpolator(ship.xs, y, axis=0)(x), 0)
    return SimpleNamespace(x=x, z=z, y=y, each_x=each_x, each_z=each_z)


def buttock(form: SimpleNamespace, distance: float) -> list:
    """Longitudinal a una distancia de crujía: tramos de puntos (x, z) del fondo del casco."""
    import numpy as np

    widest = form.y.max(axis=1)
    pieces, piece = [], []

    def end(i: int, k: int) -> tuple:
        """Donde la longitudinal sale del casco, entre la posición i (dentro) y la k (fuera)."""
        t = (widest[i] - distance) / (widest[i] - widest[k])
        return (form.x[i] + t * (form.x[k] - form.x[i]), form.z[form.y[i].argmax()])

    for i, row in enumerate(form.y):
        if widest[i] < distance:
            if piece:
                pieces.append([*piece, end(i - 1, i)])
                piece = []
            continue
        if not piece and i:
            piece.append(end(i, i - 1))
        j = int(np.argmax(row >= distance))
        z = form.z[0]
        if j:
            t = (distance - row[j - 1]) / (row[j] - row[j - 1])
            z = form.z[j - 1] + t * (form.z[j] - form.z[j - 1])
        piece.append((form.x[i], z))
    return pieces + ([piece] if piece else [])


def marks(H: SimpleNamespace, E: SimpleNamespace) -> dict:
    """Puntos K, B, G, M, F y Z con la escora de E, en ejes fijos (el mar, horizontal).

    G va en la vertical de B: el barco está sin trimado. Con ángulos pequeños M no se
    mueve en el barco, y B queda siempre en su vertical, a la distancia BM.
    """
    draft, heel = H.draft.magnitude, E.heel.magnitude
    x = H.lcb.magnitude
    K = heeled((x, 0, 0), draft, heel)
    G = heeled((x, 0, E.kg.magnitude), draft, heel)
    M = heeled((x, 0, E.kmt.magnitude), draft, heel)
    B = (x, M[1], M[2] - E.bmt.magnitude)
    return {"K": K, "B": B, "G": G, "M": M, "F": (H.xf.magnitude, 0, draft),
            "Z": (x, B[1], G[2])}   # GZ es horizontal: de G a la vertical de B
