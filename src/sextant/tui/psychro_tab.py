"""Pestaña Psicro: entradas a la izquierda, diagrama psicrométrico en el centro y tabla a la derecha.

Todo el cálculo está en modules/psychro.py; aquí solo se dibuja.
"""

from functools import lru_cache

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Checkbox, DataTable, Input, Label, OptionList, Static
from textual_plotext import PlotextPlot

from sextant.evaluator import parse_assignments
from sextant.format import is_quantity
from sextant.modules import psychro
from sextant.modules.psychro_format import air_rows
from sextant.tui.app import AMBER, GREEN, GREY, RED
from sextant.tui.thermo_tab import rgb

DIM = (45, 70, 45)   # líneas secundarias del diagrama (h, T húmeda, v)
OPTIONAL_LINES = {"h": "h", "Twb": "T húmeda", "v": "v"}


@lru_cache(maxsize=8)
def cached_chart(pressure_pa: float):
    """Las líneas del diagrama solo dependen de la presión: se calculan una vez."""
    return psychro.chart(P=f"{pressure_pa} Pa")


class PsychroTab(Horizontal):
    """Vista dividida de psicrometría."""

    DEFAULT_CSS = """
    PsychroTab #psychro-inputs { width: 32; border: round $secondary; padding: 0 1; }
    PsychroTab #psychro-diagram { width: 1fr; border: round $secondary; }
    PsychroTab #psychro-table { width: 52; border: round $secondary; }
    PsychroTab Label { color: $secondary; margin-top: 1; }
    PsychroTab Button { width: 100%; margin-top: 1; }
    PsychroTab #psychro-history { height: 1fr; border: none; background: $background; }
    PsychroTab #lines { height: 1; }
    PsychroTab Checkbox { border: none; padding: 0 1 0 0; background: $background; }
    PsychroTab PlotextPlot { height: 1fr; }
    PsychroTab #psychro-title { padding: 0 1; color: $accent; }
    PsychroTab #psychro-message { padding: 0 1; }
    PsychroTab DataTable { height: 1fr; background: $background; }
    PsychroTab #psychro-process { padding: 0 1; height: auto; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.history: list[dict] = []   # {"n", "label", "state"}
        self.current: dict | None = None

    def compose(self) -> ComposeResult:
        with Vertical(id="psychro-inputs"):
            yield Label("Datos: T Twb Tdp HR W h v")
            yield Input(placeholder="T=25 C", id="air1")
            yield Input(placeholder="HR=50", id="air2")
            yield Label("P o altitud · vacía: 1 atm")
            yield Input(placeholder="altitud=1500", id="air-pressure")
            yield Button("Calcular", id="air-calculate")
            yield Label("Historial")
            yield OptionList(id="psychro-history")
        with Vertical(id="psychro-diagram"):
            with Horizontal(id="lines"):
                yield Checkbox("unir estados", value=True, id="join")
                for key, label in OPTIONAL_LINES.items():
                    yield Checkbox(label, value=key == "h", id=f"show-{key}")
            yield PlotextPlot()
        with Vertical(id="psychro-table"):
            yield Static("Escribe dos datos y pulsa Enter", id="psychro-title")
            yield Static("", id="psychro-message")
            yield DataTable(cursor_type="cell")
            yield Static("", id="psychro-process")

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
                raise ValueError("En la presión escribe P=... o altitud=...")
            state = psychro.air(P=where.get("P"), altitude=where.get("altitud"), **props)
        except ValueError as error:
            self.show_message(f"Error: {error}", RED)
            return

        n = len(self.history) + 1
        label = " ".join(text.replace(" ", "") for text in texts)
        entry = {"n": n, "label": label, "state": state}
        self.history.append(entry)
        self.app.session[f"a{n}"] = state    # en Calc: a1.h, proceso(a1, a2, 1)...
        self.query_one("#psychro-history", OptionList).add_option(f"{n} ● {label}")
        self.show(entry)

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        self.show(self.history[event.option_index])

    # --- Salida ---

    def show_message(self, text: str, color: str) -> None:
        self.query_one("#psychro-message", Static).update(f"[{color}]{text}[/]")

    def show(self, entry: dict) -> None:
        """Muestra un estado del historial en la tabla y en el diagrama."""
        self.current = entry
        state = entry["state"]
        pressure = f"{state.P.to('kPa').magnitude:.5g} kPa"
        self.query_one("#psychro-title", Static).update(f"{entry['n']} · aire húmedo a {pressure}")
        self.show_message(f"en Calc: a{entry['n']}", GREEN)
        table = self.query_one(DataTable)
        table.clear(columns=True)
        table.add_columns("", "valor", "unidad")
        for attr, label, value, unit in air_rows(state):
            table.add_row(label, value, unit, key=attr)
        self.query_one("#psychro-process", Static).update(self.process_text(entry))
        self.draw()

    def previous(self, entry: dict) -> dict | None:
        """Estado anterior del historial a la misma presión (el proceso parte de él)."""
        if entry["n"] < 2:
            return None
        before = self.history[entry["n"] - 2]
        same = abs((before["state"].P - entry["state"].P).to("Pa").magnitude) < 1e-3
        return before if same else None

    def process_text(self, entry: dict) -> str:
        """Balance por kg de aire seco desde el estado anterior."""
        before = self.previous(entry)
        if before is None:
            return ""
        try:
            r = psychro.process(before["state"], entry["state"], 1)   # 1 kg/s → kW = kJ/kg
        except ValueError:
            return ""
        dW = 1000 * (entry["state"].W - before["state"].W)
        lines = [
            f"[{AMBER}]Proceso {before['n']} → {entry['n']}[/] (por kg de aire seco)",
            f"q sensible  {r.Qs.magnitude:.5g} kJ/kg",
            f"q latente   {r.Ql.magnitude:.5g} kJ/kg",
            f"q total     {r.Q.magnitude:.5g} kJ/kg",
            f"ΔW          {dW:.5g} g/kg",
        ]
        if r.SHF is not None:
            lines.append(f"SHF         {r.SHF:.4g}")
        return "\n".join(lines)

    def on_data_table_cell_selected(self, event: DataTable.CellSelected) -> None:
        """Enter en una celda: guarda ese valor en Calc como h1, W2, Twb3..."""
        attr = event.cell_key.row_key.value
        if self.current is None or attr is None:
            return
        name = f"{attr}{self.current['n']}"
        value = getattr(self.current["state"], attr)
        self.app.session[name] = value
        shown = f"{value.magnitude:.5g} {value.units:~P}" if is_quantity(value) else f"{value:.5g}"
        self.show_message(f"{name} = {shown}  → enviado a Calc", AMBER)

    def draw(self) -> None:
        """Diagrama psicrométrico con el historial a la presión del estado activo."""
        plot = self.query_one(PlotextPlot)
        plt = plot.plt
        plt.clear_figure()
        if self.current is None:
            plot.refresh()
            return
        state = self.current["state"]
        lines = cached_chart(round(state.P.to("Pa").magnitude, 3))

        for key in OPTIONAL_LINES:
            if self.query_one(f"#show-{key}", Checkbox).value:
                for _, points in lines[key]:
                    if points:
                        plt.plot([p[0] for p in points], [p[1] for p in points], color=DIM, marker="braille")
        placed = []   # etiquetas ya puestas, para no pisarlas
        for label, points in lines["HR"]:
            if points:
                color = rgb(GREEN) if label == "100 %" else rgb(GREY)
                plt.plot([p[0] for p in points], [p[1] for p in points], color=color, marker="braille")
                # La etiqueta, un poco antes del final de la curva (en el borde se corta).
                x, y = points[max(0, len(points) - 4)]
                if all(abs(x - px) > 4 or abs(y - py) > 2 for px, py in placed):
                    plt.text(label.replace(" ", ""), x, y, color=rgb(GREY), background=(0, 0, 0))
                    placed.append((x, y))

        # Estados a la misma presión, numerados y (si se pide) unidos en orden.
        same = [e for e in self.history
                if abs((e["state"].P - state.P).to("Pa").magnitude) < 1e-3]
        points = [psychro.chart_point(e["state"]) for e in same]
        if self.query_one("#join", Checkbox).value and len(points) > 1:
            plt.plot([p[0] for p in points], [p[1] for p in points], color=rgb(GREEN), marker="braille")
        for e, (x, y) in zip(same, points):
            if e is self.current:
                plt.scatter([x], [y], color=rgb(AMBER), marker="●")
            else:
                plt.scatter([x], [y], color=rgb(GREEN), marker="•")
                plt.text(str(e["n"]), x, y, color=rgb(GREEN), background=(0, 0, 0))

        plt.xlabel("T [°C]")
        plt.ylabel("W [g/kg a.s.]")
        plot.refresh()


def build_tab() -> PsychroTab:
    """La pestaña Psicro (app.py la busca aquí por el nombre del módulo)."""
    return PsychroTab()
