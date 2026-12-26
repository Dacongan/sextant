"""Editor de circuitos (Ctrl+P → Circuitos): se dibuja con el teclado o el ratón y se copia el
código circuitikz.

El circuito es siempre un Circuit de circuits.py. Cada cambio lo hace una función pura de
circuit_edit.py y da otro circuito, así que deshacer es volver al anterior. Lo que está a
medias (un elemento sin acabar, uno que se mueve) no cuenta hasta que se confirma.

Se guarda en archivos .sxc (circuit_file.py). Mientras haya cambios sin guardar se mantiene una
copia de recuperación (recovery.py), que se renueva con cada cambio.
"""

import math
import subprocess
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen, Screen
from textual.widgets import Footer, Input, Label, Select, Static

from sextant import recovery
from sextant.circuit_edit import (
    GRID, add, angle_of, centre, check_editable, delete, duplicate, find, flip_label, hook, in_box, move_group,
    replace, rotate, rotate_group, snap, step, stretch, swap, turn_to,
)
from sextant.circuit_file import circuit_path, circuit_text, parse_circuit, read_circuit, write_circuit
from sextant.circuits import KINDS, Branch, Circuit, Point, check, circuit_latex, describe
from sextant.i18n import tr
from sextant.preview import compile_pdf, open_file
from sextant.tui.circuit_draw import SCALES, View, draw
from sextant.tui.dialogs import Dialog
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
NOT_SAVED = tr("No se pudo guardar: {}")
NO_PREVIEW = tr("No hay vista previa: {}")
EXAMPLES = {"ohm": "10 [Ω]", "volt": "12 [V]", "ampere": "2 [A]"}


def copy_preview(copy) -> str:
    """Lo que hay en una copia de recuperación: '5 elementos: V_1, R_1'"""
    try:
        elements = parse_circuit(copy.text).elements
    except ValueError as error:
        return tr("La copia {}", error)
    names = ", ".join(e.name for e in elements if e.name)
    return tr("{} elementos", len(elements)) + (f": {names}" if names else "")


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
        Binding("ctrl+s", "screen.save", tr("Guardar")),
        Binding("ctrl+o", "screen.ask('open')", tr("Abrir")),
        Binding("ctrl+l", "screen.copy", tr("Copiar código")),
        Binding("ctrl+e", "screen.export", tr("Guardar .tex")),
        Binding("p", "screen.preview", tr("Ver PDF")),
        Binding("m", "screen.grab('move')", tr("Mover")),
        Binding("e", "screen.grab('stretch')", tr("Alargar")),
        Binding("g", "screen.rotate", tr("Girar")),
        Binding("a", "screen.angle", tr("Ángulo")),
        Binding("d", "screen.duplicate", tr("Duplicar")),
        Binding("x", "screen.swap", tr("Invertir")),
        Binding("o", "screen.flip_label", tr("Texto al otro lado")),
        Binding("backspace", "screen.delete", tr("Borrar"), key_display="⌫"),
        Binding("delete", "screen.delete", show=False),
        Binding("space", "screen.mark", tr("Al grupo")),
        Binding("ctrl+a", "screen.mark_all", tr("Todo")),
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
        if self.screen.fitted:
            self.screen.show()
        else:                                 # un circuito abierto antes de saber cuánto sitio hay
            self.screen.action_fit()


class CircuitScreen(Screen):
    """El dibujo a toda la pantalla y, debajo, los avisos y qué hace Enter."""

    DEFAULT_CSS = """
    CircuitScreen { background: $background; }
    CircuitScreen #circuit-body { height: 1fr; border: round $secondary; }
    CircuitScreen #circuit-message { height: 2; padding: 0 1; }
    CircuitScreen.-narrow #circuit-message, CircuitScreen.-medium #circuit-message { height: 3; }
    CircuitScreen #circuit-file { display: none; border: round $accent; }
    CircuitScreen #circuit-file.visible { display: block; }
    CircuitScreen #circuit-status { height: 1; padding: 0 1; color: $accent; }
    """
    BINDINGS = [Binding("escape", "escape", tr("Volver"))]

    def __init__(self) -> None:
        super().__init__()
        self.circuit = START
        self.past: list[Circuit] = []
        self.future: list[Circuit] = []
        self.picked: int | None = None        # elemento elegido, el que hay bajo el cursor
        self.marked: set[int] = set()         # los del grupo; si no hay grupo, vale el elegido
        self.cursor: Point = (0, 0)
        self.tool: str | None = None          # elemento que se está poniendo, de KINDS
        self.start: Point | None = None       # y su primer extremo
        self.job: str | None = None           # "move", "copy" o "stretch", con lo elegido
        self.which = "end"                    # qué extremo se alarga
        self.grabbed: Point = (0, 0)          # dónde estaba el cursor al empezar a mover
        self.pressed: str | None = None       # lo que hará el ratón si se arrastra
        self.box: tuple[Point, Point] | None = None      # recuadro que se está dibujando con el ratón
        self.turning: tuple | None = None     # último giro de un grupo: (circuito, grupo, centro)
        self.straight = False                 # cables rectos en lugar de con codo
        self.note: tuple[str, str] | None = None    # último aviso: (texto, color)
        self.centre: Point = (0, 0)
        self.scale = SCALE
        self.fitted = True                    # False si falta encajarlo en la pantalla
        self.start_path: str | Path | None = None    # archivo que se abre al arrancar
        self.path: Path | None = None
        self.saved = START                    # el circuito que hay en el archivo
        self.disk = ""                        # y su texto, para saber si lo cambia otro programa
        self.asking = ""                      # "save", "open", "tex" o "angle" mientras se escribe abajo
        self.document = False                 # al guardar el .tex: documento completo o fragmento
        self.compiling = False                # True mientras se hace la vista previa
        self.after_save: Callable[[], None] | None = None    # al guardar: salir o abrir otro
        self.lock = None                      # bloqueo de la copia de recuperación; None si no hay
        self.copy_error = ""                  # por qué no se puede escribir la copia

    def compose(self) -> ComposeResult:
        with Vertical(id="circuit-body"):
            yield CircuitCanvas()
        yield Static(id="circuit-message")
        yield Input(id="circuit-file")
        yield Static(id="circuit-status")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#circuit-file", Input).cursor_blink = False
        if self.start_path is not None:
            if circuit_path(self.start_path).exists() or Path(self.start_path).expanduser().exists():
                self.open(self.start_path)
            else:
                self.path = circuit_path(self.start_path)    # se crea al guardar
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show())
        self.query_one(CircuitCanvas).focus()

    # --- Lo que se ve ---

    def view(self) -> View:
        size = self.query_one(CircuitCanvas).size
        return View(*self.centre, self.scale, max(size.width, 10), max(size.height, 5))

    def chosen(self) -> set[int]:
        """Los elementos sobre los que actúan las teclas: el grupo o, si no hay, el elegido."""
        return self.marked or ({self.picked} - {None})

    def attempt(self) -> tuple[Circuit, set[int]]:
        """El circuito como quedaría al confirmar lo que está a medias; ValueError si no se puede."""
        chosen, new = self.chosen(), None
        if self.start not in (None, self.cursor):
            circuit, new = add(self.circuit, self.tool, self.start, self.cursor, self.straight)
        elif self.job in ("move", "copy") and self.cursor != self.grabbed:
            change = move_group if self.job == "move" else duplicate
            return change(self.circuit, chosen, self.cursor[0] - self.grabbed[0], self.cursor[1] - self.grabbed[1])
        elif self.job == "stretch" and self.cursor != getattr(self.circuit.elements[self.picked], self.which):
            circuit, new = stretch(self.circuit, self.picked, self.which, self.cursor, self.straight)
        return (self.circuit, chosen) if new is None else (circuit, {new})

    def show(self) -> None:
        """Dibuja el circuito, con lo que está a medias, y pone los dos renglones de abajo."""
        if not self.is_mounted:
            return
        wrong, message = None, self.note
        try:
            circuit, chosen = self.attempt()
            check(circuit)
        except ValueError as error:
            message = message or (str(error), "error")
            try:
                circuit, chosen = self.attempt()
            except ValueError:                # no se puede dejar así: se enseña el trazo en rojo
                circuit, chosen = self.circuit, self.chosen()
                if self.start or self.job == "stretch":
                    wrong = (self.start or self.fixed_end(), self.cursor)
        if message is None and not circuit.elements:
            message = (HINT, "data")
        text, role = message or ("", "data")
        tones, palette = cell_tones(self.app)
        cells = draw(circuit, self.view(), tones, chosen, self.cursor, wrong, self.box)
        self.query_one(CircuitCanvas).show(cells, palette, rich_color(colors(self.app)["background"]))
        self.query_one("#circuit-message", Static).update(Text(text, text_colors(self.app)[role]))
        self.query_one("#circuit-status", Static).update(Text(self.status()))
        title = tr("Circuitos") + (f" · {self.path.name}" if self.path else "") + (" ●" if self.changed else "")
        if self.copy_error:
            title += " · " + tr("⚠ sin copia de recuperación: {}", self.copy_error)
        self.query_one("#circuit-body").border_title = Text(title)

    def fixed_end(self) -> Point:
        element = self.circuit.elements[self.picked]
        return element.start if self.which == "end" else element.end

    def status(self) -> str:
        """Qué herramienta está activa y qué hace Enter."""
        if self.asking:
            what = {"save": tr("guardar en ese archivo"), "open": tr("abrir ese archivo"),
                    "tex": tr("guardar el código en ese archivo"), "angle": tr("girar a ese ángulo")}
            return tr("Escribir · Enter: {} · Esc: cancelar", what[self.asking])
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
        chosen = self.chosen()
        several = tr("{} elementos", len(chosen)) if len(chosen) > 1 else picked
        if self.job == "move":
            return tr("Mover {} · Enter: dejarlo aquí, en {} · Esc: cancelar", several, where)
        if self.job == "copy":
            return tr("Duplicar {} · Enter: dejar la copia en {} · Esc: cancelar", several, where)
        if self.job == "stretch":
            return tr("Alargar {} · Enter: dejar el extremo en {} · e: el otro extremo · Esc: cancelar",
                      picked, where)
        if self.marked and picked:
            return tr("Grupo de {} · Enter: cambiar los datos de {} · Espacio: ponerlo o quitarlo · "
                      "Esc: soltar el grupo · {}", len(self.marked), picked, where)
        if self.marked:
            return tr("Grupo de {} · Enter: nada, aquí no hay ningún elemento · Esc: soltar el grupo · {}",
                      len(self.marked), where)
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

    def choose(self, elements: set[int]) -> None:
        """Deja elegidos unos elementos: uno solo no es un grupo."""
        self.marked = set(elements) if len(elements) > 1 else set()
        self.picked = min(elements) if len(elements) == 1 else None

    def commit(self, circuit: Circuit, chosen: set[int]) -> None:
        """Guarda un cambio hecho, para poder deshacerlo."""
        if circuit != self.circuit:
            self.past.append(self.circuit)
            self.future.clear()
            self.circuit = circuit
            self.keep_copy()
        self.choose(chosen)

    def cancel(self) -> None:
        """Deja lo que esté a medias, sin soltar la herramienta."""
        self.start = self.job = self.pressed = self.box = None

    def finish(self) -> bool:
        """Confirma lo que está a medias; si no se puede, lo dice y sigue a medias."""
        try:
            self.commit(*self.attempt())
        except ValueError as error:
            self.note = str(error), "error"
            return False
        self.cancel()
        return True

    def ready(self, single: bool = False) -> bool:
        """True si hay algo elegido y nada a medias; borra el aviso anterior.

        Con `single`, tiene que ser un solo elemento, y queda en `picked`.
        """
        self.note, chosen = None, self.chosen()
        if self.job:
            return False
        if not chosen:
            self.note = tr("Primero elige un elemento: Tab, un clic o el cursor encima"), "data"
        elif single and len(chosen) > 1:
            self.note = tr("Eso se hace de uno en uno: Esc suelta el grupo"), "data"
        elif single:
            self.choose(chosen)
        if self.note:
            self.show()
        return not self.note

    def restore(self, source: list[Circuit], other: list[Circuit], nothing: str) -> None:
        self.cancel()
        self.note = None if source else (nothing, "data")
        if source:
            other.append(self.circuit)
            self.circuit = source.pop()
            self.choose(set())
            self.keep_copy()
        self.show()

    # --- Archivos ---

    @property
    def changed(self) -> bool:
        """True si hay cambios sin guardar."""
        return self.circuit != self.saved

    def action_save(self) -> None:
        self.after_save = None
        self.save_or_ask()

    def save_or_ask(self) -> None:
        """Guarda en su archivo. Pide un nombre si no tiene, y permiso si el archivo ha cambiado."""
        if self.path is None:
            self.ask_file("save")
        elif self.path.exists() and recovery.file_text(self.path) != self.disk:
            self.ask_overwrite(self.path, tr("El archivo ha cambiado desde que lo abriste"), self.save)
        else:
            self.save(self.path)

    def action_ask(self, mode: str) -> None:
        self.after_save = None
        self.ask_file(mode)

    def ask_file(self, mode: str) -> None:
        """Pide el nombre del archivo en la casilla de abajo."""
        self.cancel()
        self.ask(mode, tr("Guardar como") if mode == "save" else tr("Abrir"),
                 str(self.path) if self.path else tr("circuito.sxc"),
                 tr("Escribe el archivo y pulsa Enter · Esc cancela"))

    def ask(self, what: str, title: str, value: str, note: str) -> None:
        """Abre la casilla de abajo para escribir un dato."""
        self.asking = what
        box = self.query_one("#circuit-file", Input)
        box.value, box.border_title = value, title
        box.add_class("visible")
        box.focus()
        self.note = note, "data"
        self.show()

    def close_box(self) -> None:
        self.asking = ""
        self.query_one("#circuit-file", Input).remove_class("visible")
        self.query_one(CircuitCanvas).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        name = event.value.strip()
        if not name:
            return
        if self.asking == "angle":
            self.turn_to(name)
        elif self.asking in ("save", "tex"):
            path, write = circuit_path(name), self.save
            if self.asking == "tex":
                path, write = Path(name).expanduser(), self.write_tex
                path = path if path.suffix.lower() == ".tex" else path.with_name(path.name + ".tex")
            if path.exists():
                self.ask_overwrite(path, tr("Ese archivo ya existe"), write)
            else:
                write(path)
        else:
            self.confirm_changes(partial(self.open, name), tr("Abrir sin guardar"))

    def ask_overwrite(self, path: Path, why: str, write: Callable[[Path], None]) -> None:
        def answer(choice: str | None) -> None:
            if choice == "overwrite":
                write(path)
            elif choice == "other" and not self.asking:
                self.ask_file("save")

        self.app.push_screen(Dialog(why, str(path), {
            "other": tr("Elegir otro nombre"), "overwrite": tr("Sobrescribir")}), answer)

    def save(self, path: Path) -> None:
        """Guarda el circuito y, si se estaba saliendo o abriendo otro, sigue con ello."""
        try:
            self.path = write_circuit(path, self.circuit)
        except OSError as error:
            self.note = NOT_SAVED.format(error), "error"
            self.show()
            return
        self.saved, self.disk = self.circuit, recovery.file_text(self.path)
        self.drop_copy()
        self.close_box()
        self.note = tr("✓ Guardado en {}", self.path), "data"
        self.show()
        then, self.after_save = self.after_save, None
        if then is not None:
            then()

    def open(self, name: str | Path) -> None:
        """Abre un archivo. Si no se puede, lo dice y todo sigue como estaba, también el archivo."""
        path = Path(name).expanduser()
        if not path.exists():
            path = circuit_path(path)
        try:
            circuit = read_circuit(path)
            check_editable(circuit)
        except (OSError, ValueError) as error:
            reason = error.strerror or str(error) if isinstance(error, OSError) else str(error)
            self.note = tr("No se ha abierto {}: {}", path, reason), "error"
            self.show()
            return
        self.drop_copy()
        self.load(circuit, path)
        self.saved, self.disk = circuit, recovery.file_text(path)
        self.close_box()
        self.note = tr("Abierto: {} elementos", len(circuit.elements)), "data"
        self.show()

    def load(self, circuit: Circuit, path: Path | None) -> None:
        """Pone otro circuito en la pantalla, sin nada que deshacer."""
        self.cancel()
        self.circuit, self.path = circuit, path
        self.past, self.future, self.tool = [], [], None
        self.choose(set())
        self.fitted = False
        if self.is_mounted:
            self.action_fit()

    def confirm_changes(self, then: Callable[[], None], discard: str) -> None:
        """Antes de salir o de abrir otro, pregunta qué hacer con los cambios.

        `then` se llama al terminar, salvo que se cancele o que no se haya podido guardar.
        `discard` es el texto del botón que sigue sin guardar.
        """
        if not self.changed:
            then()
            return

        def answer(choice: str | None) -> None:
            if choice == "discard":
                then()
            elif choice == "save":
                self.app.open_tool("circuits")    # si falla, el aviso sale aquí
                self.after_save = then
                self.save_or_ask()

        name = str(self.path) if self.path else tr("circuito sin guardar")
        self.app.push_screen(Dialog(tr("Hay cambios sin guardar"), name, {
            "save": tr("Guardar"), "discard": discard, "cancel": tr("Cancelar")}), answer)

    # --- Copia de recuperación ---

    def keep_copy(self) -> None:
        """Tras cada cambio, guarda la copia. Si no se puede, lo dice el título y se sigue trabajando."""
        if not self.changed:
            self.drop_copy()
            return
        self.copy_error = ""
        try:
            if self.lock is None:
                self.lock = recovery.new_lock(circuits=True)
            recovery.write_copy(self.lock, self.path, circuit_text(self.circuit), self.disk or "")
        except OSError as error:
            self.copy_error = error.strerror or str(error)

    def drop_copy(self) -> None:
        """Borra la copia: el circuito está guardado o se ha descartado."""
        if self.lock is not None:
            recovery.delete_copy(self.lock)
            self.lock = None
        self.copy_error = ""

    def recover(self, lock, copy) -> None:
        """Vuelve al circuito como estaba, con sus cambios sin guardar. Su archivo no se toca."""
        try:
            circuit = parse_circuit(copy.text)
            check_editable(circuit)
        except ValueError as error:
            recovery.release(lock)            # se queda donde está, por si la abre un Sextant más nuevo
            self.note = tr("La copia {}", error), "error"
            self.show()
            return
        self.drop_copy()
        self.load(circuit, copy.path)
        self.lock, self.disk = lock, copy.saved
        try:
            self.saved = parse_circuit(copy.saved)
        except ValueError:                    # el archivo no existía
            self.saved = START
        self.note = tr("Recuperado: Ctrl+S lo guarda"), "data"
        self.show()

    # --- Teclas ---

    def action_escape(self) -> None:
        self.note = None
        if self.asking:
            self.after_save = None
            self.close_box()
        elif self.start is not None or self.job:
            self.cancel()
        elif self.tool:
            self.tool = None
        elif self.marked:
            self.marked = set()
        else:
            self.dismiss()
            return
        self.show()

    def action_tool(self, kind: str) -> None:
        self.cancel()
        self.note, self.tool = None, kind
        self.choose(set())
        self.show()

    def action_go(self, dx: int, dy: int) -> None:
        self.note = None
        if self.keeps_step():
            self.cursor = self.cursor[0] + dx * GRID, self.cursor[1] + dy * GRID
        else:
            self.cursor = step(self.circuit, self.cursor, dx, dy, self.held())
        if not self.tool and not self.job:
            self.picked = find(self.circuit, self.cursor, GRID / 5, self.picked)
        self.follow()
        self.show()

    def held(self) -> set[int]:
        """Lo que se está moviendo: el cursor no se engancha a sus propios extremos."""
        return self.chosen() if self.job in ("move", "stretch") else set()

    def keeps_step(self) -> bool:
        """True si se mueve algo cogido por la mitad: va de paso en paso, para no sacarlo de la cuadrícula."""
        return self.job in ("move", "copy") and self.grabbed not in [
            p for k in self.chosen() for p in (self.circuit.elements[k].start, self.circuit.elements[k].end)]

    def aim(self, point: Point) -> Point:
        """El punto al que lleva el ratón."""
        if self.keeps_step():
            away = snap((point[0] - self.grabbed[0], point[1] - self.grabbed[1]))
            return self.grabbed[0] + away[0], self.grabbed[1] + away[1]
        return hook(self.circuit, point, self.held())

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
                marked = self.marked
                self.commit(replace(self.circuit, index, new), {index})
                self.marked = marked
            self.show()

        self.app.push_screen(CircuitForm(self.circuit.elements[index]), answer)

    def action_grab(self, job: str) -> None:
        """m y e: coge el elemento elegido, o el extremo más cercano al cursor."""
        if self.job == job == "stretch":
            self.which = "start" if self.which == "end" else "end"
        elif not self.ready(single=job == "stretch"):
            return
        else:
            self.take(job, self.cursor)
        if job == "stretch":
            self.cursor = getattr(self.circuit.elements[self.picked], self.which)
            self.follow()
        self.show()

    def take(self, job: str, point: Point) -> None:
        self.tool, self.job, self.grabbed = None, job, self.cursor
        if job == "stretch":
            element = self.circuit.elements[self.picked]
            self.which = "start" if math.dist(point, element.start) < math.dist(point, element.end) else "end"

    def action_duplicate(self) -> None:
        """d: una copia que sigue al cursor hasta Enter. Empieza un poco apartada, para que se vea."""
        if self.ready():
            self.take("copy", self.cursor)
            self.cursor = self.cursor[0] + 2 * GRID, self.cursor[1] - 2 * GRID
            self.follow()
            self.show()

    def action_mark(self) -> None:
        """Espacio: pone en el grupo el elemento elegido, o lo quita."""
        self.note = None
        if self.tool or self.job:
            return
        if self.picked is None:
            self.note = tr("Primero elige un elemento: Tab, un clic o el cursor encima"), "data"
        else:
            self.marked = self.marked ^ {self.picked}
        self.show()

    def action_mark_all(self) -> None:
        self.cancel()
        self.note = self.tool = None
        self.choose(set(range(len(self.circuit.elements))))
        self.show()

    def action_rotate(self) -> None:
        """g: 90° alrededor del extremo más cercano al cursor o, en un grupo, de su centro."""
        if not self.ready():
            return
        if len(self.chosen()) > 1:
            pivot = centre(self.circuit, self.marked)
            if self.turning and self.turning[0] is self.circuit and self.turning[1] == self.marked:
                pivot = self.turning[2]       # giros seguidos: el mismo centro, y a los cuatro queda igual
            self.commit(*rotate_group(self.circuit, self.marked, pivot))
            self.turning = self.circuit, self.marked, pivot
            self.show()
        elif self.ready(single=True):
            pivot = self.pivot()
            circuit, index = rotate(self.circuit, self.picked, pivot)
            self.commit(circuit, {index})
            self.cursor = pivot
            self.follow()
            self.show()

    def pivot(self) -> Point:
        """El extremo del elemento elegido más cercano al cursor."""
        element = self.circuit.elements[self.picked]
        return min(element.end, element.start, key=lambda end: math.dist(end, self.cursor))

    def action_angle(self) -> None:
        """a: pide el ángulo exacto del elemento."""
        if self.ready(single=True):
            element = self.circuit.elements[self.picked]
            x, y = self.pivot()
            self.ask("angle", tr("Ángulo de {}, en grados", describe(element)), f"{angle_of(element):g}",
                     tr("Gira alrededor de ({}, {}) sin cambiar su longitud. 0 es hacia la derecha, y crece en "
                        "sentido antihorario · Enter: girar · Esc: cancelar", f"{x:g}", f"{y:g}"))

    def turn_to(self, text: str) -> None:
        try:
            angle = float(text.replace(",", ".").removesuffix("°"))
            if not math.isfinite(angle):
                raise ValueError
        except ValueError:
            self.note = tr("Escribe un número de grados, como 30 o 22.5"), "error"
            self.show()
            return
        pivot = self.pivot()
        circuit, index = turn_to(self.circuit, self.picked, pivot, angle)
        self.commit(circuit, {index})
        self.cursor, self.note = pivot, None
        self.close_box()
        self.follow()
        self.show()

    def action_swap(self) -> None:
        if self.ready(single=True):
            self.commit(swap(self.circuit, self.picked), {self.picked})
            self.show()

    def action_flip_label(self) -> None:
        """o: el nombre y el valor, al otro lado; la polaridad no cambia."""
        if self.ready():
            circuit = self.circuit
            for k in self.chosen():
                if circuit.elements[k].kind != "wire":
                    circuit = flip_label(circuit, k)
            if circuit is self.circuit:
                self.note = tr("Un cable no lleva nombre ni valor"), "data"
            self.commit(circuit, self.chosen())
            self.show()

    def action_delete(self) -> None:
        if self.ready():
            self.commit(delete(self.circuit, *self.chosen()), set())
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
        self.fitted = True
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

    def code(self, document: bool, failed: str) -> str | None:
        """El código circuitikz. Si el circuito tiene un error, lo dice con `failed` y devuelve None."""
        self.cancel()
        try:
            if not self.circuit.elements:
                raise ValueError(tr("el circuito está vacío"))
            return circuit_latex(self.circuit, document)
        except ValueError as error:
            self.note = failed.format(error), "error"
            self.show()
            return None

    def action_export(self) -> None:
        """Ctrl+E: pregunta qué se quiere y, después, el nombre del archivo .tex."""
        def answer(choice: str | None) -> None:
            if choice in ("fragment", "document"):
                self.document, self.after_save = choice == "document", None
                self.ask("tex", tr("Guardar el .tex"),
                         str(self.path.with_suffix(".tex")) if self.path else tr("circuito.tex"),
                         tr("Escribe el archivo y pulsa Enter · Esc cancela"))

        if self.code(False, NOT_SAVED) is not None:
            self.app.push_screen(Dialog(tr("Guardar el circuito en LaTeX"), tr(
                "Fragmento: para incluirlo con \\input en tu documento.\n"
                "Documento completo: listo para compilar."), {
                    "fragment": tr("Fragmento"), "document": tr("Documento completo"),
                    "cancel": tr("Cancelar")}), answer)

    def write_tex(self, path: Path) -> None:
        code = self.code(self.document, NOT_SAVED)
        if code is None:
            return
        try:
            path.write_text(code, encoding="utf-8", newline="\n")
        except OSError as error:
            self.note = NOT_SAVED.format(error), "error"
        else:
            self.close_box()
            self.note = tr("✓ Guardado en {}", path), "data"
        self.show()

    def action_preview(self) -> None:
        """p: compila el circuito en un hilo y abre el PDF en el visor del sistema."""
        if self.compiling:
            return
        code = self.code(True, NO_PREVIEW)
        if code is not None:
            self.compiling = True
            self.note = tr("Compilando la vista previa…"), "data"
            self.show()
            self.run_worker(partial(self.preview, code), thread=True, group="preview")

    def preview(self, code: str) -> None:
        try:
            pdf = compile_pdf(code)
            open_file(pdf)
            note = tr("✓ Vista previa abierta: {}", pdf), "data"
        except (OSError, ValueError) as error:
            note = NO_PREVIEW.format(error), "error"
        self.app.call_from_thread(self.previewed, note)

    def previewed(self, note: tuple[str, str]) -> None:
        self.compiling, self.note = False, note
        self.show()

    def action_copy(self) -> None:
        """Ctrl+L: el código circuitikz, al portapapeles."""
        code = self.code(False, tr("No se ha copiado: {}"))
        if code is not None:
            self.note = (tr("✓ Código copiado al portapapeles: {} líneas", code.count("\n"))
                         if to_clipboard(self.app, code) else
                         tr("✓ Código enviado al portapapeles de la terminal: {} líneas", code.count("\n"))), "data"
        self.show()

    # --- Ratón ---

    def press(self, column: int, row: int) -> None:
        """Botón apretado: primer extremo de un elemento, elegir lo que haya debajo o empezar un recuadro."""
        if self.asking:                       # lo que se estaba escribiendo era para lo elegido antes
            self.after_save = None
            self.close_box()
        self.note = None
        point = self.view().point(column, row)
        self.cursor = self.aim(point)
        if self.tool:
            self.pressed = "place"
            if self.start is None:
                self.start = self.cursor
        elif self.job:
            self.pressed = "drop"             # empezado con el teclado: el clic lo deja aquí
        else:
            self.picked = find(self.circuit, point, REACH, self.picked)
            self.from_point = point
            if self.picked in self.marked:
                self.pressed = "move"
            elif self.picked is None:
                self.marked, self.pressed = set(), "box"
            else:
                self.marked = set()
                element = self.circuit.elements[self.picked]
                near = min(math.dist(point, element.start), math.dist(point, element.end))
                length = math.dist(element.start, element.end)
                self.pressed = "stretch" if near < min(REACH, length / 4) else "move"
        self.show()

    def drag(self, column: int, row: int, held: bool) -> None:
        """El ratón se mueve: lleva el cursor si hay algo entre manos."""
        if not (self.tool or self.job or held and self.pressed):
            return
        point = self.view().point(column, row)
        if self.pressed == "box":
            self.box, self.cursor = (self.from_point, point), snap(point)
            self.choose(in_box(self.circuit, *self.box))
            self.show()
            return
        if held and self.pressed in ("move", "stretch") and not self.job:
            if hook(self.circuit, point) == self.cursor:
                return                        # todavía es un clic
            self.take(self.pressed, self.from_point)
        cursor = self.aim(point)
        if cursor == self.cursor:
            return
        self.note, self.cursor = None, cursor
        if held:                              # sin botón, el dibujo no se desplaza solo
            self.follow()
        self.show()

    def release(self) -> None:
        """Botón soltado: acaba lo que se arrastraba. Un clic suelto solo pone el primer extremo."""
        pressed, self.pressed, self.box = self.pressed, None, None
        dragged = self.job if pressed in ("move", "stretch", "drop") else self.start not in (None, self.cursor)
        if dragged and not self.finish():
            self.cancel()
        self.show()
