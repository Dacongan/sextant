"""Pantalla de la tabla periódica (`sextant elements`): la tabla, que ocupa todo lo que
puede, y debajo los datos del elemento elegido y su último orbital. Con espacio se cambia entre la tabla normal, de 18 columnas, y la
ampliada, de 32, con lantánidos y actínidos en su sitio.
"""

from rich.style import Style
from rich.text import Text
from textual.color import Color
from textual import events
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, VerticalScroll
from textual.message import Message
from textual.screen import Screen
from textual.widgets import Static

from sextant.i18n import tr
from sextant.names import shown_name
from sextant.modules.elements import ORBITALS, all_elements, positions, subshells
from sextant.modules.elements_format import element_rows, mass_text
from sextant.tui.key_bar import KeyFooter
from sextant.tui.orbital_view import OrbitalScreen, draw, orbital_name
from sextant.tui.module_tab import next_page
from sextant.tui.theme import colors, is_ansi, rich_color

BLOCKS = ["s", "p", "d", "f"]       # cada bloque, un color del tema
SHEET_COMMENT = tr("Tabla periódica")
TITLE = "{} · {} · Z = {} · {}"
SENT = tr("Añadido a la Hoja como {}")
SOURCES_LINE = tr("Fuentes: IUPAC/CIAAW (masa), NIST (ionización) y PubChem (lo demás)")
DATA_HEIGHT = 12        # alto del panel de datos; el resto es para la tabla
HELP = tr("Escribe un símbolo para ir a él (Fe)")
MARKS = {(5, 2): "57+", (6, 2): "89+"}      # tabla normal: aquí van La-Lu y Ac-Lr


class ElementTable(Static, can_focus=True):
    """La tabla dibujada con texto; se mueve con las flechas y con el ratón."""

    BINDINGS = [
        Binding("left", "move(0, -1)", tr("Mover"), key_display="←→↑↓"),
        Binding("right", "move(0, 1)", show=False),
        Binding("up", "move(-1, 0)", show=False),
        Binding("down", "move(1, 0)", show=False),
        Binding("space", "wide", tr("Normal/ampliada")),
        Binding("tab", "orbitals", tr("Orbitales")),
        Binding("enter", "send", tr("A la Hoja")),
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
        width = max(2, min(10, self.size.width // count))
        free = self.app.size.height - DATA_HEIGHT - 2       # el pie y la leyenda
        height = max(1, min(4, free // (7 if self.wide else 9)))
        return width, height if width >= 3 else 1

    def tile(self, e, inside: int, height: int) -> list[str]:
        """Los renglones de la casilla: número, símbolo y, si caben, masa o nombre."""
        if height == 1:
            return [e.symbol]
        # Con 4 cifras; el 1e-9 es para que 55.845 se redondee a 55.85 y no a 55.84.
        mass = (f"[{e.mass_number}]" if e.mass is None
                else f"{e.mass.magnitude * (1 + 1e-9):#.4g}")
        lines = [str(e.Z), e.symbol, mass if inside >= 6 else ""]
        if height == 4 and inside >= 6:
            lines.insert(2, e.name if len(e.name) < inside else e.name[:inside - 2] + ".")
        return (lines + [""] * height)[:height]

    def grid(self) -> dict:
        return positions(self.wide)

    def render(self) -> Text:
        theme = colors(self.app)
        palette = [rich_color(c) for c in theme["series"]]
        dim = rich_color(theme["dim"])
        # Fondo de cada casilla: el color de su bloque, muy oscuro (los temas ANSI no mezclan).
        flat = any(is_ansi(c) for c in (theme["background"], *theme["series"][:4]))
        tints = [[None if flat else Color.parse(theme["background"]).blend(
            Color.parse(c), amount).hex for amount in (0.16, 0.24)] for c in theme["series"][:4]]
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
                    inside = width - 1 if width > 3 else width      # con hueco entre casillas, si cabe
                    text = self.tile(e, inside, height)[part]
                    block = BLOCKS.index(e.block)
                    style = Style(color=palette[block], bold=text == e.symbol,
                                  bgcolor=tints[block][(row + column) % 2] if height > 1 else None,
                                  reverse=e is self.element)
                    out.append((" " * (inside >= 5) + text).ljust(inside), style)
                    out.append(" " * (width - inside))
                out.append("\n")
        out.append(tr("Bloques: "), dim)
        for block, color in zip(BLOCKS, palette):
            out.append(f"{block}  ", color)
        out.append(self.typed and tr("  Buscando: {}", self.typed) or f"  {HELP}", dim)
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

    def action_orbitals(self) -> None:
        self.app.push_screen(OrbitalScreen(self.element))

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
    ElementsScreen #element-bottom { height: 1fr; }
    ElementsScreen #element-box { width: 1fr; border: round $secondary; padding: 0 1; }
    ElementsScreen #element-orbital { width: 24; height: 100%; border: round $secondary; }
    ElementsScreen #element-data { width: auto; }
    """
    BINDINGS = [
        Binding("ctrl+n", "more_data", tr("Más datos")),
        Binding("pagedown", "scroll_data(1)", show=False),
        Binding("pageup", "scroll_data(-1)", show=False),
        Binding("escape", "close", tr("Volver")),
    ]

    def compose(self) -> ComposeResult:
        yield ElementTable()
        with Horizontal(id="element-bottom"):
            with VerticalScroll(id="element-box", can_focus=False):
                yield Static(id="element-data")
            yield Static(id="element-orbital")
        yield KeyFooter()

    def on_mount(self) -> None:
        self.query_one(ElementTable).focus()
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show_element())
        self.call_after_refresh(self.show_element)

    def on_resize(self) -> None:
        self.query_one(ElementTable).refresh(layout=True)
        self.call_after_refresh(self.show_element)

    def on_key_footer_resized(self) -> None:
        self.on_resize()

    def on_element_table_picked(self) -> None:
        self.show_element()

    def on_element_table_sent(self) -> None:
        """Escribe en la Hoja la línea que da el elemento."""
        symbol = self.query_one(ElementTable).element.symbol
        sheet = self.app.screen_stack[0].query_one("SheetTab")
        name = sheet.add_line(f"el_{symbol}", 1, f"{shown_name('elemento')}('{symbol}')", SHEET_COMMENT)
        self.notify(SENT.format(name))

    def show_element(self) -> None:
        """Los datos del elemento, en dos columnas si caben, y las fuentes al pie."""
        palette = {role: rich_color(c) for role, c in colors(self.app).items() if role != "series"}
        e = self.query_one(ElementTable).element
        rows = element_rows(e)
        half = (len(rows) + 1) // 2 if self.app.size.width >= 110 else len(rows)
        label = max(len(name) for name, _ in rows) + 2
        value = max(len(text) for _, text in rows[:half]) + 3
        out = Text(TITLE.format(e.symbol, e.name, e.Z, mass_text(e)) + "\n", palette["active"],
                   no_wrap=True)
        for i in range(half):
            for name, text in rows[i::half]:
                out.append(name.ljust(label), palette["dim"])
                out.append(text.ljust(value), palette["data"])
            out.append("\n")
        out.append(SOURCES_LINE, palette["dim"])
        self.query_one("#element-data", Static).update(out)
        self.show_orbital(e)

    def show_orbital(self, e) -> None:
        """El último orbital que se llena, en pequeño, si hay sitio."""
        box = self.query_one("#element-orbital", Static)
        box.display = self.app.size.width >= 120
        width, height = box.content_size
        if not box.display or width < 4 or height < 4:
            return
        n, l, _ = subshells(e)[-1]
        m = ORBITALS[l][0][0]
        box.border_title = orbital_name(n, l, m)
        series = [rich_color(c) for c in colors(self.app)["series"]]
        box.update(draw(e, n, l, m, 30, width, height, series))

    def action_more_data(self) -> None:
        next_page(self.query_one("#element-box"))

    def action_scroll_data(self, direction: int) -> None:
        """En una terminal baja, el resto de los datos."""
        box = self.query_one("#element-box")
        box.scroll_relative(y=direction * max(1, box.size.height - 1), animate=False)

    def action_close(self) -> None:
        self.dismiss()
