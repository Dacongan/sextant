"""La web: los bloques de la Hoja dan el resultado que dicen y las dos webs tienen lo mismo.

Los bloques de las páginas son de tres tipos: ```sx, que sigue a los anteriores de su página;
```sx-sheet, una hoja suelta, y ```sx-solve, una hoja suelta que se resuelve con Ctrl+R.
El resultado de una línea va detrás de «//», que es un comentario.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

DOCS = Path(__file__).parent.parent / "docs"
BLOCK = re.compile(r"(?ms)^( *)```(sx|sx-sheet|sx-solve)\n(.*?)^\1```$")


def pages(folder: Path) -> list[Path]:
    """Las páginas con bloques de la Hoja."""
    return [page for page in sorted(folder.glob("*.md")) if BLOCK.search(page.read_text(encoding="utf-8"))]


def same_mu(text: str) -> str:
    """«µ» tiene dos caracteres que se ven igual, y cada versión de Pint escribe uno."""
    return text.replace("\u00b5", "\u03bc")


def differences(page: Path) -> list[str]:
    """Las líneas de una página que dan un error o un resultado distinto del que dicen."""
    from sextant.sheet import evaluate_sheet, result_text, solve_sheet

    found, before = [], []
    for indent, kind, block in BLOCK.findall(page.read_text(encoding="utf-8")):
        lines = [line.removeprefix(indent) for line in block.splitlines()]
        previous = before if kind == "sx" else []
        run = solve_sheet if kind == "sx-solve" else evaluate_sheet
        results = run("\n".join(previous + lines))[0][len(previous):]
        for line, result in zip(lines, results, strict=True):
            written = line.partition("//")[2].strip()
            if result.error or written and same_mu(written) != same_mu(result_text(result)):
                found.append(f"{page.name}: {line}  →  {result.error or result_text(result)}")
        if kind == "sx":
            before += lines
    return found


@pytest.mark.parametrize("page", pages(DOCS), ids=lambda page: page.name)
def test_los_bloques_de_la_web_dan_lo_que_dicen(page):
    assert differences(page) == []


def test_los_bloques_en_ingles_dan_lo_que_dicen():
    """En un proceso aparte, porque el idioma se elige al cargar Sextant."""
    result = subprocess.run([sys.executable, __file__], capture_output=True, encoding="utf-8",
                            env={**os.environ, "SEXTANT_LANG": "en", "PYTHONIOENCODING": "utf-8"})
    assert result.returncode == 0, result.stdout + result.stderr


def test_las_dos_webs_tienen_los_mismos_bloques():
    """Tantas páginas con bloques en un idioma como en el otro, y los mismos tipos en cada una."""
    spanish, english = (sorted([kind for _, kind, _ in BLOCK.findall(page.read_text(encoding="utf-8"))]
                               for page in pages(folder)) for folder in (DOCS, DOCS / "en"))
    assert spanish == english and len(spanish) >= 7


@pytest.mark.parametrize("name, anchors", [
    ("funciones.md", ["complejos", "electricidad", "trifásica", "qué-es-cada-tensión", "corregir-el-cos-φ", "sistemas",
                      "matrices", "cálculo", "edos", "laplace", "estadística", "naval", "curva-gz-a-grandes-ángulos",
                      "secciones", "el-momento-estático-q", "tus-perfiles", "vigas", "tensiones", "en-una-viga", "pandeo",
                      "unidades", "termodinámica", "gas-ideal", "psicrometría", "nombres-en-inglés"]),
    ("en/functions.md", ["complex-numbers", "electricity", "three-phase", "what-each-voltage-is", "correcting-the-power-factor",
                         "systems", "matrices", "calculus", "odes", "laplace", "statistics", "naval",
                         "gz-curve-at-large-angles", "sections", "the-first-moment-q", "your-profiles", "beams",
                         "stresses", "in-a-beam", "buckling", "units", "thermodynamics", "ideal-gas", "psychrometrics",
                         "spanish-names"]),
])
def test_los_enlaces_antiguos_a_las_funciones_siguen_llevando_a_su_sitio(name, anchors):
    text = (DOCS / name).read_text(encoding="utf-8")
    titles = [re.sub(r"[^\w\- ]", "", title.lower()).strip().replace(" ", "-") for title in re.findall(r"(?m)^#+ (.+)$", text)]
    kept = set(titles) | set(re.findall(r'id="([^"]+)"', text))
    assert [anchor for anchor in anchors if anchor not in kept] == []


if __name__ == "__main__":      # los bloques en inglés
    wrong = [line for page in pages(DOCS / "en") for line in differences(page)]
    print("\n".join(wrong))
    sys.exit(bool(wrong))
