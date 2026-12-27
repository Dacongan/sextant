"""La paleta del editor de circuitos: los elementos que se pueden poner, por grupos.

Con un clic, el elemento queda en la mano y se pone con otro clic en el dibujo. También se puede
arrastrar hasta él. Un clic en el nombre de un grupo lo pliega o lo despliega, y arriba se busca en
todos: «lamp» encuentra la lámpara. Lo que pasa en el dibujo lo hace CircuitScreen (circuit_view.py).
"""

import unicodedata

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical, VerticalScroll
from textual.widgets import Input, Static

from sextant.circuits import KINDS
from sextant.i18n import tr

# {grupo: {elemento de KINDS: (símbolo, nombre, tecla)}}. No hay letras para todos: para eso está el buscador.
GROUPS = {
    tr("Conexiones"): {
        "wire": ("──────", tr("Cable"), "c"),
        "node": ("──●───", tr("Nudo"), "n"),
        "ground": ("──┤╎· ", tr("Tierra"), "t"),
        "terminal": ("─────○", tr("Terminal"), "T"),
        "signal ground": ("───▷  ", tr("Tierra de señal"), ""),
        "chassis ground": ("──┤╱╱ ", tr("Masa del chasis"), ""),
        "protective earth": ("─(┤╎·)", tr("Tierra protección"), ""),
        "positive supply": ("  ↑   ", tr("Alimentación Vcc"), ""),
        "negative supply": ("  ↓   ", tr("Alimentación Vee"), ""),
    },
    tr("Pasivos"): {
        "resistor": ("─[  ]─", tr("Resistencia"), "r"),
        "impedance": ("─[  ]─", tr("Impedancia"), "z"),
        "capacitor": ("──┤├──", tr("Condensador"), "k"),
        "inductor": ("─∩∩∩∩─", tr("Bobina"), "h"),
        "variable resistor": ("─[↗ ]─", tr("Resist. variable"), ""),
        "potentiometer": ("─[↓ ]─", tr("Potenciómetro"), "P"),
        "thermistor": ("─[_/]─", tr("Termistor"), ""),
        "photoresistor": ("─[↘↘]─", tr("Fotorresist. LDR"), ""),
        "varistor": ("─[_/]─", tr("Varistor"), ""),
        "polarized capacitor": ("─+┤┃──", tr("Cond. electrolítico"), ""),
        "variable capacitor": ("──┤↗├─", tr("Cond. variable"), ""),
        "variable inductor": ("─∩↗∩∩─", tr("Bobina variable"), ""),
        "coupled inductors": (" •⊃⊂• ", tr("Bobinas acopladas"), ""),
        "transformer": (" ⊃‖⊂  ", tr("Transformador"), ""),
    },
    tr("Fuentes"): {
        "voltage source": ("─(±)──", tr("Tensión continua"), "v"),
        "ac voltage source": ("─(~)──", tr("Tensión alterna"), "V"),
        "current source": ("─(→)──", tr("Corriente continua"), "i"),
        "ac current source": ("─(~→)─", tr("Corriente alterna"), "I"),
        "battery": ("──╷│──", tr("Batería"), "B"),
        "generator": ("─(G)──", tr("Generador"), ""),
        "voltage-controlled voltage source": ("─<±>──", tr("Tensión dep. de U"), ""),
        "current-controlled voltage source": ("─<±>──", tr("Tensión dep. de I"), ""),
        "voltage-controlled current source": ("─<→>──", tr("Corriente dep. de U"), ""),
        "current-controlled current source": ("─<→>──", tr("Corriente dep. de I"), ""),
    },
    tr("Interruptores"): {
        "switch": ("─○╱ ○─", tr("Interruptor"), "s"),
        "push button": ("─○┴○──", tr("Pulsador"), ""),
        "no contact": ("──╱ ──", tr("Contacto NA"), ""),
        "nc contact": ("──╱│──", tr("Contacto NC"), ""),
        "changeover switch": ("─○╱○──", tr("Conmutador"), ""),
        "fuse": ("─[──]─", tr("Fusible"), ""),
    },
    tr("Medida"): {
        "ammeter": ("─(A)──", tr("Amperímetro"), ""),
        "voltmeter": ("─(V)──", tr("Voltímetro"), ""),
        "ohmmeter": ("─(Ω)──", tr("Óhmetro"), ""),
        "wattmeter": ("─(W)──", tr("Vatímetro"), ""),
    },
    tr("Lámparas y motores"): {
        "lamp": ("─(×)──", tr("Lámpara"), ""),
        "motor": ("─(M)──", tr("Motor"), ""),
    },
    tr("Semiconductores"): {
        "diode": ("──▷┤──", tr("Diodo"), "D"),
        "led": ("──▷┤↗─", tr("LED"), ""),
        "zener": ("──▷┤──", tr("Diodo zener"), ""),
        "schottky": ("──▷┤──", tr("Diodo Schottky"), ""),
        "photodiode": ("──▷┤↙─", tr("Fotodiodo"), ""),
        "thyristor": ("──▷┤╲ ", tr("Tiristor"), ""),
        "triac": ("──◁▷╲ ", tr("Triac"), ""),
        "npn": ("──┤<  ", tr("Transistor NPN"), "q"),
        "pnp": ("──┤<  ", tr("Transistor PNP"), ""),
        "nmos": ("──╎┠  ", tr("MOSFET canal N"), ""),
        "pmos": ("──╎┠  ", tr("MOSFET canal P"), ""),
        "njfet": ("─→┠   ", tr("JFET canal N"), ""),
        "pjfet": ("─←┠   ", tr("JFET canal P"), ""),
        "igbt": ("──╎┃< ", tr("IGBT"), ""),
        "op amp": (" ∓▷── ", tr("Ampl. operacional"), ""),
    },
}
UNFOLDED = 3          # los primeros grupos se abren desplegados


def fold(text: str) -> str:
    """'Tensión' → 'tension': para buscar sin tildes ni mayúsculas."""
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if not unicodedata.combining(c))


def matches(text: str, kind: str, label: str) -> bool:
    """True si todas las palabras buscadas están en alguno de los nombres del elemento."""
    names = fold(f"{label} {KINDS[kind].label} {kind}")
    return all(word in names for word in fold(text).split())


class PaletteItem(Static):
    """Un elemento: se pulsa o se arrastra al dibujo."""

    def __init__(self, kind: str, symbol: str, label: str, key: str) -> None:
        super().__init__(Text(f"{symbol} {label:19}{key}"), id="put-" + kind.replace(" ", "-"))
        self.kind, self.label = kind, label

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
            palette = self.query_ancestor(CircuitPalette)
            if palette.box.value:         # ahora, y no al pulsar: si se oculta, no suelta el ratón
                palette.clear()
                self.screen.show()
            self.screen.drop_from_palette(event.screen_x, event.screen_y)


class PaletteGroup(Static):
    """El nombre de un grupo: un clic lo pliega o lo despliega."""

    def __init__(self, label: str, folded: bool) -> None:
        super().__init__(classes="group")
        self.label, self.folded = label, folded

    def on_click(self) -> None:
        self.folded = not self.folded
        self.query_ancestor(CircuitPalette).refresh_list()


class CircuitPalette(Vertical):
    """La lista de elementos, a la derecha del dibujo. Si no cabe, se desplaza con la rueda."""

    DEFAULT_CSS = """
    CircuitPalette { height: 1fr; min-height: 6; border: round $secondary; }
    CircuitPalette VerticalScroll { scrollbar-size-vertical: 1; scrollbar-gutter: stable; }
    CircuitPalette .group { color: $accent; padding: 0 1; }
    CircuitPalette .group:hover { background: $boost; }
    CircuitPalette #nothing { padding: 0 1; }
    CircuitPalette .off { display: none; }
    PaletteItem { height: 1; padding: 0 1; }
    PaletteItem:hover { background: $boost; }
    PaletteItem.-active { text-style: reverse; }
    """
    BINDINGS = [Binding("up", "choose(-1)", show=False), Binding("down", "choose(1)", show=False)]

    def compose(self) -> ComposeResult:
        self.border_title = tr("Elementos")
        yield Input(id="palette-search", compact=True, placeholder=tr("/ para buscar"))
        with VerticalScroll(can_focus=False):
            for n, (group, items) in enumerate(GROUPS.items()):
                yield PaletteGroup(group, folded=n >= UNFOLDED)
                for kind, (symbol, label, key) in items.items():
                    yield PaletteItem(kind, symbol, label, key)
            yield Static(tr("Ningún elemento se llama así"), id="nothing")

    def on_mount(self) -> None:
        self.box = self.query_one(Input)
        self.box.cursor_blink = False
        self.found: list[PaletteItem] = []    # los que salen al buscar
        self.place = 0                        # y el que se cogería con Enter
        self.refresh_list()

    def refresh_list(self) -> None:
        """Enseña los grupos desplegados o, si se busca algo, lo que se llame así, esté donde esté."""
        text, self.found, group = self.box.value.strip(), [], None
        for row in self.query("PaletteGroup, PaletteItem"):
            if isinstance(row, PaletteGroup):
                group = row
                group.update(("▾ " if text or not group.folded else "▸ ") + group.label)
                group.set_class(bool(text), "off")
                continue
            seen = matches(text, row.kind, row.label) if text else not group.folded
            row.set_class(not seen, "off")
            if text and seen:
                self.found.append(row)
                group.remove_class("off")
        self.query_one("#nothing").set_class(not text or bool(self.found), "off")
        self.place = 0
        self.show(None)

    def show(self, tool: str | None) -> None:
        """Resalta el elemento que se está poniendo o, al buscar, el que se cogería con Enter."""
        first = self.found[self.place] if self.found else None
        for item in self.query(PaletteItem):
            item.set_class(item is first or item.kind == tool, "-active")

    def action_choose(self, step: int) -> None:
        if self.found:
            self.place = (self.place + step) % len(self.found)
            self.found[self.place].scroll_visible(animate=False)
            self.show(None)

    def clear(self) -> None:
        """Deja de buscar."""
        with self.prevent(Input.Changed):
            self.box.value = ""
        self.refresh_list()

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self.refresh_list()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if self.found:
            self.screen.pick_from_palette(self.found[self.place].kind)
            self.clear()
