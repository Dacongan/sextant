"""Materiales. Los valores esperados se han copiado de las tablas del MIL-HDBK-5J
(página en cada test) y se convierten aquí con Pint: 1 ksi = 6.894757 MPa.
"""

import csv

import pytest

from sextant.format import format_result
from sextant.modules import materials
from sextant.modules.materials import DATA, find, indices, material, rank, reference
from sextant.modules.units import Q_


@pytest.fixture(autouse=True)
def only_built_in_data(tmp_path, monkeypatch):
    """Sin los CSV que tenga el usuario en su ordenador."""
    monkeypatch.setattr(materials, "USER_DATA", tmp_path)
    return tmp_path


def close(quantity, value, unit):
    assert quantity.to(unit).magnitude == pytest.approx(Q_(value, unit).magnitude, rel=1e-3)


def test_7075_t651_plate():     # tabla 3.7.6.0(b1), pág. 3-371: 0.250-0.499 in, base A, L
    m = material("7075-T651", form="plate", t=10, basis="A", direction="L")
    for quantity, value, unit in ((m.Su, 77, "ksi"), (m.Sy, 69, "ksi"), (m.Sc, 67, "ksi"),
                                  (m.Ss, 43, "ksi"), (m.E, 10.3e3, "ksi"), (m.G, 3.9e3, "ksi"),
                                  (m.rho, 0.101, "lb/in^3")):
        close(quantity, value, unit)
    assert m.nu == 0.33
    assert "3.7.6.0(b1), pág. 3-371" in m.reference


def test_4130_normalized():     # tabla 2.3.1.0(c1), pág. 2-17: > 0.188 in, base S
    m = material("4130 normalized", t=Q_(0.5, "inch"))
    close(m.Su, 90, "ksi")
    close(m.Sy, 70, "ksi")
    close(m.rho, 0.283, "lb/in^3")
    assert m.el is None         # el manual remite a otra tabla: no se completa


def test_ti64_annealed_sheet():     # tabla 5.4.1.0(b), pág. 5-53: <= 0.1875 in, base A
    m = material("Ti-6Al-4V annealed", form="sheet", t=2, basis="A", direction="LT")
    close(m.Su, 134, "ksi")
    close(m.Sy, 126, "ksi")
    close(m.Sc, 135, "ksi")
    assert m.el.magnitude == 8


def test_a_plain_name_does_not_bring_the_clad_one():
    assert material("7075").alloy == "7075"
    assert {m.alloy for m in find("clad 7075").materials} == {"Clad 7075"}


def test_temper_is_a_whole_word():
    assert all("T651" not in m.temper.replace(",", "").split() or "T6" in
               m.temper.replace(",", "").split() for m in find("7075-T6").materials)


def test_material_errors():
    with pytest.raises(ValueError, match="No encuentro"):
        material("adamantium")
    with pytest.raises(ValueError, match="no tiene datos con esa forma"):
        material("7075-T651", form="casting")


def test_find_with_filter():
    found = find(where="family=='Titanio' and Sy>1000")
    assert found.materials
    assert all(m.family == "Titanio" for m in found.materials)
    with pytest.raises(ValueError, match="Ningún material"):
        find(where="rho<100")


def test_rank_takes_the_worst_variant_of_each_material():
    r = rank("Sy/rho", where="family=='Aluminio'", top=5)
    values = [value for value, _ in r.ranking]
    assert values == sorted(values, reverse=True) and len(values) == 5
    keys = [(row["alloy"], row["temper"]) for _, row in r.ranking]
    assert len(set(keys)) == 5
    value, row = r.ranking[0]
    assert value == pytest.approx(row["Sy"] / row["rho"])
    for m in find(row["alloy"], where="family=='Aluminio'").materials:
        if m.temper == row["temper"]:
            assert value == pytest.approx(min(x["Sy"] / x["rho"] for x in m.rows
                                              if x["Sy"] and x["rho"]))


def test_rank_light_stiff_beam():
    best = rank("E^0.5/rho", top=1).ranking[0][1]
    assert best["family"] == "Berilio"


@pytest.mark.parametrize("index, message", [
    ("E^0.5/dens", "No conozco la propiedad «dens»"), ("E/", "No entiendo"),
    ("rho<3000", "no es un índice"), ("2", "no es un índice"),
    ("alloy", "no es un índice"), ("__import__('os')", "No conozco"),
    ("E.real", "solo valen"), ("max(E, G)", "No conozco"), ("E if E else G", "solo valen"),
])
def test_only_simple_formulas(index, message):
    with pytest.raises(ValueError, match=message):
        rank(index)


def test_huge_power_does_not_hang():
    with pytest.raises(ValueError, match="Ningún material"):
        rank("E^9^9^9")


def test_filter_errors():
    with pytest.raises(ValueError, match="no compara nada"):
        find(where="rho")
    with pytest.raises(ValueError, match="mezcla textos y números"):
        find(where="family>3")


def test_reference_and_bibtex():
    text = reference("7075-T651")
    assert "MIL-HDBK-5J, 31 January 2003, tabla 3.7.6.0" in text and "https://" in text
    entry = reference("7075-T651", bibtex=True)
    assert entry.startswith("@techreport{mil_hdbk_5j,") and entry.count("{") == entry.count("}")


def test_the_source_is_always_shown():
    for result in (material("7075"), find("7075"), rank("E/rho"), indices()):
        assert "Fuente: " in format_result(result)
    assert "mínimos de diseño" in format_result(rank("E/rho"))


def test_user_library(only_built_in_data):
    file = only_built_in_data / "mios.csv"
    file.write_text("alloy,E,rho,Sy,kind,source\nPLA,3.5,1240,,típico,Hoja del fabricante 2025\n",
                    encoding="utf-8")
    m = material("PLA")
    close(m.E, 3.5, "GPa")
    assert m.Sy is None and m.reference == "Hoja del fabricante 2025"
    r = rank("E/rho", top=1000)
    assert r.mixed and "no son comparables" in format_result(r)
    assert "Hoja del fabricante 2025" in r.references


@pytest.mark.parametrize("text, message", [
    ("alloy,E\nPLA,3.5\n", "falta la fuente"), ("alloy,E,source\n,3.5,x\n", "falta el nombre"),
    ("alloy,E,source\nPLA,3;5,x\n", "no es un número"),
])
def test_user_library_errors(only_built_in_data, text, message):
    (only_built_in_data / "mios.csv").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        find("PLA")


# --- Coherencia de los datos ---

def test_every_row_has_origin_and_makes_sense():
    with open(DATA / "mil_hdbk_5j.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) > 2500
    limits = {"E": (30, 350), "G": (10, 150), "nu": (0.05, 0.45), "rho": (1700, 9500),
              "Sy": (30, 2500), "Su": (80, 2600), "Sc": (30, 2500), "Ss": (50, 1500),
              "el": (0.1, 80)}
    for row in rows:
        assert row["alloy"] and row["family"] and row["table"] and row["page"], row
        assert row["basis"] in ("A", "B", "S") and "(cid" not in "".join(row.values())
        for name, (low, high) in limits.items():
            assert not row[name] or low <= float(row[name]) <= high, (name, row)
        if row["Sy"] and row["Su"]:
            assert float(row["Sy"]) <= float(row["Su"]), row
