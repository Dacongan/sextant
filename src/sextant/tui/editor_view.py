"""La pantalla de un editor de dibujo: se dibuja con el ratón o el teclado y se copia el código LaTeX.

Con el ratón: un clic en la paleta (editor_palette.py) deja un elemento en la mano, y otro en el
dibujo lo pone. Arrastrar un elemento lo mueve; arrastrar desde un terminal saca una línea o, si el
elemento está elegido, mueve ese extremo. Con el teclado, el cursor hace de ratón, y Enter, de clic.

Aquí está lo que vale para cualquier editor: elegir, mover, duplicar, deshacer, el zoom, los archivos,
la copia de recuperación y exportar. Cada editor es una clase que hereda de EditorScreen y pone sus
elementos: el de circuitos está en circuit_view.py. Lo que tiene que poner está al principio de la clase.

Un dibujo es una NamedTuple con una lista, `elements`. Un elemento con dos extremos los guarda en
`start` y `end`; uno de un solo punto, en `at`. Cada cambio da otro dibujo, así que deshacer es volver
al anterior. Lo que está a medias (un elemento sin acabar, uno que se mueve) no cuenta hasta que se confirma.
"""

import gc
import math
import subprocess
import sys
from collections.abc import Callable
from functools import partial
from pathlib import Path
from types import ModuleType

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import Screen
from textual.widget import Widget
from textual.widgets import Input, Static

from sextant import recovery
from sextant.drawing import GRID, Point, snap, write_drawing
from sextant.i18n import tr
from sextant.tui.dialogs import Dialog
from sextant.tui.editor_draw import SCALES, View
from sextant.tui.editor_palette import EditorPalette
from sextant.tui.editor_properties import EditorProperties, read_angle
from sextant.tui.faults import safely
from sextant.tui.key_bar import Key, KeyBar
from sextant.tui.naval_view import ShipCanvas
from sextant.tui.theme import cell_tones, colors, rich_color, text_colors

SCALE = 8                    # columnas por cm al abrir
REACH = 0.4                  # cm a los que el ratón encuentra un elemento o un terminal
MARGIN = 2                   # celdas que quedan siempre entre el cursor y el borde
NOT_SAVED = tr("No se pudo guardar: {}")
NO_PREVIEW = tr("No hay vista previa: {}")

# Teclas comunes. Cada editor las pone en su CANVAS junto a las suyas, en el orden en que quiere que salgan en
# Ctrl+P → Teclas.
FILE_KEYS = [
    Binding("slash", "screen.search", tr("Buscar un elemento"), key_display="/"),
    Binding("ctrl+o", "screen.ask('open')", tr("Abrir")),
    Binding("ctrl+l", "screen.copy", tr("Copiar código")),
    Binding("ctrl+e", "screen.export", tr("Guardar .tex")),
    Binding("p", "screen.preview", tr("Ver PDF")),
]
MOVE_KEYS = [
    Binding("m", "screen.grab('move')", tr("Mover")),
    Binding("e", "screen.grab('stretch')", tr("Alargar")),
]
TURN_KEYS = [
    Binding("g", "screen.rotate", tr("Girar 90°")),
    Binding("G", "screen.rotate(-1)", tr("Girar −90°"), key_display="G"),
    Binding("y", "screen.mirror", tr("Reflejar")),
    Binding("a", "screen.angle", tr("Ángulo")),
]
DELETE_KEYS = [
    Binding("backspace", "screen.delete", tr("Borrar"), key_display="⌫"),
    Binding("delete", "screen.delete", show=False),
]
GROUP_KEYS = [
    Binding("space", "screen.mark", tr("Al grupo")),
    Binding("ctrl+a", "screen.mark_all", tr("Todo")),
]
VIEW_KEYS = [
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

# Las mismas, para el pie.
TURNS = [("g", tr("Girar 90°"), "screen.rotate"), ("G", tr("Girar −90°"), "screen.rotate(-1)")]
MIRROR, ANGLE = ("y", tr("Reflejar"), "screen.mirror"), ("a", tr("Ángulo"), "screen.angle")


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


def has_ends(element) -> bool:
    """True si va de un punto a otro; False si es un símbolo de un solo punto."""
    return hasattr(element, "start")


class EditorCanvas(ShipCanvas, can_focus=True):
    """El dibujo y el ratón. Las teclas las pone cada editor, en BINDINGS."""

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
        else:                                 # un dibujo abierto antes de saber cuánto sitio hay
            self.screen.action_fit()


class EditorScreen(Screen):
    """El dibujo, con la paleta a su derecha y, debajo, los avisos y qué hace Enter."""

    DEFAULT_CSS = """
    EditorScreen { background: $background; }
    EditorScreen .editor-top { height: 1fr; }
    EditorScreen .editor-body { width: 1fr; border: round $secondary; }
    EditorScreen .editor-side { width: 32; }
    EditorScreen .editor-side.hidden { display: none; }
    EditorScreen .editor-message { height: 2; padding: 0 1; }
    EditorScreen.-narrow .editor-message { height: 3; }
    EditorScreen Input.editor-file { display: none; border: round $accent; }
    EditorScreen Input.editor-file.visible { display: block; }
    EditorScreen .editor-status { height: 1; padding: 0 1; color: $accent; }
    """
    BINDINGS = [Binding("escape", "escape", tr("Volver")), Binding("ctrl+s", "save", tr("Guardar"))]
    ALLOW_SELECT = False     # arrastrar no selecciona texto: repintaría la pantalla en cada movimiento

    # --- Lo que pone cada editor ---

    TOOL: str                     # su nombre en TOOLS, de app.py: "circuits"
    PREFIX: str                   # por lo que empiezan los id de la pantalla: "circuit", y de ahí "circuit-message"
    NAME: str                     # el título
    FILE: str                     # el nombre que se propone al guardar: "circuito.sxc"
    UNNAMED: str                  # cómo se llama a uno sin archivo: "circuito sin guardar"
    NOTHING: str                  # por qué no se exporta uno sin elementos: "el circuito está vacío"
    EXPORT: str                   # la pregunta de Ctrl+E: "Guardar el circuito en LaTeX"
    HINT: str                     # qué se hace con la pantalla vacía
    EMPTY: tuple                  # un dibujo sin elementos
    LINES: tuple[str, ...]        # los elementos que se ponen de un extremo a otro; el primero sale al tirar de un terminal
    CANVAS: type[EditorCanvas]
    PALETTE: type[EditorPalette]
    PROPERTIES: type[EditorProperties]
    geometry: ModuleType          # con ends, find, hook, step, terminal_at, in_box, centre y delete, como circuit_edit.py;
                                  # y, si pone TURN_KEYS, con rotate_group y mirror_group
    STILL_OPEN = tr("El dibujo sigue abierto")       # lo que se dice si falla Sextant
    ASKS = {"save": tr("guardar en ese archivo"), "open": tr("abrir ese archivo"),
            "tex": tr("guardar el código en ese archivo"),
            "angle": tr("girar a ese ángulo")}       # lo que hace Enter en la casilla de abajo
    HAS_DATA = False              # True si el dibujo tiene sus propios datos: salen cuando no hay nada elegido

    def file_for(self, path: str | Path) -> Path:
        """El archivo en el que se guarda, con su extensión."""
        raise NotImplementedError

    def file_text(self) -> str:
        """Lo que se escribe en el archivo."""
        raise NotImplementedError

    def parse(self, text: str):
        """El dibujo del texto de un archivo. Lanza un ValueError que dice por qué no vale."""
        raise NotImplementedError

    def read(self, path: Path):
        """El dibujo de un archivo. Lanza OSError si no se puede leer y ValueError si no vale."""
        raise NotImplementedError

    def new_lock(self):
        """El bloqueo de una copia de recuperación nueva (recovery.py)."""
        raise NotImplementedError

    def check(self, drawing) -> None:
        """Lanza un ValueError si el dibujo tiene un error, para decirlo abajo."""
        raise NotImplementedError

    def picture(self, drawing, chosen: set[int], tones: dict, wrong: tuple[Point, Point] | None, look: str):
        """Las celdas del dibujo, con lo elegido del color `look` y el trazo `wrong`, que no vale, en rojo."""
        raise NotImplementedError

    def framed(self, columns: int, rows: int) -> tuple[float, float, int]:
        """El centro y la mayor escala con la que cabe entero."""
        raise NotImplementedError

    def describe(self, element) -> str:
        """Cómo se nombra un elemento en los avisos: 'R_1'"""
        raise NotImplementedError

    def by_centre(self, kind: str) -> bool:
        """True si un elemento se lleva por su centro al ponerlo, y no por uno de sus puntos."""
        raise NotImplementedError

    def attempt(self) -> tuple[tuple, set[int]]:
        """El dibujo y lo elegido como quedarían al confirmar lo que está a medias; ValueError si no se puede."""
        raise NotImplementedError

    def review(self, drawing, chosen: set[int]) -> None:
        """Lanza un ValueError si lo que está a medias no cabe ahí, o si cambia algo que no toca."""
        raise NotImplementedError

    def change(self, new, angle: float | None) -> None:
        """Cambia los datos del elemento elegido y, si se da, su ángulo: todo, un paso de deshacer."""
        raise NotImplementedError

    def latex(self, document: bool) -> str:
        """El código LaTeX: un documento completo o un fragmento."""
        raise NotImplementedError

    def open_pdf(self, code: str) -> Path:
        """Compila un documento y lo abre en el visor del sistema."""
        raise NotImplementedError

    def copy_text(self, text: str) -> bool:
        """Copia un texto, con to_clipboard()."""
        raise NotImplementedError

    def tool_status(self, where: str) -> str:
        """Qué hay en la mano y qué hace Enter; `where` es el sitio del cursor."""
        raise NotImplementedError

    def tool_keys(self) -> list[Key]:
        """Las teclas del pie para lo que hay en la mano."""
        raise NotImplementedError

    def chosen_keys(self, chosen: set[int]) -> list[Key]:
        """Las teclas del pie para lo elegido."""
        raise NotImplementedError

    def first_keys(self) -> list[Key]:
        """Las primeras teclas del pie cuando no hay nada elegido."""
        return []

    def no_turn(self, kind: str) -> str:
        """Por qué no se gira un elemento que está en la mano, o ""."""
        return ""

    def usual_angle(self) -> float:
        """El ángulo de lo que hay en la mano antes de girarlo."""
        return 0

    def no_mirror(self, kind: str) -> str:
        """Por qué no se refleja un elemento, en la mano o elegido, o ""."""
        return ""

    def check_turned(self, chosen: set[int], drawing, turned: set[int]) -> None:
        """Lanza un ValueError si, al girar o reflejar `chosen`, el dibujo que queda no vale."""

    def pivot(self) -> Point:
        """El punto sobre el que gira el elemento elegido al escribir su ángulo."""
        raise NotImplementedError

    # --- La pantalla ---

    def __init__(self) -> None:
        super().__init__()
        self.drawing = self.EMPTY
        self.past: list = []
        self.future: list = []
        self.picked: int | None = None        # elemento elegido, el que hay bajo el cursor
        self.marked: set[int] = set()         # los del grupo; si no hay grupo, vale el elegido
        self.cursor: Point = (0, 0)
        self.tool: str | None = None          # elemento que se está poniendo
        self.start: Point | None = None       # y su primer extremo
        self.mirrored = False                 # si va reflejado lo que se pone; se conserva igual que el ángulo
        self.angle = 0                        # del elemento que se está poniendo; el siguiente lo conserva
        self.turning: tuple | None = None     # último giro o reflejo: (dibujo, elementos, centro)
        self.job: str | None = None           # "move", "copy" o "stretch", con lo elegido
        self.which = "end"                    # qué extremo se alarga
        self.grabbed: Point = (0, 0)          # dónde estaba el cursor al empezar a mover
        self.pressed: str | None = None       # lo que hará el ratón si se arrastra
        self.waiting = False                  # True si lo que hay en la mano aún no se enseña
        self.placed: Point | None = None      # dónde se acaba de poner uno: ahí no se enseña el siguiente
        self.pulled = False                   # True si la línea ha salido de un terminal, sin herramienta
        self.near: Point | None = None        # el terminal que hay bajo el ratón
        self.mouse: Point | None = None       # dónde está el ratón; None si no está en el dibujo
        self.keyboard = False                 # True si se usan las flechas: entonces se ve el cursor
        self.box: tuple[Point, Point] | None = None      # recuadro que se está dibujando con el ratón
        self.note: tuple[str, str] | None = None    # último aviso: (texto, color)
        self.centre: Point = (0, 0)
        self.scale = SCALE
        self.fitted = True                    # False si falta encajarlo en la pantalla
        self.start_path: str | Path | None = None    # archivo que se abre al arrancar
        self.path: Path | None = None
        self.saved = self.EMPTY               # el dibujo que hay en el archivo
        self.disk = ""                        # y su texto, para saber si lo cambia otro programa
        self.asking = ""                      # qué se está escribiendo abajo: una clave de ASKS
        self.document = False                 # al guardar el .tex: documento completo o fragmento
        self.compiling = False                # True mientras se hace la vista previa
        self.after_save: Callable[[], None] | None = None    # al guardar: salir o abrir otro
        self.title_shown = ""
        self.lock = None                      # bloqueo de la copia de recuperación; None si no hay
        self.copy_error = ""                  # por qué no se puede escribir la copia

    def compose(self) -> ComposeResult:
        with Horizontal(id=f"{self.PREFIX}-top", classes="editor-top"):
            with Vertical(id=f"{self.PREFIX}-body", classes="editor-body"):
                yield self.CANVAS()
            with Vertical(id=f"{self.PREFIX}-side", classes="editor-side"):
                yield self.PALETTE()
                yield self.PROPERTIES()
        yield Static(id=f"{self.PREFIX}-message", classes="editor-message")
        yield Input(id=f"{self.PREFIX}-file", classes="editor-file")
        yield Static(id=f"{self.PREFIX}-status", classes="editor-status")
        yield KeyBar(("screen.mark_all",), id=f"{self.PREFIX}-keys")

    def part(self, name: str, kind: type[Widget] = Widget) -> Widget:
        """Una parte de la pantalla: "message", "status", "keys"..."""
        return self.query_one(f"#{self.PREFIX}-{name}", kind)

    def on_mount(self) -> None:
        self.part("file", Input).cursor_blink = False
        if self.start_path is not None:
            if self.file_for(self.start_path).exists() or Path(self.start_path).expanduser().exists():
                self.open(self.start_path)
            else:
                self.path = self.file_for(self.start_path)    # se crea al guardar
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show())
        self.query_one(EditorCanvas).focus()
        # Python repasa de vez en cuando toda la memoria, y el dibujo da un tirón de 40 ms. Lo que ya
        # está cargado no hace falta repasarlo.
        if not gc.get_freeze_count():
            gc.freeze()

    # --- Lo que se ve ---

    def view(self) -> View:
        size = self.query_one(EditorCanvas).size
        return View(*self.centre, self.scale, max(size.width, 10), max(size.height, 5))

    def chosen(self) -> set[int]:
        """Los elementos sobre los que actúan las teclas: el grupo o, si no hay, el elegido."""
        return self.marked or ({self.picked} - {None})

    def show(self) -> None:
        """Dibuja lo que hay, con lo que está a medias, y pone los dos renglones de abajo."""
        if not self.is_mounted:
            return
        wrong, message, look = None, self.note, "active"
        drawing, chosen = self.drawing, self.chosen()
        in_hand = (self.tool or self.job) and not self.waiting
        try:
            if in_hand:
                drawing, chosen = self.attempt()
                self.review(drawing, chosen)
                look = "active" if self.tool in self.LINES or self.job == "stretch" else "dim"
        except ValueError as error:
            message, look = message or (str(error), "error"), "error"
            if drawing is self.drawing and (self.start or self.job == "stretch"):
                wrong = (self.start or self.fixed_end(), self.cursor)    # no hay trazo: se enseña cuál sería
        if message is None:
            try:
                self.check(drawing)
            except ValueError as error:
                message = str(error), "error"
        if message is None and not drawing.elements:
            message = (self.HINT, "data")
        text, role = message or ("", "data")
        tones, palette = cell_tones(self.app)
        cells = self.picture(drawing, chosen, tones, wrong, look)
        self.query_one(EditorCanvas).show(cells, palette, rich_color(colors(self.app)["background"]))
        self.query_one(EditorPalette).show(None if self.pulled else self.tool)
        picked = set() if self.tool or self.box else self.chosen()
        if not picked and self.HAS_DATA and not (self.tool or self.box):
            self.query_one(EditorProperties).show(self.drawing, 1)
        else:
            self.query_one(EditorProperties).show(
                self.drawing.elements[min(picked)] if len(picked) == 1 else None, len(picked))
        self.part("keys", KeyBar).show(self.keys())
        # layout=False: su altura es fija, y volver a colocarlo todo repintaría la pantalla entera.
        self.part("message", Static).update(Text(text, text_colors(self.app)[role]), layout=False)
        self.part("status", Static).update(Text(self.status()), layout=False)
        title = self.NAME + (f" · {self.path.name}" if self.path else "") + (" ●" if self.changed else "")
        if self.copy_error:
            title += " · " + tr("⚠ sin copia de recuperación: {}", self.copy_error)
        body = self.part("body")
        if title != self.title_shown:         # ponerlo, aunque sea el mismo, repinta también el dibujo
            body.border_title, self.title_shown = Text(title), title

    def keys(self) -> list[Key]:
        """Las teclas que sirven ahora, para el pie. Todas están en Ctrl+P → Teclas."""
        escape = "screen.escape"
        view = [("f", tr("Encajar"), "screen.fit"), ("+", "", "screen.zoom(1)"), ("-", "Zoom", "screen.zoom(-1)")]
        if self.query_one(EditorPalette).has_focus_within:
            return [("Enter", tr("Cogerlo"), "screen.take_found"), ("↑↓", tr("Elegir otro"), "screen.choose_found"),
                    ("Esc", tr("Dejar de buscar"), escape)]
        undo = [("^z", tr("Deshacer"), "screen.undo")] if self.past else []
        if self.asking:
            return [("Esc", tr("Cancelar"), escape)]
        if self.tool:
            return [*self.tool_keys(), ("Esc", tr("Soltar") if self.start is None else tr("Cancelar"), escape), *undo, *view]
        if self.job:
            other = [("e", tr("El otro extremo"), "screen.grab('stretch')")] if self.job == "stretch" else []
            return [("Enter", tr("Dejarlo aquí"), "screen.enter"), *other, ("Esc", tr("Cancelar"), escape), *view]
        chosen = self.chosen()
        if chosen:
            return [*self.chosen_keys(chosen), ("Esc", tr("Soltar"), escape), *undo]
        redo = [("^y", tr("Rehacer"), "screen.redo")] if self.future else []
        return [*self.first_keys(), ("^s", tr("Guardar"), "screen.save"), ("^o", tr("Abrir"), "screen.ask('open')"),
                ("p", tr("Ver PDF"), "screen.preview"), ("^l", tr("Copiar"), "screen.copy"),
                ("^e", ".tex", "screen.export"), *undo, *redo, ("^a", tr("Todo"), "screen.mark_all"),
                ("/", tr("Buscar"), "screen.search"), *view, ("b", tr("Paleta"), "screen.palette"),
                ("^p", tr("Menú"), "app.command_palette"), ("Esc", tr("Volver"), escape)]

    def fixed_end(self) -> Point:
        element = self.drawing.elements[self.picked]
        return element.start if self.which == "end" else element.end

    def status(self) -> str:
        """Qué herramienta está activa y qué hace Enter."""
        if self.query_one(EditorPalette).has_focus_within:
            return tr("Buscar un elemento · Enter: cogerlo · ↑ ↓: elegir otro · Esc: dejar de buscar")
        if self.asking:
            return tr("Escribir · Enter: {} · Esc: cancelar", self.ASKS[self.asking])
        x, y = self.cursor
        where = f"({x:g}, {y:g})"
        picked = "" if self.picked is None else self.describe(self.drawing.elements[self.picked])
        if self.tool:
            return self.tool_status(where)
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
        if self.HAS_DATA:
            return tr("Seleccionar · Enter: cambiar los datos del dibujo · Tab: elegir un elemento · {}", where)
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

    def commit(self, drawing, chosen: set[int]) -> None:
        """Guarda un cambio hecho, para poder deshacerlo."""
        if drawing != self.drawing:
            self.past.append(self.drawing)
            self.future.clear()
            self.drawing = drawing
            self.keep_copy()
        self.choose(chosen)

    def cancel(self) -> None:
        """Deja lo que esté a medias, sin soltar la herramienta."""
        self.start = self.job = self.pressed = self.box = None
        if self.pulled:
            self.tool, self.pulled = None, False

    def finish(self) -> bool:
        """Confirma lo que está a medias; si no se puede, lo dice y sigue a medias.

        Lo recién puesto no queda elegido: así, de sus terminales sale una línea.
        """
        try:
            if self.job == "copy" and self.cursor == self.grabbed:
                raise ValueError(tr("La copia está encima del original: llévala a otro sitio"))
            drawing, chosen = self.attempt()
            self.review(drawing, chosen)
        except ValueError as error:
            self.note, self.waiting = (str(error), "error"), False
            return False
        self.commit(drawing, set() if self.tool else chosen)
        if self.tool and self.tool not in self.LINES:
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

    def restore(self, source: list, other: list, nothing: str) -> None:
        self.cancel()
        self.note = None if source else (nothing, "data")
        if source:
            other.append(self.drawing)
            self.drawing = source.pop()
            self.choose(set())
            self.keep_copy()
        self.show()

    # --- Archivos ---

    @property
    def changed(self) -> bool:
        """True si hay cambios sin guardar."""
        return self.drawing != self.saved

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
                 str(self.path) if self.path else self.FILE,
                 tr("Escribe el archivo y pulsa Enter · Esc cancela"))

    def ask(self, what: str, title: str, value: str, note: str) -> None:
        """Abre la casilla de abajo para escribir un dato."""
        self.asking = what
        box = self.part("file", Input)
        box.value, box.border_title = value, title
        box.add_class("visible")
        box.focus()
        self.note = note, "data"
        self.show()

    def close_box(self) -> None:
        self.asking = ""
        self.part("file", Input).remove_class("visible")
        self.query_one(EditorCanvas).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        name = event.value.strip()
        if not name:
            return
        if self.asking in ("save", "tex"):
            path, write = self.file_for(name), self.save
            if self.asking == "tex":
                path, write = Path(name).expanduser(), self.write_tex
                path = path if path.suffix.lower() == ".tex" else path.with_name(path.name + ".tex")
            if path.exists():
                self.ask_overwrite(path, tr("Ese archivo ya existe"), write)
            else:
                write(path)
        elif self.asking == "open":
            self.confirm_changes(partial(self.open, name), tr("Abrir sin guardar"))
        else:
            self.turn_hand(name)

    def ask_overwrite(self, path: Path, why: str, write: Callable[[Path], None]) -> None:
        def answer(choice: str | None) -> None:
            if choice == "overwrite":
                write(path)
            elif choice == "other" and not self.asking:
                self.ask_file("save")

        self.app.push_screen(Dialog(why, str(path), {
            "other": tr("Elegir otro nombre"), "overwrite": tr("Sobrescribir")}), answer)

    def save(self, path: Path) -> None:
        """Guarda el dibujo y, si se estaba saliendo o abriendo otro, sigue con ello."""
        try:
            path = self.file_for(path)
            write_drawing(path, self.file_text())
        except OSError as error:
            self.note = NOT_SAVED.format(error), "error"
            self.show()
            return
        self.path, self.saved, self.disk = path, self.drawing, recovery.file_text(path)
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
            path = self.file_for(path)
        try:
            drawing = self.read(path)
        except (OSError, ValueError) as error:
            reason = error.strerror or str(error) if isinstance(error, OSError) else str(error)
            self.note = tr("No se ha abierto {}: {}", path, reason), "error"
            self.show()
            return
        self.drop_copy()
        self.load(drawing, path)
        self.saved, self.disk = drawing, recovery.file_text(path)
        self.close_box()
        self.note = tr("Abierto: {} elementos", len(drawing.elements)), "data"
        self.show()

    def load(self, drawing, path: Path | None) -> None:
        """Pone otro dibujo en la pantalla, sin nada que deshacer."""
        self.cancel()
        self.drawing, self.path = drawing, path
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
        self.query_one(EditorProperties).apply()
        if not self.changed:
            then()
            return

        def answer(choice: str | None) -> None:
            if choice == "discard":
                then()
            elif choice == "save":
                self.app.open_tool(self.TOOL)     # si falla, el aviso sale aquí
                self.after_save = then
                self.save_or_ask()

        name = str(self.path) if self.path else self.UNNAMED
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
                self.lock = self.new_lock()
            recovery.write_copy(self.lock, self.path, self.file_text(), self.disk or "")
        except OSError as error:
            self.copy_error = error.strerror or str(error)

    def drop_copy(self) -> None:
        """Borra la copia: el dibujo está guardado o se ha descartado."""
        if self.lock is not None:
            recovery.delete_copy(self.lock)
            self.lock = None
        self.copy_error = ""

    def recover(self, lock, copy) -> None:
        """Vuelve al dibujo como estaba, con sus cambios sin guardar. Su archivo no se toca."""
        try:
            drawing = self.parse(copy.text)
        except ValueError as error:
            recovery.release(lock)            # se queda donde está, por si la abre un Sextant más nuevo
            self.note = tr("La copia {}", error), "error"
            self.show()
            return
        self.drop_copy()
        self.load(drawing, copy.path)
        self.lock, self.disk = lock, copy.saved
        try:
            self.saved = self.parse(copy.saved)
        except ValueError:                    # el archivo no existía
            self.saved = self.EMPTY
        self.note = tr("Recuperado: Ctrl+S lo guarda"), "data"
        self.show()

    # --- Teclas ---

    def action_escape(self) -> None:
        self.note = None
        if self.asking:
            self.after_save = None
            self.close_box()
        elif self.query_one(EditorPalette).has_focus_within:
            self.query_one(EditorPalette).clear()
            self.query_one(EditorCanvas).focus()
        elif self.query_one(EditorProperties).has_focus_within:
            self.query_one(EditorProperties).fill()      # como estaba
            self.query_one(EditorCanvas).focus()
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
        self.part("side").toggle_class("hidden")

    def action_search(self) -> None:
        """/: escribir el nombre de un elemento para encontrarlo en la paleta."""
        self.cancel()
        self.note = self.tool = None
        self.part("side").remove_class("hidden")
        self.query_one("#palette-search", Input).focus()
        self.call_after_refresh(self.show)

    def action_take_found(self) -> None:
        palette = self.query_one(EditorPalette)
        if palette.found:
            self.pick_from_palette(palette.found[palette.place].kind)

    def action_choose_found(self) -> None:
        self.query_one(EditorPalette).action_choose(1)

    def action_go(self, dx: int, dy: int) -> None:
        self.note = self.near = self.mouse = self.placed = None
        self.keyboard, self.waiting = True, False
        if self.keeps_step() or self.centred():
            self.cursor = self.cursor[0] + dx * GRID, self.cursor[1] + dy * GRID
        else:
            self.cursor = self.geometry.step(self.drawing, self.cursor, dx, dy, self.held())
        if not self.tool and not self.job:
            self.picked = self.geometry.find(self.drawing, self.cursor, GRID / 5, self.picked)
        self.follow()
        self.show()

    def held(self) -> set[int]:
        """Lo que se está moviendo: el cursor no se engancha a sus propios extremos."""
        return self.chosen() if self.job in ("move", "stretch") else set()

    def centred(self) -> bool:
        """True si lo que hay en la mano se lleva por el centro: así sus terminales van por la cuadrícula."""
        return self.tool is not None and self.tool not in self.LINES and self.by_centre(self.tool)

    def keeps_step(self) -> bool:
        """True si se mueve algo cogido por la mitad: va de paso en paso, para no sacarlo de la cuadrícula."""
        return self.job in ("move", "copy") and self.grabbed not in [
            p for k in self.chosen() for p in self.geometry.ends(self.drawing.elements[k])]

    def aim(self, point: Point) -> Point:
        """El punto al que lleva el ratón."""
        if self.keeps_step():
            away = snap((point[0] - self.grabbed[0], point[1] - self.grabbed[1]))
            return self.grabbed[0] + away[0], self.grabbed[1] + away[1]
        if self.centred():
            return snap(point)
        if self.tool:
            return self.geometry.terminal_at(self.drawing, point, REACH) or self.geometry.hook(self.drawing, point)
        return self.geometry.hook(self.drawing, point, self.held())

    def action_next(self, step: int) -> None:
        """Tab: el elemento siguiente, con el cursor en su extremo final."""
        self.cancel()
        self.note = self.tool = None
        count = len(self.drawing.elements)
        if count:
            self.picked = (self.picked + step) % count if self.picked is not None else 0 if step > 0 else count - 1
            element = self.drawing.elements[self.picked]
            self.cursor = element.end if has_ends(element) else element.at
            self.follow()
        self.show()

    def action_enter(self) -> None:
        self.note = None
        if self.tool in self.LINES and self.start is None:
            self.start = self.cursor
        elif self.tool or self.job:
            self.finish()
        else:
            self.edit()
            return
        self.show()

    def edit(self, field: str = "") -> None:
        """Lleva el cursor a las propiedades del elemento elegido o, si no hay, a las del dibujo."""
        chosen = self.chosen()
        if self.tool or self.job or self.picked is None and (chosen or not self.HAS_DATA):
            return
        if len(chosen) > 1:                   # de un grupo, el que hay bajo el cursor
            self.choose({self.picked})
        self.part("side").remove_class("hidden")
        self.show()
        self.query_one(EditorProperties).edit(field)

    def leave_properties(self, stay: bool = False) -> bool:
        """Aplica lo escrito en las propiedades y vuelve al dibujo. Si no vale, lo dice y da False.

        Con `stay`, el cursor se queda en la casilla para corregirlo; si no, queda lo que había.
        """
        panel = self.query_one(EditorProperties)
        error = panel.apply()
        self.note = (error, "error") if error else None
        if error and not stay:
            panel.fill()
        if not error or not stay:
            self.query_one(EditorCanvas).focus()
        self.show()
        return not error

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
            self.cursor = getattr(self.drawing.elements[self.picked], self.which)
            self.follow()
        self.show()

    def is_symbol(self, why: str) -> bool:
        """True, y lo dice, si lo elegido es un símbolo de un punto y no se le puede hacer eso."""
        if not has_ends(self.drawing.elements[self.picked]):
            self.note = why, "data"
            self.show()
            return True
        return False

    def take(self, job: str, point: Point) -> None:
        self.tool, self.job, self.grabbed = None, job, self.cursor
        if job == "stretch":
            element = self.drawing.elements[self.picked]
            self.which = "start" if math.dist(point, element.start) < math.dist(point, element.end) else "end"

    def action_duplicate(self) -> None:
        """d: una copia encima del original, que sigue al ratón o al cursor hasta el clic o Enter."""
        if self.ready():
            chosen, middle = self.chosen(), self.geometry.centre(self.drawing, self.chosen())
            if self.mouse and self.geometry.find(self.drawing, self.mouse, REACH) in chosen:
                middle = snap(self.mouse)     # cogida por donde está el ratón
            self.cursor = middle
            self.take("copy", middle)
            self.show()

    # --- Girar y reflejar ---

    def action_rotate(self, way: int = 1) -> None:
        """g y G: 90° sobre su centro (way −1, al revés), tanto lo que hay en la mano como lo elegido."""
        if self.tool and self.no_turn(self.tool):
            self.note = self.no_turn(self.tool), "data"
        elif self.tool:
            self.note, self.angle = None, (self.angle + 90 * way) % 360
        elif self.ready():
            self.turn(partial(self.geometry.rotate_group, way=way), tr("No se ha girado. {}"))
        self.show()

    def turn(self, change: Callable, failed: str) -> None:
        """Gira o refleja lo elegido sobre su centro, si lo que queda vale."""
        chosen = self.chosen()
        pivot = self.geometry.centre(self.drawing, chosen)
        if self.turning and self.turning[0] is self.drawing and self.turning[1] == chosen:
            pivot = self.turning[2]           # varios seguidos: el mismo centro, y al volver queda igual
        try:
            drawing, turned = change(self.drawing, chosen, pivot)
            self.check_turned(chosen, drawing, turned)
        except ValueError as error:
            self.note = failed.format(error), "error"
        else:
            self.commit(drawing, turned)
            self.turning = self.drawing, self.chosen(), pivot

    def action_mirror(self) -> None:
        """y: refleja de izquierda a derecha lo que hay en la mano o lo elegido, también un grupo entero."""
        if self.tool and self.no_mirror(self.tool):
            self.note = self.no_mirror(self.tool), "data"
        elif self.tool:
            self.note, self.mirrored, self.angle = None, not self.mirrored, -self.angle % 360
        elif self.ready():
            chosen = self.chosen()
            why = self.no_mirror(self.drawing.elements[min(chosen)].kind) if len(chosen) == 1 else ""
            if why:
                self.note = why, "data"
            else:
                self.turn(self.geometry.mirror_group, tr("No se ha reflejado. {}"))
        self.show()

    def action_angle(self) -> None:
        """a: un ángulo cualquiera, para lo que hay en la mano o para el elemento elegido."""
        if self.tool and self.no_turn(self.tool):
            self.action_rotate()              # dice por qué no se gira
        elif self.tool:
            self.ask("angle", tr("Ángulo, en grados"), f"{self.angle + self.usual_angle():g}",
                     tr("0 es hacia la derecha, y crece en sentido antihorario · Enter: girar · Esc: cancelar"))
        elif self.ready(single=True):
            if "angle" in self.query_one(EditorProperties).boxes(self.drawing.elements[self.picked]):
                self.edit("angle")
            else:
                self.note = tr("Eso no se gira"), "data"
                self.show()

    def turn_hand(self, text: str) -> None:
        """Gira lo que hay en la mano al ángulo escrito."""
        try:
            self.angle, self.note = (read_angle(text) - self.usual_angle()) % 360, None
        except ValueError as error:
            self.note = str(error), "error"
        else:
            self.close_box()
        self.show()

    # --- Grupos, borrar y deshacer ---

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
        self.choose(set(range(len(self.drawing.elements))))
        self.show()

    def action_delete(self) -> None:
        if self.ready():
            self.commit(self.geometry.delete(self.drawing, *self.chosen()), set())
            self.show()

    def action_undo(self) -> None:
        self.restore(self.past, self.future, tr("No hay nada que deshacer"))

    def action_redo(self) -> None:
        self.restore(self.future, self.past, tr("No hay nada que rehacer"))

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
        """f: el dibujo entero en pantalla, con la mayor escala que quepa."""
        self.fitted = True
        points = [p for e in self.drawing.elements for p in self.geometry.ends(e)] or [self.cursor]
        view = self.view()
        x, y, self.scale = self.framed(view.columns, view.rows) if self.drawing.elements else (*self.cursor, SCALES[-1])
        self.centre = (x, y)
        if not self.job and self.start is None and self.cursor not in points:
            self.cursor = min(points, key=lambda p: math.dist(p, self.cursor))
        self.show()

    # --- Exportar ---

    def code(self, document: bool, failed: str) -> str | None:
        """El código LaTeX. Si el dibujo tiene un error, lo dice con `failed` y devuelve None."""
        self.cancel()
        try:
            if not self.drawing.elements:
                raise ValueError(self.NOTHING)
            return safely(self.latex, document, still=self.STILL_OPEN)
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
                         str((self.path or Path(self.FILE)).with_suffix(".tex")),
                         tr("Escribe el archivo y pulsa Enter · Esc cancela"))

        if self.code(False, NOT_SAVED) is not None:
            self.app.push_screen(Dialog(self.EXPORT, tr(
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
        """p: compila el dibujo en un hilo y abre el PDF en el visor del sistema."""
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
            pdf = safely(self.open_pdf, code, still=self.STILL_OPEN)
            note = tr("✓ Vista previa abierta: {}", pdf), "data"
        except (OSError, ValueError) as error:
            note = NO_PREVIEW.format(error), "error"
        self.app.call_from_thread(self.previewed, note)

    def previewed(self, note: tuple[str, str]) -> None:
        self.compiling, self.note = False, note
        self.show()

    def action_copy(self) -> None:
        """Ctrl+L: el código LaTeX, al portapapeles."""
        code = self.code(False, tr("No se ha copiado: {}"))
        if code is not None:
            self.note = (tr("✓ Código copiado al portapapeles: {} líneas", code.count("\n"))
                         if self.copy_text(code) else
                         tr("✓ Código enviado al portapapeles de la terminal: {} líneas", code.count("\n"))), "data"
        self.show()

    # --- Ratón ---

    def press(self, column: int, row: int) -> None:
        """Botón apretado: pone lo que hay en la mano, elige lo que haya debajo o empieza un recuadro."""
        if self.asking:                       # lo que se estaba escribiendo era para lo elegido antes
            self.after_save = None
            self.close_box()
        error = self.query_one(EditorProperties).apply()
        self.keyboard, self.near = False, None
        self.note = (error, "error") if error else None
        point = self.mouse = self.view().point(column, row)
        self.cursor = self.aim(point)
        if self.tool in self.LINES:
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
        terminal = self.geometry.terminal_at(self.drawing, point, REACH)
        self.from_point = point
        self.picked = self.geometry.find(self.drawing, point, REACH, self.picked)
        if self.picked is None:
            self.marked, self.pressed = set(), "box"
            return
        if self.picked in self.marked:
            self.pressed = "move"
            return
        self.marked = set()
        if terminal is None:
            self.pressed = "move"
        elif self.picked in before and terminal in self.geometry.ends(self.drawing.elements[self.picked]):
            self.pressed = "stretch" if has_ends(self.drawing.elements[self.picked]) else "move"
        else:                                 # no estaba elegido: de su terminal sale una línea
            self.pressed, self.cursor = "pull", terminal

    def drag(self, column: int, row: int, held: bool) -> None:
        """El ratón se mueve: lleva lo que haya en la mano o resalta el terminal que tenga debajo."""
        point = self.mouse = self.view().point(column, row)
        if not (self.tool or self.job or held and self.pressed):
            near = self.geometry.terminal_at(self.drawing, point, REACH)
            if near != self.near or self.keyboard:
                self.near, self.keyboard = near, False
                self.show()
            return
        if self.pressed == "box":
            self.box, self.cursor = (self.from_point, point), snap(point)
            self.choose(self.geometry.in_box(self.drawing, *self.box))
            self.show()
            return
        if held and self.pressed == "pull" and not self.tool:
            if (self.geometry.terminal_at(self.drawing, point, REACH) or self.geometry.hook(self.drawing, point)) == self.cursor:
                return                        # todavía es un clic
            self.choose(set())
            self.tool, self.pulled, self.start, self.waiting = self.LINES[0], True, self.cursor, False
        if held and self.pressed in ("move", "stretch") and not self.job:
            if self.geometry.hook(self.drawing, point) == self.cursor:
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
        if self.query_one(EditorProperties).has_focus_within \
                and isinstance(self.get_widget_at(event.screen_x, event.screen_y)[0], KeyBar):
            self.leave_properties()

    # --- Paleta ---

    def pick_from_palette(self, kind: str) -> None:
        """Clic en la paleta: el elemento queda en la mano y aparece al llegar al dibujo."""
        if self.asking:
            self.after_save = None
            self.close_box()
        self.query_one(EditorProperties).apply()
        self.mouse = None
        self.action_tool(kind)
        self.waiting, self.keyboard = True, False
        self.query_one(EditorCanvas).focus()
        self.show()
        self.call_after_refresh(self.show)     # el foco llega después: si no, abajo seguiría «Buscar un elemento»

    def carry(self, x: int, y: int) -> None:
        """Arrastrar desde la paleta: cuando llega al dibujo, sigue al ratón. x e y, en la pantalla."""
        area = self.query_one(EditorCanvas).region
        if area.contains(x, y):
            self.drag(x - area.x, y - area.y, held=False)
        else:
            self.mouse_left()

    def drop_from_palette(self, x: int, y: int) -> None:
        """Soltar lo que viene de la paleta: pone uno. Si no se arrastró, era un clic y sigue en la mano."""
        area = self.query_one(EditorCanvas).region
        if not self.tool or not area.contains(x, y):
            return
        self.press(x - area.x, y - area.y)
        self.pressed = None
        if self.tool not in self.LINES and self.note is None:
            self.tool, self.waiting = None, False
        self.show()
