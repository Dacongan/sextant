"""La hoja en LaTeX: fórmulas, unidades, archivos y que todo compile (si hay pdflatex)."""

import asyncio
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from conftest import wait_dialog, wait_until
from test_i18n import english
from textual.widgets import Input, Static
from typer.testing import CliRunner


from sextant.cli import app
from sextant.format import unit_label
from sextant.latex import (
    SUMMARY_ONLY, formula, latex_text, name_latex, prepare_export, unit_latex, value_latex, write_export,
)
from sextant.modules.units import SYNONYMS, parse_unit, registry
from sextant.sheet import evaluate_sheet, read_sheet, replace_units, write_sheet
from sextant.tui.app import SextantApp
from sextant.tui.dialogs import Dialog
from sextant.tui.sheet_tab import SheetTab

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").rglob("*.sx"))
needs_latex = pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")

# Un documento de clase, en español: babel cambia las comillas y el punto de las fórmulas.
SPANISH_DOCUMENT = r"""\documentclass{article}
\usepackage[T1]{fontenc}
\usepackage[spanish]{babel}
\usepackage{amsmath, booktabs, graphicx, siunitx}
\begin{document}
Texto antes.
%s
Texto después.
\end{document}
"""


def tex_of(text: str, **options) -> str:
    """El cuerpo del fragmento de una hoja, sin las instrucciones del principio."""
    tex = prepare_export(text, "hoja.tex", **options).tex
    return tex.split("\\allowdisplaybreaks\n")[1].removesuffix("\\endgroup\n")


def compile_tex(path: Path) -> str:
    """'' si compila; si no, el error de LaTeX."""
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", path.name],
                            cwd=path.parent, capture_output=True, timeout=120)
    log = result.stdout.decode("utf-8", "replace")
    if result.returncode == 0 and "Missing character" not in log:
        return ""
    return f"{path.name}: " + log[max(log.find("\n!"), 0):][:600]


# --- Fórmulas ---

@pytest.mark.parametrize("code, tex", [
    ("V^2/R", r"\frac{V^{\num{2}}}{R}"),
    ("b + a", "b + a"),                                    # sin reordenar
    ("2*x + 3*x", r"\num{2} \cdot x + \num{3} \cdot x"),   # sin simplificar
    ("(a + b)*c", r"\left(a + b\right) \cdot c"),
    ("(a - b) - (c - d)", r"\left(a - b\right) - \left(c - d\right)"),
    ("a - b + c", "a - b + c"),
    ("a*(-b)", r"a \cdot \left(-b\right)"),
    ("-a^2", r"-a^{\num{2}}"),
    ("(-a)^2", r"\left(-a\right)^{\num{2}}"),
    ("(a/b)^2", r"\left(\frac{a}{b}\right)^{\num{2}}"),
    ("a/b*c", r"\frac{a}{b} \cdot c"),
    ("x^(n - 1)", "x^{n - \\num{1}}"),
    ("sqrt(a + 1)", r"\sqrt{a + \num{1}}"),
    ("sin(x)^2", r"\left(\sin\left(x\right)\right)^{\num{2}}"),
    ("log(x)", r"\ln\left(x\right)"),                      # es el natural
    ("abs(Z)", r"\left|Z\right|"),
    ("3 + 4j", r"\num{3} + \num{4}j"),
    ("1.50e-3*a", r"\num{1.50e-3} \cdot a"),               # como se escribió
    (".5", r"\num{0.5}"),
    ("10 [bar] + P_1", r"\qty{10}{bar} + P_{1}"),
    ("0.1 [kJ/kg·K]", r"\qty{0.1}{kJ/(kg.K)}"),
    ("50 [%]", r"\qty{50}{\percent}"),
    ("atan(Q/P) [deg]", r"\arctan\left(\frac{Q}{P}\right)\,[\unit{\degree}]"),
    ("a1.HR [%]", r"a_{1}\text{.}\mathit{HR}\,[\unit{\percent}]"),
    ("[1 2; 3 4]", r"\left(\begin{array}{cc}\num{1} & \num{2} \\ \num{3} & \num{4}\end{array}\right)"),
    ("estado('Water', P=P1, x=0.5)",
     r"\operatorname{estado}\left(\text{Water};\ P = P_{1};\ x = \num{0.5}\right)"),
    ("aire(T=24, HR=50).h", r"\operatorname{aire}\left(T = \num{24};\ \mathit{HR} = \num{50}\right)"
                            r"\text{.}h"),
    ("A[0, 1]", r"A\left[\num{0};\ \num{1}\right]"),
    ("[i^2 for i in a]", r"\texttt{[i\textasciicircum{}2 for i in a]}"),   # sin forma en LaTeX
])
def test_formula(code, tex):
    assert formula(replace_units(code, whole=False)) == tex


def test_unit_of_the_whole_line_is_left_to_the_result():
    code = replace_units("m*(h1 - h2) [kW]")
    assert formula(code, result_unit=True) == r"m \cdot \left(h_{1} - h_{2}\right)"
    assert formula(replace_units("2*10 [m]"), result_unit=True).endswith(r"\,[\unit{m}]")


@pytest.mark.parametrize("name, tex", [
    ("W_neto", r"W_{\mathrm{neto}}"), ("Q_dot_in", r"\dot{Q}_{\mathrm{in}}"), ("eta", r"\eta"),
    ("T_1", "T_{1}"), ("P1", "P_{1}"), ("e2s", r"e_{\mathrm{2s}}"), ("Delta_T_1", r"\Delta T_{1}"),
    ("x_bar", r"\bar{x}"), ("fp", r"\mathit{fp}"), ("T_in_1", r"T_{\mathrm{in},1}"),
    ("omega_n", r"\omega_{\mathrm{n}}"), ("año", r"\text{año}"),
])
def test_name(name, tex):
    assert name_latex(name) == tex


def test_different_variables_never_look_the_same():
    tex = tex_of("P1 = 1\nP_1 = 2\nP1 + P_1")
    assert r"P_{1} + \text{P\_1} = \num{3}" in tex


# --- Líneas de la hoja ---

def test_formula_and_result():
    tex = tex_of("V = 230 [V]\nR = 50 [Ω]\nP = V^2/R [kW]")
    assert tex == ("\\begin{align*}\nV &= \\qty{230}{V} \\\\\nR &= \\qty{50}{\\ohm} \\\\\n"
                   "P &= \\frac{V^{\\num{2}}}{R} = \\qty{1.058}{kW}\n\\end{align*}\n")


def test_unit_in_the_name():
    assert r"P &= \qty{1}{bar} = \qty{100}{kPa}" in tex_of("P [kPa] = 1 [bar]")
    assert r"\phi &= \qty{30}{\degree}" in tex_of("phi [deg] = 30")
    assert r"T &= \qty{-10}{\degreeCelsius}" in tex_of("T = -10 [C]")


def test_plus_minus_is_always_written_out():
    tex = tex_of("V = 230 ± 2 [V]\nR = 50 ± 1 [Ω]\nP = V^2/R [W]\nx = 1234567 ± 12345")
    assert r"V &= (\num{230} \pm \num{2})\,\unit{V}" in tex
    assert r"= (\num{1060} \pm \num{30})\,\unit{W}" in tex
    assert "+-" not in tex and "230(2)" not in tex
    tex = tex_of("x = 1234567 ± 12345\n2*x")
    assert r"= (\num{2.47} \pm \num{0.02}) \times 10^{6}" in tex


def test_sheet_that_needs_ctrl_r_is_solved():
    export = prepare_export("x + y = 3 [m]\nx - y = 1 [m]\n2*x", "a.tex")
    assert export.solved
    assert r"$x$ & $\qty{2}{m}$" in export.tex and r"\cdot x = \qty{4}{m}" in export.tex
    assert not prepare_export("a = 1\nb = a", "a.tex").solved
    assert prepare_export("a = 1\nb = a", "a.tex", solve=True).solved   # Ctrl+R en la Hoja


def test_solution_table_has_the_uncertainties():
    tex = tex_of("P = V^2/R [W]\nV = 230 ± 2 [V]\nR = 50 ± 1 [Ω]", solve=True)
    assert r"$P$ & $(\num{1060} \pm \num{30})\,\unit{W}$" in tex


def test_solved_unknown_guess_and_limits():
    tex = tex_of("W = 10 [kJ]\nP = 200 [kPa]\nP*V [m^3] = W")
    assert r"\Rightarrow V = \qty{0.05}{m^{3}}" in tex
    tex = tex_of("x ~ 2\n0 <= x <= 5\nx^2 = 4")
    assert r"x &\approx \num{2}\quad\text{(valor inicial)}" in tex
    assert r"\num{0} \leq x \leq \num{5}" in tex


def test_warnings_and_other_solutions_are_visible():
    assert r"\noindent Nota: despejada z" in tex_of("z^2 = 4")
    tex = tex_of("e = gas_ideal('Water', P=10 [bar], T=100 [C])")
    assert r"\noindent Aviso: " in tex


def test_summary_leaves_a_comment():
    tex = tex_of("e = estado('Water', P=0.1 [bar], x=0)\ngauss([2 1; 1 3], [1; 2])")
    assert tex.count(SUMMARY_ONLY) == 2
    assert f"% e = estado('Water', P=0.1 [bar], x=0): {SUMMARY_ONLY}" in tex
    assert SUMMARY_ONLY in tex_of("e = estado('Water', P=0.1 [bar], x=0)", solve=True)
    assert SUMMARY_ONLY not in tex_of("a = 2 [m]\n3*a")


def test_long_list_is_cut_and_says_so():
    tex = tex_of("[" + ", ".join(map(str, range(40))) + "]*1")
    assert r"\dots" in tex and "La lista tiene 40 elementos" in tex


def test_symbolic_and_complex_results():
    tex = tex_of("sqrt(8)*x/2\nZ = 3+4j\nZ*(1 [Ω])\nsolve(x^2 - 2, x)")
    assert r"= \sqrt{2} x" in tex
    assert r"\num{3} + \num{4}j = \num{5.0000} \angle{\ang{53.13}}" in tex
    assert r"\right)\,\unit{\ohm}" in tex and r"\num{1.4142}" in tex


def test_numbers_of_the_summaries_use_num():
    values = evaluate_sheet("hidrostaticas([0 1 2; 2 3 4; 0 1 2], hx=10 [m], hz=1 [m])")[0]
    tex, note = value_latex(values[0].value)
    assert note and not re.search(r"(?<![{\d])\d+\.\d", tex)


def test_comments():
    tex = tex_of('"Datos: 50 % & más_cosas #1 {a}"\na = 1 "corto"\nb = 2 "' + "muy largo " * 9 + '"')
    assert r"\noindent Datos: 50 \% \& más\_cosas \#1 \{a\}" in tex
    assert r"a &= \num{1}\qquad\text{corto}" in tex
    assert r"\noindent muy largo" in tex


def test_text():
    assert latex_text('di "a"') == r"di {\char34}a{\char34}"
    assert latex_text("ρ = 2·x², T₁ → 5 °C") == \
        r"$\rho$ = 2$\cdot$x$^{2}$, T$_{1}$ $\to$ 5 $^{\circ}$C"
    assert latex_text("Q̇ y ṁ, x̄, ñ, á") == r"$\dot{Q}$ y $\dot{m}$, $\bar{x}$, ñ, á"
    assert latex_text("a--b") == "a-{}-b"
    assert "[U+6F22 U+5B57]" in latex_text("漢字")          # pdflatex no lo tiene: que no falle
    assert latex_text("P = 0.1 bar", numbers=True) == r"P = \num{0.1} bar"
    assert latex_text("Simpson 1/3, v1.2.3", numbers=True) == "Simpson 1/3, v1.2.3"


# --- Errores ---

def test_errors_are_not_exported():
    with pytest.raises(ValueError, match="(?s)no se ha exportado.*línea 2: .*línea 3: "):
        prepare_export("a = 1\nb = a + nada\n3*(", "a.tex")
    with pytest.raises(ValueError, match="no se ha exportado"):
        prepare_export("x + y = 3\nx + y = 4", "a.tex")
    with pytest.raises(ValueError, match="vacía"):
        prepare_export("\n\n", "a.tex")


# --- Archivos ---

PLOTS = "a = 1\nplot(sin(x), (x, 0, 1))\nplot(cos(x), (x, 0, 1))"


def test_nothing_is_written_if_one_plot_exists(tmp_path):
    (tmp_path / "hoja-2.pdf").write_text("mío")
    export = prepare_export(PLOTS, tmp_path / "hoja")
    assert export.path.name == "hoja.tex" and export.existing == [tmp_path / "hoja-2.pdf"]
    with pytest.raises(FileExistsError, match="hoja-2.pdf"):
        write_export(export)
    assert [p.name for p in tmp_path.iterdir()] == ["hoja-2.pdf"]
    write_export(export, overwrite=True)
    assert sorted(p.name for p in tmp_path.iterdir()) == ["hoja-1.pdf", "hoja-2.pdf", "hoja.tex"]
    assert (tmp_path / "hoja-2.pdf").read_bytes().startswith(b"%PDF")


def test_a_file_created_after_preparing_is_not_overwritten(tmp_path):
    export = prepare_export(PLOTS, tmp_path / "hoja.tex")
    assert export.existing == []
    (tmp_path / "hoja.tex").write_text("mío")
    with pytest.raises(FileExistsError):
        write_export(export)
    assert (tmp_path / "hoja.tex").read_text() == "mío" and len(list(tmp_path.iterdir())) == 1


def test_fragment_explains_what_it_needs():
    tex = prepare_export(PLOTS, "cap 2.tex", source="ciclo.sx").tex
    head = tex.split("\\par")[0]
    assert all(line.startswith("%") for line in head.splitlines() if line)
    for text in ("ciclo.sx", r"\input{cap 2}", "siunitx", r"\graphicspath{{hojas/}}", r"\input{hojas/cap 2}"):
        assert text in head


def test_document_uses_the_decimal_marker_of_the_language(tmp_path):
    tex = prepare_export("a = 1.5", "a.tex", document=True).tex
    assert "output-decimal-marker={,}" in tex and "{babel}" in tex and "spanish" in tex
    path = write_sheet(tmp_path / "a.sx", "a = 1.5\nmax(a, 2)")
    assert "Exported to" in english("latex", str(path), "--document")
    tex = (tmp_path / "a.tex").read_text(encoding="utf-8")
    assert "output-decimal-marker={.}" in tex and "[english]{babel}" in tex
    assert r"\left(a,\ \num{2}\right)" in tex


def test_command(tmp_path):
    path = write_sheet(tmp_path / "p.sx", "x + y = 3\nx - y = 1\nplot(sin(z), (z, 0, 1))")
    result = CliRunner().invoke(app, ["latex", str(path)])
    assert result.exit_code == 0 and "resuelta antes con Ctrl+R" in result.output
    assert (tmp_path / "p.tex").exists() and (tmp_path / "p-1.pdf").exists()
    result = CliRunner().invoke(app, ["latex", str(path)])
    assert result.exit_code == 1 and "--force" in result.output
    assert CliRunner().invoke(app, ["latex", str(path), "--force"]).exit_code == 0
    assert CliRunner().invoke(app, ["latex", str(path), "-o", str(tmp_path / "otro")]).exit_code == 0
    assert (tmp_path / "otro.tex").exists() and (tmp_path / "otro-1.pdf").exists()
    assert CliRunner().invoke(app, ["latex", str(tmp_path / "no.sx")]).exit_code == 1


# --- La Hoja ---

def test_ctrl_l(tmp_path):
    path = write_sheet(tmp_path / "p.sx", "a = 2 [m]\nplot(sin(x), (x, 0, 1))")
    (tmp_path / "p-1.pdf").write_text("mío")

    async def test():
        sextant = SextantApp(path=str(path))
        async with sextant.run_test(size=(120, 40)) as pilot:
            box = sextant.query_one("#sheet-file", Input)
            await pilot.press("ctrl+l")
            await wait_dialog(pilot)
            await pilot.press("escape")
            await wait_until(pilot, lambda: not isinstance(sextant.screen, Dialog))
            assert not box.has_class("visible")

            await pilot.press("ctrl+l")
            await wait_dialog(pilot)
            await pilot.click("#document")
            await wait_until(pilot, lambda: box.has_class("visible"))
            assert box.value == str(tmp_path / "p.tex")
            await pilot.press("enter")
            await wait_dialog(pilot)
            assert "p-1.pdf" in sextant.screen.text and not (tmp_path / "p.tex").exists()
            await pilot.click("#overwrite")
            await wait_until(pilot, lambda: (tmp_path / "p.tex").exists(), seen=lambda: (
                sextant.screen, str(sextant.query_one("#sheet-status", Static).render())))
            await sextant.workers.wait_for_complete()
            assert sextant.query_one(SheetTab).path == path   # la hoja sigue siendo la misma
    asyncio.run(test())
    assert "documentclass" in (tmp_path / "p.tex").read_text(encoding="utf-8")
    assert (tmp_path / "p-1.pdf").read_bytes().startswith(b"%PDF")


# --- Compilar ---

@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    """Cada ejemplo exportado como documento y como fragmento: [(documento, fragmento)]."""
    folder = tmp_path_factory.mktemp("ejemplos")
    paths = []
    for sheet in EXAMPLES:
        text, name = read_sheet(sheet)[0], f"{sheet.parent.name}_{sheet.stem}"
        document = prepare_export(text, folder / f"{name}.tex", document=True)
        fragment = prepare_export(text, folder / "partes" / f"{name}.tex")
        write_export(document)
        write_export(fragment)
        paths.append((document.path, fragment.path))
    return folder, paths


@needs_latex
def test_examples_compile_as_documents(exported):
    with ThreadPoolExecutor(4) as pool:
        errors = list(pool.map(compile_tex, [document for document, _ in exported[1]]))
    assert [error for error in errors if error] == []


@needs_latex
def test_examples_compile_inside_a_spanish_document(exported):
    folder, paths = exported
    inputs = "\n".join(f"\\input{{partes/{fragment.stem}}}" for _, fragment in paths)
    main = folder / "principal.tex"
    # tikz, porque viga_armada.sx dibuja una sección: lo pide el principio de su fragmento.
    main.write_text(SPANISH_DOCUMENT.replace("\\begin{document}", "\\usepackage{tikz}\n\\graphicspath{{partes/}}\n\\begin{document}")
                    % inputs, encoding="utf-8")
    assert compile_tex(main) == ""


@needs_latex
@pytest.mark.parametrize("stem", ["mi hoja", "climatización", "ciclo_de_vapor", "50 % #1 ~a & {b}",
                                  "v1.2 año_nuevo"])
def test_difficult_file_names(tmp_path, stem):
    text = ("// Con \"comillas\" de \"a y \"n, 'simples' y «dobles»: 100 %, a_b, C:\\ruta, <<ya>>, 漢字\n"
            + PLOTS)
    export = prepare_export(text, tmp_path / f"{stem}.tex")
    write_export(export)
    # \input tampoco admite % ni #: lo que se prueba ahí es que las gráficas sí se encuentran.
    name = stem if not re.search("[%#~{}&]", stem) else "copia"
    if name == "copia":
        export.path.rename(tmp_path / "copia.tex")
    main = tmp_path / "principal.tex"
    main.write_text(SPANISH_DOCUMENT % f"\\input{{{name}}}", encoding="utf-8")
    assert compile_tex(main) == ""


@needs_latex
def test_every_unit_compiles(tmp_path):
    ureg = registry()
    labels = {unit_label(ureg.Unit(name)) for name in ureg._units if name}
    labels |= {unit_label(parse_unit(name)) for name in SYNONYMS}
    labels |= {unit_label(ureg.Unit(f"{prefix}{unit}")) for prefix in ureg._prefixes if prefix
               for unit in ("meter", "ohm", "gram")}
    labels |= {unit_label(parse_unit(text)) for text in (
        "kJ/kg·K", "W/m^2·K", "MPa·√m", "kPa·m^0.5", "1/s", "m^-1.5", "ΔC/m", "1/degC", "Å^2/µF",
        "g_0·s", "inch_H2O^2/percent", "µ_0·A/m", "m^12", "kg·m^2/s^3/A")}
    assert len(labels) > 450
    lines = "\n\n".join(f"$\\qty{{1.5}}{{{unit_latex(label)}}}$ $\\unit{{{unit_latex(label)}}}$"
                        for label in sorted(labels))
    main = tmp_path / "unidades.tex"
    main.write_text(SPANISH_DOCUMENT % lines, encoding="utf-8")
    assert compile_tex(main) == ""


@pytest.mark.parametrize("label, tex", [
    ("kJ/kg·K", "kJ/(kg.K)"), ("m³/h", "m^{3}/h"), ("μF", r"\micro F"), ("kΩ", r"k\ohm "),
    ("mH2O_4C", r"mH2O\_4C"), ("kPa⋅m⁰⋅⁵", r"kPa.m^{\num{0.5}}"), ("1/s", "1/s"),
    ("MPa·m½", r"MPa.m^{\num{0.5}}"),
])
def test_unit(label, tex):
    assert unit_latex(label) == tex


@needs_latex
def test_all_kinds_of_results_compile(tmp_path):
    text = "\n".join([
        "a = 3 [m]", "Z = 3+4j", "Z*(2 [Ω])", "[1 2; 3 4]/3", "[1 2; 3 4]*(2 [kN])", "sqrt(8)*x/2",
        "solve(x^2 - 2, x)", "roots(8, 3)", "diff(sin(x)*exp(x), x)", "1/0.0000003", "10^40", "inf",
        "edo(\"y'' + 4*y = 0\", \"y(0)=1, y'(0)=0\")", "sat('R134a', T=-10)", "normal(1.2)",
        "material('7075-T6')", "integral(x^2, 0, 1)", "gauss([2 1; 1 3], [1; 2])", "a > 2 [m]",
        "aire(T=24, HR=50)", "aire(T=24, HR=50).HR [%]", "[i^2 for i in [1, 2]]", "z^2 = 4",
         "elemento('Fe')", "binomial(15, 20, 0.35)", "poisson(3, 2.5)", "exponencial(1.5, 0.2)",
         "anova([5.1, 4.9, 5.3], [5.6, 5.8, 5.5], [5.0, 5.2, 4.8])",
         "laplace(t*exp(-0.5*t) + 1)", "laplace_inversa('exp(-s)/(s^2 + 4)^2 + 1/(s + a)')",
         "e = gas_ideal('Water', P=10 [bar], T=100 [C])", "agua(P=10, T=300).phase",
        "c = trifasica(400 [V], [10, 8+6j, 5-5j], neutro=0.5 [ohm], linea=0.1+0.2j [ohm])", "c.UNN",
        "compensar(trifasica(400 [V], 24+18j [ohm], carga='triangulo'), 0.95, 50 [Hz])",
        "plot(x*y, (x, -1, 1), (y, -1, 1))"])
    export = prepare_export(text, tmp_path / "a.tex", document=True)
    write_export(export)
    assert compile_tex(export.path) == ""


