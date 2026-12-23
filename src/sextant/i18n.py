"""Idioma de Sextant: español o inglés.

En el código, cada texto que ve el usuario se escribe en español dentro de tr(...):

    raise ValueError(tr("Falta el valor de {}", name))

Su traducción al inglés va en english.py, y un test avisa si falta alguna. El idioma se
elige una sola vez, al arrancar: cambiarlo con Ctrl+P vale desde la próxima vez que se abre.
"""

import locale
import os
import sys
from functools import cache

from sextant.config import load_config, save_config

LANGUAGES = {"es": "Español", "en": "English"}


def _from_arguments(args: list[str]) -> str | None:
    """El idioma de `--lang en` o `--lang=en`, que hace falta antes de que Typer lea nada."""
    for i, arg in enumerate(args):
        if arg == "--lang" and i + 1 < len(args):
            return args[i + 1]
        if arg.startswith("--lang="):
            return arg.removeprefix("--lang=")
    return None


def _from_system() -> str:
    """Español si el sistema está en español; si no, inglés."""
    for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
        if os.environ.get(variable):
            return "es" if os.environ[variable].lower().startswith("es") else "en"
    name = locale.getlocale()[0] or ""   # en Windows: es_ES o Spanish_Spain
    return "es" if name.lower().startswith(("es", "spanish")) else "en"


@cache
def language() -> str:
    """"es" o "en": manda --lang, luego SEXTANT_LANG, luego lo guardado y luego el sistema."""
    for choice in (_from_arguments(sys.argv[1:]), os.environ.get("SEXTANT_LANG"),
                   load_config().get("lang")):
        if choice in LANGUAGES:
            return choice
    return _from_system()


def save_language(name: str) -> None:
    """Guarda el idioma para las próximas veces."""
    save_config("lang", name)


@cache
def _translations() -> dict[str, str]:
    if language() == "es":
        return {}
    from sextant.english import ENGLISH

    return ENGLISH


def tr(text: str, *values) -> str:
    """El texto en el idioma elegido, con los valores en sus huecos {}."""
    text = _translations().get(text, text)
    return text.format(*values) if values else text


# --- Textos de los CSV de datos ---

def data_text(text: str) -> str:
    """Un texto de un CSV («Aluminio», «15 probetas») en el idioma elegido."""
    if language() == "es" or not text:
        return text
    from sextant.data_english import PIECES, WORDS

    if text in WORDS:
        return WORDS[text]
    for spanish, english in PIECES:
        text = text.replace(spanish, english)
    return text


@cache
def _data_words() -> dict[str, str]:
    """{palabra en el otro idioma: la misma en el idioma elegido}"""
    from sextant.data_english import WORDS

    return WORDS if language() == "en" else {en: es for es, en in WORDS.items()}


def known_text(text: str) -> str:
    """Lo que escribe el usuario, en el idioma elegido: «Titanium» y «Titanio» valen siempre."""
    return _data_words().get(text, text)


def both(text: str) -> list[str]:
    """Una palabra de los datos en los dos idiomas, para encontrarla escrita en cualquiera."""
    return [text, *(other for other, own in _data_words().items() if own == text)]
