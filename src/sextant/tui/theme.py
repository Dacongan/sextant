"""Colores de la interfaz: los dos temas de Sextant, los colores del tema activo y el tema guardado.

Las pantallas no usan colores fijos: piden a colors(app) los del tema activo cada vez
que dibujan, así que con cualquier tema de Textual (también los ANSI, como ansi-dark)
el texto y las gráficas cambian con él. En sus estilos usan $secondary, $accent... y los de
css_colors(): $field, $on-accent...

En los dos temas de Sextant, todo texto tiene un contraste de 4,5 a 1 o más con su fondo, también el
tenue. Lo comprueba tests/test_contrast.py en las pantallas.
"""

from textual.app import App
from textual.color import Color
from textual.theme import BUILTIN_THEMES, Theme

from sextant.config import load_config, save_config

# Lo que significa cada color: data, el texto; active, lo activo y los títulos; dim, los bordes y el texto tenue;
# faint, las cuadrículas (nunca un texto); panel, el fondo del pie;
# marked, la fila marcada en una lista sin el foco. En series, un color por curva.

# El tema por defecto: gris claro sobre casi negro, sin blanco ni negro puros. Los colores de las series se
# distinguen entre sí y del texto también con daltonismo (protanopia, deuteranopia y tritanopia).
NEUTRAL = {"data": "#d4d4d4", "active": "#e4b448", "dim": "#a0a5ac", "faint": "#3a3f45", "error": "#f0716b",
           "background": "#101214", "panel": "#1a1d20", "marked": "#d4d4d4",
           "series": ["#649ce8", "#e4b448", "#5fcb98", "#f7ff8f", "#be69a7"]}
# El de siempre, de terminal clásica: datos en verde fósforo.
GREEN = {"data": "#33ff66", "active": "#ffb000", "dim": "#869c86", "faint": "#2d462d", "error": "#ff5555",
         "background": "#000000", "panel": "#0a0f0a", "marked": "#ffb000",
         "series": ["#33ff66", "#ffb000", "#00d7ff", "#ff5fd7", "#ffffff"]}
PALETTES = {"sextant": NEUTRAL, "sextant-verde": GREEN}
DEFAULT = "sextant"

# Tercera y siguientes series con los demás temas (las dos primeras son datos y activo).
EXTRA_SERIES = ["#00d7ff", "#ff5fd7"]
EXTRA_SERIES_ANSI = ["ansi_cyan", "ansi_magenta"]

# El barco en 3D (RGB): sus colores son los de sus materiales, iguales con cualquier tema.
SHIP = {"steel": (188, 197, 206), "antifouling": (178, 66, 50), "deck": (112, 122, 126),
        "water": (24, 92, 148), "crest": (120, 186, 214)}
SHIP_LINES = {"form": 0x38424A, "edge": 0xE8ECEF, "foam": 0x9BE8FF}   # foam: donde el agua toca el casco


def sextant_theme(name: str) -> Theme:
    """El tema de Textual con los colores de PALETTES[name]."""
    c = PALETTES[name]
    return Theme(name=name, primary=c["data"], secondary=c["dim"], accent=c["active"], error=c["error"],
                 foreground=c["data"], background=c["background"], surface=c["background"], panel=c["panel"], dark=True,
                 variables={"text-muted": c["dim"], "text-disabled": c["dim"], "field-empty": c["dim"], "hint": c["dim"],
                            "marked": c["marked"], "block-cursor-blurred-background": c["data"] + " 18%",
                            "field": c["dim"] + " 20%", "field-active": c["active"] + " 20%",
                            "input-selection-background": c["data"] + " 25%", "input-selection-foreground": c["data"],
                            # La marca de una casilla sin marcar no se ve: así no depende solo del color.
                            "panel-darken-2": c["panel"],
                            # Textual los saca oscureciendo el fondo, y casi negro acaba en negro puro.
                            **dict.fromkeys(["surface-darken-1", "scrollbar-background", "scrollbar-background-hover",
                                             "scrollbar-background-active", "scrollbar-corner-color"], c["background"])})


def mix(background: str, color: str, amount: float) -> str:
    """El color mezclado con el fondo: 0.2 es un 20 % del color."""
    return Color.parse(background).blend(Color.parse(color), amount).hex


def theme_names() -> list[str]:
    """Temas que se pueden elegir: los dos de Sextant y los que trae Textual."""
    return [*PALETTES, *sorted(BUILTIN_THEMES)]


def is_ansi(color: str) -> bool:
    """¿Es un color ANSI con nombre (ansi_blue, ansi_default...)?"""
    return color.startswith("ansi_")


def colors(app) -> dict:
    """Colores del tema activo: data, active, dim, faint, error, background y series."""
    if app.theme in PALETTES:
        return PALETTES[app.theme]
    variables = app.theme_variables or app.get_css_variables()
    data, background = variables["foreground"], variables["background"]
    if is_ansi(data) or is_ansi(background):
        dim = faint = "ansi_bright_black"
        extra = EXTRA_SERIES_ANSI
    else:
        # Texto tenue: el color del texto mezclado con el fondo.
        dim, faint = mix(background, data, 0.45), mix(background, data, 0.25)
        extra = EXTRA_SERIES
    active, error = variables["accent"], variables["error"]
    return {"data": data, "active": active, "dim": dim, "faint": faint, "error": error,
            "background": background, "series": [data, active, *extra, error]}


def css_colors(variables: dict[str, str]) -> dict[str, str]:
    """Los colores de los estilos que no trae Textual, a partir de los del tema: $field...

    field es el fondo de una casilla, y field-active, el de la que tiene el foco; marked, la fila marcada en una
    lista sin el foco; on-accent, el texto que va encima de $accent; hint, la ayuda de un editor vacío.
    """
    background, text, accent = variables["background"], variables["foreground"], variables["accent"]
    if is_ansi(text) or is_ansi(background):
        # Los temas ANSI usan los colores de la terminal, que no se pueden mezclar con el fondo.
        return {"field": "ansi_bright_black", "field-text": "ansi_bright_white", "field-empty": "ansi_bright_white",
                "field-active": accent, "field-active-text": "ansi_black",
                "marked": "ansi_bright_white", "on-accent": "ansi_black",
                "hint": variables["text"] + " 40%"}
    return {"field": variables["secondary"] + " 30%", "field-text": text, "field-empty": text + " 50%",
            "field-active": accent + " 30%", "field-active-text": text,
            "marked": accent, "on-accent": background, "hint": variables["text"] + " 40%"}


class ThemedApp(App):
    """Una app con los temas de Sextant. El suyo: el de --theme (solo esta vez), si no el guardado y si no, DEFAULT."""

    def __init__(self, theme: str | None = None) -> None:
        super().__init__()
        for name in PALETTES:
            self.register_theme(sextant_theme(name))
        self.saved_theme = theme or load_theme() or DEFAULT
        self.theme = self.saved_theme

    def get_css_variables(self) -> dict[str, str]:
        variables = super().get_css_variables()
        return css_colors(variables) | variables      # mandan los del tema, si los trae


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
