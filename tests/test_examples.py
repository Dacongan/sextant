"""Las hojas de examples/ se abren y se calculan sin errores."""
import re
from pathlib import Path

import pytest

from sextant.format import format_result, is_plot
from sextant.sheet import evaluate_sheet, read_sheet, sheet_format, solve_sheet

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").rglob("*.sx"))


def test_there_are_examples():
    assert len(EXAMPLES) >= 10


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_example_sheet_has_no_errors(path):
    text, version = read_sheet(path)
    assert version == sheet_format(text)
    results, _ = evaluate_sheet(text)
    if any(r.kind == "system" for r in results):
        # Hoja con ecuaciones: en vivo solo faltan las del sistema, y Ctrl+R lo resuelve.
        assert all(r.kind == "system" for r in results if r.error)
        results, _, _ = solve_sheet(text)
    errors = [(n, r.code, r.error) for n, r in enumerate(results, 1) if r.error]
    assert errors == []


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_example_sheet_solves_with_ctrl_r(path):
    # Ctrl+R vale en cualquier hoja de ejemplo, también en las que van bien en vivo.
    results, _, _ = solve_sheet(read_sheet(path)[0])
    assert [(r.code, r.error) for r in results if r.error] == []


# Las hojas en inglés calculan lo mismo que las españolas.
PAIRS = {"rankine": "rankine", "rankine_pressure": "rankine_presion", "phasors": "fasores",
         "brayton": "brayton", "air_conditioning": "climatizacion", "hydrostatics": "hidrostatica",
         "pump_test": "ensayo_bomba", "stability": "estabilidad"}


@pytest.mark.parametrize("english, spanish", PAIRS.items())
def test_english_sheet_gives_the_same_results(english, spanish):
    folder = Path(__file__).parent.parent / "examples"
    results = [solve_sheet(read_sheet(path)[0])[0]
               for path in (folder / "en" / f"{english}.sx", folder / f"{spanish}.sx")]
    values = [[format_result(r.value) for r in lines if r.value is not None and not is_plot(r.value)]
              for lines in results]
    numbers = [[re.findall(r"\d+\.\d+", value) for value in found] for found in values]
    assert numbers[0] == numbers[1]
