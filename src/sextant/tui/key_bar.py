"""Un pie de teclas que no se corta: pasa al renglón siguiente, y cada una se puede pulsar con el ratón."""

from rich.cells import cell_len
from rich.style import Style
from rich.text import Text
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

    def lay_out(self) -> None:
        """Reparte las teclas en renglones, sin partir ninguna."""
        text, used, color = Text(no_wrap=True), 0, text_colors(self.app)["active"]
        for key, label, action in self.keys:
            width = cell_len(f"{key} {label}".strip())
            if used and used + GAP + width > self.size.width:
                text.append("\n")
                used = 0
            elif used:
                text.append(" " * GAP)
                used += GAP
            meta = Style(meta={"action": action})
            if key:
                text.append(key, meta + Style(color=color, bold=True))
            if key and label:
                text.append(" ", meta)
            text.append(label, meta)
            used += width
        self.update(text, layout=False)

    def on_mount(self) -> None:
        self.app.theme_changed_signal.subscribe(self, lambda _: self.lay_out())

    def on_resize(self) -> None:
        self.lay_out()

    async def on_click(self, event) -> None:
        action = event.style.meta.get("action")
        if action:
            event.stop()
            await self.app.run_action(action, self.screen)
