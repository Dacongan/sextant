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


def _draw_2d(plt, p: SimpleNamespace, palette) -> None:
    markers = iter(MARKERS * 3)
    for i, s in enumerate(p.series):
        style = _style(palette, i)
        if s.kind == "points":
            plt.scatter(s.xs, s.ys, marker=next(markers), label=s.label, **style)
            continue
        for k, (xs, ys) in enumerate(_segments(s.xs, s.ys)):
            plt.plot(xs, ys, marker="braille", label=s.label if k == 0 else None, **style)
    # El rango pedido entero, aunque la curva tenga huecos (log(x) con x < 0).
    xs = [x for s in p.series for x in s.xs]
    plt.xlim(min(xs), max(xs))
    plt.xlabel(p.labels[0])
    plt.ylabel(p.labels[1])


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
        _draw_2d(plt, p, palette)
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
