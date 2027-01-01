"""Dibujo de las gráficas de plot.py con plotext.

draw() da las órdenes de plotext sobre el objeto que se le pase: el módulo plotext
(texto para `sextant calc` y el historial) o el .plt de un PlotextPlot de la TUI,
así que el dibujo se escribe una sola vez.
"""

import math
from types import SimpleNamespace

from sextant.format import number
from sextant.i18n import tr

WIDTH, HEIGHT = 72, 22
SCENE = 84             # columnas de un dibujo a escala                  # tamaño del dibujo de texto, en caracteres
PANEL = 14                              # renglones de cada diagrama, si van varios uno debajo de otro
# Símbolo de cada serie: todos distintos, porque los colores se repiten (o no hay, o no se distinguen).
MARKERS = ["●", "×", "+", "◆", "■", "▲", "○", "◇", "□", "▼", "★", "▶", "◀"]
MARKS = 6                               # símbolos sobre cada curva, si hay varias
WIRES = 16                              # líneas de la malla 3D por cada dirección
LIMIT = 0.85                            # la caja 3D proyectada cabe siempre en ±0.85


def nice_ticks(lo: float, hi: float, log: bool = False, n: int = 5) -> list[float]:
    """Marcas redondas entre lo y hi: pasos de 1, 2 o 5 × 10^k; en escala log, potencias de 10."""
    if not (math.isfinite(lo) and math.isfinite(hi)) or hi <= lo or (log and lo <= 0):
        return []
    if log:
        powers = range(math.floor(math.log10(lo)), math.ceil(math.log10(hi)) + 1)
        for steps in ((1,), (1, 2, 5)):   # con menos de tres potencias de 10, también 2 y 5
            ticks = [m * 10.0 ** k for k in powers for m in steps if lo <= m * 10.0 ** k <= hi]
            if len(ticks) >= 3:
                break
        return ticks
    raw = (hi - lo) / n
    power = 10.0 ** math.floor(math.log10(raw))
    step = next(m * power for m in (1, 2, 5, 10) if m * power >= raw)
    return [round(k * step, 12) for k in range(math.ceil(lo / step - 1e-9),
                                               math.floor(hi / step + 1e-9) + 1)]


def axis_values(values, log: bool = False) -> list:
    """Coordenadas en el dibujo: en un eje logarítmico, log10 del valor (NaN si no es positivo).

    El logaritmo se aplica aquí y no con plt.xscale("log"): plotext lo vuelve a aplicar
    cada vez que redibuja (al cambiar de diagrama o de tamaño de ventana) y acaba fallando
    con «expected a positive input».
    """
    if not log:
        return list(values)
    return [math.log10(v) if v > 0 else math.nan for v in values]


def tick_label(value: float) -> str:
    """Texto de una marca: 0.01, 100, 2500 o 1e-05."""
    return f"{value:g}"


def set_axes(plt, xs: list, ys: list, labels: tuple, xlog: bool = False, ylog: bool = False,
             xlim: tuple | None = None, ylim: tuple | None = None) -> None:
    """Límites, marcas redondas y el nombre de cada eje con su unidad («h [kJ/kg]»).

    xs, ys, xlim e ylim van en valores reales; en un eje log, lo dibujado debe ir ya
    pasado por axis_values (las marcas se ponen en log10 con el valor real de etiqueta).
    """
    for axis, values, log, limits, label in (("x", xs, xlog, xlim, labels[0]),
                                             ("y", ys, ylog, ylim, labels[1])):
        values = [v for v in values if math.isfinite(v) and (v > 0 or not log)]
        if limits is None and values:
            limits = (min(values), max(values))
        if limits is not None and limits[1] > limits[0] and (limits[0] > 0 or not log):
            getattr(plt, f"{axis}lim")(*axis_values(limits, log))
            ticks = nice_ticks(*limits, log=log)
            if len(ticks) >= 2:
                getattr(plt, f"{axis}ticks")(axis_values(ticks, log),
                                             [tick_label(t) for t in ticks])
    plt.xlabel(f"{labels[0]} →")
    plt.ylabel(f"↑ {labels[1]}")


def is_cloud(p: SimpleNamespace) -> bool:
    """¿Es una nube de puntos con nombre, como un diagrama de Ashby?"""
    return any(getattr(s, "style", "") == "cloud" for s in p.series)


def near_right(p: SimpleNamespace, x: float) -> bool:
    """En una nube, ¿está el punto tan a la derecha que su nombre se saldría del dibujo?"""
    if not is_cloud(p):
        return False
    left, right, place = axis_values([*p.xlim, x], getattr(p, "xscale", "linear") == "log")
    return place > left + 0.75 * (right - left)


def _segments(xs: list, ys: list) -> list:
    """Trozos de una curva separados por los NaN (plotext no sabe saltarlos)."""
    pieces, current = [], ([], [])
    for x, y in zip(xs, ys):
        if math.isfinite(x) and math.isfinite(y):
            current[0].append(x)
            current[1].append(y)
        elif current[0]:
            pieces.append(current)
            current = ([], [])
    if current[0]:
        pieces.append(current)
    return pieces


def error_bars(s: SimpleNamespace) -> list:
    """[([x, x], [y - u, y + u])...]: las barras de error de una serie de puntos."""
    ux, uy = getattr(s, "ux", None), getattr(s, "uy", None)
    return ([([x, x], [y - u, y + u]) for x, y, u in zip(s.xs, s.ys, uy or ()) if u]
            + [([x - u, x + u], [y, y]) for x, y, u in zip(s.xs, s.ys, ux or ()) if u])


def _marks(xs: list, ys: list, i: int, n: int) -> tuple[list, list]:
    """Dónde va el símbolo de la curva i de n: repartidos a lo largo y sin coincidir con los de las otras."""
    points = [(x, y) for x, y in zip(xs, ys) if math.isfinite(x) and math.isfinite(y)]
    places = []
    for k in range(MARKS if points else 0):
        where = (k + (i + 0.5) / n) / MARKS * (len(points) - 1)
        (x1, y1), (x2, y2) = points[math.floor(where)], points[math.ceil(where)]
        part = where % 1
        places.append((x1 + part * (x2 - x1), y1 + part * (y2 - y1)))
    return [x for x, _ in places], [y for _, y in places]


def _style(palette: list | None, i: int) -> dict:
    return {"color": palette[i % len(palette)]} if palette else {}


def _draw_2d(plt, p: SimpleNamespace, palette, axes_color, background) -> None:
    xlog = getattr(p, "xscale", "linear") == "log"
    ylog = getattr(p, "yscale", "linear") == "log"

    def segments(s):
        return _segments(axis_values(s.xs, xlog), axis_values(s.ys, ylog))

    # Con varias curvas, cada una lleva su símbolo encima y en la leyenda: el color no es la única pista.
    curves = [s for s in p.series if s.kind != "points" and s.label
              and getattr(s, "style", "main") not in ("guide", "faint", "dots")]
    dots = any(getattr(s, "style", "") == "dots" for s in p.series)      # esos puntos ya son ●
    markers = iter((MARKERS[1:] if dots else MARKERS) * 3)
    marks = []
    guide = {"color": axes_color} if axes_color else {}
    cloud = is_cloud(p)
    # En una nube las rectas van primero, para que no tapen los puntos.
    series = sorted(p.series, key=lambda s: getattr(s, "style", "") != "guide") if cloud else p.series
    # Las series "guide" y "faint" no gastan colores de la paleta.
    colors = {id(s): i for i, s in enumerate(s for s in series if getattr(s, "style", "main") not in ("guide", "faint"))}
    # Los datos medidos, al final: así la recta de su ajuste no los tapa.
    for s in sorted(series, key=lambda s: bool(getattr(s, "style", "") == "data" or getattr(s, "uy", None))):
        kind = getattr(s, "style", "main")
        if kind in ("guide", "faint"):
            for xs, ys in segments(s):
                plt.plot(xs, ys, marker="braille", **guide)
            continue
        style = _style(palette, colors[id(s)])
        for xs, ys in error_bars(s):
            plt.plot(axis_values(xs, xlog), axis_values(ys, ylog), marker="braille", **style)
        if kind == "dots":
            for xs, ys in segments(s):
                plt.scatter(xs, ys, marker="●", label=s.label or None, **style)
        elif s.kind == "points":
            plt.scatter(axis_values(s.xs, xlog), axis_values(s.ys, ylog), marker=next(markers),
                        label=s.label, **style)
        else:
            several = len(curves) > 1 and any(s is c for c in curves)
            for k, (xs, ys) in enumerate(segments(s)):
                plt.plot(xs, ys, marker="braille", label=s.label if k == 0 and not several else None, **style)
            if several:
                places = _marks(axis_values(s.xs, xlog), axis_values(s.ys, ylog), len(marks), len(curves))
                marks.append((places, {"marker": next(markers), "label": s.label, **style}))
    for (xs, ys), look in marks:        # al final, para que ninguna curva los tape
        plt.scatter(xs, ys, **look)
    beside = {}
    for text, x, y in getattr(p, "texts", []):
        if cloud:       # el nombre, junto a su punto y no encima
            left, right = axis_values(p.xlim, xlog)
            side = "right" if near_right(p, x) else "left"
            beside = {"alignment": side}
        (x,), (y,) = axis_values([x], xlog), axis_values([y], ylog)
        if cloud:
            x += (0.02 if side == "left" else -0.02) * (right - left)
        plt.text(text, x, y, **beside, **({"color": axes_color, "background": background}
                                if axes_color else {}))

    # El rango pedido entero, aunque la curva tenga huecos (log(x) con x < 0).
    bars = [bar for s in p.series for bar in error_bars(s)]
    xs = [x for s in p.series for x in s.xs] + [x for xs, _ in bars for x in xs]
    ys = [y for s in p.series for y in s.ys] + [y for _, ys in bars for y in ys]
    set_axes(plt, xs, ys, p.labels, xlog=xlog, ylog=ylog,
             xlim=getattr(p, "xlim", None), ylim=getattr(p, "ylim", None))
    if getattr(p, "title", ""):
        plt.title(p.title)


def _wires(s: SimpleNamespace) -> list:
    """Líneas de la malla de una superficie: (xs, ys, zs) a y fija y a x fija."""
    n = len(s.xs)
    every = max(1, round(n / WIRES))
    keep = sorted(set(range(0, n, every)) | {n - 1})
    rows = [(s.xs, [s.ys[i]] * n, s.zs[i]) for i in keep]
    cols = [([s.xs[j]] * n, s.ys, [row[j] for row in s.zs]) for j in keep]
    return rows + cols


def _draw_3d(plt, p: SimpleNamespace, view: tuple, palette, axes_color, background) -> None:
    from sextant.modules.plot import bounds, project

    box = bounds(p)
    several = len(p.series) > 1         # cada superficie, con su símbolo, como las curvas
    for i, s in enumerate(p.series):
        style = _style(palette, i)
        for k, (xs, ys, zs) in enumerate(_wires(s)):
            u, v = project(xs, ys, zs, box, view)
            for m, (us, vs) in enumerate(_segments(u.tolist(), v.tolist())):
                first = k == 0 and m == 0 and not several
                plt.plot(us, vs, marker="braille", label=s.label if first else None, **style)

    for i, s in enumerate(p.series if several else ()):
        nodes = [round(k) for k in _marks(range(len(s.xs)), range(len(s.xs)), i, len(p.series))[0][::2]]
        spots = [(s.xs[k], s.ys[m], s.zs[m][k]) for m in nodes for k in nodes]
        u, v = project(*zip(*spots), box, view)
        shown = [(a, b) for a, b in zip(u.tolist(), v.tolist()) if math.isfinite(a) and math.isfinite(b)]
        plt.scatter([a for a, _ in shown], [b for _, b in shown], marker=MARKERS[i % len(MARKERS)],
                    label=s.label, **_style(palette, i))

    # Ejes x, y, z desde la esquina (mín, mín, mín) de la caja, con su nombre en la punta.
    (x0, x1), (y0, y1), (z0, z1) = box
    axes_style = {"color": axes_color} if axes_color else {}
    label_style = {"color": axes_color, "background": background} if axes_color else {}
    for name, end in zip(p.labels, [(x1, y0, z0), (x0, y1, z0), (x0, y0, z1)]):
        u, v = project([x0, end[0]], [y0, end[1]], [z0, end[2]], box, view)
        plt.plot(u.tolist(), v.tolist(), marker="braille", **axes_style)
        plt.text(name, float(u[1]), float(v[1]), **label_style)

    plt.xlim(-LIMIT, LIMIT)
    plt.ylim(-LIMIT, LIMIT)
    plt.xticks([])
    plt.yticks([])
    ranges = " · ".join(f"{n} ∈ [{number(a)}, {number(b)}]" for n, (a, b) in zip(p.labels, box))
    plt.title(f"elev {view[0]:.0f}° · azim {view[1]:.0f}°   {ranges}")


def _draw_panels(plt, panels: list, palette, axes_color, background) -> None:
    """Varios diagramas con la misma x, uno debajo de otro. Los de flip, con lo positivo hacia abajo."""
    plt.subplots(len(panels), 1)
    for n, p in enumerate(panels):
        part, sign = plt.subplot(n + 1, 1), -1 if p.flip else 1
        curve, = p.series
        ys = [sign * y for y in curve.ys]
        part.plot(list(p.xlim), [0, 0], marker="braille", **({"color": axes_color} if axes_color else {}))
        part.plot(curve.xs, ys, marker="braille", **_style(palette, n))
        low, high = min(*ys, 0), max(*ys, 0)
        room = 0.3 * (high - low or 1)
        set_axes(part, curve.xs, ys, (p.labels[0] if p is panels[-1] else "", p.labels[1]), xlim=p.xlim, ylim=(low - room, high + room))
        ticks = nice_ticks(low, high)
        if len(ticks) >= 2:
            part.yticks(ticks, [tick_label(sign * tick or 0) for tick in ticks])
        if p is not panels[-1]:
            part.xlabel("")
        for text, x, y, side in p.marks:
            up = sign * y >= 0
            x += {"left": 0.015, "right": -0.015, "center": 0}[side] * p.xlim[1]      # los dos números de un salto, sin tocarse
            part.text(text, x, sign * y + (0.12 if up else -0.12) * (high - low), alignment=side,
                      **({"color": axes_color, "background": background} if axes_color else {}))
    plt.main()             # plotext se queda en el último diagrama, y la gráfica siguiente se dibujaría dentro de él


def _draw_scene(plt, scene: SimpleNamespace, palette, axes_color, background, size: tuple[int, int]) -> None:
    """Un dibujo hecho de líneas, flechas, puntos y textos, en cm. `size`: columnas y renglones, para que un círculo salga redondo."""
    left, right, low, high = scene.box
    cols, rows = max(size[0] - 2, 1), max(size[1] - 2, 1)                   # sin el marco
    unit = max((right - left) / cols, (high - low) / (2 * rows))            # cm de una columna; un renglón mide el doble
    x, y = (left + right) / 2, (low + high) / 2
    plt.xlim(x - unit * cols / 2, x + unit * cols / 2)
    plt.ylim(y - unit * rows, y + unit * rows)
    plt.xticks([])
    plt.yticks([])
    gray = {"color": axes_color} if axes_color else {}
    look = {"axis": gray, "guide": gray, "main": _style(palette, 0), "pull": _style(palette, 0), "accent": _style(palette, 1),
            "push": _style(palette, 1), "shear": _style(palette, 2)}
    for points, role in sorted(scene.lines, key=lambda line: line[1] not in ("axis", "guide")):
        plt.plot([a for a, _ in points], [b for _, b in points], marker="braille", **look[role])
    for (x1, y1), (x2, y2), role in scene.arrows:
        plt.plot([x1, x2], [y1, y2], marker="braille", **look[role])
    for (x1, y1), (x2, y2), role in scene.arrows:            # las puntas, al final: que no las tape la flecha de al lado
        turn = math.degrees(math.atan2(y2 - y1, x2 - x1)) % 360
        plt.scatter([x2], [y2], marker="→↗↑↖←↙↓↘"[round(turn / 45) % 8], **look[role])
    for a, b, role in scene.dots:
        plt.scatter([a], [b], marker="●", **look[role])
    for t in scene.texts:
        plt.text(t.plain, t.x, t.y, alignment=t.side, **({"color": axes_color, "background": background} if axes_color else {}))


def scene_text(scene: SimpleNamespace) -> str:
    """El dibujo en texto, sin marco y con los renglones que le hacen falta."""
    import plotext as plt

    left, right, low, high = scene.box
    notes = [t.y for t in scene.texts if t.role == "note"]         # las notas van debajo, como texto
    low = max(notes, default=low) + 0.2
    scene = SimpleNamespace(**{**vars(scene), "box": (left, right, low, high), "texts": [t for t in scene.texts if t.role != "note"]})
    size = SCENE + 2, round((high - low) / (right - left) * SCENE / 2) + 2
    plt.clear_figure()
    plt.theme("clear")
    plt.plotsize(*size)
    _draw_scene(plt, scene, None, None, "default", size)
    plt.frame(False)
    text = plt.uncolorize(plt.build())
    plt.clear_figure()
    return "\n".join(line.rstrip() for line in text.split("\n")).rstrip().lstrip("\n")


def draw(plt, p: SimpleNamespace, view: tuple | None = None,
         palette: list | None = None, axes_color=None, background="default", size: tuple[int, int] = (WIDTH, HEIGHT)) -> None:
    """Dibuja la gráfica con plotext; en 3D, con la vista dada o la de la gráfica.

    palette, axes_color y background son colores de plotext (los da el tema de la TUI). size, las columnas y los
    renglones que hay: solo cuenta en los dibujos a escala.
    """
    plt.clear_data()
    if hasattr(p, "scene"):
        _draw_scene(plt, p.scene, palette, axes_color, background, size)
    elif hasattr(p, "panels"):
        _draw_panels(plt, p.panels, palette, axes_color, background)
    elif p.dim == 2:
        _draw_2d(plt, p, palette, axes_color, background)
    else:
        _draw_3d(plt, p, view or p.view, palette, axes_color, background)


def format_result(value) -> str | None:
    """Gráfica en texto; None si el valor no es de plot.py."""
    if not (isinstance(value, SimpleNamespace) and hasattr(value, "series")
            and hasattr(value, "dim")):
        return None
    import plotext as plt

    if hasattr(value, "scene"):
        return scene_text(value.scene) + (tr("\n"
                                             "Guardada en {}", value.file) if value.file else "")
    plt.clear_figure()
    plt.theme("clear")
    plt.plotsize(WIDTH, PANEL * len(value.panels) if hasattr(value, "panels") else HEIGHT)
    draw(plt, value)
    text = plt.uncolorize(plt.build())
    plt.clear_figure()
    if value.file:
        text += tr("\n"
                   "Guardada en {}", value.file)
    return text
