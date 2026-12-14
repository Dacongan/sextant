import sympy as sp

from sextant.format import format_result


def test_complex_binomial_and_polar():
    assert format_result(10 + 5j) == "10 + 5j  =  11.180 ∠ 26.57°"


def test_complex_negative_imaginary():
    assert format_result(3 - 4j) == "3 - 4j  =  5.0000 ∠ -53.13°"


def test_complex_without_imaginary_is_real():
    assert format_result(2 + 0j) == "2"


def test_rounding_noise_is_hidden():
    assert format_result(-1 + 1.2246e-16j) == "-1"


def test_float_five_significant_figures():
    assert format_result(2.8284271247) == "2.8284"
    assert format_result(3051.63) == "3051.6"
    assert format_result(4.0) == "4"


def test_sympy_exact_and_approx():
    assert format_result(sp.sqrt(8)) == "2⋅√2\n≈ 2.8284"


def test_sympy_integer_has_no_approx():
    assert format_result(sp.Integer(4)) == "4"


def test_sympy_list():
    roots = [-sp.sqrt(2), sp.sqrt(2)]
    assert format_result(roots) == "[-√2, √2]\n≈ [-1.4142, 1.4142]"


def test_plain_list_and_tuple():
    assert format_result([1.0, 2.5]) == "[1, 2.5]"
    assert format_result((5.0, 53.130102)) == "(5, 53.13)"


def test_sympy_floats_five_figures():
    assert format_result(sp.Float("0.739085133215161")) == "0.73909"
    x = sp.Symbol("x")
    assert format_result([sp.Float("0.739085133215161"), 2 * x]) == "[0.73909, 2⋅x]"
