import subprocess
import sys

import pytest
import sympy as sp

from sextant.modules.systems import linear, numeric, symbolic

x, y = sp.symbols("x y")


def test_linear_2x2():
    assert linear([[2, 1], [1, -1]], [3, 0]) == pytest.approx([1, 1])


def test_linear_complex_mesh():
    # Dos mallas con impedancias complejas: comprobamos que A·I = V
    A = [[10 + 5j, -5j], [-5j, 8 - 2j]]
    b = [230, 0]
    currents = linear(A, b)
    for row, rhs in zip(A, b):
        assert sum(a * i for a, i in zip(row, currents)) == pytest.approx(rhs)


def test_linear_singular_raises():
    with pytest.raises(ValueError, match="singular"):
        linear([[1, 2], [2, 4]], [1, 2])


def test_symbolic_linear():
    assert symbolic([x + y - 3, x - y - 1], [x, y]) == [{x: 2, y: 1}]


def test_symbolic_accepts_eq_and_single_unknown():
    solutions = symbolic(sp.Eq(x**2, 4), x)
    assert {s[x] for s in solutions} == {-2, 2}


def test_numeric_nonlinear():
    result = numeric([x**2 + y**2 - 4, x - y], [x, y], [1, 1])
    assert result == pytest.approx([2**0.5, 2**0.5])


def test_numeric_single_equation():
    assert numeric(sp.cos(x) - x, x, 1) == pytest.approx([0.739085], abs=1e-6)


def test_import_is_lazy():
    code = (
        "import sys\n"
        "import sextant.modules.systems\n"
        "assert 'sympy' not in sys.modules and 'numpy' not in sys.modules\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
