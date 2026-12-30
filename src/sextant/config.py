"""Preferencias del usuario (tema, idioma, cifras de la incertidumbre y coma decimal), en ~/.config/sextant/config.json."""

import json
from functools import lru_cache
from pathlib import Path

CONFIG = Path.home() / ".config" / "sextant" / "config.json"


def load_config() -> dict:
    """Las preferencias guardadas; {} si el archivo falta o está mal."""
    try:
        config = json.loads(CONFIG.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return config if isinstance(config, dict) else {}


def save_config(key: str, value) -> None:
    """Guarda una preferencia, sin tocar las demás."""
    config = {**load_config(), key: value}
    try:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass   # sin permiso para escribir: vale solo para esta sesión


@lru_cache(maxsize=1)
def _digits(path: Path) -> int:
    return 2 if load_config().get("digits") == 2 else 1


def uncertainty_digits() -> int:
    """Las cifras con que se enseña una incertidumbre: 1, o 2 si se ha elegido con Ctrl+P."""
    return _digits(CONFIG)


def save_digits(digits: int) -> None:
    """Guarda las cifras de la incertidumbre, que valen desde ese momento."""
    save_config("digits", digits)
    _digits.cache_clear()


def decimal_mark() -> str:
    """La coma o el punto de los decimales en las gráficas exportadas: punto, si no se ha elegido coma con Ctrl+P."""
    return "," if load_config().get("decimal") == "," else "."
