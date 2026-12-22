"""Ingeniería naval: el casco en 3D, sus hidrostáticas y su estabilidad.

Se abre con `sextant naval` o desde la paleta (Ctrl+P). El casco sale de la cartilla de
semimangas. El cálculo está en modules/naval.py y el dibujo en 3D, en tui/ship_render.py.

Solo se dibuja cuando algo cambia. Las teclas no dibujan: piden un dibujo (request), y si
llegan muchas seguidas se hace uno solo. Así la pantalla no se atasca con la ventana grande.
"""

from functools import lru_cache
from math import pi
from time import perf_counter

from rich.segment import Segment
from rich.style import Style
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.color import Color
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.geometry import Region
from textual.screen import ModalScreen, Screen
from textual.strip import Strip
from textual.widget import Widget
from textual.widgets import Footer, Input, Label, Select, Static, TextArea
from textual_plotext import PlotextPlot

from sextant.evaluator import evaluate
from sextant.format import format_result, quantity_text
from sextant.modules import naval
from sextant.modules.plot_format import set_axes
from sextant.modules.units import quantity
from sextant.sheet import bracket_units
from sextant.tui import ship_render
from sextant.tui.module_tab import one_panel
from sextant.tui.theme import (colors, is_ansi, plot_colors, plotext_theme, rich_color,
                               text_colors)

# Casco de ejemplo, inventado: 96 × 16 m, 13 cuadernas cada 8 m y flotaciones cada 1.5 m
# hasta la cubierta, con popa de espejo, cuerpo cilíndrico y proa recta.
EXAMPLE = """\
0 0 0 0 3.2 5.6 6.4
0 0.4 1 2.8 5.6 6.8 7.2
0.3 1.6 3.4 5.6 7 7.6 7.8
1.6 4.2 6 7.2 7.8 8 8
3.8 6.4 7.4 7.9 8 8 8
5.6 7.5 7.9 8 8 8 8
6.2 7.7 8 8 8 8 8
5.8 7.5 7.9 8 8 8 8
4.4 6.5 7.2 7.6 7.8 7.9 8
2.6 4.7 5.6 6.2 6.6 7.1 7.6
1 2.7 3.5 4.1 4.6 5.5 6.6
0.2 1 1.5 1.9 2.3 3.3 4.7
0 0 0 0 0 0.3 0.6"""

# Casillas: id, nombre con su unidad y valor de ejemplo.
FIELDS = [
    ("hx", "hx cuadernas [m]", "8"),
    ("hz", "hz flotaciones [m]", "1.5"),
    ("draft", "Calado T [m]", "6"),
    ("kg", "KG [m]", "6"),
    ("heel", "Escora [°] (+ estribor)", "0"),
    ("rho", "Densidad [t/m³]", "1.025"),
]
RULES = [("Simpson 1/3", "simpson"), ("Simpson 3/8", "3/8"), ("Trapecios", "trapecios")]

OFFSETS_LABEL = "Cartilla de semimangas [m]"
OFFSETS_HELP = "Fila: cuaderna, de popa a proa · columna: flotación, de la quilla a la cubierta"
RULE_LABEL = "Regla"
VIEWS = ["Casco en 3D", "Estabilidad", "Caja de cuadernas", "Flotación", "Curva de áreas"]
TITLE_3D = "{} · elev {:.0f}° · azim {:.0f}°"
TITLE_ERROR = "El dibujo es de los últimos datos válidos"
SECTION_TITLE = "Estabilidad · cuaderna más ancha, vista desde popa (estribor a la derecha)"
BODY_TITLE = "Caja de cuadernas · popa a la izquierda, proa a la derecha"
WATERPLANE_TITLE = "Líneas de agua · área de la flotación A = {} (escalas distintas en x y en y)"
AREAS_TITLE = "Curva de áreas · el área bajo la curva es ∇ = {}"
STATES = {"estable": "● ESTABLE", "inestable": "▲ INESTABLE", "indiferente": "■ INDIFERENTE"}
STATE_COLORS = {"estable": "data", "inestable": "error", "indiferente": "active"}
ERROR = "Error: {}"
BIG_HEEL = "φ > {}°: GZ = GM·sen φ ya no es fiable"
SENT = "{} y {} → Hoja (Esc para volver a ella)"
FIX_FIRST = "Corrige los datos antes de enviarlos a la Hoja"
SHEET_COMMENT = "Naval"
NOT_A_MATRIX = "La cartilla debe ser una matriz de números o el nombre de una de la Hoja"

VIEW = (18.0, -50.0)          # elevación y azimut del principio: desde la amura de estribor
STEP, FINE = 10, 2            # grados por pulsación
KG_STEP, HEEL_STEP, MAX_HEEL = 0.1, 1, 30
ZOOM = 1.2
DELAY = 0.4                   # segundos sin teclear antes de calcular
GATHER = 0.03                 # segundos que se juntan las teclas antes de dibujar
FRAME = 0.25                  # segundos entre imágenes del mar en movimiento, como poco
REST = 5                      # y al menos este número de veces lo que cuesta dibujar una

# Líneas del casco con relleno (RGB): oscuras sobre la chapa, claras en los bordes.
FORM_LINES, EDGES = 0x38424A, 0xF0F4F8


def line(plt, points: list, color) -> None:
    """Une unos puntos (u, v) de la pantalla."""
    plt.plot([p[0] for p in points], [p[1] for p in points], marker="braille", color=color)


# --- Widgets ---

@lru_cache(maxsize=4096)
def cell_style(front: int, back: int, palette: tuple, background: str) -> Style:
    """Estilo de una celda. Un color es RGB o, si es negativo, un puesto de la paleta ANSI."""
    def name(tone):
        if tone == ship_render.NONE:
            return None
        return palette[-2 - tone] if tone < 0 else f"#{tone:06x}"

    return Style(color=name(front), bgcolor=name(back) or background)


class ShipCanvas(Widget):
    """Enseña las celdas de ship_render y repinta solo las filas que han cambiado."""

    DEFAULT_CSS = "ShipCanvas { height: 1fr; }"

    def __init__(self) -> None:
        super().__init__()
        self.cells = None
        self.look = ((), "default")   # paleta ANSI y color de fondo

    def show(self, cells, palette: tuple, background: str) -> None:
        old, look = self.cells, (palette, background)
        same = old is not None and old.chars.shape == cells.chars.shape and look == self.look
        self.cells, self.look = cells, look
        if not same:
            self.refresh()
            return
        changed = ((old.chars != cells.chars) | (old.front != cells.front)
                   | (old.back != cells.back)).any(axis=1)
        rows = [Region(0, int(y), cells.chars.shape[1], 1) for y in changed.nonzero()[0]]
        if rows:
            self.refresh(*rows)

    def render_line(self, y: int) -> Strip:
        cells, width = self.cells, self.size.width
        if cells is None or y >= cells.chars.shape[0]:
            return Strip.blank(width, Style(bgcolor=self.look[1]))
        front, back = cells.front[y], cells.back[y]
        text = cells.chars[y].astype("<u4").tobytes().decode("utf-32-le")
        # Las celdas seguidas del mismo color van en un solo trozo.
        cuts = ((front[1:] != front[:-1]) | (back[1:] != back[:-1])).nonzero()[0] + 1
        edges = [0, *cuts.tolist(), len(text)]
        parts = [Segment(text[a:b], cell_style(int(front[a]), int(back[a]), *self.look))
                 for a, b in zip(edges, edges[1:])]
        return Strip(parts, len(text)).adjust_cell_length(width, Style(bgcolor=self.look[1]))


class ShipArea(Vertical, can_focus=True):
    """El dibujo. Sus teclas solo valen con el foco en él: en las casillas se escribe."""

    BINDINGS = [
        Binding("left", f"screen.turn(0, {-STEP})", "Girar", key_display="←→↑↓"),
        Binding("right", f"screen.turn(0, {STEP})", show=False),
        Binding("up", f"screen.turn({STEP}, 0)", show=False),
        Binding("down", f"screen.turn({-STEP}, 0)", show=False),
        Binding("shift+left", f"screen.turn(0, {-FINE})", show=False),
        Binding("shift+right", f"screen.turn(0, {FINE})", show=False),
        Binding("shift+up", f"screen.turn({FINE}, 0)", show=False),
        Binding("shift+down", f"screen.turn({-FINE}, 0)", show=False),
        Binding("plus", f"screen.zoom({1 / ZOOM})", "Zoom", key_display="+-"),
        Binding("minus", f"screen.zoom({ZOOM})", show=False),
        Binding("1", "screen.view(0)", "Vista", key_display="1-5"),
        *[Binding(str(n + 1), f"screen.view({n})", show=False) for n in range(1, 5)],
        Binding("g", f"screen.nudge('kg', {KG_STEP})", "KG", key_display="g/G"),
        Binding("G", f"screen.nudge('kg', {-KG_STEP})", show=False),
        Binding("d", f"screen.nudge('heel', {HEEL_STEP})", "Escora", key_display="a/d"),
        Binding("a", f"screen.nudge('heel', {-HEEL_STEP})", show=False),
        Binding("c", "screen.flip('cut')", "Corte"),
        Binding("l", "screen.flip('solid')", "Líneas"),
        Binding("m", "screen.flip('moving')", "Mar"),
        Binding("t", "screen.tables", "Tablas"),
        Binding("h", "screen.send", "A la Hoja"),
        Binding("r", "screen.reset", "Vista inicial"),
    ]

    def on_mouse_down(self) -> None:
        self.focus()
        self.capture_mouse()

    def on_mouse_up(self) -> None:
        self.release_mouse()

    def on_mouse_move(self, event) -> None:
        """Arrastrar gira el casco."""
        if self.app.mouse_captured is self and event.button:
            self.screen.action_turn(event.delta_y * 3, -event.delta_x * 1.5)

    def on_mouse_scroll_up(self, event) -> None:
        event.stop()
        self.screen.action_zoom(1 / ZOOM)

    def on_mouse_scroll_down(self, event) -> None:
        event.stop()
        self.screen.action_zoom(ZOOM)


class TablesScreen(ModalScreen):
    """Las tablas de multiplicadores, productos y sumas, y la estabilidad."""

    DEFAULT_CSS = """
    TablesScreen { align: center middle; }
    TablesScreen VerticalScroll { width: 90%; height: 90%; border: round $accent;
                                  background: $background; padding: 0 1; }
    TablesScreen Static { width: auto; }
    """
    BINDINGS = [Binding("escape,t", "dismiss", "Cerrar")]

    def __init__(self, text: str) -> None:
        super().__init__()
        self.text = text

    def compose(self) -> ComposeResult:
        with VerticalScroll():
            yield Static(Text(self.text, no_wrap=True))


class NavalScreen(Screen):
    """Datos a la izquierda, casco en el centro e hidrostáticas a la derecha."""

    DEFAULT_CSS = """
    NavalScreen { background: $background; }
    NavalScreen #naval-body { height: 1fr; }
    NavalScreen #naval-inputs { width: 36; border: round $secondary; padding: 0 1; }
    NavalScreen #naval-ship { width: 1fr; border: round $secondary; }
    NavalScreen #naval-ship:focus { border: round $accent; }
    NavalScreen #naval-results { width: 36; border: round $secondary; padding: 0 1; }
    NavalScreen #naval-title { height: 1; padding: 0 1; color: $accent; }
    NavalScreen #naval-message { height: auto; padding: 0 1; }
    NavalScreen PlotextPlot { height: 1fr; }
    NavalScreen Label { color: $secondary; }
    NavalScreen #naval-help { color: $secondary; }
    NavalScreen TextArea { height: 15; border: none; padding: 0; background: $secondary 20%; }
    NavalScreen .field { height: 1; margin-top: 1; }
    NavalScreen .field Label { width: 1fr; }
    NavalScreen .field Input { width: 9; }
    NavalScreen .field Select { width: 18; }
    NavalScreen.-short TextArea { height: 6; }
    NavalScreen.-short .field { margin-top: 0; }

    /* Estrecha: el barco y los resultados, uno encima del otro; si además es baja, F3 cambia. */
    NavalScreen.-narrow #naval-body, NavalScreen.-medium #naval-body {
        layout: grid; grid-size: 2 2; grid-rows: 1fr 1fr; grid-columns: 36 1fr; }
    NavalScreen.-narrow #naval-body { grid-columns: 30 1fr; }
    NavalScreen.-narrow #naval-inputs, NavalScreen.-medium #naval-inputs { row-span: 2; width: 100%; }
    NavalScreen.-narrow #naval-results, NavalScreen.-medium #naval-results { width: 100%; }
    NavalScreen.-short.-narrow #naval-body, NavalScreen.-short.-medium #naval-body {
        grid-size: 2 1; grid-rows: 1fr; }
    NavalScreen.-short.-narrow #naval-inputs, NavalScreen.-short.-medium #naval-inputs { row-span: 1; }
    NavalScreen.-short.-narrow #naval-results, NavalScreen.-short.-medium #naval-results { display: none; }
    NavalScreen.-short.-narrow.-table #naval-results, NavalScreen.-short.-medium.-table #naval-results {
        display: block; }
    NavalScreen.-short.-narrow.-table #naval-ship, NavalScreen.-short.-medium.-table #naval-ship {
        display: none; }
    """

    BINDINGS = [
        Binding("f3", "swap", "Casco/resultados"),
        Binding("escape", "close", "Volver"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.shown = 0            # vista elegida, posición en VIEWS
        self.view = VIEW
        self.zoom = 1.0           # menos de 1 acerca
        self.cut = False          # quitar la banda de delante, para ver K, B y G dentro
        self.solid = True         # casco relleno, o solo las líneas
        self.moving = False       # el mar se mueve
        self.phase = 0.0
        self.ship = self.hydro = self.stability = None
        self.mesh = None          # superficie del casco (se hace una vez por cartilla)
        self.scene = None         # la superficie proyectada, y con qué vista se hizo
        self.scene_key = None
        self.message = ("", "data")
        self.failed = False       # los datos de las casillas no valen
        self.timer = None         # espera a que se deje de teclear
        self.waiting = False      # ya hay un dibujo pedido
        self.stale = False        # y antes hay que volver a calcular

    def compose(self) -> ComposeResult:
        with Horizontal(id="naval-body"):
            with VerticalScroll(id="naval-inputs", can_focus=False):
                yield Label(OFFSETS_LABEL, markup=False)
                yield TextArea(EXAMPLE, id="offsets")
                yield Static(OFFSETS_HELP, id="naval-help")
                for name, label, value in FIELDS:
                    with Horizontal(classes="field"):
                        yield Label(label, markup=False)
                        yield Input(value, id=name, compact=True)
                with Horizontal(classes="field"):
                    yield Label(RULE_LABEL)
                    yield Select(RULES, value="simpson", allow_blank=False, id="rule", compact=True)
            with ShipArea(id="naval-ship"):
                yield Static(id="naval-title", markup=False)
                yield ShipCanvas()
                yield PlotextPlot()
                yield Static(id="naval-message")
            with VerticalScroll(id="naval-results", can_focus=False):
                yield Static(id="naval-table")
        yield Footer()

    def on_mount(self) -> None:
        for box in self.query("Input, TextArea"):
            box.cursor_blink = False
        self.app.theme_changed_signal.subscribe(self, lambda _: self.refresh_all())
        self.query_one(PlotextPlot).display = False
        self.query_one(ShipArea).focus()
        self.calculate()

    # --- Datos ---

    def field(self, name: str) -> str:
        return self.query_one(f"#{name}", Input).value.strip()

    def offsets_text(self) -> str:
        """La cartilla como se escribe en la Hoja: [0 1; 2 3], o el nombre de una variable."""
        text = self.query_one("#offsets", TextArea).text.strip()
        if text.isidentifier():
            return text
        rows = [row.strip() for row in text.strip("[]").replace(";", "\n").splitlines()]
        return f"[{'; '.join(row for row in rows if row)}]"

    def calculate(self) -> None:
        """Lee las casillas y calcula; si algo no vale, lo dice y deja el último casco."""
        try:
            offsets = evaluate(self.offsets_text(), dict(self.app.session))
            if not isinstance(offsets, list) and not hasattr(offsets, "tolist"):
                raise ValueError(NOT_A_MATRIX)
            hx, hz, draft = (self.field(name) for name in ("hx", "hz", "draft"))
            wet = naval.below_draft(offsets, hz, draft)
            hydro = naval.hydrostatics(wet, hx, hz, rho=self.field("rho"),
                                       rule=self.query_one("#rule", Select).value)
            stability = naval.stability(hydro, self.field("kg"), self.field("heel"))
            ship = naval.hull(offsets, hx, hz, draft)
            if self.ship != ship:
                self.mesh, self.scene_key = ship_render.mesh(ship), None
        except Exception as error:
            self.failed, self.message = True, (ERROR.format(error), "error")
        else:
            self.hydro, self.stability, self.ship = hydro, stability, ship
            self.failed, self.message = False, ("", "data")
            if not stability.small:
                self.message = (BIG_HEEL.format(naval.SMALL_HEEL), "active")
        self.refresh_all()

    def schedule(self) -> None:
        """Calcula cuando se deja de teclear."""
        if self.timer is not None:
            self.timer.stop()
        self.timer = self.set_timer(DELAY, self.calculate)

    def on_input_changed(self) -> None:
        self.schedule()

    def on_text_area_changed(self) -> None:
        self.schedule()

    def on_select_changed(self) -> None:
        self.schedule()

    # --- Teclas ---

    def check_action(self, action: str, parameters: tuple) -> bool:
        return action != "swap" or one_panel(self)

    def on_resize(self) -> None:
        self.call_after_refresh(self.refresh_bindings)
        self.request()

    def request(self, calculate: bool = False) -> None:
        """Pide un dibujo. Si llegan muchas teclas seguidas, se hace uno solo."""
        self.stale = self.stale or calculate
        if not self.waiting:
            self.waiting = True
            self.set_timer(GATHER, self.attend)

    def attend(self) -> None:
        self.waiting = False
        if self.stale:
            self.stale = False
            self.calculate()
        else:
            self.draw()

    def action_swap(self) -> None:
        self.toggle_class("-table")

    def action_close(self) -> None:
        """Esc: cierra el desplegable, si no lleva al dibujo y si no vuelve a la Hoja."""
        if isinstance(self.focused, Select) and self.focused.expanded:
            return
        area = self.query_one(ShipArea)
        if self.focused is not None and self.focused is not area and area.is_on_screen:
            area.focus()
        else:
            self.dismiss()

    def action_turn(self, d_elev: float, d_azim: float) -> None:
        if self.shown == 0:
            elev, azim = self.view
            self.view = (max(-90.0, min(90.0, elev + d_elev)), (azim + d_azim + 180) % 360 - 180)
            self.request()

    def action_zoom(self, factor: float) -> None:
        self.zoom = max(0.15, min(3.0, self.zoom * factor))
        self.request()

    def action_view(self, number: int) -> None:
        self.shown = number
        self.query_one(ShipCanvas).display = number == 0
        self.query_one(PlotextPlot).display = number != 0
        self.request()

    def action_reset(self) -> None:
        self.view, self.zoom = VIEW, 1.0
        self.request()

    def action_flip(self, option: str) -> None:
        """Pone o quita el corte, el relleno o el movimiento del mar."""
        setattr(self, option, not getattr(self, option))
        if option == "moving" and self.moving:
            self.set_timer(FRAME, self.tick)
        self.request()

    def action_nudge(self, name: str, step: float) -> None:
        """Mueve G o escora el barco: cambia la casilla y pide el cálculo."""
        try:
            unit = "m" if name == "kg" else "degree"
            value = quantity(self.field(name), unit).to(unit).magnitude + step
        except ValueError:
            return   # la casilla está mal y ya sale el error
        value = max(0, value) if name == "kg" else max(-MAX_HEEL, min(MAX_HEEL, value))
        box = self.query_one(f"#{name}", Input)
        with self.prevent(Input.Changed):
            box.value = f"{round(value, 4):g}"
        self.request(calculate=True)

    def action_tables(self) -> None:
        if self.hydro is not None:
            self.app.push_screen(TablesScreen(
                f"{format_result(self.stability)}\n\n{format_result(self.hydro)}"))

    def action_send(self) -> None:
        """Escribe en la Hoja las líneas que repiten el cálculo."""
        self.calculate()   # por si se pulsa antes de que pase el retardo
        if self.failed:
            self.message = (FIX_FIRST, "error")
            self.show_results()
            return
        sheet = self.app.screen_stack[0].query_one("SheetTab")
        # Solo la parte sumergida: las hidrostáticas llegan hasta la última columna.
        rows = [row[: self.ship.zs.index(self.hydro.draft.magnitude) + 1]
                for row in self.ship.offsets]
        matrix = "; ".join(" ".join(f"{y:g}" for y in row) for row in rows)
        offsets = sheet.add_line("Y", 1, f"[{matrix}]", SHEET_COMMENT)
        hx, hz, rho, kg, heel = (bracket_units(self.field(name))
                                 for name in ("hx", "hz", "rho", "kg", "heel"))
        rule = self.query_one("#rule", Select).value
        H = sheet.add_line("H", 1, f"hidrostaticas({offsets}, hx={hx}, hz={hz}, "
                                   f"rule='{rule}', rho={rho})", SHEET_COMMENT)
        E = sheet.add_line("E", 1, f"estabilidad({H}, kg={kg}, heel={heel})", SHEET_COMMENT)
        self.message = (SENT.format(H, E), "active")
        self.show_results()

    # --- Resultados ---

    def refresh_all(self) -> None:
        self.show_results()
        self.draw()

    def show_results(self) -> None:
        """La tabla de la derecha y el aviso de debajo del barco."""
        c = text_colors(self.app)
        text, role = self.message
        self.query_one("#naval-message", Static).update(Text(text, style=c[role]))
        box = self.query_one("#naval-table", Static)
        if self.failed or self.hydro is None:
            box.update("")   # los números viejos no valen para los datos nuevos
            return
        H, E = self.hydro, self.stability
        color = c[STATE_COLORS[E.state]]
        table = Table.grid(padding=(0, 1))
        table.add_column(style=c["dim"])
        table.add_column(justify="right", style=c["data"])
        table.add_row(Text(STATES[E.state], style=f"bold {color}"), "")
        table.add_row(Text("GM = KM − KG", style=color), Text(quantity_text(E.gm), style=color))
        rows = [
            ("KG", quantity_text(E.kg)), ("KB", quantity_text(H.kb)),
            ("BM", quantity_text(H.bmt)), ("KM", quantity_text(H.kmt)), ("", ""),
            ("Escora φ", f"{E.heel.magnitude:g}°"), ("GZ = GM·sen φ", quantity_text(E.gz)),
            ("Momento Δ·GZ", f"{E.moment.to('t*m').magnitude:.5g} t·m"), ("", ""),
            ("Volumen ∇", quantity_text(H.volume)), ("Desplaz. Δ", quantity_text(H.displacement)),
            ("Calado T", quantity_text(H.draft)), ("LCB (popa)", quantity_text(H.lcb)),
            ("XF (popa)", quantity_text(H.xf)), ("Área flot.", quantity_text(H.area)),
            ("TPC", quantity_text(H.tpc)), ("I_T", quantity_text(H.it)),
            ("BM_L", quantity_text(H.bml)), ("GM_L", quantity_text(E.gml)),
        ]
        for row in rows:
            table.add_row(*row)
        box.update(table)

    # --- Dibujo ---

    def tick(self) -> None:
        """Una imagen del mar en movimiento. La siguiente espera más cuanto más cuesta dibujar."""
        if not self.moving or not self.is_attached:
            return
        start = perf_counter()
        if self.shown == 0 and self.mesh is not None and self.is_current and self.filled:
            self.phase = (self.phase + 0.3) % (2 * pi)
            self.draw()
        self.set_timer(max(FRAME, REST * (perf_counter() - start)), self.tick)

    @property
    def filled(self) -> bool:
        """¿Se rellena el casco? Con los temas ANSI no: sus colores no se pueden mezclar."""
        return self.solid and not is_ansi(colors(self.app)["background"])

    def draw(self) -> None:
        if self.ship is None:
            return
        if self.shown == 0:
            title = self.draw_ship()
        else:
            plot = self.query_one(PlotextPlot)
            plot.theme = plotext_theme(self.app)
            plot.plt.clear_figure()
            title = [self.draw_section, self.draw_body_plan, self.draw_waterplane,
                     self.draw_areas][self.shown - 1](plot.plt, plot_colors(self.app))
            plot.refresh()
        self.query_one("#naval-title", Static).update(TITLE_ERROR if self.failed else title)

    def frame(self, plt, points: list) -> float:
        """Encuadra unos puntos (u, v) con la misma escala en los dos ejes.

        Devuelve los metros que mide una fila de la terminal (un carácter es 1 × 2).
        """
        size = self.query_one(PlotextPlot).size
        columns, rows = max(size.width, 10), max(size.height, 5)
        us, vs = [p[0] for p in points], [p[1] for p in points]
        width = max((max(us) - min(us)) * 1.12,
                    (max(vs) - min(vs)) * 1.15 * columns / (2 * rows)) * self.zoom
        height = width * 2 * rows / columns
        u, v = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
        plt.frame(False)
        plt.xticks([])
        plt.yticks([])
        plt.xlim(u - width / 2, u + width / 2)
        plt.ylim(v - height / 2, v + height / 2)
        return height / rows

    def mark_labels(self) -> dict:
        """Texto y color (papel del tema o puesto en series) de cada punto característico."""
        H, E = self.hydro, self.stability
        labels = {"K": ("K", 4), "B": (f"B  KB {H.kb.magnitude:.2f} m", 3),
                  "G": (f"G  KG {E.kg.magnitude:.2f} m", "active"),
                  "M": (f"M  KM {H.kmt.magnitude:.2f} m", STATE_COLORS[E.state])}
        if E.heel.magnitude:
            labels["Z"] = (f"Z  GZ {E.gz.magnitude:.3f} m", "active")
        return labels

    def draw_ship(self) -> str:
        """Vista 1: el casco en 3D, escorado, con el plano del mar y los puntos K, B, G, M y F."""
        import numpy as np

        canvas, ship = self.query_one(ShipCanvas), self.ship
        columns, rows = max(canvas.size.width, 10), max(canvas.size.height, 5)
        heel = self.stability.heel.magnitude
        # Metros por píxel: que quepan la eslora y, en ventanas bajas, la manga.
        scale = max(ship.length / columns, 1.6 * ship.beam / (2 * rows)) * 0.95 * self.zoom
        target = (ship.length / 2, 0, 0.55 * ship.top)
        key = (self.view, heel, scale, columns, rows, self.cut)
        if key != self.scene_key:
            self.scene = ship_render.scene(self.mesh, self.view, heel, target, scale,
                                           columns, rows, self.cut)
            self.scene_key = key
        s = self.scene

        # Colores: en RGB; con un tema ANSI, el puesto de cada uno en la paleta.
        theme, palette = colors(self.app), []

        def tone(color):
            if is_ansi(color):
                palette.append(rich_color(color))
                return -1 - len(palette)
            r, g, b = Color.parse(color).rgb
            return r << 16 | g << 8 | b

        tones = {role: tone(theme[role]) for role in ("data", "active", "dim", "error")}
        tones.update({i: tone(color) for i, color in enumerate(theme["series"])})
        thin, edge = (FORM_LINES, EDGES) if self.filled else (tones["dim"], tones["data"])
        kinds = {"station": thin, "waterline": thin, "edge": edge, "draft": tones[2]}
        if self.cut:
            kinds["center"] = edge
        lines = [(points, kinds[kind], True) for kind, points in s.lines if kind in kinds]

        points = naval.marks(self.hydro, self.stability)
        place = {name: s.to_screen(point) for name, point in points.items()}
        labels = self.mark_labels()
        arms = [("K", "M", tones[4])]
        if heel:
            arms += [("B", "M", tones[3]), ("G", "Z", tones["active"])]
        arms.append(("G", "M", tones[STATE_COLORS[self.stability.state]]))
        lines += [(np.array([place[a], place[b]]), color, False) for a, b, color in arms]

        background = colors(self.app)["background"]
        rgb = (0, 0, 0) if is_ansi(background) else Color.parse(background).rgb
        cells = ship_render.paint(s, self.mesh, rgb, lines, self.filled, True, self.phase)
        behind = rgb[0] << 16 | rgb[1] << 8 | rgb[2] if self.filled else ship_render.NONE

        # F, a la izquierda; las demás etiquetas, en columna y sin pisarse.
        u, v, _ = place["F"]
        ship_render.write(cells, "F", u - 2, v / 2, tones[4], behind)
        ship_render.write(cells, "●", u, v / 2, tones[4])
        column = max(place[name][0] for name in labels) + 3
        free = rows
        for name in sorted(labels, key=lambda n: -round(place[n][1], 6)):
            text, color = labels[name]
            u, v, _ = place[name]
            free = min(int(v / 2), free - 1)
            ship_render.write(cells, "●", u, v / 2, tones[color])
            ship_render.write(cells, f" {text} ", column, free, tones[color], behind)
        canvas.show(cells, tuple(palette), rich_color(background))
        return TITLE_3D.format(VIEWS[0], *self.view)

    def draw_marks(self, plt, c: dict, place, row: float) -> None:
        """K, B, G, M y F en la sección. place pasa un punto (x, y, z) a la pantalla."""
        points = {name: place(point)
                  for name, point in naval.marks(self.hydro, self.stability).items()}
        labels = self.mark_labels()

        def tone(color):
            return c["series"][color] if isinstance(color, int) else c[color]

        line(plt, [points["K"], points["M"]], c["dim"])
        if "Z" in labels:
            line(plt, [points["B"], points["M"]], tone(3))        # la vertical del empuje
            line(plt, [points["G"], points["Z"]], c["active"])    # el brazo GZ
        line(plt, [points["G"], points["M"]], tone(STATE_COLORS[self.stability.state]))
        u, v = points["F"]
        plt.scatter([u], [v], marker="●", color=tone(4))
        plt.text("F ", u - row / 2, v, color=tone(4), background=c["background"], alignment="right")
        column = max(points[name][0] for name in labels) + 1.5 * row
        free = -float("inf")
        for name in sorted(labels, key=lambda n: round(points[n][1], 6)):
            text, color = labels[name]
            u, v = points[name]
            free = max(v, free + 1.05 * row)
            plt.scatter([u], [v], marker="●", color=tone(color))
            plt.text(text, column, free, color=tone(color), background=c["background"],
                     alignment="left")

    def section(self, i: int, sign: int) -> list:
        """Media cuaderna i, de la quilla a la cubierta: puntos (y, z) de una banda."""
        return [(sign * y, z) for y, z in zip(self.ship.offsets[i], self.ship.zs)]

    def draw_section(self, plt, c: dict) -> str:
        """Vista 2: la cuaderna más ancha vista desde popa, con la escora y el brazo GZ."""
        ship, heel = self.ship, self.stability.heel.magnitude
        widest = max(range(len(ship.xs)), key=lambda i: sum(ship.offsets[i]))

        def place(point):
            return (-point[1], point[2])   # desde popa, estribor queda a la derecha

        outline = self.section(widest, 1)[::-1] + self.section(widest, -1)
        outline = [place(naval.heeled((0, y, z), ship.draft, heel)) for y, z in outline]
        half = 0.7 * ship.beam
        high = max(ship.top, self.hydro.kmt.magnitude) * 1.05
        row = self.frame(plt, [(-half, 0), (half, high)])
        line(plt, [(-half, ship.draft), (half, ship.draft)], c["series"][2])
        line(plt, outline + outline[:1], c["data"])
        self.draw_marks(plt, c, place, row)
        return SECTION_TITLE

    def draw_body_plan(self, plt, c: dict) -> str:
        """Vista 3: caja de cuadernas, con las de popa a la izquierda y las de proa a la derecha."""
        ship = self.ship
        half = 0.6 * ship.beam
        row = self.frame(plt, [(-half, 0), (half, ship.top)])
        for z in ship.zs:
            line(plt, [(-half, z), (half, z)], c["series"][2] if z == ship.draft else c["faint"])
        line(plt, [(0, 0), (0, ship.top)], c["dim"])
        middle = (len(ship.xs) - 1) / 2
        for i in range(len(ship.xs)):
            for sign in ([-1] if i < middle else [1] if i > middle else [-1, 1]):
                points = self.section(i, sign)
                line(plt, points, c["active" if i == middle else "data"])
                plt.text(str(i), points[-1][0], ship.top + 0.6 * row, color=c["dim"],
                         background=c["background"])
        return BODY_TITLE

    def draw_waterplane(self, plt, c: dict) -> str:
        """Vista 4: líneas de agua en planta, con la flotación, su centro F y la maestra."""
        ship, H = self.ship, self.hydro
        for j, z in enumerate(ship.zs):
            loaded = z == H.draft.magnitude
            for sign in (1, -1):
                line(plt, [(x, sign * row[j]) for x, row in zip(ship.xs, ship.offsets)],
                     c["data"] if loaded else c["dim"])
        half = 0.6 * ship.beam
        middle = H.waterplane.midship.magnitude
        line(plt, [(middle, -half), (middle, half)], c["dim"])
        xf = H.xf.magnitude
        plt.scatter([xf], [0], marker="●", color=c["active"])
        plt.text(f" F  XF = {quantity_text(H.xf)}", xf, half * 0.15, color=c["active"],
                 background=c["background"], alignment="left")
        set_axes(plt, [], [], ("x desde popa [m]", "y [m]"),
                 xlim=(ship.xs[0], ship.xs[-1]), ylim=(-half, half))
        return WATERPLANE_TITLE.format(quantity_text(H.area))

    def draw_areas(self, plt, c: dict) -> str:
        """Vista 5: curva de áreas de las cuadernas, con el centro de carena."""
        H = self.hydro
        xs = [row[1] for row in H.sections.rows]
        areas = [row[2] for row in H.sections.rows]
        top = 1.1 * max(areas)
        line(plt, list(zip(xs, areas)), c["data"])
        plt.scatter(xs, areas, marker="●", color=c["data"])
        lcb = H.lcb.magnitude
        line(plt, [(lcb, 0), (lcb, top)], c["active"])
        plt.text(f" LCB = {quantity_text(H.lcb)}", lcb, 0.1 * top, color=c["active"],
                 background=c["background"], alignment="left")
        set_axes(plt, [], [], ("x desde popa [m]", "A [m²]"), xlim=(xs[0], xs[-1]), ylim=(0, top))
        return AREAS_TITLE.format(quantity_text(H.volume))
