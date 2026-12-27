"""Idioma: qué idioma se elige y que ningún texto se quede sin traducir."""

import ast
import asyncio
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

import sextant
from sextant import i18n
from sextant.cli import app
from sextant.config import load_config, save_config
from sextant.data_english import PIECES, WORDS
from sextant.english import ENGLISH
from sextant.evaluator import SHORTCUTS
from sextant.latex import SPANISH_BABEL
from sextant.menu import label

SOURCE = Path(sextant.__file__).parent


def translated_texts() -> list[tuple[str, str]]:
    """[(archivo:línea, texto)] de cada tr("...") del código."""
    found = []
    for path in sorted(SOURCE.rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr":
                if isinstance(node.args[0], ast.Constant):
                    found.append((f"{path.name}:{node.lineno}", node.args[0].value))
                else:
                    assert not isinstance(node.args[0], ast.JoinedStr), \
                        f"{path.name}:{node.lineno}: tr() lleva huecos {{}}, no una f-string"
    return found


def gaps(text: str) -> list[str]:
    """Los huecos de un texto, sin su número: '{1:.2f} de {0}' → ['{:.2f}', '{}']."""
    return sorted(re.sub(r"^\{\d+", "{", gap) for gap in re.findall(r"\{[^{}]*\}", text))


def english(*args: str, **env: str) -> str:
    """Lo que escribe `sextant ...` en inglés."""
    result = subprocess.run([sys.executable, "-c", "from sextant.cli import app; app()", *args],
                            capture_output=True, text=True, encoding="utf-8", timeout=120,
                            env={**os.environ, "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8",
                                 "COLUMNS": "200", **env})
    return result.stdout + result.stderr


def test_every_text_has_a_translation():
    missing = [f"{where}: {text}" for where, text in translated_texts() if text not in ENGLISH]
    assert not missing


# Palabras que delatan un texto en español, y los que no hace falta traducir. El seno, sin(x) o
# \\sin, no es la palabra «sin».
SPANISH = re.compile(r"[áéíóúñ¿«»]|(?<!\\)\bsin\b(?!\()|\b(de|la|el|los|las|con|por|para|que|una|del|hay|más|es|"
                     r"no|solo|se)\b", re.IGNORECASE)
NOT_FOR_USERS = {"sin", "x^2*sin(x)", "es", "Español", "Idioma · Language: Español", "el", "el [%]",
                 "David Conesa Pagán", "Cerámica", "Polímero", "mínimo", "sí", "sin refuerzo",
                 "no v symbols", "-no-shell-escape", SPANISH_BABEL}


def test_no_text_without_tr():
    """Un texto en español fuera de tr(...) sale en español también en inglés."""
    found = []
    for path in sorted(SOURCE.rglob("*.py")):
        if path.name in ("english.py", "data_english.py"):
            continue
        tree, known = ast.parse(path.read_text(encoding="utf-8")), set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr":
                known |= {id(part) for part in ast.walk(node.args[0])}
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                known.add(id(node.value))                       # docstrings
            elif isinstance(node, ast.Dict):
                known |= {id(key) for key in node.keys}
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                names = {getattr(target, "id", "") for target in targets}
                if names & {"CSS", "DEFAULT_CSS", "SPANISH_NAMES", "NEW_UNITS", "T1_CHARS"}:
                    known |= {id(part) for part in ast.walk(node.value)}
        found += [f"{path.name}:{node.lineno}: {node.value}" for node in ast.walk(tree)
                  if isinstance(node, ast.Constant) and isinstance(node.value, str)
                  and id(node) not in known and node.value not in NOT_FOR_USERS
                  and SPANISH.search(node.value)]
    assert not found


def test_every_function_label_has_a_translation():
    assert not [name for name, func in SHORTCUTS.items() if label(func) not in ENGLISH]


def test_nothing_left_over():
    used = {text for _, text in translated_texts()} | {label(func) for func in SHORTCUTS.values()}
    used |= {command.callback.__doc__ for command in app.registered_commands}
    assert not set(ENGLISH) - used


def test_translations_keep_the_gaps():
    wrong = [text for text, translation in ENGLISH.items() if gaps(text) != gaps(translation)]
    assert not wrong


@pytest.mark.parametrize("args, env, config, expected", [
    (["--lang", "es"], "en", "en", "es"),
    (["--lang=en", "calc", "1"], "es", "es", "en"),
    ([], "en", "es", "en"),
    ([], "", "es", "es"),
    (["--lang", "fr"], "", "en", "en"),
])
def test_language_order(monkeypatch, args, env, config, expected):
    monkeypatch.setattr(sys, "argv", ["sextant", *args])
    monkeypatch.setenv("SEXTANT_LANG", env)
    save_config("lang", config)
    assert i18n.language.__wrapped__() == expected


@pytest.mark.parametrize("system, expected", [
    ("es_ES.UTF-8", "es"), ("en_US.UTF-8", "en"), ("fr_FR.UTF-8", "en"), ("C", "en"),
])
def test_system_language(monkeypatch, system, expected):
    monkeypatch.setattr(sys, "argv", ["sextant"])
    monkeypatch.delenv("SEXTANT_LANG")
    monkeypatch.setenv("LC_ALL", system)
    assert i18n.language.__wrapped__() == expected


def test_windows_language(monkeypatch):
    for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("Spanish_Spain", "1252"))
    assert i18n._from_system() == "es"
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: (None, None))
    assert i18n._from_system() == "en"


def test_preferences_do_not_overwrite_each_other():
    save_config("theme", "nord")
    i18n.save_language("en")
    assert load_config() == {"theme": "nord", "lang": "en"}


def test_cli_in_english():
    assert "opens the interface on the Sheet" in english("--help")
    assert "Division by zero" in english("calc", "1/0")
    assert "there is no language" in english("--lang", "fr")


def test_solve_in_english(tmp_path):
    path = tmp_path / "s.sx"
    path.write_text("x + y = 5\nx - y = 1\ncos(w) = w\n", encoding="utf-8")
    text = english("solve", str(path))
    assert "3 unknowns in 2 blocks" in text
    assert "block" in text.lower() and "numerical" in text
    path.write_text("x + y = 5\n", encoding="utf-8")
    assert "1 equation and 2 unknowns: missing equations for" in english("solve", str(path))


def test_results_in_english():
    assert "superheated vapor" in english("calc", "agua(P=10, T=300)")
    assert "wet-bulb T" in english("calc", "aire(T=25, HR=50)")
    assert "R1 ← R1 / 2" in english("calc", "gauss([2 1; 1 3], [1; 2])")
    assert "H₀ is rejected" in english("calc", "contraste_media([1.2, 1.4, 1.3], 1)")
    assert "Eigenvalues" in english("calc", "autovalores([2 1; 1 3])")


INTERFACE = """
import asyncio
from sextant.tui.app import SextantApp

async def main():
    app = SextantApp()
    async with app.run_test(size=(150, 42)) as pilot:
        await pilot.pause(0.3)
        for opened in (lambda: None, lambda: app.open_tool("thermo"), lambda: app.open_tool("naval"),
                       lambda: app.open_tool("elements"), lambda: app.open_tool("materials")):
            opened()
            for _ in range(5):          # la pantalla tarda algún refresco
                await pilot.pause(0.2)
            for strip in app.screen._compositor.render_strips():
                print("".join(segment.text for segment in strip))

asyncio.run(main())
"""


def test_interface_in_english():
    result = subprocess.run([sys.executable, "-c", INTERFACE], capture_output=True, text=True,
                            encoding="utf-8", timeout=120,
                            env={**os.environ, "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8"})
    assert not result.stderr
    for text in ("P1 = 10 [bar]", "Sheet", "Reference state", "3D hull", "Oxidation states", "To the Sheet"):
        assert text in result.stdout
    assert "Hoja" not in result.stdout


def test_change_language():
    from sextant.tui.app import SextantApp

    async def change():
        app = SextantApp()
        async with app.run_test():
            app.change_language("en")

    asyncio.run(change())
    assert load_config()["lang"] == "en"


MENU = """
from sextant.menu import catalog, completions
names = [name for entries in catalog().values() for name, _ in entries]
print("state" in names, "estado" in names, completions("stat"), completions("esta"))
"""


def test_menu_offers_english_names():
    result = subprocess.run([sys.executable, "-c", MENU], capture_output=True, text=True,
                            encoding="utf-8", env={**os.environ, "SEXTANT_LANG": "en"})
    assert result.stdout.strip() == "True False ['state'] ['estabilidad', 'estado']"


# --- Datos: elementos y materiales ---

DATA_IN_ENGLISH = """
from sextant.modules import elements, materials
from sextant.modules.materials_format import format_result
print(elements.element("hierro").name, elements.element("iron").category)
rows, sources = materials._load(materials.USER_DATA)
rules = [rule for found in materials._corrosion_rules().values() for rule in found]
for row in [*rows, *rules, *sources.values(), *(vars(e) for e in elements.all_elements())]:
    print("|".join(value for name, value in row.items()
                   if isinstance(value, str) and name not in ("wet", "symbol", "common")))
for where in ("family=='Titanio' and Sy>900", "family=='Titanium' and Sy>900"):
    print("found", len(materials.find(where=where).materials))
print(len(materials.browse("alúmina")) == len(materials.browse("alumina")) > 0)
print(format_result(materials.material("AS4/3502", basis="media")))
"""


def test_data_in_english():
    result = subprocess.run([sys.executable, "-c", DATA_IN_ENGLISH], capture_output=True,
                            text=True, encoding="utf-8",
                            env={**os.environ, "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8"})
    assert not result.stderr
    lines = result.stdout.splitlines()
    assert lines[0] == "Iron Transition metal"
    counts = [line for line in lines if line.startswith("found")]
    assert counts[0] == counts[1] != "found 0"
    assert "True" in lines
    assert "mean of the tests, not a design minimum" in result.stdout
    # «common» es el nombre en español de una madera, a propósito: sirve para buscarla.
    # «el» es también el alargamiento; René 41, una aleación; Peroba de campos, una madera; y «no» es igual en inglés.
    left = [line for line in lines
            if SPANISH.search(re.sub(r"\bel(?= \(|:|\s)|René|\bno\b|Para-angelim|de campos", "", line))]
    assert not left


def test_data_words_keep_their_figures():
    """Al traducir solo cambian palabras: las cifras son las del CSV."""
    for spanish, english in [*WORDS.items(), *PIECES]:
        assert re.findall(r"\d+", spanish) == re.findall(r"\d+", english)


def test_data_words_in_the_other_language():
    from sextant.modules import elements, materials

    assert elements.element("iron").name == "Hierro"
    assert materials.browse("titanium") and materials.browse("silicon nitride")
    assert (len(materials.find(where="family=='Titanium'").materials)
            == len(materials.find(where="family=='Titanio'").materials))
    assert materials.browse("cubic zirconia") and materials.browse("ZrO2 cúbica")
    english = materials.material("Si3N4 NC-132 silicon nitride", form="hot-pressed")
    assert english.row is materials.material("Si3N4 NC-132 nitruro de silicio").row
    assert materials.material("AS4/3502", basis="mean").basis == "media"


RANKING = """
from sextant.modules import materials
for _, row in materials.rank("Su/rho", top=500).ranking:
    print(row["alloy"], row["Su"], row["temp"])
"""


def test_same_ranking_in_both_languages():
    """Los datos se traducen al leerlos: el código no puede comparar con el texto español."""
    english, spanish = (subprocess.run(
        [sys.executable, "-c", RANKING], capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "SEXTANT_LANG": lang, "PYTHONIOENCODING": "utf-8"}).stdout
        for lang in ("en", "es"))
    numbers = [re.findall(r"[\d.]+ \S+$", text, re.M) for text in (english, spanish)]
    assert len(numbers[0]) > 100 and numbers[0] == numbers[1]
