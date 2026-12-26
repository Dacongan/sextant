"""Pantalla de materiales (`sextant materials`): a la izquierda, el buscador y los materiales
por familias; a la derecha, la ficha del elegido, su sitio en el diagrama de Ashby y su curva
de tensión-deformación. Todo el cálculo está en modules/materials.py.

El foco se queda siempre en el buscador: ↑↓ mueven la lista sin salir de él.
"""

import re

from rich.console import Group
from rich.table import Table
from rich.text import Text
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Input, Static, Tree
from textual_plotext import PlotextPlot

from sextant.i18n import tr
from sextant.modules import materials
from sextant.modules.materials_format import (
    about_rows, corrosion_notes, corrosion_rows, test_notes, value_rows, variant_text, warnings,
)
from sextant.modules.plot_format import draw
from sextant.tui.key_bar import KeyFooter
from sextant.tui.material_filters import MaterialFilters
from sextant.tui.module_tab import next_page
from sextant.tui.plot_view import PlotScreen
from sextant.tui.theme import plot_colors, plotext_theme, text_colors

LIST_TITLE = tr("Materiales")
LIST_COUNT = tr("Materiales · {} de {}")
LIST_MISSING = tr("a otros {} les falta algún dato")
SEARCH = tr("Busca: 7075, titanio, rho<3000 and Sy>400…")
NOTHING_FOUND = tr("Ningún material coincide con «{}»")
VARIANT = tr("Variante {} de {}: {}")
SOURCE = tr("Fuente: {}")
SHEET_COMMENT = tr("Materiales")
SENT = tr("Añadido a la Hoja como {}")
SENT_SIMILAR = tr("Añadido a la Hoja como {}, pero hay varias variantes con esos mismos datos: "
                "la Hoja usa la más desfavorable")
CURVE = "σ-ε"
CARD = "ficha"
ASHBY = ["E-rho", "Su-rho", "Su-E"]     # diagramas de Ashby, con Ctrl+T
FEW = 60            # con menos resultados que estos, las familias salen abiertas
BOTH_PLOTS = 140    # ancho de la terminal a partir del que caben los dos dibujos
LOW = 34            # por debajo de esta altura, la ficha y los dibujos se turnan
TWO_COLUMNS = 74    # ancho de la ficha a partir del que va en dos columnas


class MaterialsScreen(Screen):
    """Catálogo de materiales con su ficha, su diagrama de Ashby y su curva."""

    DEFAULT_CSS = """
    MaterialsScreen { background: $background; }
    MaterialsScreen #mat-left { width: 36%; min-width: 30; max-width: 64;
                                border: round $secondary; border-title-color: $accent;
                                border-subtitle-color: $secondary; }
    MaterialsScreen #mat-search { margin: 0 1 1 1; }
    MaterialsScreen #mat-tree { height: 1fr; padding: 0 1; background: $background;
                                scrollbar-size-vertical: 1; scrollbar-size-horizontal: 0; }
    MaterialsScreen #mat-tree > .tree--cursor { color: $background; background: $accent;
                                                text-style: bold; }
    MaterialsScreen #mat-message { height: auto; padding: 0 1; color: $error; }
    MaterialsScreen #mat-right { width: 1fr; }
    MaterialsScreen #mat-card { height: auto; max-height: 60%; border: round $secondary;
                                padding: 0 1; scrollbar-size-vertical: 1;
                                border-title-color: $accent; border-title-style: bold; }
    MaterialsScreen #mat-card.alone { max-height: 100%; height: 1fr; }
    MaterialsScreen #mat-plots { height: 1fr; }
    MaterialsScreen PlotextPlot { width: 1fr; height: 1fr; border: round $secondary;
                                  border-title-color: $accent; }
    MaterialsScreen #mat-tree:ansi > .tree--cursor { color: ansi_black; background: $accent; }
    """
    BINDINGS = [
        Binding("down", "move('down')", tr("Elegir"), key_display="↑↓", priority=True),
        Binding("up", "move('up')", show=False, priority=True),
        Binding("tab", "variant(1)", tr("Variante"), key_display="Tab", priority=True),
        Binding("shift+tab", "variant(-1)", show=False, priority=True),
        Binding("enter", "send", tr("A la Hoja"), priority=True),
        Binding("ctrl+f", "filters", tr("Filtros"), priority=True),
        Binding("ctrl+t", "next_view", tr("Diagrama")),
        Binding("ctrl+g", "enlarge('ashby')", tr("Ampliar")),
        Binding("ctrl+y", "enlarge('curve')", tr("Ampliar σ-ε")),
        Binding("ctrl+n", "more_data", tr("Más datos")),
        Binding("escape", "close", tr("Volver")),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.group = None       # el material elegido, con todas sus variantes
        self.index = 0          # cuál de sus variantes se ve
        self.view = 0           # posición en views()
        self.where = ""         # el filtro del buscador; "" si se busca por nombre
        self.filters = {}       # las casillas del panel de filtros
        self.total = len(materials.browse())

    def compose(self) -> ComposeResult:
        with Horizontal():
            with Vertical(id="mat-left") as left:
                left.border_title = LIST_TITLE
                yield Input(placeholder=SEARCH, id="mat-search", compact=True)
                yield Static(id="mat-message")
                tree = Tree("", id="mat-tree")
                tree.show_root = False
                tree.can_focus = False
                tree.guide_depth = 2
                yield tree
            with Vertical(id="mat-right"):
                with VerticalScroll(id="mat-card", can_focus=False):
                    yield Static(id="mat-data")
                with Horizontal(id="mat-plots"):
                    yield PlotextPlot(id="mat-ashby")
                    yield PlotextPlot(id="mat-curve")
        yield KeyFooter()

    def on_mount(self) -> None:
        search = self.query_one("#mat-search", Input)
        search.cursor_blink = False
        search.focus()
        self.app.theme_changed_signal.subscribe(self, lambda _: self.show_material())
        self.fill()

    def on_resize(self) -> None:
        self.call_after_refresh(self.show_material)

    def on_key_footer_resized(self) -> None:
        self.on_resize()

    # --- La lista ---

    def fill(self) -> None:
        """La lista con lo que coincide con la búsqueda, por familias."""
        text = self.query_one("#mat-search", Input).value.strip()
        message = self.query_one("#mat-message", Static)
        try:
            found = materials.browse(text)
        except ValueError as error:     # un filtro a medio escribir: se queda la lista de antes
            message.update(Text(str(error)))
            return
        self.where = text if re.search("[<>=]", text) else ""
        left = self.query_one("#mat-left")
        left.border_title = LIST_COUNT.format(len(found), self.total) if text else LIST_TITLE
        missing = materials.without_data(text) if self.where else 0
        left.border_subtitle = LIST_MISSING.format(missing) if missing else ""
        message.update(Text("" if found else NOTHING_FOUND.format(text)))
        message.display = not found
        tree = self.query_one("#mat-tree", Tree)
        tree.clear()
        families = {}
        for group in found:
            families.setdefault(group.family, []).append(group)
        first = None
        for family, groups in families.items():
            node = tree.root.add(Text(f"{family} ({len(groups)})"),
                                 expand=first is None or len(found) < FEW)
            for group in groups:
                name = Text(" · ".join(t for t in (group.alloy, group.temper) if t))
                leaf = node.add_leaf(name, group)
                first = first or leaf
        if first is not None:
            # La primera familia sale abierta: su primer material es la línea 1.
            self.call_after_refresh(tree.move_cursor_to_line, 1)
            self.choose(first.data)

    def on_input_changed(self, event: Input.Changed) -> None:
        event.stop()
        self.query_one("#mat-message").display = True
        self.fill()

    def on_tree_node_highlighted(self, event: Tree.NodeHighlighted) -> None:
        if event.node.data is not None and event.node.data is not self.group:
            self.choose(event.node.data)

    def choose(self, group) -> None:
        """Enseña un material, empezando por su variante habitual."""
        self.group = group
        self.index = next(i for i, row in enumerate(group.rows) if row is group.usual)
        self.show_material()

    # --- La ficha y los dibujos ---

    @property
    def row(self) -> dict:
        return self.group.rows[self.index]

    def views(self) -> list[str]:
        """Lo que se turna con Ctrl+T, según lo que quepa a la vez."""
        size = self.app.size
        plots = ASHBY if size.width >= BOTH_PLOTS else [ASHBY[0], CURVE, *ASHBY[1:]]
        return [CARD, *plots] if size.height < LOW else plots

    def show_material(self) -> None:
        if self.group is None:
            return
        views = self.views()
        view = views[self.view % len(views)]
        low = CARD in views
        both = self.app.size.width >= BOTH_PLOTS
        box = self.query_one("#mat-card")
        box.display = not low or view == CARD
        box.set_class(low, "alone")
        self.query_one("#mat-plots").display = view != CARD
        self.query_one("#mat-ashby").display = view not in (CARD, CURVE)
        self.query_one("#mat-curve").display = both and view != CARD or view == CURVE
        self.show_card()
        self.draw_plot("ashby")
        self.draw_plot("curve")

    def show_card(self) -> None:
        colors = text_colors(self.app)
        row = self.row
        m = materials.card(row)
        box = self.query_one("#mat-card")
        box.border_title = " · ".join(text for text in (m.alloy, m.temper) if text)
        values, about = value_rows(m), about_rows(m) + corrosion_rows(m)
        wide = box.size.width >= TWO_COLUMNS
        table = Table.grid(padding=(0, 2))
        if wide:
            count = max(len(values), len(about))
            for left, right in zip(values + [("", "")] * (count - len(values)),
                                   about + [("", "")] * (count - len(about))):
                table.add_row(Text(left[0], colors["dim"]), Text(left[1], colors["data"]),
                              Text(right[0], colors["dim"]), Text(right[1], colors["data"]))
        else:
            for label, text in values + about:
                table.add_row(Text(label, colors["dim"]), Text(text, colors["data"]))
        below = Text()
        below.append(VARIANT.format(self.index + 1, len(self.group.rows), variant_text(row)) + "\n",
                     colors["active"])
        below.append(SOURCE.format(m.reference), colors["dim"])
        for text in filter(None, [test_notes(row), *warnings([row]), *corrosion_notes(row)]):
            below.append("\n" + text, colors["dim"])
        self.query_one("#mat-data", Static).update(Group(table, below))

    def plot(self, which: str):
        """La gráfica «ashby» o «curve» de la variante que se ve; ValueError si faltan datos."""
        if which == "curve":
            return materials.stress_strain(self.row)
        view = self.views()[self.view % len(self.views())]
        return materials.highlight(self.row, view if view in ASHBY else ASHBY[0],
                                   self.where)

    def draw_plot(self, which: str) -> None:
        widget = self.query_one(f"#mat-{which}", PlotextPlot)
        if not widget.display:
            return
        widget.theme = plotext_theme(self.app)
        widget.plt.clear_figure()
        c = plot_colors(self.app)
        try:
            p = self.plot(which)
        except ValueError as error:
            widget.border_title = str(error)
        else:
            # El borde lleva el título: así el dibujo gana una línea.
            widget.border_title, p.title = p.title, ""
            palette = ([c["dim"], c["data"], c["active"]] if which == "ashby"
                       else [c["data"], c["active"]])
            draw(widget.plt, p, None, palette=palette, axes_color=c["active"],
                 background=c["background"])
        widget.refresh()

    # --- Teclas ---

    def action_move(self, direction: str) -> None:
        getattr(self.query_one("#mat-tree", Tree), f"action_cursor_{direction}")()

    def action_variant(self, step: int) -> None:
        if self.group is not None:
            self.index = (self.index + step) % len(self.group.rows)
            self.show_material()

    def action_filters(self) -> None:
        """El panel de filtros; su texto queda en el buscador."""
        def write(result) -> None:
            if result is not None:
                where, self.filters = result
                self.query_one("#mat-search", Input).value = where

        search = self.query_one("#mat-search", Input).value.strip()
        self.app.push_screen(MaterialFilters(self.filters if self.where == search else {}), write)

    def action_next_view(self) -> None:
        self.view = (self.view + 1) % len(self.views())
        self.show_material()
        self.call_after_refresh(self.show_material)     # con el tamaño nuevo

    def action_enlarge(self, which: str) -> None:
        """La gráfica a pantalla completa; allí, la tecla e la exporta."""
        if self.group is None:
            return
        if self.views()[self.view % len(self.views())] == CURVE:
            which = "curve"     # la que se está viendo
        try:
            self.app.push_screen(PlotScreen(self.plot(which), f"{which}.pdf"))
        except ValueError as error:
            self.notify(str(error), severity="warning")

    def action_more_data(self) -> None:
        next_page(self.query_one("#mat-card"))

    def action_send(self) -> None:
        """Enter: en una familia, la abre o la cierra; en un material, lo escribe en la Hoja."""
        node = self.query_one("#mat-tree", Tree).cursor_node
        if node is not None and node.data is None:
            node.toggle()
            return
        if self.group is None:
            return
        text, exact = materials.call(self.row)
        sheet = self.app.screen_stack[0].query_one("SheetTab")
        name = sheet.add_line("m", 1, text, SHEET_COMMENT)
        self.notify((SENT if exact else SENT_SIMILAR).format(name))

    def action_close(self) -> None:
        self.dismiss()
