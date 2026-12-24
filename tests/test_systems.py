import subprocess
import sys

import pytest
import sympy as sp

from sextant.format import format_result, short_result
from sextant.modules.systems import det, eigen, gauss, inv, linear, numeric, rank, symbolic
from sextant.modules.units import registry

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


# --- Matrices con unidad ---

def q(value, unit):
    """Número, lista o matriz con una unidad para todo."""
    return registry().Quantity(sp.Matrix(value) if isinstance(value, list) else value, unit)


K = [[2, 0], [0, 4]]


def check(values, numbers, unit):
    """Cada valor lleva justo esa unidad (sin convertir) y ese número."""
    assert [v.units for v in values] == [registry().Unit(unit)] * len(numbers)
    assert [complex(v.magnitude) for v in values] == pytest.approx(numbers)


@pytest.mark.parametrize("solve", [linear, lambda A, b: gauss(A, b).solution])
@pytest.mark.parametrize("A, b, numbers, unit", [
    (q(K, "kN/m"), q([10, 20], "kN"), [5, 5], "m"),
    (q(K, "kN/m"), q([10, 20], "N"), [0.005, 0.005], "m"),        # N y kN se simplifican
    (q(K, "kN/m"), [10, 20], [5, 5], "m/kN"),
    (K, q([10, 20], "kN"), [5, 5], "kN"),
    (q(K, "kN/m"), [q(10, "kN"), q(20000, "N")], [5, 5], "m"),    # unidad en cada elemento
])
def test_solution_has_its_unit(solve, A, b, numbers, unit):
    check(solve(A, b), numbers, unit)


def test_solution_without_unit_when_they_cancel():
    assert linear(q(K, "kN"), q([10, 20], "kN")) == [5, 5]
    assert gauss(q(K, "kN"), q([10, 20], "kN")).solution == [5, 5]


def test_complex_mesh_with_units():
    # (3+4j) Ω · I = 10 V → I = 1.2 − 1.6j A
    Z, V = q([[3 + 4 * sp.I]], "ohm"), q([10], "V")
    current, = linear(Z, V)
    assert current.to("A").magnitude == pytest.approx(1.2 - 1.6j)
    assert format_result(gauss(Z, V)).startswith("x = (6/5 - 8j/5) A  (Gauss-Jordan)")


def test_gauss_with_units_is_exact_and_says_the_units():
    r = gauss(q([[3]], "kN/m"), q([1], "N"))
    assert r.solution[0].magnitude == sp.Rational(1, 3000)
    text = format_result(gauss(q(K, "kN/m"), q([10, 20], "kN")))
    assert text.startswith("x = (5, 5) m  (Gauss-Jordan)")
    assert "Unidades: A, kN/m; b, kN; x, m" in text
    assert "x₁ = 5 m" in text and "error máximo = 0 m" in text
    assert "b, sin unidad; x, m/kN" in format_result(gauss(q(K, "kN/m"), [10, 20]))
    assert "Unidades" not in format_result(gauss(K, [10, 20]))


def test_gauss_underdetermined_with_units():
    r = gauss(q([[1, 2], [2, 4]], "kN/m"), q([1000, 2000], "N"))
    t = r.params[0].magnitude
    assert r.solution[0].magnitude == 1 - 2 * t   # el parámetro ya va en m: no se escala
    assert "x₁ = (1 - 2·t₁) m" in format_result(r)


def test_det_inv_rank_eigen_with_units():
    A = q(K, "kN/m")
    assert det(A) == registry().Quantity(8, "kN**2/m**2")
    assert inv(A).units == registry().Unit("m/kN")
    assert inv(A).magnitude == sp.Matrix([[sp.Rational(1, 2), 0], [0, sp.Rational(1, 4)]])
    assert rank(A) == 2
    check(eigen(A).values, [2, 4], "kN/m")
    assert "2 kN/m" in format_result(eigen(A))
    large = eigen(q(sp.diag(2, 3, 4, 5, 6).tolist(), "kN/m"))
    check(large.values, [2, 3, 4, 5, 6], "kN/m")
    assert "6 kN/m" in format_result(large)


@pytest.mark.parametrize("function", [
    inv, det, eigen, rank, lambda A: linear(A, [1, 2]), lambda A: gauss(A, [1, 2])])
def test_celsius_matrix_is_an_error(function):
    with pytest.raises(ValueError, match="temperaturas en K"):
        function(q(K, "degC"))


def test_list_units_must_match():
    with pytest.raises(ValueError, match="hay kN y m"):
        linear(K, [q(1, "kN"), q(2, "m")])
    with pytest.raises(ValueError, match="ponla en todos"):
        linear(K, [q(1, "kN"), 2])
