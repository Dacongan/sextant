"""La solución de un circuito (Ctrl+R en el editor): el dibujo con sus nudos numerados, los resultados y los pasos.

El cálculo está en circuit_solver.py y el texto, en circuit_report.py; aquí solo se enseña. En alterna,
la frecuencia se escribe como f o como ω, en dos casillas: al cambiar una, la otra se calcula sola.
Desde aquí se pide el equivalente de Thévenin, y la solución se envía a la Hoja o se guarda en LaTeX.
"""

import math
import re
from collections.abc import Callable
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Container, Horizontal, ScrollableContainer, Vertical
from textual.screen import Screen
from textual.widgets import Input, Label, Static

from sextant.circuit_report import as_text, polar_text, real_text, results, steps
from sextant.circuit_solver import Solution, needs_frequency, pulsation, read_frequency
from sextant.circuit_thevenin import Thevenin, equivalents, thevenin, thevenin_blocks, with_terminals
from sextant.circuit_unknown import Answer, answer_blocks, solve_circuit, unknown_blocks
from sextant.circuits import KINDS, Branch, Circuit, Device
from sextant.format import number
from sextant.i18n import tr
from sextant.tui.circuit_draw import View, draw, fit, number_nodes, write_values
from sextant.tui.dialogs import Dialog
from sextant.tui.faults import Fault, safely
from sextant.tui.key_bar import KeyBar
from sextant.tui.naval_view import ShipCanvas
from sextant.tui.theme import cell_tones, colors, rich_color, text_colors

WIDE = 130                           # columnas desde las que el dibujo va al lado del texto
HEADING = re.compile(r"(\d\. )?[^\d=()a-z]{4,}")
UNITS = {"f": "Hz", "w": "rad/s"}
PAGES = {"results": tr("Resultados"), "steps": tr("Pasos"), "thevenin": tr("Thévenin")}
DRAWN = {"nodes": tr("Nudos"), "voltages": tr("Tensiones, del + al −"), "currents": tr("Corrientes")}   # lo que lleva el dibujo


class ReportArea(ScrollableContainer, can_focus=True):
    """El texto. Sus teclas solo valen con el foco en él: en las casillas se escribe."""

    BINDINGS = [
        Binding("p", "screen.turn_page", tr("Resultados o pasos")),
        Binding("t", "screen.write_load", tr("Thévenin")),
        Binding("d", "screen.next_drawing", tr("Qué se ve en el dibujo")),
        Binding("n", "screen.other_solution", tr("La otra solución")),
        Binding("h", "screen.send_to_sheet", tr("Enviar a la Hoja")),
        Binding("f", "screen.write_frequency", tr("Frecuencia")),
    ]


class Drawing(ShipCanvas):
    """Un dibujo que se vuelve a hacer cuando cambia de tamaño."""

    def on_resize(self) -> None:
        self.call_after_refresh(self.screen.show_drawing)


class CircuitResults(Screen):
    DEFAULT_CSS = """
    CircuitResults { background: $background; }
    CircuitResults #frequency { height: 3; display: none; }
    CircuitResults #frequency.visible { display: block; }
    CircuitResults #frequency Label { padding: 1 1 0 1; }
    CircuitResults #frequency Input { width: 24; border: round $secondary; }
    CircuitResults #frequency Input:focus { border: round $accent; }
    CircuitResults #box { display: none; border: round $accent; }
    CircuitResults #box.visible { display: block; }
    CircuitResults #message { height: auto; padding: 0 1; display: none; }
    CircuitResults #message.visible { display: block; }
    CircuitResults #equivalent { display: none; }
    CircuitResults #equivalent.visible { display: block; }
    CircuitResults #solution { height: 1fr; layout: vertical; }
    CircuitResults #solution.wide { layout: horizontal; }
    CircuitResults #drawing { height: 2fr; border: round $secondary; }
    CircuitResults ReportArea { height: 3fr; border: round $secondary; padding: 0 1; }
    CircuitResults ReportArea:focus { border: round $accent; }
    CircuitResults .wide #drawing { width: 2fr; height: 1fr; }
    CircuitResults .wide ReportArea { width: 3fr; height: 1fr; }
    CircuitResults #report { width: auto; }
    """
    BINDINGS = [Binding("escape", "escape", tr("Volver")), Binding("ctrl+e", "export", tr("Guardar el .tex"))]

    def __init__(self, circuit: Circuit, change: Callable[[Circuit], None], load: str = "", stem: str = "") -> None:
        """`change` recibe el circuito cuando cambia su frecuencia. `load`, la carga que se propone para el
        Thévenin, y `stem`, la ruta del archivo sin su extensión."""
        super().__init__()
        self.circuit, self.change, self.load, self.stem = circuit, change, load, stem
        self.answer: Answer | None = None
        self.which = 0                        # cuál de las soluciones se ve
        self.found: Thevenin | None = None
        self.asking = ""                      # "load" o "tex", mientras se escribe en la casilla de abajo
        self.document = False
        self.drawn = "nodes"
        self.error = ""
        self.message = "", "data"
        self.written = circuit.frequency      # lo último que se ha escrito, en la casilla que sea
        self.page = "results"

    @property
    def solution(self) -> Solution | None:
        return self.answer.solutions[self.which] if self.answer else None

    def compose(self) -> ComposeResult:
        with Horizontal(id="frequency"):
            yield Label("f [Hz]", markup=False)
            yield Input(id="f")
            yield Label("ω [rad/s]", markup=False)
            yield Input(id="w")
        with Container(id="solution"):
            with Vertical(id="drawing"):
                for name in ("circuit", "equivalent"):
                    canvas = Drawing()
                    canvas.id = name
                    yield canvas
            with ReportArea():
                yield Static(id="report")
        yield Input(id="box")
        yield Static(id="message")
        yield KeyBar()

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False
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
        if event.input.id not in UNITS:
            return
        try:
            self.written, self.error = read_frequency(event.value, UNITS[event.input.id]), ""
        except ValueError as error:
            self.written, self.error = "", str(error)
        self.fill_boxes(skip=event.input.id)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        if event.input.id == "box":
            self.answer_box(event.value.strip())
            return
        if not self.error:
            if self.written != self.circuit.frequency:
                self.circuit = self.circuit._replace(frequency=self.written)
                self.change(self.circuit)
            self.solve()
        else:
            self.answer = None
            self.show()
        if self.solution:
            self.query_one(ReportArea).focus()

    # --- Lo que se ve ---

    def solve(self) -> None:
        self.which, self.found, self.page = 0, None, "steps" if self.page == "steps" else "results"
        try:
            self.answer, self.error = safely(solve_circuit, self.circuit), ""
        except ValueError as error:
            self.answer, self.error = None, str(error)
            if isinstance(error, Fault):
                self.message = tr("No se ha resuelto: {}", error), "error"
        self.show()
        self.query_one(ReportArea).scroll_home(animate=False)

    def text(self, width: int) -> str:
        """El texto de la página que se ve."""
        unknown, solution = self.answer.unknown, self.solution
        if self.page == "thevenin":
            return as_text(thevenin_blocks(self.found), width)
        parts = []
        if unknown:
            blocks = answer_blocks if self.page == "results" else unknown_blocks
            parts.append(as_text(blocks(self.circuit, unknown), width))
            if len(self.answer.solutions) > 1:
                parts.append(tr("Lo que sigue es de la solución {}. Con n se ve la otra.", self.which + 1))
        parts.append((results if self.page == "results" else steps)(solution, width))
        return "\n\n".join(parts)

    def show(self) -> None:
        if not self.is_mounted:
            return
        theme = text_colors(self.app)
        if self.answer is None:
            text = Text(self.error, theme["error"])
        else:
            text = Text(no_wrap=True)
            area = self.query_one(ReportArea)
            width = max(area.size.width - area.styles.scrollbar_size_vertical, 30)
            try:
                lines = safely(self.text, width).splitlines()
            except ValueError as error:
                lines, self.message = [], (tr("No se puede enseñar: {}", error), "error")
            for line in lines:
                text.append(line + "\n", theme["active"] if HEADING.fullmatch(line) else theme["data"])
        self.query_one("#report", Static).update(text)
        self.query_one(ReportArea).border_title = PAGES[self.page]
        self.show_drawing()
        self.query_one(KeyBar).show(self.keys())

    def show_drawing(self) -> None:
        """El dibujo y, debajo, el mensaje."""
        try:
            safely(self.paint_page)
        except ValueError as error:
            self.message = tr("No se puede dibujar: {}", error), "error"
        message, role = self.message
        self.query_one("#message", Static).update(Text(message, text_colors(self.app)[role]))
        self.query_one("#message").set_class(bool(message), "visible")

    def paint_page(self) -> None:
        """El circuito, con lo que toque escrito encima; con un Thévenin, sin la carga y con su equivalente debajo."""
        equivalent, box = self.page == "thevenin", self.query_one("#drawing")
        self.query_one("#equivalent").set_class(equivalent, "visible")     # si cambia, los dos se vuelven a dibujar
        box.border_subtitle = ""
        if equivalent:
            box.border_title = tr("Sin la carga y equivalente") if self.found.load is not None else tr("Entre A y B y equivalente")
            self.paint("#circuit", with_terminals(self.found.base, self.found.ends))
            both = [e._replace(at=(e.at[0] + 8 * n, e.at[1])) if isinstance(e, Device) else
                    e._replace(start=(e.start[0] + 8 * n, e.start[1]), end=(e.end[0] + 8 * n, e.end[1]))
                    for n, circuit in enumerate(equivalents(self.found)) for e in circuit.elements]
            self.paint("#equivalent", Circuit(both))
            return
        box.border_title = DRAWN[self.drawn] if self.answer else tr("Circuito")
        missing = self.paint("#circuit", self.circuit, self.solution)
        if missing:
            box.border_subtitle = tr("{} no caben", missing)

    def paint(self, name: str, circuit: Circuit, solution: Solution | None = None) -> int:
        """Dibuja un circuito en su lienzo. Devuelve cuántos valores no han cabido."""
        canvas, tones = self.query_one(name, ShipCanvas), cell_tones(self.app)
        width, height = max(canvas.size.width, 10), max(canvas.size.height, 5)
        view = View(*fit(circuit, width, height), width, height)
        cells, missing = draw(circuit, view, tones[0]), 0
        if solution and self.drawn == "nodes":
            number_nodes(cells, view, [node.points for node in solution.nodes], tones[0]["active"])
        elif solution:
            missing = write_values(cells, view, circuit, on_drawing(solution, self.drawn), tones[0]["active"])
        canvas.show(cells, tones[1], rich_color(colors(self.app)["background"]))
        return missing

    def say(self, message: str, role: str = "data") -> None:
        self.message = message, role
        self.show()

    def keys(self) -> list[tuple[str, str, str]]:
        if self.asking:
            what = tr("Calcular") if self.asking == "load" else tr("Guardar")
            return [("Enter", what, "screen.solve_now"), ("Esc", tr("Cancelar"), "screen.escape")]
        if isinstance(self.focused, Input):
            return [("Enter", tr("Resolver"), "screen.solve_now"), ("Tab", tr("La otra casilla"), "app.focus_next"),
                    ("Esc", tr("Volver"), "screen.escape")]
        keys = []
        if self.answer:
            keys = [("p", PAGES[self.next_page()], "screen.turn_page"), ("t", tr("Thévenin"), "screen.write_load")]
            if self.page != "thevenin":
                following = list(DRAWN)[(list(DRAWN).index(self.drawn) + 1) % len(DRAWN)]
                keys.append(("d", tr("Dibujo: {}", DRAWN[following].partition(",")[0].lower()), "screen.next_drawing"))
            if len(self.answer.solutions) > 1:
                keys.append(("n", tr("La otra solución"), "screen.other_solution"))
            keys += [("h", tr("A la Hoja"), "screen.send_to_sheet"), ("^e", ".tex", "screen.export")]
        if needs_frequency(self.circuit):
            keys.append(("f", tr("Frecuencia"), "screen.write_frequency"))
        return [*keys, ("↑↓←→", tr("Desplazar"), "screen.focus_report"), ("Esc", tr("Volver"), "screen.escape")]

    def next_page(self) -> str:
        pages = ["results", "steps", *(["thevenin"] if self.found else [])]
        return pages[(pages.index(self.page) + 1) % len(pages)]

    # --- Thévenin, la Hoja y LaTeX ---

    def ask(self, what: str, title: str, value: str, note: str) -> None:
        self.asking = what
        box = self.query_one("#box", Input)
        box.value, box.border_title = value, title
        box.add_class("visible")
        box.focus()
        self.say(note)

    def close_box(self) -> None:
        self.asking = ""
        self.query_one("#box").remove_class("visible")
        self.query_one(ReportArea).focus()

    def answer_box(self, text: str) -> None:
        if self.asking == "tex":
            if text:
                path = Path(text).expanduser()
                self.save_tex(path if path.suffix.lower() == ".tex" else path.with_name(path.name + ".tex"))
            return
        try:
            self.found = safely(thevenin, self.solution, text)
        except ValueError as error:
            self.say(str(error), "error")
            return
        self.load, self.page, self.message = text, "thevenin", ("", "data")
        self.close_box()
        self.show()
        self.query_one(ReportArea).scroll_home(animate=False)

    def action_write_load(self) -> None:
        if self.answer:
            self.ask("load", tr("Carga, o dos nudos"), self.load,
                     tr("Escribe la carga que se quita, como R_1, o dos nudos, como 2, 0. El primero es el +"))

    def action_next_drawing(self) -> None:
        if self.answer and self.page != "thevenin":
            names = list(DRAWN)
            self.drawn = names[(names.index(self.drawn) + 1) % len(names)]
            self.show()

    def action_other_solution(self) -> None:
        if self.answer and len(self.answer.solutions) > 1:
            self.which = 1 - self.which
            self.found, self.page = None, "results" if self.page == "thevenin" else self.page
            self.show()

    def action_send_to_sheet(self) -> None:
        """h: añade los datos y las ecuaciones al final de la Hoja."""
        if self.answer is None:
            return
        from sextant.circuit_sheet import sheet_lines

        editor = self.app.query_one("SheetTab").editor
        text = editor.text
        try:
            lines = safely(sheet_lines, self.circuit, self.answer, self.which, text)
        except ValueError as error:
            self.say(tr("No se ha enviado a la Hoja: {}", error), "error")
            return
        gap = "" if not text else "\n" if text.endswith("\n") else "\n\n"
        editor.insert(gap + lines, editor.document.end)
        self.say(tr("✓ Enviado a la Hoja: {} líneas. Allí, Ctrl+R lo resuelve", lines.count("\n")))

    def action_export(self) -> None:
        """Ctrl+E: la solución y los pasos, en un .tex."""
        if self.answer is None or self.asking:
            return

        def answer(choice: str | None) -> None:
            if choice in ("fragment", "document"):
                self.document = choice == "document"
                self.ask("tex", tr("Guardar el .tex"), (self.stem or tr("circuito")) + tr("-resuelto") + ".tex",
                         tr("Escribe el archivo y pulsa Enter · Esc cancela"))

        self.app.push_screen(Dialog(tr("Guardar la solución en LaTeX"), tr(
            "El circuito, los resultados y los pasos; y el equivalente, si lo has calculado.\n"
            "Fragmento: para incluirlo con \\input en tu documento.\n"
            "Documento completo: listo para compilar."), {
                "fragment": tr("Fragmento"), "document": tr("Documento completo"), "cancel": tr("Cancelar")}), answer)

    def save_tex(self, path: Path, overwrite: bool = False) -> None:
        def answer(choice: str | None) -> None:
            if choice == "overwrite":
                self.save_tex(path, overwrite=True)

        if path.exists() and not overwrite:
            self.app.push_screen(Dialog(tr("Ese archivo ya existe"), str(path), {
                "cancel": tr("Cancelar"), "overwrite": tr("Sobrescribir")}), answer)
            return
        from sextant.circuit_report_latex import report_file

        try:
            code = safely(report_file, self.circuit, self.answer, self.found, self.document)
            path.write_text(code, encoding="utf-8", newline="\n")
        except (OSError, ValueError) as error:
            self.say(tr("No se ha guardado: {}", error), "error")
            return
        self.close_box()
        self.say(tr("✓ Guardado en {}", path))

    # --- Teclas ---

    def on_descendant_focus(self) -> None:
        self.query_one(KeyBar).show(self.keys())

    def action_turn_page(self) -> None:
        if self.answer is None:
            return
        self.page = self.next_page()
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
        if self.asking:
            self.close_box()
            self.say("")
        elif isinstance(self.focused, Input) and self.solution:
            self.written, self.error = self.circuit.frequency, ""
            self.fill_boxes()
            self.query_one(ReportArea).focus()
        else:
            self.dismiss()


def on_drawing(solution: Solution, what: str) -> list[tuple[int, str, str]]:
    """Las tensiones o las corrientes que se escriben sobre el dibujo: (elemento, texto, signo o flecha).

    La flecha de una tensión va del + al −. En continua van en valor absoluto, con la flecha en su sentido
    de verdad; en alterna, el fasor, con el sentido que tiene en el dibujo. Los cables, los contactos y lo que tiene varias ramas no salen.
    """
    values = []
    for k, part in enumerate(solution.parts):
        e = solution.circuit.elements[part.owner]
        if not isinstance(e, Branch) or solution.voltages[k] is None:
            continue
        value = solution.voltages[k] if what == "voltages" else solution.currents[k]
        plus_first = (not KINDS[e.kind].source) != e.voltage_reversed
        forward = plus_first if what == "voltages" else plus_first != part.leaves_plus      # hacia `end`
        if not solution.ac and value.real < 0:
            value, forward = -value, not forward
        unit = "V" if what == "voltages" else "A"
        number, _, unit = (polar_text(value, unit) if solution.ac else real_text(value.real, unit)).rpartition(" ")
        size, _, angle = number.partition(" ∠ ")
        text = f"{float(size):.4g}" + (f"∠{float(angle[:-1]):.1f}°" if angle else "") + f" {unit}"     # más corto, para que quepa
        dx, dy = ((b - a) * (1 if forward else -1) for a, b in zip(e.start, e.end))
        horizontal = abs(dx) >= abs(dy)
        arrow = ("→" if dx > 0 else "←") if horizontal else "↑" if dy > 0 else "↓"
        values.append((part.owner, f" {text}", arrow))
    return values
