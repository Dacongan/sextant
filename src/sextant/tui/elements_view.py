"""Pantalla de la tabla periódica (`sextant elements`): la tabla arriba y los datos del
elemento elegido debajo. Con espacio se cambia entre la tabla normal, de 18 columnas, y la
ampliada, de 32, con lantánidos y actínidos en su sitio.
"""

from rich.style import Style
from rich.text import Text
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.message import Message
from textual.screen import Screen
from textual.widgets import Footer, Static

from sextant.modules.elements import SOURCES, all_elements, positions
from sextant.modules.elements_format import element_rows, mass_text
from sextant.tui.theme import colors, rich_color

BLOCKS = ["s", "p", "d", "f"]       # cada bloque, un color del tema
SHEET_COMMENT = "Tabla periódica"
TITLE = "{} · {} · Z = {} · {}"
SENT = "Añadido a la Hoja como {}"
HELP = "Escribe un símbolo para ir a él (Fe)"
MARKS = {(5, 2): "57+", (6, 2): "89+"}      # tabla normal: aquí van La-Lu y Ac-Lr


class ElementTable(Static, can_focus=True):
    """La tabla dibujada con texto; se mueve con las flechas y con el ratón."""

    BINDINGS = [
        Binding("left", "move(0, -1)", "Mover", key_display="←→↑↓"),
        Binding("right", "move(0, 1)", show=False),
        Binding("up", "move(-1, 0)", show=False),
        Binding("down", "move(1, 0)", show=False),
        Binding("space", "wide", "Normal/ampliada"),
        Binding("enter", "send", "A la Hoja"),
    ]

    class Picked(Message):
        """Se ha elegido otro elemento."""

    class Sent(Message):
        """Se ha pulsado Enter sobre el elemento."""

    def __init__(self) -> None:
        super().__init__()
        self.wide = False
        self.element = all_elements()[0]
        self.typed = ""         # letras del símbolo que se está escribiendo

    def cell_size(self) -> tuple[int, int]:
        """Ancho y alto de cada casilla, los mayores que caben."""
        count = 32 if self.wide else 18
        width = max(2, min(5, self.size.width // count))
        return width, 2 if self.app.size.height >= 40 and width >= 4 else 1

    def grid(self) -> dict:
        return positions(self.wide)

    def render(self) -> Text:
        palette = [rich_color(c) for c in colors(self.app)["series"]]
        dim = rich_color(colors(self.app)["dim"])
        width, height = self.cell_size()
        grid = self.grid()
        out = Text(no_wrap=True, end="")
        for row in range(7 if self.wide else 9):
            for part in range(height):
                for column in range(32 if self.wide else 18):
                    e = grid.get((row, column))
                    if e is None:
                        mark = "" if self.wide or part else MARKS.get((row, column), "")
                        out.append(mark[:width].ljust(width), dim)
                        continue
                    text = str(e.Z) if height == 2 and part == 0 else e.symbol
                    style = Style(color=palette[BLOCKS.index(e.block)], bold=text == e.symbol,
                                  reverse=e is self.element)
                    inside = max(width - 1, 2)      # con hueco entre casillas, si cabe
                    out.append(text.ljust(inside), style)
                    out.append(" " * (width - inside))
                out.append("\n")
        out.append("Bloques: ", dim)
        for block, color in zip(BLOCKS, palette):
            out.append(f"{block}  ", color)
        out.append(self.typed and f"  Buscando: {self.typed}" or f"  {HELP}", dim)
        return out

    def pick(self, e) -> None:
        self.element = e
        self.refresh(layout=True)
        self.post_message(self.Picked())

    def action_move(self, down: int, right: int) -> None:
        """Al vecino en esa dirección, saltando los huecos."""
        grid = self.grid()
        row, column = next(place for place, e in grid.items() if e is self.element)
        if right:       # en horizontal, de uno en uno por número atómico
            index = self.element.Z - 1 + right
            if 0 <= index < len(grid):
                self.pick(all_elements()[index])
            return
        ahead = [place for place in grid if (place[0] - row) * down > 0]
        if ahead:       # la fila siguiente que tenga algo, en la columna más cercana
            line = min((place[0] for place in ahead), key=lambda r: abs(r - row))
            self.pick(grid[min((p for p in ahead if p[0] == line),
                               key=lambda p: abs(p[1] - column))])

    def action_wide(self) -> None:
        self.wide = not self.wide
        self.typed = ""
        self.refresh(layout=True)

    def action_send(self) -> None:
        self.post_message(self.Sent())

    def on_key(self, event: events.Key) -> None:
        """Escribir un símbolo lleva al elemento: f, e → Fe."""
        letter = event.character or ""
        if not (letter.isalpha() and letter.isascii()):
            return
        event.stop()
        symbols = {e.symbol.lower(): e for e in all_elements()}
        for text in (self.typed + letter.lower(), letter.lower()):
            starts = [e for symbol, e in symbols.items() if symbol.startswith(text)]
            if starts:
                self.typed = text
                self.pick(symbols.get(text) or starts[0])
                return
        self.typed = ""
        self.refresh()

    def on_click(self, event: events.Click) -> None:
        width, height = self.cell_size()
        e = self.grid().get((event.y // height, event.x // width))
        if e is not None:
            self.typed = ""
            self.pick(e)


class ElementsScreen(Screen):
    """Tabla periódica con los datos del elemento elegido."""

    DEFAULT_CSS = """
    ElementsScreen { background: $background; }
    ElementsScreen ElementTable { height: auto; margin: 0 1; }
    ElementsScreen #element-box { height: 1fr; border: round $secondary; padding: 0 1; }
    ElementsScreen #element-data { width: auto; }
    """
    BINDINGS = [
        Binding("pagedown", "scroll_data(1)", "Más datos", key_display="Re/Av Pág"),
        Binding("pageup", "scroll_data(-1)", show=False),
        Binding("escape", "close", "Volver"),
    ]

    def compose(self) -> ComposeResult:
        yield ElementTable()
        with VerticalScroll(id="element-box", can_focus=False):
            yield Static(id="element-data")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one(ElementTable).focus()
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show_element())
        self.call_after_refresh(self.show_element)

    def on_resize(self) -> None:
        self.query_one(ElementTable).refresh(layout=True)
        self.show_element()

    def on_element_table_picked(self) -> None:
        self.show_element()

    def on_element_table_sent(self) -> None:
        """Escribe en la Hoja la línea que da el elemento."""
        symbol = self.query_one(ElementTable).element.symbol
        sheet = self.app.screen_stack[0].query_one("SheetTab")
        name = sheet.add_line(f"el_{symbol}", 1, f"elemento('{symbol}')", SHEET_COMMENT)
        self.notify(SENT.format(name))

    def show_element(self) -> None:
        """Los datos del elemento, en dos columnas si caben, y las fuentes al pie."""
        palette = {role: rich_color(c) for role, c in colors(self.app).items() if role != "series"}
        e = self.query_one(ElementTable).element
        rows = element_rows(e)
        half = (len(rows) + 1) // 2 if self.app.size.width >= 110 else len(rows)
        label = max(len(name) for name, _ in rows) + 2
        value = max(len(text) for _, text in rows[:half]) + 4
        out = Text(TITLE.format(e.symbol, e.name, e.Z, mass_text(e)) + "\n", palette["active"],
                   no_wrap=True)
        for i in range(half):
            for name, text in rows[i::half]:
                out.append(name.ljust(label), palette["dim"])
                out.append(text.ljust(value), palette["data"])
            out.append("\n")
        for what, source in SOURCES:
            out.append(f"{what}: {source}\n", palette["dim"])
        self.query_one("#element-data", Static).update(out)

    def action_scroll_data(self, direction: int) -> None:
        """En una terminal baja, el resto de los datos."""
        box = self.query_one("#element-box")
        box.scroll_relative(y=direction * max(1, box.size.height - 1), animate=False)

    def action_close(self) -> None:
        self.dismiss()
