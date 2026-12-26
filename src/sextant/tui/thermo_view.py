"""Pantalla de termodinámica (Ctrl+P): entradas a la izquierda, diagrama en el centro y tabla a la derecha.

Todo el cálculo está en modules/thermo.py; aquí solo se dibuja.
"""

from functools import lru_cache

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.suggester import SuggestFromList
from textual.widgets import (
    Button, DataTable, Input, Label, OptionList, RadioButton, RadioSet, Select, Static,
)
from textual_plotext import PlotextPlot

from sextant.evaluator import parse_assignments
from sextant.i18n import tr
from sextant.names import shown_name
from sextant.modules import thermo
from sextant.modules.thermo_format import (
    saturation_notes, saturation_rows, state_rows, thermo_title,
)
from sextant.menu import quote
from sextant.modules.plot_format import axis_values, set_axes
from sextant.sheet import bracket_units
from sextant.tui.fluid_catalog import FluidField
from sextant.tui.key_bar import KeyFooter
from sextant.tui.module_tab import Datum, SheetForm, one_panel
from sextant.tui.theme import plot_colors, plotext_theme, text_colors

AXIS_LABELS = {
    "T-s": ("s [kJ/kg·K]", "T [°C]"),
    "p-h": ("h [kJ/kg]", "P [bar]"),
    "P-v": ("v [m³/kg]", "P [bar]"),
    "h-s": ("s [kJ/kg·K]", "h [kJ/kg]"),
}
LOG_AXES = {"p-h": ("y",), "P-v": ("x", "y")}
FLUID_DELAY = 0.4   # s sin teclear en la casilla del fluido antes de dibujar su campana

def sheet_call(entry: dict) -> str:
    """La llamada que reproduce el estado en la Hoja: estado('Water', P=10 [bar], T=300 [C])."""
    result = entry["result"]
    function = "estado" if hasattr(result, "phase") else "sat"
    args = [f"'{result.fluid}'"]
    if entry["ref"] != "ASHRAE":
        args.append(f"ref='{entry['ref']}'")
    args += [f"{name}={bracket_units(value)}" for name, value in entry["props"].items()]
    return f"{shown_name(function)}({', '.join(args)})"


@lru_cache(maxsize=32)
def cached_dome(fluid: str, diagram: str, ref: str):
    """La campana no cambia mientras no cambie el fluido: se calcula una vez."""
    return thermo.dome(fluid, diagram, ref)


def states_of(result) -> list:
    """Estados que se marcan en el diagrama: uno, o líquido y vapor en saturación."""
    return [result] if hasattr(result, "phase") else [result.liquid, result.vapor]


class ThermoView(Horizontal):
    """Vista dividida de termodinámica."""

    DEFAULT_CSS = """
    ThermoView #thermo-inputs { width: 32; border: round $secondary; padding: 0 1; }
    ThermoView #thermo-diagram { width: 1fr; border: round $secondary; }
    ThermoView #thermo-table { width: 52; border: round $secondary; }
    ThermoView Label { color: $secondary; margin-top: 1; }
    ThermoView #thermo-inputs Label { width: 100%; }
    ThermoView #thermo-inputs Label:first-child { margin-top: 0; }
    ThermoView #prop1 { margin-bottom: 1; }
    ThermoView Button { width: 100%; margin-top: 1; }
    ThermoView #history { height: 1fr; border: none; background: $background; }
    ThermoView RadioSet { layout: horizontal; border: none; background: $background; width: 100%; }
    ThermoView PlotextPlot { height: 1fr; }
    ThermoView #title { padding: 0 1; color: $accent; }
    ThermoView #message { padding: 0 1; }
    ThermoView DataTable { height: 1fr; background: $background; }
    ThermoView #hint { color: $secondary; padding: 0 1; text-wrap: nowrap; text-overflow: ellipsis; }

    /* Terminal estrecha: datos a la izquierda; diagrama y tabla, uno encima del otro. */
    .-narrow ThermoView, .-medium ThermoView { layout: grid; grid-size: 2 2; grid-rows: 1fr 1fr;
                                       grid-columns: 32 1fr; }
    .-narrow ThermoView { grid-columns: 26 1fr; }
    .-narrow ThermoView #thermo-inputs, .-medium ThermoView #thermo-inputs { row-span: 2; width: 100%; }
    .-narrow ThermoView #thermo-diagram, .-medium ThermoView #thermo-diagram { width: 100%; }
    .-narrow ThermoView #thermo-table, .-medium ThermoView #thermo-table { width: 100%; }
    .-narrow ThermoView RadioSet, .-narrow ThermoView RadioButton { padding: 0; }
    .-narrow ThermoView .catalog-button { display: none; }
    /* Y si además es baja, solo uno de los dos: el diagrama o, con Ctrl+T o al calcular, la tabla. */
    .-short.-narrow ThermoView, .-short.-medium ThermoView {
        grid-size: 2 1; grid-rows: 1fr; }
    .-short.-narrow ThermoView #thermo-inputs, .-short.-medium ThermoView #thermo-inputs {
        row-span: 1; }
    .-short.-narrow ThermoView #thermo-table, .-short.-medium ThermoView #thermo-table {
        display: none; }
    .-short.-narrow ThermoView.-table #thermo-table, .-short.-medium ThermoView.-table #thermo-table {
        display: block; }
    .-short.-narrow ThermoView.-table #thermo-diagram, .-short.-medium ThermoView.-table #thermo-diagram {
        display: none; }
    .-wide ThermoView #thermo-table { width: 46; }
    """

    SCOPED_CSS = False   # los estilos miran el tamaño de la pantalla (.-narrow, .-medium)

    BINDINGS = [
        Binding("e", "export", tr("Exportar diagrama")),
        Binding("ctrl+t", "swap", tr("Diagrama/tabla")),
        Binding("f3", "swap", show=False),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.history: list[dict] = []   # {"n", "fluid", "ref", "label", "result"}
        self.current: dict | None = None
        self.diagram = "T-s"
        self.fluid = tr("agua")   # el fluido del diagrama: el último válido de la casilla
        self.fluid_timer = None
        self.ready = False    # CoolProp cargado: hasta entonces no se dibuja (no se bloquea)

    def compose(self) -> ComposeResult:
        with Vertical(id="thermo-inputs") as inputs:
            inputs.border_title = tr("Termodinámica")
            yield Label(tr("Fluido"))
            yield FluidField(Input(value=tr("agua"), id="fluid", compact=True))
            yield Label(tr("Referencia (refrigerantes)"))
            yield Select([(r, r) for r in thermo.REFERENCES], value="ASHRAE",
                         allow_blank=False, id="ref", compact=True)
            yield Label(tr("Propiedades"))
            yield Input(placeholder="P=10 bar", id="prop1", compact=True)
            yield Input(placeholder=tr("T=300 C (vacía: sat.)"), id="prop2", compact=True)
            yield Button(tr("Calcular"), id="calculate")
            yield Label(tr("Historial"))
            yield OptionList(id="history")
        with Vertical(id="thermo-diagram"):
            with RadioSet(id="diagrams"):
                for name in thermo.DIAGRAMS:
                    yield RadioButton(name, value=name == self.diagram)
            yield PlotextPlot()
        with Vertical(id="thermo-table"):
            yield Static(tr("Escribe dos propiedades y pulsa Enter"), id="title")
            yield Static("", id="message")
            yield DataTable(cursor_type="cell", zebra_stripes=False)
            yield Static(tr("Enter en la tabla: enviar el estado a la Hoja"), id="hint")

    def on_mount(self) -> None:
        # La lista de fluidos necesita CoolProp (~1 s): se carga sin bloquear la interfaz.
        # También la primera campana, que se dibuja sin datos.
        self.run_worker(self._load_fluid_names, thread=True)
        self.app.theme_changed_signal.subscribe(self, lambda _: self.draw())

    def _load_fluid_names(self) -> None:
        names = [name for group in thermo.fluids().values() for name in group]
        names += list(thermo.ALIASES)
        suggester = SuggestFromList(names, case_sensitive=False)
        self.app.call_from_thread(setattr, self.query_one("#fluid", Input), "suggester", suggester)
        cached_dome(self.fluid, self.diagram, "ASHRAE")
        self.app.call_from_thread(self._ready)

    def _ready(self) -> None:
        if not self.query(PlotextPlot):   # la app se ha cerrado mientras cargaba CoolProp
            return
        self.ready = True
        self.draw()

    def on_input_changed(self, event: Input.Changed) -> None:
        """Al cambiar el fluido (a mano o con el catálogo), su campana al dejar de teclear."""
        if event.input.id != "fluid":
            return
        if self.fluid_timer is not None:
            self.fluid_timer.stop()
        self.fluid_timer = self.set_timer(FLUID_DELAY, self.fluid_changed)

    def fluid_changed(self) -> None:
        """Dibuja la campana del fluido de la casilla, si existe (mientras se escribe, no avisa)."""
        text = self.query_one("#fluid", Input).value.strip() or "agua"
        try:
            if thermo.resolve(text) == thermo.resolve(self.fluid):
                return
        except ValueError:
            return
        self.fluid = text
        self.draw()

    def shown_entry(self) -> dict | None:
        """El estado activo, si es del fluido del diagrama; si no, el diagrama va sin estado."""
        if self.current is None:
            return None
        same = thermo.resolve(self.current["fluid"]) == thermo.resolve(self.fluid)
        return self.current if same else None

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
        if event.button.id == "calculate":
            self.calculate()

    def on_select_changed(self, event: Select.Changed) -> None:
        if self.shown_entry() is not None:   # al cambiar la referencia se recalcula el estado
            self.calculate()
        else:
            self.draw()

    def calculate(self) -> None:
        """Lee las entradas, calcula el estado (o la saturación) y lo añade al historial."""
        fluid = self.query_one("#fluid", Input).value.strip() or "agua"
        ref = str(self.query_one("#ref", Select).value)
        texts = [box.value.strip() for box in self.query("#prop1, #prop2").results(Input)
                 if box.value.strip()]
        if not texts:   # sin propiedades: solo la campana del fluido
            try:
                thermo.resolve(fluid)
            except ValueError as error:
                self.show_message(f"Error: {error}", "error")
                return
            self.fluid = fluid
            self.draw()
            return
        try:
            props = parse_assignments(texts)
            if len(props) == 1:
                result = thermo.saturation(fluid, ref, **props)
            else:
                result = thermo.state(fluid, ref, **props)
        except ValueError as error:
            self.show_message(f"Error: {error}", "error")
            return

        n = len(self.history) + 1
        label = " ".join(text.replace(" ", "") for text in texts)   # "P=10bar T=300C"
        entry = {"n": n, "fluid": fluid, "ref": ref, "label": label, "props": props,
                 "result": result}
        self.history.append(entry)
        self.query_one("#history", OptionList).add_option(
            f"{n} ● {result.fluid}  {entry['label']}")
        self.show(entry)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.show(self.history[event.option_index])

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        self.diagram = str(event.pressed.label)
        self.draw()

    # --- Salida ---

    def show_message(self, text: str, role: str) -> None:
        """Aviso bajo el título, con el color de su papel en el tema (data, active, error)."""
        self.query_one("#message", Static).update(Text(text, style=text_colors(self.app)[role]))

    def show(self, entry: dict) -> None:
        """Muestra un estado del historial en la tabla y en el diagrama (de su fluido)."""
        if self.fluid_timer is not None:   # si no, el diagrama volvería al fluido de la casilla
            self.fluid_timer.stop()
            self.fluid_timer = None
        self.add_class("-table")   # si solo cabe un panel, el del resultado
        self.current = entry
        self.fluid = entry["fluid"]
        result = entry["result"]
        self.query_one("#title", Static).update(f"{entry['n']} · {thermo_title(result)}")
        notes = saturation_notes(result) if not hasattr(result, "phase") else []
        self.show_message("   ".join(notes), "data")
        self.fill_table(result)
        self.draw()

    def fill_table(self, result) -> None:
        table = self.query_one(DataTable)
        table.clear(columns=True)
        if hasattr(result, "phase"):
            table.add_columns("", tr("valor"), tr("unidad"))
            for attr, label, value, unit in state_rows(result):
                table.add_row(label, value, unit, key=attr)
        else:
            table.add_columns("", tr("líquido (f)"), tr("vapor (g)"), "fg", tr("unidad"))
            for attr, label, f, g, fg, unit in saturation_rows(result):
                table.add_row(label, f, g, fg, unit, key=attr)

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        """Enter en la tabla: escribe en la Hoja la línea e1 = estado(...) "Termo"."""
        if self.current is None:
            return
        sheet = self.app.query_one("SheetTab")
        name = sheet.add_line("e", self.current["n"], sheet_call(self.current), tr("Termo"))
        self.show_message(tr("{} → Hoja (usa {}.h, {}.s...)", name, name, name), "active")

    def action_export(self) -> None:
        """e: abre el diagrama en el visor, con los estados del mismo fluido, para exportarlo."""
        entry = self.shown_entry()
        try:
            if entry is None:   # sin estado: la campana sola
                plot = thermo.diagram(diagram=self.diagram, fluid=self.fluid,
                                      ref=str(self.query_one("#ref", Select).value))
            else:
                fluid, ref = entry["result"].fluid, entry["ref"]
                states = [e["result"] for e in self.history
                          if e["result"].fluid == fluid and e["ref"] == ref]
                plot = thermo.diagram(states, self.diagram)
        except ValueError as error:
            self.show_message(f"Error: {error}", "error")
            return
        from sextant.tui.plot_view import PlotScreen

        name = self.diagram.replace("-", "").lower() + ".pdf"   # ts.pdf, ph.pdf...
        self.app.push_screen(PlotScreen(plot, file_name=name, ask_file=True))

    def draw(self) -> None:
        """Campana del fluido; con un estado suyo, también su isolínea y el historial."""
        plot = self.query_one(PlotextPlot)
        plot.theme = plotext_theme(self.app)
        plt = plot.plt
        plt.clear_figure()
        if not self.ready:
            plot.refresh()
            return
        entry, diagram = self.shown_entry(), self.diagram
        fluid = self.fluid
        ref = entry["ref"] if entry else str(self.query_one("#ref", Select).value)
        try:
            liquid, vapor = cached_dome(fluid, diagram, ref)
            line = thermo.isoline(fluid, states_of(entry["result"])[0], diagram, ref) \
                if entry else []
        except ValueError as error:
            self.show_message(tr("Error al dibujar: {}", error), "error")
            plot.refresh()
            return

        c = plot_colors(self.app)
        log = LOG_AXES.get(diagram, ())

        def curve(points: list) -> tuple[list, list]:
            """Las coordenadas como se dibujan: en los ejes log, su log10."""
            return (axis_values([p[0] for p in points], "x" in log),
                    axis_values([p[1] for p in points], "y" in log))

        bell = liquid + vapor[::-1]   # la campana como una sola línea
        plt.plot(*curve(bell), color=c["dim"], marker="braille")
        drawn = list(bell)
        if line:
            plt.plot(*curve(line), color=c["data"], marker="braille")
            drawn += line

        if entry:
            for other in self.history:
                same = other["fluid"] == entry["fluid"] and other["ref"] == ref \
                    and other is not entry
                if same:
                    for st in states_of(other["result"]):
                        point = thermo.coords(st, diagram)
                        (x,), (y,) = curve([point])
                        plt.scatter([x], [y], color=c["data"], marker="•")
                        plt.text(str(other["n"]), x, y, color=c["data"], background=c["background"])
                        drawn.append(point)
            for st in states_of(entry["result"]):
                point = thermo.coords(st, diagram)
                plt.scatter(*curve([point]), color=c["active"], marker="●")
                drawn.append(point)

        plt.title(f"{thermo.resolve(fluid).removesuffix('.mix')} · {diagram}")
        set_axes(plt, [p[0] for p in drawn], [p[1] for p in drawn], AXIS_LABELS[diagram],
                 xlog="x" in log, ylog="y" in log)
        plot.refresh()


class ThermoScreen(Screen):
    """Termodinámica a pantalla completa, encima de la Hoja."""

    BINDINGS = [Binding("escape", "close", tr("Volver"))]

    def compose(self) -> ComposeResult:
        yield ThermoView()
        yield KeyFooter()

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False   # el parpadeo obliga a redibujar sin parar
        self.query(Input).first().focus()

    def action_close(self) -> None:
        self.dismiss()


# --- Formulario del menú de funciones (Ctrl+F en la Hoja) ---

# Unidad habitual de cada dato, como se escribe en la Hoja.
FORM_UNITS = {"P": "bar", "T": "C", "h": "kJ/kg", "s": "kJ/kg·K", "u": "kJ/kg",
              "v": "m^3/kg", "rho": "kg/m^3", "x": ""}
# Lo que se puede pedir del estado; "" inserta el estado entero.
FORM_OUTPUTS = [
    (tr("estado entero (e1.h, e1.s...)"), ""), (tr("h  entalpía"), "h"), (tr("s  entropía"), "s"),
    (tr("T  temperatura"), "T"), (tr("P  presión"), "P"), (tr("v  volumen específico"), "v"),
    (tr("u  energía interna"), "u"), (tr("x  título"), "x"), (tr("rho  densidad"), "rho"),
    (tr("cp  calor específico"), "cp"), (tr("cv  calor específico a v cte."), "cv"),
    (tr("mu  viscosidad"), "mu"), (tr("k  conductividad"), "k"),
]
FORM_TITLE = tr("estado: propiedades de un fluido con CoolProp")
FORM_FLUID = tr("Sustancia (agua, R134a…) · Ctrl+L: lista")
FORM_OUTPUT = tr("Propiedad que se calcula")
FORM_DATA = tr("Datos · con uno solo, saturación")
FORM_REF = tr("Referencia (refrigerantes)")
FORM_NEED_FLUID = tr("Escribe la sustancia")
FORM_NEED_DATUM = tr("Escribe el valor del primer dato")
FORM_SAT_WHOLE = tr("En saturación se inserta la tabla entera: elige «estado entero»")
FORM_SAME_DATUM = tr("Los dos datos deben ser propiedades distintas")
# Lo que cambia en el formulario del gas ideal: sin título x, sin saturación y con γ y R.
IDEAL_UNITS = {name: unit for name, unit in FORM_UNITS.items() if name != "x"}
IDEAL_OUTPUTS = [(text, name) for text, name in FORM_OUTPUTS if name not in ("x", "mu", "k")] + [
    (tr("gamma  cp/cv"), "gamma"), (tr("R  constante del gas"), "R"),
]
IDEAL_TITLE = tr("gas_ideal: propiedades de un gas ideal con cp variable")
IDEAL_DATA = tr("Datos · dos; de T, h y u, solo una")
IDEAL_NEED_TWO = tr("Un gas ideal necesita dos datos: escribe el valor del segundo")


class ThermoForm(SheetForm):
    """Formulario de estado(...) y sat(...): sustancia, propiedad, dos datos y referencia."""

    FUNCTION = "estado"
    TITLE = FORM_TITLE
    FLUID = "Water"
    OUTPUTS = FORM_OUTPUTS
    DATA = FORM_DATA
    UNITS = FORM_UNITS

    def heading(self) -> str:
        return self.TITLE

    def fields(self) -> ComposeResult:
        yield Label(FORM_FLUID)
        yield FluidField(Input(self.FLUID, id="form-fluid", compact=True))
        yield Label(FORM_OUTPUT)
        yield Select(self.OUTPUTS, value="", allow_blank=False, id="form-output", compact=True)
        yield Label(self.DATA)
        yield Datum(self.UNITS, "P")
        yield Datum(self.UNITS, "T")
        yield Label(FORM_REF)
        yield Select([(r, r) for r in thermo.REFERENCES], value="ASHRAE",
                     allow_blank=False, id="form-ref", compact=True)

    def on_mount(self) -> None:
        self.run_worker(self._load_fluid_names, thread=True)

    def _load_fluid_names(self) -> None:
        names = [name for group in thermo.fluids().values() for name in group]
        suggester = SuggestFromList(names + list(thermo.ALIASES), case_sensitive=False)
        # Puede que el formulario ya se haya cerrado mientras se cargaba CoolProp.
        boxes = list(self.query("#form-fluid").results(Input))
        if not boxes:
            return
        self.app.call_from_thread(setattr, boxes[0],
                                  "suggester", suggester)

    def output(self) -> str:
        return str(self.query_one("#form-output", Select).value)

    def prefix(self) -> str:
        return self.output() or "e"

    def call(self) -> str:
        fluid = self.query_one("#form-fluid", Input).value.strip()
        if not fluid:
            raise ValueError(FORM_NEED_FLUID)
        (name1, value1), (name2, value2) = (d.read() for d in self.query(Datum))
        if not value1:
            raise ValueError(FORM_NEED_DATUM)
        args = [quote(fluid)]
        ref = str(self.query_one("#form-ref", Select).value)
        if ref != "ASHRAE":
            args.append(f"ref={quote(ref)}")
        args.append(f"{name1}={value1}")
        if not value2:
            return self.one_datum_call(args)
        if name1 == name2:
            raise ValueError(FORM_SAME_DATUM)
        args.append(f"{name2}={value2}")
        call = f"{shown_name(self.FUNCTION)}({', '.join(args)})"
        return f"{call}.{self.output()}" if self.output() else call

    def one_datum_call(self, args: list[str]) -> str:
        """La llamada cuando solo se ha escrito el primer dato: la saturación."""
        if self.output():
            raise ValueError(FORM_SAT_WHOLE)
        return f"sat({', '.join(args)})"


class IdealGasForm(ThermoForm):
    """Formulario de gas_ideal(...): como el de estado(...), pero siempre con dos datos."""

    FUNCTION = "gas_ideal"
    TITLE = IDEAL_TITLE
    FLUID = "Air"
    OUTPUTS = IDEAL_OUTPUTS
    DATA = IDEAL_DATA
    UNITS = IDEAL_UNITS

    def one_datum_call(self, args: list[str]) -> str:
        raise ValueError(IDEAL_NEED_TWO)
