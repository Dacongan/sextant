"""Preferencias del usuario (tema e idioma), en ~/.config/sextant/config.json."""

import json
from pathlib import Path

CONFIG = Path.home() / ".config" / "sextant" / "config.json"


def load_config() -> dict:
    """Las preferencias guardadas; {} si el archivo falta o está mal."""
    try:
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return config if isinstance(config, dict) else {}


def save_config(key: str, value: str) -> None:
    """Guarda una preferencia, sin tocar las demás."""
    config = {**load_config(), key: value}
    try:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass   # sin permiso para escribir: vale solo para esta sesión
