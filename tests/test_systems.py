import subprocess
import sys

import pytest
import sympy as sp

from sextant.format import format_result, short_result
from sextant.modules.systems import det, eigen, gauss, inv, linear, numeric, rank, symbolic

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


def test_linear_accepts_sympy_matrix():
    A = sp.Matrix([[2, 1], [1, -1]])
    assert linear(A, sp.Matrix([3, 0])) == pytest.approx([1, 1])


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


# --- Gauss-Jordan ---

A3 = sp.Matrix([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]])


def test_gauss_unique_solution_exact():
    r = gauss(A3, sp.Matrix([8, -11, -3]))
    assert r.kind == "determinado"
    assert r.solution == [2, 3, -1]
    assert all(isinstance(v, sp.Integer) for v in r.solution)
    assert r.rank == r.rank_ab == 3
    assert r.ref_name == "numpy.linalg.solve"
    assert r.reference == pytest.approx([2, 3, -1])
    assert r.error < 1e-12
    assert r.rref == sp.Matrix([[1, 0, 0, 2], [0, 1, 0, 3], [0, 0, 1, -1]])


def test_gauss_steps_with_fractions():
    r = gauss(A3, [8, -11, -3])
    ops = [op for step, _ in r.steps for op in step]
    assert ops[:3] == ["F1 ← F1 / 2", "F2 ← F2 + 3·F1", "F3 ← F3 + 2·F1"]
    assert r.steps[0][1][0, 1] == sp.Rational(1, 2)


def test_gauss_swaps_rows_when_pivot_is_zero():
    r = gauss([[0, 1], [1, 1]], [1, 2])
    assert r.steps[0][0] == ["F1 ↔ F2"]
    assert r.solution == [1, 1]


def test_gauss_decimals_become_fractions():
    r = gauss([[0.5, 1], [1, 1 / 3]], [1, 0])
    assert r.solution == [sp.Rational(-2, 5), sp.Rational(6, 5)]


def test_gauss_underdetermined_general_solution():
    r = gauss([[1, 2, 3], [2, 4, 6]], [1, 2])
    t1, t2 = r.params
    assert r.kind == "indeterminado" and r.rank == r.rank_ab == 1
    assert r.solution == [1 - 2 * t1 - 3 * t2, t1, t2]
    assert r.reference is None


def test_gauss_inconsistent():
    r = gauss([[1, 2], [2, 4]], [1, 3])
    assert r.kind == "incompatible"
    assert (r.rank, r.rank_ab) == (1, 2)
    assert r.solution is None


def test_gauss_complex():
    r = gauss([[1 + 2j, 1], [1, 1]], [1, 0])
    assert r.solution == [-sp.I / 2, sp.I / 2]
    assert r.error < 1e-12


def test_gauss_without_b_reduces_a():
    r = gauss([[1, 2], [3, 4]])
    assert r.rref == sp.eye(2)
    assert r.kind is None and r.rank == 2


def test_gauss_size_mismatch():
    with pytest.raises(ValueError, match="b tiene 3 elementos y A tiene 2 filas"):
        gauss([[1, 2], [3, 4]], [1, 2, 3])


def test_gauss_format():
    r = gauss(A3, [8, -11, -3])
    text = format_result(r)
    assert text.startswith("x = (2, 3, -1)  (Gauss-Jordan)")
    assert "Matriz ampliada [A│b]" in text
    assert "1) F1 ← F1 / 2" in text
    assert " 1  1/2  -1/2  │    4" in text
    assert "compatible determinado" in text
    assert "x₃ = -1" in text
    assert short_result(r) == "x = (2, 3, -1)  (Gauss-Jordan) …"


def test_gauss_format_other_cases():
    assert "x₁ = -2·t₁ - 3·t₂ + 1" in format_result(gauss([[1, 2, 3], [2, 4, 6]], [1, 2]))
    assert format_result(gauss([[1, 2], [2, 4]], [1, 3])).startswith("Incompatible")
    text = format_result(gauss([[1, 0], [0, 1]]))
    assert "Ya está en forma escalonada reducida" in text and "│" not in text


# --- det, inv, rank, autovalores ---

def test_det_inv_rank():
    assert det([[1, 2], [3, 4]]) == -2
    assert inv([[1, 2], [3, 4]]) == sp.Matrix([[-2, 1], [sp.Rational(3, 2), sp.Rational(-1, 2)]])
    assert rank([[1, 2], [2, 4]]) == 1
    assert det(A3) == -1


def test_inv_singular_and_det_not_square():
    with pytest.raises(ValueError, match="singular"):
        inv([[1, 2], [2, 4]])
    with pytest.raises(ValueError, match="cuadrada"):
        det([[1, 2, 3], [4, 5, 6]])


def test_eigen_exact():
    r = eigen([[2, 1], [1, 2]])
    assert r.exact and r.values == [1, 3]
    assert [mult for _, mult, _ in r.eigen] == [1, 1]
    assert r.eigen[1][2][0] == sp.Matrix([1, 1])


def test_eigen_complex_and_format():
    assert set(eigen([[0, -1], [1, 0]]).values) == {sp.I, -sp.I}
    text = format_result(eigen([[1, 2], [3, 4]]))
    assert "5/2 + sqrt(33)/2" in text and "5.3723" in text


def test_eigen_large_is_numeric():
    r = eigen(sp.diag(2, 3, 4, 5, 6))
    assert not r.exact
    assert r.values == pytest.approx([2, 3, 4, 5, 6])
    assert "numpy.linalg.eig" in format_result(r)
