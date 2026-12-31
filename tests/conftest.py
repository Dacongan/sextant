import os
import re
import tempfile
import time

import pytest

os.environ["SEXTANT_LANG"] = "es"   # los tests comprueban los textos en español

# Carpeta de usuario temporal para toda la sesión, también para los procesos que abren los tests:
# ninguno lee ni escribe la configuración, las copias de recuperación ni los materiales reales.
HOME = tempfile.TemporaryDirectory(prefix="sextant-tests-", ignore_cleanup_errors=True)
os.environ["HOME"] = os.environ["USERPROFILE"] = HOME.name

from sextant import config, recovery   # noqa: E402
from sextant.tui import faults   # noqa: E402

faults.RERAISE = True   # un fallo que en la app sale como un mensaje, aquí es un error


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    """Cada test tiene su propia configuración, vacía al empezar."""
    path = tmp_path / "config" / "sextant" / "config.json"
    monkeypatch.setattr(config, "CONFIG", path)
    return path


@pytest.fixture(autouse=True)
def closed_locks(monkeypatch):
    """Al acabar cada test se cierran los .lock de sus ventanas, como hace el sistema cuando una se cierra de golpe.

    Si no, Python los cierra cuando le toca, con un aviso que puede caer en otro test y hacerlo fallar.
    """
    take, opened = recovery.take_lock, []

    def take_lock(path):
        lock = take(path)
        if lock is not None:
            opened.append(lock)
        return lock

    monkeypatch.setattr(recovery, "take_lock", take_lock)
    yield
    for lock in opened:
        lock.close()


async def wait_until(pilot, condition, seconds: float = 30, seen=None) -> None:
    """Espera a que la pantalla llegue a un estado; en un equipo lento tarda más de un refresco.

    Si no llega en `seconds`, falla. `seen()` da lo que se ve entonces, para el mensaje.
    """
    end = time.monotonic() + seconds
    while not condition():
        if time.monotonic() > end:
            raise AssertionError(f"la pantalla no ha llegado al estado esperado en {seconds} s"
                                 + (f". Se ve: {seen()}" if seen else ""))
        await pilot.pause(0.05)


async def wait_dialog(pilot) -> None:
    """Espera a que haya una pregunta en pantalla con sus botones ya puestos: la pantalla llega antes que ellos."""
    from sextant.tui.dialogs import Dialog

    def ready() -> bool:
        screen = pilot.app.screen
        return (isinstance(screen, Dialog) and screen.focused is not None
                and len(screen.query("Button")) == len(screen.choices)
                and all(button.region.area for button in screen.query("Button")))

    await wait_until(pilot, ready)


async def wait_drawing(pilot) -> None:
    """Espera a que el casco esté dibujado a la medida de su hueco, sin otro dibujo pedido.

    Al abrir se dibuja antes de que haya hueco, y otra vez cuando el pie coge su alto: tiene que seguir igual un rato.
    """
    screen = pilot.app.screen
    canvas = screen.query_one("ShipCanvas")
    sizes = []

    def ready() -> bool:
        size = (canvas.size.height, canvas.size.width)
        hidden = canvas.cells is None or not canvas.display      # no hay casco, o se ve otra cosa
        drawn = hidden or (all(size) and canvas.cells.chars.shape == size)
        sizes.append(size if drawn and not screen.waiting else None)
        return len(sizes) >= 3 and sizes[-1] is not None and len(set(sizes[-3:])) == 1

    await wait_until(pilot, ready)


# --- Los tests que compilan con LaTeX (el trabajo «LaTeX» de la CI) ---

def pytest_addoption(parser):
    parser.addoption("--no-skip", action="store_true", help="un test que se salta es un fallo")


def pytest_configure(config):
    config.addinivalue_line("markers", "latex: compila con LaTeX; lo llevan solos los que se saltan si no está instalado")


def pytest_collection_modifyitems(items):
    for item in items:
        if any(re.search("LaTeX|poppler", mark.kwargs.get("reason", "")) for mark in item.iter_markers("skipif")):
            item.add_marker("latex")


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.skipped and item.config.getoption("--no-skip"):
        report.outcome, report.longrepr = "failed", f"{item.nodeid} se ha saltado: {call.excinfo.value}"
    return report
