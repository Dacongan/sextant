"""Gráficas: curvas y(x), superficies z(x, y) y soluciones de EDOs.

plot() solo calcula los puntos. El dibujo en la terminal lo hace plot_format.py
y export() guarda la gráfica en PDF, SVG o PNG con matplotlib (import diferido,
sin abrir ninguna ventana).

En 3D, la vista es (elevación, azimut) en grados, como en matplotlib. Parte de la
vista clásica (30°, -60°) y la TUI deja girarla con las teclas antes de exportar.

Detrás del nombre del archivo se pueden dar el tamaño y la resolución, en cualquier
file= de Sextant: "g.pdf 12x6" (cm), "g.png 1x1 600dpi" (proporción). La gráfica se
guarda con ese tamaño exacto y el texto a 9 pt, para ponerla en LaTeX sin escalarla.
Con "coma" o "punto" se elige cómo se escriben los decimales: "g.pdf 12x6 coma". Sin nombre
de archivo ("coma"), no se guarda, pero vale para cuando se exporte en un informe.

Campos opcionales de una gráfica 2D, para que otros módulos (los diagramas de Termo
y Psicro) preparen sus series y usen este mismo exportador:
- xscale, yscale: "linear" (por defecto) o "log".
- xlim, ylim: (mín, máx) de cada eje; sin ellos, el rango de los datos.
- tex_labels: nombres de los ejes tal cual para el PDF ("$s$ [kJ/(kg·K)]").
- title: título de la gráfica.
- texts: lista de (texto, x, y) que se escriben junto al punto (x, y).
- yaxis: "left" (por defecto) o "right": lado del eje y en el archivo exportado
  (el diagrama psicrométrico lo lleva a la derecha, como las cartas de ASHRAE).
- style de cada serie: "main" (por defecto), "guide" (gris), "faint" (gris claro),
  "dots" (puntos negros) o "cloud" (puntos con su color y su leyenda, sin unir). Las "guide" y "faint" no salen en la leyenda.
"""

import re
from types import SimpleNamespace

from sextant.i18n import tr

CATEGORY = tr("Gráficas")     # categoría del menú de funciones (Ctrl+F en la Hoja)
CATEGORY_ORDER = 90

VIEW = (30.0, -60.0)       # vista 3D clásica de matplotlib: elevación y azimut
RANGE = (-10.0, 10.0)      # rango por defecto si no se da (x, a, b)
POINTS_2D = 400            # puntos de cada curva
POINTS_3D = 40             # puntos por lado de la malla de una superficie
FORMATS = (".pdf", ".svg", ".png")

# --- Exportación para informes ---
SIZE = (12.0, 8.0)         # cm: cabe en el ancho de texto de un documento de LaTeX
RATIO_WIDTH = 12.0         # cm de ancho de una proporción (1x1, 4x3...)
SMALLEST = 5.0             # por debajo de estos cm, «1x1» o «4x3» son proporciones
LARGEST = 100.0            # cm
DPI, DPI_RANGE = 300, (50, 1200)   # solo cuenta en los PNG: PDF y SVG son vectoriales
CM_PER_INCH = 2.54

OPTION = r"(?:[\d.,]+\s*(?:[x×:]\s*[\d.,]+\s*(?:cm|in)?|dpi)|coma|punto|comma|point)"
FILE_AND_OPTIONS = re.compile(rf"^(.*?\.(?:pdf|svg|png))((?:\s+{OPTION})*)\s*$", re.IGNORECASE)
ONLY_OPTIONS = re.compile(rf"\s*{OPTION}(?:\s+{OPTION})*\s*", re.IGNORECASE)
SIZE_OPTION = re.compile(r"([\d.,]+)\s*[x×:]\s*([\d.,]+)\s*(cm|in)?", re.IGNORECASE)
DPI_OPTION = re.compile(r"([\d.,]+)\s*dpi", re.IGNORECASE)
DECIMAL_OPTION = re.compile(r"\s(coma|punto|comma|point)\b", re.IGNORECASE)

WRONG_FILE = tr("No entiendo «{}». Escribe un archivo .pdf, .svg o .png y, si quieres, el tamaño en cm "
              "y la resolución: grafica.pdf 12x6 600dpi. Con «coma» o «punto» detrás eliges los decimales")
WRONG_SIZE = tr("El tamaño {} no vale: cada lado, entre 3 y 100 cm")
WRONG_DPI = tr("La resolución {} dpi no vale: entre 50 y 1200")

# Colores de Okabe e Ito, que distingue también quien no ve bien los colores. Cada curva lleva
# además su tipo de línea, para que se distingan al imprimir en blanco y negro.
COLORS = ["#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000"]
LINES = ["-", "--", "-.", ":", (0, (5, 1, 1, 1, 1, 1)), (0, (8, 2)), "-"]
MARKERS = ["o", "s", "^", "D", "v", "P", "X"]

# Estilo de las figuras de revista: letra Times (STIX, la trae matplotlib) de 9 pt, marcas hacia
# dentro en los cuatro lados y líneas finas. Los textos del PDF se incrustan como texto.
PAPER_STYLE = {
    "font.family": ["STIXGeneral", "DejaVu Serif"],   # la segunda, para signos que falten en STIX
    "mathtext.fontset": "stix", "font.size": 9,
    "axes.labelsize": 9, "axes.titlesize": 9, "legend.fontsize": 8,
    "xtick.labelsize": 8, "ytick.labelsize": 8,
    "axes.linewidth": 0.6, "lines.linewidth": 1.2, "lines.markersize": 3.5,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "xtick.minor.visible": True, "ytick.minor.visible": True,
    "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 3.5, "ytick.major.size": 3.5,
    "xtick.minor.width": 0.4, "ytick.minor.width": 0.4, "xtick.minor.size": 2, "ytick.minor.size": 2,
    "grid.color": "0.85", "grid.linewidth": 0.4, "axes.axisbelow": True,
    "legend.frameon": True, "legend.framealpha": 0.9, "legend.edgecolor": "none", "legend.borderpad": 0.3,
    "axes.formatter.use_mathtext": True, "pdf.fonttype": 42,
}


def _range(item) -> tuple:
    """(x, 0, 2*pi) → (x, 0.0, 6.283...)"""
    import sympy as sp

    var, a, b = item
    a, b = float(sp.N(a)), float(sp.N(b))
    if not (abs(a) < float("inf") and abs(b) < float("inf")) or a >= b:
        raise ValueError(tr("Rango no válido para {}: escribe ({}, a, b) con a < b finitos",
                            var, var))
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
            raise ValueError(tr("La solución tiene constantes libres ({}): da condiciones "
                                "iniciales en edo()", ', '.join(constants)))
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
                                          label=tr("exacta: {} = {}", name, e), tex=tr("exacta: ${}$",
                                                                                tex)))
    return series, r.x, (xs[0], xs[-1])


def _is_data(item) -> bool:
    """True si es una columna de datos: [1, 2] o [1, 2] [V]."""
    import sympy as sp

    if isinstance(item, list):
        return bool(item) and not any(isinstance(i, (sp.Basic, list, tuple)) and not getattr(i, "is_number", False) for i in item)
    return hasattr(item, "units") and getattr(item.magnitude, "ndim", 0) == 1


def _converted(values, unit, target, u=None) -> list:
    """Los números, en la unidad del eje; con u, su incertidumbre."""
    import numpy as np

    from sextant.modules.units import registry

    if unit == target or u is None and values is None:
        return u if u is not None else values
    make = lambda numbers: registry().Quantity(np.array(numbers, dtype=float), unit or "").to(target or "").magnitude
    return (make(values) if u is None else make(np.add(values, u)) - make(values)).tolist()


def _data_series(items: list, names: list) -> tuple[list, list, list, int]:
    """(puntos con sus barras y rectas de los ajustes, los demás datos de plot, el nombre de cada eje, filas sin dato).

    Las columnas van por parejas, x e y: plot(I, V). Todas, en las unidades de la primera pareja.
    """
    import numpy as np
    import sympy as sp

    from sextant.format import pretty_name
    from sextant.modules.stats import _pairs, axis_label, short_name
    from sextant.modules.stats_format import fit_label

    rest, series, fits, labels, units, skipped = [], [], [], [], None, 0
    pairs = []       # (x, y, nombre de x, nombre de y) de cada pareja de columnas
    pending = list(zip(items, names, range(len(items))))
    while pending:
        item, name, n = pending.pop(0)
        if getattr(item, "stat", None) == "fit":
            fits.append(item)
        elif not _is_data(item):
            rest.append(item)
        elif not pending or not _is_data(pending[0][0]):
            raise ValueError(tr("Para dibujar datos hacen falta dos columnas, x e y: plot(I, V)"))
        else:
            y, y_name, _ = pending.pop(0)
            xs, ys, data = _pairs(item, y, 1)
            units = units or data.units
            skipped += data.skipped
            pairs.append((xs.tolist(), ys.tolist(), *(short_name(text) if text else axis for text, axis in ((name, "x"), (y_name, "y")))))
            (x_unit, y_unit), (x_axis, y_axis) = data.units, units
            label = pretty_name(short_name(y_name)) if y_name else tr("datos")
            labels = labels or [axis_label(pretty_name(short_name(text)) if text else axis, unit)
                                for text, axis, unit in zip((name, y_name), "xy", units)]
            series.append(SimpleNamespace(
                kind="points", style="data", label=label, tex=label, xs=_converted(xs.tolist(), x_unit, x_axis),
                ys=_converted(ys.tolist(), y_unit, y_axis),
                ux=None if data.ux is None else _converted(xs, x_unit, x_axis, data.ux.tolist()),
                uy=None if data.uy is None else _converted(ys, y_unit, y_axis, data.uy.tolist())))
            series[-1].without_u = [i for i, u in ((n, data.ux), (n + 1, data.uy)) if u is None]
    for fit in fits:
        if not series:          # el ajuste solo: también sus puntos
            units = fit.data_units
            labels = [axis_label(axis, unit) for axis, unit in zip("xy", units)]
            series.append(SimpleNamespace(kind="points", style="data", label=tr("datos"), tex=tr("datos"),
                                          xs=fit.x, ys=fit.y, ux=fit.ux, uy=fit.uy, without_u=[]))
        xs = np.linspace(min(fit.x), max(fit.x), POINTS_2D)
        ys = sp.lambdify(sp.Symbol("x"), fit.expr, "numpy")(xs) * np.ones_like(xs)
        # Los nombres de sus columnas; si no están en la gráfica, los de los ejes.
        found = [names for *data, names in ((x, y, names) for x, y, *names in pairs) if data == [fit.x, fit.y]]
        names = (found or [pair[2:] for pair in pairs] or [("x", "y")])[0]
        label, tex = fit_label(fit, *names, units)
        series.append(SimpleNamespace(kind="line", label=label, tex=tex, fit=fit, legend=(*names, units),
                                      xs=_converted(xs.tolist(), fit.data_units[0], units[0]),
                                      ys=_converted(ys.tolist(), fit.data_units[1], units[1])))
    return series, rest, labels, skipped


def plot(*items, file: str = "", view: tuple = VIEW, xlabel: str = "", ylabel: str = "",
         names: tuple = ()) -> SimpleNamespace:
    """Gráfica 2D de y(x), 3D de z(x, y) o de datos: plot(sin(x), (x, 0, 2*pi)), plot(I, V); file="g.pdf" la exporta"""
    import numpy as np
    import sympy as sp

    if any(getattr(item, "beam", None) for item in items):
        return _beam_plot(items, file)
    if any(getattr(item, "stress", None) for item in items):
        return _mohr_plot(items, file)
    if any(getattr(item, "buckling", None) for item in items):
        return _buckling_plot(items, file)
    ranges, exprs, series, exacts = [], [], [], set()
    ode_var, ode_span = None, None
    points, items, axes, skipped = _data_series(items, [*names, *[""] * (len(items) - len(names))])
    if points:
        xs = [x for s in points for x in s.xs]
        ode_span = (min(xs), max(xs)) if min(xs) < max(xs) else None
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
    if not exprs and not series and not points:
        raise ValueError(tr("Nada que dibujar: plot(sin(x), (x, 0, 2*pi))"))

    names = {s for e, _, _ in exprs for s in e.free_symbols}
    names |= {r[0] for r in ranges}
    if ode_var is not None:
        names.add(ode_var)
    if len(names) > 2:
        raise ValueError(tr("Demasiadas variables ({}): una para 2D, dos para 3D",
                            ', '.join(sorted(map(str, names)))))

    if len(names) == 2:
        if series or points:
            raise ValueError(tr("Las EDOs se dibujan en 2D: no las mezcles con superficies"))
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
    result = SimpleNamespace(dim=2, labels=(str(var), "y"), series=points + curves + series,
                             view=None, file="")
    if points or xlabel or ylabel:
        axes = axes or result.labels
        result.labels = result.tex_labels = (xlabel or axes[0], ylabel or axes[1])
        result.without_u = [n for s in points for n in getattr(s, "without_u", ())]
        if skipped:
            result.gap_warning = tr("Filas sin usar, porque les falta x o y: {}", skipped)
    if file:
        result.asked = file
        result.file = export(result, file)
    return result


def _beam_plot(items: tuple, file: str) -> SimpleNamespace:
    """Los diagramas de una viga: N, V, M y la deformada."""
    from sextant.modules.beams import diagrams

    if len(items) != 1 or items[0].beam != "whole":
        raise ValueError(tr("Los diagramas son de una sola viga entera: plot(v), con v = viga(…)"))
    result = diagrams(items[0])
    if file:
        result.file = export(result, file)
    return result


def _mohr_plot(items: tuple, file: str) -> SimpleNamespace:
    """El círculo de Mohr de un estado de tensiones, con el cuadradito como está y girado."""
    from sextant.modules.stresses_format import mohr_plot

    if len(items) != 1 or items[0].stress != "state":
        raise ValueError(tr("El círculo es de un solo estado: plot(m), con m = mohr(…). Si el punto tiene dos, plot(m.encima) o plot(m.izquierda)"))
    result = mohr_plot(items[0])
    if file:
        result.file = export(result, file)
    return result


def _buckling_plot(items: tuple, file: str) -> SimpleNamespace:
    """La curva σ–λ de una barra comprimida, con la barra marcada."""
    from sextant.modules.buckling import curve_plot

    if len(items) != 1 or items[0].buckling != "whole":
        raise ValueError(tr("La curva es de una sola barra: plot(p), con p = pandeo(…)"))
    result = curve_plot(items[0])
    if file:
        result.file = export(result, file)
    return result


def update_legend(p: SimpleNamespace, fits: dict) -> None:
    """Vuelve a escribir la ecuación de cada ajuste, cuando la Hoja ya sabe el ± de sus parámetros.

    fits: {id del ajuste dibujado: el mismo, con bars}. Si cambia, se guarda otra vez el archivo de file=.
    """
    from sextant.modules.stats_format import fit_label

    changed = False
    for s in p.series:
        fit = fits.get(id(getattr(s, "fit", None)))
        if fit is None:
            continue
        label, tex = fit_label(fit, *s.legend)
        changed = changed or label != s.label
        s.label, s.tex = label, tex
    if changed and p.file:
        export(p, p.asked)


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


def export_options(file: str, size: tuple[float, float] = SIZE) -> tuple[str, tuple[float, float], int]:
    """'g.png 12x6 600dpi' → ('g.png', (12, 6), 600): archivo, tamaño en cm y resolución.

    size, el tamaño si no se escribe ninguno. «12x6» son cm (con «in», pulgadas). Un tamaño pequeño, como 1x1 o 4x3, es una
    proporción a RATIO_WIDTH cm de ancho, igual que con dos puntos (16:9).
    """
    match = FILE_AND_OPTIONS.match(file.strip())
    if match is None:
        raise ValueError(WRONG_FILE.format(file))
    name, options = match.groups()

    dpi = DPI
    if found := SIZE_OPTION.search(options):
        try:
            width, height = (float(n.replace(",", ".")) for n in found.group(1, 2))
        except ValueError:
            raise ValueError(WRONG_FILE.format(file)) from None
        unit = (found.group(3) or "").lower()
        if unit == "in":
            width, height = width * CM_PER_INCH, height * CM_PER_INCH
        elif width > 0 and not unit and (":" in found.group(0) or max(width, height) < SMALLEST):
            width, height = RATIO_WIDTH, RATIO_WIDTH * height / width
        if not (3 <= width <= LARGEST and 3 <= height <= LARGEST):
            raise ValueError(WRONG_SIZE.format(found.group(0).strip()))
        size = (width, height)
    if found := DPI_OPTION.search(options):
        dpi = int(found.group(1)) if found.group(1).isdigit() else 0
        if not DPI_RANGE[0] <= dpi <= DPI_RANGE[1]:
            raise ValueError(WRONG_DPI.format(found.group(1)))
    return name, size, dpi


def _with_comma(text: str) -> str:
    """'r² = 0.99' → 'r² = 0,99'; dentro de una fórmula, '$0{,}99$', para que no deje un hueco."""
    parts = text.split("$")
    return "$".join(re.sub(r"(?<=\d)\.(?=\d)", "{,}" if i % 2 else ",", part) for i, part in enumerate(parts))


def _comma_ticks(ax) -> None:
    """Los números de los ejes, con coma decimal."""
    from matplotlib.ticker import ScalarFormatter

    class CommaFormatter(ScalarFormatter):
        def __call__(self, x, pos=None):
            return _with_comma(super().__call__(x, pos))

        def get_offset(self):
            return _with_comma(super().get_offset())

    for name in "xyz":
        axis = getattr(ax, f"{name}axis", None)
        if axis is not None and type(axis.get_major_formatter()) is ScalarFormatter:
            axis.set_major_formatter(CommaFormatter())


def export(p: SimpleNamespace, file: str, view: tuple | None = None) -> str:
    """Guarda la gráfica en PDF, SVG o PNG y devuelve la ruta.

    file lleva el nombre y, si se quiere, el tamaño, la resolución y los decimales: "g.png 12x6 600dpi coma".
    Con las opciones solas no se guarda nada: la gráfica recuerda sus decimales para cuando se exporte.
    """
    from pathlib import Path

    from sextant.config import decimal_mark

    if found := DECIMAL_OPTION.search(f" {file}" if ONLY_OPTIONS.fullmatch(file) else FILE_AND_OPTIONS.sub(r"\2", file)):
        p.decimal = "," if found.group(1).lower() in ("coma", "comma") else "."
    if ONLY_OPTIONS.fullmatch(file):
        export_options(f"g.pdf {file}")      # un tamaño que no vale es un error también aquí
        return ""
    comma = (getattr(p, "decimal", "") or decimal_mark()) == ","
    name, size, dpi = export_options(file, getattr(p, "size", SIZE))
    path = Path(name).expanduser()

    # Figure sin pyplot: no hay backend de ventanas, así que nunca se abre ninguna.
    try:
        import matplotlib
        from matplotlib.figure import Figure
    except ImportError:
        raise ValueError(tr("Para exportar hace falta matplotlib y no está instalado. Reinstala "
                            "Sextant con: pipx install --force sextant-eng")) from None

    path.parent.mkdir(parents=True, exist_ok=True)
    with matplotlib.rc_context(PAPER_STYLE):
        # Sin recortar al guardar (bbox_inches="tight"): el archivo mide justo lo pedido.
        figure = Figure(figsize=[cm / CM_PER_INCH for cm in size], facecolor="white",
                        layout="constrained")
        if hasattr(p, "scene"):
            _export_scene(figure, p.scene, comma)
        elif hasattr(p, "panels"):
            _export_panels(figure, p.panels, comma)
        elif p.dim == 2:
            _export_2d(figure, p, comma)
        else:
            _export_3d(figure, p, view or p.view)
        if comma:
            for ax in figure.axes:
                _comma_ticks(ax)
        figure.savefig(path, dpi=dpi)
    return str(path.resolve())


def _subscripts(text: str) -> str:
    """'x₄' → 'x$_{4}$': la letra STIX no trae los subíndices de Unicode."""
    if "$" in text:   # ya es LaTeX
        return text
    return re.sub("[₀-₉]+", lambda m: "$_{" + "".join(str(ord(c) - ord("₀")) for c in m.group()) + "}$",
                  text)


def _export_2d(figure, p: SimpleNamespace, comma: bool = False) -> None:
    from sextant.modules.plot_format import near_right

    # En los diagramas de materiales no se cambian los textos: 356.0 es el nombre de una aleación.
    comma = comma and not hasattr(p, "references")
    written = lambda text: _with_comma(_subscripts(text)) if comma else _subscripts(text)
    ax = figure.add_subplot()
    drawn = 0   # curvas con color propio: las guías no cuentan
    for s in p.series:
        style = getattr(s, "style", "main")
        ux, uy = getattr(s, "ux", None), getattr(s, "uy", None)
        if ux or uy:
            ax.errorbar(s.xs, s.ys, xerr=ux, yerr=uy, fmt="none", elinewidth=0.8, capsize=2,
                        ecolor="black" if style == "dots" else COLORS[drawn % len(COLORS)])
        if style == "guide":
            ax.plot(s.xs, s.ys, color="0.45", linewidth=0.8)
        elif style == "faint":
            ax.plot(s.xs, s.ys, color="0.75", linewidth=0.4)
        elif style == "dots":
            ax.plot(s.xs, s.ys, "o", color="black", zorder=3, label=written(s.tex) or None)
        else:
            color = COLORS[drawn % len(COLORS)]
            if style == "cloud":    # con más series que colores, cambia también la forma
                shape = MARKERS[(drawn + drawn // len(COLORS)) % len(MARKERS)]
                ax.plot(s.xs, s.ys, color=color, linestyle="none", markersize=3,
                        marker=shape, label=written(s.tex) or None)
            elif s.kind == "points":
                ax.plot(s.xs, s.ys, color=color, linestyle="none" if style == "data" else ":", linewidth=0.8, markerfacecolor="white",
                        marker=MARKERS[drawn % len(MARKERS)], label=written(s.tex) or None)
            else:
                ax.plot(s.xs, s.ys, color=color, linestyle=LINES[drawn % len(LINES)], label=written(s.tex) or None)
            drawn += 1
    for text, x, y in getattr(p, "tex_texts", None) or getattr(p, "texts", []):
        left = near_right(p, x)
        ax.annotate(written(text), (x, y), xytext=(-3 if left else 3, 3),
                    textcoords="offset points", fontsize=7, ha="right" if left else "left")

    tex_labels = getattr(p, "tex_labels", None) or [f"${name}$" for name in p.labels]
    ax.set_xlabel(_subscripts(tex_labels[0]))
    ax.set_ylabel(_subscripts(tex_labels[1]))
    if getattr(p, "yaxis", "left") == "right":
        ax.yaxis.tick_right()
        ax.yaxis.set_label_position("right")
        ax.tick_params(axis="y", which="both", left=True)
    ax.set_xscale(getattr(p, "xscale", "linear"))
    ax.set_yscale(getattr(p, "yscale", "linear"))
    if getattr(p, "xlim", None):
        ax.set_xlim(*p.xlim)
    if getattr(p, "ylim", None):
        ax.set_ylim(*p.ylim)
    if getattr(p, "title", ""):
        ax.set_title(written(p.title))
    ax.grid(True)
    if ax.get_legend_handles_labels()[0]:
        ax.legend()


def _export_panels(figure, panels: list, comma: bool = False) -> None:
    """Varios diagramas con la misma x, uno debajo de otro: rellenos, y con el valor escrito en los puntos importantes."""
    import numpy as np

    written = lambda text: _with_comma(text) if comma else text
    axes = figure.subplots(len(panels), 1, sharex=True, squeeze=False)[:, 0]
    for ax, p in zip(axes, panels):
        curve, = p.series
        xs, ys = np.array(curve.xs), np.array(curve.ys)
        if p.name != "v":
            ax.fill_between(xs, ys, 0, where=ys >= 0, interpolate=True, color=COLORS[0], alpha=0.2, linewidth=0)
            ax.fill_between(xs, ys, 0, where=ys <= 0, interpolate=True, color=COLORS[1], alpha=0.2, linewidth=0)
        ax.axhline(0, color="black", linewidth=0.8)
        ax.plot(xs, ys, color="black")
        low, high = min(ys.min(), 0), max(ys.max(), 0)
        room = 0.22 * (high - low or 1)          # sitio para los números de las puntas
        ax.set_ylim(low - room, high + room)
        ax.set_xlim(*p.xlim)
        if p.flip:
            ax.invert_yaxis()
        for text, x, y, side in p.marks:
            up = (y >= 0) != p.flip
            shift = {"left": 3, "right": -3, "center": 0}[side]
            ax.annotate(written(text.replace("-", "−")), (x, y), xytext=(shift, 3 if up else -3), textcoords="offset points",
                        fontsize=8, ha=side, va="bottom" if up else "top")
        ax.set_ylabel(p.tex_labels[1])
        ax.grid(True)
    axes[-1].set_xlabel(panels[-1].tex_labels[0])
    figure.align_ylabels(axes)


def _export_scene(figure, scene: SimpleNamespace, comma: bool = False) -> None:
    """Un dibujo a escala hecho de líneas, flechas, puntos y textos."""
    from sextant.modules.stresses_format import plain_math

    colors = {"axis": "black", "text": "black", "guide": "0.4", "main": COLORS[0], "pull": COLORS[0], "accent": COLORS[1], "push": COLORS[1],
              "shear": COLORS[2]}
    written = lambda text: _with_comma(_subscripts(text)) if comma else _subscripts(text)
    ax = figure.add_subplot()
    ax.set_axis_off()
    ax.set_aspect("equal")
    left, right, low, high = scene.box
    ax.set_xlim(left, right)
    ax.set_ylim(low, high)
    arrow = lambda tail, tip, color, width: ax.annotate("", tip, tail, arrowprops={"arrowstyle": "-|>,head_width=0.18,head_length=0.35", "color": color,
                                                                                   "linewidth": width, "shrinkA": 0, "shrinkB": 0})
    for points, role in scene.lines:
        if role == "axis" and len(points) == 2 and abs(points[1][0] - points[0][0]) + abs(points[1][1] - points[0][1]) > 1:
            arrow(*points, "black", 0.6)
            continue
        ax.plot([x for x, _ in points], [y for _, y in points], color=colors[role], linestyle="--" if role == "guide" else "-",
                linewidth={"main": 1.2, "accent": 1.0}.get(role, 0.6))
    for tail, tip, role in scene.arrows:
        arrow(tail, tip, colors[role], 1.0)
    for x, y, role in scene.dots:
        ax.plot([x], [y], "o", color=colors[role], markersize=3)
    for t in scene.texts:
        ax.text(t.x, t.y, written(f"${plain_math(t.math)}$" if t.math else t.plain), ha=t.side, va="center", fontsize=8,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6} if t.math else None)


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
