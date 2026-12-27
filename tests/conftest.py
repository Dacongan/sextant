import os
import tempfile
import time

import pytest

os.environ["SEXTANT_LANG"] = "es"   # los tests comprueban los textos en español

# Carpeta de usuario temporal para toda la sesión, también para los procesos que abren los tests:
# ninguno lee ni escribe la configuración, las copias de recuperación ni los materiales reales.
HOME = tempfile.TemporaryDirectory(prefix="sextant-tests-", ignore_cleanup_errors=True)
os.environ["HOME"] = os.environ["USERPROFILE"] = HOME.name

from sextant import config   # noqa: E402
from sextant.tui import faults   # noqa: E402

faults.RERAISE = True   # un fallo que en la app sale como un mensaje, aquí es un error


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    """Cada test tiene su propia configuración, vacía al empezar."""
    path = tmp_path / "config" / "sextant" / "config.json"
    monkeypatch.setattr(config, "CONFIG", path)
    return path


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
    """Espera a que el casco esté dibujado a la medida de su hueco, sin otro dibujo pedido."""
    screen = pilot.app.screen
    canvas = screen.query_one("ShipCanvas")

    def ready() -> bool:
        hidden = canvas.cells is None or not canvas.region.area      # se ve otra cosa, o no hay casco
        return not screen.waiting and (hidden or canvas.cells.chars.shape == (canvas.size.height, canvas.size.width))

    await wait_until(pilot, ready)
