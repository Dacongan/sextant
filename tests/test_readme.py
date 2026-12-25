"""Los dos README: la tabla frente a EES y la lista de hojas de ejemplo."""
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
READMES = {"README.es.md": "examples", "README.md": "examples/en"}      # y sus hojas de ejemplo


def ees_rows(readme: str) -> list[str]:
    """Primera columna de la tabla frente a EES, sin la cabecera."""
    lines = (ROOT / readme).read_text(encoding="utf-8").splitlines()
    start = lines.index("| | Sextant | EES |") + 2
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        rows.append(line.split("|")[1].strip())
    return rows


@pytest.mark.parametrize("readme", READMES)
def test_ees_table_has_no_repeated_rows(readme):
    rows = ees_rows(readme)
    assert rows and sorted(rows) == sorted(set(rows))


def test_ees_tables_have_the_same_number_of_rows():
    assert len(ees_rows("README.md")) == len(ees_rows("README.es.md"))


@pytest.mark.parametrize("readme, folder", READMES.items())
def test_every_example_sheet_is_in_its_readme(readme, folder):
    text = (ROOT / readme).read_text(encoding="utf-8")
    sheets = sorted((ROOT / folder).glob("*.sx"))
    assert sheets
    assert [s.name for s in sheets if f"/blob/main/{folder}/{s.name})" not in text] == []
