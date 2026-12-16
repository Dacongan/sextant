"""Pestaña Hoja: el editor a la izquierda y el resultado de cada línea a la derecha.

Debajo, el resultado completo de la línea del cursor. Toda la lógica (comentarios,
unidades, dependencias, archivos .sx) está en sheet.py; aquí solo se edita y se muestra.
"""

from functools import partial
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.widgets import Input, Static, TextArea
from textual.worker import get_current_worker

from sextant.format import format_result, is_plot, short_result
from sextant.sheet import evaluate_sheet, find_assignment, free_name, read_sheet, write_sheet
from sextant.tui.theme import text_colors

DELAY = 0.3   # segundos sin teclear antes de recalcular

HELP = (
    "P1 = 10 [bar]   asigna (unidades entre corchetes)\n"
    "W = m*(h1 - h2) [kJ]   la unidad del final se aplica a todo\n"
    "P_1 * V_1 [m^3] = W_12   despeja la única incógnita (el corchete pegado es su unidad)\n"
    '"comentario"  o  // comentario   ·   texto entre comillas simples: \'R134a\'\n'
    "Ctrl+S guarda · Ctrl+O abre un .sx · Ctrl+G abre la gráfica de la línea\n"
    "Ctrl+R o F2 recalcula al momento (los sistemas de ecuaciones llegarán en la v0.7)"
)


class SheetTab(Vertical):
    """Hoja de cálculo por líneas, como en EES."""

    DEFAULT_CSS = """
    SheetTab #sheet-main { height: 3fr; border: round $secondary; }
    SheetTab TextArea { width: 1fr; border: none; padding: 0 1; background: $background; }
    SheetTab TextArea:focus { border: none; }
    SheetTab #sheet-results { width: 45%; max-width: 70; padding: 0 1;
                              border-left: vkey $secondary; }
    SheetTab #sheet-detail { height: 2fr; min-height: 6; border: round $secondary; padding: 0 1; }
    SheetTab #sheet-status { height: 1; padding: 0 1; color: $secondary; }
    SheetTab Input { display: none; border: round $accent; }
    SheetTab Input.visible { display: block; }
    """

    BINDINGS = [
        Binding("ctrl+r", "solve", "▶ Resolver"),
        Binding("f2", "solve", show=False),
        Binding("ctrl+s", "save", "Guardar"),
        Binding("ctrl+o", "ask('open')", "Abrir"),
        Binding("ctrl+g", "plot", "Gráfica"),
        Binding("escape", "cancel", show=False),
    ]

    def __init__(self, path: str | Path | None = None) -> None:
        super().__init__()
        self.path = Path(path) if path else None
        self.saved_text = ""      # texto del archivo, para saber si hay cambios
        if self.path is not None and self.path.exists():
            self.saved_text = read_sheet(self.path)
        self.results: list = []   # un LineResult por línea, de la última pasada
        self.cache: dict = {}     # caché de evaluate_sheet
        self.generation = 0       # número de la última pasada pedida
        self.timer = None
        self.asking = ""          # "save" u "open" mientras se pide un archivo

    def compose(self) -> ComposeResult:
        with Horizontal(id="sheet-main"):
            yield TextArea(self.saved_text, soft_wrap=False,
                           placeholder="P1 = 10 [bar]   (Ctrl+S guarda, Ctrl+O abre)")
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
        if self.saved_text:
            self.recalculate()

    def repaint(self) -> None:
        """Vuelve a pintar con los colores del tema activo (al abrir y al cambiar de tema)."""
        self.show_results()
        self.show_detail()
        self.show_status()

    # --- Recalcular ---

    def on_text_area_changed(self, event: TextArea.Changed) -> None:
        self.show_status()
        if self.timer is not None:
            self.timer.stop()
        self.timer = self.set_timer(DELAY, self.recalculate)

    def action_solve(self) -> None:
        """Ctrl+R o F2: recalcula ya, sin esperar. En la v0.7 resolverá los sistemas."""
        if self.timer is not None:
            self.timer.stop()
        self.recalculate()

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

    def receive(self, generation: int, results: list, session: dict, cache: dict) -> None:
        """Muestra una pasada, salvo que ya se haya pedido otra más nueva."""
        if generation != self.generation:
            return
        self.results, self.cache = results, cache
        self.app.session = session   # los formularios de los módulos usan estas variables
        self.show_results()
        self.show_detail()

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
            if result.error is not None:
                line = Text(f"✗ {result.error}", style=c["error"])
            elif result.value is not None:
                line = Text(short_result(result.value), style=c["active"] if row == cursor else c["data"])
                if result.note is not None:   # una ecuación: que se vea qué se ha despejado
                    line.append(f"  ⚠ despejada {result.target}", style=c["active"])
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
            text.append(HELP, style=c["dim"])
        elif result.error is not None:
            text = Text(f"Error: {result.error}", style=c["error"])
        elif is_plot(result.value):
            names = ", ".join(s.label for s in result.value.series)
            text = Text(f"Gráfica {result.value.dim}D: {names}\nCtrl+G la abre en el visor",
                        style=c["data"])
        else:
            head = f"{result.target} =\n" if result.target else ""
            text = Text(head + format_result(result.value), style=c["data"])
            if result.note:
                text.append(f"\n\n⚠ {result.note}", style=c["active"])
            if result.comment:
                text.append(f"\n\n{result.comment}", style=c["dim"])
        self.query_one("#sheet-detail-text", Static).update(text)

    def show_status(self, message: str = "", role: str = "dim") -> None:
        """Línea de abajo: el archivo y un aviso con el color de su papel (data, active, error)."""
        c = text_colors(self.app)
        name = str(self.path) if self.path else "hoja sin guardar"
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
        box.value = str(self.path) if self.path else "hoja.sx"
        box.placeholder = "Guardar como..." if mode == "save" else "Abrir el archivo..."
        box.add_class("visible")
        box.focus()
        verb = "Guardar como" if mode == "save" else "Abrir (los cambios sin guardar se pierden)"
        self.show_status(f"{verb}: escribe el archivo y pulsa Enter · Esc cancela", "active")

    def action_cancel(self) -> None:
        """Esc: cierra la casilla del archivo o, si no está abierta, va a las pestañas."""
        box = self.query_one("#sheet-file", Input)
        if box.has_class("visible"):
            box.remove_class("visible")
            self.editor.focus()
            self.show_status()
        else:
            self.app.action_focus_tabs()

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
            self.show_status(f"No se pudo guardar: {error}", "error")
            return
        self.saved_text = text
        self.close_box()
        self.show_status("guardada", "data")

    def open(self, path: str | Path) -> None:
        try:
            text = read_sheet(path)
        except OSError as error:
            self.show_status(f"No se pudo abrir: {error}", "error")
            return
        self.path, self.saved_text = Path(path), text
        self.editor.load_text(text)
        self.close_box()
        self.show_status("abierta", "data")

    def close_box(self) -> None:
        self.query_one("#sheet-file", Input).remove_class("visible")
        self.editor.focus()

    def action_plot(self) -> None:
        """Ctrl+G: abre en el visor la gráfica de la línea del cursor."""
        result = self.cursor_result()
        if result is None or not is_plot(result.value):
            self.show_status("Esta línea no es una gráfica", "error")
            return
        from sextant.tui.plot_view import PlotScreen

        self.app.push_screen(PlotScreen(result.value))
