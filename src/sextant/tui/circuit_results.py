"""La solución de un circuito (Ctrl+R en el editor): el dibujo con sus nudos numerados, los resultados y los pasos.

El cálculo está en circuit_solver.py y el texto, en circuit_report.py; aquí solo se enseña. En alterna,
la frecuencia se escribe como f o como ω, en dos casillas: al cambiar una, la otra se calcula sola.
"""

import math
import re
from collections.abc import Callable

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, ScrollableContainer, Vertical
from textual.screen import Screen
from textual.widgets import Input, Label, Static

from sextant.circuit_report import results, steps
from sextant.circuit_solver import Solution, needs_frequency, pulsation, read_frequency, solve
from sextant.circuits import Circuit
from sextant.format import number
from sextant.i18n import tr
from sextant.tui.circuit_draw import View, draw, fit, number_nodes
from sextant.tui.key_bar import KeyBar
from sextant.tui.naval_view import ShipCanvas
from sextant.tui.theme import cell_tones, colors, rich_color, text_colors

WIDE = 130                           # columnas desde las que el dibujo va al lado del texto
HEADING = re.compile(r"(\d\. )?[^\d=()a-z]{4,}")
UNITS = {"f": "Hz", "w": "rad/s"}


class ReportArea(ScrollableContainer, can_focus=True):
    """El texto. Sus teclas solo valen con el foco en él: en las casillas se escribe."""

    BINDINGS = [
        Binding("p", "screen.turn_page", tr("Resultados o pasos")),
        Binding("f", "screen.write_frequency", tr("Frecuencia")),
    ]


class CircuitResults(Screen):
    DEFAULT_CSS = """
    CircuitResults { background: $background; }
    CircuitResults #frequency { height: 3; display: none; }
    CircuitResults #frequency.visible { display: block; }
    CircuitResults #frequency Label { padding: 1 1 0 1; }
    CircuitResults #frequency Input { width: 24; border: round $secondary; }
    CircuitResults #frequency Input:focus { border: round $accent; }
    CircuitResults #solution { height: 1fr; layout: vertical; }
    CircuitResults #solution.wide { layout: horizontal; }
    CircuitResults #drawing { height: 2fr; border: round $secondary; }
    CircuitResults ReportArea { height: 3fr; border: round $secondary; padding: 0 1; }
    CircuitResults ReportArea:focus { border: round $accent; }
    CircuitResults .wide #drawing { width: 2fr; height: 1fr; }
    CircuitResults .wide ReportArea { width: 3fr; height: 1fr; }
    CircuitResults #report { width: auto; }
    CircuitResults KeyBar { height: 1; }
    """
    BINDINGS = [Binding("escape", "escape", tr("Volver"))]

    def __init__(self, circuit: Circuit, change: Callable[[Circuit], None]) -> None:
        """`change` recibe el circuito cuando cambia su frecuencia."""
        super().__init__()
        self.circuit, self.change = circuit, change
        self.solution: Solution | None = None
        self.error = ""
        self.written = circuit.frequency      # lo último que se ha escrito, en la casilla que sea
        self.showing_steps = False

    def compose(self) -> ComposeResult:
        with Horizontal(id="frequency"):
            yield Label("f [Hz]", markup=False)
            yield Input(id="f")
            yield Label("ω [rad/s]", markup=False)
            yield Input(id="w")
        with Container(id="solution"):
            with Vertical(id="drawing"):
                yield ShipCanvas()
            with ReportArea():
                yield Static(id="report")
        yield KeyBar()

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False
        self.query_one("#drawing").border_title = tr("Nudos")
        self.query_one("#frequency").set_class(needs_frequency(self.circuit), "visible")
        self.fill_boxes()
        self.solve()
        self.query_one("#f" if self.solution is None else ReportArea).focus()
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show())

    def on_resize(self) -> None:
        self.query_one("#solution").set_class(self.size.width >= WIDE, "wide")
        self.call_after_refresh(self.show)

    # --- Frecuencia ---

    def fill_boxes(self, skip: str = "") -> None:
        """Pone en cada casilla la frecuencia, menos en la que se está escribiendo."""
        try:
            omega = pulsation(self.written) if self.written else None
        except ValueError:
            omega = None
        for name, unit in UNITS.items():
            if name == skip:
                continue
            if self.written.endswith(f" [{unit}]"):
                text = self.written.removesuffix(f" [{unit}]")
            else:
                text = "" if omega is None else number(omega if name == "w" else omega / (2 * math.pi))
            box = self.query_one(f"#{name}", Input)
            with box.prevent(Input.Changed):
                box.value = text

    def on_input_changed(self, event: Input.Changed) -> None:
        """Al escribir en una casilla, la otra se calcula; el circuito no cambia hasta Enter."""
        event.stop()
        try:
            self.written, self.error = read_frequency(event.value, UNITS[event.input.id]), ""
        except ValueError as error:
            self.written, self.error = "", str(error)
        self.fill_boxes(skip=event.input.id)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if not self.error:
            if self.written != self.circuit.frequency:
                self.circuit = self.circuit._replace(frequency=self.written)
                self.change(self.circuit)
            self.solve()
        else:
            self.solution = None
            self.show()
        if self.solution:
            self.query_one(ReportArea).focus()

    # --- Lo que se ve ---

    def solve(self) -> None:
        try:
            self.solution, self.error = solve(self.circuit), ""
        except ValueError as error:
            self.solution, self.error = None, str(error)
        self.show()
        self.query_one(ReportArea).scroll_home(animate=False)

    def show(self) -> None:
        if not self.is_mounted:
            return
        theme, tones = text_colors(self.app), cell_tones(self.app)
        if self.solution is None:
            text = Text(self.error, theme["error"])
        else:
            text = Text(no_wrap=True)
            area = self.query_one(ReportArea)
            width = max(area.size.width - area.styles.scrollbar_size_vertical, 30)
            for line in (steps if self.showing_steps else results)(self.solution, width).splitlines():
                text.append(line + "\n", theme["active"] if HEADING.fullmatch(line) else theme["data"])
        self.query_one("#report", Static).update(text)
        self.query_one(ReportArea).border_title = tr("Pasos") if self.showing_steps else tr("Resultados")
        canvas = self.query_one(ShipCanvas)
        width, height = max(canvas.size.width, 10), max(canvas.size.height, 5)
        view = View(*fit(self.circuit, width, height), width, height)
        cells = draw(self.circuit, view, tones[0])
        if self.solution:
            number_nodes(cells, view, [node.points for node in self.solution.nodes], tones[0]["active"])
        canvas.show(cells, tones[1], rich_color(colors(self.app)["background"]))
        self.query_one(KeyBar).show(self.keys())

    def keys(self) -> list[tuple[str, str, str]]:
        if isinstance(self.focused, Input):
            return [("Enter", tr("Resolver"), "screen.solve_now"), ("Tab", tr("La otra casilla"), "app.focus_next"),
                    ("Esc", tr("Volver"), "screen.escape")]
        other = [("p", tr("Resultados") if self.showing_steps else tr("Pasos"), "screen.turn_page")] if self.solution else []
        boxes = [("f", tr("Frecuencia"), "screen.write_frequency")] if needs_frequency(self.circuit) else []
        return [*other, *boxes, ("↑↓←→", tr("Desplazar"), "screen.focus_report"), ("Esc", tr("Volver"), "screen.escape")]

    def on_descendant_focus(self) -> None:
        self.query_one(KeyBar).show(self.keys())

    def action_turn_page(self) -> None:
        self.showing_steps = not self.showing_steps
        self.show()
        self.query_one(ReportArea).scroll_home(animate=False)

    def action_write_frequency(self) -> None:
        if needs_frequency(self.circuit):
            self.query_one("#w" if "rad" in self.circuit.frequency else "#f").focus()

    def action_focus_report(self) -> None:
        self.query_one(ReportArea).focus()

    async def action_solve_now(self) -> None:
        if isinstance(self.focused, Input):
            await self.focused.action_submit()

    def action_escape(self) -> None:
        """Esc: de una casilla, al texto; del texto, al editor."""
        if isinstance(self.focused, Input) and self.solution:
            self.written, self.error = self.circuit.frequency, ""
            self.fill_boxes()
            self.query_one(ReportArea).focus()
        else:
            self.dismiss()
