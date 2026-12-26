"""Un pie de teclas que no se corta: pasa al renglón siguiente, y cada una se puede pulsar con el ratón.

KeyBar enseña las teclas que se le den. KeyFooter es el pie de una pantalla: las saca de sus BINDINGS,
ocupa un renglón o, si no caben, dos, y pone la firma solo donde sobra sitio.
"""

from rich.cells import cell_len
from rich.style import Style
from rich.text import Text
from textual.message import Message
from textual.widgets import Static

from sextant.tui.theme import text_colors

Key = tuple[str, str, str]        # (tecla, qué hace, acción de Textual): ("g", "Girar", "screen.rotate")
GAP = 2                           # espacios entre dos teclas


class KeyBar(Static, can_focus=False):
    DEFAULT_CSS = "KeyBar { height: 2; padding: 0 1; }"

    def __init__(self, **options) -> None:
        super().__init__(**options)
        self.keys: list[Key] = []

    def show(self, keys: list[Key]) -> None:
        """Cambia las teclas, si son otras."""
        if keys != self.keys:
            self.keys = keys
            self.lay_out()

    def rows(self, keys: list[Key]) -> list[list[Key]]:
        """Reparte las teclas en renglones, sin partir ninguna."""
        rows, used = [[]], 0
        for key in keys:
            width = cell_len(" ".join(filter(None, key[:2])))
            if used and used + GAP + width > self.size.width:
                rows.append([])
                used = 0
            rows[-1].append(key)
            used += width + (GAP if used else 0)
        return rows

    def text(self, rows: list[list[Key]]) -> Text:
        """Los renglones, con cada tecla en su color y la acción que hace al pulsarla con el ratón."""
        text, color = Text(no_wrap=True), text_colors(self.app)["active"]
        for y, row in enumerate(rows):
            text.append("\n" if y else "")
            for x, (key, label, action) in enumerate(row):
                meta = Style(meta={"action": action})
                text.append(" " * GAP if x else "")
                text.append(key, meta + Style(color=color, bold=True))
                text.append(" " if key and label else "", meta)
                text.append(label, meta)
        return text

    def lay_out(self) -> None:
        self.update(self.text(self.rows(self.keys)), layout=False)

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.lay_out())

    def on_resize(self) -> None:
        self.lay_out()

    async def on_click(self, event) -> None:
        action = event.style.meta.get("action")
        if action:
            event.stop()
            await self.app.run_action(action, self.screen)


class KeyFooter(KeyBar):
    DEFAULT_CSS = """
    KeyFooter { dock: bottom; height: 1; color: $footer-description-foreground; background: $footer-background; }
    """
    MAX_ROWS = 2

    class Resized(Message):
        """El pie ha cambiado de alto: lo que se dibuja a medida tiene que volver a dibujarse."""

    def __init__(self, less_used: tuple[str, ...] = (), notes: tuple[str, ...] = (), **options) -> None:
        """`less_used`: acciones que se quitan, por orden, si no caben todas. `notes`: qué se escribe a la derecha.

        De `notes` se pone la primera que quepa. Lo que no sale en el pie está en Ctrl+P → Teclas.
        """
        super().__init__(**options)
        self.less_used, self.notes = less_used, notes
        self.shape = (0, 0)               # el ancho y los renglones que tiene

    def on_mount(self) -> None:
        self.screen.bindings_updated_signal.subscribe(self, self.bindings_changed)

    def on_unmount(self) -> None:
        self.screen.bindings_updated_signal.unsubscribe(self)

    def bindings_changed(self, screen) -> None:
        if self.is_attached and screen is self.screen and self.app.app_focus:
            self.call_after_refresh(self.read_keys)

    def read_keys(self) -> None:
        """Las teclas que valen ahora, según dónde esté el foco. La de las herramientas, la última."""
        if not self.is_attached:
            return
        shown, last = {}, []
        for _, binding, enabled, _ in self.screen.active_bindings.values():
            key = (self.app.get_key_display(binding), binding.description, f"app.simulate_key({binding.key!r})")
            if binding.action == "command_palette":
                last = [key]
            elif binding.show and enabled:
                shown.setdefault(binding.action, key)
        self.actions = dict(zip(shown.values(), shown))
        self.show([*shown.values(), *last])

    def lay_out(self) -> None:
        width = self.size.width
        if not width or not self.keys:
            return
        keys, rows = self.keys, self.rows(self.keys)
        for action in self.less_used:
            if len(rows) <= self.MAX_ROWS:
                break
            keys = [key for key in keys if self.actions.get(key) != action]
            rows = self.rows(keys)
        text = self.text(rows)
        room = width - cell_len(text.plain.rpartition("\n")[2])
        for note in self.notes:
            if cell_len(note) + GAP <= room:
                text.append(note.rjust(room), text_colors(self.app)["dim"])
                break
        # Si con el foco en otro sitio hay menos teclas, no se encoge: el resto de la pantalla no salta.
        count = max(len(rows), self.shape[1] if width == self.shape[0] else 0)
        if self.shape != (width, count):
            self.shape = width, count
            if self.styles.height.value != count:
                self.styles.height = count
                self.call_after_refresh(self.post_message, self.Resized())
        self.update(text, layout=False)
