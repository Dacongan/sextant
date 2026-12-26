"""Pantalla de psicrometría (Ctrl+P): entradas a la izquierda, diagrama psicrométrico en el centro y tabla a la derecha.

Todo el cálculo está en modules/psychro.py; aquí solo se dibuja.
"""

from functools import lru_cache

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import (
    Button, Checkbox, DataTable, Input, Label, OptionList, Select, Static,
)
from textual_plotext import PlotextPlot

from sextant.evaluator import parse_assignments
from sextant.i18n import tr
from sextant.names import shown_name
from sextant.modules import psychro
from sextant.modules.plot_format import set_axes
from sextant.modules.psychro_format import air_rows
from sextant.sheet import bracket_units
from sextant.tui.key_bar import KeyFooter
from sextant.tui.module_tab import Datum, SheetForm, one_panel
from sextant.tui.theme import plot_colors, plotext_theme, text_colors

OPTIONAL_LINES = {"h": "h", "Twb": tr("T húmeda"), "v": "v"}
ATMOSPHERE_PA = 101325.0
AXIS_LABELS = (tr("T seca [°C]"), tr("W [g/kg a.s.]"))
CHART_TITLE = tr("Diagrama psicrométrico · P = {:.4g} kPa")


@lru_cache(maxsize=8)
def cached_chart(pressure_pa: float):
    """Las líneas del diagrama solo dependen de la presión: se calculan una vez."""
    return psychro.chart(P=f"{pressure_pa} Pa")


def sheet_call(entry: dict) -> str:
    """La llamada que reproduce el estado en la Hoja: aire(T=25 [C], HR=50)."""
    args = [f"{shown_name(name)}={bracket_units(value)}" for name, value in entry["props"].items()]
    for name, value in entry["where"].items():
        args.append(f"{'altitude' if name == 'altitud' else name}={bracket_units(value)}")
    return f"{shown_name('aire')}({', '.join(args)})"


class PsychroView(Horizontal):
    """Vista dividida de psicrometría."""

    DEFAULT_CSS = """
    PsychroView #psychro-inputs { width: 32; border: round $secondary; padding: 0 1; }
    PsychroView #psychro-diagram { width: 1fr; border: round $secondary; }
    PsychroView #psychro-table { width: 52; border: round $secondary; }
    PsychroView Label { color: $secondary; margin-top: 1; }
    PsychroView Button { width: 100%; margin-top: 1; }
    PsychroView #psychro-history { height: 1fr; border: none; background: $background; }
    PsychroView #lines { height: 1; }
    PsychroView Checkbox { border: none; padding: 0 1 0 0; background: $background; }
    PsychroView PlotextPlot { height: 1fr; }
    PsychroView #psychro-title { padding: 0 1; color: $accent; }
    PsychroView #psychro-message { padding: 0 1; text-wrap: nowrap; text-overflow: ellipsis; }
    PsychroView DataTable { height: 1fr; background: $background; }
    PsychroView #psychro-process { padding: 0 1; height: auto; }
    PsychroView #psychro-inputs Label { width: 100%; }
    PsychroView #psychro-inputs Label:first-child { margin-top: 0; }
    PsychroView #air1 { margin-bottom: 1; }

    /* Terminal estrecha: datos a la izquierda; diagrama y tabla, uno encima del otro. */
    .-narrow PsychroView, .-medium PsychroView { layout: grid; grid-size: 2 2; grid-rows: 1fr 1fr;
                                       grid-columns: 32 1fr; }
    .-narrow PsychroView { grid-columns: 26 1fr; }
    .-narrow PsychroView #psychro-inputs, .-medium PsychroView #psychro-inputs { row-span: 2; width: 100%; }
    .-narrow PsychroView #psychro-diagram, .-medium PsychroView #psychro-diagram { width: 100%; }
    .-narrow PsychroView #psychro-table, .-medium PsychroView #psychro-table { width: 100%; }
    /* Y si además es baja, solo uno de los dos: el diagrama o, con Ctrl+T o al calcular, la tabla. */
    .-short.-narrow PsychroView, .-short.-medium PsychroView {
        grid-size: 2 1; grid-rows: 1fr; }
    .-short.-narrow PsychroView #psychro-inputs, .-short.-medium PsychroView #psychro-inputs {
        row-span: 1; }
    .-short.-narrow PsychroView #psychro-table, .-short.-medium PsychroView #psychro-table {
        display: none; }
    .-short.-narrow PsychroView.-table #psychro-table, .-short.-medium PsychroView.-table #psychro-table {
        display: block; }
    .-short.-narrow PsychroView.-table #psychro-diagram, .-short.-medium PsychroView.-table #psychro-diagram {
        display: none; }
    .-wide PsychroView #psychro-table { width: 46; }
    """

    SCOPED_CSS = False   # los estilos miran el tamaño de la pantalla (.-narrow, .-medium)

    BINDINGS = [
        Binding("e", "export", tr("Exportar diagrama")),
        Binding("ctrl+t", "swap", tr("Diagrama/tabla")),
        Binding("f3", "swap", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.history: list[dict] = []   # {"n", "label", "state"}
        self.current: dict | None = None
        self.pressure_pa = ATMOSPHERE_PA   # presión del diagrama
        self.ready = False    # CoolProp cargado: hasta entonces no se dibuja (no se bloquea)

    def compose(self) -> ComposeResult:
        with Vertical(id="psychro-inputs") as inputs:
            inputs.border_title = tr("Psicrometría")
            yield Label(tr("Datos: T Twb Tdp HR W h v"))
            yield Input(placeholder="T=25 C", id="air1", compact=True)
            yield Input(placeholder=tr("HR") + "=50", id="air2", compact=True)
            yield Label(tr("P o altitud · vacía: 1 atm"))
            yield Input(placeholder=tr("altitud=1500"), id="air-pressure", compact=True)
            yield Button(tr("Calcular"), id="air-calculate")
            yield Label(tr("Historial"))
            yield OptionList(id="psychro-history")
        with Vertical(id="psychro-diagram"):
            with Horizontal(id="lines"):
                yield Checkbox(tr("unir estados"), value=True, id="join")
                for key, label in OPTIONAL_LINES.items():
                    yield Checkbox(label, value=key == "h", id=f"show-{key}")
            yield PlotextPlot()
        with Vertical(id="psychro-table"):
            yield Static(tr("Escribe dos datos y pulsa Enter"), id="psychro-title")
            yield Static("", id="psychro-message")
            yield DataTable(cursor_type="cell")
            yield Static("", id="psychro-process")

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.draw())
        # El diagrama sale sin datos, a 1 atm; las líneas necesitan CoolProp (~1 s).
        self.run_worker(self._load_chart, thread=True)

    def _load_chart(self) -> None:
        cached_chart(ATMOSPHERE_PA)
        self.app.call_from_thread(self._ready)

    def _ready(self) -> None:
        if not self.query(PlotextPlot):   # la app se ha cerrado mientras cargaba CoolProp
            return
        self.ready = True
        self.draw()

    def same_pressure(self, state) -> bool:
        return abs(state.P.to("Pa").magnitude - self.pressure_pa) < 1e-3

    def shown_entry(self) -> dict | None:
        """El estado activo, si está a la presión del diagrama; si no, el diagrama va sin él."""
        if self.current is not None and self.same_pressure(self.current["state"]):
            return self.current
        return None

    # --- Terminal pequeña: diagrama o tabla ---

    def check_action(self, action: str, parameters: tuple) -> bool:
        """Ctrl+T solo sale en el pie si no caben los dos a la vez."""
        return action != "swap" or one_panel(self.screen)

    def action_swap(self) -> None:
        self.toggle_class("-table")

    def on_resize(self) -> None:
        self.call_after_refresh(self.refresh_bindings)

    # --- Entradas ---

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.calculate()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "air-calculate":
            self.calculate()

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        self.draw()

    def calculate(self) -> None:
        """Lee las entradas, calcula el estado del aire y lo añade al historial."""
        texts = [box.value.strip() for box in self.query("#air1, #air2").results(Input)
                 if box.value.strip()]
        pressure_text = self.query_one("#air-pressure", Input).value.strip()
        try:
            props = parse_assignments(texts)
            where = parse_assignments([pressure_text]) if pressure_text else {}
            if set(where) - {"P", "altitud"}:
                raise ValueError(tr("En la presión escribe P=... o altitud=..."))
            if not texts:   # sin datos: solo el diagrama a esa presión
                self.pressure_pa = psychro._pressure(where.get("P"), where.get("altitud"))
                self.draw()
                return
            state = psychro.air(P=where.get("P"), altitude=where.get("altitud"), **props)
        except ValueError as error:
            self.show_message(f"Error: {error}", "error")
            return

        n = len(self.history) + 1
        label = " ".join(text.replace(" ", "") for text in texts)
        entry = {"n": n, "label": label, "props": props, "where": where, "state": state}
        self.history.append(entry)
        self.query_one("#psychro-history", OptionList).add_option(f"{n} ● {label}")
        self.show(entry)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.show(self.history[event.option_index])

    # --- Salida ---

    def show_message(self, text: str, role: str) -> None:
        """Aviso bajo el título, con el color de su papel en el tema (data, active, error)."""
        self.query_one("#psychro-message", Static).update(
            Text(text, style=text_colors(self.app)[role]))

    def show(self, entry: dict) -> None:
        """Muestra un estado del historial en la tabla y en el diagrama (a su presión)."""
        self.add_class("-table")   # si solo cabe un panel, el del resultado
        self.current = entry
        state = entry["state"]
        self.pressure_pa = state.P.to("Pa").magnitude
        pressure = f"{state.P.to('kPa').magnitude:.5g} kPa"
        self.query_one("#psychro-title", Static).update(tr("{} · aire húmedo a {}",
                                                           entry['n'], pressure))
        self.show_message(tr("Enter en la tabla: enviar el estado a la Hoja"), "data")
        table = self.query_one(DataTable)
        table.clear(columns=True)
        table.add_columns("", tr("valor"), tr("unidad"))
        for attr, label, value, unit in air_rows(state):
            table.add_row(label, value, unit, key=attr)
        self.query_one("#psychro-process", Static).update(self.process_text(entry))
        self.draw()

    def action_export(self) -> None:
        """e: abre la carta en el visor, con los estados a la misma presión, para exportarla."""
        states = [e["state"] for e in self.history if self.same_pressure(e["state"])]
        try:   # sin estados a esa presión: el diagrama vacío
            plot = psychro.diagram(states) if states else \
                psychro.diagram(P=f"{self.pressure_pa} Pa")
        except ValueError as error:
            self.show_message(f"Error: {error}", "error")
            return
        from sextant.tui.plot_view import PlotScreen

        self.app.push_screen(PlotScreen(plot, file_name=tr("carta.pdf"), ask_file=True))

    def previous(self, entry: dict) -> dict | None:
        """Estado anterior del historial a la misma presión (el proceso parte de él)."""
        if entry["n"] < 2:
            return None
        before = self.history[entry["n"] - 2]
        same = abs((before["state"].P - entry["state"].P).to("Pa").magnitude) < 1e-3
        return before if same else None

    def process_text(self, entry: dict) -> Text:
        """Balance por kg de aire seco desde el estado anterior."""
        before = self.previous(entry)
        if before is None:
            return Text("")
        try:
            r = psychro.process(before["state"], entry["state"], 1)   # 1 kg/s → kW = kJ/kg
        except ValueError:
            return Text("")
        dW = 1000 * (entry["state"].W - before["state"].W)
        lines = [
            tr("q sensible  {:.5g} kJ/kg", r.Qs.magnitude),
            tr("q latente   {:.5g} kJ/kg", r.Ql.magnitude),
            tr("q total     {:.5g} kJ/kg", r.Q.magnitude),
            f"ΔW          {dW:.5g} g/kg",
        ]
        if r.SHF is not None:
            lines.append(f"SHF         {r.SHF:.4g}")
        text = Text(tr("Proceso {} → {}", before['n'], entry['n']), style=text_colors(self.app)["active"])
        text.append(tr(" (por kg de aire seco)\n") + "\n".join(lines))
        return text

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        """Enter en la tabla: escribe en la Hoja la línea a1 = aire(...) "Psicro"."""
        if self.current is None:
            return
        sheet = self.app.query_one("SheetTab")
        name = sheet.add_line("a", self.current["n"], sheet_call(self.current), tr("Psicro"))
        self.show_message(tr("{} → Hoja (usa {}.h, proceso({}, ...))", name, name, name), "active")

    def draw(self) -> None:
        """Diagrama psicrométrico a su presión, con los estados del historial a esa presión."""
        plot = self.query_one(PlotextPlot)
        plot.theme = plotext_theme(self.app)
        plt = plot.plt
        plt.clear_figure()
        if not self.ready:
            plot.refresh()
            return
        lines = cached_chart(round(self.pressure_pa, 3))
        c = plot_colors(self.app)

        for key in OPTIONAL_LINES:
            if self.query_one(f"#show-{key}", Checkbox).value:
                for _, points in lines[key]:
                    if points:
                        plt.plot([p[0] for p in points], [p[1] for p in points], color=c["faint"], marker="braille")
        placed = []   # etiquetas ya puestas, para no pisarlas
        for label, points in lines["HR"]:
            if points:
                color = c["data"] if label == "100 %" else c["dim"]
                plt.plot([p[0] for p in points], [p[1] for p in points], color=color, marker="braille")
                # La etiqueta, un poco antes del final de la curva (en el borde se corta).
                x, y = points[max(0, len(points) - 4)]
                if all(abs(x - px) > 4 or abs(y - py) > 2 for px, py in placed):
                    plt.text(label.replace(" ", ""), x, y, color=c["dim"], background=c["background"])
                    placed.append((x, y))

        # Estados a la misma presión, numerados y (si se pide) unidos en orden.
        current = self.shown_entry()
        same = [e for e in self.history if self.same_pressure(e["state"])]
        points = [psychro.chart_point(e["state"]) for e in same]
        if self.query_one("#join", Checkbox).value and len(points) > 1:
            plt.plot([p[0] for p in points], [p[1] for p in points], color=c["data"], marker="braille")
        for e, (x, y) in zip(same, points):
            if e is current:
                plt.scatter([x], [y], color=c["active"], marker="●")
            else:
                plt.scatter([x], [y], color=c["data"], marker="•")
                plt.text(str(e["n"]), x, y, color=c["data"], background=c["background"])

        plt.title(CHART_TITLE.format(self.pressure_pa / 1000))
        # Los límites de la carta (los de psychro.chart), ampliados si un estado cae fuera.
        set_axes(plt, [], [], AXIS_LABELS,
                 xlim=(min([-10] + [x for x, _ in points]), max([50] + [x for x, _ in points])),
                 ylim=(0, max([30] + [y for _, y in points])))
        plot.refresh()


class PsychroScreen(Screen):
    """Psicrometría a pantalla completa, encima de la Hoja."""

    BINDINGS = [Binding("escape", "close", tr("Volver"))]

    def compose(self) -> ComposeResult:
        yield PsychroView()
        yield KeyFooter()

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False   # el parpadeo obliga a redibujar sin parar
        self.query(Input).first().focus()

    def action_close(self) -> None:
        self.dismiss()


# --- Formulario del menú de funciones (Ctrl+F en la Hoja) ---

# Unidad habitual de cada dato, como se escribe en la Hoja (HR va en %, sin unidad).
FORM_UNITS = {"T": "C", "HR": "", "Twb": "C", "Tdp": "C", "W": "kg/kg",
              "h": "kJ/kg", "v": "m^3/kg"}
FORM_WHERE_UNITS = {"P": "kPa", "altitude": "m"}
# Lo que se puede pedir del estado; "" inserta el estado entero.
FORM_OUTPUTS = [
    (tr("estado entero (a1.h, a1.W...)"), ""), (tr("h  entalpía"), "h"),
    (tr("W  humedad absoluta"), "W"), (tr("HR  humedad relativa"), "HR"), (tr("T  temperatura seca"), "T"),
    (tr("Twb  temperatura húmeda"), "Twb"), (tr("Tdp  temperatura de rocío"), "Tdp"),
    (tr("v  volumen específico"), "v"), (tr("rho  densidad"), "rho"),
    (tr("pv  presión de vapor"), "pv"), (tr("cp  calor específico"), "cp"),
]
FORM_TITLE = tr("aire: estado del aire húmedo con CoolProp")
FORM_OUTPUT = tr("Propiedad que se calcula")
FORM_DATA = tr("Dos datos (HR en %)")
FORM_WHERE = tr("Presión o altitud · vacía: 1 atm")
FORM_NEED_DATA = tr("Escribe el valor de los dos datos")
FORM_SAME_DATUM = tr("Los dos datos deben ser propiedades distintas")


class PsychroForm(SheetForm):
    """Formulario de aire(...): propiedad, dos datos y la presión o la altitud."""

    def heading(self) -> str:
        return FORM_TITLE

    def fields(self) -> ComposeResult:
        yield Label(FORM_OUTPUT)
        yield Select(FORM_OUTPUTS, value="", allow_blank=False, id="form-output", compact=True)
        yield Label(FORM_DATA)
        yield Datum(FORM_UNITS, "T")
        yield Datum(FORM_UNITS, "HR")
        yield Label(FORM_WHERE)
        yield Datum(FORM_WHERE_UNITS, "P")

    def output(self) -> str:
        return str(self.query_one("#form-output", Select).value)

    def prefix(self) -> str:
        return self.output() or "a"

    def call(self) -> str:
        (name1, value1), (name2, value2), (where, value3) = (d.read() for d in self.query(Datum))
        if not value1 or not value2:
            raise ValueError(FORM_NEED_DATA)
        if name1 == name2:
            raise ValueError(FORM_SAME_DATUM)
        args = [f"{shown_name(name1)}={value1}", f"{shown_name(name2)}={value2}"]
        if value3:
            args.append(f"{where}={value3}")
        call = f"{shown_name('aire')}({', '.join(args)})"
        return f"{call}.{shown_name(self.output())}" if self.output() else call
