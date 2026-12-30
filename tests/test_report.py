"""sextant informe: los valores, las tablas y las gráficas de una carpeta de hojas, citados en LaTeX."""

import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from typer.testing import CliRunner

from sextant import report
from sextant.config import save_config
from sextant.cli import app
from sextant.report import check_folder, export_folder, read_report, sheet_block
from sextant.report_tex import CODE
from sextant.sheet import read_sheet, split_comment

EXAMPLES = Path(__file__).parent.parent / "examples"
SPANISH, ENGLISH = EXAMPLES / "informe", EXAMPLES / "en" / "report"
ENGINES = [engine for engine in ("pdflatex", "lualatex") if shutil.which(engine)]
needs_latex = pytest.mark.skipif(len(ENGINES) < 2 or not shutil.which("pdftotext"), reason="hacen falta LaTeX y pdftotext")

MOTOR = """V = 230 ± 2 [V]
R = 50 ± 1 [ohm]
P_1 = 1234.5678 [W]
η = 0.4
año = 2 [m]
µ_s = 3
T2 = 30 [C]
Z = 3 + 4j [ohm]
N = 6
E = 1234567 ± 1234 [J]
primitiva = x^2
"""
FIT = "V = [1.0, 2.1, 2.9] ± 0.1 [V]\nI = [1, 2, 3] [A]\nt1 = tabla_datos(V, I)\nf = ajuste_lineal(I, V)\ng1 = plot(I, V, f)\nm = f.m\n"

DOCUMENT = r"""\documentclass{%s}
\usepackage{iftex}
\ifpdftex\usepackage[T1]{fontenc}\fi
\usepackage[spanish]{babel}
\usepackage{hyperref}
\input{%s}
\pagestyle{headings}
\begin{document}
%s
\end{document}
"""


def save(folder: Path, **sheets: str) -> Path:
    folder.mkdir(exist_ok=True, parents=True)
    for name, text in sheets.items():
        (folder / f"{name}.sx").write_text(text, encoding="utf-8")
    return folder


def pieces(text: str) -> dict:
    """{(nombre, trozo): LaTeX} de una hoja."""
    body, *_ = sheet_block(text, "h")
    return {(name, field): tex for name, field, tex in re.findall(r"(?ms)^\\SextantSet\{(.*?)\}\{(.*?)\}\{(.*?)\}$(?=\n\\|\Z)", body)}


def run_tex(engine: str, path: Path, times: int = 1, **env) -> tuple[int, str, str]:
    """(código de salida, los errores, el texto del PDF)"""
    out = path.parent / f"{path.stem}-{engine}"
    out.mkdir(exist_ok=True)
    for _ in range(times):
        result = subprocess.run([engine, "-interaction=nonstopmode", f"-output-directory={out.name}", path.name],
                                cwd=path.parent, capture_output=True, timeout=120,
                                env={**os.environ, "max_print_line": "2000", **env})
    log = result.stdout.decode("utf-8", "replace")
    pdf = out / f"{path.stem}.pdf"
    text = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True).stdout.decode("utf-8") if pdf.exists() else ""
    return result.returncode, "\n".join(re.findall(r"(?m)^!.*(?:\n(?!l\.).*)*", log)), text


def tight(text: str) -> str:
    """Sin espacios, que cada motor pone a su manera, y con un solo signo de ohmio."""
    return re.sub(r"\s", "", text).replace("\u2126", "Ω")


def both(path: Path, times: int = 1, **env) -> list[tuple[int, str, str]]:
    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(lambda engine: run_tex(engine, path, times, **env), ENGINES))


# --- Qué se puede citar ---

def test_values():
    found = pieces(MOTOR)
    assert found["V", "all"] == r"(\num{230} \pm \num{2})\,\unit{V}"
    assert found["V", "all2"] == r"(\num{230.0} \pm \num{2.0})\,\unit{V}"
    assert (found["V", "value"], found["V", "u"], found["V", "unit"]) == (r"\num{230}", r"\num{2}", "V")
    assert (found["E", "value1"], found["E", "u1"]) == (r"\num{1.235} \times 10^{6}", r"\num{0.001} \times 10^{6}")
    assert found["P_1", "all"] == r"\qty{1234.6}{W}" and found["P_1", "raw"] == "1234.5678"
    assert found["T2", "all"] == r"\qty{30}{\degreeCelsius}"
    assert ("N", "unit") not in found and ("Z", "raw") not in found
    assert ("primitiva", "all") not in found and "no es un número suelto" in found["primitiva", "why"]


def test_a_name_is_cited_as_it_is_written():
    found = pieces(MOTOR)          # µ (micro) y μ (mu): Python guarda la segunda
    assert {("η", "all"), ("año", "all"), ("P_1", "all"), ("µ_s", "all"), ("μ_s", "all")} <= found.keys()


def test_what_ctrl_r_finds():
    found = pieces("a + b = 3 [m]\na - b = 1 [m]\nc = 2*a\na ~ 3 [m]")
    assert found["a", "all"] == r"\qty{2}{m}" and found["b", "raw"] == "1" and found["c", "all"] == r"\qty{4}{m}"


def test_tables_plots_and_equation():
    body, plots, _ = sheet_block(FIT, "ensayo")
    found = pieces(FIT)
    assert [file for file, *_ in plots] == ["ensayo-g1.pdf"]
    assert found["g1", "plot"] == "h-g1.pdf"
    assert "\\begin{center}" not in body and "tabular" in found["t1", "table"] and "tabular" in found["f", "table"]
    assert found["m", "all"] in found["f", "equation"]       # el mismo ± en el texto y en la ecuación


def test_size_of_a_plot(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _, plots, _ = sheet_block("g = plot(sin(x), (x, 0, 1), file='suya.pdf 14x7')", "h")
    assert plots[0][2] == " 14x7"
    _, plots, _ = sheet_block("g = plot(sin(x), (x, 0, 1), file='14x7 coma')", "h")
    assert plots[0][2] == " 14x7 coma"


def test_two_pieces_with_the_same_name():
    with pytest.raises(ValueError, match="líneas 1 y 2"):
        sheet_block("g = plot(sin(x), (x, 0, 1))\ng = plot(cos(x), (x, 0, 1))", "h")
    with pytest.raises(ValueError, match="líneas 1 y 2"):
        sheet_block("t = tabla_datos([1, 2], [3, 4])\nt = 3", "h")
    assert pieces("a = 1\na = 2")["a", "raw"] == "2"         # un número vale lo último, como en la Hoja


# --- La carpeta ---

def test_only_what_changes_is_exported(tmp_path):
    folder = save(tmp_path, motor="P = 1 [W]", bomba="P = 2 [W]")
    found = export_folder(folder)
    assert found.done == ["bomba.sx", "motor.sx"] and not found.errors
    text = found.path.read_text(encoding="utf-8")
    assert re.search(r"% Sale de motor\.sx, exportada el \d{4}-\d\d-\d\d \d\d:\d\d\n", text)
    before = read_report(found.path).blocks
    save(folder, motor="P = 3 [W]")
    found = export_folder(folder)
    after = read_report(found.path).blocks
    assert (found.done, found.same) == (["motor.sx"], ["bomba.sx"])
    assert after["bomba.sx"].lines == before["bomba.sx"].lines and after["motor.sx"].lines != before["motor.sx"].lines
    stamp = found.path.stat().st_mtime_ns
    assert export_folder(folder).done == [] and found.path.stat().st_mtime_ns == stamp


def test_a_changed_csv_counts(tmp_path, monkeypatch):
    folder = save(tmp_path / "hojas", ensayo="d = columnas('d.csv')\nm = media(d.V)")
    (folder / "d.csv").write_text("V\n1\n3\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)              # el CSV está junto a la hoja, y no donde se ejecuta
    assert export_folder("hojas").done == ["ensayo.sx"] and check_folder("hojas") == []
    (folder / "d.csv").write_text("V\n1\n5\n", encoding="utf-8")
    assert check_folder("hojas") == [("ensayo.sx", "ha cambiado")]
    assert export_folder("hojas").done == ["ensayo.sx"] and r"{raw}{3}" in (folder / "sextant.tex").read_text(encoding="utf-8")


def test_digits_language_and_version_count(tmp_path, monkeypatch):
    folder = save(tmp_path, motor=MOTOR)
    export_folder(folder)
    monkeypatch.setattr(report, "uncertainty_digits", lambda: 2)
    assert "otras cifras" in check_folder(folder)[0][1] and export_folder(folder).done == ["motor.sx"]
    save_config("decimal", ",")
    assert "separador decimal" in check_folder(folder)[0][1] and export_folder(folder).done == ["motor.sx"]
    assert check_folder(folder) == []


def test_an_error_keeps_what_there_was(tmp_path):
    folder = save(tmp_path, motor="P = 1 [W]", bomba="P = 2 [W]")
    export_folder(folder)
    before = read_report(folder / "sextant.tex").blocks["motor.sx"].lines
    save(folder, motor="P = 1/0", bomba="P = 4 [W]")
    found = export_folder(folder)
    assert found.done == ["bomba.sx"] and found.errors[0][0] == "motor.sx" and "línea 1" in found.errors[0][1]
    assert read_report(folder / "sextant.tex").blocks["motor.sx"].lines == before
    assert check_folder(folder) == [("motor.sx", "ha cambiado")]


def test_a_deleted_sheet_leaves(tmp_path):
    folder = save(tmp_path, motor="P = 1", bomba="P = 2")
    export_folder(folder)
    (folder / "bomba.sx").unlink()
    assert check_folder(folder) == [("bomba.sx", "ya no está en la carpeta")]
    assert export_folder(folder).removed == ["bomba.sx"] and list(read_report(folder / "sextant.tex").blocks) == ["motor.sx"]


def test_nothing_of_the_user_is_overwritten(tmp_path):
    folder = save(tmp_path, ensayo=FIT)
    path = folder / "sextant.tex"
    path.write_text("mío", encoding="utf-8")
    with pytest.raises(FileExistsError):
        export_folder(folder)
    assert path.read_text(encoding="utf-8") == "mío"
    path.unlink()
    (folder / "ensayo-g1.pdf").write_text("mía", encoding="utf-8")
    assert "ensayo-g1.pdf" in export_folder(folder).errors[0][1]
    assert (folder / "ensayo-g1.pdf").read_text(encoding="utf-8") == "mía"
    assert export_folder(folder, force=True).done == ["ensayo.sx"]
    path.write_text(path.read_text(encoding="utf-8").replace("{V}{why}", "{V}{ya}"), encoding="utf-8")
    assert check_folder(folder) == [("sextant.tex", "se ha cambiado a mano")]
    with pytest.raises(FileExistsError):
        export_folder(folder)


def test_a_missing_plot_is_made_again(tmp_path):
    folder = save(tmp_path, ensayo=FIT)
    export_folder(folder)
    (folder / "ensayo-g1.pdf").unlink()
    assert check_folder(folder) == [("ensayo.sx", "falta ensayo-g1.pdf")]
    assert export_folder(folder).done == ["ensayo.sx"] and (folder / "ensayo-g1.pdf").exists()


def test_two_sheets_with_plots_of_the_same_name(tmp_path):
    plot = "g = plot(sin(x), (x, 0, 1))"
    found = export_folder(save(tmp_path, **{"a!": plot, "a'": plot}))       # los dos serían a--g.pdf
    assert len(found.done) == 1 and "se llama igual que otra" in found.errors[0][1]


def test_names_that_latex_does_not_take(tmp_path):
    found = export_folder(save(tmp_path, **{"50 %": "a = 1", "mi año": "a = 1"}))
    assert found.done == ["mi año.sx"] and found.errors[0][0] == "50 %.sx"


def test_command(tmp_path):
    def run(*args):
        return CliRunner().invoke(app, ["informe", str(tmp_path), *args])

    assert run().exit_code == 1                              # sin hojas
    save(tmp_path, motor="P = 1 [W]")
    result = run("--check")
    assert result.exit_code == 1 and "motor.sx: sin exportar" in result.output and not (tmp_path / "sextant.tex").exists()
    assert run().exit_code == 0 and run("--check").exit_code == 0
    before = {path: path.read_bytes() for path in tmp_path.iterdir()}
    save(tmp_path, motor="P = 2 [W]")
    result = run("--check")
    assert result.exit_code == 1 and "motor.sx: ha cambiado" in result.output
    assert {path.name for path in tmp_path.iterdir()} == {path.name for path in before}
    assert (tmp_path / "sextant.tex").read_bytes() == before[tmp_path / "sextant.tex"]
    save(tmp_path, bomba="P = 1/0")
    assert run().exit_code == 1 and run("--check").exit_code == 1
    (tmp_path / "sextant.tex").write_text("mío", encoding="utf-8")
    result = run()
    assert result.exit_code == 1 and "--force" in result.output
    assert CliRunner().invoke(app, ["report", str(tmp_path / "no")]).exit_code == 1


# --- En el documento ---

@needs_latex
def test_document(tmp_path):
    folder = save(tmp_path / "mis hojas", **{"motor": MOTOR, "climatización sur": "V = 5 [kW]", "ensayo": FIT})
    export_folder(folder)
    path = tmp_path / "d.tex"
    path.write_text(DOCUMENT % ("book", "mis hojas/sextant", r"""\tableofcontents\listoffigures
\sxhoja{motor}
\chapter{Tensión \sx{V}}
\section{Con \sx{η}, \sx{año}, \sx{P_1} y \sx{climatización sur/V}}
a \sx{V};

b \sx[valor]{V};

c \sx[u]{V};

d \sx[unidad]{V};

e \sx[cifras=2]{V};

f \sx[cifras=2, valor]{V};

g \sx[cifras=2]{P_1};

h \sx{µ_s};

i \sx{climatización sur/V};

k $\sx{R}$;

l \sx{T2};

m \sx[digits=3,value]{P_1};

n \sx{Z}
\begin{figure}\centering\sxgrafica[width=4cm]{ensayo/g1}\caption{Figura de \sx{V}}\end{figure}
\sxhoja{ensayo}
\sxtabla{t1}\par\sxtabla{f}
\[ \sx[ecuación]{f} \]
\newpage otra \newpage otra"""), encoding="utf-8")
    for code, errors, text in both(path, times=2):
        assert (code, errors) == (0, "")
        text = tight(text)
        for part in ("a (230 ± 2) V;", "b 230;", "c 2;", "d V;", "e (230,0 ± 2,0) V;", "f 230,0;", "g 1200 W;", "h 3;",
                     "i 5 kW;", "k (50 ± 1) Ω;", "m 1230;", "V = ("):
            assert tight(part) in text
        assert text.count("Tensión(230±2)V") >= 2 and text.count("Con0,4,2m,1234,6Wy5kW") >= 2
        assert text.count("Figurade(230±2)V") >= 2 and "TENSIÓN(230±2)V" in text       # el índice y el encabezado
    with ThreadPoolExecutor(2) as pool:      # el índice del PDF
        for engine, marks in zip(ENGINES, pool.map(lambda e: (tmp_path / f"d-{e}" / "d.out").read_text(encoding="latin-1"), ENGINES)):
            assert r"\0002\0003\0000" in marks, engine


@needs_latex
def test_errors_say_what_to_do(tmp_path):
    export_folder(save(tmp_path / "hojas", motor=MOTOR, ensayo=FIT))
    cases = {r"\sx{V}": r"Pon antes \sxhoja{motor}", r"\sxhoja{no}": "ninguna hoja «no»", r"\sx{no/V}": "ninguna hoja «no»",
             r"\sx{motor/Q_1}": "«motor» no tiene «Q_1»", r"\sx{motor/β}": "«motor» no tiene «β»",
             r"\sx[u]{motor/N}": "no tiene incertidumbre", r"\sx[unidad]{motor/N}": "no tiene unidad",
             r"\sx[cifras=3]{motor/V}": "esas cifras", r"\sx[cifras=9]{motor/N}": "esas cifras", r"\sx[nada]{motor/N}": "opción «nada»",
             r"\sx[ecuacion]{motor/N}": "no es un ajuste", r"\sx{motor/primitiva}": "no es un número suelto",
             r"\sx{ensayo/V}": "V1 = V[0]", r"\sx{ensayo/f}": r"usa \sxtabla", r"\sx{ensayo/g1}": r"usa \sxgrafica",
             r"\sxtabla{motor/N}": "no es una tabla", r"\sxgrafica{motor/N}": "no es una gráfica",
             r"\input{hojas/sextant}": "está dos veces"}
    path = tmp_path / "d.tex"
    path.write_text(DOCUMENT % ("article", "hojas/sextant", "\n\n".join(cases)), encoding="utf-8")
    for code, errors, text in both(path):
        assert code != 0 and "Q_1??" in text
        for case, message in cases.items():
            assert message in errors, case
        assert len(re.findall("(?m)^!", errors)) == len(cases) + 1       # uno por caso, y dos hojas repetidas


@needs_latex
def test_the_plot_is_found_from_anywhere(tmp_path):
    folder = save(tmp_path / "trabajo" / "hojas", ensayo=FIT)
    export_folder(folder)
    (tmp_path / "trabajo" / "memoria").mkdir()
    body = r"\sxgrafica{ensayo/g1}"
    places = {tmp_path / "trabajo" / "encima.tex": "hojas/sextant", folder / "misma.tex": "sextant",
              tmp_path / "trabajo" / "memoria" / "otra.tex": "../hojas/sextant"}
    for path, where in places.items():
        path.write_text(DOCUMENT % ("article", where, body), encoding="utf-8")
        for code, errors, _ in both(path):
            assert (code, errors) == (0, ""), path.name

    # \input sin llaves no dice de qué carpeta sale: hay que indicarla una vez.
    path = tmp_path / "trabajo" / "raro.tex"
    lost = (DOCUMENT % ("article", "x", body)).replace(r"\input{x}", "\\makeatletter\\@@input hojas/sextant \\makeatother")
    path.write_text(lost, encoding="utf-8")
    for code, errors, text in both(path):
        assert code != 0 and r"\sxcarpeta{hojas}" in errors and "ensayo-g1.pdf" in errors and "??" in text
    path.write_text(lost.replace(r"\begin{document}", "\\sxcarpeta{hojas}\n\\begin{document}"), encoding="utf-8")
    for code, errors, _ in both(path):
        assert (code, errors) == (0, "")


# --- El informe de ejemplo ---

@pytest.mark.parametrize("folder, sheet, original", [
    (SPANISH / "hojas", "ley_de_ohm.sx", EXAMPLES / "ley_de_ohm.sx"),
    (ENGLISH / "sheets", "ohms_law.sx", EXAMPLES / "en" / "ohms_law.sx")])
def test_example_is_exported(folder, sheet, original):
    changed = [why for _, why in check_folder(folder)]        # con otra versión o en otro idioma sí es distinta
    assert all("otra versión" in why for why in changed)
    if folder.parent == SPANISH:
        assert CODE in (folder / "sextant.tex").read_text(encoding="utf-8")      # con las órdenes de ahora
    data = [[code for code, _ in map(split_comment, read_sheet(path)[0].splitlines()) if "±" in code] for path in (folder / sheet, original)]
    assert data[0] == data[1] and len(data[0]) == 2           # los mismos datos inventados
    assert re.search("INVENTADOS|MADE-UP", read_sheet(folder / sheet)[0])


@needs_latex
def test_changing_a_datum_changes_the_report(tmp_path):
    work = shutil.copytree(SPANISH, tmp_path / "informe")
    before = both(work / "informe.tex", times=2)
    sheet = work / "hojas" / "ley_de_ohm.sx"
    text = sheet.read_text(encoding="utf-8")
    sheet.write_text(text.replace("[1.01, 2.04, 2.97, 4.05, 4.98, 6.03]", "[2.02, 4.08, 5.94, 8.10, 9.96, 12.06]"), encoding="utf-8")
    assert not export_folder(work / "hojas").errors
    after = both(work / "informe.tex", times=2)
    old = ["bobina: (10,0 ± 0,1) Ω", "1,01 ± 0,01", "V = (10,0 ± 0,1) Ω · I"]
    new = ["bobina: (20,0 ± 0,3) Ω", "12,06 ±", "V = (20,0 ± 0,3) Ω · I"]
    for (code, errors, text), (new_code, new_errors, new_text) in zip(before, after):
        assert (code, errors, new_code, new_errors) == (0, "", 0, "")
        text, new_text = tight(text), tight(new_text)
        assert all(tight(part) in text for part in old) and not any(tight(part) in new_text for part in old)
        assert all(tight(part) in new_text for part in new), new_text


@needs_latex
def test_english_report(tmp_path):
    work = shutil.copytree(ENGLISH, tmp_path / "report")
    (work / "sheets" / "sextant.tex").unlink()
    (work / "sheets" / "ohms_law-line.pdf").unlink()
    result = subprocess.run([sys.executable, "-c", "from sextant.cli import app; app()", "report", "sheets"], cwd=work, timeout=120,
                            capture_output=True, text=True, encoding="utf-8",
                            env={**os.environ, "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8"})
    assert result.returncode == 0 and "Exported to" in result.stdout
    for code, errors, text in both(work / "report.tex", times=2):
        assert (code, errors) == (0, "") and "coil:(10.0±0.1)Ω" in tight(text)
    path = work / "report.tex"
    path.write_text(path.read_text(encoding="utf-8").replace(r"\sx{R_mean}", r"\sx{Q}"), encoding="utf-8")
    for code, errors, _ in both(path):
        assert code != 0 and "The sheet “ohms_law” has no “Q”" in errors


@needs_latex
@pytest.mark.parametrize("page, folder, sentence", [("docs/informe.md", "hojas", "La potencia es (1060 ± 30) W."),
                                                    ("docs/en/report.md", "sheets", "The power is (1060 ± 30) W.")])
def test_first_example_of_the_manual(tmp_path, page, folder, sentence):
    text = (EXAMPLES.parent / page).read_text(encoding="utf-8")
    sheet, document = (re.search(f"(?s)```{kind}\n(.*?)```", text)[1] for kind in ("text", "latex"))
    assert len(document.splitlines()) == 5
    assert not export_folder(save(tmp_path / folder, motor=sheet)).errors
    path = tmp_path / "d.tex"
    path.write_text(document, encoding="utf-8")
    for code, errors, text in both(path):
        assert (code, errors) == (0, "") and tight(sentence) in tight(text)
