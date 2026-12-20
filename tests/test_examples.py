"""Las hojas de examples/ se abren y se calculan sin errores."""
from pathlib import Path

import pytest

from sextant.sheet import evaluate_sheet, read_sheet, solve_sheet

EXAMPLES = sorted((Path(__file__).parent.parent / "examples").glob("*.sx"))


def test_there_are_examples():
    assert len(EXAMPLES) >= 4


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_sheet_has_no_errors(path):
    text, version = read_sheet(path)
    assert version == 1
    results, _ = evaluate_sheet(text)
    if any(r.kind == "system" for r in results):
        # Hoja con ecuaciones: en vivo solo faltan las del sistema, y Ctrl+R lo resuelve.
        assert all(r.kind == "system" for r in results if r.error)
        results, _, _ = solve_sheet(text)
    errors = [(n, r.code, r.error) for n, r in enumerate(results, 1) if r.error]
    assert errors == []


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.name)
def test_example_sheet_solves_with_ctrl_r(path):
    # Ctrl+R vale en cualquier hoja de ejemplo, también en las que van bien en vivo.
    results, _, _ = solve_sheet(read_sheet(path)[0])
    assert [(r.code, r.error) for r in results if r.error] == []
