"""Regenera las capturas del README a partir de la app real.

Uso, desde la raíz del repo y con el entorno activado:

    python docs/capturas.py

Guarda un SVG por pestaña en docs/capturas/. Textual dibuja la interfaz tal
cual se ve en la terminal, con sus colores.
"""

import asyncio
from pathlib import Path

from textual.widgets import Input, RadioButton

from sextant.modules import phasors
from sextant.tui.app import SextantApp
from sextant.tui.module_tab import FunctionForm

FOLDER = Path(__file__).parent / "capturas"
SIZE = (150, 42)


def fill(app, values: dict[str, str]) -> None:
    """Escribe en varias casillas a la vez: {"#prop1": "P=10 bar", ...}."""
    for selector, text in values.items():
        app.query_one(selector, Input).value = text


async def calc(pilot) -> None:
    box = pilot.app.query_one("CalcTab Input", Input)
    for expr in ["(3+4j)*(2-1j)", "par(10, 5j, -8j)", "solve(x^2 - 2*x - 4, x)",
                 "h1 = agua(P=10, T=300).h", "h1 - sat(P=10).liquid.h",
                 'aire(T=30, HR=50).Twb']:
        box.value = expr
        await pilot.press("enter")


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


CAPTURES = [
    ("calc", "calc", calc),
    ("complejos", "calc", phasor_forms),
    ("termo", "thermo", thermo_water),
    ("termo-r134a", "thermo", thermo_r134a),
    ("psicro", "psychro", psychro),
]


async def capture(name: str, tab: str, steps) -> None:
    app = SextantApp(tab=tab)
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
