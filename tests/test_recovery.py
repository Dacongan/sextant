"""No perder hojas: preguntas al salir, al abrir otra y al sobrescribir, y copias de recuperación."""

import asyncio
import json
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from conftest import HOME, wait_until
from textual import events
from textual.widgets import Input, TextArea

from sextant import config, recovery
from sextant.sheet import read_sheet
from sextant.tui import sheet_tab
from sextant.tui.app import SextantApp
from sextant.tui.dialogs import Dialog

SIZE = (120, 40)


def run(test):
    asyncio.run(test())


@pytest.fixture
def quick(monkeypatch):
    """La copia se guarda enseguida, para no esperar 2 s en cada test."""
    monkeypatch.setattr(sheet_tab, "COPY_DELAY", 0.05)


def status(app) -> str:
    return str(app.query_one("#sheet-status").render())


def dialog_text(app) -> str:
    return str(app.screen.query_one("#dialog-text").render())


def files(pattern: str) -> list[Path]:
    return sorted(recovery.folder().glob(pattern))


async def asked(pilot, app) -> None:
    await wait_until(pilot, lambda: isinstance(app.screen, Dialog) and app.screen.focused)


async def answer(pilot, app, key: str) -> None:
    """Pulsa un botón de la pregunta y espera a que se cierre."""
    await asked(pilot, app)
    dialog = app.screen
    dialog.query_one(f"#{key}").press()
    await wait_until(pilot, lambda: app.screen is not dialog)
    await pilot.pause()


def leave_copy(text: str, path: Path | None = None, saved: str = "") -> None:
    """Lo que deja una ventana que se cierra de golpe."""
    lock = recovery.new_lock()
    recovery.write_copy(lock, path, text, saved)
    recovery.release(lock)
    now = time.time()
    while time.time() == now:   # en Windows el reloj va a saltos de 16 ms: que no empate con la siguiente
        time.sleep(0.001)


# --- Configuración de los tests ---

def test_tests_never_use_the_real_home():
    assert Path.home() == Path(HOME.name)
    code = "from sextant import recovery; print(recovery.folder())"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert Path(HOME.name) in Path(out.stdout.strip()).parents


# --- Salir con cambios ---

async def quit_from_sheet(pilot, app):
    await pilot.press("ctrl+q")


async def quit_from_tool(pilot, app):
    app.open_tool("elements")
    await pilot.pause(0.2)
    await pilot.press("ctrl+q")


async def quit_from_palette(pilot, app):
    await pilot.press("ctrl+p")
    await pilot.pause(0.2)
    await pilot.press(*"Salir")
    results = app.screen.query_one("CommandList")
    await wait_until(pilot, lambda: results.option_count and "Salir" in str(
        results.get_option_at_index(0).prompt))
    await pilot.press("down", "enter")


@pytest.mark.parametrize("leave", [quit_from_sheet, quit_from_tool, quit_from_palette])
def test_quit_with_changes_asks(leave, tmp_path, quick):
    async def test():
        path = tmp_path / "a.sx"
        for choice in ("cancel", "discard", "save"):
            path.write_text("a = 1\n", encoding="utf-8")
            app = SextantApp(path=str(path))
            async with app.run_test(size=SIZE) as pilot:
                await pilot.press("5")
                await wait_until(pilot, lambda: files("*.json"))
                await leave(pilot, app)
                await answer(pilot, app, choice)
                await wait_until(pilot, lambda: app._exit == (choice != "cancel"))
                assert read_sheet(path)[0] == ("5a = 1\n" if choice == "save" else "a = 1\n")
                if choice == "cancel":
                    assert app.query_one(TextArea).text == "5a = 1\n" and files("*.json")
                    app.query_one("SheetTab").drop_copy()
                assert not files("*")   # al guardar o descartar no queda copia

    run(test)


def test_quit_without_changes_does_not_ask():
    async def test():
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            await pilot.press("5", "backspace", "ctrl+q")
            await pilot.pause()
            assert app._exit and not isinstance(app.screen, Dialog)

    run(test)


def test_dialog_with_the_keyboard():
    async def test():
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            await pilot.press("5", "ctrl+q")
            await asked(pilot, app)
            assert app.screen.focused.id == "save"
            await pilot.press("ctrl+p", "ctrl+q")   # primero se contesta la pregunta
            assert isinstance(app.screen, Dialog) and not app._exit
            await pilot.press("escape")
            await pilot.pause()
            assert not isinstance(app.screen, Dialog) and not app._exit
            await pilot.press("ctrl+q")
            await asked(pilot, app)
            await pilot.press("right", "enter")     # Salir sin guardar
            await wait_until(pilot, lambda: app._exit)

    run(test)


def test_quit_and_save_a_sheet_without_name(tmp_path):
    async def test():
        path = tmp_path / "nueva.sx"
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            box = app.query_one("#sheet-file", Input)
            await pilot.press("5", "ctrl+q")
            await answer(pilot, app, "save")
            await wait_until(pilot, lambda: box.has_focus)
            await pilot.press("escape")             # se arrepiente: ya no se está saliendo
            await pilot.press("ctrl+s")
            box.value = str(path)
            await pilot.press("enter")
            await wait_until(pilot, path.exists)
            assert not app._exit

            app.query_one("SheetTab").path = None
            await pilot.press("6", "ctrl+q")
            await answer(pilot, app, "save")
            await wait_until(pilot, lambda: box.has_focus)
            box.value = str(tmp_path / "otra")
            await pilot.press("enter")
            await wait_until(pilot, lambda: app._exit)
            assert read_sheet(tmp_path / "otra.sx")[0] == "56\n"

    run(test)


def test_failed_save_does_not_quit(tmp_path, quick):
    async def test():
        app = SextantApp(path=str(tmp_path / "no-existe" / "a.sx"))
        async with app.run_test(size=SIZE) as pilot:
            await pilot.press("5")
            await wait_until(pilot, lambda: files("*.json"))
            app.open_tool("elements")
            await pilot.press("ctrl+q")
            await answer(pilot, app, "save")
            await wait_until(pilot, lambda: "No se pudo guardar" in status(app))
            assert not app._exit and app.screen is app.default_screen   # el aviso se ve
            assert app.query_one(TextArea).text == "5" and files("*.json")
            # Guardar después, con la carpeta ya creada, no cierra la app.
            (tmp_path / "no-existe").mkdir()
            await pilot.press("ctrl+s")
            await wait_until(pilot, (tmp_path / "no-existe" / "a.sx").exists)
            assert not app._exit

    run(test)


# --- Abrir otra hoja y sobrescribir ---

def test_open_another_sheet_with_changes_asks(tmp_path, quick):
    async def test():
        mine, other = tmp_path / "mia.sx", tmp_path / "otra.sx"
        other.write_text("b = 2\n", encoding="utf-8")
        for choice in ("cancel", "discard", "save"):
            mine.write_text("a = 1\n", encoding="utf-8")
            app = SextantApp(path=str(mine))
            async with app.run_test(size=SIZE) as pilot:
                tab = app.query_one("SheetTab")
                await pilot.press("5")
                await wait_until(pilot, lambda: files("*.json"))
                await pilot.press("ctrl+o")
                app.query_one("#sheet-file", Input).value = str(other)
                await pilot.press("enter")
                await answer(pilot, app, choice)
                if choice == "cancel":
                    assert tab.path == mine and tab.editor.text == "5a = 1\n"
                    tab.drop_copy()
                else:
                    await wait_until(pilot, lambda: tab.path == other)
                    assert tab.editor.text == "b = 2\n" and not tab.changed
                assert not files("*")
                assert read_sheet(mine)[0] == ("5a = 1\n" if choice == "save" else "a = 1\n")

    run(test)


def test_failed_open_keeps_the_changes(tmp_path, quick):
    async def test():
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            await pilot.press("5")
            await wait_until(pilot, lambda: files("*.json"))
            await pilot.press("ctrl+o")
            app.query_one("#sheet-file", Input).value = str(tmp_path / "no-existe.sx")
            await pilot.press("enter")
            await answer(pilot, app, "discard")
            assert "No se pudo abrir" in status(app)
            assert app.query_one(TextArea).text == "5" and files("*.json")

    run(test)


def test_save_as_does_not_overwrite_without_asking(tmp_path):
    async def test():
        path = tmp_path / "hoja.sx"
        path.write_text("importante = 1\n", encoding="utf-8")
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            box = app.query_one("#sheet-file", Input)
            await pilot.press("5", "ctrl+s")
            box.value = str(tmp_path / "hoja")   # sin extensión: es el mismo archivo
            await pilot.press("enter")
            await asked(pilot, app)
            assert app.screen.focused.id == "cancel"   # Enter sin mirar no pisa nada
            await pilot.press("enter")
            await pilot.pause()
            assert path.read_text(encoding="utf-8") == "importante = 1\n" and box.has_class("visible")
            box.focus()
            await pilot.press("enter")
            await answer(pilot, app, "overwrite")
            assert read_sheet(path)[0] == "5\n"
            await pilot.press("6", "ctrl+s")           # su propio archivo: no pregunta
            await pilot.pause()
            assert read_sheet(path)[0] == "56\n"

    run(test)


# --- Copias: las funciones ---

def test_copy_of_an_open_window_is_not_offered(tmp_path):
    lock = recovery.new_lock()
    inode = Path(lock.name).stat().st_ino
    for i in range(5):     # cada copia sustituye a la anterior, y el bloqueo sigue
        recovery.write_copy(lock, tmp_path / "a.sx", f"a = {i}", "")
        assert recovery.find_copies() == []
    assert Path(lock.name).stat().st_ino == inode   # el .lock es siempre el mismo archivo
    recovery.release(lock)     # la ventana se cierra
    [(claimed, copy)] = recovery.find_copies()
    assert copy.text == "a = 4" and copy.path == tmp_path / "a.sx"
    assert recovery.find_copies() == []    # ya la ofrece otra ventana
    recovery.delete_copy(claimed)
    assert not files("*")


def test_only_the_copies_of_the_open_file(tmp_path):
    a, b = tmp_path / "a.sx", tmp_path / "b.sx"
    b.write_text("b = 1\n", encoding="utf-8")
    leave_copy("a = 2", a)
    leave_copy("b = 2", b, "b = 1\n")
    leave_copy("c = 2")
    [(lock, copy)] = recovery.find_copies(b)
    assert copy.text == "b = 2"
    recovery.release(lock)
    found = recovery.find_copies()
    assert [copy.text for _, copy in found] == ["c = 2", "b = 2", "a = 2"]   # la última, primero
    for lock, _ in found:
        recovery.release(lock)


def test_relative_path_is_the_same_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    leave_copy("a = 2", Path("nueva.sx"))
    [(lock, copy)] = recovery.find_copies(tmp_path / "nueva.sx")
    assert copy.path.is_absolute()     # se recupera desde cualquier carpeta
    recovery.release(lock)


@pytest.mark.parametrize("content", ["", "{", "[]", '{"path": null}', '{"path": 3}'])
def test_damaged_copy_is_ignored(content):
    leave_copy("a = 1")
    files("*.json")[0].write_text(content, encoding="utf-8")
    assert recovery.find_copies() == []
    assert files("*.json")     # no se borra: quizá se pueda rescatar a mano


def test_copy_equal_to_the_file_is_deleted(tmp_path):
    path = tmp_path / "a.sx"
    path.write_text("a = 1\n", encoding="utf-8")
    leave_copy("a = 1", path, "a = 0\n")    # se guardó, pero no dio tiempo a borrar la copia
    assert recovery.find_copies() == [] and not files("*")


def test_warning_if_the_file_changed(tmp_path):
    path = tmp_path / "a.sx"
    path.write_text("a = 1\n", encoding="utf-8")
    copy = recovery.Copy(path, "a = 2", "a = 1", 1, time.time())
    assert recovery.file_warning(copy) is None      # el salto de línea del final no cuenta
    path.touch()
    assert recovery.file_warning(copy) is None      # otra fecha, mismo contenido
    path.write_text("a = 3\n", encoding="utf-8")
    assert "ha cambiado" in recovery.file_warning(copy)
    path.write_bytes(b"\xff\xfe\x00")
    assert "ha cambiado" in recovery.file_warning(copy)
    path.unlink()
    assert "ya no existe" in recovery.file_warning(copy)
    assert recovery.file_warning(copy._replace(saved="")) is None   # nunca llegó a existir
    assert recovery.file_warning(copy._replace(path=None)) is None


# --- Copias: la Hoja ---

def test_copy_is_written_and_deleted(tmp_path, quick):
    async def test():
        path = tmp_path / "a.sx"
        app = SextantApp(path=str(path))
        async with app.run_test(size=SIZE) as pilot:
            assert not recovery.folder().exists()   # sin cambios no se crea nada
            await pilot.press(*"5 º")
            await wait_until(pilot, lambda: files("*.json") and json.loads(
                files("*.json")[0].read_text(encoding="utf-8"))["text"] == "5 º")
            await pilot.press("ctrl+s")
            await wait_until(pilot, lambda: not files("*"))
            await pilot.press("6")
            await wait_until(pilot, lambda: files("*.json"))
            await pilot.press("backspace")          # vuelve a lo guardado: no hay nada que copiar
            await wait_until(pilot, lambda: not files("*"))

    run(test)


def test_copy_while_typing_without_a_pause(monkeypatch):
    monkeypatch.setattr(sheet_tab, "COPY_DELAY", 60)
    monkeypatch.setattr(sheet_tab, "COPY_MAX_DELAY", 0.5)

    async def test():
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            start = time.monotonic()
            while not files("*.json"):
                await pilot.press("1")
                assert time.monotonic() - start < 20
            assert time.monotonic() - start >= 0.4    # ni en cada tecla

    run(test)


def test_delays():
    assert (sheet_tab.COPY_DELAY, sheet_tab.COPY_MAX_DELAY) == (2, 15)


def test_copy_that_cannot_be_written_only_warns(tmp_path, quick):
    async def test():
        config.CONFIG.parent.mkdir(parents=True)
        recovery.folder().write_text("aquí no cabe una carpeta", encoding="utf-8")
        path = tmp_path / "a.sx"
        app = SextantApp(path=str(path))
        async with app.run_test(size=SIZE) as pilot:
            await pilot.press("5")
            await wait_until(pilot, lambda: "sin copia de recuperación" in status(app))
            await pilot.press("6")                    # se sigue escribiendo, con el aviso a la vista
            assert "sin copia de recuperación" in status(app)
            await pilot.press("ctrl+s")
            assert read_sheet(path)[0] == "56\n"
            await pilot.press("left")
            app.query_one("SheetTab").show_status()
            assert "sin copia de recuperación" not in status(app)   # guardada: ya no hace falta
            recovery.folder().unlink()                # arreglado: el aviso se va solo
            await pilot.press("7")
            await wait_until(pilot, lambda: files("*.json"))
            assert "sin copia de recuperación" not in status(app)

    run(test)


# --- Recuperar al abrir ---

def test_recover(tmp_path, quick):
    async def test():
        path = tmp_path / "a.sx"
        path.write_text("a = 1\n", encoding="utf-8")
        leave_copy("a = 1 [bar]\nb = 2", path, "a = 1\n")
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            tab = app.query_one("SheetTab")
            await asked(pilot, app)
            text = dialog_text(app)
            assert str(path)[:30] in text and "a = 1 [bar]" in text and "ha cambiado" not in text
            assert recovery.find_copies() == []       # otra ventana no la ofrece a la vez
            await answer(pilot, app, "recover")
            await wait_until(pilot, lambda: tab.editor.text == "a = 1 [bar]\nb = 2")
            assert tab.path == path and "●" in status(app)
            assert read_sheet(path)[0] == "a = 1\n"    # el original no cambia hasta guardar
            assert files("*.json")                    # y la copia sigue hasta entonces
            await pilot.press("ctrl+s")
            await wait_until(pilot, lambda: not files("*"))
            assert read_sheet(path)[0] == "a = 1 [bar]\nb = 2\n"

    run(test)


def test_recover_warns_if_the_file_changed(tmp_path):
    async def test():
        path = tmp_path / "a.sx"
        path.write_text("a = 1\n", encoding="utf-8")
        leave_copy("a = 2", path, "a = 1\n")
        path.write_text("a = 3\n", encoding="utf-8")
        app = SextantApp(path=str(path))
        async with app.run_test(size=SIZE) as pilot:
            await asked(pilot, app)
            assert "ha cambiado después de esta copia" in " ".join(dialog_text(app).split())

    run(test)


def test_buttons_fit_in_a_small_terminal(tmp_path):
    async def test():
        path = tmp_path / "a.sx"
        path.write_text("a = 1\n", encoding="utf-8")
        leave_copy("otra = 1")
        leave_copy("\n".join(f"a{i} = {i} [bar]" for i in range(30)), path, "a = 0")
        app = SextantApp()
        async with app.run_test(size=(60, 20)) as pilot:
            await asked(pilot, app)
            for button in app.screen.query("Button"):
                assert button.region.height and app.screen.region.contains_region(button.region)
                assert button.parent.parent.region.contains_region(button.region)

    run(test)


def test_discard_and_not_now():
    async def test():
        for text in ("a = 1", "b = 1", "c = 1"):
            leave_copy(text)
        app = SextantApp("elements")     # también si se abre una herramienta
        async with app.run_test(size=SIZE) as pilot:
            await asked(pilot, app)
            assert "c = 1" in dialog_text(app) and "por ver: 2" in dialog_text(app)
            await answer(pilot, app, "discard")
            await asked(pilot, app)
            assert "b = 1" in dialog_text(app)
            await answer(pilot, app, "later")
            await asked(pilot, app)
            assert "a = 1" in dialog_text(app) and "por ver" not in dialog_text(app)
            await answer(pilot, app, "recover")
            await wait_until(pilot, lambda: app.query_one(TextArea).text == "a = 1")
            assert app.screen is app.default_screen
            [(lock, copy)] = recovery.find_copies()    # la de «Ahora no» sigue ahí
            assert copy.text == "b = 1"
            recovery.release(lock)

    run(test)


def test_open_a_file_offers_only_its_copy(tmp_path):
    async def test():
        path = tmp_path / "b.sx"
        path.write_text("b = 1\n", encoding="utf-8")
        leave_copy("a = 2", tmp_path / "a.sx")
        app = SextantApp(path=str(path))
        async with app.run_test(size=SIZE) as pilot:
            await pilot.pause(0.2)
            assert not isinstance(app.screen, Dialog)
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            await asked(pilot, app)
            assert "a = 2" in dialog_text(app)

    run(test)


# --- Dos ventanas de verdad ---

WINDOW = """
import asyncio, sys
from sextant.tui import sheet_tab
from sextant.tui.app import SextantApp

sheet_tab.COPY_DELAY = 0.05

async def main():
    app = SextantApp(path=sys.argv[1])
    async with app.run_test(size=(120, 40)) as pilot:
        while True:
            await pilot.press("1")
            await pilot.pause(0.3)

asyncio.run(main())
"""


def test_window_killed_and_recovered(tmp_path, monkeypatch):
    """Una ventana en otro proceso guarda varias copias; mientras vive, esta no las ofrece."""
    # El otro proceso usa la carpeta de usuario temporal: aquí se mira en la misma.
    monkeypatch.setattr(config, "CONFIG", Path(HOME.name) / ".config" / "sextant" / "config.json")
    path = tmp_path / "a.sx"
    window = subprocess.Popen([sys.executable, "-c", WINDOW, str(path)])
    try:
        copies = set()
        start = time.monotonic()
        while len(copies) < 4:
            assert window.poll() is None and time.monotonic() - start < 60
            copies |= {file.stat().st_mtime_ns for file in files("*.json")}
            time.sleep(0.05)
        assert recovery.find_copies() == []
    finally:
        window.kill()     # se cierra de golpe
        window.wait()

    async def test():
        app = SextantApp(path=str(path))
        async with app.run_test(size=SIZE) as pilot:
            await answer(pilot, app, "recover")
            await wait_until(pilot, lambda: app.query_one(TextArea).text.startswith("111"))
            await pilot.press("ctrl+s")
            await wait_until(pilot, lambda: not files("*"))
            assert read_sheet(path)[0].startswith("111")

    run(test)


@pytest.mark.parametrize("leave", [lambda app: app.exit(), lambda app: None])
def test_a_calculation_that_ends_while_closing_is_ignored(leave, monkeypatch):
    """Su resultado puede llegar cuando la Hoja ya no tiene dónde enseñarlo: no es un error."""
    gone, coming = threading.Event(), threading.Event()

    async def test():
        app = SextantApp()
        async with app.run_test(size=SIZE) as pilot:
            sheet, call = app.query_one("SheetTab"), app.call_from_thread
            dispatch = sheet._dispatch_message

            def late_call(*args):
                """El resultado va hacia la Hoja, y llega cuando ya no están sus paneles."""
                coming.set()
                gone.wait(10)
                return call(*args)

            async def dispatch_message(message):
                if isinstance(message, events.Unmount):     # sin paneles, y con el cálculo aún sin cancelar
                    gone.set()
                    await asyncio.sleep(0.2)
                await dispatch(message)

            monkeypatch.setattr(app, "call_from_thread", late_call)
            monkeypatch.setattr(sheet, "_dispatch_message", dispatch_message)
            await pilot.press("5")
            await wait_until(pilot, coming.is_set)
            sheet.drop_copy()
            leave(app)
    run(test)
