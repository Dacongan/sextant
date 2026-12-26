"""Vista previa en PDF: compilar con límites y abrir el visor de cada sistema, y guardar el .tex."""

import asyncio
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from conftest import wait_until
from textual.widgets import Input, Static

from sextant import preview
from sextant.circuits import Branch, Circuit, circuit_latex
from sextant.tui import circuit_view
from sextant.tui.app import SextantApp
from sextant.tui.dialogs import Dialog

needs_latex = pytest.mark.skipif(shutil.which("pdflatex") is None, reason="sin LaTeX instalado")
CIRCUIT = Circuit([Branch("resistor", (0, 0), (3, 0), "R_1", "10 [Ω]")])
PATH = Path("/tmp/a b.pdf")


@pytest.fixture
def temporary(tmp_path, monkeypatch) -> Path:
    """Las carpetas temporales, dentro de la del test."""
    folder = tmp_path / "temporal"
    folder.mkdir()
    monkeypatch.setattr(preview.tempfile, "tempdir", str(folder))
    return folder


def fake_latex(monkeypatch, run) -> None:
    monkeypatch.setattr(preview.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(preview.subprocess, "run", run)


# --- Compilar ---

@needs_latex
def test_compile_a_circuit(temporary):
    pdf = preview.compile_pdf(circuit_latex(CIRCUIT, document=True))
    assert pdf.read_bytes().startswith(b"%PDF") and [p.name for p in pdf.parent.iterdir()] == ["circuito.pdf"]
    assert pdf.parent.parent == temporary


@needs_latex
def test_latex_cannot_run_programs(temporary, tmp_path, monkeypatch):
    """Ni siquiera si la configuración de LaTeX lo permite."""
    monkeypatch.setenv("shell_escape", "t")
    mark = tmp_path / "ejecutado"
    preview.compile_pdf("\\documentclass{article}\\begin{document}a\\immediate\\write18{touch "
                        f"{mark.as_posix()}}}\\end{{document}}")
    assert not mark.exists()


@needs_latex
def test_latex_errors_are_said(temporary):
    with pytest.raises(ValueError, match="error: Undefined control sequence"):
        preview.compile_pdf("\\documentclass{article}\\begin{document}\\nada\\end{document}")
    assert list(temporary.iterdir()) == []


def test_how_latex_is_called(monkeypatch, temporary):
    calls = []

    def run(command, **options):
        calls.append((command, options))
        Path(options["cwd"], "circuito.pdf").write_bytes(b"%PDF")
        return subprocess.CompletedProcess(command, 0, b"")

    fake_latex(monkeypatch, run)
    preview.compile_pdf("x")
    [(command, options)] = calls
    assert "-no-shell-escape" in command and options["timeout"] == preview.COMPILE_TIME
    assert options["stdin"] == subprocess.DEVNULL


def test_too_long_and_not_installed(monkeypatch, temporary):
    def run(command, **options):
        raise subprocess.TimeoutExpired(command, options["timeout"])

    fake_latex(monkeypatch, run)
    with pytest.raises(ValueError, match="más de 60 s"):
        preview.compile_pdf("x")
    assert list(temporary.iterdir()) == []
    monkeypatch.setattr(preview.shutil, "which", lambda name: None)
    with pytest.raises(ValueError, match="no hay LaTeX instalado"):
        preview.compile_pdf("x")


# --- Abrir ---

class Viewer:
    """Un visor de mentira: apunta la orden y contesta con `code`, o no contesta si es None."""
    calls: list = []
    code: int | None = 0

    def __init__(self, command, **options) -> None:
        self.calls.append(command)

    def wait(self, timeout):
        if self.code is None:
            raise subprocess.TimeoutExpired("visor", timeout)
        return self.code


@pytest.mark.parametrize("system, program", [("darwin", "open"), ("linux", "xdg-open")])
def test_open_on_macos_and_linux(monkeypatch, system, program):
    monkeypatch.setattr(preview.sys, "platform", system)
    monkeypatch.setattr(preview.subprocess, "Popen", Viewer)
    monkeypatch.setattr(Viewer, "calls", [])
    for code in (0, None):                                  # contesta, o espera a que se cierre
        monkeypatch.setattr(Viewer, "code", code)
        preview.open_file(PATH)
    assert Viewer.calls == [[program, str(PATH)]] * 2
    monkeypatch.setattr(Viewer, "code", 3)
    with pytest.raises(ValueError, match="Está en"):
        preview.open_file(PATH)


def test_open_on_windows(monkeypatch):
    opened = []
    monkeypatch.setattr(preview.sys, "platform", "win32")
    monkeypatch.setattr(os, "startfile", opened.append, raising=False)
    preview.open_file(PATH)
    assert opened == [PATH]


@pytest.mark.skipif(sys.platform != "win32", reason="solo Windows")
def test_windows_has_startfile():
    assert callable(os.startfile)


def test_open_without_a_desktop(monkeypatch):
    def missing(*args, **options):
        raise FileNotFoundError

    monkeypatch.setattr(preview.sys, "platform", "linux")
    monkeypatch.setattr(preview.subprocess, "Popen", missing)
    with pytest.raises(ValueError, match="Está en"):
        preview.open_file(PATH)


# --- En el editor ---

def run(steps, circuit=CIRCUIT):
    async def test():
        app = SextantApp("circuits")
        async with app.run_test(size=(120, 40)) as pilot:
            await pilot.pause()
            app.screen.circuit = app.screen.saved = circuit
            await steps(app, pilot)
    asyncio.run(test())


def message(app) -> str:
    return str(app.get_screen("circuits").query_one("#circuit-message", Static).render())


def test_preview_from_the_editor(monkeypatch, tmp_path):
    compiled, opened = [], []
    monkeypatch.setattr(circuit_view, "compile_pdf", lambda code: compiled.append(code) or tmp_path / "a.pdf")
    monkeypatch.setattr(circuit_view, "open_file", opened.append)

    async def steps(app, pilot):
        await pilot.press("p")
        await wait_until(pilot, lambda: "abierta" in message(app))
        assert compiled == [circuit_latex(CIRCUIT, document=True)] and opened == [tmp_path / "a.pdf"]

        def fail(code):
            raise ValueError("no hay LaTeX instalado")

        monkeypatch.setattr(circuit_view, "compile_pdf", fail)
        await pilot.press("p")
        await wait_until(pilot, lambda: "No hay vista previa: no hay LaTeX" in message(app))
        app.screen.circuit = Circuit([])
        await pilot.press("p")
        assert "está vacío" in message(app) and not app.screen.compiling
    run(steps)


async def export(pilot, app, choice: str, name) -> None:
    await pilot.press("ctrl+e")
    await wait_until(pilot, lambda: isinstance(app.screen, Dialog) and app.screen.focused)
    app.screen.query_one(f"#{choice}").press()
    await wait_until(pilot, lambda: not isinstance(app.screen, Dialog) and app.screen.asking == "tex")
    app.screen.query_one("#circuit-file", Input).value = str(name)
    await pilot.press("enter")
    await pilot.pause()


def test_save_the_tex(tmp_path):
    async def steps(app, pilot):
        await export(pilot, app, "fragment", tmp_path / "a")
        assert (tmp_path / "a.tex").read_text(encoding="utf-8") == circuit_latex(CIRCUIT)
        assert "Guardado" in message(app) and app.screen.path is None
        (tmp_path / "b.tex").write_text("mío", encoding="utf-8")
        await export(pilot, app, "document", tmp_path / "b.tex")
        assert isinstance(app.screen, Dialog)
        await pilot.press("enter")                              # Elegir otro nombre: sigue la casilla
        await pilot.pause()
        assert app.screen.asking == "tex" and (tmp_path / "b.tex").read_text(encoding="utf-8") == "mío"
        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("right", "enter")
        await pilot.pause()
        assert (tmp_path / "b.tex").read_text(encoding="utf-8") == circuit_latex(CIRCUIT, document=True)
        app.screen.circuit = Circuit([*CIRCUIT.elements, *CIRCUIT.elements])
        await pilot.press("ctrl+e")
        assert "No se pudo guardar: Hay dos elementos" in message(app)
    run(steps)
