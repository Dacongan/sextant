"""El pie de teclas (tui/key_bar.py): ningún atajo cortado ni tapado, en todas las pantallas y en los dos idiomas."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sextant import SIGNATURE, __version__
from sextant.circuit_file import read_circuit
from sextant.i18n import tr
from sextant.tui.app import SextantApp
from sextant.tui.circuit_results import CircuitResults
from sextant.tui.key_bar import KeyBar, KeyFooter

WIDTHS = (80, 100, 120, 153, 200)
EXAMPLES = Path(__file__).parent.parent / "examples"
# Pantalla → (herramienta con la que se abre, teclas para llegar a ella, clase de la pantalla)
SCREENS = {
    "sheet": ("", [], "Screen"), "thermo": ("thermo", [], "ThermoScreen"), "psychro": ("psychro", [], "PsychroScreen"),
    "materials": ("materials", [], "MaterialsScreen"), "elements": ("elements", [], "ElementsScreen"),
    "orbital": ("elements", ["tab"], "OrbitalScreen"), "naval": ("naval", [], "NavalScreen"),
    "circuits": ("circuits", [], "CircuitScreen"), "plot": ("thermo", [], "PlotScreen"),
}


def seen_rows(app, bar) -> list[str]:
    """Lo que hay de verdad en la pantalla donde está el pie, con lo que lo tape."""
    region, strips = bar.region, app.screen._compositor.render_strips()
    assert region.bottom <= app.size.height and region.right <= app.size.width, region
    return [strips[y].crop(region.x, region.right).text for y in range(region.y, region.bottom)]


def shown_labels(app) -> list[str]:
    """Lo que enseñaría el pie de Textual con el foco donde está."""
    labels = {b.action: b.description for _, b, enabled, _ in app.screen.active_bindings.values()
              if enabled and (b.show or b.action == "command_palette")}
    return sorted(labels.values())


async def settled(pilot, app, bar) -> None:
    """Espera a que el pie se entere del último cambio: en un equipo lento tarda más de un refresco.

    Si no llega a enterarse, sigue, y falla la comprobación que venga después.
    """
    for _ in range(200):
        await pilot.pause()
        if bar.region.width == app.size.width and (not isinstance(bar, KeyFooter) or (
                bar.shape[0] == bar.size.width and sorted(label for _, label, _ in bar.keys) == shown_labels(app))):
            break
        await pilot.pause(0.05)
    await pilot.pause()


def check_bar(app, bar, where) -> None:
    """Cada tecla del pie se ve entera, y no falta ninguna, salvo las menos usadas donde no caben."""
    rows = seen_rows(app, bar)
    assert len(rows) <= 2, (where, rows)
    missing = [key for key in bar.keys if not any(" ".join(filter(None, key[:2])) in row for row in rows)]
    assert not any(row.rstrip().endswith("  +") for row in rows), (where, rows)      # «+  - Zoom», juntas
    if isinstance(bar, KeyFooter):
        assert shown_labels(app) == sorted(label for _, label, _ in bar.keys), where
    gone = {bar.action_of(key) for key in missing}
    assert gone <= set(bar.less_used), (where, missing, rows)
    assert not gone or len(rows) == 2, where


async def check_screen(name: str) -> None:
    """La abre una vez y la mira a todos los anchos, con el foco en cada clase de casilla."""
    tool, keys, kind = SCREENS[name]
    app = SextantApp(tool)
    async with app.run_test(size=(200, 40)) as pilot:
        await pilot.pause()
        if name == "plot":
            app.screen.query_one("ThermoView").action_export()
            await pilot.pause()
        await pilot.press(*keys)
        await pilot.pause()
        assert type(app.screen).__name__ == kind, app.screen
        for width in WIDTHS:
            await pilot.resize_terminal(width, 40)
            await pilot.pause()
            # Una casilla de cada clase: las teclas dependen de dónde esté el foco.
            for box in {type(widget): widget for widget in app.screen.focus_chain}.values():
                box.focus()
                bar = app.screen.query("#circuit-keys").first() if name == "circuits" else app.screen.query_one(KeyFooter)
                await settled(pilot, app, bar)
                assert isinstance(bar, KeyBar)
                check_bar(app, bar, (name, width, type(box).__name__))
        if name == "circuits":
            app.screen.drop_copy()


async def check_circuit(name: str) -> None:
    """El editor con un circuito, con y sin deshacer y rehacer, y sus resultados: «^r Resolver» siempre a la vista."""
    app = SextantApp("circuits")
    async with app.run_test(size=(200, 40)) as pilot:
        await pilot.pause()
        editor = app.screen
        bar = editor.query_one("#circuit-keys", KeyBar)
        before = editor.circuit
        for width in WIDTHS:
            editor.commit(read_circuit(EXAMPLES / name), set())
            for undone in (False, True):
                if undone:
                    editor.commit(before, set())
                    editor.action_undo()
                    editor.choose(set())
                editor.show()
                await pilot.resize_terminal(width, 40)
                await pilot.pause()
                await pilot.pause()
                check_bar(app, bar, (name, width, undone))
                rows = seen_rows(app, bar)
                assert rows[0].startswith(f" ^r {tr('Resolver')}  "), rows
                # Seleccionar todo solo se quita en lo más estrecho y con deshacer y rehacer a la vez.
                assert f"^a {tr('Todo')}" in " ".join(rows) or width == 80 and editor.past and editor.future, rows
            editor.action_solve()
            await pilot.pause()
            results = app.screen
            assert isinstance(results, CircuitResults)
            for box in results.focus_chain:
                box.focus()
                await pilot.pause()
                check_bar(app, results.query_one(KeyBar), (name, width, "results", box.id))
            results.dismiss()
            await pilot.pause()
        editor.drop_copy()


@pytest.mark.parametrize("name", ["dos_mallas.sxc", "fasores.sxc"])
def test_the_circuit_footers_with_a_circuit(name):
    asyncio.run(check_circuit(name))


@pytest.mark.parametrize("name", SCREENS)
def test_no_key_is_cut_or_covered(name):
    asyncio.run(check_screen(name))


@pytest.mark.parametrize("name", [*SCREENS, "dos_mallas.sxc", "fasores.sxc"])
def test_no_key_is_cut_or_covered_in_english(name, tmp_path):
    """El idioma se elige al arrancar: en otro proceso, con su propia carpeta de usuario."""
    check = "check_screen" if name in SCREENS else "check_circuit"
    code = f"import asyncio, test_key_bar as t; asyncio.run(t.{check}({name!r})); print(t.SextantApp.BINDINGS[0].description)"
    done = subprocess.run([sys.executable, "-c", code], cwd=Path(__file__).parent, capture_output=True, text=True,
                          encoding="utf-8", timeout=120, env={**os.environ, "HOME": str(tmp_path), "USERPROFILE": str(tmp_path), "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8"})
    assert done.returncode == 0 and done.stdout.strip() == "Quit", done.stderr[-2000:]


def test_the_signature_gives_way_to_the_keys():
    """La firma entera si cabe; si no, la versión; si tampoco, nada."""
    version = f"Sextant {__version__}"

    async def test():
        app = SextantApp()
        async with app.run_test(size=(200, 30)) as pilot:
            await pilot.pause()
            bar = app.screen.query_one(KeyFooter)
            await settled(pilot, app, bar)
            keys = seen_rows(app, bar)[0].split(SIGNATURE)[0].strip()
            used = len(keys) + 2                  # con el margen de cada lado
            for width, note in ((used + 2 + len(SIGNATURE), SIGNATURE), (used + 1 + len(SIGNATURE), version),
                                (used + 2 + len(version), version), (used + 1 + len(version), ""), (used, "")):
                await pilot.resize_terminal(width, 30)
                await settled(pilot, app, bar)
                rows = seen_rows(app, bar)
                assert len(rows) == 1 and rows[0].strip() == f"{keys}  {note.rjust(width - used - 2)}".strip(), (width, rows)
            await pilot.resize_terminal(used - 1, 30)
            await settled(pilot, app, bar)
            assert len(seen_rows(app, bar)) == 2
    asyncio.run(test())


def test_the_footer_does_not_jump_and_can_be_clicked():
    from conftest import wait_drawing      # aquí: conftest pone el español, y este archivo se importa también en inglés

    async def test():
        app = SextantApp("naval")
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            screen, bar = app.screen, app.screen.query_one(KeyFooter)
            screen.query_one("ShipArea").focus()
            await settled(pilot, app, bar)
            assert bar.region.height == 2
            await pilot.pause(0.3)
            await wait_drawing(pilot)
            canvas = screen.query_one("ShipCanvas")
            assert canvas.cells.chars.shape == (canvas.size.height, canvas.size.width)      # y el casco, a su medida
            screen.query("Input").first().focus()      # con menos teclas, el dibujo no cambia de tamaño
            await settled(pilot, app, bar)
            assert bar.region.height == 2 and len(bar.keys) < 6
            row = seen_rows(app, bar)[0]
            await pilot.click(bar, offset=(row.index("Volver"), 0))
            await pilot.pause()
            assert app.focused is screen.query_one("ShipArea")      # lo mismo que la tecla Esc
    asyncio.run(test())
