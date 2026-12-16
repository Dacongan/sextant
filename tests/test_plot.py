import math
import subprocess
import sys

import pytest
import sympy as sp

from sextant.format import format_result
from sextant.modules.odes import (
    explicit_euler, explicit_euler_system, rk4, rk4_system, solve_ode,
)
from sextant.modules.plot import VIEW, export, plot, project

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


def test_export_bad_format(tmp_path):
    with pytest.raises(ValueError, match="Formato"):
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
    with pytest.raises(ValueError, match="matplotlib.*pipx install -e --force"):
        export(p, str(tmp_path / "g.pdf"))
    assert not (tmp_path / "g.pdf").exists()
