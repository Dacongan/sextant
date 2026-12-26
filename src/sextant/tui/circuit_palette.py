"""La paleta del editor de circuitos: los elementos que se pueden poner, por grupos.

Con un clic, el elemento queda en la mano y se pone con otro clic en el dibujo. También se puede
arrastrar hasta él. Lo que pasa en el dibujo lo hace CircuitScreen (circuit_view.py).
"""

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import VerticalScroll
from textual.widgets import Static

from sextant.i18n import tr

# {grupo: {elemento de KINDS: (símbolo, nombre, tecla)}}
GROUPS = {
    tr("Conexiones"): {
        "wire": ("──────", tr("Cable"), "c"),
        "node": ("──●───", tr("Nudo"), "n"),
        "ground": ("──┤╎· ", tr("Tierra"), "t"),
        "terminal": ("─────○", tr("Terminal"), "T"),
    },
    tr("Pasivos"): {
        "resistor": ("─[  ]─", tr("Resistencia"), "r"),
        "impedance": ("─[  ]─", tr("Impedancia"), "z"),
        "capacitor": ("──┤├──", tr("Condensador"), "k"),
        "inductor": ("─∩∩∩∩─", tr("Bobina"), "h"),
    },
    tr("Fuentes"): {
        "voltage source": ("─(±)──", tr("Tensión continua"), "v"),
        "ac voltage source": ("─(~)──", tr("Tensión alterna"), "V"),
        "current source": ("─(→)──", tr("Corriente continua"), "i"),
        "ac current source": ("─(~→)─", tr("Corriente alterna"), "I"),
    },
    tr("Semiconductores"): {
        "npn": ("──┤<  ", tr("Transistor NPN"), "q"),
    },
}


class PaletteItem(Static):
    """Un elemento: se pulsa o se arrastra al dibujo."""

    def __init__(self, kind: str, symbol: str, label: str, key: str) -> None:
        super().__init__(Text(f"{symbol} {label:19}{key}"), id="put-" + kind.replace(" ", "-"))
        self.kind = kind

    def on_mouse_down(self, event) -> None:
        event.stop()
        if event.button == 1:
            self.capture_mouse()
            self.screen.pick_from_palette(self.kind)

    def on_mouse_move(self, event) -> None:
        if self.app.mouse_captured is self:
            self.screen.carry(event.screen_x, event.screen_y)

    def on_mouse_up(self, event) -> None:
        if self.app.mouse_captured is self:
            self.release_mouse()
            self.screen.drop_from_palette(event.screen_x, event.screen_y)


class CircuitPalette(VerticalScroll, can_focus=False):
    """La lista de elementos, a la derecha del dibujo. Si no cabe, se desplaza con la rueda."""

    DEFAULT_CSS = """
    CircuitPalette { height: 1fr; border: round $secondary; scrollbar-size-vertical: 1; }
    CircuitPalette .group { color: $accent; padding: 0 1; }
    PaletteItem { height: 1; padding: 0 1; }
    PaletteItem:hover { background: $boost; }
    PaletteItem.-active { text-style: reverse; }
    """

    def compose(self) -> ComposeResult:
        self.border_title = tr("Elementos")
        for group, items in GROUPS.items():
            yield Static(group, classes="group")
            for kind, (symbol, label, key) in items.items():
                yield PaletteItem(kind, symbol, label, key)

    def show(self, tool: str | None) -> None:
        """Resalta el elemento que se está poniendo."""
        for item in self.query(PaletteItem):
            item.set_class(item.kind == tool, "-active")
