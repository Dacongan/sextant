"""Editor de circuitos (Ctrl+P → Circuitos): se dibuja con el teclado o el ratón y se copia el
código circuitikz.

El circuito es siempre un Circuit de circuits.py. Cada cambio lo hace una función pura de
circuit_edit.py y da otro circuito, así que deshacer es volver al anterior. Lo que está a
medias (un elemento sin acabar, uno que se mueve) no se guarda hasta que se confirma.
"""

import math
import subprocess
import sys

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Footer, Input, Label, Select, Static

from sextant.circuit_edit import GRID, add, delete, find, flip_label, move, replace, rotate, snap, stretch, swap
from sextant.circuits import KINDS, Branch, Circuit, Point, check, circuit_latex, describe
from sextant.i18n import tr
from sextant.tui.circuit_draw import SCALES, View, draw
from sextant.tui.naval_view import ShipCanvas
from sextant.tui.theme import cell_tones, colors, rich_color, text_colors

START = Circuit([])
SCALE = 8                    # columnas por cm al abrir
REACH = 0.35                 # cm a los que un clic encuentra un elemento
MARGIN = 2                   # celdas que quedan siempre entre el cursor y el borde
HINT = tr("Pulsa c para dibujar un cable, r una resistencia, v o V una fuente de tensión, "
          "i o I una de corriente. En mayúscula, la fuente es alterna.")
FIELDS = {   # casillas del formulario: (rótulo, ejemplo)
    "name": (tr("Nombre"), "R_1"),
    "value": (tr("Valor, con su unidad"), ""),
    "voltage": (tr("Nombre de su tensión"), "U_R"),
    "current": (tr("Nombre de su corriente"), "I_1"),
}
LABELS = [(tr("Nombre y valor"), "both"), (tr("Solo el nombre"), "name"), (tr("Solo el valor"), "value")]
EXAMPLES = {"ohm": "10 [Ω]", "volt": "12 [V]", "ampere": "2 [A]"}


def to_clipboard(app, text: str) -> bool:
    """Copia un texto. Devuelve True si el sistema ha confirmado que está copiado.

    La terminal lo copia con una secuencia (OSC 52) que no todas admiten y que no contesta.
    En macOS se usa además pbcopy, que sí dice si ha ido bien.
    """
    app.copy_to_clipboard(text)
    if sys.platform != "darwin":
        return False
    try:
        return subprocess.run(["pbcopy"], input=text.encode("utf-8"), env={"LC_CTYPE": "UTF-8"},
                              timeout=2).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


class CircuitForm(ModalScreen):
    """El nombre, el valor, la tensión y la corriente de un elemento. Devuelve el elemento o None."""

    DEFAULT_CSS = """
    CircuitForm { align: center middle; }
    CircuitForm > Vertical { width: 60; max-width: 95%; height: auto; border: round $accent;
                             background: $background; padding: 0 1; }
    CircuitForm > Vertical > Horizontal { height: 1; margin-top: 1; }
    CircuitForm Label { width: 24; }
    CircuitForm Input, CircuitForm Select { width: 1fr; }
    CircuitForm #form-message { height: auto; margin-top: 1; }
    """
    BINDINGS = [
        Binding("escape", "dismiss", show=False),
        Binding("up", "app.focus_previous", show=False),
        Binding("down", "app.focus_next", show=False),
    ]

    def __init__(self, element: Branch) -> None:
        super().__init__()
        self.element = element

    def compose(self) -> ComposeResult:
        with Vertical() as box:
            box.border_title = KINDS[self.element.kind].label
            for name, (label, example) in FIELDS.items():
                if self.element.kind != "wire" or name == "current":     # un cable no lleva más
                    with Horizontal():
                        yield Label(label)
                        yield Input(getattr(self.element, name), id=name, compact=True,
                                    placeholder=example or EXAMPLES[KINDS[self.element.kind].unit])
            if self.element.kind != "wire":
                with Horizontal():
                    yield Label(tr("Se escribe"))
                    yield Select(LABELS, value=self.element.label, allow_blank=False, id="label", compact=True)
            yield Static(tr("Enter: aceptar · Tab: siguiente casilla · Esc: cancelar"), id="form-message")

    def on_mount(self) -> None:
        for box in self.query(Input):
            box.cursor_blink = False
        self.query(Input).first().focus()

    def on_select_changed(self) -> None:
        """Al elegir, vuelve a la primera casilla: ahí, Enter acepta en lugar de abrir otra vez la lista."""
        self.call_after_refresh(self.query(Input).first().focus)

    def on_input_submitted(self) -> None:
        new = self.element._replace(**{box.id: box.value.strip() for box in self.query(Input)})
        for choice in self.query(Select):
            new = new._replace(label=choice.value)
        try:
            check(Circuit([new]))
        except ValueError as error:
            self.query_one("#form-message", Static).update(Text(str(error), text_colors(self.app)["error"]))
        else:
            self.dismiss(new)


class CircuitCanvas(ShipCanvas, can_focus=True):
    """El dibujo, con sus teclas y el ratón."""

    BINDINGS = [
        Binding("c", "screen.tool('wire')", tr("Cable")),
        Binding("r", "screen.tool('resistor')", tr("Resistencia")),
        Binding("v", "screen.tool('voltage source')", tr("Tensión"), key_display="v/V"),
        Binding("i", "screen.tool('current source')", tr("Corriente"), key_display="i/I"),
        Binding("V", "screen.tool('ac voltage source')", show=False),
        Binding("I", "screen.tool('ac current source')", show=False),
        Binding("ctrl+l", "screen.copy", tr("Copiar código")),
        Binding("m", "screen.grab('move')", tr("Mover")),
        Binding("e", "screen.grab('stretch')", tr("Alargar")),
        Binding("g", "screen.rotate", tr("Girar")),
        Binding("x", "screen.swap", tr("Invertir")),
        Binding("o", "screen.flip_label", tr("Texto al otro lado")),
        Binding("backspace", "screen.delete", tr("Borrar"), key_display="⌫"),
        Binding("delete", "screen.delete", show=False),
        Binding("l", "screen.straight", tr("Codo/recta")),
        Binding("f", "screen.fit", tr("Encajar")),
        Binding("ctrl+z", "screen.undo", tr("Deshacer")),
        Binding("ctrl+y", "screen.redo", tr("Rehacer")),
        Binding("plus", "screen.zoom(1)", "Zoom", key_display="+-"),
        Binding("minus", "screen.zoom(-1)", show=False),
        Binding("enter", "screen.enter", show=False),
        Binding("tab", "screen.next(1)", show=False),
        Binding("shift+tab", "screen.next(-1)", show=False),
        Binding("left", "screen.go(-1, 0)", show=False),
        Binding("right", "screen.go(1, 0)", show=False),
        Binding("up", "screen.go(0, 1)", show=False),
        Binding("down", "screen.go(0, -1)", show=False),
    ]

    def on_mouse_down(self, event) -> None:
        if event.button == 1:
            self.focus()
            self.capture_mouse()
            self.screen.press(event.x, event.y)

    def on_mouse_move(self, event) -> None:
        self.screen.drag(event.x, event.y, held=self.app.mouse_captured is self)

    def on_mouse_up(self, event) -> None:
        if self.app.mouse_captured is self:
            self.release_mouse()
            self.screen.release()

    def on_click(self, event) -> None:
        if event.chain == 2:
            self.screen.edit()

    def on_mouse_scroll_up(self, event) -> None:
        event.stop()
        self.screen.zoom(1, event.x, event.y)

    def on_mouse_scroll_down(self, event) -> None:
        event.stop()
        self.screen.zoom(-1, event.x, event.y)

    def on_resize(self) -> None:
        self.screen.show()


class CircuitScreen(Screen):
    """El dibujo a toda la pantalla y, debajo, los avisos y qué hace Enter."""

    DEFAULT_CSS = """
    CircuitScreen { background: $background; }
    CircuitScreen #circuit-body { height: 1fr; border: round $secondary; }
    CircuitScreen #circuit-message { height: 2; padding: 0 1; }
    CircuitScreen.-narrow #circuit-message, CircuitScreen.-medium #circuit-message { height: 3; }
    CircuitScreen #circuit-status { height: 1; padding: 0 1; color: $accent; }
    """
    BINDINGS = [Binding("escape", "escape", tr("Volver"))]

    def __init__(self) -> None:
        super().__init__()
        self.circuit = START
        self.past: list[Circuit] = []
        self.future: list[Circuit] = []
        self.picked: int | None = None        # elemento elegido
        self.cursor: Point = (0, 0)
        self.tool: str | None = None          # elemento que se está poniendo, de KINDS
        self.start: Point | None = None       # y su primer extremo
        self.job: str | None = None           # "move" o "stretch", con el elemento elegido
        self.which = "end"                    # qué extremo se alarga
        self.grabbed: Point = (0, 0)          # dónde estaba el cursor al empezar a mover
        self.pressed: str | None = None       # lo que hará el ratón si se arrastra
        self.straight = False                 # cables rectos en lugar de con codo
        self.note: tuple[str, str] | None = None    # último aviso: (texto, color)
        self.centre: Point = (0, 0)
        self.scale = SCALE

    def compose(self) -> ComposeResult:
        with Vertical(id="circuit-body"):
            yield CircuitCanvas()
        yield Static(id="circuit-message")
        yield Static(id="circuit-status")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#circuit-body").border_title = tr("Circuitos")
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show())
        self.query_one(CircuitCanvas).focus()

    # --- Lo que se ve ---

    def view(self) -> View:
        size = self.query_one(CircuitCanvas).size
        return View(*self.centre, self.scale, max(size.width, 10), max(size.height, 5))

    def attempt(self) -> tuple[Circuit, int | None]:
        """El circuito como quedaría al confirmar lo que está a medias; ValueError si no se puede."""
        if self.start not in (None, self.cursor):
            return add(self.circuit, self.tool, self.start, self.cursor, self.straight)
        if self.job == "move" and self.cursor != self.grabbed:
            dx, dy = self.cursor[0] - self.grabbed[0], self.cursor[1] - self.grabbed[1]
            return move(self.circuit, self.picked, dx, dy)
        if self.job == "stretch" and self.cursor != getattr(self.circuit.elements[self.picked], self.which):
            return stretch(self.circuit, self.picked, self.which, self.cursor, self.straight)
        return self.circuit, self.picked

    def show(self) -> None:
        """Dibuja el circuito, con lo que está a medias, y pone los dos renglones de abajo."""
        wrong, message = None, self.note
        try:
            circuit, picked = self.attempt()
            check(circuit)
        except ValueError as error:
            message = message or (str(error), "error")
            try:
                circuit, picked = self.attempt()
            except ValueError:                # no se puede dejar así: se enseña el trazo en rojo
                circuit, picked = self.circuit, self.picked
                wrong = (self.start or self.fixed_end(), self.cursor)
        if message is None and not circuit.elements:
            message = (HINT, "data")
        text, role = message or ("", "data")
        tones, palette = cell_tones(self.app)
        cells = draw(circuit, self.view(), tones, picked, self.cursor, wrong)
        self.query_one(CircuitCanvas).show(cells, palette, rich_color(colors(self.app)["background"]))
        self.query_one("#circuit-message", Static).update(Text(text, text_colors(self.app)[role]))
        self.query_one("#circuit-status", Static).update(Text(self.status()))

    def fixed_end(self) -> Point:
        element = self.circuit.elements[self.picked]
        return element.start if self.which == "end" else element.end

    def status(self) -> str:
        """Qué herramienta está activa y qué hace Enter."""
        x, y = self.cursor
        where = f"({x:g}, {y:g})"
        picked = "" if self.picked is None else describe(self.circuit.elements[self.picked])
        if self.tool:
            name = KINDS[self.tool].label
            name = name[0].upper() + name[1:]
            if self.tool == "wire":
                name += " " + (tr("recto") if self.straight else tr("con codo"))
            if self.start is None:
                return tr("{} · Enter: poner el primer extremo en {} · Esc: soltar la herramienta", name, where)
            return tr("{} · Enter: acabarlo en {} · Esc: cancelar", name, where)
        if self.job == "move":
            return tr("Mover {} · Enter: dejarlo aquí, en {} · Esc: cancelar", picked, where)
        if self.job == "stretch":
            return tr("Alargar {} · Enter: dejar el extremo en {} · e: el otro extremo · Esc: cancelar",
                      picked, where)
        if picked:
            return tr("Seleccionar · Enter: cambiar los datos de {} · Tab: el siguiente · {}", picked, where)
        return tr("Seleccionar · Enter: nada, aquí no hay ningún elemento · Tab: elegir uno · {}", where)

    def follow(self) -> None:
        """Desplaza el dibujo lo justo para que el cursor no se salga ni toque el borde."""
        view = self.view()
        column, row = view.cell(self.cursor)
        left = min(column - MARGIN, 0) + max(column + MARGIN + 1 - view.columns, 0)
        down = min(row - MARGIN, 0) + max(row + MARGIN + 1 - view.rows, 0)
        x = math.copysign(math.ceil(abs(left) / view.scale / GRID) * GRID, left)
        y = math.copysign(math.ceil(2 * abs(down) / view.scale / GRID) * GRID, down)
        self.centre = self.centre[0] + x, self.centre[1] - y

    # --- Cambios ---

    def commit(self, circuit: Circuit, picked: int | None) -> None:
        """Guarda un cambio hecho, para poder deshacerlo."""
        if circuit != self.circuit:
            self.past.append(self.circuit)
            self.future.clear()
            self.circuit = circuit
        self.picked = picked

    def cancel(self) -> None:
        """Deja lo que esté a medias, sin soltar la herramienta."""
        self.start = self.job = self.pressed = None

    def finish(self) -> bool:
        """Confirma lo que está a medias; si no se puede, lo dice y sigue a medias."""
        try:
            self.commit(*self.attempt())
        except ValueError as error:
            self.note = str(error), "error"
            return False
        self.cancel()
        return True

    def ready(self) -> bool:
        """True si hay un elemento elegido y nada a medias; borra el aviso anterior."""
        self.note = None
        if self.picked is None:
            self.note = tr("Primero elige un elemento: Tab, un clic o el cursor encima"), "data"
            self.show()
        return self.picked is not None and not self.job

    def restore(self, source: list[Circuit], other: list[Circuit], nothing: str) -> None:
        self.cancel()
        self.note = None if source else (nothing, "data")
        if source:
            other.append(self.circuit)
            self.circuit, self.picked = source.pop(), None
        self.show()

    # --- Teclas ---

    def action_escape(self) -> None:
        self.note = None
        if self.start is not None or self.job:
            self.cancel()
        elif self.tool:
            self.tool = None
        else:
            self.dismiss()
            return
        self.show()

    def action_tool(self, kind: str) -> None:
        self.cancel()
        self.note, self.tool, self.picked = None, kind, None
        self.show()

    def action_go(self, dx: int, dy: int) -> None:
        self.note = None
        self.cursor = self.cursor[0] + dx * GRID, self.cursor[1] + dy * GRID
        if not self.tool and not self.job:
            self.picked = find(self.circuit, self.cursor, GRID / 5, self.picked)
        self.follow()
        self.show()

    def action_next(self, step: int) -> None:
        """Tab: el elemento siguiente, con el cursor en su extremo final."""
        self.cancel()
        self.note = self.tool = None
        count = len(self.circuit.elements)
        if count:
            self.picked = (self.picked + step) % count if self.picked is not None else 0 if step > 0 else count - 1
            self.cursor = self.circuit.elements[self.picked].end
            self.follow()
        self.show()

    def action_enter(self) -> None:
        self.note = None
        if self.tool and self.start is None:
            self.start = self.cursor
        elif self.tool or self.job:
            self.finish()
        else:
            self.edit()
            return
        self.show()

    def edit(self) -> None:
        """Abre los datos del elemento elegido."""
        if self.tool or self.job or self.picked is None:
            return
        index = self.picked

        def answer(new: Branch | None) -> None:
            if new is not None:
                self.commit(replace(self.circuit, index, new), index)
            self.show()

        self.app.push_screen(CircuitForm(self.circuit.elements[index]), answer)

    def action_grab(self, job: str) -> None:
        """m y e: coge el elemento elegido, o el extremo más cercano al cursor."""
        if self.job == job == "stretch":
            self.which = "start" if self.which == "end" else "end"
        elif self.job or not self.ready():
            return
        else:
            self.take(job, self.cursor)
        if job == "stretch":
            self.cursor = getattr(self.circuit.elements[self.picked], self.which)
            self.follow()
        self.show()

    def take(self, job: str, point: Point) -> None:
        element = self.circuit.elements[self.picked]
        self.tool, self.job, self.grabbed = None, job, self.cursor
        self.which = "start" if math.dist(point, element.start) < math.dist(point, element.end) else "end"

    def action_rotate(self) -> None:
        """g: 90° alrededor del extremo más cercano al cursor."""
        if self.ready():
            element = self.circuit.elements[self.picked]
            pivot = min(element.end, element.start, key=lambda end: math.dist(end, self.cursor))
            self.commit(*rotate(self.circuit, self.picked, pivot))
            self.cursor = pivot
            self.follow()
            self.show()

    def action_swap(self) -> None:
        if self.ready():
            self.commit(swap(self.circuit, self.picked), self.picked)
            self.show()

    def action_flip_label(self) -> None:
        """o: el nombre y el valor, al otro lado; la polaridad no cambia."""
        if self.ready():
            if self.circuit.elements[self.picked].kind == "wire":
                self.note = tr("Un cable no lleva nombre ni valor"), "data"
            else:
                self.commit(flip_label(self.circuit, self.picked), self.picked)
            self.show()

    def action_delete(self) -> None:
        if self.ready():
            self.commit(delete(self.circuit, self.picked), None)
            self.show()

    def action_undo(self) -> None:
        self.restore(self.past, self.future, tr("No hay nada que deshacer"))

    def action_redo(self) -> None:
        self.restore(self.future, self.past, tr("No hay nada que rehacer"))

    def action_straight(self) -> None:
        self.straight = not self.straight
        self.note = (tr("Los cables van rectos, en cualquier dirección") if self.straight
                     else tr("Los cables van en horizontal y vertical, con codo")), "data"
        self.show()

    def action_zoom(self, step: int) -> None:
        view = self.view()
        self.zoom(step, *view.cell(self.cursor))

    def zoom(self, step: int, column: int, row: int) -> None:
        """Acerca o aleja dejando en su sitio el punto que hay en esa celda."""
        there = self.view().point(column, row)
        place = SCALES.index(self.scale) + step
        if 0 <= place < len(SCALES):
            self.scale = SCALES[place]
            now = self.view().point(column, row)
            self.centre = snap((self.centre[0] + there[0] - now[0], self.centre[1] + there[1] - now[1]))
        self.show()

    def action_fit(self) -> None:
        """f: el circuito entero en pantalla, con la mayor escala que quepa."""
        points = [p for e in self.circuit.elements for p in (e.start, e.end)] or [self.cursor]
        low, high = ([pick(p[k] for p in points) for k in (0, 1)] for pick in (min, max))
        self.centre = snap(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2))
        view = self.view()
        room = [s for s in SCALES if (high[0] - low[0] + 3) * s <= view.columns
                and (high[1] - low[1] + 2) * s / 2 <= view.rows]     # con sitio para los nombres
        self.scale = max(room, default=SCALES[0])
        if not self.job and self.start is None and self.cursor not in points:
            self.cursor = min(points, key=lambda p: math.dist(p, self.cursor))
        self.show()

    def action_copy(self) -> None:
        """Ctrl+L: el código circuitikz, al portapapeles."""
        self.cancel()
        try:
            if not self.circuit.elements:
                raise ValueError(tr("el circuito está vacío"))
            code = circuit_latex(self.circuit)
        except ValueError as error:
            self.note = tr("No se ha copiado: {}", error), "error"
        else:
            self.note = (tr("✓ Código copiado al portapapeles: {} líneas", code.count("\n"))
                         if to_clipboard(self.app, code) else
                         tr("✓ Código enviado al portapapeles de la terminal: {} líneas", code.count("\n"))), "data"
        self.show()

    # --- Ratón ---

    def press(self, column: int, row: int) -> None:
        """Botón apretado: primer extremo de un elemento, o elegir lo que haya debajo."""
        self.note = None
        point = self.view().point(column, row)
        self.cursor = snap(point)
        if self.tool:
            self.pressed = "place"
            if self.start is None:
                self.start = self.cursor
        elif self.job:
            self.pressed = "drop"             # empezado con el teclado: el clic lo deja aquí
        else:
            self.picked = find(self.circuit, point, REACH, self.picked)
            if self.picked is not None:
                element = self.circuit.elements[self.picked]
                near = min(math.dist(point, element.start), math.dist(point, element.end))
                length = math.dist(element.start, element.end)
                self.pressed = "stretch" if near < min(REACH, length / 4) else "move"
                self.from_point = point
        self.show()

    def drag(self, column: int, row: int, held: bool) -> None:
        """El ratón se mueve: lleva el cursor si hay algo entre manos."""
        if not (self.tool or self.job or held and self.pressed):
            return
        cursor = snap(self.view().point(column, row))
        if cursor == self.cursor:
            return
        if held and self.pressed in ("move", "stretch") and not self.job:
            self.take(self.pressed, self.from_point)
        self.note, self.cursor = None, cursor
        if held:                              # sin botón, el dibujo no se desplaza solo
            self.follow()
        self.show()

    def release(self) -> None:
        """Botón soltado: acaba lo que se arrastraba. Un clic suelto solo pone el primer extremo."""
        pressed, self.pressed = self.pressed, None
        dragged = self.job if pressed in ("move", "stretch", "drop") else self.start not in (None, self.cursor)
        if dragged and not self.finish():
            self.cancel()
        self.show()
