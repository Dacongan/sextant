"""Colores de la interfaz: el tema Sextant, los colores del tema activo y el tema guardado.

Las pantallas no usan colores fijos: piden a colors(app) los del tema activo cada vez
que dibujan, así que con cualquier tema de Textual (también los ANSI, como ansi-dark)
el texto y las gráficas cambian con él.
"""

from textual.color import Color
from textual.theme import BUILTIN_THEMES, Theme

from sextant.config import load_config, save_config

# Tema por defecto: terminal "hacker".
GREEN = "#33ff66"   # datos
AMBER = "#ffb000"   # punto activo, títulos
GREY = "#5f6f5f"    # ejes, bordes, texto tenue
RED = "#ff5555"     # errores

SEXTANT = Theme(
    name="sextant",
    primary=GREEN,
    secondary=GREY,
    accent=AMBER,
    error=RED,
    foreground=GREEN,
    background="#000000",
    surface="#000000",
    panel="#0a0f0a",
    dark=True,
)

# Tercera y siguientes series de las gráficas (las dos primeras son datos y activo).
EXTRA_SERIES = ["#00d7ff", "#ff5fd7"]
EXTRA_SERIES_ANSI = ["ansi_cyan", "ansi_magenta"]


def theme_names() -> list[str]:
    """Temas que se pueden elegir: sextant y los que trae Textual."""
    return [SEXTANT.name, *sorted(BUILTIN_THEMES)]


def is_ansi(color: str) -> bool:
    """¿Es un color ANSI con nombre (ansi_blue, ansi_default...)?"""
    return color.startswith("ansi_")


def colors(app) -> dict:
    """Colores del tema activo: data, active, dim, faint, error, background y series."""
    if app.theme == SEXTANT.name:
        return {"data": GREEN, "active": AMBER, "dim": GREY, "faint": "#2d462d",
                "error": RED, "background": "#000000",
                "series": [GREEN, AMBER, *EXTRA_SERIES, "#ffffff"]}
    variables = app.theme_variables or app.get_css_variables()
    data, background = variables["foreground"], variables["background"]
    if is_ansi(data) or is_ansi(background):
        dim = faint = "ansi_bright_black"
        extra = EXTRA_SERIES_ANSI
    else:
        # Texto tenue: el color del texto mezclado con el fondo.
        dim = Color.parse(background).blend(Color.parse(data), 0.45).hex
        faint = Color.parse(background).blend(Color.parse(data), 0.25).hex
        extra = EXTRA_SERIES
    active, error = variables["accent"], variables["error"]
    return {"data": data, "active": active, "dim": dim, "faint": faint, "error": error,
            "background": background, "series": [data, active, *extra, error]}


def rich_color(color: str) -> str:
    """Color para Rich: "#33ff66" tal cual; "ansi_blue" → "color(4)"; "ansi_default" → "default"."""
    if not is_ansi(color):
        return color
    code = Color.parse(color).ansi
    return "default" if code == -1 else f"color({code})"


def plotext_color(color: str):
    """Color para plotext: "#33ff66" → (51, 255, 102); "ansi_blue" → 4; "ansi_default" → "default"."""
    if is_ansi(color):
        code = Color.parse(color).ansi
        return "default" if code == -1 else code
    return Color.parse(color).rgb


def load_theme() -> str | None:
    """Tema guardado en ~/.config/sextant/config.json; None si falta, está mal o no existe."""
    name = load_config().get("theme")
    return name if name in theme_names() else None


def save_theme(name: str) -> None:
    """Guarda el tema elegido, sin tocar el resto de la configuración."""
    save_config("theme", name)

def text_colors(app) -> dict[str, str]:
    """Los colores de colors(app) en el formato de Rich, para el texto de las pantallas."""
    return {role: rich_color(color) for role, color in colors(app).items() if role != "series"}


def plot_colors(app) -> dict:
    """Los colores de colors(app) en el formato de plotext, para las gráficas de las pantallas."""
    palette = colors(app)
    result = {role: plotext_color(color) for role, color in palette.items() if role != "series"}
    result["series"] = [plotext_color(color) for color in palette["series"]]
    return result


def cell_tones(app) -> tuple[dict, tuple]:
    """Los colores como los quiere ship_render (un entero RGB), y la paleta de los que son ANSI."""
    theme, palette = colors(app), []

    def tone(color):
        if is_ansi(color):
            palette.append(rich_color(color))
            return -1 - len(palette)
        r, g, b = Color.parse(color).rgb
        return r << 16 | g << 8 | b

    tones = {role: tone(theme[role]) for role in ("data", "active", "dim", "faint", "error")}
    tones.update({i: tone(color) for i, color in enumerate(theme["series"])})
    return tones, tuple(palette)


def plotext_theme(app) -> str:
    """Tema de los PlotextPlot: "auto" sigue al de la app; con los ANSI, "clear".

    textual-plotext pasa los colores del tema a RGB, y ansi_default da negro: el fondo y
    los ejes saldrían negros. "clear" deja fondo, ejes y marcas con los de la terminal.
    """
    return "clear" if is_ansi(colors(app)["background"]) else "auto"
