"""Dibujo de las gráficas de plot.py con plotext.

draw() da las órdenes de plotext sobre el objeto que se le pase: el módulo plotext
(texto para `sextant calc` y el historial) o el .plt de un PlotextPlot de la TUI,
así que el dibujo se escribe una sola vez.
"""

import math
from types import SimpleNamespace

from sextant.format import number

WIDTH, HEIGHT = 72, 22                  # tamaño del dibujo de texto, en caracteres
MARKERS = ["●", "×", "+", "◆", "■"]     # puntos de cada método (sin colores hacen falta formas)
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


def tick_label(value: float) -> str:
    """Texto de una marca: 0.01, 100, 2500 o 1e-05."""
    return f"{value:g}"


def set_axes(plt, xs: list, ys: list, labels: tuple, xlog: bool = False, ylog: bool = False,
             xlim: tuple | None = None, ylim: tuple | None = None) -> None:
    """Límites, marcas redondas y el nombre de cada eje con su unidad («h [kJ/kg]»)."""
    for axis, values, log, limits, label in (("x", xs, xlog, xlim, labels[0]),
                                             ("y", ys, ylog, ylim, labels[1])):
        values = [v for v in values if math.isfinite(v) and (v > 0 or not log)]
        if limits is None and values:
            limits = (min(values), max(values))
        if limits is not None and limits[1] > limits[0] and (limits[0] > 0 or not log):
            # En escala log, plotext toma los límites ya en log10 (las marcas, no).
            getattr(plt, f"{axis}lim")(*(map(math.log10, limits) if log else limits))
            ticks = nice_ticks(*limits, log=log)
            if len(ticks) >= 2:
                getattr(plt, f"{axis}ticks")(ticks, [tick_label(t) for t in ticks])
        if log:
            getattr(plt, f"{axis}scale")("log")
    plt.xlabel(f"{labels[0]} →")
    plt.ylabel(f"↑ {labels[1]}")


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


def _style(palette: list | None, i: int) -> dict:
    return {"color": palette[i % len(palette)]} if palette else {}


def _draw_2d(plt, p: SimpleNamespace, palette, axes_color, background) -> None:
    markers = iter(MARKERS * 3)
    guide = {"color": axes_color} if axes_color else {}
    i = 0   # las series "guide" y "faint" no gastan colores de la paleta
    for s in p.series:
        kind = getattr(s, "style", "main")
        if kind in ("guide", "faint"):
            for xs, ys in _segments(s.xs, s.ys):
                plt.plot(xs, ys, marker="braille", **guide)
            continue
        style = _style(palette, i)
        i += 1
        if kind == "dots":
            for xs, ys in _segments(s.xs, s.ys):
                plt.scatter(xs, ys, marker="●", label=s.label or None, **style)
        elif s.kind == "points":
            plt.scatter(s.xs, s.ys, marker=next(markers), label=s.label, **style)
        else:
            for k, (xs, ys) in enumerate(_segments(s.xs, s.ys)):
                plt.plot(xs, ys, marker="braille", label=s.label if k == 0 else None, **style)
    for text, x, y in getattr(p, "texts", []):
        plt.text(text, x, y, **({"color": axes_color, "background": background}
                                if axes_color else {}))

    # El rango pedido entero, aunque la curva tenga huecos (log(x) con x < 0).
    xs = [x for s in p.series for x in s.xs]
    ys = [y for s in p.series for y in s.ys]
    set_axes(plt, xs, ys, p.labels, xlog=getattr(p, "xscale", "linear") == "log",
             ylog=getattr(p, "yscale", "linear") == "log",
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
    for i, s in enumerate(p.series):
        style = _style(palette, i)
        for k, (xs, ys, zs) in enumerate(_wires(s)):
            u, v = project(xs, ys, zs, box, view)
            for m, (us, vs) in enumerate(_segments(u.tolist(), v.tolist())):
                first = k == 0 and m == 0
                plt.plot(us, vs, marker="braille", label=s.label if first else None, **style)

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


def draw(plt, p: SimpleNamespace, view: tuple | None = None,
         palette: list | None = None, axes_color=None, background="default") -> None:
    """Dibuja la gráfica con plotext; en 3D, con la vista dada o la de la gráfica.

    palette, axes_color y background son colores de plotext (los da el tema de la TUI).
    """
    plt.clear_data()
    if p.dim == 2:
        _draw_2d(plt, p, palette, axes_color, background)
    else:
        _draw_3d(plt, p, view or p.view, palette, axes_color, background)


def format_result(value) -> str | None:
    """Gráfica en texto; None si el valor no es de plot.py."""
    if not (isinstance(value, SimpleNamespace) and hasattr(value, "series")
            and hasattr(value, "dim")):
        return None
    import plotext as plt

    plt.clear_figure()
    plt.theme("clear")
    plt.plotsize(WIDTH, HEIGHT)
    draw(plt, value)
    text = plt.uncolorize(plt.build())
    plt.clear_figure()
    if value.file:
        text += f"\nGuardada en {value.file}"
    return text
