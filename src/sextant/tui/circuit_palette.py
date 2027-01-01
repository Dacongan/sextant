"""La paleta del editor de circuitos: qué elementos tiene y en qué grupos. Lo demás está en editor_palette.py."""

from sextant.circuits import KINDS
from sextant.i18n import tr
from sextant.tui.editor_palette import EditorPalette, PaletteGroup, PaletteItem, has_words  # noqa: F401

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


def matches(text: str, kind: str, label: str) -> bool:
    """True si todas las palabras buscadas están en alguno de los nombres del elemento."""
    return has_words(text, f"{label} {KINDS[kind].label} {kind}")


class CircuitPalette(EditorPalette):
    def __init__(self) -> None:
        super().__init__(GROUPS, matches)
