"""Ingeniería naval: el barco en 3D sobre el mar, sus datos y sus hidrostáticas.

Se abre con `sextant naval` o desde la paleta (Ctrl+P). El casco sale de la cartilla de
semimangas. Todo el cálculo está en modules/naval.py; aquí solo se dibuja.

El mar, la estela y la superestructura son decorado: no entran en ningún cálculo.
"""

from math import cos, pi, radians, sin, tan

from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen, Screen
from textual.widgets import Footer, Input, Label, Select, Static, TextArea
from textual_plotext import PlotextPlot

from sextant.evaluator import evaluate
from sextant.format import format_result, quantity_text
from sextant.modules import naval
from sextant.modules.plot_format import set_axes
from sextant.modules.units import quantity
from sextant.sheet import bracket_units
from sextant.tui.module_tab import one_panel
from sextant.tui.theme import plot_colors, plotext_theme, text_colors

# Casco de ejemplo: el de Wigley, y = B/2·(1 − ξ²)·(1 − (1 − z/T)²), con L = 80, B = 12 y T = 5 m.
EXAMPLE_L, EXAMPLE_B, EXAMPLE_T = 80, 12, 5
EXAMPLE = "\n".join(
    " ".join(f"{EXAMPLE_B / 2 * (1 - (i / 4 - 1) ** 2) * (1 - (1 - j / 4) ** 2):.3g}"
             for j in range(5))
    for i in range(9))

# Casillas: id, nombre con su unidad y valor de ejemplo.
FIELDS = [
    ("hx", "hx cuadernas [m]", "10"),
    ("hz", "hz flotaciones [m]", "1.25"),
    ("kg", "KG [m]", "4.6"),
    ("heel", "Escora [°] (+ estribor)", "0"),
    ("rho", "Densidad [t/m³]", "1.025"),
    ("freeboard", "Francobordo dibujo [m]", "2.5"),
]
RULES = [("Simpson 1/3", "simpson"), ("Simpson 3/8", "3/8"), ("Trapecios", "trapecios")]

OFFSETS_LABEL = "Cartilla de semimangas [m]"
OFFSETS_HELP = "Fila: cuaderna, de popa a proa · columna: flotación, desde la quilla"
RULE_LABEL = "Regla"
VIEWS = ["Barco en 3D", "Estabilidad", "Caja de cuadernas", "Flotación", "Curva de áreas"]
TITLE_3D = "{} · elev {:.0f}° · azim {:.0f}°"
TITLE_SQUEEZED = "{} · elev {:.0f}° · azim {:.0f}° · eslora al {:.0f} %"
TITLE_ERROR = "El dibujo es de los últimos datos válidos"
SECTION_TITLE = "Estabilidad · cuaderna más ancha, vista desde popa (estribor a la derecha)"
BODY_TITLE = "Caja de cuadernas · popa a la izquierda, proa a la derecha"
WATERPLANE_TITLE = "Flotación · A = {} (escalas distintas en x y en y)"
AREAS_TITLE = "Curva de áreas · el área bajo la curva es ∇ = {}"
STATES = {"estable": "● ESTABLE", "inestable": "▲ INESTABLE", "indiferente": "■ INDIFERENTE"}
STATE_COLORS = {"estable": "data", "inestable": "error", "indiferente": "active"}
ERROR = "Error: {}"
BIG_HEEL = "φ > {}°: GZ = GM·sen φ ya no es fiable"
SENT = "{} y {} → Hoja (Esc para volver a ella)"
FIX_FIRST = "Corrige los datos antes de enviarlos a la Hoja"
SHEET_COMMENT = "Naval"
NOT_A_MATRIX = "La cartilla debe ser una matriz de números o el nombre de una de la Hoja"

VIEW = (18.0, -55.0)          # elevación y azimut del principio: desde la amura de estribor
ASTERN = (0.0, 180.0)         # desde popa, con estribor a la derecha
STEP, FINE = 10, 2            # grados por pulsación
KG_STEP, HEEL_STEP, MAX_HEEL = 0.1, 1, 30
FRAMES = 8                    # imágenes por segundo del mar
DELAY = 0.4                   # segundos sin teclear antes de calcular
LONGEST = 2.6                 # eslora máxima del dibujo, en mangas (si no, el casco sale plano)
KELVIN = tan(radians(19.47))  # ángulo de la estela


# --- Geometría del dibujo ---

def project(point: tuple, view: tuple) -> tuple:
    """Proyección ortogonal de un punto (x, y, z) a la pantalla con la vista (elev, azim)."""
    x, y, z = point
    elev, azim = radians(view[0]), radians(view[1])
    return (-sin(azim) * x + cos(azim) * y,
            -sin(elev) * (cos(azim) * x + sin(azim) * y) + cos(elev) * z)


def box_faces(x0: float, x1: float, half: float, z0: float, z1: float) -> list:
    """Caras de una caja sin el suelo, con los vértices en sentido antihorario desde fuera."""
    a, b, c, d = (x0, -half), (x1, -half), (x1, half), (x0, half)
    walls = [[(*p, z0), (*q, z0), (*q, z1), (*p, z1)] for p, q in ((a, b), (b, c), (c, d), (d, a))]
    return [*walls, [(*p, z1) for p in (a, b, c, d)]]


def superstructure(ship) -> list:
    """Caseta y chimenea, a popa: solo para que parezca un barco."""
    x, length, beam, top = ship.xs[0], ship.length, ship.beam, ship.top
    roof = top + 0.35 * beam
    return [box_faces(x + 0.14 * length, x + 0.30 * length, 0.25 * beam, top, roof),
            box_faces(x + 0.17 * length, x + 0.22 * length, 0.09 * beam, roof, roof + 0.2 * beam)]


def hull_faces(ship) -> tuple:
    """Paños del casco (obra viva, obra muerta), con los vértices como en box_faces."""
    wet, dry = [], []
    zs = [*ship.zs, ship.top]
    rows = [[*row, row[-1]] for row in ship.offsets]
    for i in range(len(ship.xs) - 1):
        for j in range(len(zs) - 1):
            corners = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            starboard = [(ship.xs[m], -rows[m][n], zs[n]) for m, n in corners]
            port = [(x, -y, z) for x, y, z in reversed(starboard)]
            (dry if j == len(zs) - 2 else wet).extend([starboard, port])
    # Espejo de popa y de proa, si el casco no acaba en punta.
    for i, order in ((0, 1), (-1, -1)):
        x, y = ship.xs[i], rows[i][-1]
        dry.append([(x, y, ship.top), (x, y, ship.draft),
                    (x, -y, ship.draft), (x, -y, ship.top)][::order])
        wet.append([(x, y, z) for _, y, z in ship.sections[i][1:-1]][::order])
    return wet, dry


def visible_edges(faces: list, place) -> list:
    """Aristas, ya en la pantalla, de las caras que miran al observador (sin repetir)."""
    edges = {}
    for face in faces:
        points = [place(p) for p in face]
        pairs = list(zip(points, points[1:] + points[:1]))
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in pairs) > 1e-9:   # antihoraria: se ve
            for a, b in pairs:
                key = frozenset((round(u, 6), round(v, 6)) for u, v in (a, b))
                edges[key] = (a, b)
    return list(edges.values())


def trace(edges: list, step: float) -> list:
    """Puntos separados `step` a lo largo de unas aristas."""
    points = []
    for (u0, v0), (u1, v1) in edges:
        n = int(max(abs(u1 - u0), abs(v1 - v0)) / step) + 1
        points += [(u0 + (u1 - u0) * k / n, v0 + (v1 - v0) * k / n) for k in range(n + 1)]
    return points


def silhouette(points: list) -> list:
    """Contorno convexo de unos puntos de la pantalla, en sentido antihorario."""
    def chain(ordered):
        out = []
        for p in ordered:
            while len(out) > 1 and side(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    ordered = sorted(set(points))
    return chain(ordered) + chain(reversed(ordered))


def side(a: tuple, b: tuple, p: tuple) -> float:
    """> 0 si p está a la izquierda de la recta que va de a a b."""
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def hide(points: list, outline: list) -> list:
    """Quita los puntos que tapa un cuerpo, dado su contorno."""
    pairs = list(zip(outline, outline[1:] + outline[:1]))
    return [p for p in points if not all(side(a, b, p) > 0 for a, b in pairs)]


def half_beam(ship, x: float) -> float:
    """Semimanga de la flotación en x (interpolada); 0 fuera del barco."""
    step = ship.xs[1] - ship.xs[0]
    i = int((x - ship.xs[0]) // step)
    if x < ship.xs[0] or i >= len(ship.xs) - 1:
        return 0.0
    y0, y1 = ship.offsets[i][-1], ship.offsets[i + 1][-1]
    return y0 + (y1 - y0) * (x - ship.xs[i]) / step


def sea_points(ship, phase: float) -> list:
    """Olas alrededor del barco, que pasan de proa a popa; dentro del casco no hay."""
    points = []
    height, wave = 0.03 * ship.beam, ship.length / 5
    for row in range(-7, 8):
        y = row * ship.beam / 4
        for k in range(90):
            x = ship.xs[0] - 0.25 * ship.length + k * 1.5 * ship.length / 89
            if abs(y) > half_beam(ship, x):
                angle = 2 * pi * x / wave + phase + row
                points.append((x, y, ship.draft + height * sin(angle)))
    return points


def wake_points(ship, phase: float) -> list:
    """La V de la proa y la de la popa, con la espuma moviéndose hacia atrás."""
    points = []
    step = ship.length / 40
    offset = phase / (2 * pi) % 1 * step
    for start, reach in ((ship.xs[-1], 1.25), (ship.xs[0], 0.25)):
        edge = half_beam(ship, start)
        for k in range(int(reach * 40)):
            back = k * step + offset
            y = edge + back * KELVIN * ship.beam / ship.length * LONGEST
            if y > half_beam(ship, start - back):
                points += [(start - back, side * y, ship.draft) for side in (1, -1)]
    return points


def line(plt, points: list, color) -> None:
    """Une unos puntos (u, v) de la pantalla."""
    plt.plot([p[0] for p in points], [p[1] for p in points], marker="braille", color=color)


def dots(plt, points: list, color) -> None:
    """Puntos sueltos (u, v)."""
    if points:
        plt.scatter([p[0] for p in points], [p[1] for p in points], marker="braille", color=color)


# --- Widgets ---

class ShipPlot(PlotextPlot, can_focus=True):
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
        Binding("plus", "screen.zoom(0.85)", "Zoom", key_display="+-"),
        Binding("minus", "screen.zoom(1.18)", show=False),
        Binding("1", "screen.view(0)", "Vista", key_display="1-5"),
        *[Binding(str(n + 1), f"screen.view({n})", show=False) for n in range(1, 5)],
        Binding("g", f"screen.nudge('kg', {KG_STEP})", "KG", key_display="g/G"),
        Binding("G", f"screen.nudge('kg', {-KG_STEP})", show=False),
        Binding("d", f"screen.nudge('heel', {HEEL_STEP})", "Escora", key_display="a/d"),
        Binding("a", f"screen.nudge('heel', {-HEEL_STEP})", show=False),
        Binding("m", "screen.sea", "Mar"),
        Binding("t", "screen.tables", "Tablas"),
        Binding("h", "screen.send", "A la Hoja"),
        Binding("r", "screen.reset", "Vista inicial"),
    ]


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
    """Datos a la izquierda, barco en el centro e hidrostáticas a la derecha."""

    DEFAULT_CSS = """
    NavalScreen { background: $background; }
    NavalScreen #naval-body { height: 1fr; }
    NavalScreen #naval-inputs { width: 36; border: round $secondary; padding: 0 1; }
    NavalScreen #naval-ship { width: 1fr; border: round $secondary; }
    NavalScreen #naval-ship:focus-within { border: round $accent; }
    NavalScreen #naval-results { width: 36; border: round $secondary; padding: 0 1; }
    NavalScreen #naval-title { height: 1; padding: 0 1; color: $accent; }
    NavalScreen #naval-message { height: auto; padding: 0 1; }
    NavalScreen ShipPlot { height: 1fr; }
    NavalScreen Label { color: $secondary; }
    NavalScreen #naval-help { color: $secondary; }
    NavalScreen TextArea { height: 11; border: none; padding: 0; background: $secondary 20%; }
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
        Binding("f3", "swap", "Barco/resultados"),
        Binding("escape", "close", "Volver"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.shown = 0            # vista elegida, posición en VIEWS
        self.view = VIEW
        self.scale = 1.0          # zoom: menos de 1 acerca
        self.sea = True
        self.phase = 0.0
        self.ship = self.hydro = self.stability = None
        self.message = ("", "data")
        self.failed = False       # los datos de las casillas no valen
        self.timer = None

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
            with Vertical(id="naval-ship"):
                yield Static(id="naval-title", markup=False)
                yield ShipPlot()
                yield Static(id="naval-message")
            with VerticalScroll(id="naval-results", can_focus=False):
                yield Static(id="naval-table")
        yield Footer()

    def on_mount(self) -> None:
        for box in self.query("Input, TextArea"):
            box.cursor_blink = False
        self.app.theme_changed_signal.subscribe(self, lambda _: self.refresh_all())
        self.query_one(ShipPlot).focus()
        self.calculate()
        self.set_interval(1 / FRAMES, self.tick)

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
        """Lee las casillas y calcula; si algo no vale, lo dice y deja el último barco."""
        try:
            offsets = evaluate(self.offsets_text(), dict(self.app.session))
            if not isinstance(offsets, list) and not hasattr(offsets, "tolist"):
                raise ValueError(NOT_A_MATRIX)
            hx, hz = self.field("hx"), self.field("hz")
            hydro = naval.hydrostatics(offsets, hx, hz, rho=self.field("rho"),
                                       rule=self.query_one("#rule", Select).value)
            stability = naval.stability(hydro, self.field("kg"), self.field("heel"))
            ship = naval.hull(offsets, hx, hz, freeboard=self.field("freeboard"))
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

    def action_swap(self) -> None:
        self.toggle_class("-table")

    def action_close(self) -> None:
        """Esc: cierra el desplegable, si no lleva al barco y si no vuelve a la Hoja."""
        if isinstance(self.focused, Select) and self.focused.expanded:
            return
        plot = self.query_one(ShipPlot)
        if self.focused is not None and self.focused is not plot and plot.is_on_screen:
            plot.focus()
        else:
            self.dismiss()

    def action_turn(self, d_elev: float, d_azim: float) -> None:
        if self.shown == 0:
            elev, azim = self.view
            self.view = (max(-90.0, min(90.0, elev + d_elev)), (azim + d_azim + 180) % 360 - 180)
            self.draw()

    def action_zoom(self, factor: float) -> None:
        self.scale = max(0.2, min(3.0, self.scale * factor))
        self.draw()

    def action_view(self, number: int) -> None:
        self.shown = number
        self.draw()

    def action_reset(self) -> None:
        self.view, self.scale = VIEW, 1.0
        self.draw()

    def action_sea(self) -> None:
        self.sea = not self.sea
        self.draw()

    def action_nudge(self, name: str, step: float) -> None:
        """Mueve G o escora el barco: cambia la casilla y calcula ya."""
        try:
            unit = "m" if name == "kg" else "degree"
            value = quantity(self.field(name), unit).to(unit).magnitude + step
        except ValueError:
            return   # la casilla está mal y ya sale el error
        value = max(0, value) if name == "kg" else max(-MAX_HEEL, min(MAX_HEEL, value))
        box = self.query_one(f"#{name}", Input)
        with self.prevent(Input.Changed):
            box.value = f"{round(value, 4):g}"
        self.calculate()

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
        offsets = self.offsets_text()
        if not offsets.isidentifier():
            offsets = sheet.add_line("Y", 1, offsets, SHEET_COMMENT)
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
        """Una imagen del mar, solo si se está viendo."""
        if self.sea and self.shown == 0 and self.ship is not None and self.is_current:
            self.phase = (self.phase + 0.35) % (200 * pi)
            self.draw()

    def draw(self) -> None:
        plot = self.query_one(ShipPlot)
        plot.theme = plotext_theme(self.app)
        plot.plt.clear_figure()
        if self.ship is not None:
            c = plot_colors(self.app)
            title = [self.draw_ship, self.draw_section, self.draw_body_plan,
                     self.draw_waterplane, self.draw_areas][self.shown](plot.plt, c)
            title = title or VIEWS[self.shown]
            self.query_one("#naval-title", Static).update(TITLE_ERROR if self.failed else title)
        plot.refresh()

    def frame(self, plt, points: list, zoom: float = 1.0) -> float:
        """Encuadra unos puntos (u, v) con la misma escala en los dos ejes.

        Devuelve los metros que mide una fila de la terminal. Un carácter tiene 2 × 4
        puntos de braille, que salen cuadrados.
        """
        size = self.query_one(ShipPlot).size
        columns, rows = max(size.width, 10), max(size.height, 5)
        us, vs = [p[0] for p in points], [p[1] for p in points]
        width = max((max(us) - min(us)) * 1.12,
                    (max(vs) - min(vs)) * 1.15 * columns / (2 * rows)) * zoom
        height = width * 2 * rows / columns
        u, v = (max(us) + min(us)) / 2, (max(vs) + min(vs)) / 2
        plt.frame(False)
        plt.xticks([])
        plt.yticks([])
        plt.xlim(u - width / 2, u + width / 2)
        plt.ylim(v - height / 2, v + height / 2)
        return height / rows

    def draw_marks(self, plt, c: dict, place, row: float) -> None:
        """K, B, G, M y F con su altura. place pasa un punto (x, y, z) a la pantalla."""
        H, E = self.hydro, self.stability
        points = {name: place(point) for name, point in naval.marks(H, E).items()}
        color = c[STATE_COLORS[E.state]]
        line(plt, [points["K"], points["M"]], c["dim"])
        line(plt, [points["G"], points["M"]], color)          # GM
        if E.heel.magnitude:
            line(plt, [points["B"], points["M"]], c["series"][3])   # la vertical del empuje
            line(plt, [points["G"], points["Z"]], c["active"])      # el brazo GZ
        texts = {"K": "K", "B": f"B  KB = {quantity_text(H.kb)}",
                 "G": f"G  KG = {quantity_text(E.kg)}", "M": f"M  KM = {quantity_text(H.kmt)}"}
        if E.heel.magnitude:
            texts["Z"] = f"Z  GZ = {quantity_text(E.gz)}"
        colors = {"G": c["active"], "M": color, "B": c["series"][3], "Z": c["active"]}
        white = c["series"][4]
        # F va a la izquierda: su altura es la del mar, y chocaría con las demás.
        u, v = points["F"]
        plt.scatter([u], [v], marker="●", color=white)
        plt.text("F ", u - row / 2, v, color=white, background=c["background"], alignment="right")
        # Las etiquetas, en columna; si dos caen en la misma fila, la de arriba sube.
        column = max(points[name][0] for name in texts) + 1.5 * row
        lowest = -float("inf")
        for name in sorted(texts, key=lambda n: (round(points[n][1], 6), n == "Z")):
            u, v = points[name]
            lowest = max(v, lowest + 1.05 * row)
            tone = colors.get(name, white)
            plt.scatter([u], [v], marker="●", color=tone)
            plt.text(texts[name], column, lowest, color=tone, background=c["background"],
                     alignment="left")

    def draw_ship(self, plt, c: dict) -> str:
        """Vista 1: el barco en 3D, escorado, sobre el mar."""
        ship, heel = self.ship, self.stability.heel.magnitude
        # Con la eslora real, un barco largo sale plano: se acorta solo en el dibujo.
        squeeze = min(1.0, LONGEST * ship.beam / ship.length)
        middle = (ship.xs[0] + ship.xs[-1]) / 2

        def place(point):
            return project(((point[0] - middle) * squeeze, *point[1:]), self.view)

        def solid(point):
            return place(naval.heeled(point, ship.draft, heel))

        # El encuadre no depende del giro ni de la escora: el barco no salta al moverlo.
        half = 0.5 * squeeze * ship.length + 0.25 * ship.beam
        high = max(ship.top + 0.5 * ship.beam, self.hydro.kmt.magnitude)
        center = project((0, 0, high / 2), self.view)
        row = self.frame(plt, [(center[0] - half, center[1] - high * 0.6),
                               (center[0] + half, center[1] + high * 0.6)], self.scale)

        # De atrás adelante: cada cuerpo tapa lo que tiene detrás. La obra viva se ve
        # a través del agua, para que se lean K y B.
        step = row / 5
        sea = [place(p) for p in sea_points(ship, self.phase)] if self.sea else []
        wake = [place(p) for p in wake_points(ship, self.phase)] if self.sea else []
        wet, dry = hull_faces(ship)
        above = trace(visible_edges(dry, solid), step)
        below = trace(visible_edges(wet, solid), step)
        if self.view[0] > 0:   # desde arriba se ven la cubierta y lo que lleva encima
            deck = [solid(p) for p in ship.deck]
            above += trace(list(zip(deck, deck[1:])), step)
            outline = silhouette(deck + [solid(p) for p in ship.waterlines[-1]])
            sea, wake, below = (hide(points, outline) for points in (sea, wake, below))
            for faces in superstructure(ship):
                outline = silhouette([solid(p) for face in faces for p in face])
                sea, wake, above = (hide(points, outline) for points in (sea, wake, above))
                above += trace(visible_edges(faces, solid), step)
        dots(plt, sea, c["series"][2])
        dots(plt, wake, c["series"][4])
        dots(plt, below, c["dim"])
        dots(plt, above, c["data"])
        self.draw_marks(plt, c, place, row)
        if squeeze < 1:
            return TITLE_SQUEEZED.format(VIEWS[0], *self.view, 100 * squeeze)
        return TITLE_3D.format(VIEWS[0], *self.view)

    def draw_section(self, plt, c: dict) -> str:
        """Vista 2: la cuaderna más ancha vista desde popa, con la escora y el brazo GZ."""
        ship, heel = self.ship, self.stability.heel.magnitude
        widest = max(range(len(ship.xs)), key=lambda i: max(ship.offsets[i]))
        section = ship.sections[widest]

        def place(point):
            return project(point, ASTERN)

        outline = [place(naval.heeled(p, ship.draft, heel)) for p in section + section[:1]]
        half = 0.7 * ship.beam
        high = max(ship.top, self.hydro.kmt.magnitude) * 1.05
        row = self.frame(plt, [(-half, 0), (half, high)], self.scale)
        line(plt, [(-half, ship.draft), (half, ship.draft)], c["series"][2])
        line(plt, outline, c["data"])
        self.draw_marks(plt, c, place, row)
        return SECTION_TITLE

    def draw_body_plan(self, plt, c: dict) -> str:
        """Vista 3: caja de cuadernas, con las de popa a la izquierda y las de proa a la derecha."""
        ship = self.ship
        half = 0.6 * ship.beam
        row = self.frame(plt, [(-half, 0), (half, ship.top)], self.scale)
        line(plt, [(-half, ship.draft), (half, ship.draft)], c["series"][2])
        line(plt, [(0, 0), (0, ship.top)], c["dim"])
        middle = (len(ship.xs) - 1) / 2
        for i, section in enumerate(ship.sections):
            port = [(y, z) for _, y, z in section[: len(section) // 2]]
            for side in ([-1] if i < middle else [1] if i > middle else [-1, 1]):
                line(plt, [(side * y, z) for y, z in port], c["active" if i == middle else "data"])
                plt.text(str(i), side * port[0][0], ship.top + 0.6 * row, color=c["dim"],
                         background=c["background"])
        return BODY_TITLE

    def draw_waterplane(self, plt, c: dict) -> str:
        """Vista 4: la flotación en planta, con su centro F y la maestra."""
        ship, H = self.ship, self.hydro
        for points in ship.waterlines[:-1]:
            line(plt, [(x, y) for x, y, _ in points], c["dim"])
        line(plt, [(x, y) for x, y, _ in ship.waterlines[-1]], c["data"])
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
