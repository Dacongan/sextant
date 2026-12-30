import subprocess
import sys

import pytest

from sextant.evaluator import evaluate


def calc(expr, session=None):
    return evaluate(expr, {} if session is None else session)


def test_basic_arithmetic():
    assert calc("2+2") == 4


def test_complex_product():
    assert calc("(3+4j)*(2-1j)") == 10 + 5j


def test_j_as_name():
    assert calc("3+4*j") == 3 + 4j


def test_sqrt_negative_gives_complex():
    assert calc("sqrt(-4)") == 2j


def test_sqrt_positive_gives_real():
    result = calc("sqrt(4)")
    assert result == 2 and isinstance(result, float)


def test_caret_is_power():
    assert calc("2^3") == 8


def test_ans_chains_results():
    session = {}
    calc("2+3", session)
    assert calc("ans*2", session) == 10


def test_assignment_is_kept():
    session = {}
    assert calc("a = 5", session) == 5
    assert calc("a*2", session) == 10


@pytest.mark.parametrize(
    "expr", ["import os", "().__class__", "open('x')", "exec('1')", "os", "__import__('os')"]
)
def test_rejects_dangerous(expr):
    with pytest.raises(ValueError):
        calc(expr)


def test_cos_is_not_blocked():
    assert calc("cos(0)") == 1


def test_unknown_name():
    with pytest.raises(ValueError, match="Nombre desconocido"):
        calc("foo + 1")


def test_syntax_error():
    with pytest.raises(ValueError, match="Sintaxis"):
        calc("2+")


def test_division_by_zero():
    with pytest.raises(ValueError, match="División por cero"):
        calc("1/0")


def test_symbolic_solve():
    assert calc("solve(x**2-4, x)") == [-2, 2]


def test_symbolic_session_variable_switches_to_sympy():
    session = {}
    calc("r = solve(x^2-8, x)", session)
    assert str(calc("sqrt(r[1]^2)", session)) == "2*sqrt(2)"


def test_session_variable_shadows_symbol():
    session = {}
    calc("z = 3+4j", session)
    result = calc("sqrt(z)", session)
    assert isinstance(result, complex)
    assert result == pytest.approx(2 + 1j)


def test_fast_path_does_not_import_sympy():
    code = (
        "import sys\n"
        "from sextant.evaluator import evaluate\n"
        "evaluate('2+2', {})\n"
        "assert 'sympy' not in sys.modules\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_module_shortcuts():
    r, ang = calc("pol(3+4j)")
    assert r == pytest.approx(5) and ang == pytest.approx(53.130, abs=1e-3)
    assert calc("par(10, 10)") == pytest.approx(5)
    assert calc("power(230, rect(10, -30))").imag == pytest.approx(1150)
    assert calc("linear([[2, 1], [1, -1]], [3, 0])") == pytest.approx([1, 1])


def test_symbolic_has_radians_and_log10():
    assert str(calc("x*sin(radians(30))")) == "x/2"
    assert str(calc("x + log10(100)")) == "x + 2"


def test_thermo_shortcuts_with_units():
    session = {}
    calc("h1 = agua(P=10, T=300).h", session)
    calc("h2 = sat(P=10).liquid.h", session)
    assert calc("h1 - h2", session).to("kJ/kg").magnitude == pytest.approx(2289.1, abs=0.1)
    r134a = calc('estado("R134a", P=2, x=1).h', session)
    assert r134a.to("kJ/kg").magnitude == pytest.approx(244.46, abs=0.1)


def test_parse_assignments():
    from sextant.evaluator import parse_assignments

    assert parse_assignments(["P=10 bar", " T = 300C "]) == {"P": "10 bar", "T": "300C"}
    with pytest.raises(ValueError, match="propiedad=valor"):
        parse_assignments(["P 10"])
    with pytest.raises(ValueError, match="dos veces"):
        parse_assignments(["P=1", "P=2"])


def test_table_shortcut_and_indexing():
    session = {}
    calc('tabla("agua", "sobrecalentado", 200, 300, 100, P=10)', session)
    assert calc("ans.h[1]", session).to("kJ/kg").magnitude == pytest.approx(2828.3, abs=0.1)


def test_psychro_shortcuts():
    session = {}
    calc("a = aire(T=30, HR=80)", session)
    r = calc('proceso(a, aire(T=14, HR=100), "10 m^3/min")', session)
    assert r.water.to("kg/min").magnitude == pytest.approx(-0.131, abs=0.002)
    m = calc('mezcla(aire(T=14, HR=100), "50 m^3/min", aire(T=32, HR=60), "20 m^3/min")', session)
    assert m.outlet.W == pytest.approx(0.0122, abs=1e-4)
    assert calc("altitud(1500)", session).to("kPa").magnitude == pytest.approx(84.56, abs=0.05)
    assert calc("bateria(aire(T=27, HR=50), 1, 10, 0.1).Q", session).magnitude < 0


# --- Atajos de cálculo y EDOs ---

def test_inf_works_in_symbolic_path():
    assert calc("integral(exp(-x), 0, inf)").value == 1


def test_calculus_shortcuts():
    assert str(calc("primitiva(1/x)")) == "log(x)"
    assert str(calc("derivada(x**3, n=2)")) == "6*x"
    assert calc("limite(sin(x)/x, 0)") == 1
    assert calc("trapecios(x**2, 0, 1, n=4)").value == pytest.approx(0.34375)
    assert calc("simpson([1, 2, 3], h=0.5)").value == pytest.approx(2)
    assert calc("simpson38(x**3, 0, 3, n=3)").value == pytest.approx(81 / 4)


def test_ode_shortcuts():
    from sextant.modules import odes

    assert str(calc('edo("y\' = y", "y(0)=1")')) == "Eq(y(x), exp(x))"
    for name, method in [("euler", odes.explicit_euler), ("euler_imp", odes.implicit_euler),
                         ("heun", odes.heun), ("rk2", odes.midpoint), ("rk4", odes.rk4)]:
        result = calc(f"{name}(x+y, 0, 1, 0.1, 0.3)")
        expected = method(calc("x+y"), 0, 1, 0.1, 0.3)
        assert [row[2] for row in result.rows] == pytest.approx([row[2] for row in expected.rows])


def test_ode_system_shortcuts():
    from sextant.modules import odes

    for name, method in [("euler_sis", odes.explicit_euler_system),
                         ("euler_imp_sis", odes.implicit_euler_system),
                         ("rk4_sis", odes.rk4_system)]:
        result = calc(f"""{name}("y'' + 4*y = 0", 0, [1, 0], 0.1, 0.3)""")
        expected = method("y'' + 4*y = 0", 0, [1, 0], 0.1, 0.3)
        assert result.rows[-1][2] == pytest.approx(expected.rows[-1][2])
    p = calc("""plot(rk4_sis("y' = z, z' = -y", 0, [1, 0], 0.5, 2))""")
    assert [s.label for s in p.series][:2] == ["RK4 · y", "RK4 · z"]


def test_quoted_text_keeps_backslashes():
    """Rutas de Windows entre comillas: sin escapes, como en EES."""
    assert calc(r"'C:\Users\nuevo\g.pdf'") == r"C:\Users\nuevo\g.pdf"
    assert calc(r'"a\tb"') == r"a\tb"


def test_plot_shortcut(tmp_path):
    p = calc("plot(sin(x), (x, 0, 2*pi))")
    assert p.dim == 2 and p.series[0].label == "sin(x)"
    p = calc(f"plot(x*y, (x, 0, 1), (y, 0, 1), view=(20, 45), file='{tmp_path / 'g.pdf'}')")
    assert p.dim == 3 and p.view == (20, 45) and (tmp_path / "g.pdf").exists()
    p = calc("plot(rk4(x+y, 0, 1, 0.1, 1), euler(x+y, 0, 1, 0.1, 1))")
    assert [s.label for s in p.series][:1] == ["RK4"]


def test_diagram_shortcut(tmp_path):
    s = {}
    calc("e1 = agua(P=10, T=300)", s)
    calc("e2 = sat(P=1)", s)
    d = calc("diagrama(e1, e2, 'p-h')", s)
    assert d.yscale == "log" and len(d.series[-1].xs) == 3   # sat cuenta como dos
    assert calc("diagrama(e1)", s).title.startswith("Water · T-s")
    calc("a1 = aire(T=30, HR=50)", s)
    calc("a2 = aire(T=14, HR=95)", s)
    d = calc(f"diagrama(a1, a2, join=False, file='{tmp_path / 'carta.pdf'}')", s)
    assert d.title.startswith("Diagrama psicrométrico") and (tmp_path / "carta.pdf").exists()
    assert not [x for x in d.series if x.style == "main"]
    with pytest.raises(ValueError, match="Termo y de Psicro"):
        calc("diagrama(e1, a1)", s)
    with pytest.raises(ValueError, match="no tiene tipos"):
        calc("diagrama(a1, 'T-s')", s)



def test_diagram_says_when_there_are_ideal_gas_states():
    s = {}
    calc("e1 = gas_ideal('aire', T=300, P=1)", s)
    calc("e2 = estado('aire', T=400, P=5)", s)
    for call in ("diagrama(e1)", "diagrama(e1, e2, 'p-h')"):
        assert calc(call, s).title.endswith("con estados de gas ideal")
    assert "gas ideal" not in calc("diagrama(e2)", s).title


def test_diagram_shortcut_without_states():
    s = {}
    d = calc("diagrama('p-h', fluid='R134a')", s)
    assert d.title == "R134a · p-h · referencia ASHRAE" and d.texts == []
    assert calc("diagrama(fluid='agua')", s).title.startswith("Water · T-s")
    assert calc("diagrama('psicro')", s).title.endswith("101.3 kPa")
    assert calc("diagrama(altitude=1500)", s).title.endswith("84.56 kPa")
    assert calc("diagrama(P='80 kPa')", s).title.endswith("80 kPa")
    with pytest.raises(ValueError, match="fluid='agua'"):
        calc("diagrama()", s)
    with pytest.raises(ValueError, match="no tiene tipos"):
        calc("diagrama('psicro', fluid='agua')", s)
    calc("e1 = estado('agua', P=10, T=300)", s)
    with pytest.raises(ValueError, match="no de Termo"):
        calc("diagrama(e1, altitude=1500)", s)

def test_reserved_names():
    from sextant.evaluator import reserved_names

    names = reserved_names()
    assert {"sqrt", "pi", "agua", "unidad", "x", "solve", "ans"} <= names
    assert "V_1" not in names


# --- Matrices al estilo MATLAB ---

@pytest.mark.parametrize("text, python", [
    ("[2 1 -1; -3 -1 2]", "matrix([[2, 1, -1], [-3, -1, 2]])"),
    ("[1 -2]", "matrix([[1, -2]])"),          # dos elementos, como en MATLAB
    ("[1;2;3]", "matrix([[1], [2], [3]])"),
    ("[1, 2 3]", "matrix([[1, 2, 3]])"),
    ("[a+ b c]", "matrix([[a+ b, c]])"),
    ("[sin(x) 2*x; x**2 -x]", "matrix([[sin(x), 2*x], [x**2, -x]])"),
    ("[sat(P=10).T 2]", "matrix([[sat(P=10).T, 2]])"),
    ("[1 2;]", "matrix([[1, 2]])"),
    ("[1 - 2]", "[1 - 2]"),                   # una resta: no es una matriz
    ("[1, 2]", "[1, 2]"),                     # solo comas: lista de Python
    ("[[2,1],[1,3]]", "[[2,1],[1,3]]"),
    ("A[0, 1]", "A[0, 1]"),                   # pegado a un nombre: índice
    ("[i for i in range(3)]", "[i for i in range(3)]"),
    ("f('[a b]')", "f('[a b]')"),             # dentro de un texto no se toca
])
def test_matrices_translation(text, python):
    from sextant.evaluator import matrices

    assert matrices(text) == python


def test_matrix_values():
    import sympy as sp

    assert calc("[2 1 -1; -3 -1 2; -2 1 2]") == sp.Matrix([[2, 1, -1], [-3, -1, 2], [-2, 1, 2]])
    assert calc("[1 2 3]*[1;2;3]") == sp.Matrix([[14]])
    assert calc("[2 1; 1 3]**-1") == sp.Matrix([[sp.Rational(3, 5), sp.Rational(-1, 5)],
                                                [sp.Rational(-1, 5), sp.Rational(2, 5)]])
    s = {}
    calc("A = [1 2; 3 4]", s)
    assert calc("A[0, 1]", s) == 2
    assert calc("A.T", s) == calc("transpose(A)", s) == sp.Matrix([[1, 3], [2, 4]])
    assert calc("y0 = [1, 0]") == [1, 0]


def test_matrix_errors():
    with pytest.raises(ValueError, match="Fila 2: 1 elemento, se esperaban 2"):
        calc("[1 2; 3]")
    with pytest.raises(ValueError, match="la unidad va detrás"):
        calc("[unidad(2, 'm') 1]")


def test_systems_shortcuts():
    g = calc("gauss([2 1 -1; -3 -1 2; -2 1 2], [8; -11; -3])")
    assert g.kind == "determinado" and [int(v) for v in g.solution] == [2, 3, -1]
    assert calc("det([1 2; 3 4])") == -2
    assert calc("rango([1 2; 2 4])") == 1 and calc("rank([1 2; 2 4])") == 1
    assert str(calc("inv([2 1; 1 3])")) == "Matrix([[3/5, -1/5], [-1/5, 2/5]])"
    assert sorted(calc("autovalores([2 0; 0 3])").values) == [2, 3]


def test_stats_shortcuts():
    assert calc("normal(1.96)").left == pytest.approx(0.975, abs=1e-4)
    assert calc("zq(0.975)") == pytest.approx(1.96, abs=1e-3)
    assert calc("tq(0.975, 10)") == pytest.approx(2.2281, abs=1e-4)
    assert calc("t_student(2, 5)").left == pytest.approx(0.94903, abs=1e-5)
    assert calc("chi2q(0.95, 1)") == pytest.approx(3.8415, abs=1e-4)
    assert calc("f_snedecor(2, 3, 4)").left == pytest.approx(0.74361, abs=1e-5)
    assert calc("describir([1, 2, 3, 4])").mean == 2.5
    assert calc("ic_media([1 2 3 4 5])").stat == "interval"
    c = calc("contraste_media([1, 2, 3, 4], mu0=2, alt='>')")
    assert c.reject is False and c.p == pytest.approx(0.24751, abs=1e-5)
    assert calc("contraste_varianzas([1, 2, 3, 4], [2, 4, 6, 9])").stat == "test"


def test_fit_shortcuts(tmp_path):
    f = calc("ajuste_lineal([1 2.1; 2 3.9; 3 6.2; 4 7.8])")
    assert f.params[0][1] == pytest.approx(1.94) and f.r2 > 0.99
    session = {}
    calc("f = ajuste_exp([1, 2, 3], [2.7, 7.4, 20.1])", session)
    assert calc("grafica_ajuste(f)", session).dim == 2
    f = calc("ajuste('a*exp(b*x)', [1, 2, 3], [2.7, 7.4, 20.1], p0=[1, 1])")
    assert f.params[1][1] == pytest.approx(1.0, abs=0.01)
    (tmp_path / "d.csv").write_text("t (s);T [°C]\n0;20,1\n1;25,9\n2;32,2\n3;37,8\n", encoding="utf-8")
    d = calc(f"columnas('{tmp_path / 'd.csv'}')")
    assert d.T.magnitude.tolist() == [20.1, 25.9, 32.2, 37.8] and str(d.T.units) == "degree_Celsius"


def test_naval_shortcuts():
    # Gabarra de 100 × 20 m y calado 8 m, pegada como matriz MATLAB (11 cuadernas × 5 flotaciones).
    offsets = "[" + "; ".join(["10 10 10 10 10"] * 11) + "]"
    session = {}
    calc(f"Y = {offsets}", session)
    r = calc("hidrostaticas(Y, 10, 2)", session)
    assert r.volume.to("m^3").magnitude == pytest.approx(16000)
    assert r.kb.to("m").magnitude == pytest.approx(4)
    f = calc("flotacion([0 3 4 3 0], 10)")
    assert f.area.to("m^2").magnitude == pytest.approx(2 * 10 / 3 * (4 * 3 + 2 * 4 + 4 * 3))
    assert calc("flotacion([0, 3, 4, 3], 10, rule='3/8')").rule_name == "Simpson 3/8"
    v = calc("carena_cuadernas([0, 50, 80, 50, 0], 25)")
    assert v.volume.to("m^3").magnitude == pytest.approx(25 / 3 * (4 * 50 + 2 * 80 + 4 * 50))
    w = calc("carena_flotaciones([800, 900, 1000], 2)")
    assert w.draft.to("m").magnitude == pytest.approx(4)


# --- Conjugado, parte real e imaginaria ---

def test_conj_re_im_of_complex():
    assert calc("conj(3+4j)") == 3 - 4j
    assert calc("re(3+4j)") == 3
    assert calc("im(3+4j)") == 4
    assert calc("re(2)") == 2


def test_conj_re_im_keep_units():
    from sextant.modules.units import Q_

    session = {"U": Q_(230, "V"), "I": Q_(3 - 4j, "A")}
    s = calc("U*conj(I)", session)
    assert s.magnitude == pytest.approx(690 + 920j)
    assert calc("re(U*conj(I))", session).to("W").magnitude == pytest.approx(690)
    assert calc("im(U*conj(I))", session).to("VAr").magnitude == pytest.approx(920)


def test_conj_re_im_symbolic():
    import sympy as sp

    x, y = sp.symbols("x y")
    assert calc("re(x + j*y)") == sp.re(x) - sp.im(y)
    assert calc("conj(x + j*y)") == sp.conjugate(x) - sp.I * sp.conjugate(y)
