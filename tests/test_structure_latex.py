"""El dibujo de una estructura en LaTeX: nada se pisa, y el TikZ suelto y las macros dan lo mismo. Todas son inventadas."""
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from typer.testing import CliRunner

from sextant.cli import app
from sextant.structure_file import read_structure, write_structure
from sextant.structure_latex import STYLE_FILE, STYLE_PATH, other_style, picture_latex, structure_latex, write_latex
from sextant.structure_layout import formula, layout, measure, overlap, strip
from sextant.structures import Mark, Span, Structure, check, describe, dimensions

needs_latex = pytest.mark.skipif(not shutil.which("pdflatex") or not shutil.which("pdftoppm"), reason="hacen falta LaTeX y poppler")
EXAMPLES = Path(__file__).parent.parent / "examples"


def bar(a, b) -> Span:
    return Span("bar", a, b)


def load(text, a, b, **options) -> Span:
    return Span("distributed load", a, b, text, **options)


def letters(**points) -> list[Mark]:
    return [Mark("node", point, text=name) for name, point in points.items()]


STRUCTURES = {
    # Constante y trapecial, empotramiento de lado, rótula, fuerza inclinada y axial, dos fuerzas y un momento en la punta.
    "viga": Structure([
        bar((0, 0), (8, 0)), *letters(A=(0, 0), B=(2.5, 0), C=(5, 0), D=(8, 0)), Mark("fixed support", (0, 0), -90),
        Mark("roller support", (5, 0)), Mark("hinge", (2.5, 0)), load("q_1 = 4 [kN/m]", (0, 0), (2.5, 0)),
        load("q_2 = 9.5 [kN/m]", (5, 0), (8, 0), q2=0.3), Mark("force", (3.5, 0), -60, "F_1 = 12 [kN]"), Mark("force", (8, 0), 0, "N"),
        Mark("force", (8, 0), 90, "R"), Mark("moment", (5, 0), text="M_0 = 7 [kN·m]")], "1 cm = 1.5 m"),
    # Barras inclinadas, las tres clases de carga sobre ellas, esquinas, un peso y dos momentos.
    "pórtico": Structure([
        bar((0, 0), (0, 4)), bar((0, 4), (3, 5.5)), bar((3, 5.5), (6, 4)), bar((6, 4), (6, 0)), bar((6, 4), (8, 4)),
        Mark("pinned support", (0, 0)), Mark("roller support", (6, 0)), Mark("hinge", (3, 5.5)),
        *letters(A=(0, 0), B=(0, 4), C=(3, 5.5), D=(6, 4), E=(6, 0), F=(8, 4)), load("w", (0, 0), (0, 4), q1=0),
        load("q", (0, 4), (3, 5.5), direction="vertical"), load("p", (3, 5.5), (6, 4)), Mark("force", (8, 4), -90, "P = 8 [kN]"),
        Mark("moment", (8, 4), text="M", clockwise=True), Mark("weight", (7, 4), text="W"), Mark("moment", (6, 2), text="T")]),
    "arco": Structure([
        Span("circular arch", (0, 0), (6, 0), rise=2), Span("tie", (0, 0), (6, 0)), Mark("pinned support", (0, 0)),
        Mark("roller support", (6, 0)), *letters(A=(0, 0), B=(6, 0), C=(3, 2)), Mark("hinge", (3, 2)),
        Mark("force", (3, 2), -90, "P"), load("q", (0, 0), (3, 2), direction="projected"), Mark("weight", (3, 2), text="G")],
        "1 cm = 2 m", notation="xy"),
    "parábola": Structure([
        Span("parabolic arch", (0, 0), (8, 0), rise=2.5), Mark("fixed support", (0, 0)), Mark("pinned support", (8, 0)),
        *letters(A=(0, 0), B=(8, 0), C=(4, 2.5)), load("g = 3 [kN/m] \"propio\"", (0, 0), (8, 0), direction="projected", q1=0.4),
        Mark("force", (4, 2.5), 180, "H"), Span("dimension", (0, 0), (4, 2.5), "f", direction="y", flipped=True)]),
    # Todo en la misma esquina, y las cargas por dentro.
    "esquina": Structure([
        bar((0, 0), (0, 3)), bar((0, 3), (4, 3)), load("a", (0, 3), (0, 0)), load("b", (0, 3), (4, 3), flipped=True),
        Mark("fixed support", (0, 0)), Mark("force", (0, 3), -90, "P_1"), Mark("force", (0, 3), 0, "P_2"),
        Mark("force", (0, 3), -90, "P_3"), Mark("moment", (0, 3), text="M"), *letters(A=(0, 0), B=(0, 3), C=(4, 3))]),
    "celosía": Structure([
        bar((0, 0), (3, 0)), bar((3, 0), (6, 0)), bar((0, 0), (1.5, 2)), bar((1.5, 2), (3, 0)), bar((3, 0), (4.5, 2)),
        bar((4.5, 2), (6, 0)), bar((1.5, 2), (4.5, 2)), *(Mark("hinge", p) for p in ((0, 0), (3, 0), (6, 0), (1.5, 2), (4.5, 2))),
        *letters(A=(0, 0), B=(3, 0), C=(6, 0), D=(1.5, 2), E=(4.5, 2)), Mark("pinned support", (0, 0)), Mark("roller support", (6, 0)),
        Mark("force", (3, 0), -90, "F"), Mark("force", (4.5, 2), 45, "2F")], legend=False),
    "ángulos": Structure([
        bar((0, 0), (5, 3)), *letters(A=(0, 0), B=(5, 3)), Mark("pinned support", (0, 0), 20), Mark("roller support", (5, 3), 45),
        load("8 [kN/m]", (0, 0), (5, 3), direction="vertical"), Mark("angle", (0, 0), 0, "α", sweep=30.96), Span("guide", (0, 0), (2.5, 0)),
        Span("dimension", (0, 0), (5, 3), "L", offset=0.5), Mark("force", (2.5, 1.5), 120, "S", push=True)], legend=False),
}
STRUCTURES = {name: s._replace(elements=[*s.elements, *dimensions(s)]) for name, s in STRUCTURES.items()}
NAMES = list(STRUCTURES)


# --- Nada se pisa ---

@pytest.mark.parametrize("name", NAMES)
def test_no_text_is_over_anything(name):
    check(STRUCTURES[name])
    found = layout(STRUCTURES[name])
    board = found.board
    assert len(board.texts) >= 8
    lines = {describe(d.element): strip(d.a, d.b, 0.03) for d in found.dimensions}       # una cota va en el hueco de su línea
    for text in board.texts:
        over = [other for other in board.solid if other not in (text.box, lines.get(text.who)) and overlap(text.box, other)]
        assert not over, f"{text.who} pisa {over}"


@pytest.mark.parametrize("name", NAMES)
def test_every_text_is_written(name):
    structure = STRUCTURES[name]
    texts = [e for e in structure.elements if e.text or e.kind == "dimension"]
    assert len(layout(structure).board.texts) == len(texts)


# --- Los textos ---

@pytest.mark.parametrize("text, tex", [
    ("q = 10.5 [kN/m]", r"$q = 10{,}5\,\mathrm{kN/m}$"), ("2a", "$2a$"), ("M_0", "$M_{0}$"), ("45 [deg]", r"$45\mathrm{^{\circ}}$"),
    ("I = 8 [cm^4]", r"$I = 8\,\mathrm{cm^{4}}$"), ("P/L", "$P/L$"), ('F = 2P "aprox."', "$F = 2P$ aprox."), ('"hielo"', "hielo"),
])
def test_formula(text, tex):
    assert formula(text) == tex


# --- El código ---

def test_loose_code_needs_nothing_else():
    code = structure_latex(STRUCTURES["viga"])
    assert "\\begin{tikzpicture}" in code and "sxe" not in code and "\\usepackage{sextant_estructuras}" not in code
    assert "\\usepackage{tikz}" in code and "arrows.meta" in code      # el comentario dice lo que necesita


def test_code_is_split_in_commented_blocks():
    for macros in (False, True):
        code = picture_latex(STRUCTURES["pórtico"], macros)
        for block in ("Nudos", "Barras", "Cotas", "Cargas repartidas", "Apoyos y rótulas", "Fuerzas y momentos"):
            assert f"\n  % {block}\n" in code
        assert not re.search(r"\d\.\d{4}", code) and not re.search(r"[ \t]+$", code, re.M)


def test_legend_says_the_chosen_notation():
    structure = STRUCTURES["viga"]
    assert "V_z" in picture_latex(structure) and "M_y" in picture_latex(structure)
    other = picture_latex(structure._replace(notation="xy"))
    assert "V_y" in other and "M_z" in other and "V_z" not in other
    assert "V_z" not in picture_latex(structure._replace(legend=False))


def test_style_has_its_own_name_and_the_license():
    text = STYLE_PATH.read_text(encoding="utf-8")
    assert STYLE_FILE == "sextant_estructuras.sty" and "\\ProvidesPackage{sextant_estructuras}" in text and "MIT" in text


def test_an_invalid_structure_writes_nothing(tmp_path):
    with pytest.raises(ValueError, match="suelto"):
        write_latex(tmp_path / "a.tex", Structure([bar((0, 0), (3, 0)), Mark("roller support", (1, 2))]), macros=True)
    assert list(tmp_path.iterdir()) == []


# --- Exportar ---

def export(*args, **options):
    return CliRunner().invoke(app, ["latex", *map(str, args)], **options)


def test_export_loose_and_with_macros(tmp_path):
    path = write_structure(tmp_path / "viga.sxe", STRUCTURES["viga"])
    result = export(path)
    assert result.exit_code == 0 and "viga.tex" in result.output and not (tmp_path / STYLE_FILE).exists()
    assert export(path).exit_code == 1                                  # ya existe
    result = export(path, "--macros", "--force", "--document")
    assert result.exit_code == 0 and STYLE_FILE in result.output
    assert (tmp_path / STYLE_FILE).read_text(encoding="utf-8") == STYLE_PATH.read_text(encoding="utf-8")
    assert export(path, "--macros", "--force").exit_code == 0           # es el mismo: no pregunta


@pytest.mark.parametrize("answer, changed", [("n\n", False), ("", False), ("y\n", True)])
def test_a_different_style_is_not_changed_without_asking(tmp_path, answer, changed):
    path = write_structure(tmp_path / "viga.sxe", STRUCTURES["viga"])
    style = tmp_path / STYLE_FILE
    style.write_text("% retocado a mano\n", encoding="utf-8")
    assert other_style(tmp_path / "viga.tex") == style
    result = export(path, "--macros", "--force", input=answer)          # --force no vale para el .sty
    assert STYLE_FILE in result.output and (result.exit_code == 0) == changed
    assert (style.read_text(encoding="utf-8") != "% retocado a mano\n") == changed
    assert (tmp_path / "viga.tex").exists() == changed


def test_export_warns_if_a_dimension_does_not_match_the_scale(tmp_path):
    structure = Structure([bar((0, 0), (4, 0)), Mark("fixed support", (0, 0), -90), Span("dimension", (0, 0), (4, 0), "5 [m]")], "1 cm = 1 m")
    result = export(write_structure(tmp_path / "a.sxe", structure))
    assert result.exit_code == 0 and "Aviso" in result.output and "5 m" in result.output


def test_export_errors(tmp_path):
    loose = write_structure(tmp_path / "b.sxe", Structure([bar((0, 0), (3, 0)), Mark("hinge", (1, 1))]))
    result = export(loose)
    assert result.exit_code == 1 and "rótula" in result.output and not (tmp_path / "b.tex").exists()
    assert export(tmp_path / "no.sxe").exit_code == 1
    (tmp_path / "hoja.sx").write_text("a = 1\n", encoding="utf-8")
    assert export(tmp_path / "hoja.sx", "--macros").exit_code == 1


# --- Compilado ---

PREAMBLE = ("\\documentclass{article}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n"
            "\\usepackage[paperwidth=26cm, paperheight=26cm, margin=0cm]{geometry}\n"
            "\\usepackage{tikz}\n\\usetikzlibrary{arrows.meta, bending}\n\\usepackage{sextant_estructuras}\n")
FIXED = "  \\path[use as bounding box] (-6,-14) rectangle (19,11);\n"      # cada dibujo, en el mismo sitio de su página


def pages(folder: Path, name: str, pictures: list[str], preamble: str = PREAMBLE) -> list[np.ndarray]:
    """Cada dibujo, en una página, como una matriz de píxeles."""
    (folder / STYLE_FILE).write_bytes(STYLE_PATH.read_bytes())
    text = preamble + "\\pagestyle{empty}\\parindent=0pt \\topskip=0pt\n\\begin{document}\n" + "\n\\newpage\n".join(pictures) + "\n\\end{document}\n"
    (folder / f"{name}.tex").write_text(text, encoding="utf-8")
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", f"{name}.tex"], cwd=folder,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    log = result.stdout.decode("utf-8", "replace")
    assert result.returncode == 0 and "Missing character" not in log, log[log.find("\n!"):][:700]
    subprocess.run(["pdftoppm", "-r", "100", "-gray", f"{name}.pdf", name], cwd=folder, check=True, timeout=120)
    found = []
    for file in sorted(folder.glob(f"{name}-*.pgm")):
        _, size, _, data = file.read_bytes().split(b"\n", 3)
        wide, high = map(int, size.split())
        found.append(np.frombuffer(data, np.uint8).reshape(high, wide).astype(int))
    assert len(found) == len(pictures)
    return found


def fixed(picture: str) -> str:
    """El mismo dibujo, con la caja de FIXED antes de su primer bloque."""
    return re.sub(r"^  % ", lambda match: FIXED + match[0], picture, count=1, flags=re.M)


def differences(one: np.ndarray, other: np.ndarray) -> int:
    """Los píxeles que no se parecen a ninguno de sus vecinos en el otro dibujo: el redondeo de una línea no cuenta."""
    near = [np.roll(other, (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)]
    return int((np.maximum(np.minimum.reduce(near) - one, one - np.maximum.reduce(near)) > 40).sum())


@needs_latex
def test_loose_code_and_macros_look_the_same(tmp_path):
    structures = [*STRUCTURES.values(), *(read_structure(path) for path in sorted(EXAMPLES.glob("*.sxe")))]
    loose = pages(tmp_path, "suelto", [fixed(picture_latex(s)) for s in structures])
    macros = pages(tmp_path, "macros", [fixed(picture_latex(s, macros=True)) for s in structures])
    for number, (one, other) in enumerate(zip(loose, macros)):
        assert (one < 128).sum() > 500 and one[0].min() == one[:, 0].min() == 255      # hay dibujo, y cabe entero
        assert differences(one, other) == differences(other, one) == 0, number


def halves(picture: str) -> tuple[str, str]:
    """El dibujo en dos: solo sus textos, y todo lo demás menos las líneas finas."""
    lines = re.sub(r"  % Criterio de signos.*(?=\\end\{tikzpicture)", "", picture, flags=re.S).splitlines()
    first, last = next(k for k, line in enumerate(lines) if line.startswith("  % ")), lines.index("\\end{tikzpicture}")
    texts, shapes = [], []
    for line in lines[first:last]:
        if "node[" in line:
            texts.append(re.sub(r"\\draw\[[^]]*\]", r"\\path", line).replace("texto cota]", "texto cota, fill=none]"))
        elif "coordinate" in line:
            texts.append(line)
        if "node[" not in line and not re.search(r"draw\[(cota|auxiliar|guia)\]", line):
            shapes.append(line)
    build = lambda body: "\n".join([*lines[:first], FIXED, *body, *lines[last:]])
    return build(texts), build(shapes)


@needs_latex
def test_no_text_is_over_the_drawing_in_pixels(tmp_path):
    texts, shapes = zip(*(halves(picture_latex(s)) for s in STRUCTURES.values()))
    for name, one, other in zip(NAMES, pages(tmp_path, "textos", texts), pages(tmp_path, "formas", shapes)):
        assert (one < 170).sum() > 100 and (other < 170).sum() > 500
        assert ((one < 170) & (other < 225)).sum() == 0, name


@needs_latex
def test_no_text_is_wider_than_its_place(tmp_path):
    texts = sorted({e.text for s in STRUCTURES.values() for e in s.elements if e.text and e.kind != "node"}
                   | {"q_max = 123.45 [kN/m]", "M = 30 [kN·m]", "W_1", "2a = 5 [m]", "I = 8 [cm^4]", "mmmm", "WWWW"})
    boxes = "\n".join(f"\\sbox0{{\\fontsize{{9}}{{11}}\\selectfont {formula(text)}}}\\typeout{{ANCHO=\\the\\wd0}}" for text in texts)
    (tmp_path / "a.tex").write_text("\\documentclass{article}\n\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n\\begin{document}\n"
                                    + boxes + "\n\\end{document}\n", encoding="utf-8")
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "a.tex"], cwd=tmp_path, stdin=subprocess.DEVNULL, capture_output=True)
    real = [float(wide) * 2.54 / 72.27 for wide in re.findall(r"ANCHO=([\d.]+)pt", result.stdout.decode("utf-8", "replace"))]
    assert len(real) == len(texts)
    for text, wide in zip(texts, real):
        assert wide <= measure(formula(text), 9, 0)[0] + 0.1, text


@needs_latex
def test_works_next_to_other_packages_and_does_not_touch_their_macros(tmp_path):
    # Unos apuntes con babel en español y macros que se llaman igual: dentro del dibujo valen las de Sextant y, fuera, las suyas.
    own = "".join(f"\\newcommand{{\\{name}}}{{suya}}\n" for name in
                  ("nudo", "barras", "apoyoFijo", "apoyoMovil", "empotramiento", "rotula", "fuerza", "momento", "carga", "cota", "angulo"))
    check_own = "".join(f"\\def\\x{{suya}}\\ifx\\{name}\\x\\else\\errmessage{{cambiada}}\\fi" for name in ("nudo", "fuerza", "cota"))
    spanish = PREAMBLE + "\\usepackage[spanish]{babel}\n" + own + "\\tikzset{apoyo/.style={red}, every node/.style={draw}}\n"
    for macros in (False, True):
        picture = fixed(picture_latex(STRUCTURES["pórtico"], macros))
        plain, = pages(tmp_path, "solo", [picture])
        among, = pages(tmp_path, "apuntes", [check_own + picture + check_own], spanish)
        assert differences(plain, among) == 0


@needs_latex
@pytest.mark.parametrize("macros", [False, True])
def test_a_complete_document_compiles(tmp_path, macros):
    path = write_latex(tmp_path / "a", STRUCTURES["arco"], document=True, macros=macros)[0]
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", path.name], cwd=tmp_path,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    assert result.returncode == 0 and path.with_suffix(".pdf").exists(), result.stdout[-700:]


@needs_latex
def test_the_example_at_the_top_of_the_style_compiles(tmp_path):
    heading = [line[1:].strip() for line in STYLE_PATH.read_text(encoding="utf-8").splitlines() if line.startswith("%")]
    example = heading[heading.index("\\begin{estructuraplana}"):heading.index("\\end{estructuraplana}") + 1]
    page, = pages(tmp_path, "cabecera", ["\\hspace*{5cm}\n" + "\n".join(example)])
    assert (page < 128).sum() > 500
