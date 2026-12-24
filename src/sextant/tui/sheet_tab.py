"""La Hoja: el editor a la izquierda y el resultado de cada línea a la derecha.

Debajo, el resultado completo de la línea del cursor. Al escribir, las líneas se
evalúan de arriba abajo; Ctrl+R (o F2) resuelve la hoja entera como un sistema de
ecuaciones y debajo sale la tabla de la solución. Toda la lógica (comentarios, unidades,
dependencias, sistemas, archivos .sx) está en sheet.py; aquí solo se edita y se muestra.
"""

import re
from functools import partial
from pathlib import Path

from rich.cells import cell_len
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.content import Content
from textual.widgets import Input, Static, TextArea
from textual.worker import get_current_worker

from sextant.format import (
    format_result, is_plot, is_sweep_table, name_parts, pretty_name, short_result,
)
from sextant.i18n import tr
from sextant.menu import common_prefix, completions, signature_hint
from sextant.sheet import (
    block_rows, evaluate_sheet, find_assignment, free_name, limits_text, newer_format_warning,
    read_sheet, solution_rows, solution_summary, solve_sheet, write_sheet,
)
from sextant.sweep import is_sweep
from sextant.tui.theme import text_colors

DELAY = 0.3   # segundos sin teclear antes de recalcular
WORD = re.compile(r"[A-Za-z_]\w*$")   # nombre que se está escribiendo, antes del cursor

NO_MATCH = tr("Ninguna función empieza por {}")
MATCHES = "Tab: {}"
OPEN_FAILED = tr("No se pudo abrir: {}")
SAVE_FAILED = tr("No se pudo guardar: {}")
NOT_A_PLOT = tr("Esta línea no es una gráfica")
SWEEP_NOT_SOLVED = tr("La tabla paramétrica se calcula con Ctrl+R; después, Ctrl+G la dibuja")
SAVE_AS = tr("Guardar como: escribe el archivo y pulsa Enter · Esc cancela")
OPEN_FILE = tr("Abrir (los cambios sin guardar se pierden): escribe el archivo y pulsa Enter · "
               "Esc cancela")
GUESS_DETAIL = tr("Valor inicial de {}:")
GUESS_HELP = tr("Solo se usa al resolver: es el punto de partida del método numérico.")
SWEEP_PLOT = tr("Ctrl+G dibuja {}")

HELP = tr(
    "Ctrl+P herramientas: termodinámica, psicrometría, materiales y más\n"
    "P1 = 10 [bar]   asigna (unidades entre corchetes)\n"
    "W = m*(h1 - h2) [kJ]   la unidad del final se aplica a todo\n"
    "P_1 * V_1 [m^3] = W_12   despeja la única incógnita (el corchete pegado es su unidad)\n"
    "Ctrl+R o F2 resuelve la hoja como sistema: ecuaciones en cualquier orden (⧗ sistema)\n"
    "T2 ~ 300 [C]   valor inicial · 0 <= x2 <= 1  o  x2 >= 0   límites\n"
    "barrido(P1, 1 [bar], 9 [bar], eta)   tabla paramétrica (con Ctrl+R; Ctrl+G la dibuja)\n"
    '"comentario"  o  // comentario   ·   texto entre comillas simples: \'R134a\'\n'
    "Ctrl+F menú de funciones · Tab completa el nombre de una función\n"
    "Ctrl+S guarda · Ctrl+O abre un .sx · Ctrl+G abre la gráfica de la línea"
)


def name_text(name: str) -> Text:
    """W_neto → W y «neto» en tenue: el subíndice con letras, a tamaño normal y apagado.

    Sin estilo propio: toma el color del texto al que se añade (dim lo apaga sin cambiarlo).
    """
    base, tail = name_parts(name)
    return Text.assemble(base, (tail, "dim"))


class SheetTab(Vertical):
    """Hoja de cálculo por líneas, como en EES."""

    DEFAULT_CSS = """
    SheetTab #sheet-main { height: 3fr; border: round $secondary; }
    SheetTab TextArea { width: 1fr; border: none; padding: 0 1; background: $background; }
    SheetTab TextArea:focus { border: none; }
    SheetTab #sheet-results { width: 45%; max-width: 70; padding: 0 1;
                              border-left: vkey $secondary;
                              text-wrap: nowrap; text-overflow: ellipsis; }
    SheetTab #sheet-detail { height: 2fr; min-height: 6; border: round $secondary; padding: 0 1; }
    SheetTab #sheet-status { height: 1; padding: 0 1; color: $secondary;
                             text-wrap: nowrap; text-overflow: ellipsis; }
    SheetTab Input { display: none; border: round $accent; }
    SheetTab Input.visible { display: block; }
    """

    BINDINGS = [
        Binding("ctrl+r", "solve", tr("▶ Resolver")),
        Binding("f2", "solve", show=False),
        Binding("ctrl+f", "functions", tr("Funciones")),
        Binding("ctrl+s", "save", tr("Guardar")),
        Binding("ctrl+o", "ask('open')", tr("Abrir")),
        Binding("ctrl+g", "plot", tr("Gráfica")),
        Binding("tab", "complete", show=False),
        Binding("escape", "cancel", show=False),
    ]

    def __init__(self, path: str | Path | None = None) -> None:
        super().__init__()
        self.path = Path(path) if path else None
        self.saved_text = ""      # texto del archivo, para saber si hay cambios
        self.start_status = None  # (texto, papel) que se enseña al arrancar
        if self.path is not None and self.path.exists():
            try:
                self.saved_text, version = read_sheet(self.path)
            except (OSError, ValueError) as error:   # ValueError: no es texto UTF-8
                self.start_status = (OPEN_FAILED.format(error), "error")
                self.path = None   # Ctrl+S pide un nombre: no se pisa el archivo que no se pudo leer
            else:
                warning = newer_format_warning(version)
                self.start_status = (warning, "active") if warning else None
        self.results: list = []   # un LineResult por línea, de la última pasada
        self.cache: dict = {}     # caché de evaluate_sheet
        self.report = None        # informe de la última resolución (Ctrl+R); None al editar
        self.generation = 0       # número de la última pasada pedida
        self.timer = None
        self.asking = ""          # "save" u "open" mientras se pide un archivo
        self.hint = ""            # aviso que se enseña tras el próximo cambio del texto

    def compose(self) -> ComposeResult:
        with Horizontal(id="sheet-main"):
            yield TextArea(self.saved_text, soft_wrap=False,
                           # Content: si no, [bar] se lee como formato y no se ve.
                           placeholder=Content(
                               tr("P1 = 10 [bar]   (Ctrl+S guarda, Ctrl+O abre)")))
            yield Static("", id="sheet-results")
        with VerticalScroll(id="sheet-detail"):
            yield Static("", id="sheet-detail-text")
        yield Input(id="sheet-file")
        yield Static("", id="sheet-status")

    @property
    def editor(self) -> TextArea:
        return self.query_one(TextArea)

    def on_mount(self) -> None:
        self.watch(self.editor, "scroll_y", lambda _: self.show_results(), init=False)
        self.app.theme_changed_signal.subscribe(self, lambda _: self.repaint())
        self.repaint()
        if self.start_status:
            self.show_status(*self.start_status)
        if self.saved_text:
            self.recalculate()

    def repaint(self) -> None:
        """Vuelve a pintar con los colores del tema activo (al abrir y al cambiar de tema)."""
        self.show_results()
        self.show_detail()
        self.show_status()

    # --- Recalcular ---

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self.show_status(self.hint, "active")
        self.hint = ""
        if self.timer is not None:
            self.timer.stop()
        self.timer = self.set_timer(DELAY, self.recalculate)

    def action_solve(self) -> None:
        """Ctrl+R o F2: resuelve la hoja entera como un sistema de ecuaciones."""
        if self.timer is not None:
            self.timer.stop()
        self.generation += 1
        self.show_status(tr("resolviendo…"), "active")
        work = partial(self.solve, self.editor.text, self.generation)
        self.run_worker(work, thread=True, exclusive=True, group="sheet")

    def solve(self, text: str, generation: int) -> None:
        """Resuelve en un hilo. Si falla, muestra la hoja en vivo con la línea del error."""
        cache, report, error = dict(self.cache), None, None
        try:
            results, session, report = solve_sheet(text)
        except Exception as exc:
            error = exc
            results, session = evaluate_sheet(text, cache)
        if not get_current_worker().is_cancelled:
            self.app.call_from_thread(self.receive, generation, results, session, cache,
                                      report, error)

    def recalculate(self) -> None:
        """Evalúa la hoja en un hilo, para que un cálculo lento no congele el editor."""
        self.generation += 1
        work = partial(self.evaluate, self.editor.text, self.generation)
        self.run_worker(work, thread=True, exclusive=True, group="sheet")

    def evaluate(self, text: str, generation: int) -> None:
        # Cada pasada trabaja con su copia de la caché: un hilo antiguo no pisa al nuevo.
        cache = dict(self.cache)
        results, session = evaluate_sheet(text, cache)
        if not get_current_worker().is_cancelled:
            self.app.call_from_thread(self.receive, generation, results, session, cache)

    def receive(self, generation: int, results: list, session: dict, cache: dict,
                report=None, error: Exception | None = None) -> None:
        """Muestra una pasada, salvo que ya se haya pedido otra más nueva.

        Con `report`, la hoja viene resuelta como sistema (Ctrl+R); con `error`,
        la resolución ha fallado y se marca su línea, si se sabe.
        """
        if generation != self.generation:
            return
        line = getattr(error, "line", None)
        if line is not None and line <= len(results):
            results[line - 1] = results[line - 1]._replace(value=None, error=str(error), kind=None)
        self.results, self.cache, self.report = results, cache, report
        self.app.session = session   # los formularios de los módulos usan estas variables
        self.show_results()
        self.show_detail()
        if report is not None:
            self.show_status(tr("✓ resuelto: {}", solution_summary(report)), "data")
        elif error is not None:
            self.show_status(f"✗ {error}", "error")

    # --- Mostrar ---

    def on_text_area_selection_changed(self, event: TextArea.SelectionChanged) -> None:
        self.show_results()
        self.show_detail()

    def cursor_result(self):
        row = self.editor.cursor_location[0]
        return self.results[row] if row < len(self.results) else None

    def show_results(self) -> None:
        """Columna de la derecha: un resumen por línea, a la altura de su línea."""
        c = text_colors(self.app)
        cursor = self.editor.cursor_location[0]
        first = int(self.editor.scroll_y)
        lines = []
        for row, result in enumerate(self.results[first:], start=first):
            if result.kind == "system":
                line = Text(tr("⧗ sistema · Ctrl+R"), style=c["active"])
            elif result.error is not None:
                line = Text(f"✗ {result.error}", style=c["error"])
            elif result.kind == "guess":
                line = Text(tr("~ {}  valor inicial", short_result(result.value)), style=c["dim"])
            elif result.kind == "limits":
                line = Text(tr("{}  límites", limits_text(result.target, result.value)), style=c["dim"])
                if result.note:
                    ok = result.note.startswith("✓")
                    line.append(f"  {result.note}", style=c["data"] if ok else c["error"])
            elif result.value is not None:
                line = Text(style=c["active"] if row == cursor else c["data"])
                if result.warning:
                    line.append("⚠ ", style=c["error"])
                if result.target:   # «Q̇in = 12.5 kW»; también «P2 = …» si la resuelve «3 [MW] = m*(h1 - h2)»
                    line.append_text(name_text(result.target))
                    line.append(" = ")
                line.append(short_result(result.value))
                if result.note is not None and result.kind is None:   # que se vea qué se ha despejado
                    line.append(tr("  ⚠ despejada"), style=c["active"])   # el nombre ya va delante
            else:
                line = Text("")
            line.no_wrap, line.overflow = True, "ellipsis"
            lines.append(line)
        column = Text("\n").join(lines)
        column.no_wrap, column.overflow = True, "ellipsis"   # una línea de texto por línea de hoja
        self.query_one("#sheet-results", Static).update(column)

    def show_detail(self) -> None:
        """Panel de abajo: el resultado completo de la línea del cursor."""
        c = text_colors(self.app)
        result = self.cursor_result()
        if result is None or not result.code:
            text = Text(f"{result.comment}\n\n" if result and result.comment else "", style=c["dim"])
            if self.report is None:
                text.append(HELP, style=c["dim"])
        elif result.kind == "system":
            text = Text(tr("⧗ Esta línea {}", result.error), style=c["active"])
        elif result.error is not None:
            text = Text(f"Error: {result.error}", style=c["error"])
        elif result.kind == "guess":
            before, after = GUESS_DETAIL.split("{}")   # el nombre va con su estilo
            text = Text(before, style=c["data"])
            text.append_text(name_text(result.target))
            text.append(f"{after} {short_result(result.value)}\n{GUESS_HELP}")
        elif result.kind == "limits":
            text = Text(tr("Límites de {}: {}",
                           pretty_name(result.target), limits_text(result.target, result.value))
                        + (f"   {result.note}" if result.note else ""), style=c["data"])
        elif is_plot(result.value):
            # Hay curvas sin nombre (la campana); si no lo tiene ninguna, vale el título.
            names = (", ".join(s.label for s in result.value.series if s.label)
                     or getattr(result.value, "title", ""))
            text = Text(tr("Gráfica {}D: {}\n"
                           "Ctrl+G la abre en el visor", result.value.dim, names),
                        style=c["data"])
        else:
            text = Text(style=c["data"])
            if result.warning:   # arriba: debajo de una tabla larga no se vería
                text.append(f"⚠ {result.warning}\n\n", style=c["error"])
            value = format_result(result.value)
            if result.target:   # «P1 = 10 bar»; un resultado de varias líneas va debajo
                text.append_text(name_text(result.target))
                text.append(" =\n" if "\n" in value else " = ")
            text.append(value)
            if is_sweep_table(result.value):
                names = ", ".join(s.label for s in result.value.plot.series)
                text.append(f"\n\n{SWEEP_PLOT.format(names)}", style=c["active"])
            if result.note and result.kind == "solved":
                text.append(f"\n\n{result.note}", style=c["dim"])
            elif result.note:
                text.append(f"\n\n⚠ {result.note}", style=c["active"])
            if result.comment:
                text.append(f"\n\n{result.comment}", style=c["dim"])
        if self.report is not None:
            if text.plain:
                text.append("\n\n")
            text.append(self.solution_text())
        self.query_one("#sheet-detail-text", Static).update(text)

    def solution_text(self) -> Text:
        """Tabla de la solución, los bloques en orden y el resumen de residuos."""
        c = text_colors(self.app)
        rows = solution_rows(self.report)
        names = [name_text(name) for name, _ in rows]
        width = max(cell_len(name.plain) for name in names)   # Q̇ ocupa una casilla, no dos
        text = Text(tr("Solución del sistema (Ctrl+R)\n"), style=c["active"])
        for name, (_, value) in zip(names, rows):
            line = Text("  ", style=c["data"])
            line.append_text(name)
            line.append(" " * (width - cell_len(name.plain)) + f"  =  {value}\n")
            text.append_text(line)
        text.append(tr("\nBloques, en el orden en que se resuelven:\n"), style=c["dim"])
        for row in block_rows(self.report):
            text.append(f"  {row}\n", style=c["dim"])
        text.append(f"\n{solution_summary(self.report)}", style=c["dim"])
        return text

    def show_status(self, message: str = "", role: str = "dim") -> None:
        """Línea de abajo: el archivo y un aviso con el color de su papel (data, active, error)."""
        c = text_colors(self.app)
        name = str(self.path) if self.path else tr("hoja sin guardar")
        changed = " ●" if self.editor.text != self.saved_text else ""
        text = Text(f"{name}{changed}", style=c["dim"])
        if message:
            text.append(f"   {message}", style=c[role])
        self.query_one("#sheet-status", Static).update(text)

    # --- Líneas que envían Termo y Psicro ---

    def add_line(self, prefix: str, start: int, call: str, comment: str) -> str:
        """Añade «e1 = estado(...)  "Termo"» al final y devuelve el nombre de la variable.

        Si la hoja ya tiene esa misma llamada, no la repite: devuelve su nombre.
        """
        text = self.editor.text
        name = find_assignment(text, call)
        if name is not None:
            return name
        name = free_name(text, prefix, start)
        line = f'{name} = {call}  "{comment}"'
        if text and not text.endswith("\n"):
            line = "\n" + line
        self.editor.insert(line, self.editor.document.end)
        return name

    # --- Autocompletado (Tab) y menú de funciones (Ctrl+F) ---

    def action_complete(self) -> None:
        """Tab: completa el nombre de función que se está escribiendo y enseña su firma.

        Si hay varias que empiezan igual, completa lo común y las enseña todas.
        Sin nada que completar, Tab pasa a lo siguiente, como siempre.
        """
        editor = self.editor
        if self.app.focused is not editor or not editor.selection.is_empty:
            self.screen.focus_next()
            return
        row, column = editor.cursor_location
        before = editor.document.get_line(row)[:column]
        word = WORD.search(before)
        if word is None or before[:word.start()].endswith("."):   # e1.h es un atributo
            self.screen.focus_next()
            return
        names = completions(word.group())
        if not names:
            self.show_status(NO_MATCH.format(word.group()), "error")
            return
        rest = common_prefix(names)[len(word.group()):]
        if len(names) == 1:
            rest += "("
            message = signature_hint(names[0])
        else:
            message = MATCHES.format(" · ".join(names))
        if rest:
            self.hint = message
            editor.insert(rest)
        else:
            self.show_status(message, "active")


    def action_functions(self) -> None:
        from sextant.tui.function_menu import FunctionMenu

        self.app.push_screen(FunctionMenu(), self.insert_from_menu)

    def insert_from_menu(self, chosen: tuple[str, str] | None) -> None:
        self.editor.focus()
        if chosen is not None:
            prefix, call = chosen
            self.insert_line(prefix, call)

    def insert_line(self, prefix: str, call: str) -> str:
        """Escribe «r1 = call» debajo de la línea del cursor (o en ella, si está vacía).

        Devuelve el nombre de la variable: el primero libre con ese prefijo.
        """
        editor = self.editor
        name = free_name(editor.text, prefix)
        line = f"{name} = {call}"
        row = editor.cursor_location[0]
        current = editor.document.get_line(row)
        if current.strip():
            end = (row, len(current))
            editor.insert("\n" + line, end)
            editor.move_cursor((row + 1, len(line)))
        else:
            editor.replace(line, (row, 0), (row, len(current)))
            editor.move_cursor((row, len(line)))
        return name

    # --- Archivos y gráficas ---

    def action_save(self) -> None:
        if self.path is None:
            self.action_ask("save")
        else:
            self.save(self.path)

    def action_ask(self, mode: str) -> None:
        """Pide el nombre del archivo en la casilla de abajo."""
        self.asking = mode
        box = self.query_one("#sheet-file", Input)
        box.value = str(self.path) if self.path else tr("hoja.sx")
        box.placeholder = tr("Guardar como...") if mode == "save" else tr("Abrir el archivo...")
        box.add_class("visible")
        box.focus()
        self.show_status(SAVE_AS if mode == "save" else OPEN_FILE, "active")

    def action_cancel(self) -> None:
        """Esc: cierra la casilla del archivo si está abierta."""
        box = self.query_one("#sheet-file", Input)
        if box.has_class("visible"):
            box.remove_class("visible")
            self.editor.focus()
            self.show_status()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        event.stop()
        path = event.value.strip()
        if not path:
            return
        if self.asking == "save":
            self.save(path)
        else:
            self.open(path)

    def save(self, path: str | Path) -> None:
        text = self.editor.text
        try:
            self.path = write_sheet(path, text)
        except OSError as error:
            self.show_status(SAVE_FAILED.format(error), "error")
            return
        self.saved_text = text
        self.close_box()
        self.show_status(tr("guardada"), "data")

    def open(self, path: str | Path) -> None:
        try:
            text, version = read_sheet(path)
        except (OSError, ValueError) as error:   # ValueError: no es texto UTF-8
            self.show_status(OPEN_FAILED.format(error), "error")
            return
        self.path, self.saved_text = Path(path), text
        warning = newer_format_warning(version)
        self.hint = warning or ""   # que siga a la vista cuando el editor avise del cambio
        self.editor.load_text(text)
        self.close_box()
        if warning:
            self.show_status(warning, "active")
        else:
            self.show_status(tr("abierta"), "data")

    def close_box(self) -> None:
        self.query_one("#sheet-file", Input).remove_class("visible")
        self.editor.focus()

    def action_plot(self) -> None:
        """Ctrl+G: abre en el visor la gráfica (o la de la tabla paramétrica) de la línea del cursor."""
        result = self.cursor_result()
        value = result.value if result else None
        if is_sweep_table(value):
            value = value.plot
        if not is_plot(value):
            if result and result.kind == "system" and is_sweep(result.code):
                self.show_status(SWEEP_NOT_SOLVED, "active")
            else:
                self.show_status(NOT_A_PLOT, "error")
            return
        from sextant.tui.plot_view import PlotScreen

        self.app.push_screen(PlotScreen(value))
