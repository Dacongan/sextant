"""Gráficas: curvas y(x), superficies z(x, y) y soluciones de EDOs.

plot() solo calcula los puntos. El dibujo en la terminal lo hace plot_format.py
y export() guarda la gráfica en PDF, SVG o PNG con matplotlib (import diferido,
sin abrir ninguna ventana).

En 3D, la vista es (elevación, azimut) en grados, como en matplotlib. Parte de la
vista clásica (30°, -60°) y la TUI deja girarla con las teclas antes de exportar.

Campos opcionales de una gráfica 2D, para que otros módulos (los diagramas de Termo
y Psicro) preparen sus series y usen este mismo exportador:
- xscale, yscale: "linear" (por defecto) o "log".
- xlim, ylim: (mín, máx) de cada eje; sin ellos, el rango de los datos.
- tex_labels: nombres de los ejes tal cual para el PDF ("$s$ [kJ/(kg·K)]").
- title: título de la gráfica.
- texts: lista de (texto, x, y) que se escriben junto al punto (x, y).
- yaxis: "left" (por defecto) o "right": lado del eje y en el archivo exportado
  (el diagrama psicrométrico lo lleva a la derecha, como las cartas de ASHRAE).
- style de cada serie: "main" (por defecto), "guide" (gris), "faint" (gris claro)
  o "dots" (solo puntos, sin línea). Las "guide" y "faint" no salen en la leyenda.
"""

from types import SimpleNamespace

CATEGORY = "Gráficas"     # categoría del menú de funciones (Ctrl+F en la Hoja)
CATEGORY_ORDER = 90

VIEW = (30.0, -60.0)       # vista 3D clásica de matplotlib: elevación y azimut
RANGE = (-10.0, 10.0)      # rango por defecto si no se da (x, a, b)
POINTS_2D = 400            # puntos de cada curva
POINTS_3D = 40             # puntos por lado de la malla de una superficie
FORMATS = (".pdf", ".svg", ".png")


def _range(item) -> tuple:
    """(x, 0, 2*pi) → (x, 0.0, 6.283...)"""
    import sympy as sp

    var, a, b = item
    a, b = float(sp.N(a)), float(sp.N(b))
    if not (abs(a) < float("inf") and abs(b) < float("inf")) or a >= b:
        raise ValueError(f"Rango no válido para {var}: escribe ({var}, a, b) con a < b finitos")
    return var, a, b


def _is_range(item) -> bool:
    import sympy as sp

    return isinstance(item, tuple) and len(item) == 3 and isinstance(item[0], sp.Symbol)


def _expression(item):
    """Texto, número, expresión o y(x) = ... de edo() → expresión de SymPy y su etiqueta."""
    import sympy as sp

    if isinstance(item, sp.Eq):
        constants = sorted(s.name for s in item.rhs.free_symbols if s.name.startswith("C"))
        if constants:
            raise ValueError(f"La solución tiene constantes libres ({', '.join(constants)}): "
                             "da condiciones iniciales en edo()")
        return item.rhs, f"{item.lhs} = {item.rhs}", sp.latex(item)
    expr = sp.sympify(item)
    return expr, str(expr), sp.latex(expr)


def _evaluate(expr, variables: list, grids: list):
    """Valores reales de expr en la malla; NaN donde no existe o es complejo."""
    import numpy as np
    import sympy as sp

    f = sp.lambdify(variables, expr, modules=["numpy", "scipy"])
    with np.errstate(all="ignore"):
        values = np.asarray(f(*grids), dtype=complex)
    values = np.broadcast_to(values, grids[0].shape)
    real = values.real.copy()
    imaginary = np.abs(values.imag) > 1e-9 * np.maximum(1, np.abs(values.real))
    real[imaginary | ~np.isfinite(real)] = np.nan
    return real


def _ode_series(r: SimpleNamespace, exacts: set) -> tuple:
    """Puntos de un método numérico de odes.py y, una sola vez, su solución exacta."""
    import sympy as sp

    xs = [row[1] for row in r.rows]
    if getattr(r, "system", False):
        # Sistemas: una serie por incógnita, todas frente a x.
        names, exact = r.names, r.exact or [None] * len(r.names)
        values = [[row[2][i] for row in r.rows] for i in range(len(names))]
        methods = [f"{r.method} · {name}" for name in names]
    else:
        names, exact, values, methods = ["y"], [r.exact], [[row[2] for row in r.rows]], [r.method]
    series = [SimpleNamespace(kind="points", label=m, tex=m, xs=xs, ys=ys)
              for m, ys in zip(methods, values)]
    for name, e in zip(names, exact):
        if e is not None and f"{name} = {e}" not in exacts:
            exacts.add(f"{name} = {e}")
            tex = f"{sp.latex(sp.Symbol(name))} = {sp.latex(e)}"   # y1 → y₁ en el PDF
            series.append(SimpleNamespace(kind="exact", expr=e, var=r.x,
                                          label=f"exacta: {name} = {e}", tex=f"exacta: ${tex}$"))
    return series, r.x, (xs[0], xs[-1])


def plot(*items, file: str = "", view: tuple = VIEW) -> SimpleNamespace:
    """Gráfica 2D de y(x) o 3D de z(x, y): plot(sin(x), (x, 0, 2*pi)); file="g.pdf" la exporta"""
    import numpy as np
    import sympy as sp

    ranges, exprs, series, exacts = [], [], [], set()
    ode_var, ode_span = None, None
    for item in items:
        if _is_range(item):
            ranges.append(_range(item))
        elif isinstance(item, SimpleNamespace) and hasattr(item, "method"):
            new, ode_var, span = _ode_series(item, exacts)
            series += new
            ode_span = span if ode_span is None else (min(ode_span[0], span[0]),
                                                      max(ode_span[1], span[1]))
        elif isinstance(item, (list, tuple)) and item and all(isinstance(i, sp.Eq) for i in item):
            exprs += [_expression(i) for i in item]
        else:
            exprs.append(_expression(item))
    if not exprs and not series:
        raise ValueError("Nada que dibujar: plot(sin(x), (x, 0, 2*pi))")

    names = {s for e, _, _ in exprs for s in e.free_symbols}
    names |= {r[0] for r in ranges}
    if ode_var is not None:
        names.add(ode_var)
    if len(names) > 2:
        raise ValueError(f"Demasiadas variables ({', '.join(sorted(map(str, names)))}): "
                         "una para 2D, dos para 3D")

    if len(names) == 2:
        if series:
            raise ValueError("Las EDOs se dibujan en 2D: no las mezcles con superficies")
        return _plot_3d(exprs, ranges, names, file, view)

    # --- 2D ---
    var = ranges[0][0] if ranges else ode_var or (names.pop() if names else sp.Symbol("x"))
    a, b = ranges[0][1:] if ranges else ode_span or RANGE
    xs = np.linspace(a, b, POINTS_2D)
    curves = [SimpleNamespace(kind="line", label=label, tex=f"${tex}$", xs=xs.tolist(),
                              ys=_evaluate(e, [var], [xs]).tolist()) for e, label, tex in exprs]
    for s in series:
        if s.kind == "exact":
            s.kind, s.xs, s.ys = "line", xs.tolist(), _evaluate(s.expr, [var], [xs]).tolist()
            del s.expr, s.var
    result = SimpleNamespace(dim=2, labels=(str(var), "y"), series=curves + series,
                             view=None, file="")
    if file:
        result.file = export(result, file)
    return result


def _plot_3d(exprs, ranges, names, file, view) -> SimpleNamespace:
    """Superficies z = f(x, y) en una malla de POINTS_3D × POINTS_3D."""
    import numpy as np

    given = [r[0] for r in ranges]
    variables = given + sorted(names - set(given), key=str)
    spans = {r[0]: r[1:] for r in ranges}
    u, v = (np.linspace(*spans.get(var, RANGE), POINTS_3D) for var in variables)
    grid_u, grid_v = np.meshgrid(u, v)
    surfaces = [SimpleNamespace(kind="surface", label=label, tex=f"${tex}$",
                                xs=u.tolist(), ys=v.tolist(),
                                zs=_evaluate(e, variables, [grid_u, grid_v]).tolist())
                for e, label, tex in exprs]
    result = SimpleNamespace(dim=3, labels=(str(variables[0]), str(variables[1]), "z"),
                             series=surfaces, view=(float(view[0]), float(view[1])), file="")
    if file:
        result.file = export(result, file)
    return result


def bounds(p: SimpleNamespace) -> list:
    """[(xmin, xmax), (ymin, ymax), (zmin, zmax)] de las superficies (sin NaN)."""
    import numpy as np

    xs = [x for s in p.series for x in s.xs]
    ys = [y for s in p.series for y in s.ys]
    zs = np.array([z for s in p.series for row in s.zs for z in row], dtype=float)
    zs = zs[np.isfinite(zs)]
    z_span = (float(zs.min()), float(zs.max())) if zs.size else (0.0, 1.0)
    if z_span[0] == z_span[1]:
        z_span = (z_span[0] - 1, z_span[1] + 1)
    return [(min(xs), max(xs)), (min(ys), max(ys)), z_span]


def project(x, y, z, box: list, view: tuple) -> tuple:
    """Proyección ortogonal de puntos 3D a la pantalla (u, v) con la vista (elev, azim).

    Cada eje se lleva a [-0.5, 0.5] (z a [-0.375, 0.375], la caja 4:4:3 de matplotlib).
    """
    import numpy as np

    (x0, x1), (y0, y1), (z0, z1) = box
    x = (np.asarray(x, dtype=float) - x0) / (x1 - x0) - 0.5
    y = (np.asarray(y, dtype=float) - y0) / (y1 - y0) - 0.5
    z = ((np.asarray(z, dtype=float) - z0) / (z1 - z0) - 0.5) * 0.75
    elev, azim = np.radians(view[0]), np.radians(view[1])
    u = -np.sin(azim) * x + np.cos(azim) * y
    v = (-np.sin(elev) * np.cos(azim) * x - np.sin(elev) * np.sin(azim) * y
         + np.cos(elev) * z)
    return u, v


def export(p: SimpleNamespace, file: str, view: tuple | None = None) -> str:
    """Guarda la gráfica en PDF, SVG o PNG (según la extensión) y devuelve la ruta."""
    from pathlib import Path

    path = Path(file).expanduser()
    if path.suffix.lower() not in FORMATS:
        raise ValueError(f"Formato no admitido: «{path.suffix}». Usa .pdf, .svg o .png")

    # Figure sin pyplot: no hay backend de ventanas, así que nunca se abre ninguna.
    try:
        from matplotlib.figure import Figure
    except ImportError:
        raise ValueError("Para exportar hace falta matplotlib y no está instalado. Reinstala "
                         "Sextant con: pipx install -e --force ~/Developer/Projects/sextant") from None

    figure = Figure(figsize=(6.4, 4.8), facecolor="white")
    if p.dim == 2:
        _export_2d(figure, p)
    else:
        _export_3d(figure, p, view or p.view)
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path, bbox_inches="tight", dpi=200)
    return str(path.resolve())


def _export_2d(figure, p: SimpleNamespace) -> None:
    ax = figure.add_subplot()
    for s in p.series:
        style = getattr(s, "style", "main")
        if style == "guide":
            ax.plot(s.xs, s.ys, color="0.45", linewidth=0.9)
        elif style == "faint":
            ax.plot(s.xs, s.ys, color="0.75", linewidth=0.5)
        elif style == "dots":
            ax.plot(s.xs, s.ys, "o", color="black", markersize=4, zorder=3, label=s.tex or None)
        elif s.kind == "points":
            ax.plot(s.xs, s.ys, "o--", markersize=4, linewidth=0.8, label=s.tex or None)
        else:
            ax.plot(s.xs, s.ys, linewidth=1.5, label=s.tex or None)
    for text, x, y in getattr(p, "texts", []):
        ax.annotate(text, (x, y), xytext=(3, 3), textcoords="offset points", fontsize=8)

    tex_labels = getattr(p, "tex_labels", None) or [f"${name}$" for name in p.labels]
    ax.set_xlabel(tex_labels[0])
    ax.set_ylabel(tex_labels[1])
    if getattr(p, "yaxis", "left") == "right":
        ax.yaxis.tick_right()
        ax.yaxis.set_label_position("right")
    ax.set_xscale(getattr(p, "xscale", "linear"))
    ax.set_yscale(getattr(p, "yscale", "linear"))
    if getattr(p, "xlim", None):
        ax.set_xlim(*p.xlim)
    if getattr(p, "ylim", None):
        ax.set_ylim(*p.ylim)
    if getattr(p, "title", ""):
        ax.set_title(p.title)
    ax.grid(True, alpha=0.3)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(frameon=False)


def _export_3d(figure, p: SimpleNamespace, view: tuple) -> None:
    import numpy as np

    ax = figure.add_subplot(projection="3d")
    colormaps = ["viridis", "plasma", "cividis", "magma"]
    for i, s in enumerate(p.series):
        grid_x, grid_y = np.meshgrid(s.xs, s.ys)
        ax.plot_surface(grid_x, grid_y, np.array(s.zs, dtype=float), cmap=colormaps[i % 4],
                        linewidth=0.2, edgecolor="black", alpha=0.9)
    ax.set_xlabel(f"${p.labels[0]}$")
    ax.set_ylabel(f"${p.labels[1]}$")
    ax.set_zlabel(f"${p.labels[2]}$")
    ax.set_title(", ".join(s.tex for s in p.series))
    ax.view_init(elev=view[0], azim=view[1])
