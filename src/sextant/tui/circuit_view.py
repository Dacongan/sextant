"""Editor de circuitos (Ctrl+P → Circuitos): se dibuja con el ratón o el teclado y se copia el
código circuitikz.

Con el ratón: un clic en la paleta (circuit_palette.py) deja un elemento en la mano, y otro en el
dibujo lo pone. Arrastrar un elemento lo mueve; arrastrar desde un terminal saca un cable o, si el
elemento está elegido, mueve ese extremo. Con el teclado, el cursor hace de ratón, y Enter, de clic.

El circuito es siempre un Circuit de circuits.py. Cada cambio lo hace una función pura de
circuit_edit.py y da otro circuito, así que deshacer es volver al anterior. Lo que está a
medias (un elemento sin acabar, uno que se mueve) no cuenta hasta que se confirma.

Se guarda en archivos .sxc (circuit_file.py). Mientras haya cambios sin guardar se mantiene una
copia de recuperación (recovery.py), que se renueva con cada cambio.
"""

import gc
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
from textual.screen import Screen
from textual.widgets import Input, Static

from sextant import recovery
from sextant.circuit_connections import check_connections, check_wire
from sextant.circuit_edit import (
    GRID, add, angle_of, by_points, centre, check_place, delete, duplicate, ends, find, flip_dot, flip_label, hook,
    in_box, insert, joined, mirror_group, move_group, next_state, put, replace, rotate_group, snap, step, stretch, swap, terminal_at,
    touched, turn_to,
)
from sextant.circuit_file import circuit_path, circuit_text, parse_circuit, read_circuit, write_circuit
from sextant.circuit_solver import FrequencyError, labels
from sextant.circuit_unknown import solve_circuit
from sextant.circuits import KINDS, Branch, Circuit, Device, Point, check, circuit_latex, describe, state_of
from sextant.i18n import tr
from sextant.preview import compile_pdf, open_file
from sextant.tui import ship_render
from sextant.tui.circuit_draw import SCALES, View, draw, fit
from sextant.tui.circuit_palette import CircuitPalette
from sextant.tui.circuit_properties import CircuitProperties, fields_of
from sextant.tui.editor_properties import read_angle
from sextant.tui.circuit_results import CircuitResults
from sextant.tui.dialogs import Dialog
from sextant.tui.faults import safely
from sextant.tui.key_bar import Key, KeyBar
from sextant.tui.naval_view import ShipCanvas
from sextant.tui.theme import cell_tones, colors, rich_color, text_colors

START = Circuit([])
SCALE = 8                    # columnas por cm al abrir
REACH = 0.4                  # cm a los que el ratón encuentra un elemento o un terminal
MARGIN = 2                   # celdas que quedan siempre entre el cursor y el borde
HINT = tr("Elige un elemento en la paleta de la derecha y haz clic en el dibujo para ponerlo: g lo gira. "
          "Para unir dos terminales, arrastra de uno a otro.")
NOT_SAVED = tr("No se pudo guardar: {}")
NO_PREVIEW = tr("No hay vista previa: {}")


NO_MIRROR = tr("Se reflejan los símbolos de más de dos terminales y los grupos. Lo demás: g lo gira y x lo invierte")


def can_mirror(kind: str) -> bool:
    return len(KINDS[kind].terminals) > 1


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


class CircuitCanvas(ShipCanvas, can_focus=True):
    """El dibujo, con sus teclas y el ratón."""

    BINDINGS = [
        Binding("c", "screen.tool('wire')", tr("Cable")),
        Binding("r", "screen.tool('resistor')", tr("Resistencia")),
        Binding("v", "screen.tool('voltage source')", tr("Tensión"), key_display="v/V"),
        Binding("i", "screen.tool('current source')", tr("Corriente"), key_display="i/I"),
        Binding("V", "screen.tool('ac voltage source')", show=False),
        Binding("I", "screen.tool('ac current source')", show=False),
        Binding("k", "screen.tool('capacitor')", tr("Condensador")),
        Binding("h", "screen.tool('inductor')", tr("Bobina")),
        Binding("z", "screen.tool('impedance')", tr("Impedancia")),
        Binding("q", "screen.tool('npn')", tr("Transistor NPN")),
        Binding("D", "screen.tool('diode')", tr("Diodo"), key_display="D"),
        Binding("n", "screen.tool('node')", tr("Nudo")),
        Binding("t", "screen.tool('ground')", tr("Tierra"), key_display="t"),
        Binding("T", "screen.tool('terminal')", tr("Terminal"), key_display="T"),
        Binding("s", "screen.tool('switch')", tr("Interruptor")),
        Binding("B", "screen.tool('battery')", tr("Batería"), key_display="B"),
        Binding("P", "screen.tool('potentiometer')", tr("Potenciómetro"), key_display="P"),
        Binding("slash", "screen.search", tr("Buscar un elemento"), key_display="/"),
        Binding("ctrl+o", "screen.ask('open')", tr("Abrir")),
        Binding("ctrl+l", "screen.copy", tr("Copiar código")),
        Binding("ctrl+e", "screen.export", tr("Guardar .tex")),
        Binding("p", "screen.preview", tr("Ver PDF")),
        Binding("m", "screen.grab('move')", tr("Mover")),
        Binding("e", "screen.grab('stretch')", tr("Alargar")),
        Binding("g", "screen.rotate", tr("Girar 90°")),
        Binding("G", "screen.rotate(-1)", tr("Girar −90°"), key_display="G"),
        Binding("y", "screen.mirror", tr("Reflejar")),
        Binding("a", "screen.angle", tr("Ángulo")),
        Binding("d", "screen.duplicate", tr("Duplicar")),
        Binding("x", "screen.swap", tr("Invertir")),
        Binding("w", "screen.next_state", tr("Abrir o cerrar un contacto")),
        Binding("o", "screen.flip_label", tr("Texto al otro lado")),
        Binding("backspace", "screen.delete", tr("Borrar"), key_display="⌫"),
        Binding("delete", "screen.delete", show=False),
        Binding("space", "screen.mark", tr("Al grupo")),
        Binding("ctrl+a", "screen.mark_all", tr("Todo")),
        Binding("l", "screen.straight", tr("Codo/recta")),
        Binding("f", "screen.fit", tr("Encajar")),
        Binding("ctrl+z", "screen.undo", tr("Deshacer")),
        Binding("ctrl+y", "screen.redo", tr("Rehacer")),
        Binding("b", "screen.palette", tr("Paleta")),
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
        elif event.button == 3:
            self.screen.let_go()

    def on_mouse_move(self, event) -> None:
        self.screen.drag(event.x, event.y, held=self.app.mouse_captured is self)

    def on_leave(self) -> None:
        self.screen.mouse_left()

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
    """El dibujo, con la paleta a su derecha y, debajo, los avisos y qué hace Enter."""

    DEFAULT_CSS = """
    CircuitScreen { background: $background; }
    CircuitScreen #circuit-top { height: 1fr; }
    CircuitScreen #circuit-body { width: 1fr; border: round $secondary; }
    CircuitScreen #circuit-side { width: 32; }
    CircuitScreen #circuit-side.hidden { display: none; }
    CircuitScreen #circuit-message { height: 2; padding: 0 1; }
    CircuitScreen.-narrow #circuit-message { height: 3; }
    CircuitScreen #circuit-file { display: none; border: round $accent; }
    CircuitScreen #circuit-file.visible { display: block; }
    CircuitScreen #circuit-status { height: 1; padding: 0 1; color: $accent; }
    """
    BINDINGS = [Binding("escape", "escape", tr("Volver")), Binding("ctrl+s", "save", tr("Guardar")),
                Binding("ctrl+r", "solve", tr("Resolver"))]
    ALLOW_SELECT = False     # arrastrar no selecciona texto: repintaría la pantalla en cada movimiento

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
        self.mirrored = False                 # si va reflejado; se conserva igual que el ángulo
        self.angle = 0                        # del elemento que se está poniendo; el siguiente lo conserva
        self.waiting = False                  # True si lo que hay en la mano aún no se enseña
        self.placed: Point | None = None      # dónde se acaba de poner uno: ahí no se enseña el siguiente
        self.pulled = False                   # True si el cable ha salido de un terminal, sin herramienta
        self.near: Point | None = None        # el terminal que hay bajo el ratón
        self.mouse: Point | None = None       # dónde está el ratón; None si no está en el dibujo
        self.keyboard = False                 # True si se usan las flechas: entonces se ve el cursor
        self.box: tuple[Point, Point] | None = None      # recuadro que se está dibujando con el ratón
        self.turning: tuple | None = None     # último giro o reflejo: (circuito, elementos, centro)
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
        self.title_shown = ""
        self.lock = None                      # bloqueo de la copia de recuperación; None si no hay
        self.copy_error = ""                  # por qué no se puede escribir la copia

    def compose(self) -> ComposeResult:
        with Horizontal(id="circuit-top"):
            with Vertical(id="circuit-body"):
                yield CircuitCanvas()
            with Vertical(id="circuit-side"):
                yield CircuitPalette()
                yield CircuitProperties()
        yield Static(id="circuit-message")
        yield Input(id="circuit-file")
        yield Static(id="circuit-status")
        yield KeyBar(("screen.mark_all",), id="circuit-keys")

    def on_mount(self) -> None:
        self.query_one("#circuit-file", Input).cursor_blink = False
        if self.start_path is not None:
            if circuit_path(self.start_path).exists() or Path(self.start_path).expanduser().exists():
                self.open(self.start_path)
            else:
                self.path = circuit_path(self.start_path)    # se crea al guardar
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show())
        self.query_one(CircuitCanvas).focus()
        # Python repasa de vez en cuando toda la memoria, y el dibujo da un tirón de 40 ms. Lo que ya
        # está cargado no hace falta repasarlo.
        if not gc.get_freeze_count():
            gc.freeze()

    # --- Lo que se ve ---

    def view(self) -> View:
        size = self.query_one(CircuitCanvas).size
        return View(*self.centre, self.scale, max(size.width, 10), max(size.height, 5))

    def chosen(self) -> set[int]:
        """Los elementos sobre los que actúan las teclas: el grupo o, si no hay, el elegido."""
        return self.marked or ({self.picked} - {None})

    def attempt(self) -> tuple[Circuit, set[int]]:
        """El circuito como quedaría al confirmar lo que está a medias; ValueError si no se puede."""
        chosen = self.chosen()
        if self.tool == "wire":
            if self.start in (None, self.cursor):
                return self.circuit, set()
            circuit, _ = add(self.circuit, "wire", self.start, self.cursor, self.straight)
            return circuit, {k for k, e in enumerate(circuit.elements) if e not in self.circuit.elements}
        if self.tool:
            circuit, new = put(self.circuit, self.tool, self.cursor, self.angle, self.mirrored)
            return circuit, {new}
        if self.job in ("move", "copy") and self.cursor != self.grabbed:
            change = move_group if self.job == "move" else duplicate
            return insert(*change(self.circuit, chosen, self.cursor[0] - self.grabbed[0],
                                  self.cursor[1] - self.grabbed[1]))
        if self.job == "stretch" and self.cursor != getattr(self.circuit.elements[self.picked], self.which):
            circuit, new = stretch(self.circuit, self.picked, self.which, self.cursor, self.straight)
            return circuit, {new}
        return self.circuit, chosen

    def review(self, circuit: Circuit, chosen: set[int]) -> None:
        """Lanza un ValueError si lo que está a medias no cabe ahí, o si suelta o une algo que no toca."""
        check_place(circuit, chosen)
        if self.job and circuit is not self.circuit:
            check_connections(self.circuit, self.chosen(), circuit, chosen, copied=self.job == "copy",
                              freed=(self.which, self.cursor) if self.job == "stretch" else None)
        if self.tool == "wire" and circuit is not self.circuit:
            check_wire(self.circuit, circuit, self.start, self.cursor)

    def show(self) -> None:
        """Dibuja el circuito, con lo que está a medias, y pone los dos renglones de abajo."""
        if not self.is_mounted:
            return
        wrong, message, look = None, self.note, "active"
        circuit, chosen = self.circuit, self.chosen()
        in_hand = (self.tool or self.job) and not self.waiting
        try:
            if in_hand:
                circuit, chosen = self.attempt()
                self.review(circuit, chosen)
                look = "active" if "wire" == self.tool or self.job == "stretch" else "dim"
        except ValueError as error:
            message, look = message or (str(error), "error"), "error"
            if circuit is self.circuit and (self.start or self.job == "stretch"):
                wrong = (self.start or self.fixed_end(), self.cursor)    # no hay trazo: se enseña cuál sería
        if message is None:
            try:
                check(circuit)
            except ValueError as error:
                message = str(error), "error"
        if message is None and not circuit.elements:
            message = (HINT, "data")
        text, role = message or ("", "data")
        tones, palette = cell_tones(self.app)
        cells = draw(circuit, self.view(), tones, chosen, self.cursor if self.keyboard else None, wrong, self.box,
                     look, [] if look == "error" else self.marks(circuit, chosen))
        if self.tool == "wire" and not (self.waiting or self.keyboard or touched(self.circuit, self.cursor)):
            ship_render.write(cells, "×", *self.view().cell(self.cursor), tones["active"])     # dónde acabaría el cable
        self.query_one(CircuitCanvas).show(cells, palette, rich_color(colors(self.app)["background"]))
        self.query_one(CircuitPalette).show(None if self.pulled else self.tool)
        picked = set() if self.tool or self.box else self.chosen()
        self.query_one(CircuitProperties).show(
            self.circuit.elements[min(picked)] if len(picked) == 1 else None, len(picked))
        self.query_one("#circuit-keys", KeyBar).show(self.keys())
        # layout=False: su altura es fija, y volver a colocarlo todo repintaría la pantalla entera.
        self.query_one("#circuit-message", Static).update(Text(text, text_colors(self.app)[role]), layout=False)
        self.query_one("#circuit-status", Static).update(Text(self.status()), layout=False)
        title = tr("Circuitos") + (f" · {self.path.name}" if self.path else "") + (" ●" if self.changed else "")
        if self.copy_error:
            title += " · " + tr("⚠ sin copia de recuperación: {}", self.copy_error)
        body = self.query_one("#circuit-body")
        if title != self.title_shown:         # ponerlo, aunque sea el mismo, repinta también el dibujo
            body.border_title, self.title_shown = Text(title), title

    def marks(self, circuit: Circuit, chosen: set[int]) -> list[Point]:
        """Los terminales que se resaltan: los que quedarían conectados o, sin nada en la mano, el del ratón."""
        if self.tool == "wire":
            points = [] if self.waiting else [p for p in (self.start, self.cursor) if p is not None]
            return [p for p in points if touched(self.circuit, p)]
        if self.tool or self.job in ("move", "copy"):
            return [] if self.waiting else joined(circuit, chosen)
        return [self.near] if self.near and not self.job else []

    def keys(self) -> list[Key]:
        """Las teclas que sirven ahora, para el pie. Todas están en Ctrl+P → Teclas."""
        escape = "screen.escape"
        view = [("f", tr("Encajar"), "screen.fit"), ("+", "", "screen.zoom(1)"), ("-", "Zoom", "screen.zoom(-1)")]
        if self.query_one(CircuitPalette).has_focus_within:
            return [("Enter", tr("Cogerlo"), "screen.take_found"), ("↑↓", tr("Elegir otro"), "screen.choose_found"),
                    ("Esc", tr("Dejar de buscar"), escape)]
        turns = [("g", tr("Girar 90°"), "screen.rotate"), ("G", tr("Girar −90°"), "screen.rotate(-1)")]
        mirror = ("y", tr("Reflejar"), "screen.mirror")
        angle = ("a", tr("Ángulo"), "screen.angle")
        undo = [("^z", tr("Deshacer"), "screen.undo")] if self.past else []
        if self.asking:
            return [("Esc", tr("Cancelar"), escape)]
        if self.tool == "wire":
            return [("l", tr("Codo/recta"), "screen.straight"),
                    ("Esc", tr("Soltar") if self.start is None else tr("Cancelar"), escape), *undo, *view]
        if self.tool:
            return [*turns, *([mirror] if can_mirror(self.tool) else []), angle, ("Esc", tr("Soltar"), escape), *undo, *view]
        if self.job:
            other = [("e", tr("El otro extremo"), "screen.grab('stretch')")] if self.job == "stretch" else []
            return [("Enter", tr("Dejarlo aquí"), "screen.enter"), *other, ("Esc", tr("Cancelar"), escape), *view]
        chosen = self.chosen()
        if not chosen:
            redo = [("^y", tr("Rehacer"), "screen.redo")] if self.future else []
            return [("^r", tr("Resolver"), "screen.solve"), ("^s", tr("Guardar"), "screen.save"),
                    ("^o", tr("Abrir"), "screen.ask('open')"),
                    ("p", tr("Ver PDF"), "screen.preview"), ("^l", tr("Copiar"), "screen.copy"),
                    ("^e", ".tex", "screen.export"), *undo, *redo, ("^a", tr("Todo"), "screen.mark_all"),
                    ("/", tr("Buscar"), "screen.search"), *view, ("b", tr("Paleta"), "screen.palette"),
                    ("^p", tr("Menú"), "app.command_palette"),
                    ("Esc", tr("Volver"), escape)]
        move = [("m", tr("Mover"), "screen.grab('move')"), ("d", tr("Duplicar"), "screen.duplicate")]
        delete_it = ("⌫", tr("Borrar"), "screen.delete")
        if len(chosen) > 1:
            return [*turns, mirror, *move, ("o", tr("Texto") + " ⇄", "screen.flip_label"), delete_it,
                    ("␣", tr("Al grupo"), "screen.mark"), ("Esc", tr("Soltar"), escape), *undo]
        element = self.circuit.elements[min(chosen)]
        data = ("Enter", tr("Propiedades"), "screen.enter")
        kind = KINDS[element.kind]
        state = {"open": tr("Cerrar"), "closed": tr("Abrir"), "1": tr("Al 2"), "2": tr("Al 1")}
        change = [("w", state[state_of(element)], "screen.next_state")] if kind.states else []
        if isinstance(element, Device):
            dots = [("x", tr("Cambiar punto"), "screen.swap")] if len(kind.terminals) == 4 and kind.value_name else []
            return [data, *(turns + [mirror] * can_mirror(element.kind) + [angle] if "angle" in fields_of(element) else []),
                    *move, *change, *dots, delete_it,
                    ("Esc", tr("Soltar"), escape), *undo]
        stretch_it = ("e", tr("Alargar"), "screen.grab('stretch')")
        if element.kind == "wire":
            return [data, *move, stretch_it, delete_it, ("Esc", tr("Soltar"), escape), *undo]
        return [data, *turns, angle, *move, stretch_it, *(change or [("x", tr("Invertir"), "screen.swap")]),
                ("o", tr("Texto") + " ⇄", "screen.flip_label"), delete_it, ("Esc", tr("Soltar"), escape), *undo]

    def fixed_end(self) -> Point:
        element = self.circuit.elements[self.picked]
        return element.start if self.which == "end" else element.end

    def status(self) -> str:
        """Qué herramienta está activa y qué hace Enter."""
        if self.query_one(CircuitPalette).has_focus_within:
            return tr("Buscar un elemento · Enter: cogerlo · ↑ ↓: elegir otro · Esc: dejar de buscar")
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
            if self.tool != "wire":
                return tr("{} · Clic o Enter: ponerlo en {} · g: girar · Esc: soltarlo", name, where)
            name += " " + (tr("recto") if self.straight else tr("con codo"))
            if self.start is None:
                return tr("{} · Clic o Enter: empezarlo en {} · Esc: soltarlo", name, where)
            return tr("{} · Clic o Enter: acabarlo en {} · Esc: cancelar", name, where)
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
        if self.pulled:
            self.tool, self.pulled = None, False

    def finish(self) -> bool:
        """Confirma lo que está a medias; si no se puede, lo dice y sigue a medias.

        Lo recién puesto no queda elegido: así, de sus terminales sale un cable.
        """
        try:
            if self.job == "copy" and self.cursor == self.grabbed:
                raise ValueError(tr("La copia está encima del original: llévala a otro sitio"))
            circuit, chosen = self.attempt()
            self.review(circuit, chosen)
        except ValueError as error:
            self.note, self.waiting = (str(error), "error"), False
            return False
        self.commit(circuit, set() if self.tool else chosen)
        if self.tool not in (None, "wire"):
            self.waiting, self.placed = True, self.cursor
        self.cancel()
        return True

    def let_go(self) -> bool:
        """Suelta lo que haya en la mano o cancela lo que esté a medias. True si había algo."""
        self.note = None
        if self.start is not None or self.job:
            self.cancel()
        elif self.tool:
            self.tool = None
        else:
            return False
        self.show()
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
        if self.asking or not self.leave_properties():
            return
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
            self.turn_in_hand(name)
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
            circuit = by_points(read_circuit(path))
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
        self.query_one(CircuitProperties).apply()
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
            circuit = by_points(parse_circuit(copy.text))
        except ValueError as error:
            recovery.release(lock)            # se queda donde está, por si la abre un Sextant más nuevo
            self.note = tr("La copia {}", error), "error"
            self.show()
            return
        self.drop_copy()
        self.load(circuit, copy.path)
        self.lock, self.disk = lock, copy.saved
        try:
            self.saved = by_points(parse_circuit(copy.saved))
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
        elif self.query_one(CircuitPalette).has_focus_within:
            self.query_one(CircuitPalette).clear()
            self.query_one(CircuitCanvas).focus()
        elif self.query_one(CircuitProperties).has_focus_within:
            self.query_one(CircuitProperties).fill()      # como estaba
            self.query_one(CircuitCanvas).focus()
        elif self.let_go():
            return
        elif self.chosen():
            self.choose(set())
        else:
            self.dismiss()
            return
        self.show()

    def action_tool(self, kind: str) -> None:
        """Deja un elemento en la mano, donde esté el ratón o el cursor."""
        self.cancel()
        self.note, self.tool, self.near, self.waiting, self.placed = None, kind, None, False, None
        self.choose(set())
        self.keyboard = self.mouse is None
        if self.mouse or self.centred():
            self.cursor = self.aim(self.mouse or self.cursor)
        self.show()

    def action_palette(self) -> None:
        self.query_one("#circuit-side").toggle_class("hidden")

    def action_search(self) -> None:
        """/: escribir el nombre de un elemento para encontrarlo en la paleta."""
        self.cancel()
        self.note = self.tool = None
        self.query_one("#circuit-side").remove_class("hidden")
        self.query_one("#palette-search", Input).focus()
        self.call_after_refresh(self.show)

    def action_take_found(self) -> None:
        palette = self.query_one(CircuitPalette)
        if palette.found:
            self.pick_from_palette(palette.found[palette.place].kind)

    def action_choose_found(self) -> None:
        self.query_one(CircuitPalette).action_choose(1)

    def action_go(self, dx: int, dy: int) -> None:
        self.note = self.near = self.mouse = self.placed = None
        self.keyboard, self.waiting = True, False
        if self.keeps_step() or self.centred():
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

    def centred(self) -> bool:
        """True si lo que hay en la mano se lleva por el centro: así sus terminales van por la cuadrícula."""
        return self.tool not in (None, "wire") and len(KINDS[self.tool].terminals) != 1

    def keeps_step(self) -> bool:
        """True si se mueve algo cogido por la mitad: va de paso en paso, para no sacarlo de la cuadrícula."""
        return self.job in ("move", "copy") and self.grabbed not in [
            p for k in self.chosen() for p in ends(self.circuit.elements[k])]

    def aim(self, point: Point) -> Point:
        """El punto al que lleva el ratón."""
        if self.keeps_step():
            away = snap((point[0] - self.grabbed[0], point[1] - self.grabbed[1]))
            return self.grabbed[0] + away[0], self.grabbed[1] + away[1]
        if self.centred():
            return snap(point)
        if self.tool:
            return terminal_at(self.circuit, point, REACH) or hook(self.circuit, point)
        return hook(self.circuit, point, self.held())

    def action_next(self, step: int) -> None:
        """Tab: el elemento siguiente, con el cursor en su extremo final."""
        self.cancel()
        self.note = self.tool = None
        count = len(self.circuit.elements)
        if count:
            self.picked = (self.picked + step) % count if self.picked is not None else 0 if step > 0 else count - 1
            element = self.circuit.elements[self.picked]
            self.cursor = element.end if isinstance(element, Branch) else element.at
            self.follow()
        self.show()

    def action_enter(self) -> None:
        self.note = None
        if self.tool == "wire" and self.start is None:
            self.start = self.cursor
        elif self.tool or self.job:
            self.finish()
        else:
            self.edit()
            return
        self.show()

    def edit(self, field: str = "") -> None:
        """Lleva el cursor a las propiedades del elemento elegido."""
        chosen = self.chosen()
        if self.tool or self.job or self.picked is None:
            return
        if len(chosen) > 1:                   # de un grupo, el que hay bajo el cursor
            self.choose({self.picked})
        self.query_one("#circuit-side").remove_class("hidden")
        self.show()
        self.query_one(CircuitProperties).edit(field)

    def leave_properties(self, stay: bool = False) -> bool:
        """Aplica lo escrito en las propiedades y vuelve al dibujo. Si no vale, lo dice y da False.

        Con `stay`, el cursor se queda en la casilla para corregirlo; si no, queda lo que había.
        """
        panel = self.query_one(CircuitProperties)
        error = panel.apply()
        self.note = (error, "error") if error else None
        if error and not stay:
            panel.fill()
        if not error or not stay:
            self.query_one(CircuitCanvas).focus()
        self.show()
        return not error

    def change(self, new: Branch | Device, angle: float | None) -> None:
        """Cambia los datos del elemento elegido y, si se da, su ángulo: todo, un paso de deshacer.

        ValueError si, al girarlo, suelta o une algo que no toca.
        """
        circuit, index = replace(self.circuit, self.picked, new), self.picked
        if angle is not None:
            turned, index = turn_to(circuit, index, self.pivot(), angle)
            try:
                check_connections(circuit, {self.picked}, turned, {index})
            except ValueError as error:
                raise ValueError(tr("No se ha girado. {}", error)) from None
            circuit = turned
        self.commit(circuit, {index})
        self.show()

    def action_grab(self, job: str) -> None:
        """m y e: coge el elemento elegido, o el extremo más cercano al cursor."""
        if self.job == job == "stretch":
            self.which = "start" if self.which == "end" else "end"
        elif not self.ready(single=job == "stretch"):
            return
        elif job == "stretch" and self.is_symbol(tr("Ese símbolo no tiene longitud")):
            return
        else:
            self.take(job, self.cursor)
        if job == "stretch":
            self.cursor = getattr(self.circuit.elements[self.picked], self.which)
            self.follow()
        self.show()

    def is_symbol(self, why: str) -> bool:
        """True, y lo dice, si lo elegido es un símbolo de un punto y no se le puede hacer eso."""
        if isinstance(self.circuit.elements[self.picked], Device):
            self.note = why, "data"
            self.show()
            return True
        return False

    def take(self, job: str, point: Point) -> None:
        self.tool, self.job, self.grabbed = None, job, self.cursor
        if job == "stretch":
            element = self.circuit.elements[self.picked]
            self.which = "start" if math.dist(point, element.start) < math.dist(point, element.end) else "end"

    def action_duplicate(self) -> None:
        """d: una copia encima del original, que sigue al ratón o al cursor hasta el clic o Enter."""
        if self.ready():
            chosen, middle = self.chosen(), centre(self.circuit, self.chosen())
            if self.mouse and find(self.circuit, self.mouse, REACH) in chosen:
                middle = snap(self.mouse)     # cogida por donde está el ratón
            self.cursor = middle
            self.take("copy", middle)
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

    def action_rotate(self, way: int = 1) -> None:
        """g y G: 90° sobre su centro (way −1, al revés), tanto lo que hay en la mano como lo elegido."""
        if self.tool == "wire":
            self.note = tr("Un cable no se gira: va de un punto a otro"), "data"
        elif self.tool:
            self.note, self.angle = None, (self.angle + 90 * way) % 360
        elif self.ready():
            self.turn(partial(rotate_group, way=way), tr("No se ha girado. {}"))
        self.show()

    def turn(self, change: Callable, failed: str) -> None:
        """Gira o refleja lo elegido sobre su centro, si no se suelta ni se une nada que no toque."""
        chosen = self.chosen()
        pivot = centre(self.circuit, chosen)
        if self.turning and self.turning[0] is self.circuit and self.turning[1] == chosen:
            pivot = self.turning[2]           # varios seguidos: el mismo centro, y al volver queda igual
        circuit, turned = change(self.circuit, chosen, pivot)
        try:
            check_connections(self.circuit, chosen, circuit, turned)
        except ValueError as error:
            self.note = failed.format(error), "error"
        else:
            self.commit(circuit, turned)
            self.turning = self.circuit, self.chosen(), pivot

    def action_mirror(self) -> None:
        """y: refleja de izquierda a derecha un símbolo, en la mano o elegido, o un grupo entero."""
        if self.tool and can_mirror(self.tool):
            self.note, self.mirrored, self.angle = None, not self.mirrored, -self.angle % 360
        elif self.tool:
            self.note = NO_MIRROR, "data"
        elif self.ready():
            chosen = self.chosen()
            if len(chosen) == 1 and not can_mirror(self.circuit.elements[min(chosen)].kind):
                self.note = NO_MIRROR, "data"
            else:
                self.turn(mirror_group, tr("No se ha reflejado. {}"))
        self.show()

    def pivot(self) -> Point:
        """El extremo del elemento elegido más cercano al cursor, o el sitio de un símbolo."""
        element = self.circuit.elements[self.picked]
        if isinstance(element, Device):
            return element.at
        return min(element.end, element.start, key=lambda end: math.dist(end, self.cursor))

    def action_angle(self) -> None:
        """a: un ángulo cualquiera, para lo que hay en la mano o para el elemento elegido."""
        if self.tool == "wire":
            self.action_rotate()              # dice que un cable no se gira
        elif self.tool:
            self.ask("angle", tr("Ángulo, en grados"), f"{self.angle:g}",
                     tr("0 es hacia la derecha, y crece en sentido antihorario · Enter: girar · Esc: cancelar"))
        elif self.ready(single=True):
            if "angle" in fields_of(self.circuit.elements[self.picked]):
                self.edit("angle")
            else:
                self.note = tr("Eso no se gira"), "data"
                self.show()

    def turn_in_hand(self, text: str) -> None:
        """Gira lo que hay en la mano al ángulo escrito."""
        try:
            self.angle, self.note = read_angle(text) % 360, None
        except ValueError as error:
            self.note = str(error), "error"
        else:
            self.close_box()
        self.show()

    def action_swap(self) -> None:
        """x: cambia sus extremos o, si son dos bobinas, el punto de la segunda."""
        if self.ready(single=True) and (self.has_dots() or not self.is_symbol(tr("Ese símbolo no se puede invertir"))):
            self.commit(swap(self.circuit, self.picked), {self.picked})
            self.show()

    def has_dots(self) -> bool:
        return self.circuit.elements[self.picked].kind in ("transformer", "coupled inductors")

    def action_flip_dot(self, winding: str) -> None:
        """El punto de polaridad de una de las dos bobinas, a su otro extremo."""
        if self.ready(single=True) and self.has_dots():
            self.commit(flip_dot(self.circuit, self.picked, winding), {self.picked})
            self.show()

    def action_next_state(self) -> None:
        """w: abre o cierra un contacto, o cambia de lado un conmutador."""
        if self.ready(single=True):
            if KINDS[self.circuit.elements[self.picked].kind].states:
                self.commit(next_state(self.circuit, self.picked), {self.picked})
            else:
                self.note = tr("Eso no se abre ni se cierra"), "data"
            self.show()

    def action_flip_label(self) -> None:
        """o: el nombre y el valor, al otro lado; la polaridad no cambia."""
        if self.ready():
            circuit = self.circuit
            for k in self.chosen():
                if isinstance(circuit.elements[k], Branch) and circuit.elements[k].kind != "wire":
                    circuit = flip_label(circuit, k)
            if circuit is self.circuit:
                self.note = tr("Ese texto no se puede pasar al otro lado"), "data"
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
        points = [p for e in self.circuit.elements for p in ends(e)] or [self.cursor]
        view = self.view()
        x, y, self.scale = fit(self.circuit, view.columns, view.rows) if self.circuit.elements else (*self.cursor, SCALES[-1])
        self.centre = (x, y)
        if not self.job and self.start is None and self.cursor not in points:
            self.cursor = min(points, key=lambda p: math.dist(p, self.cursor))
        self.show()

    def code(self, document: bool, failed: str) -> str | None:
        """El código circuitikz. Si el circuito tiene un error, lo dice con `failed` y devuelve None."""
        self.cancel()
        try:
            if not self.circuit.elements:
                raise ValueError(tr("el circuito está vacío"))
            return safely(circuit_latex, self.circuit, document)
        except ValueError as error:
            self.note = failed.format(error), "error"
            self.show()
            return None

    def action_solve(self) -> None:
        """Ctrl+R: resuelve el circuito y abre los resultados. Si no se puede, dice abajo por qué."""
        if self.asking or not self.leave_properties():
            return
        self.cancel()
        self.tool = None
        try:
            if not self.circuit.elements:
                raise ValueError(tr("el circuito está vacío"))
            safely(solve_circuit, self.circuit)
        except FrequencyError:
            pass                          # se escribe allí
        except ValueError as error:
            self.note = tr("No se ha resuelto: {}", error), "error"
            self.show()
            return
        self.note = None
        self.show()
        picked = self.circuit.elements[self.picked] if self.picked is not None else None
        load = labels(self.circuit)[self.picked] if isinstance(picked, Branch) and picked.kind != "wire" else ""
        self.app.push_screen(CircuitResults(self.circuit, self.new_frequency, load,
                                            str(self.path.with_suffix("")) if self.path else ""))

    def new_frequency(self, circuit: Circuit) -> None:
        self.commit(circuit, self.chosen())
        self.show()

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
            pdf = safely(compile_pdf, code)
            safely(open_file, pdf)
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
        """Botón apretado: pone lo que hay en la mano, elige lo que haya debajo o empieza un recuadro."""
        if self.asking:                       # lo que se estaba escribiendo era para lo elegido antes
            self.after_save = None
            self.close_box()
        error = self.query_one(CircuitProperties).apply()
        self.keyboard, self.near = False, None
        self.note = (error, "error") if error else None
        point = self.mouse = self.view().point(column, row)
        self.cursor = self.aim(point)
        if self.tool == "wire":
            self.waiting = False
            self.pressed = "place" if self.start is None else "end"
            if self.start is None:
                self.start = self.cursor
        elif self.tool:
            self.finish()
        elif self.job:
            self.pressed = "drop"             # empezado con el teclado: el clic lo deja aquí
        else:
            self.pick(point)
        self.show()

    def pick(self, point: Point) -> None:
        """Elige lo que hay bajo el ratón y decide qué hará si se arrastra."""
        before = self.chosen()
        terminal = terminal_at(self.circuit, point, REACH)
        self.from_point = point
        self.picked = find(self.circuit, point, REACH, self.picked)
        if self.picked is None:
            self.marked, self.pressed = set(), "box"
            return
        if self.picked in self.marked:
            self.pressed = "move"
            return
        self.marked = set()
        if terminal is None:
            self.pressed = "move"
        elif self.picked in before and terminal in ends(self.circuit.elements[self.picked]):
            self.pressed = "stretch" if isinstance(self.circuit.elements[self.picked], Branch) else "move"
        else:                                 # no estaba elegido: de su terminal sale un cable
            self.pressed, self.cursor = "wire", terminal

    def drag(self, column: int, row: int, held: bool) -> None:
        """El ratón se mueve: lleva lo que haya en la mano o resalta el terminal que tenga debajo."""
        point = self.mouse = self.view().point(column, row)
        if not (self.tool or self.job or held and self.pressed):
            near = terminal_at(self.circuit, point, REACH)
            if near != self.near or self.keyboard:
                self.near, self.keyboard = near, False
                self.show()
            return
        if self.pressed == "box":
            self.box, self.cursor = (self.from_point, point), snap(point)
            self.choose(in_box(self.circuit, *self.box))
            self.show()
            return
        if held and self.pressed == "wire" and not self.tool:
            if (terminal_at(self.circuit, point, REACH) or hook(self.circuit, point)) == self.cursor:
                return                        # todavía es un clic
            self.choose(set())
            self.tool, self.pulled, self.start, self.waiting = "wire", True, self.cursor, False
        if held and self.pressed in ("move", "stretch") and not self.job:
            if hook(self.circuit, point) == self.cursor:
                return
            self.take(self.pressed, self.from_point)
        cursor = self.aim(point)
        if cursor == self.placed or cursor == self.cursor and not self.waiting and not self.keyboard:
            return
        self.note, self.near, self.cursor, self.placed = None, None, cursor, None
        self.waiting = self.keyboard = False
        if held:                              # sin botón, el dibujo no se desplaza solo
            self.follow()
        self.show()

    def release(self) -> None:
        """Botón soltado: acaba lo que se arrastraba. Un clic suelto solo pone el primer extremo."""
        pressed, self.pressed, self.box = self.pressed, None, None
        dragged = self.job if pressed in ("move", "stretch", "drop") else self.start not in (None, self.cursor)
        if dragged and not self.finish() and pressed not in ("end", "drop") or self.pulled:
            self.cancel()                     # no cabe ahí: vuelve a su sitio
        self.show()

    def mouse_left(self) -> None:
        """El ratón ha salido del dibujo: lo que llevaba deja de verse, sin soltarlo."""
        self.mouse = None
        if self.near or self.tool and self.start is None and not self.keyboard:
            self.near, self.waiting, self.placed = None, bool(self.tool), None
            self.show()

    def on_mouse_down(self, event) -> None:
        """Pulsar una tecla del pie con el cursor en las propiedades: antes, aplica lo escrito."""
        if self.query_one(CircuitProperties).has_focus_within \
                and isinstance(self.get_widget_at(event.screen_x, event.screen_y)[0], KeyBar):
            self.leave_properties()

    # --- Paleta ---

    def pick_from_palette(self, kind: str) -> None:
        """Clic en la paleta: el elemento queda en la mano y aparece al llegar al dibujo."""
        if self.asking:
            self.after_save = None
            self.close_box()
        self.query_one(CircuitProperties).apply()
        self.mouse = None
        self.action_tool(kind)
        self.waiting, self.keyboard = True, False
        self.query_one(CircuitCanvas).focus()
        self.show()
        self.call_after_refresh(self.show)     # el foco llega después: si no, abajo seguiría «Buscar un elemento»

    def carry(self, x: int, y: int) -> None:
        """Arrastrar desde la paleta: cuando llega al dibujo, sigue al ratón. x e y, en la pantalla."""
        area = self.query_one(CircuitCanvas).region
        if area.contains(x, y):
            self.drag(x - area.x, y - area.y, held=False)
        else:
            self.mouse_left()

    def drop_from_palette(self, x: int, y: int) -> None:
        """Soltar lo que viene de la paleta: pone uno. Si no se arrastró, era un clic y sigue en la mano."""
        area = self.query_one(CircuitCanvas).region
        if not self.tool or not area.contains(x, y):
            return
        self.press(x - area.x, y - area.y)
        self.pressed = None
        if self.tool != "wire" and self.note is None:
            self.tool, self.waiting = None, False
        self.show()

