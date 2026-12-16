"""Visor de gráficas: la gráfica a pantalla completa y, en 3D, girable con el teclado.

←/→ giran el azimut, ↑/↓ cambian la elevación (con mayúsculas, de 1° en 1°),
r vuelve a la vista clásica (30°, -60°), e exporta a PDF/SVG/PNG con la vista
que se ve en pantalla y Esc cierra el visor.
"""

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.screen import Screen
from textual.widgets import Footer, Input, Static
from textual_plotext import PlotextPlot

from sextant.modules.plot import VIEW, export
from sextant.modules.plot_format import draw
from sextant.tui.theme import SEXTANT, load_theme, plot_colors, plotext_theme, text_colors

STEP, FINE = 10, 1                                    # grados por pulsación


class PlotScreen(Screen):
    """La gráfica, una línea de estado y la casilla del archivo al exportar."""

    DEFAULT_CSS = """
    PlotScreen { background: $background; }
    PlotScreen PlotextPlot { height: 1fr; }
    PlotScreen #status { height: 1; padding: 0 1; color: $accent; }
    PlotScreen Input { display: none; border: round $accent; }
    PlotScreen Input.visible { display: block; }
    """

    BINDINGS = [
        Binding("left", f"turn(0, {-STEP})", "Azimut", key_display="←→"),
        Binding("right", f"turn(0, {STEP})", show=False),
        Binding("up", f"turn({STEP}, 0)", "Elevación", key_display="↑↓"),
        Binding("down", f"turn({-STEP}, 0)", show=False),
        Binding("shift+left", f"turn(0, {-FINE})", show=False),
        Binding("shift+right", f"turn(0, {FINE})", show=False),
        Binding("shift+up", f"turn({FINE}, 0)", show=False),
        Binding("shift+down", f"turn({-FINE}, 0)", show=False),
        Binding("r", "reset", "Vista clásica"),
        Binding("e", "ask_file", "Exportar"),
        Binding("escape", "close", "Cerrar"),
    ]

    def __init__(self, plot, file_name: str = "grafica.pdf", ask_file: bool = False) -> None:
        """file_name: nombre que se propone al exportar; ask_file: abre ya la casilla."""
        super().__init__()
        self.plot = plot
        self.file_name = file_name
        self.ask_file = ask_file
        self.view = plot.view   # None en 2D
        # El aviso de abajo: (texto, papel del color en el tema).
        self.message = (f"Guardada en {plot.file}", "data") if plot.file else ("", "data")

    def compose(self) -> ComposeResult:
        yield PlotextPlot()
        yield Static(id="status")
        # Desactivada mientras está oculta: así no se queda el foco ni ←/→ ni las letras.
        yield Input(placeholder="Archivo: grafica.pdf, .svg o .png (Enter guarda, Esc cancela)",
                    disabled=True)
        yield Footer()

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.redraw())
        self.redraw()
        if self.ask_file:
            self.action_ask_file()

    def redraw(self) -> None:
        widget = self.query_one(PlotextPlot)
        widget.theme = plotext_theme(self.app)
        widget.plt.clear_figure()
        c = plot_colors(self.app)
        draw(widget.plt, self.plot, self.view, palette=c["series"], axes_color=c["dim"],
             background=c["background"])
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

    def action_ask_file(self) -> None:
        box = self.query_one(Input)
        box.value = self.plot.file or self.file_name
        box.disabled = False
        box.add_class("visible")
        box.focus()

    def _hide_file_box(self) -> None:
        box = self.query_one(Input)
        box.remove_class("visible")
        box.disabled = True
        self.set_focus(None)

    def action_close(self) -> None:
        if self.query_one(Input).has_class("visible"):
            self._hide_file_box()
        else:
            self.dismiss()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        try:
            path = export(self.plot, event.value.strip(), self.view)
        except Exception as error:
            self.message = (f"Error: {error}", "error")
        else:
            self.message = (f"Guardada en {path}", "data")
            self._hide_file_box()
        self.redraw()


class PlotApp(App):
    """Solo el visor, para `sextant plot "..."`: al cerrarlo se sale."""

    def __init__(self, plot, theme: str | None = None) -> None:
        super().__init__()
        self.plot = plot
        self.animation_level = "none"
        # El mismo tema que la app: el de --theme, si no el guardado y si no, sextant.
        self.register_theme(SEXTANT)
        self.theme = theme or load_theme() or SEXTANT.name

    def on_mount(self) -> None:
        self.push_screen(PlotScreen(self.plot), callback=lambda _: self.exit())
