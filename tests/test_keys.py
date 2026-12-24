"""Todo se tiene que poder hacer en el teclado de un Mac, sin la tecla fn."""

import importlib
import pkgutil

from textual.binding import Binding

import sextant.tui

NEEDS_FN = {*(f"f{n}" for n in range(1, 25)), "pageup", "pagedown", "home", "end", "insert", "delete"}


def own_classes():
    for info in pkgutil.iter_modules(sextant.tui.__path__):
        module = importlib.import_module(f"sextant.tui.{info.name}")
        for value in vars(module).values():
            if isinstance(value, type) and value.__module__ == module.__name__:
                yield value


def test_no_action_depends_on_the_fn_key():
    checked = 0
    for cls in own_classes():
        bindings = [b if isinstance(b, Binding) else Binding(*b)
                    for b in vars(cls).get("BINDINGS", [])]
        names = {b.action.split("(")[0] for b in bindings
                 if not set(b.key.split(",")) <= NEEDS_FN}
        for b in bindings:
            if set(b.key.split(",")) & NEEDS_FN:
                checked += 1
                assert not b.show, f"{cls.__name__}: {b.key} sale en el pie"
                assert b.action in names or b.action.startswith("scroll_data"), (
                    f"{cls.__name__}: {b.action} solo se puede con {b.key}")
    assert checked >= 5
