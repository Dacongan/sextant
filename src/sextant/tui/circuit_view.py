"""Editor de circuitos (Ctrl+P → Circuitos): se dibuja con el ratón o el teclado y se copia el
código circuitikz.

La pantalla, el ratón y los archivos son los de cualquier editor y están en editor_view.py. Aquí está lo
de los circuitos: los cables, girar y reflejar, los contactos y resolver.

El circuito es siempre un Circuit de circuits.py. Cada cambio lo hace una función pura de
circuit_edit.py y da otro circuito. Se guarda en archivos .sxc (circuit_file.py).
"""

import math
from collections.abc import Callable
from functools import partial
from pathlib import Path

from textual.binding import Binding

from sextant import circuit_edit, recovery
from sextant.circuit_connections import check_connections, check_wire
from sextant.circuit_edit import (
    add, by_points, centre, check_place, duplicate, flip_dot, flip_label, insert, joined, mirror_group, move_group,
    next_state, put, replace, rotate_group, stretch, swap, touched, turn_to,
)
from sextant.circuit_file import circuit_path, circuit_text, parse_circuit, read_circuit
from sextant.circuit_solver import FrequencyError, labels
from sextant.circuit_unknown import solve_circuit
from sextant.circuits import KINDS, Branch, Circuit, Device, Point, check, circuit_latex, describe, state_of
from sextant.i18n import tr
from sextant.preview import compile_pdf, open_file
from sextant.tui import ship_render
from sextant.tui.circuit_draw import draw, fit
from sextant.tui.circuit_palette import CircuitPalette
from sextant.tui.circuit_properties import CircuitProperties, fields_of
from sextant.tui.circuit_results import CircuitResults
from sextant.tui.editor_properties import read_angle
from sextant.tui.editor_view import (
    DELETE_KEYS, FILE_KEYS, GROUP_KEYS, MOVE_KEYS, VIEW_KEYS, EditorCanvas, EditorScreen, to_clipboard,
)
from sextant.tui.faults import safely
from sextant.tui.key_bar import Key

NO_MIRROR = tr("Se reflejan los símbolos de más de dos terminales y los grupos. Lo demás: g lo gira y x lo invierte")
# Teclas del pie.
TURNS = [("g", tr("Girar 90°"), "screen.rotate"), ("G", tr("Girar −90°"), "screen.rotate(-1)")]
MIRROR, ANGLE = ("y", tr("Reflejar"), "screen.mirror"), ("a", tr("Ángulo"), "screen.angle")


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


class CircuitCanvas(EditorCanvas):
    """El dibujo, con sus teclas."""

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
        *FILE_KEYS,
        *MOVE_KEYS,
        Binding("g", "screen.rotate", tr("Girar 90°")),
        Binding("G", "screen.rotate(-1)", tr("Girar −90°"), key_display="G"),
        Binding("y", "screen.mirror", tr("Reflejar")),
        Binding("a", "screen.angle", tr("Ángulo")),
        Binding("d", "screen.duplicate", tr("Duplicar")),
        Binding("x", "screen.swap", tr("Invertir")),
        Binding("w", "screen.next_state", tr("Abrir o cerrar un contacto")),
        Binding("o", "screen.flip_label", tr("Texto al otro lado")),
        *DELETE_KEYS,
        *GROUP_KEYS,
        Binding("l", "screen.straight", tr("Codo/recta")),
        *VIEW_KEYS,
    ]


class CircuitScreen(EditorScreen):
    BINDINGS = [Binding("ctrl+r", "solve", tr("Resolver"))]
    TOOL, PREFIX, NAME = "circuits", "circuit", tr("Circuitos")
    FILE, UNNAMED, NOTHING = tr("circuito.sxc"), tr("circuito sin guardar"), tr("el circuito está vacío")
    EXPORT = tr("Guardar el circuito en LaTeX")
    HINT = tr("Elige un elemento en la paleta de la derecha y haz clic en el dibujo para ponerlo: g lo gira. "
              "Para unir dos terminales, arrastra de uno a otro.")
    EMPTY, LINES = Circuit([]), ("wire",)
    CANVAS, PALETTE, PROPERTIES = CircuitCanvas, CircuitPalette, CircuitProperties
    geometry = circuit_edit
    ASKS = EditorScreen.ASKS | {"angle": tr("girar a ese ángulo")}

    def __init__(self) -> None:
        super().__init__()
        self.mirrored = False                 # si va reflejado lo que se pone; se conserva igual que el ángulo
        self.angle = 0                        # del elemento que se está poniendo; el siguiente lo conserva
        self.turning: tuple | None = None     # último giro o reflejo: (circuito, elementos, centro)
        self.straight = False                 # cables rectos en lugar de con codo

    @property
    def circuit(self) -> Circuit:
        """El dibujo, que aquí es un circuito."""
        return self.drawing

    @circuit.setter
    def circuit(self, circuit: Circuit) -> None:
        self.drawing = circuit

    # --- El circuito y sus archivos ---

    def file_for(self, path: str | Path) -> Path:
        return circuit_path(path)

    def file_text(self) -> str:
        return circuit_text(self.circuit)

    def parse(self, text: str) -> Circuit:
        return by_points(parse_circuit(text))

    def read(self, path: Path) -> Circuit:
        return by_points(read_circuit(path))

    def new_lock(self):
        return recovery.new_lock(circuits=True)

    def latex(self, document: bool) -> str:
        return circuit_latex(self.circuit, document)

    def open_pdf(self, code: str) -> Path:
        pdf = compile_pdf(code)
        open_file(pdf)
        return pdf

    def copy_text(self, text: str) -> bool:
        return to_clipboard(self.app, text)

    def check(self, circuit: Circuit) -> None:
        check(circuit)

    def describe(self, element: Branch | Device) -> str:
        return describe(element)

    # --- Lo que está a medias ---

    def by_centre(self, kind: str) -> bool:
        """Así los terminales de un elemento van por la cuadrícula."""
        return len(KINDS[kind].terminals) != 1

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

    # --- Lo que se ve ---

    def framed(self, columns: int, rows: int) -> tuple[float, float, int]:
        return fit(self.circuit, columns, rows)

    def picture(self, circuit: Circuit, chosen: set[int], tones: dict, wrong: tuple[Point, Point] | None, look: str):
        cells = draw(circuit, self.view(), tones, chosen, self.cursor if self.keyboard else None, wrong, self.box,
                     look, [] if look == "error" else self.marks(circuit, chosen))
        if self.tool == "wire" and not (self.waiting or self.keyboard or touched(self.circuit, self.cursor)):
            ship_render.write(cells, "×", *self.view().cell(self.cursor), tones["active"])     # dónde acabaría el cable
        return cells

    def marks(self, circuit: Circuit, chosen: set[int]) -> list[Point]:
        """Los terminales que se resaltan: los que quedarían conectados o, sin nada en la mano, el del ratón."""
        if self.tool == "wire":
            points = [] if self.waiting else [p for p in (self.start, self.cursor) if p is not None]
            return [p for p in points if touched(self.circuit, p)]
        if self.tool or self.job in ("move", "copy"):
            return [] if self.waiting else joined(circuit, chosen)
        return [self.near] if self.near and not self.job else []

    def tool_status(self, where: str) -> str:
        name = KINDS[self.tool].label
        name = name[0].upper() + name[1:]
        if self.tool != "wire":
            return tr("{} · Clic o Enter: ponerlo en {} · g: girar · Esc: soltarlo", name, where)
        name += " " + (tr("recto") if self.straight else tr("con codo"))
        if self.start is None:
            return tr("{} · Clic o Enter: empezarlo en {} · Esc: soltarlo", name, where)
        return tr("{} · Clic o Enter: acabarlo en {} · Esc: cancelar", name, where)

    def first_keys(self) -> list[Key]:
        return [("^r", tr("Resolver"), "screen.solve")]

    def tool_keys(self) -> list[Key]:
        if self.tool == "wire":
            return [("l", tr("Codo/recta"), "screen.straight")]
        return [*TURNS, *([MIRROR] if can_mirror(self.tool) else []), ANGLE]

    def chosen_keys(self, chosen: set[int]) -> list[Key]:
        move = [("m", tr("Mover"), "screen.grab('move')"), ("d", tr("Duplicar"), "screen.duplicate")]
        text, delete = ("o", tr("Texto") + " ⇄", "screen.flip_label"), ("⌫", tr("Borrar"), "screen.delete")
        if len(chosen) > 1:
            return [*TURNS, MIRROR, *move, text, delete, ("␣", tr("Al grupo"), "screen.mark")]
        element = self.circuit.elements[min(chosen)]
        data = ("Enter", tr("Propiedades"), "screen.enter")
        kind = KINDS[element.kind]
        state = {"open": tr("Cerrar"), "closed": tr("Abrir"), "1": tr("Al 2"), "2": tr("Al 1")}
        change = [("w", state[state_of(element)], "screen.next_state")] if kind.states else []
        if isinstance(element, Device):
            dots = [("x", tr("Cambiar punto"), "screen.swap")] if len(kind.terminals) == 4 and kind.value_name else []
            turns = [*TURNS, *([MIRROR] if can_mirror(element.kind) else []), ANGLE] if "angle" in fields_of(element) else []
            return [data, *turns, *move, *change, *dots, delete]
        stretch_it = ("e", tr("Alargar"), "screen.grab('stretch')")
        if element.kind == "wire":
            return [data, *move, stretch_it, delete]
        return [data, *TURNS, ANGLE, *move, stretch_it, *(change or [("x", tr("Invertir"), "screen.swap")]), text, delete]

    # --- Cambios ---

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

    def answered(self, what: str, text: str) -> None:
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

    def action_straight(self) -> None:
        self.straight = not self.straight
        self.note = (tr("Los cables van rectos, en cualquier dirección") if self.straight
                     else tr("Los cables van en horizontal y vertical, con codo")), "data"
        self.show()

    # --- Resolver ---

    def action_solve(self) -> None:
        """Ctrl+R: resuelve el circuito y abre los resultados. Si no se puede, dice abajo por qué."""
        if self.asking or not self.leave_properties():
            return
        self.cancel()
        self.tool = None
        try:
            if not self.circuit.elements:
                raise ValueError(self.NOTHING)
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
