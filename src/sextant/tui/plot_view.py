"""Visor de gráficas: la gráfica a pantalla completa y, en 3D, girable con el teclado.

←/→ giran el azimut, ↑/↓ cambian la elevación (con mayúsculas, de 1° en 1°),
r vuelve a la vista clásica (30°, -60°), e exporta a PDF/SVG/PNG con la vista
que se ve en pantalla (eligiendo tamaño y resolución) y Esc cierra el visor.
"""

from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal
from textual.screen import Screen
from textual.widgets import Input, Select, Static
from textual_plotext import PlotextPlot

from sextant.format import number
from sextant.i18n import tr
from sextant.modules.plot import VIEW, export, export_options
from sextant.modules.plot_format import HEIGHT, WIDTH, draw
from sextant.tui.key_bar import KeyFooter
from sextant.tui.theme import ThemedApp, plot_colors, plotext_theme, text_colors

STEP, FINE = 10, 1                                    # grados por pulsación

# Lo que se añade al nombre del archivo; qué significa lo decide modules/plot.py.
SIZES = [
    ("12×8 cm · normal", "12x8"), (tr("16×10 cm · ancho de página"), "16x10"),
    (tr("8×6 cm · una columna"), "8x6"), (tr("12×12 cm · cuadrada (1x1)"), "12x12"),
    ("12×9 cm · 4:3", "12x9"), ("16×9 cm · 16:9", "16x9"), (tr("12×6 cm · apaisada (2:1)"), "12x6"),
]
RESOLUTIONS = [(f"{dpi} dpi", f"{dpi}dpi") for dpi in (150, 300, 600, 1200)]
FILE_TITLE = tr("Archivo · .pdf, .svg o .png")
FILE_HINT = tr("grafica.pdf, o con otra medida: grafica.pdf 10x7")
SAVED = tr("Guardada en {}")
SAVED_LATEX = tr("Guardada en {}   ·   en LaTeX: \\includegraphics{{{}}}")
EXPORT_HELP = tr("Enter en el archivo guarda · Tab tamaño y resolución · Esc cancela")


class PlotScreen(Screen):
    """La gráfica, una línea de estado y la casilla del archivo al exportar."""

    DEFAULT_CSS = """
    PlotScreen { background: $background; }
    PlotScreen PlotextPlot { height: 1fr; }
    PlotScreen #status { height: 1; padding: 0 1; color: $accent; }
    PlotScreen #export { display: none; height: 3; }
    PlotScreen #export.visible { display: block; }
    PlotScreen #export Input { width: 1fr; border: round $secondary; }
    PlotScreen #export SelectCurrent { border: round $secondary; }
    PlotScreen #export Input:focus { border: round $accent; }
    PlotScreen #export Select:focus > SelectCurrent { border: round $accent; }
    PlotScreen #export-size { width: 34; }
    PlotScreen #export-dpi { width: 16; }
    PlotScreen.-narrow #export { layout: vertical; height: 9; }
    PlotScreen.-narrow #export Select { width: 100%; }
    """

    HORIZONTAL_BREAKPOINTS = [(0, "-narrow"), (84, "-medium")]

    BINDINGS = [
        Binding("left", f"turn(0, {-STEP})", tr("Azimut"), key_display="←→"),
        Binding("right", f"turn(0, {STEP})", show=False),
        Binding("up", f"turn({STEP}, 0)", tr("Elevación"), key_display="↑↓"),
        Binding("down", f"turn({-STEP}, 0)", show=False),
        Binding("shift+left", f"turn(0, {-FINE})", show=False),
        Binding("shift+right", f"turn(0, {FINE})", show=False),
        Binding("shift+up", f"turn({FINE}, 0)", show=False),
        Binding("shift+down", f"turn({-FINE}, 0)", show=False),
        Binding("r", "reset", tr("Vista clásica")),
        Binding("e", "ask_file", tr("Exportar")),
        Binding("escape", "close", tr("Cerrar")),
    ]

    def __init__(self, plot, file_name: str = tr("grafica.pdf"), ask_file: bool = False) -> None:
        """file_name: nombre que se propone al exportar; ask_file: abre ya la casilla."""
        super().__init__()
        self.plot = plot
        self.file_name = file_name
        self.ask_file = ask_file
        self.view = plot.view   # None en 2D
        # El aviso de abajo: (texto, papel del color en el tema).
        self.message = (SAVED.format(plot.file), "data") if plot.file else ("", "data")

    def compose(self) -> ComposeResult:
        yield PlotextPlot()
        yield Static(id="status")
        # Desactivada mientras está oculta: así no se queda el foco ni ←/→ ni las letras.
        with Horizontal(id="export", disabled=True):
            yield Input(placeholder=FILE_HINT)
            sizes, first = SIZES, "12x8"
            if own := getattr(self.plot, "size", None):      # varios diagramas, uno debajo de otro
                first = f"{number(own[0])}x{number(own[1])}"
                name = tr("{}×{} cm · sus {} diagramas", *map(number, own), len(self.plot.panels)) if hasattr(self.plot, "panels") else \
                    tr("{}×{} cm · a escala", *map(number, own))
                sizes = [(name, first), *SIZES]
            yield Select(sizes, value=first, allow_blank=False, id="export-size")
            yield Select(RESOLUTIONS, value="300dpi", allow_blank=False, id="export-dpi")
        yield KeyFooter()

    def on_mount(self) -> None:
        self.query_one("#export Input").border_title = FILE_TITLE
        self.app.theme_changed_signal.subscribe(self, lambda _: self.redraw())
        self.redraw()
        if self.ask_file:
            self.action_ask_file()

    def on_resize(self) -> None:
        if hasattr(self.plot, "scene"):        # a escala: depende de las columnas que haya
            self.call_after_refresh(self.redraw)

    def redraw(self) -> None:
        widget = self.query_one(PlotextPlot)
        widget.theme = plotext_theme(self.app)
        widget.plt.clear_figure()
        c = plot_colors(self.app)
        draw(widget.plt, self.plot, self.view, palette=c["series"], axes_color=c["dim"],
             background=c["background"], size=tuple(widget.size) if widget.size.width else (WIDTH, HEIGHT))
        widget.refresh()
        t = text_colors(self.app)
        status = Text()
        if self.view is not None:
            elev, azim = self.view
            status.append(f"view=({elev:.0f}, {azim:.0f})   ", style=t["active"])
        message, role = self.message
        status.append(message, style=t[role])
        self.query_one("#status", Static).update(status)

    def action_turn(self, d_elev: float, d_azim: float) -> None:
        if self.view is None:
            return
        elev = max(-90.0, min(90.0, self.view[0] + d_elev))
        azim = (self.view[1] + d_azim + 180) % 360 - 180   # siempre en [-180, 180)
        self.view = (elev, azim)
        self.redraw()

    def action_reset(self) -> None:
        if self.view is not None:
            self.view = VIEW
            self.redraw()

    @property
    def exporting(self) -> bool:
        """True mientras se ven las casillas de exportar. Al cerrarse el visor ya no están."""
        return bool(self.query("#export.visible"))

    def check_action(self, action: str, parameters: tuple) -> bool:
        """Con las casillas abiertas, las flechas y las letras son para ellas."""
        return action not in ("turn", "reset", "ask_file") or not self.exporting

    def action_ask_file(self) -> None:
        self.query_one("#export").set_class(True, "visible")
        self.query_one("#export").disabled = False
        box = self.query_one("#export Input", Input)
        box.value = self.plot.file or self.file_name
        box.focus()
        self.message = (EXPORT_HELP, "dim")
        self.redraw()
        self.refresh_bindings()

    def _hide_file_box(self) -> None:
        self.query_one("#export").set_class(False, "visible")
        self.query_one("#export").disabled = True
        self.set_focus(None)
        self.refresh_bindings()

    def action_close(self) -> None:
        """Esc: cierra el desplegable abierto, si no las casillas y si no el visor."""
        if isinstance(self.focused, Select) and self.focused.expanded:
            return
        if self.exporting:
            self._hide_file_box()
            self.message = ("", "data")
            self.redraw()
        else:
            self.dismiss()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        size = self.query_one("#export-size", Select).value
        dpi = self.query_one("#export-dpi", Select).value
        try:
            export_options(event.value)   # si está mal, que el error cite solo lo escrito
            # Una medida escrita en la casilla va delante: manda sobre la del desplegable.
            path = export(self.plot, f"{event.value.strip()} {size} {dpi}", self.view)
        except Exception as error:
            self.message = (f"Error: {error}", "error")
        else:
            text = SAVED if path.lower().endswith(".svg") else SAVED_LATEX   # LaTeX no lee SVG
            self.message = (text.format(path, Path(path).name), "data")
            self._hide_file_box()
        self.redraw()


class PlotApp(ThemedApp):
    """Solo el visor, para `sextant plot "..."`: al cerrarlo se sale."""

    def __init__(self, plot, theme: str | None = None) -> None:
        super().__init__(theme)
        self.plot = plot
        self.animation_level = "none"

    def on_mount(self) -> None:
        self.push_screen(PlotScreen(self.plot), callback=lambda _: self.exit())
