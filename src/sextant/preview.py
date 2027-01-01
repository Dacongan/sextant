"""Vista previa en PDF: compila un documento LaTeX en una carpeta temporal y lo abre en el visor del sistema.

Es la única vez que Sextant abre una ventana, y solo cuando el usuario la pide.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from sextant.i18n import tr

COMPILE_TIME = 60      # segundos: la primera vez, MiKTeX puede tener que descargar paquetes
OPEN_TIME = 3          # segundos que se espera a que el visor diga si algo va mal


def compile_pdf(tex: str, name: str = "circuito") -> Path:
    """Compila el documento y devuelve su PDF, name.pdf. Lanza un ValueError que dice por qué no ha podido.

    Cada PDF va en su propia carpeta temporal: en Windows, el visor bloquea el que tiene abierto.
    """
    program = shutil.which("pdflatex")
    if program is None:
        raise ValueError(tr("no hay LaTeX instalado (falta pdflatex). Con Ctrl+E puedes guardar el .tex"))
    folder = Path(tempfile.mkdtemp(prefix="sextant-"))
    source = folder / f"{name}.tex"
    source.write_text(tex, encoding="utf-8")
    pdf = source.with_suffix(".pdf")
    try:
        result = subprocess.run(
            [program, "-no-shell-escape", "-interaction=nonstopmode", "-halt-on-error", source.name],
            cwd=folder, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            timeout=COMPILE_TIME, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode or not pdf.exists():
            lines = result.stdout.decode("utf-8", "replace").splitlines()
            reason = next((line[1:].strip() for line in lines if line.startswith("!")), "")
            raise ValueError(tr("LaTeX ha dado un error: {}", reason or tr("no ha creado el PDF")))
    except BaseException as error:
        shutil.rmtree(folder, ignore_errors=True)
        if isinstance(error, subprocess.TimeoutExpired):
            raise ValueError(tr("LaTeX ha tardado más de {} s y se ha parado", COMPILE_TIME)) from None
        raise
    for path in folder.iterdir():         # queda solo el PDF
        if path != pdf:
            path.unlink(missing_ok=True)
    return pdf


def open_file(path: Path) -> None:
    """Abre un archivo con el programa que le toque en macOS, Windows o Linux."""
    if sys.platform == "win32":
        os.startfile(path)
        return
    program = "open" if sys.platform == "darwin" else "xdg-open"
    failed = tr("no se ha podido abrir. Está en {}", path)
    try:
        viewer = subprocess.Popen([program, str(path)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:                       # un Linux sin escritorio no tiene xdg-open
        raise ValueError(failed) from None
    try:
        if viewer.wait(OPEN_TIME):
            raise ValueError(failed)
    except subprocess.TimeoutExpired:     # xdg-open puede esperar a que se cierre el visor
        pass
