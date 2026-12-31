"""Orbitales de un elemento, dibujados con puntos: donde hay más puntos es más probable
encontrar el electrón. Los dos colores son los dos signos de la función de onda.

Los puntos los calcula modules/elements.py; aquí solo se giran y se dibujan en braille.
"""

from functools import lru_cache
from math import cos, radians, sin

from rich.style import Style
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.screen import Screen
from textual.widgets import Static

from sextant.i18n import tr
from sextant.modules.elements import (
    LETTERS, ORBITALS, effective_charge, orbital_cloud, subshells,
)
from sextant.tui.key_bar import KeyFooter
from sextant.tui.theme import colors, rich_color

DOTS = [[0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]]     # puntos braille
TILT = 20               # grados: se mira un poco desde arriba
STEP, FRAME = 4, 0.1    # grados por imagen y segundos entre imágenes
SUPER = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
NOTE = tr("Más puntos = más probable encontrar ahí el electrón. Los dos colores, con + y −, "
        "son el signo de ψ. Es un orbital hidrogenoide con la carga efectiva de Slater: la forma y "
        "los nodos son exactos para un solo electrón; el tamaño aquí es aproximado.")


@lru_cache(maxsize=64)
def cloud(symbol: str, n: int, l: int, m: int, charge: float):
    """Puntos del orbital y el radio que encierra casi todos (guardados: girar es gratis)."""
    import numpy as np

    points, sign = orbital_cloud(n, l, m, charge)
    return points, sign, float(np.quantile(np.linalg.norm(points, axis=1), 0.985))


def draw(e, n: int, l: int, m: int, angle: float, width: int, height: int, palette) -> Text:
    """El orbital girado `angle` grados, en width × height caracteres."""
    import numpy as np

    points, sign, radius = cloud(e.symbol, n, l, m, effective_charge(e, n, l))
    a, b = radians(angle), radians(TILT)
    across = points[:, 0] * cos(a) - points[:, 1] * sin(a)
    away = points[:, 0] * sin(a) + points[:, 1] * cos(a)
    up = points[:, 2] * cos(b) + away * sin(b)
    scale = min(width * 2, height * 4) / 2 / radius
    x = np.floor(across * scale + width).astype(int)
    y = np.floor(height * 2 - up * scale).astype(int)
    seen = (x >= 0) & (x < width * 2) & (y >= 0) & (y < height * 4)
    # En un dibujo pequeño, menos puntos, para que no salga una mancha.
    seen &= np.arange(len(x)) < 5 * min(width, height * 2) ** 2
    x, y, sign = x[seen], y[seen], sign[seen]
    masks = np.zeros((height, width), int)
    np.bitwise_or.at(masks, (y // 4, x // 2), np.array(DOTS)[y % 4, x % 2])
    signs = np.zeros((height, width))
    np.add.at(signs, (y // 4, x // 2), sign)
    out = Text(no_wrap=True, end="")
    for row in range(height):
        for column in range(width):
            mask = int(masks[row, column])
            color = palette[0] if signs[row, column] >= 0 else palette[1]
            char = chr(0x2800 + mask) if mask else " "
            if mask.bit_count() > 2 and row % 3 == 1 and column % 6 == 3:      # el signo, también sin ver el color
                char = "+" if signs[row, column] >= 0 else "−"
            out.append(char,
                       Style(color=color, dim=mask.bit_count() < 2))
        out.append("\n" if row < height - 1 else "")
    return out


def orbital_name(n: int, l: int, m: int) -> str:
    return f"{n}{LETTERS[l]} {dict(ORBITALS[l])[m]}".strip()


def spins(l: int, count: int) -> list[str]:
    """Electrones de cada orbital con la regla de Hund: 3d⁶ → ↑↓ ↑ ↑ ↑ ↑"""
    size = 2 * l + 1
    return [("↑" if i < count else " ") + ("↓" if i < count - size else " ")
            for i in range(size)]


class OrbitalScreen(Screen):
    """El orbital en grande, girando, y a la derecha todas las subcapas con sus electrones."""

    DEFAULT_CSS = """
    OrbitalScreen { background: $background; }
    OrbitalScreen Horizontal { height: 1fr; }
    OrbitalScreen #orbital { width: 1fr; height: 100%; border: round $secondary; }
    OrbitalScreen #shells-box { width: 40; height: 100%; border: round $secondary; padding: 0 1; }
    """
    BINDINGS = [
        Binding("up", "shell(-1)", tr("Subcapa"), key_display="↑↓"),
        Binding("down", "shell(1)", show=False),
        Binding("left", "orbital(-1)", tr("Orbital"), key_display="←→"),
        Binding("right", "orbital(1)", show=False),
        Binding("space", "spin", tr("Girar/parar")),
        Binding("escape", "dismiss", tr("Volver")),
        Binding("tab", "dismiss", show=False),
    ]

    def __init__(self, element) -> None:
        super().__init__()
        self.element = element
        self.shells = subshells(element)
        self.chosen = len(self.shells) - 1      # la última que se llena
        self.which = 0                          # orbital dentro de la subcapa
        self.angle, self.turning = 30, True

    def compose(self) -> ComposeResult:
        with Horizontal():
            yield Static(id="orbital")
            with VerticalScroll(id="shells-box", can_focus=False):
                yield Static(id="shells")
        yield KeyFooter()

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show_all())
        self.call_after_refresh(self.show_all)
        self.set_interval(FRAME, self.turn)

    def on_resize(self) -> None:
        self.show_all()

    def on_key_footer_resized(self) -> None:
        self.on_resize()

    def turn(self) -> None:
        if self.turning and self.is_current:
            self.angle = (self.angle + STEP) % 360
            self.show_orbital()

    def show_all(self) -> None:
        self.show_orbital()
        self.show_shells()

    def show_orbital(self) -> None:
        box = self.query_one("#orbital", Static)
        width, height = box.content_size
        if width < 4 or height < 4:
            return
        n, l, _ = self.shells[self.chosen]
        m = ORBITALS[l][self.which][0]
        box.border_title = f"{self.element.symbol} · {self.element.name} · {orbital_name(n, l, m)}"
        palette = [rich_color(c) for c in colors(self.app)["series"]]
        box.update(draw(self.element, n, l, m, self.angle, width, height, palette))

    def show_shells(self) -> None:
        """Las subcapas en orden de llenado, con una casilla por orbital."""
        palette = colors(self.app)
        data, active, dim = (rich_color(palette[k]) for k in ("data", "active", "dim"))
        out = Text()
        for i, (n, l, count) in enumerate(self.shells):
            chosen = i == self.chosen
            out.append(f"{'▸' if chosen else ' '} {n}{LETTERS[l]}{str(count).translate(SUPER)}"
                       .ljust(8), active if chosen else data)
            for j, text in enumerate(spins(l, count)):
                here = chosen and j == self.which
                out.append(f"[{text}]", Style(color=active if here else dim, reverse=here))
            out.append("\n")
        n, l, _ = self.shells[self.chosen]
        out.append(tr("\n"
                      "Carga efectiva: {:.2f}\n", effective_charge(self.element, n, l)), data)
        out.append(tr("Nodos: {} radiales y {} angulares\n\n", n - l - 1, l), data)
        out.append(NOTE, dim)
        self.query_one("#shells", Static).update(out)

    def action_shell(self, step: int) -> None:
        self.chosen = (self.chosen + step) % len(self.shells)
        self.which = 0
        self.show_all()

    def action_orbital(self, step: int) -> None:
        self.which = (self.which + step) % len(ORBITALS[self.shells[self.chosen][1]])
        self.show_all()

    def action_spin(self) -> None:
        self.turning = not self.turning
