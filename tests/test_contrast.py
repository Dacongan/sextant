"""Que se lea todo: contraste de los textos, series que se distinguen y ningún color fijo en las pantallas."""

import asyncio
import re
from itertools import combinations
from pathlib import Path

import pytest
from rich.cells import cell_len
from textual.color import Color
from textual.widgets import Input, Select

import sextant.tui
from sextant.circuit_file import read_circuit
from sextant.modules import plot_format
from sextant.modules.plot import plot
from sextant.tui import theme
from sextant.tui.app import SextantApp

MINIMUM = 4.5       # WCAG 2.2, criterio 1.4.3 (AA): https://www.w3.org/TR/WCAG22/#contrast-minimum
EXAMPLES = Path(__file__).parent.parent / "examples"
THEMES = list(theme.PALETTES)


# --- Medidas ---

def linear(color) -> list[float]:
    """El color en RGB lineal, de 0 a 1."""
    rgb = [value / 255 for value in Color.parse(color).rgb]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in rgb]


def contrast(a, b) -> float:
    """Contraste entre dos colores según las WCAG: de 1 (iguales) a 21 (negro sobre blanco)."""
    light, dark = sorted((0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b in (linear(a), linear(b))), reverse=True)
    return (light + 0.05) / (dark + 0.05)


# Cómo ve los colores quien no tiene un tipo de cono, en RGB lineal: Machado, Oliveira y Fernandes (2009),
# «A Physiologically-based Model for Simulation of Color Vision Deficiency», con severidad 1.
SIGHTS = {
    "normal": [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    "protanopia": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deuteranopia": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritanopia": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def seen(color, sight: str) -> tuple[float, float, float]:
    """El color en OKLab (×100), donde la distancia entre dos se parece a cuánto se distinguen."""
    r, g, b = (min(max(sum(k * v for k, v in zip(row, linear(color))), 0), 1) for row in SIGHTS[sight])
    x, y, z = ((0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3),
               (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3),
               (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3))
    return (100 * (0.2104542553 * x + 0.7936177850 * y - 0.0040720468 * z),
            100 * (1.9779984951 * x - 2.4285922050 * y + 0.4505937099 * z),
            100 * (0.0259040371 * x + 0.7827717662 * y - 0.8086757660 * z))


def distance(a, b, sight: str) -> float:
    return sum((p - q) ** 2 for p, q in zip(seen(a, sight), seen(b, sight))) ** 0.5


def test_the_measures():
    assert contrast("#000000", "#ffffff") == pytest.approx(21)
    assert contrast("#5f6f5f", "#000000") == pytest.approx(3.93, abs=0.01)      # el gris de antes
    assert distance("#000000", "#ffffff", "normal") == pytest.approx(100, abs=0.01)
    # Un rojo y un verde que solo distingue quien ve bien los dos.
    assert distance("#c05050", "#7d7d20", "normal") > 2 * distance("#c05050", "#7d7d20", "deuteranopia")


# --- Los colores de los dos temas ---

@pytest.mark.parametrize("name", THEMES)
def test_every_text_color_can_be_read(name):
    c = theme.PALETTES[name]
    for role in ("data", "active", "dim", "error"):
        for background in ("background", "panel"):
            assert contrast(c[role], c[background]) >= MINIMUM, (role, background)
    for color in c["series"]:       # también nombran cosas: las letras de los bloques, los puntos del barco
        assert contrast(color, c["background"]) >= MINIMUM, color


def test_the_default_theme_has_no_pure_black_or_white():
    c = theme.NEUTRAL
    colors = [value for key, value in c.items() if key != "series"] + c["series"]
    assert not {"#000000", "#ffffff"} & set(colors)


def test_the_series_are_told_apart_also_by_the_color_blind():
    """Entre sí, del texto y de los errores, con los tres daltonismos. 8 es una diferencia clara; 15, si se ve bien.

    El verde conserva sus colores, donde la primera serie es el color del texto y el mínimo es 6: ahí ayuda el
    símbolo de cada curva.
    """
    for name, blind in (("sextant", 8), ("sextant-verde", 6)):
        c = theme.PALETTES[name]
        for sight in SIGHTS:
            minimum = 15 if sight == "normal" else blind
            for a, b in combinations(dict.fromkeys([c["data"], *c["series"]]), 2):
                assert distance(a, b, sight) >= minimum, (name, sight, a, b)
            assert min(distance(c["error"], c[role], sight) for role in ("data", "active")) >= minimum, (name, sight)
    assert theme.NEUTRAL["data"] not in theme.NEUTRAL["series"]


# --- El color nunca es la única pista ---

def drawn(p) -> tuple[list[str], list[str]]:
    """Los símbolos con los que se dibuja una gráfica sin colores, y los de su leyenda."""
    text = plot_format.format_result(p)
    legend = [m.group(1) for m in re.finditer(r"[│┤] (\S)\1 ", text)]
    return [m for m in plot_format.MARKERS if text.count(m) > 2], legend


def test_each_curve_has_its_own_symbol():
    from sympy import cos, exp, sin, symbols

    x, y = symbols("x y")
    symbols_drawn, legend = drawn(plot(sin(x), cos(x), x / 3, exp(-x), (x, 0, 6)))
    assert legend == plot_format.MARKERS[:4] and set(legend) <= set(symbols_drawn)
    symbols_drawn, legend = drawn(plot(x * y, 10 - x ** 2, (x, -3, 3), (y, -3, 3)))
    assert legend == plot_format.MARKERS[:2] and set(legend) <= set(symbols_drawn)
    # Una sola curva no necesita nada encima.
    assert drawn(plot(sin(x), (x, 0, 6)))[0] == []


def test_the_symbols_go_on_the_curve_and_not_on_top_of_each_other():
    xs = [0, 1, 2, float("nan"), 4]
    first, second = (plot_format._marks(xs, [2 * x for x in xs], i, 2) for i in (0, 1))
    assert len(first[0]) == plot_format.MARKS and not set(first[0]) & set(second[0])
    for places in (first, second):
        assert places[1] == pytest.approx([2 * x for x in places[0]])
    assert plot_format._marks([], [], 0, 2) == ([], [])


def test_the_sign_of_an_orbital_is_written():
    from sextant.modules.elements import element
    from sextant.tui.orbital_view import draw

    text = draw(element("Fe"), 3, 2, 0, 30, 60, 30, theme.NEUTRAL["series"]).plain
    assert text.count("+") > 3 and text.count("−") > 3
    assert "−" not in draw(element("H"), 1, 0, 0, 30, 60, 30, theme.NEUTRAL["series"]).plain


# --- Las pantallas ---

def test_no_fixed_colors_outside_the_theme():
    """Un color fijo no cambia con el tema: todos salen de theme.py."""
    names = "red|green|blue|yellow|cyan|magenta|white|black|gray|grey|orange"
    fixed = re.compile(rf"#[0-9a-fA-F]{{6}}\b|\b0x[0-9a-fA-F]{{6}}\b|\brgba?\(\d|\bansi_[a-z]+|"
                       rf"(?:color|background|border[a-z-]*): *(?:[a-z]+ )?(?:{names})\b|[\"'](?:bold |dim )?(?:bright_)?(?:{names})[\"']")
    for path in Path(sextant.tui.__file__).parent.glob("*.py"):
        if path.name != "theme.py":
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                assert not fixed.search(line), f"{path.name}:{number}: {line.strip()}"


async def write(pilot, text: str) -> None:
    pilot.app.query_one("SheetTab TextArea").load_text(text)
    await pilot.pause(0.4)
    await pilot.app.workers.wait_for_complete()
    await pilot.pause()


async def sheet(pilot):
    await write(pilot, '"Notas"\na = 230 ± 2 [V]\n1/0\nx +\nT ~ 300\n0 <= T <= 5\nT + a = 3 [V]\nv = [1, 2, 3]')


async def solved(pilot):
    await write(pilot, "x + y = 3\nx - y = 1")
    await pilot.press("ctrl+r")
    await pilot.app.workers.wait_for_complete()
    await pilot.pause()


async def drawing(pilot):
    await write(pilot, "plot(sin(x), cos(x), x/3, exp(-x), sin(2*x), (x, 0, 6))")
    await pilot.press("ctrl+g")


async def export(pilot):
    await drawing(pilot)
    await pilot.pause()
    await pilot.press("e")


async def tools(pilot):
    await pilot.press("ctrl+p", *"te")
    await pilot.pause(0.5)      # las busca por su cuenta


async def question(pilot):
    await write(pilot, "a = 1")
    await pilot.press("ctrl+q")


async def catalog(pilot):
    pilot.app.screen.query_one("#fluid").focus()
    await pilot.press("ctrl+l")


async def states(pilot):
    view = pilot.app.screen.query_one("ThermoView")
    for value in ("T=300 C", "T=180 C", "T=no"):
        view.query_one("#prop1", Input).value, view.query_one("#prop2", Input).value = "P=10 bar", value
        view.calculate()


async def material(pilot):
    await pilot.press(*"7075")


async def filters(pilot):
    await pilot.press("ctrl+f")
    await pilot.pause()
    await pilot.press(*"200")


async def circuit(pilot):
    pilot.app.screen.commit(read_circuit(EXAMPLES / "fasores.sxc"), {0})


async def results(pilot):
    await circuit(pilot)
    await pilot.press("ctrl+r")


def keys(*names):
    async def steps(pilot):
        await pilot.press(*names)
    return steps


# Pantalla → (herramienta con la que se abre, pasos para llegar a ella)
SCREENS = {
    "empty sheet": ("", keys()), "sheet": ("", sheet), "solved": ("", solved), "save": ("", keys("ctrl+s")),
    "menu": ("", keys("ctrl+f")), "tools": ("", tools), "question": ("", question),
    "plot": ("", drawing), "export": ("", export), "thermo": ("thermo", states), "catalog": ("thermo", catalog),
    "psychro": ("psychro", keys()), "materials": ("materials", material), "filters": ("materials", filters),
    "elements": ("elements", keys()), "orbital": ("elements", keys("tab")), "naval": ("naval", keys()),
    "lines plan": ("naval", keys("2")), "circuit": ("circuits", circuit), "circuit results": ("circuits", results),
}


def written(app):
    """Cada texto que se ve en la pantalla de delante: (texto, su color, su fondo)."""
    screen = app.screen
    regions = [widget.region for widget in screen.query("*")] if screen.is_modal else [screen.region]
    for y, strip in enumerate(screen._compositor.render_strips()):
        x = 0
        for text, style, *_ in strip:
            # Lo escrito del mismo color que el fondo está escondido a propósito, como la marca de una casilla vacía.
            if any(char.isalnum() for char in text) and any(region.contains(x, y) for region in regions):
                front, back = style.color.triplet.hex, style.bgcolor.triplet.hex
                if style.dim:
                    front = Color.parse(back).blend(Color.parse(front), 0.5).hex
                if front.lower() != back.lower():
                    yield (text.strip(), *((back, front) if style.reverse else (front, back)))
            x += cell_len(text)


async def unreadable(name: str, screen: str) -> tuple[int, set]:
    """Cuántos textos hay en la pantalla, con el foco en cada clase de casilla, y los que no llegan al mínimo."""
    tool, steps = SCREENS[screen]
    app, count, bad = SextantApp(tool, theme=name), 0, set()
    async with app.run_test(size=(150, 42)) as pilot:
        await pilot.pause()
        await steps(pilot)
        await pilot.pause(0.2)
        await app.workers.wait_for_complete()
        front = app.screen
        for box in [None, *{type(widget): widget for widget in front.focus_chain}.values()]:
            if box is not None:
                box.focus()
                if isinstance(box, Select):
                    box.expanded = True
                await pilot.pause()
                await pilot.pause()
            for text, color, background in written(app):
                count += 1
                if contrast(color, background) < MINIMUM:
                    bad.add((type(box).__name__, text, color, background, round(contrast(color, background), 2)))
            if isinstance(box, Select):
                box.expanded = False
        if hasattr(front, "drop_copy"):
            front.drop_copy()
    return count, bad


@pytest.mark.parametrize("screen", SCREENS)
@pytest.mark.parametrize("name", THEMES)
def test_every_text_on_screen_can_be_read(name, screen):
    count, bad = asyncio.run(unreadable(name, screen))
    assert count > 5 and not bad, bad
