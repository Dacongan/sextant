import pytest

from sextant.tui import theme


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    """Ningún test lee ni escribe la configuración real (~/.config/sextant)."""
    path = tmp_path / "config" / "sextant" / "config.json"
    monkeypatch.setattr(theme, "CONFIG", path)
    return path
