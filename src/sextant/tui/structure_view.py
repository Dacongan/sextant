"""Editor de estructuras (Ctrl+P → Estructuras): vigas, pórticos y arcos, con el ratón o el teclado, en LaTeX.

La pantalla, el ratón y los archivos son los de cualquier editor y están en editor_view.py. Aquí está lo
de las estructuras: el cursor se engancha a las barras, y las cargas, los apoyos y las cotas se ponen solos.

El dibujo es siempre una Structure de structures.py. Cada cambio lo hace una función pura de
structure_edit.py y da otra estructura. Se guarda en archivos .sxe (structure_file.py).
"""

import math
from collections.abc import Callable
from pathlib import Path

from textual.binding import Binding

from sextant import recovery, structure_edit
from sextant.drawing import Point
from sextant.i18n import tr
from sextant.preview import compile_pdf, open_file
from sextant.structure_edit import (
    JOINTS, add, add_dimensions, check_place, duplicate, flip, is_member, joined, move_group, next_direction, put, replace,
    stretch, swap, turn_to, turns, usual_angle,
)
from sextant.structure_file import parse_structure, read_structure, structure_path, structure_text
from sextant.structure_latex import STYLE_FILE, other_style, structure_latex, write_latex
from sextant.structures import ARCHES, KINDS, Mark, Span, Structure, check, describe, members, same, touches, warnings
from sextant.tui.dialogs import Dialog
from sextant.tui.editor_view import (
    ANGLE, DELETE_KEYS, FILE_KEYS, GROUP_KEYS, MIRROR, MOVE_KEYS, NOT_SAVED, REACH, TURN_KEYS, TURNS, VIEW_KEYS, EditorCanvas,
    EditorScreen, to_clipboard,
)
from sextant.tui.faults import safely
from sextant.tui.key_bar import Key
from sextant.tui.structure_draw import draw, fit
from sextant.tui.structure_palette import StructurePalette
from sextant.tui.structure_properties import StructureProperties

LOADED = tuple(name for name, kind in KINDS.items() if kind.role in ("load", "support")) + ("hinge",)    # van en una barra
DIRECTION = ("w", tr("Dirección"), "screen.next_direction")
OTHER_SIDE = ("o", tr("Otro lado"), "screen.flip")


def copy_preview(copy) -> str:
    """Lo que hay en una copia de recuperación: '5 elementos'"""
    try:
        return tr("{} elementos", len(parse_structure(copy.text).elements))
    except ValueError as error:
        return tr("La copia {}", error)


class StructureCanvas(EditorCanvas):
    """El dibujo, con sus teclas."""

    BINDINGS = [
        Binding("v", "screen.tool('bar')", tr("Barra")),
        Binding("t", "screen.tool('tie')", tr("Tirante")),
        Binding("c", "screen.tool('circular arch')", tr("Arco circular"), key_display="c"),
        Binding("C", "screen.tool('parabolic arch')", tr("Arco parabólico"), key_display="C"),
        Binding("n", "screen.tool('node')", tr("Letra de un nudo")),
        Binding("r", "screen.tool('hinge')", tr("Rótula")),
        Binding("1", "screen.tool('pinned support')", tr("Apoyo fijo")),
        Binding("2", "screen.tool('roller support')", tr("Apoyo móvil")),
        Binding("3", "screen.tool('fixed support')", tr("Empotramiento")),
        Binding("q", "screen.tool('distributed load')", tr("Carga repartida")),
        Binding("P", "screen.tool('force')", tr("Fuerza"), key_display="P"),
        Binding("W", "screen.tool('weight')", tr("Peso"), key_display="W"),
        Binding("M", "screen.tool('moment')", tr("Momento"), key_display="M"),
        Binding("l", "screen.tool('dimension')", tr("Cota"), key_display="l"),
        Binding("L", "screen.dimensions", tr("Las cotas que faltan"), key_display="L"),
        *FILE_KEYS,
        Binding("h", "screen.send_to_sheet", tr("Enviar a la Hoja")),
        *MOVE_KEYS,
        *TURN_KEYS,
        Binding("d", "screen.duplicate", tr("Duplicar")),
        Binding("x", "screen.swap", tr("Invertir")),
        Binding("o", "screen.flip", tr("Otro lado")),
        Binding("w", "screen.next_direction", tr("Dirección de una carga o de una cota")),
        *DELETE_KEYS,
        *GROUP_KEYS,
        *VIEW_KEYS,
    ]


class StructureScreen(EditorScreen):
    TOOL, PREFIX, NAME = "structures", "structure", tr("Estructuras")
    FILE, UNNAMED, NOTHING = tr("estructura.sxe"), tr("estructura sin guardar"), tr("la estructura está vacía")
    EXPORT = tr("Guardar la estructura en LaTeX")
    HINT = tr("Empieza por una barra: cógela en la paleta de la derecha y arrastra en el dibujo de un extremo a otro. "
              "Después, pon encima los apoyos y las cargas.")
    EMPTY, LINES = Structure([]), tuple(name for name, kind in KINDS.items() if kind.shape is Span)
    CANVAS, PALETTE, PROPERTIES = StructureCanvas, StructurePalette, StructureProperties
    geometry = structure_edit
    HAS_DATA, STILL_OPEN = True, tr("La estructura sigue abierta")

    def __init__(self) -> None:
        super().__init__()
        self.macros = False                   # al guardar el .tex: con las macros de sextant_estructuras.sty

    # --- La estructura y sus archivos ---

    def file_for(self, path: str | Path) -> Path:
        return structure_path(path)

    def file_text(self) -> str:
        return structure_text(self.drawing)

    def parse(self, text: str) -> Structure:
        return parse_structure(text)

    def read(self, path: Path) -> Structure:
        return read_structure(path)

    def new_lock(self):
        return recovery.new_lock(structures=True)

    def latex(self, document: bool) -> str:
        return structure_latex(self.drawing, document)

    def open_pdf(self, code: str) -> Path:
        pdf = compile_pdf(code, "estructura")
        open_file(pdf)
        return pdf

    def copy_text(self, text: str) -> bool:
        return to_clipboard(self.app, text)

    def check(self, structure: Structure) -> None:
        """Lo que falta para poder exportarla y, si no falta nada, las cotas que no cuadran con la escala."""
        if structure.elements:
            check(structure)
            for warning in warnings(structure):
                raise ValueError(warning)

    def describe(self, element: Span | Mark) -> str:
        return describe(element)

    # --- El cursor ---

    def by_centre(self, kind: str) -> bool:
        return False

    def aim(self, point: Point) -> Point:
        """Con una carga o un apoyo, el cursor busca la barra desde más lejos."""
        chosen = self.chosen()
        kind = self.tool or (self.drawing.elements[min(chosen)].kind if self.job and len(chosen) == 1 else "")
        if kind in LOADED and not self.keeps_step():
            return structure_edit.hook(self.drawing, point, self.held(), pull=REACH)
        return super().aim(point)

    def held(self) -> set[int]:
        """Al poner una barra con las flechas, el cursor no sigue a las que salen del mismo punto."""
        if self.tool and self.start is not None and KINDS[self.tool].role == "member":
            return {k for k, e in enumerate(self.drawing.elements)
                    if is_member(e) and (same(e.start, self.start) or same(e.end, self.start))}
        return super().held()

    def take(self, job: str, point: Point) -> None:
        """Un símbolo se coge por su punto, se pulse donde se pulse."""
        element = self.drawing.elements[min(self.chosen())]
        if job == "move" and len(self.chosen()) == 1 and isinstance(element, Mark):
            self.cursor = element.at
        super().take(job, point)

    # --- Lo que está a medias ---

    def attempt(self) -> tuple[Structure, set[int]]:
        structure, chosen = self.drawing, self.chosen()
        if self.tool in self.LINES:
            if self.start in (None, self.cursor):
                return structure, set()
            structure, new = add(structure, self.tool, self.start, self.cursor)
            return structure, {new}
        if self.tool:
            structure, new = put(structure, self.tool, self.cursor, self.angle)
            return structure, {new}
        if self.job in ("move", "copy") and self.cursor != self.grabbed:
            change = move_group if self.job == "move" else duplicate
            return change(structure, chosen, self.cursor[0] - self.grabbed[0], self.cursor[1] - self.grabbed[1])
        if self.job == "stretch" and self.cursor != getattr(structure.elements[self.picked], self.which):
            return stretch(structure, self.picked, self.which, self.cursor), chosen
        return structure, chosen

    def review(self, structure: Structure, chosen: set[int]) -> None:
        if structure is not self.drawing:
            check_place(self.drawing, structure)

    # --- Lo que se ve ---

    def framed(self, columns: int, rows: int) -> tuple[float, float, int]:
        return fit(self.drawing, columns, rows)

    def picture(self, structure: Structure, chosen: set[int], tones: dict, wrong: tuple[Point, Point] | None, look: str):
        return draw(structure, self.view(), tones, chosen, self.cursor if self.keyboard else None, wrong, self.box, look,
                    [] if look == "error" else self.marks(structure, chosen))

    def marks(self, structure: Structure, chosen: set[int]) -> list[Point]:
        """Los puntos de barra que se resaltan: los que toca lo que hay en la mano o, si no hay nada, el del ratón."""
        if self.waiting:
            return []
        if self.tool in self.LINES:
            return [p for p in (self.start, self.cursor) if p and any(touches(p, m) for m in members(self.drawing))]
        if self.tool or self.job in ("move", "copy"):
            return joined(structure, chosen)
        return [self.near] if self.near and not self.job else []

    def tool_status(self, where: str) -> str:
        name = KINDS[self.tool].label
        name = name[0].upper() + name[1:]
        if self.tool not in self.LINES:
            if turns(self.tool):
                return tr("{} · Clic o Enter: ponerlo en {} · g: girar · Esc: soltarlo", name, where)
            return tr("{} · Clic o Enter: ponerlo en {} · Esc: soltarlo", name, where)
        if self.start is None:
            return tr("{} · Clic o Enter: empezarlo en {} · Esc: soltarlo", name, where)
        return tr("{} · Clic o Enter: acabarlo en {} · Esc: cancelar", name, where)

    def first_keys(self) -> list[Key]:
        return [("v", tr("Barra"), "screen.tool('bar')"), ("L", tr("Cotas"), "screen.dimensions"),
                ("h", tr("A la Hoja"), "screen.send_to_sheet")]

    def tool_keys(self) -> list[Key]:
        return [*TURNS, ANGLE] if turns(self.tool) else []

    def chosen_keys(self, chosen: set[int]) -> list[Key]:
        move = [("m", tr("Mover"), "screen.grab('move')"), ("d", tr("Duplicar"), "screen.duplicate")]
        delete = ("⌫", tr("Borrar"), "screen.delete")
        if len(chosen) > 1:
            return [*TURNS, MIRROR, *move, delete, ("␣", tr("Al grupo"), "screen.mark")]
        element = self.drawing.elements[min(chosen)]
        kind = element.kind
        turn = [*TURNS, ANGLE] if turns(kind) or is_member(element) else []
        stretch_it = [("e", tr("Alargar"), "screen.grab('stretch')")] if isinstance(element, Span) else []
        swap_it = [("x", tr("Invertir"), "screen.swap")] if is_member(element) or kind in (
            "distributed load", "force", "moment") else []
        side = [OTHER_SIDE] if kind in (*ARCHES, "distributed load", "dimension", "force") else []
        way = [DIRECTION] if kind in ("distributed load", "dimension") else []
        return [("Enter", tr("Propiedades"), "screen.enter"), *turn, *move, *stretch_it, *swap_it, *side, *way, delete]

    # --- Cambios ---

    def change(self, new: Span | Mark | Structure, angle: float | None) -> None:
        """Cambia los datos del elemento elegido, con su ángulo si se da, o los del dibujo. ValueError si no puede ser."""
        if isinstance(new, Structure):
            self.commit(new, set())
        else:
            structure = replace(self.drawing, self.picked, new)
            if angle is not None:
                structure = turn_to(structure, self.picked, self.pivot(), angle)
            check_place(self.drawing, structure)
            self.commit(structure, {self.picked})
        self.show()

    def pivot(self) -> Point:
        """Una barra gira sobre su inicio, que es desde donde se mide su ángulo."""
        element = self.drawing.elements[self.picked]
        return element.at if isinstance(element, Mark) else element.start

    def action_tool(self, kind: str) -> None:
        self.angle = 0                        # cada elemento empieza con su ángulo de siempre
        super().action_tool(kind)

    def no_turn(self, kind: str) -> str:
        return "" if turns(kind) else tr("Eso no se gira")

    def no_mirror(self, kind: str) -> str:
        return tr("Se refleja lo que ya está puesto: una barra, una carga o un grupo") if self.tool else ""

    def usual_angle(self) -> float:
        return usual_angle(self.drawing, self.tool, self.cursor)

    def check_turned(self, chosen: set[int], structure: Structure, turned: set[int]) -> None:
        check_place(self.drawing, structure)

    def alter(self, change: Callable[[Structure, int], Structure]) -> None:
        """Hace un cambio en el elemento elegido; si no se puede, lo dice."""
        if self.ready(single=True):
            try:
                structure = change(self.drawing, self.picked)
                check_place(self.drawing, structure)
            except ValueError as error:
                self.note = str(error), "data"
            else:
                self.commit(structure, {self.picked})
            self.show()

    def action_swap(self) -> None:
        """x: el sentido de una barra, de una fuerza o de un momento, o hacia dónde crece una carga."""
        self.alter(swap)

    def action_flip(self) -> None:
        """o: una carga, una cota, una fuerza o un arco, al otro lado."""
        self.alter(flip)

    def action_next_direction(self) -> None:
        """w: perpendicular, vertical u horizontal."""
        self.alter(next_direction)

    def action_toggle_legend(self) -> None:
        self.commit(self.drawing._replace(legend=not self.drawing.legend), set())
        self.show()

    def action_dimensions(self) -> None:
        """L: pone todas las cotas que faltan."""
        self.cancel()
        self.tool = self.note = None
        try:
            structure, new = add_dimensions(self.drawing)
        except ValueError as error:
            self.note = tr("No se han puesto las cotas. {}", error), "error"
        else:
            self.note = (tr("Cotas puestas: {}", len(new)) if new else tr("No falta ninguna cota")), "data"
            self.commit(structure, new)
        self.show()

    def action_delete(self) -> None:
        """Borra lo elegido y dice qué se ha ido con las barras."""
        before, chosen = self.drawing, self.chosen()
        super().action_delete()
        kept = {id(e) for e in self.drawing.elements}
        lost = [describe(e) for k, e in enumerate(before.elements) if k not in chosen and id(e) not in kept]
        if self.drawing is not before and lost:
            more = tr(" y {} más", len(lost) - 3) if len(lost) > 3 else ""
            self.note = tr("También se ha borrado lo que se quedaba sin barra: {}", ", ".join(lost[:3]) + more), "data"
            self.show()

    # --- A la Hoja y a LaTeX ---

    def action_send_to_sheet(self) -> None:
        """h: añade la viga al final de la Hoja, como viga(...)."""
        from sextant.structure_sheet import sheet_lines

        self.cancel()
        self.tool = None
        sheet = self.app.query_one("SheetTab")
        try:
            if not self.drawing.elements:
                raise ValueError(self.NOTHING)
            lines, missing = safely(sheet_lines, self.drawing, sheet.editor.text, still=self.STILL_OPEN)
        except ValueError as error:
            self.note = tr("No se ha enviado a la Hoja: {}", error), "error"
        else:
            sheet.add_lines(lines)
            self.note = (tr("✓ Enviada a la Hoja. Allí falta dar valor a: {}", ", ".join(missing)) if missing
                         else tr("✓ Enviada a la Hoja, ya resuelta. Esc vuelve a ella")), "data"
        self.show()

    def action_export(self) -> None:
        """Ctrl+E: primero, con qué código; después, lo de siempre."""
        def answer(choice: str | None) -> None:
            if choice in ("loose", "macros"):
                self.macros = choice == "macros"
                super(StructureScreen, self).action_export()

        if self.code(False, NOT_SAVED) is not None:
            self.app.push_screen(Dialog(self.EXPORT, tr(
                "TikZ suelto: compila en cualquier sitio.\n"
                "Con macros: más corto, y necesita {}, que se copia al lado.", STYLE_FILE), {
                    "loose": tr("TikZ suelto"), "macros": tr("Con macros"), "cancel": tr("Cancelar")}), answer)

    def write_tex(self, path: Path, replace_style: bool = False) -> None:
        def answer(choice: str | None) -> None:
            if choice == "replace":
                self.write_tex(path, replace_style=True)

        if self.macros and not replace_style and other_style(path):
            self.app.push_screen(Dialog(tr("Ya hay un {} distinto", STYLE_FILE), str(path.parent), {
                "cancel": tr("Cancelar"), "replace": tr("Cambiarlo por el de Sextant")}), answer)
            return
        try:
            write_latex(path, self.drawing, self.document, self.macros, overwrite=True, replace_style=replace_style)
        except (OSError, ValueError) as error:
            self.note = NOT_SAVED.format(error), "error"
        else:
            self.close_box()
            self.note = tr("✓ Guardado en {}", path), "data"
        self.show()
