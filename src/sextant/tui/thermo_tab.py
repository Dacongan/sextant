"""Pestaña Termo: entradas a la izquierda, diagrama en el centro y tabla a la derecha.

Todo el cálculo está en modules/thermo.py; aquí solo se dibuja.
"""

from functools import lru_cache

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.suggester import SuggestFromList
from textual.widgets import (
    Button, DataTable, Input, Label, OptionList, RadioButton, RadioSet, Select, Static,
)
from textual_plotext import PlotextPlot

from sextant.evaluator import parse_assignments
from sextant.format import is_quantity
from sextant.modules import thermo
from sextant.modules.thermo_format import (
    saturation_notes, saturation_rows, state_rows, thermo_title,
)
from sextant.tui.app import AMBER, GREEN, GREY, RED

AXIS_LABELS = {
    "T-s": ("s [kJ/kg·K]", "T [°C]"),
    "p-h": ("h [kJ/kg]", "P [bar]"),
    "P-v": ("v [m³/kg]", "P [bar]"),
    "h-s": ("s [kJ/kg·K]", "h [kJ/kg]"),
}
LOG_AXES = {"p-h": ("y",), "P-v": ("x", "y")}

# Columnas de la tabla de saturación → sufijo de la variable que se envía a Calc.
SATURATION_SUFFIX = {1: "f", 2: "g", 3: "fg"}


def rgb(color: str) -> tuple[int, int, int]:
    """"#33ff66" → (51, 255, 102), el formato de color de plotext."""
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


@lru_cache(maxsize=32)
def cached_dome(fluid: str, diagram: str, ref: str):
    """La campana no cambia mientras no cambie el fluido: se calcula una vez."""
    return thermo.dome(fluid, diagram, ref)


def states_of(result) -> list:
    """Estados que se marcan en el diagrama: uno, o líquido y vapor en saturación."""
    return [result] if hasattr(result, "phase") else [result.liquid, result.vapor]


class ThermoTab(Horizontal):
    """Vista dividida de termodinámica."""

    DEFAULT_CSS = """
    ThermoTab #thermo-inputs { width: 32; border: round $secondary; padding: 0 1; }
    ThermoTab #thermo-diagram { width: 1fr; border: round $secondary; }
    ThermoTab #thermo-table { width: 52; border: round $secondary; }
    ThermoTab Label { color: $secondary; margin-top: 1; }
    ThermoTab Input, ThermoTab Select { margin: 0; }
    ThermoTab Button { width: 100%; margin-top: 1; }
    ThermoTab #history { height: 1fr; border: none; background: $background; }
    ThermoTab RadioSet { layout: horizontal; border: none; background: $background; width: 100%; }
    ThermoTab PlotextPlot { height: 1fr; }
    ThermoTab #title { padding: 0 1; color: $accent; }
    ThermoTab #message { padding: 0 1; }
    ThermoTab DataTable { height: 1fr; background: $background; }
    ThermoTab #hint { color: $secondary; padding: 0 1; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.history: list[dict] = []   # {"n", "fluid", "ref", "label", "result"}
        self.current: dict | None = None
        self.diagram = "T-s"

    def compose(self) -> ComposeResult:
        with Vertical(id="thermo-inputs"):
            yield Label("Fluido")
            yield Input(value="agua", id="fluid")
            yield Label("Referencia (refrigerantes)")
            yield Select([(r, r) for r in thermo.REFERENCES], value="ASHRAE",
                         allow_blank=False, id="ref")
            yield Label("Propiedades")
            yield Input(placeholder="P=10 bar", id="prop1")
            yield Input(placeholder="T=300 C (vacía: sat.)", id="prop2")
            yield Button("Calcular", id="calculate")
            yield Label("Historial")
            yield OptionList(id="history")
        with Vertical(id="thermo-diagram"):
            with RadioSet(id="diagrams"):
                for name in thermo.DIAGRAMS:
                    yield RadioButton(name, value=name == self.diagram)
            yield PlotextPlot()
        with Vertical(id="thermo-table"):
            yield Static("Escribe dos propiedades y pulsa Enter", id="title")
            yield Static("", id="message")
            yield DataTable(cursor_type="cell", zebra_stripes=False)
            yield Static("Enter en una celda: enviar a Calc", id="hint")

    def on_mount(self) -> None:
        # La lista de fluidos necesita CoolProp (~1 s): se carga sin bloquear la interfaz.
        self.run_worker(self._load_fluid_names, thread=True)

    def _load_fluid_names(self) -> None:
        names = [name for group in thermo.fluids().values() for name in group]
        names += list(thermo.ALIASES)
        suggester = SuggestFromList(names, case_sensitive=False)
        self.app.call_from_thread(setattr, self.query_one("#fluid", Input), "suggester", suggester)

    # --- Entradas ---

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        self.calculate()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "calculate":
            self.calculate()

    def on_select_changed(self, event: Select.Changed) -> None:
        if self.current is not None:   # al cambiar la referencia se recalcula el estado
            self.calculate()

    def calculate(self) -> None:
        """Lee las entradas, calcula el estado (o la saturación) y lo añade al historial."""
        fluid = self.query_one("#fluid", Input).value.strip() or "agua"
        ref = str(self.query_one("#ref", Select).value)
        texts = [box.value.strip() for box in self.query("#prop1, #prop2").results(Input)
                 if box.value.strip()]
        try:
            props = parse_assignments(texts)
            if len(props) == 1:
                result = thermo.saturation(fluid, ref, **props)
            else:
                result = thermo.state(fluid, ref, **props)
        except ValueError as error:
            self.show_message(f"Error: {error}", RED)
            return

        n = len(self.history) + 1
        label = " ".join(text.replace(" ", "") for text in texts)   # "P=10bar T=300C"
        entry = {"n": n, "fluid": fluid, "ref": ref, "label": label, "result": result}
        self.history.append(entry)
        self.app.session[f"e{n}"] = result    # en Calc: e1.h, e2.liquid.T...
        self.query_one("#history", OptionList).add_option(
            f"{n} ● {result.fluid}  {entry['label']}")
        self.show(entry)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.show(self.history[event.option_index])

    def on_radio_set_changed(self, event: RadioSet.Changed) -> None:
        self.diagram = str(event.pressed.label)
        self.draw()

    # --- Salida ---

    def show_message(self, text: str, color: str) -> None:
        self.query_one("#message", Static).update(f"[{color}]{text}[/]")

    def show(self, entry: dict) -> None:
        """Muestra un estado del historial en la tabla y en el diagrama."""
        self.current = entry
        result = entry["result"]
        self.query_one("#title", Static).update(f"{entry['n']} · {thermo_title(result)}")
        notes = saturation_notes(result) if not hasattr(result, "phase") else []
        self.show_message("   ".join(notes), GREEN)
        self.fill_table(result)
        self.draw()

    def fill_table(self, result) -> None:
        table = self.query_one(DataTable)
        table.clear(columns=True)
        if hasattr(result, "phase"):
            table.add_columns("", "valor", "unidad")
            for attr, label, value, unit in state_rows(result):
                table.add_row(label, value, unit, key=attr)
        else:
            table.add_columns("", "líquido (f)", "vapor (g)", "fg", "unidad")
            for attr, label, f, g, fg, unit in saturation_rows(result):
                table.add_row(label, f, g, fg, unit, key=attr)

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        """Enter en una celda: guarda ese valor en Calc como h1, hf2, sfg3..."""
        if self.current is None:
            return
        attr = event.cell_key.row_key.value
        if attr is None:
            return
        column = event.coordinate.column
        result, n = self.current["result"], self.current["n"]
        if hasattr(result, "phase"):
            name, value = f"{attr}{n}", getattr(result, attr)
        elif column in SATURATION_SUFFIX:
            suffix = SATURATION_SUFFIX[column]
            name = f"{attr}{suffix}{n}"
            if suffix == "fg":
                value = getattr(result, attr + "fg", None)
            else:
                value = getattr(result.liquid if suffix == "f" else result.vapor, attr)
        else:
            return
        if value is None:
            return
        self.app.session[name] = value
        shown = f"{value.magnitude:.5g} {value.units:~P}" if is_quantity(value) else f"{value:.5g}"
        self.show_message(f"{name} = {shown}  → enviado a Calc", AMBER)

    def draw(self) -> None:
        """Campana, isolínea del estado activo y estados del historial del mismo fluido."""
        plot = self.query_one(PlotextPlot)
        plt = plot.plt
        plt.clear_figure()
        if self.current is None:
            plot.refresh()
            return
        entry = self.current
        fluid, ref, diagram = entry["fluid"], entry["ref"], self.diagram
        try:
            liquid, vapor = cached_dome(fluid, diagram, ref)
            line = thermo.isoline(fluid, states_of(entry["result"])[0], diagram, ref)
        except ValueError as error:
            self.show_message(f"Error al dibujar: {error}", RED)
            return

        bell = liquid + vapor[::-1]   # la campana como una sola línea
        plt.plot([p[0] for p in bell], [p[1] for p in bell], color=rgb(GREY), marker="braille")
        if line:
            plt.plot([p[0] for p in line], [p[1] for p in line], color=rgb(GREEN), marker="braille")

        for other in self.history:
            same = other["fluid"] == fluid and other["ref"] == ref and other is not entry
            if same:
                for st in states_of(other["result"]):
                    x, y = thermo.coords(st, diagram)
                    plt.scatter([x], [y], color=rgb(GREEN), marker="•")
                    plt.text(str(other["n"]), x, y, color=rgb(GREEN), background=(0, 0, 0))
        for st in states_of(entry["result"]):
            x, y = thermo.coords(st, diagram)
            plt.scatter([x], [y], color=rgb(AMBER), marker="●")

        x_label, y_label = AXIS_LABELS[diagram]
        plt.xlabel(x_label)
        plt.ylabel(y_label)
        if "x" in LOG_AXES.get(diagram, ()):
            plt.xscale("log")
        if "y" in LOG_AXES.get(diagram, ()):
            plt.yscale("log")
        plot.refresh()


def build_tab() -> ThermoTab:
    """La pestaña Termo (app.py la busca aquí por el nombre del módulo)."""
    return ThermoTab()
