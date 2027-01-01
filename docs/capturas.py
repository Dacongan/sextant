"""Regenera las capturas del README a partir de la app real.

Uso, desde la raíz del repo y con el entorno activado:

    python docs/capturas.py               # en español, en docs/capturas/
    python docs/capturas.py --lang en     # en inglés, en docs/en/screenshots/

Son los SVG de cada pantalla (la Hoja, el menú Ctrl+F, Termodinámica,
Psicrometría, una viga, el círculo de Mohr, un diagrama de Ashby y la tabla periódica). Textual dibuja la interfaz tal
cual se ve en la terminal, con sus colores. El informe de ejemplo se compila con pdflatex y
se pasa a SVG con pdftocairo, de Poppler; el pórtico de ejemplo, igual.
"""

import asyncio
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

if "--lang" not in sys.argv:
    os.environ["SEXTANT_LANG"] = "es"     # antes de importar sextant, que elige el idioma al cargarse

from textual.widgets import Input, RadioButton, Select

from sextant import config
from sextant.circuits import Branch, Circuit, Device
from sextant.i18n import language
from sextant.names import ENGLISH_NAMES
from sextant.structure_file import read_structure
from sextant.structure_latex import structure_latex
from sextant.tui.app import SextantApp

ENGLISH = language() == "en"      # sextant.i18n lee el --lang de la línea de comandos
FOLDER = Path(__file__).parent / ("en/screenshots" if ENGLISH else "capturas")
SIZE = (150, 42)


def fill(app, values: dict[str, str]) -> None:
    """Escribe en varias casillas a la vez: {"#prop1": "P=10 bar", ...}."""
    for selector, text in values.items():
        app.screen.query_one(selector, Input).value = text


# Los comentarios y nombres de las hojas de abajo, en inglés.
WORDS = {
    "Turbina de vapor": "Steam turbine", "entrada": "inlet",
    "salida, saturado": "outlet, saturated", "potencia ideal": "ideal power",
    "caudal para 3 MW": "flow for 3 MW", "Alterna": "Alternating current",
    "Turbina: ¿a qué presión sale para dar 3 MW?": "Turbine: what exit pressure gives 3 MW?",
    "Circuito en alterna: corrientes de malla": "AC circuit: mesh currents",
}


def translate(sheet: str) -> str:
    """La hoja en el idioma de la captura: comentarios y nombres de función."""
    if ENGLISH:
        for spanish, english in WORDS.items():
            sheet = sheet.replace(spanish, english)
        for english, spanish in ENGLISH_NAMES.items():
            sheet = sheet.replace(f"{spanish}(", f"{english}(")
    return sheet


SHEET = """\
"Turbina de vapor"
P1 = 10 [bar]
T1 = 300 [C]
e1 = estado('Water', P=P1, T=T1)   "entrada"
s2 = sat('Water', P=0.1 [bar])     "salida, saturado"
x2 = (e1.s - s2.liquid.s)/(s2.vapor.s - s2.liquid.s)
h2 = s2.liquid.h + x2*(s2.vapor.h - s2.liquid.h)
m = 2.5 [kg/s]
W = m*(e1.h - h2) [kW]   // potencia ideal
3 [MW] = m_3*(e1.h - h2)   "caudal para 3 MW"

"Alterna"
Z = par(10, 5j, -8j)
I = 230/Z
solve(x^2 - 2*x - 4, x)
plot(sin(x), cos(x), (x, 0, 2*pi))
"""


async def sheet(pilot) -> None:
    editor = pilot.app.query_one("SheetTab TextArea")
    editor.load_text(translate(SHEET))
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    editor.move_cursor((3, 0))   # la línea de e1: su tabla completa sale abajo


SYSTEM = """\
"Turbina: ¿a qué presión sale para dar 3 MW?"
3 [MW] = m*(h1 - h2)
h2 = estado('Water', P=P2, s=s1).h
h1 = estado('Water', P=P1, T=T1).h
s1 = estado('Water', P=P1, T=T1).s
m = 4 [kg/s]
P1 = 10 [bar]
T1 = 300 [C]
P2 ~ 1 [bar]
0.01 [bar] <= P2 <= 10 [bar]
P2 [kPa]

"Circuito en alterna: corrientes de malla"
V = 230 [V]
(10 + 5j) [ohm]*I1 + 4 [ohm]*(I1 - I2) = V
0 [V] = -8j [ohm]*I2 - 4 [ohm]*(I1 - I2)
"""


async def system(pilot) -> None:
    editor = pilot.app.query_one("SheetTab TextArea")
    editor.load_text(translate(SYSTEM))
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    await pilot.press("ctrl+r")   # resuelve la hoja como sistema
    await pilot.app.workers.wait_for_complete()
    editor.move_cursor((1, 0))    # la ecuación de los 3 MW: su bloque y la tabla abajo


async def thermo_water(pilot) -> None:
    tab = pilot.app.screen.query_one("ThermoView")
    for p1, p2 in [("P=2 bar", "x=1"), ("P=10 bar", "T=180 C"), ("P=10 bar", "T=300 C")]:
        fill(pilot.app, {"#prop1": p1, "#prop2": p2})
        tab.calculate()


async def thermo_r134a(pilot) -> None:
    tab = pilot.app.screen.query_one("ThermoView")
    fill(pilot.app, {"#fluid": "R134a", "#prop1": "T=-10 C", "#prop2": ""})
    tab.calculate()
    pilot.app.screen.query(RadioButton)[1].value = True   # diagrama p-h


async def psychro(pilot) -> None:
    tab = pilot.app.screen.query_one("PsychroView")
    for a, b in [("T=32", "HR=60"), ("T=14", "HR=100"), ("T=19", "W=12 g/kg"), ("T=26", "W=12 g/kg")]:
        fill(pilot.app, {"#air1": a, "#air2": b})
        tab.calculate()


async def menu(pilot) -> None:
    editor = pilot.app.query_one("SheetTab TextArea")
    editor.load_text(translate(MENU_SHEET))
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    editor.move_cursor((2, 0))
    await pilot.press("ctrl+f")   # Termodinámica → estado, el primero del menú
    await pilot.pause()
    form = pilot.app.screen.query_one("ThermoForm")
    form.query_one("#form-output").value = "h"
    first, second = form.query(".value").results(Input)
    first.value, second.value = "P1", "300"
    first.focus()
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()


MENU_SHEET = """\
"Turbina de vapor"
P1 = 10 [bar]
m = 2.5 [kg/s]
"""


async def ashby(pilot) -> None:
    editor = pilot.app.query_one("SheetTab TextArea")
    editor.load_text("ashby('E-rho', 'E^0.5/rho')")
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    await pilot.press("ctrl+g")   # la gráfica, en grande
    await pilot.app.workers.wait_for_complete()


async def example_plot(pilot, spanish: str, english: str) -> None:
    """La gráfica de una hoja de examples/, en grande."""
    name = Path("en", english) if ENGLISH else Path(spanish)
    text = (Path(__file__).parent.parent / "examples" / name).read_text(encoding="utf-8")
    editor = pilot.app.query_one("SheetTab TextArea")
    editor.load_text(text)
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    editor.move_cursor((next(n for n, line in enumerate(text.splitlines()) if line.startswith("plot(")), 0))
    await pilot.press("ctrl+g")
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()


async def beam(pilot) -> None:
    await example_plot(pilot, "vigas.sx", "beams.sx")


def page_lines(page: str) -> list[str]:
    """Las líneas de la hoja de una página: sus bloques ```sx, uno detrás de otro, sin los resultados."""
    text = (Path(__file__).parent / ("en" if ENGLISH else "") / page).read_text(encoding="utf-8")
    blocks = re.findall(r"(?ms)^```sx\n(.*?)^```$", text)
    return [line.split("//")[0].rstrip() for line in "".join(blocks).splitlines()]


async def page_sheet(pilot, page: str, start: str, plot: bool = True) -> None:
    """La hoja de una página, con el cursor en la línea que empieza así y, si es una gráfica, en grande."""
    lines = page_lines(page)
    editor = pilot.app.query_one("SheetTab TextArea")
    editor.load_text("\n".join(lines))
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    editor.move_cursor((next(n for n, line in enumerate(lines) if line.startswith(start)), 0))
    if plot:
        await pilot.press("ctrl+g")
        await pilot.pause(0.5)
        await pilot.app.workers.wait_for_complete()


async def first_steps(pilot) -> None:
    await page_sheet(pilot, "first-steps.md" if ENGLISH else "primeros-pasos.md", "Q =", plot=False)


async def rankine_page(pilot) -> None:
    await page_sheet(pilot, "tutorial-rankine.md", "diagram")


async def beam_page(pilot) -> None:
    await page_sheet(pilot, "tutorial-beam.md" if ENGLISH else "tutorial-viga.md", "plot(")


async def lab_page(pilot) -> None:
    await page_sheet(pilot, "tutorial-lab.md" if ENGLISH else "tutorial-laboratorio.md", "line =" if ENGLISH else "recta =")


async def mohr(pilot) -> None:
    await example_plot(pilot, "tensiones.sx", "stresses.sx")


async def materials(pilot) -> None:
    pilot.app.open_tool("materials")
    await pilot.pause()
    await pilot.press(*"7075")
    await pilot.pause()


async def filters(pilot) -> None:
    pilot.app.open_tool("materials")
    await pilot.pause()
    await pilot.press("ctrl+f")
    await pilot.pause()
    await pilot.press(*"200", "tab", *"1.5")
    pilot.app.screen.query_one("#f-sea", Select).value = "sea>=3"   # buena o mejor
    await pilot.pause()


async def elements(pilot) -> None:
    pilot.app.open_tool("elements")
    await pilot.pause()
    await pilot.press("f", "e")   # el hierro


async def orbitals(pilot) -> None:
    await elements(pilot)
    await pilot.press("tab")
    await pilot.pause()
    await pilot.press("space")    # parado, para que la captura salga siempre igual
    pilot.app.screen.angle = 30
    pilot.app.screen.show_all()


async def circuits(pilot) -> None:
    screen = pilot.app.screen
    screen.circuit = screen.saved = Circuit([
        Branch("voltage source", (0, 0), (0, 3), "V_1", "12 [V]"),
        Branch("resistor", (0, 3), (4, 3), "R_1", "10 [Ω]", "U_1", "I_1"),
        Branch("resistor", (4, 3), (4, 0), "R_2", "22 [Ω]"),
        Branch("resistor", (4, 3), (6.598076211, 4.5), "R_3", "47 [Ω]", label="name"),    # a 30°
        Branch("wire", (6.598076211, 4.5), (8, 4.5)),
        Branch("current source", (8, 0), (8, 4.5), "I_2", "2 [A]", label_reversed=True),
        Branch("wire", (0, 0), (4, 0)),
        Branch("wire", (4, 0), (8, 0)),
        Device("ground", (4, 0)),
    ])
    await pilot.press("f", "tab", "tab")    # la primera resistencia, en ámbar y con sus propiedades


async def circuit_results(pilot) -> None:
    await circuits(pilot)
    await pilot.press("ctrl+r")
    await pilot.pause(1)
    await pilot.press("d")    # las tensiones, sobre el dibujo


async def structures(pilot) -> None:
    screen = pilot.app.screen
    examples = Path(__file__).parent.parent / "examples"
    screen.drawing = screen.saved = read_structure(examples / ("en/frame.sxe" if ENGLISH else "portico.sxe"))
    screen.choose({next(k for k, e in enumerate(screen.drawing.elements) if e.kind == "distributed load")})
    await pilot.press("f")        # entera, con una carga en ámbar y sus propiedades


# (nombre del archivo en español y en inglés, herramienta con la que se abre, pasos)
CAPTURES = [
    ("hoja", "sheet", "", sheet),
    ("sistemas", "systems", "", system),
    ("menu", "menu", "", menu),
    ("termo", "thermo", "thermo", thermo_water),
    ("termo-r134a", "thermo-r134a", "thermo", thermo_r134a),
    ("psicro", "psychro", "psychro", psychro),
    ("ashby", "ashby", "", ashby),
    ("viga", "beam", "", beam),
    ("mohr", "mohr", "", mohr),
    ("materiales", "materials", "", materials),
    ("filtros", "filters", "", filters),
    ("tabla-periodica", "periodic-table", "", elements),
    ("orbitales", "orbitals", "", orbitals),
    ("circuitos", "circuits", "circuits", circuits),
    ("circuitos-resultados", "circuit-results", "circuits", circuit_results),
    ("estructuras", "structures", "structures", structures),
    ("primeros-pasos", "first-steps", "", first_steps),
    ("tutorial-rankine", "tutorial-rankine", "", rankine_page),
    ("tutorial-viga", "tutorial-beam", "", beam_page),
    ("tutorial-laboratorio", "tutorial-lab", "", lab_page),
]


async def capture(name: str, tool: str, steps) -> None:
    app = SextantApp(tool, theme="sextant")   # siempre el de por defecto, no el de tu config
    async with app.run_test(size=SIZE) as pilot:
        await pilot.pause()
        await steps(pilot)
        await pilot.pause(0.5)
        app.save_screenshot(f"{name}.svg", path=str(FOLDER))
    print(FOLDER / f"{name}.svg")


# Los trozos del informe de ejemplo: (archivo en español y en inglés, página, x, y, ancho y alto en puntos).
REPORT = [("informe", "report", 1, 45, 88, 505, 615), ("informe-grafica", "report-plot", 2, 105, 280, 385, 280)]


def compiled(work: Path, name: str, pieces: list[tuple]) -> None:
    """Compila name.tex y guarda en SVG los trozos que se piden de sus páginas."""
    for _ in range(2):     # dos veces, por las referencias
        subprocess.run(["pdflatex", "-no-shell-escape", "-interaction=batchmode", "-halt-on-error", f"{name}.tex"],
                       cwd=work, check=True, stdout=subprocess.DEVNULL)
    for spanish, english, page, x, y, width, height in pieces:
        drawn = work / "pagina.svg"
        subprocess.run(["pdftocairo", "-svg", "-f", str(page), "-l", str(page), f"{name}.pdf", drawn.name],
                       cwd=work, check=True)
        head, body = drawn.read_text(encoding="utf-8").split("viewBox=", 1)
        head = head[:head.rindex("width=")]
        sheet = f'<rect x="{x}" y="{y}" width="{width}" height="{height}" fill="white"/>'
        target = FOLDER / f"{english if ENGLISH else spanish}.svg"
        target.write_text(f'{head}width="{width}" height="{height}" viewBox="{x} {y} {width} {height}">\n{sheet}'
                          + body.split(">", 1)[1], encoding="utf-8")
        print(target)


def report() -> None:
    """El informe de ejemplo, compilado como está en examples/, sin los márgenes de la página."""
    source = Path(__file__).parent.parent / "examples" / ("en/report" if ENGLISH else "informe")
    with tempfile.TemporaryDirectory() as folder:
        work = shutil.copytree(source, Path(folder) / "informe")
        compiled(work, "report" if ENGLISH else "informe", REPORT)


def report_page() -> None:
    """El documento del tutorial del informe, con su hoja exportada por Sextant."""
    page = "tutorial-report.md" if ENGLISH else "tutorial-informe.md"
    sheets, sheet = ("sheets", "spring.sx") if ENGLISH else ("hojas", "muelle.sx")
    text = (Path(__file__).parent / ("en" if ENGLISH else "") / page).read_text(encoding="utf-8")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / sheets).mkdir()
        (work / sheets / sheet).write_text("\n".join(page_lines(page)) + "\n", encoding="utf-8")
        (work / "informe.tex").write_text(re.search(r"(?ms)^```latex\n(.*?)^```$", text)[1], encoding="utf-8")
        subprocess.run(["sextant", "--lang", language(), "report", sheets],
                       cwd=work, check=True)
        compiled(work, "informe", [("tutorial-informe", "tutorial-report", 1, 115, 110, 380, 440)])


def frame_page() -> None:
    """El pórtico de la captura del editor, en el PDF."""
    with tempfile.TemporaryDirectory() as folder:
        source = Path(__file__).parent.parent / "examples" / ("en/frame.sxe" if ENGLISH else "portico.sxe")
        (Path(folder) / "portico.tex").write_text(structure_latex(read_structure(source), document=True), encoding="utf-8")
        compiled(Path(folder), "portico", [("estructuras-pdf", "structures-pdf", 1, 0, 0, 346, 397)])


async def main() -> None:
    FOLDER.mkdir(exist_ok=True)
    report()
    report_page()
    frame_page()
    # Configuración temporal: ni ofrece tus hojas sin guardar ni deja copias de las de ejemplo.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        config.CONFIG = Path(folder) / "config.json"
        for spanish, english, tool, steps in CAPTURES:
            await capture(english if ENGLISH else spanish, tool, steps)


if __name__ == "__main__":
    asyncio.run(main())
