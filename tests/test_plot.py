import math
import subprocess
import sys

import pytest
import sympy as sp

from sextant.evaluator import evaluate
from sextant.format import format_result
from sextant.modules.odes import (
    explicit_euler, explicit_euler_system, rk4, rk4_system, solve_ode,
)
from sextant.config import save_config
from sextant.modules.plot import VIEW, export, export_options, plot, project

x, y, z = sp.symbols("x y z")


# --- 2D ---

def test_function_with_range():
    p = plot(sp.sin(x), (x, 0, 2 * sp.pi))
    (curve,) = p.series
    assert p.dim == 2 and curve.kind == "line"
    assert curve.xs[0] == 0 and curve.xs[-1] == pytest.approx(2 * math.pi)
    assert max(curve.ys) == pytest.approx(1, abs=1e-3)


def test_default_range_and_text_input():
    p = plot("x**2")
    assert p.series[0].xs[0] == -10 and p.series[0].xs[-1] == 10
    assert p.series[0].ys[0] == pytest.approx(100)


def test_several_functions_and_constant():
    p = plot(sp.sin(x), 2, (x, 0, 1))
    assert len(p.series) == 2
    assert all(v == 2 for v in p.series[1].ys)


def test_undefined_values_are_nan():
    ys = plot(sp.log(x), (x, -1, 1)).series[0].ys
    assert math.isnan(ys[0]) and math.isfinite(ys[-1])


def test_ode_system_draws_every_component():
    p = plot(rk4_system("y'' + 4*y = 0", 0, [1, 0], 0.1, 1),
             explicit_euler_system("y'' + 4*y = 0", 0, [1, 0], 0.1, 1))
    labels = [s.label for s in p.series]
    assert labels[:2] == ["RK4 · y1", "RK4 · y2"]
    assert "Euler explícito · y2" in labels
    assert labels.count("exacta: y1 = cos(2*x)") == 1                # una sola vez
    exact = next(s for s in p.series if s.label == "exacta: y2 = -2*sin(2*x)")
    assert exact.kind == "line" and exact.ys[-1] == pytest.approx(-2 * math.sin(2))
    nonlinear = plot(rk4_system("y' = y - y*z, z' = -z + y*z", 0, [2, 1], 0.5, 1))
    assert [s.kind for s in nonlinear.series] == ["points", "points"]


def test_ode_methods_with_exact_solution_once():
    p = plot(rk4(y, 0, 1, 0.2, 1), explicit_euler(y, 0, 1, 0.2, 1))
    kinds = [s.kind for s in p.series]
    assert kinds.count("points") == 2 and kinds.count("line") == 1
    exact = next(s for s in p.series if s.kind == "line")
    assert exact.xs[0] == 0 and exact.xs[-1] == 1                  # rango de la EDO
    assert exact.ys[-1] == pytest.approx(math.e)
    points = p.series[0]
    assert points.label == "RK4" and len(points.xs) == 6


def test_dsolve_solution():
    p = plot(solve_ode("y'' + 4*y = 0", "y(0)=1, y'(0)=0"), (x, 0, 1))
    assert p.series[0].ys[0] == pytest.approx(1)
    assert p.series[0].ys[-1] == pytest.approx(math.cos(2))


def test_dsolve_without_conditions_fails():
    with pytest.raises(ValueError, match="C1"):
        plot(solve_ode("y' = y"), (x, 0, 1))


@pytest.mark.parametrize("items, message", [
    ((), "Nada que dibujar"),
    ((x + y + z,), "Demasiadas variables"),
    ((sp.sin(x), (x, 2, 1)), "Rango no válido"),
    ((x * y, rk4(y, 0, 1, 0.5, 1)), "2D"),
])
def test_errors(items, message):
    with pytest.raises(ValueError, match=message):
        plot(*items)


# --- 3D ---

def test_surface():
    p = plot(sp.sin(x) * sp.cos(y), (x, -3, 3), (y, -2, 2))
    (surface,) = p.series
    assert p.dim == 3 and p.view == VIEW and p.labels == ("x", "y", "z")
    assert surface.xs[0] == -3 and surface.ys[-1] == 2
    assert len(surface.zs) == len(surface.ys) and len(surface.zs[0]) == len(surface.xs)
    assert surface.zs[0][0] == pytest.approx(math.sin(-3) * math.cos(-2))


def test_surface_range_order_sets_axes():
    p = plot(x * y, (y, 0, 1), (x, 0, 2))
    assert p.labels[:2] == ("y", "x")
    assert p.series[0].xs[-1] == 1


def test_projection():
    box = [(0, 1), (0, 1), (0, 1)]
    # De frente al eje x (elev 0, azim 0): en pantalla, u es y y v es z.
    u, v = project([0.5, 0.5], [1, 0.5], [0.5, 1], box, (0, 0))
    assert u[0] == pytest.approx(0.5) and v[0] == pytest.approx(0)
    assert u[1] == pytest.approx(0) and v[1] == pytest.approx(0.375)
    # Desde arriba (elev 90, azim -90): u es x.
    u, _ = project([1], [0.5], [0.5], box, (90, -90))
    assert u[0] == pytest.approx(0.5)


# --- Texto y exportación ---

def test_text_2d_and_3d():
    text = format_result(plot(sp.sin(x), (x, 0, 3)))
    assert "sin(x)" in text and "\x1b" not in text
    text = format_result(plot(x * y, (x, 0, 1), (y, 0, 1)))
    assert "elev 30° · azim -60°" in text


@pytest.mark.parametrize("name", ["g.pdf", "g.svg", "g.png"])
def test_export_formats(tmp_path, name):
    p = plot(sp.sin(x), (x, 0, 3), file=str(tmp_path / name))
    assert p.file.endswith(name) and (tmp_path / name).stat().st_size > 1000
    assert "Guardada en" in format_result(p)


def test_export_3d_with_chosen_view(tmp_path):
    p = plot(x**2 - y**2, (x, -1, 1), (y, -1, 1))
    path = export(p, str(tmp_path / "silla.pdf"), view=(10, 45))
    assert (tmp_path / "silla.pdf").stat().st_size > 1000 and path.endswith("silla.pdf")


def test_export_with_y_axis_on_the_right():
    from matplotlib.figure import Figure

    from sextant.modules.plot import _export_2d

    p = plot(sp.sin(x), (x, 0, 3))
    p.yaxis = "right"
    figure = Figure()
    _export_2d(figure, p)
    assert figure.axes[0].yaxis.get_label_position() == "right"


def test_export_bad_format(tmp_path):
    with pytest.raises(ValueError, match="No entiendo.*pdf"):
        plot(sp.sin(x), file=str(tmp_path / "g.jpg"))


def test_lazy_imports():
    code = ("import sys, sextant.modules.plot, sextant.modules.plot_format; "
            "print(any(m in sys.modules for m in ('matplotlib', 'numpy', 'plotext', 'sympy')))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert out.stdout.strip() == "False"


def test_export_without_matplotlib_says_how_to_reinstall(tmp_path, monkeypatch):
    # None en sys.modules hace que "import matplotlib.figure" falle como si no estuviera.
    monkeypatch.setitem(sys.modules, "matplotlib.figure", None)
    p = plot(sp.sin(x), (x, 0, 1))
    with pytest.raises(ValueError, match="matplotlib.*pipx install --force sextant-eng"):
        export(p, str(tmp_path / "g.pdf"))
    assert not (tmp_path / "g.pdf").exists()


# --- Campos opcionales (diagramas de Termo y Psicro) ---

def _diagram():
    """Gráfica hecha a mano como la prepararían thermo o psychro."""
    from types import SimpleNamespace as NS

    return NS(dim=2, labels=("s", "P"), view=None, file="",
              tex_labels=("$s$ [kJ/(kg·K)]", "$P$ [bar]"), yscale="log",
              xlim=(0, 10), title="Agua · T-s", texts=[("1", 6.0, 10.0), ("2", 7.0, 1.0)],
              series=[NS(kind="line", style="guide", label="", tex="",
                         xs=[0, 4, 8], ys=[0.01, 200, 0.01]),
                      NS(kind="line", style="faint", label="", tex="",
                         xs=[0, 9], ys=[1, 100]),
                      NS(kind="line", label="P = 10 bar", tex="$P = 10$ bar",
                         xs=[1, 6, 9], ys=[10, 10, 10]),
                      NS(kind="points", style="dots", label="", tex="",
                         xs=[6.0, 7.0], ys=[10.0, 1.0])])


def test_export_optional_fields():
    from matplotlib.figure import Figure

    from sextant.modules.plot import _export_2d

    figure = Figure()
    _export_2d(figure, _diagram())
    ax = figure.axes[0]
    assert ax.get_yscale() == "log" and ax.get_xscale() == "linear"
    assert ax.get_xlim() == (0, 10)
    assert ax.get_xlabel() == "$s$ [kJ/(kg·K)]" and ax.get_title() == "Agua · T-s"
    assert [t.get_text() for t in ax.texts] == ["1", "2"]
    # Solo la isobara va a la leyenda: las guías y los puntos sin nombre no.
    assert ax.get_legend_handles_labels()[1] == ["$P = 10$ bar"]


def test_export_without_legend_when_nothing_is_named():
    from matplotlib.figure import Figure

    from sextant.modules.plot import _export_2d

    p = _diagram()
    p.series = p.series[:2]
    figure = Figure()
    _export_2d(figure, p)
    assert figure.axes[0].get_legend() is None


@pytest.mark.parametrize("name", ["d.pdf", "d.svg"])
def test_export_diagram_file(tmp_path, name):
    path = export(_diagram(), str(tmp_path / name))
    assert path.endswith(name) and (tmp_path / name).stat().st_size > 1000


def test_text_with_optional_fields():
    text = format_result(_diagram())
    assert "Agua · T-s" in text and "P = 10 bar" in text


def test_draw_guides_use_axes_color_and_keep_palette():
    """Las guías van con el color de los ejes y la primera serie normal coge el primer color."""
    calls = []

    class Recorder:
        def __getattr__(self, name):
            return lambda *args, **kwargs: calls.append((name, args, kwargs))

    from sextant.modules.plot_format import draw

    draw(Recorder(), _diagram(), palette=["green", "orange"], axes_color="gray",
         background="black")
    plots = [kw.get("color") for name, _, kw in calls if name == "plot"]
    assert plots == ["gray", "gray", "green"]
    assert [kw["color"] for name, _, kw in calls if name == "scatter"] == ["orange"]
    # El eje y es log: los datos llegan ya en log10 y nunca se usa plt.yscale("log"),
    # que plotext vuelve a aplicar en cada redibujo.
    assert not any(name == "yscale" for name, _, _ in calls) and ("xlim", (0, 10), {}) in calls
    first_plot = next(args for name, args, _ in calls if name == "plot")
    assert first_plot[1][0] == pytest.approx(-2.0)
    assert [args[0] for name, args, _ in calls if name == "text"] == ["1", "2"]


# --- Tamaño y resolución para informes ---

@pytest.mark.parametrize("text, name, size, dpi", [
    ("g.pdf", "g.pdf", (12, 8), 300),
    ("g.png 12x6 600dpi", "g.png", (12, 6), 600),
    ("g.png 600 dpi 12 x 6 cm", "g.png", (12, 6), 600),
    ("g.pdf 1x1", "g.pdf", (12, 12), 300),          # números pequeños: proporción
    ("g.pdf 4x3", "g.pdf", (12, 9), 300),
    ("g.pdf 16:9", "g.pdf", (12, 6.75), 300),
    ("g.pdf 16x9", "g.pdf", (16, 9), 300),
    ("g.svg 8,5×6", "g.svg", (8.5, 6), 300),
    ("g.pdf 4x4cm", "g.pdf", (4, 4), 300),
    ("g.pdf 5x3in", "g.pdf", (12.7, 7.62), 300),
    ("C:/mis informes/gráfica 12x6.PDF 10x7", "C:/mis informes/gráfica 12x6.PDF", (10, 7), 300),
])
def test_export_options(text, name, size, dpi):
    found = export_options(text)
    assert found[0] == name and found[2] == dpi
    assert found[1] == pytest.approx(size)


@pytest.mark.parametrize("text, message", [
    ("g.jpg", "No entiendo"), ("g.pdf grande", "No entiendo"), ("g.pdf 200x6", "entre 3 y 100"),
    ("g.pdf 12x1", "entre 3 y 100"), ("g.pdf 0x0", "entre 3 y 100"), ("g.png 9999dpi", "entre 50 y 1200"),
])
def test_export_options_errors(text, message):
    with pytest.raises(ValueError, match=message):
        export_options(text)


@pytest.mark.parametrize("code", ["plot(sin(x), cos(x), (x, 0, 6))", "plot(x*y, (x, -1, 1), (y, -1, 1))"])
def test_png_has_exactly_the_requested_size(tmp_path, code):
    import struct

    path = export(evaluate(code, {}), f"{tmp_path / 'g.png'} 12x6 200dpi")
    width, height = struct.unpack(">II", open(path, "rb").read()[16:24])   # cabecera del PNG
    assert width == pytest.approx(12 / 2.54 * 200, abs=1)
    assert height == pytest.approx(6 / 2.54 * 200, abs=1)


@pytest.mark.filterwarnings("error")   # un signo sin letra («missing from font») es un aviso
def test_unicode_names_are_drawn(tmp_path):
    p = evaluate("plot(sin(x), (x, 0, 6))", {})
    p.series[0].tex, p.tex_labels, p.title = "x₄₂", ["ṁ₁ [kg/s]", "η, ΔT₁ [°C]"], "Caudal · años"
    assert export(p, str(tmp_path / "g.png"))
    assert export(p, str(tmp_path / "g.pdf"))


# --- Coma o punto decimal ---

def _drawn(monkeypatch, p, file):
    """Los textos de una gráfica exportada: (números del eje x, leyenda, título)."""
    from matplotlib.figure import Figure

    figures = []
    monkeypatch.setattr(Figure, "savefig", lambda self, *args, **kw: (self.canvas.draw(), figures.append(self)))
    export(p, file)
    ax = figures[0].axes[0]
    return [t.get_text() for t in ax.get_xticklabels()], ax.get_legend_handles_labels()[1], ax.get_title()


@pytest.mark.parametrize("option, chosen, comma", [
    ("", ".", False), ("", ",", True), (" coma", ".", True), (" 12x6 comma", ".", True), (" punto", ",", False), (" point 12x6", ",", False)])
def test_decimal_comma_or_point(tmp_path, monkeypatch, option, chosen, comma):
    save_config("decimal", chosen)
    p = evaluate("plot(sin(2.5*x), (x, 0, 1))", {})
    p.title = "r² = 0.99"
    ticks, legend, title = _drawn(monkeypatch, p, f"{tmp_path / 'g.pdf'}{option}")
    assert any("0{,}2" in t for t in ticks) == comma and any("0.2" in t for t in ticks) != comma
    assert ("2{,}5" in legend[0]) == comma and title == ("r² = 0,99" if comma else "r² = 0.99")


def test_options_without_a_file_are_for_later(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    p = evaluate("plot(sin(x), (x, 0, 1), file='14x7 coma')", {})
    assert p.file == "" and not list(tmp_path.iterdir())
    assert any("{,}" in t for t in _drawn(monkeypatch, p, "g.pdf")[0])
    with pytest.raises(ValueError, match="entre 3 y 100"):
        evaluate("plot(sin(x), (x, 0, 1), file='200x7 coma')", {})
    surface = evaluate("plot(x*y, (x, -1, 1), (y, -1, 1))", {})
    monkeypatch.undo()
    assert export(surface, str(tmp_path / "s.pdf coma"))


def test_alloy_names_keep_their_point(tmp_path, monkeypatch):
    p = _diagram()
    p.title, p.references = "356.0-T6", []
    assert _drawn(monkeypatch, p, f"{tmp_path / 'g.pdf'} coma")[2] == "356.0-T6"
