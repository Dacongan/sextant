"""Regenera las capturas del README a partir de la app real.

Uso, desde la raíz del repo y con el entorno activado:

    python docs/capturas.py

Guarda un SVG por pestaña en docs/capturas/. Textual dibuja la interfaz tal
cual se ve en la terminal, con sus colores.
"""

import asyncio
from pathlib import Path

from textual.widgets import Input, RadioButton

from sextant.modules import naval, phasors, stats
from sextant.tui.app import SextantApp
from sextant.tui.module_tab import FunctionForm

FOLDER = Path(__file__).parent / "capturas"
SIZE = (150, 42)


def fill(app, values: dict[str, str]) -> None:
    """Escribe en varias casillas a la vez: {"#prop1": "P=10 bar", ...}."""
    for selector, text in values.items():
        app.query_one(selector, Input).value = text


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
    editor.load_text(SHEET)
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
    editor.load_text(SYSTEM)
    await pilot.pause(0.5)
    await pilot.app.workers.wait_for_complete()
    await pilot.press("ctrl+r")   # resuelve la hoja como sistema
    await pilot.app.workers.wait_for_complete()
    editor.move_cursor((1, 0))    # la ecuación de los 3 MW: su bloque y la tabla abajo


async def phasor_forms(pilot) -> None:
    await pilot.press("escape", "2", "enter")
    for form in pilot.app.query(FunctionForm):
        boxes = list(form.query(Input))
        values = {phasors.polar: ["3+4j"], phasors.rect: ["10", "-30"],
                  phasors.par: ["10, 5j, -8j"], phasors.power: ["230", "5-2j"],
                  phasors.roots: ["-8", "3"]}.get(form.func)
        if values:
            for box, text in zip(boxes, values):
                box.value = text
            form.calculate()


async def thermo_water(pilot) -> None:
    tab = pilot.app.query_one("ThermoTab")
    for p1, p2 in [("P=2 bar", "x=1"), ("P=10 bar", "T=180 C"), ("P=10 bar", "T=300 C")]:
        fill(pilot.app, {"#prop1": p1, "#prop2": p2})
        tab.calculate()


async def thermo_r134a(pilot) -> None:
    tab = pilot.app.query_one("ThermoTab")
    fill(pilot.app, {"#fluid": "R134a", "#prop1": "T=-10 C", "#prop2": ""})
    tab.calculate()
    pilot.app.query(RadioButton)[1].value = True   # diagrama p-h


async def psychro(pilot) -> None:
    tab = pilot.app.query_one("PsychroTab")
    for a, b in [("T=32", "HR=60"), ("T=14", "HR=100"), ("T=19", "W=12 g/kg"), ("T=26", "W=12 g/kg")]:
        fill(pilot.app, {"#air1": a, "#air2": b})
        tab.calculate()


async def stats_forms(pilot) -> None:
    for form in pilot.app.query(FunctionForm):
        if form.func is stats.fit_linear:
            form.query_one(Input).value = "[1 2.1; 2 3.9; 3 6.2; 4 7.8; 5 9.9]"
            form.calculate()
            await pilot.pause(0.3)
            form.scroll_visible(animate=False, top=True)


# Cartilla de semimangas de un casco pequeño: 5 cuadernas (h = 10 m) × 3 flotaciones (h = 1 m).
OFFSETS = "[0 0.9 1.2; 0 2.4 3.0; 0 3.0 3.6; 0 2.6 3.2; 0 1.0 1.4]"


async def naval_forms(pilot) -> None:
    for form in pilot.app.query(FunctionForm):
        if form.func is naval.hydrostatics:
            boxes = list(form.query(Input))
            for box, text in zip(boxes, [OFFSETS, "10", "1"]):
                box.value = text
            form.calculate()
            await pilot.pause(0.3)
            form.scroll_visible(animate=False, top=True)


CAPTURES = [
    ("hoja", "hoja", sheet),
    ("sistemas", "hoja", system),
    ("complejos", "hoja", phasor_forms),
    ("termo", "thermo", thermo_water),
    ("termo-r134a", "thermo", thermo_r134a),
    ("psicro", "psychro", psychro),
    ("estadistica", "stats", stats_forms),
    ("naval", "naval", naval_forms),
]


async def capture(name: str, tab: str, steps) -> None:
    app = SextantApp(tab=tab, theme="sextant")   # siempre el de por defecto, no el de tu config
    async with app.run_test(size=SIZE) as pilot:
        await pilot.pause()
        await steps(pilot)
        await pilot.pause(0.5)
        app.save_screenshot(f"{name}.svg", path=str(FOLDER))
    print(f"docs/capturas/{name}.svg")


async def main() -> None:
    FOLDER.mkdir(exist_ok=True)
    for name, tab, steps in CAPTURES:
        await capture(name, tab, steps)


if __name__ == "__main__":
    asyncio.run(main())
