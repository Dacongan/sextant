import os

import pytest

os.environ["SEXTANT_LANG"] = "es"   # los tests comprueban los textos en español

from sextant import config   # noqa: E402


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    """Ningún test lee ni escribe la configuración real (~/.config/sextant)."""
    path = tmp_path / "config" / "sextant" / "config.json"
    monkeypatch.setattr(config, "CONFIG", path)
    return path


async def wait_until(pilot, condition, tries: int = 100) -> None:
    """Espera a que la pantalla llegue a un estado; en un equipo lento tarda más de un refresco."""
    for _ in range(tries):
        if condition():
            return
        await pilot.pause(0.05)
    raise AssertionError("la pantalla no ha llegado al estado esperado")
