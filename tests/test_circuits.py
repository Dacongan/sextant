"""Circuitos: conexiones, errores, código circuitikz y que el dibujo diga lo que tiene que decir."""

import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pytest

from sextant.circuit_edit import mirror_group
from sextant.circuits import (
    KINDS, Branch, Circuit, Device, check, circuit_latex, junctions, nodes, picture_latex, position,
    terminals, turn, value_latex,
)

needs_latex = pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
needs_pdftotext = pytest.mark.skipif(shutil.which("pdftotext") is None, reason="sin poppler instalado")

ANGLES = (0, 37, 90, 180, 270)
BRANCHES = [name for name, kind in KINDS.items() if not kind.terminals and name != "wire"]
DEVICES = [name for name, kind in KINDS.items() if kind.terminals]
VALUES = {"ohm": "10 [Ω]", "farad": "100 [uF]", "henry": "50 [mH]", "volt": "230∠30° [V]", "ampere": "2 [A]",
          "siemens": "5 [S]", "watt": "750 [W]", "ratio": "10:1", "": "100"}

# El circuito de examples/fasores.sx: R-L en serie, en paralelo con un condensador.
PHASORS = Circuit([
    Branch("ac voltage source", (0, 0), (0, 3), "U", "230 [V]", current="I"),
    Branch("wire", (0, 3), (6, 3)),
    Branch("resistor", (3, 3), (3, 1.5), "R", "10 [Ω]", current="I_1"),
    Branch("inductor", (3, 1.5), (3, 0), "L", "50 [mH]"),
    Branch("capacitor", (6, 3), (6, 0), "C", "100 [uF]", current="I_2"),
    Branch("wire", (0, 0), (6, 0)),
    Device("ground", (0, 0)),
])


def wires(*pairs) -> list[Branch]:
    return [Branch("wire", start, end) for start, end in pairs]


def lines_of(circuit: Circuit) -> list[str]:
    """Las órdenes del dibujo, sin el estilo."""
    return re.findall(r"^  (\\.*)$", picture_latex(circuit), re.M)


def groups_of(circuit: Circuit) -> set[frozenset]:
    return {frozenset((round(x, 3), round(y, 3)) for x, y in group) for group in nodes(circuit)}


# --- Conexiones ---

def test_crossing_wires_do_not_connect():
    circuit = Circuit(wires(((0, 1), (2, 1)), ((1, 0), (1, 2))))
    assert len(nodes(circuit)) == 2
    assert junctions(circuit) == []


def test_a_node_connects_crossing_wires():
    circuit = Circuit([*wires(((0, 1), (2, 1)), ((1, 0), (1, 2))), Device("node", (1, 1))])
    assert len(nodes(circuit)) == 1
    assert junctions(circuit) == []        # el nudo ya está dibujado


def test_wire_ending_on_a_wire_connects_with_a_dot():
    circuit = Circuit(wires(((0, 0), (4, 0)), ((1, 0), (1, 2))))
    assert len(nodes(circuit)) == 1
    assert junctions(circuit) == [(1, 0)]


@pytest.mark.parametrize("ends, dots", [
    ([(1, 0), (0, 1)], []),                       # dos extremos: una esquina
    ([(1, 0), (0, 1), (-1, 0)], [(0, 0)]),
    ([(1, 0), (0, 1), (-1, 0), (0, -1)], [(0, 0)]),
])
def test_dot_with_three_ends(ends, dots):
    circuit = Circuit(wires(*(((0, 0), end) for end in ends)))
    assert junctions(circuit) == dots
    assert len(nodes(circuit)) == 1


def test_no_dot_over_a_terminal():
    circuit = Circuit([*wires(((0, 0), (1, 0)), ((0, 0), (0, 1)), ((0, 0), (-1, 0))), Device("terminal", (0, 0))])
    assert junctions(circuit) == []


def test_phasors_nodes():
    assert groups_of(PHASORS) == {
        frozenset({(0, 3), (3, 3), (6, 3)}), frozenset({(3, 1.5)}), frozenset({(0, 0), (3, 0), (6, 0)})}
    assert set(junctions(PHASORS)) == {(3, 3), (3, 0), (0, 0)}


# --- Terminales de un transistor ---

@pytest.mark.parametrize("angle, mirrored, expected", [
    (0, False, {"B": (4, 5), "C": (5, 6), "E": (5, 4)}),
    (90, False, {"B": (5, 4), "C": (4, 5), "E": (6, 5)}),
    (180, False, {"B": (6, 5), "C": (5, 4), "E": (5, 6)}),
    (0, True, {"B": (6, 5), "C": (5, 6), "E": (5, 4)}),
])
def test_terminals(angle, mirrored, expected):
    found = terminals(Device("npn", (5, 5), angle, mirrored=mirrored))
    assert found == {name: pytest.approx(point) for name, point in expected.items()}


@pytest.mark.parametrize("angle", ANGLES)
def test_wire_follows_the_terminal(angle):
    transistor = Device("npn", (5, 5), angle, "Q1")
    circuit = Circuit([transistor, Branch("wire", "Q1.C", (9, 9))])
    assert position("Q1.C", circuit) == pytest.approx((5 + turn((0, 1), angle)[0], 5 + turn((0, 1), angle)[1]))
    assert len(nodes(circuit)) == 3        # B, E, y C con su cable


# --- Errores ---

R = Branch("resistor", (0, 0), (4, 0), "R_1")
Q = Device("npn", (0, 0), 0, "Q1")


@pytest.mark.parametrize("elements, message", [
    ([R, Branch("wire", (2, 0), (2, 2))],
     r"cable de \(2, 0\) a \(2, 2\): acaba en \(2, 0\), encima de R_1, y ahí no conecta.*\(0, 0\), \(4, 0\)"),
    ([R, Branch("wire", (0.5, 0), (0.5, 2))], "encima de R_1"),       # sobre su hilo, tampoco
    ([R, Device("ground", (2, 0))], r"tierra en \(2, 0\): acaba en .* encima de R_1"),
    ([Q, Branch("wire", (3, 0), (0, 0))], r"encima de Q1.*\(-1, 0\), \(0, 1\), \(0, -1\)"),
    ([Q._replace(angle=37), Branch("wire", (3, 0), (0, 0))], "encima de Q1"),
    ([R._replace(end=(0, 0))], "R_1: empieza y acaba en el mismo punto"),
    ([Branch("wire", (1, 1), (1, 1))], "mismo punto"),
    ([Q, Branch("wire", "Q1.C", (0, 1))], "mismo punto"),
    ([R._replace(end=(1, 0))], "R_1: es demasiado corto"),
    ([R, Branch("resistor", (0, 1), (4, 1), "R_1")], "dos elementos que se llaman R_1"),
    ([Q, Branch("wire", "Q1.X", (3, 3))], "Q1 no tiene ese terminal. Tiene Q1.B, Q1.C, Q1.E"),
    ([Q, Branch("wire", "Q1", (3, 3))], "Tiene Q1.B, Q1.C, Q1.E"),
    ([Q, Branch("wire", "Q2.C", (3, 3))], "ningún elemento con terminales que se llame Q2"),
    ([Device("node", (1, 2), name="A"), Branch("wire", "A", (3, 3))], r"usa su punto, \(1, 2\)"),
    ([R._replace(kind="flux capacitor")], "de tipo «flux capacitor»"),
    ([Device("resistor", (0, 0))], "de tipo «resistor»"),
    ([Branch("npn", (0, 0), (3, 0))], "de tipo «npn»"),
    ([R._replace(name="R 1")], "«R 1» no vale"),
    ([R._replace(voltage="$U$")], r"«\$U\$» no vale"),
    ([Branch("wire", (0, 0), (3, 0), "W")], "un cable solo puede llevar"),
    ([R._replace(value="10")], r"unidad de \[Ω\]"),
    ([R._replace(value="10 [V]")], r"unidad de \[Ω\]"),
    ([R._replace(value="0,5 [Ω]")], r"no entiendo el valor «0,5 \[Ω\]». Escríbelo como 10 \[Ω\]"),
    ([Q._replace(value="100 [A]")], "no lleva unidad"),
    ([Branch("voltage source", (0, 0), (3, 0), "E", voltage_reversed=True)], "E: el sentido de una fuente"),
    ([Branch("ac current source", (0, 0), (3, 0), "I_g", current_reversed=True)], "I_g: el sentido"),
])
def test_errors(elements, message):
    with pytest.raises(ValueError, match=message):
        check(Circuit(elements))


def test_unknown_style():
    with pytest.raises(ValueError, match="Estilo desconocido: zigzag"):
        check(Circuit([R], resistors="zigzag"))


def test_what_a_source_does_let_reverse():
    """La corriente de una fuente de tensión y la tensión de una de corriente las pone el circuito."""
    check(Circuit([Branch("voltage source", (0, 0), (3, 0), current="I", current_reversed=True)]))
    check(Circuit([Branch("current source", (0, 0), (3, 0), voltage="U", voltage_reversed=True)]))


# --- Código ---

@pytest.mark.parametrize("kind, value, tex", [
    ("resistor", "10 [Ω]", r"\qty{10}{\ohm}"),
    ("resistor", "4.7 [kohm]", r"\qty{4.7}{k\ohm }"),
    ("capacitor", "100 [uF]", r"\qty{100}{\micro F}"),
    ("impedance", "3+4j [Ω]", r"(\num{3} + \num{4}j)\,\unit{\ohm}"),
    ("impedance", "3 - 4*j [Ω]", r"(\num{3} - \num{4}j)\,\unit{\ohm}"),
    ("impedance", "-20j [Ω]", r"\num{-20}j\,\unit{\ohm}"),
    ("ac voltage source", "230∠-30 [V]", r"\num{230} \angle{\ang{-30}}\,\unit{V}"),
])
def test_value(kind, value, tex):
    assert value_latex(Branch(kind, (0, 0), (3, 0), value=value)) == tex


def test_phasors_code():
    assert lines_of(PHASORS) == [
        r"\draw (0,0) to[sinusoidal voltage source, l^={$U = \qty{230}{V}$}, v_>={\ }, i_>={$I$}] (0,3);",
        r"\draw (0,3) -- (6,3);",
        r"\draw (3,3) to[R, l^={$R = \qty{10}{\ohm}$}, i_>={$I_{1}$}] (3,1.5);",
        r"\draw (3,1.5) to[L, l^={$L = \qty{50}{mH}$}] (3,0);",
        r"\draw (6,3) to[C, l^={$C = \qty{100}{\micro F}$}, i_>={$I_{2}$}] (6,0);",
        r"\draw (0,0) -- (6,0);",
        r"\node[circ] at (0,0) {};",
        r"\node[circ] at (3,3) {};",
        r"\node[circ] at (3,0) {};",
        r"\node[ground] (n-7) at (0,0) {};",
    ]


def test_transistor_code():
    assert lines_of(Circuit([Device("npn", (2, 2), 90, "Q1", "100"), Branch("wire", "Q1.B", (2, 0))])) == [
        r"\draw (2,1) -- (2,0);",
        r"\node[npn, rotate=90] (Q1) at (2,2) {};",
        r"\draw (Q1.B) -- (2,1);",
        r"\draw (Q1.C) -- (1,2);",
        r"\draw (Q1.E) -- (3,2);",
        r"\node[anchor=south] at (2,2.25) {$Q_{1},\ \beta = \num{100}$};",
    ]


def test_current_arrow_direction():
    """> es de `start` a `end`."""
    forward = Branch("resistor", (0, 0), (3, 0), current="I")
    assert "i_>={$I$}" in lines_of(Circuit([forward]))[0]
    assert "i_<={$I$}" in lines_of(Circuit([forward._replace(current_reversed=True)]))[0]


def test_default_style():
    tex = picture_latex(Circuit([R]))
    assert "european resistors, cute inductors" in tex
    assert "american resistors, european inductors" in picture_latex(Circuit([R], "american", "european"))


def test_names_that_would_look_the_same():
    tex = picture_latex(Circuit([R, Branch("resistor", (0, 1), (4, 1), "R1")]))
    assert "$R_{1}$" in tex and r"$\text{R1}$" in tex


# --- El dibujo ---

def test_label_on_the_other_side_and_what_it_says():
    """El nombre y el valor cambian de lado; la tensión, al contrario, y con el mismo sentido."""
    element = Branch("resistor", (0, 0), (0, 3), "R", "10 [Ω]", "U", "I")
    assert lines_of(Circuit([element._replace(label_reversed=True)])) == [
        r"\draw (0,0) to[R, l_={$R = \qty{10}{\ohm}$}, v^<={$U$}, i^>={$I$}] (0,3);"]
    assert "l^={$R$}" in lines_of(Circuit([element._replace(label="name")]))[0]
    assert r"l^={$\qty{10}{\ohm}$}" in lines_of(Circuit([element._replace(label="value")]))[0]
    with pytest.raises(ValueError, match="etiqueta"):
        check(Circuit([element._replace(label="other")]))


def test_source_signs_are_always_upright():
    lines = lines_of(Circuit([Branch("voltage source", (3, 0), (0, 0), "E")]))
    assert lines[1:] == [r"\node at (1.3,0) {$+$};", r"\node at (1.7,0) {$\vphantom{+}-$};"]


def compile_pages(folder: Path, name: str, preamble: str, bodies: list[str]) -> Path:
    """Compila un documento con un dibujo en cada página. Sin comprimir, para poder compararlo."""
    pages = "\n\\newpage\n".join("\\noindent\n" + body for body in bodies)
    path = folder / f"{name}.tex"
    path.write_text("\\documentclass{article}\n\\pdfcompresslevel=0 \\pdfobjcompresslevel=0\n"
                    "\\usepackage[T1]{fontenc}\n\\usepackage{lmodern}\n" + preamble
                    + f"\n\\pagestyle{{empty}}\n\\begin{{document}}\n{pages}\n\\end{{document}}\n", encoding="utf-8")
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", path.name], cwd=folder,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    log = result.stdout.decode("utf-8", "replace")
    assert result.returncode == 0 and "Missing character" not in log, f"{name}: " + log[log.find("\n!"):][:700]
    return path.with_suffix(".pdf")


def drawings(pdf: Path) -> list[bytes]:
    """Las órdenes de dibujo de cada página de un PDF sin comprimir."""
    streams = re.findall(rb"stream\r?\n(.*?)endstream", pdf.read_bytes(), re.S)
    return [stream for stream in streams if b" Tf" in stream]


PLAIN = "\\usepackage{amsmath, siunitx, circuitikz}"
PREAMBLES = {
    "plain": PLAIN,
    "american": "\\usepackage{amsmath}\n\\usepackage[american, siunitx, betterproportions]{circuitikz}",
    "european": PLAIN.replace("circuitikz}", "tikz}\n\\usepackage[european, straightvoltages, EFvoltages, "
                                             "rotatelabels, emptydiodes]{circuitikz}"),
    "old": PLAIN.replace("circuitikz}", "tikz}\n\\usepackage[oldvoltagedirection, straightlabels]{circuitikz}"),
    "romano": PLAIN + "\n\\ctikzloadstyle{romano}\\tikzset{romano circuit style}",
    "sizes": PLAIN + "\n\\ctikzset{bipoles/length=1cm, resistors/scale=0.5, sources/scale=1.5, "
                     "inductors/coils=8, inductors/width=1, transistors/scale=1.4, voltage=straight, "
                     "bipoles/thickness=4, transistors/thickness=5, voltage/bump a=2, voltage/bump b=3, "
                     "voltage/american label distance=3, voltage/distance from line=0.3, "
                     "american open voltage=legacy, label distance=9pt, sources/symbol/thickness=3}",
    "tikz": PLAIN + "\n\\tikzset{every picture/.style={scale=2, thick, red}, "
                    "every node/.style={draw, font=\\tiny}, every path/.style={dashed}}",
    "spanish": "\\usepackage[spanish]{babel}\n" + PLAIN,
    "french": "\\usepackage[french]{babel}\n" + PLAIN,
    "german": "\\usepackage[ngerman]{babel}\n" + PLAIN,
}


def every_element(angle: float) -> list[Circuit]:
    """Un circuito con cada elemento, girado, con todas sus etiquetas."""
    end = turn((3, 0), angle)
    value = {kind: VALUES[row.unit] if row.value_name else "" for kind, row in KINDS.items()}
    circuits = [Circuit([Branch(kind, (0, 0), end, "X_1", value[kind], "U_1", "I_1", voltage_arrow=arrow, state=state)])
                for kind in BRANCHES for arrow in (False, True) for state in KINDS[kind].states or [""]]
    circuits += [Circuit([Device(kind, (0, 0), angle, "A", value[kind], mirrored, state)])
                 for kind in DEVICES for mirrored in (False, True) for state in KINDS[kind].states or [""]]
    coils = Device("coupled inductors", (0, 0), angle, "M", "5 [mH]", primary="50 [mH]", secondary="20 [mH]")
    circuits += [Circuit([coils]), Circuit([Device("potentiometer", (0, 0), angle, "R", "10 [Ω]", position=20)])]
    circuits += [Circuit([Branch(kind, (0, 0), end, "X_1", value[kind], control="U_x" if row.control == "voltage" else "I_x"),
                          Branch("resistor", (9, 0), (12, 0), voltage="U_x", current="I_x")])
                 for kind, row in KINDS.items() if row.control]
    return [*circuits, Circuit([Branch("wire", (0, 0), end, current="I_1")])]


@needs_latex
def test_same_drawing_with_any_preamble(tmp_path):
    bodies = [picture_latex(circuit) for circuit in [PHASORS, *every_element(37)]]
    with ThreadPoolExecutor(5) as pool:
        pdfs = dict(zip(PREAMBLES, pool.map(
            lambda name: compile_pages(tmp_path, name, PREAMBLES[name], bodies), PREAMBLES)))
    expected = drawings(pdfs["plain"])
    assert len(expected) == len(bodies)
    different = {name: [i for i, (a, b) in enumerate(zip(expected, drawings(pdf), strict=True)) if a != b]
                 for name, pdf in pdfs.items()}
    assert different == {name: [] for name in PREAMBLES}


@needs_latex
def test_the_preambles_do_change_an_unprotected_drawing(tmp_path):
    """Que el test anterior sirva: sin el estilo del fragmento, estos preámbulos cambian el dibujo."""
    body = "\n".join(["\\begin{circuitikz}", *lines_of(PHASORS), "\\end{circuitikz}"])
    names = ["plain", "american", "european", "romano", "sizes", "tikz"]
    with ThreadPoolExecutor(5) as pool:
        pdfs = list(pool.map(lambda name: compile_pages(tmp_path, name, PREAMBLES[name], [body]), names))
    plain, *others = [drawings(pdf) for pdf in pdfs]
    assert all(other != plain for other in others)


def signs(pdf: Path) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Por cada página, dónde están el + y el −, con la y hacia arriba."""
    html = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, timeout=60).stdout
    found = []
    for page in html.decode("utf-8").split("<page ")[1:]:
        where = {}
        for x0, y0, x1, y1, word in re.findall(
                r'xMin="(.*?)" yMin="(.*?)" xMax="(.*?)" yMax="(.*?)">(.*?)</word>', page):
            if word in "+−-":
                where["+" if word == "+" else "-"] = (
                    (float(x0) + float(x1)) / 2, -(float(y0) + float(y1)) / 2)
        found.append((where["+"], where["-"]))
    return found


@needs_latex
@needs_pdftotext
def test_polarity_on_paper(tmp_path):
    """En un pasivo el + está en `start`; en una fuente, en `end`, por donde sale la corriente."""
    cases = [(kind, angle, arrow, back, flip) for kind in BRANCHES for angle in ANGLES
             for arrow in (False, True) for back in (False, True) for flip in (False, True)
             if not (back and KINDS[kind].source == "voltage")]
    pictures = [picture_latex(Circuit([Branch(kind, (0, 0), turn((4, 0), angle), voltage="U", voltage_arrow=arrow,
                                              voltage_reversed=back, label_reversed=flip)]))
                for kind, angle, arrow, back, flip in cases]
    size = len(pictures) // 4 + 1
    parts = [pictures[i:i + size] for i in range(0, len(pictures), size)]
    with ThreadPoolExecutor(4) as pool:
        pdfs = pool.map(lambda i: compile_pages(tmp_path, f"part{i}", PLAIN, parts[i]), range(len(parts)))
        found = [pair for pdf in pdfs for pair in signs(pdf)]
    wrong = []
    for (kind, angle, arrow, back, flip), (plus, minus) in zip(cases, found, strict=True):
        along = turn((plus[0] - minus[0], plus[1] - minus[1]), -angle)[0]    # > 0: el + en `end`
        if (along > 0) != (bool(KINDS[kind].source) != back):
            wrong.append((kind, angle, arrow, back, flip))
    assert not wrong


@needs_latex
@pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="sin poppler instalado")
def test_same_drawing_with_the_oldest_circuitikz(tmp_path):
    """El fragmento anuncia circuitikz 1.4.6: tiene que verse igual que con la versión instalada.

    TeX Live trae esa versión con otro nombre. El − de la fuente de continua salía como una barra vertical.
    """
    found = subprocess.run(["kpsewhich", "circuitikz-1.4.6.sty"], capture_output=True, timeout=60).stdout
    if not found.strip():
        pytest.skip("sin circuitikz 1.4.6 instalado")
    bodies = [picture_latex(circuit) for angle in ANGLES for circuit in every_element(angle)]
    preambles = {"now": PLAIN, "oldest": PLAIN.replace("circuitikz}", "circuitikz-1.4.6}")}

    def pictures(name: str) -> list[np.ndarray]:
        pdf = compile_pages(tmp_path, name, preambles[name], bodies)
        subprocess.run(["pdftoppm", "-r", "60", "-gray", pdf.name, name], cwd=tmp_path, check=True, timeout=120)
        return [np.frombuffer(path.read_bytes(), np.uint8).astype(int)
                for path in sorted(tmp_path.glob(f"{name}-*.pgm"))]

    with ThreadPoolExecutor(2) as pool:
        now, oldest = pool.map(pictures, preambles)
    assert len(now) == len(bodies)
    assert [i for i, (a, b) in enumerate(zip(now, oldest, strict=True)) if np.abs(a - b).max() > 40] == []


@needs_latex
@pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="sin poppler instalado")
def test_mirrored_on_paper(tmp_path):
    """Cada símbolo reflejado sale en el papel como en un espejo, también las espiras de las bobinas."""
    old = [Device(kind, (0, 0), angle) for kind in DEVICES if len(KINDS[kind].terminals) > 1 for angle in (0, 37, 90)]
    new = [mirror_group(Circuit([device]), {0}, (0, 0))[0].elements[0] for device in old]
    pdf = compile_pages(tmp_path, "mirror", PLAIN, [picture_latex(Circuit([device])) for device in old + new])
    subprocess.run(["pdftoppm", "-r", "100", "-gray", pdf.name, "mirror"], cwd=tmp_path, check=True, timeout=120)

    def ink(path: Path) -> np.ndarray:
        """Lo dibujado, sin los márgenes: True donde hay tinta."""
        size, data = path.read_bytes().split(b"\n", 3)[1], path.read_bytes().split(b"\n", 3)[3]
        columns, rows = map(int, size.split())
        dark = np.frombuffer(data, np.uint8).reshape(rows, columns) < 230
        y, x = np.nonzero(dark)
        return np.pad(dark[y.min():y.max() + 1, x.min():x.max() + 1], 4)

    def near(a: np.ndarray, b: np.ndarray) -> bool:
        """True si toda la tinta de `a` está a 2 píxeles o menos de la de `b`."""
        rows, columns = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1])
        a, b = (np.pad(m, ((0, rows - m.shape[0]), (0, columns - m.shape[1]))) for m in (a, b))
        wide = np.any([np.roll(b, (i, j), (0, 1)) for i in range(-2, 3) for j in range(-2, 3)], axis=0)
        return not (a & ~wide).any()

    pages = [ink(path) for path in sorted(tmp_path.glob("mirror-*.pgm"))]
    assert len(pages) == 2 * len(old)
    pairs = zip(old, pages, (page[:, ::-1] for page in pages[len(old):]))
    different = [(e.kind, e.angle) for e, a, b in pairs if not (near(a, b) and near(b, a))]
    assert not different, str(different)


@needs_latex
@pytest.mark.parametrize("resistors, inductors", [("european", "cute"), ("american", "american"),
                                                  ("american", "european")])
def test_every_element_compiles(tmp_path, resistors, inductors):
    bodies = [picture_latex(circuit._replace(resistors=resistors, inductors=inductors))
              for angle in (0, 90, 180) for circuit in every_element(angle)]
    compile_pages(tmp_path, "all", PREAMBLES["spanish"], bodies)


@needs_latex
def test_document_and_non_ascii_names(tmp_path):
    circuit = Circuit([Branch("resistor", (0, 0), (3, 0), "R_ñ", voltage="U_ñ", voltage_arrow=True),
                       Device("npn", (6, 0), 37, "Qñ")])
    path = tmp_path / "circuit.tex"
    path.write_text(circuit_latex(circuit, document=True), encoding="utf-8")
    result = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", path.name], cwd=tmp_path,
                            stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
    assert result.returncode == 0, result.stdout.decode("utf-8", "replace")[-900:]
