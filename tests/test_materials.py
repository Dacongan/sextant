"""Materiales. Los valores esperados se han copiado de las tablas del MIL-HDBK-5J y del
MIL-HDBK-17-2F (página en cada test), y de los informes del NIST y de la NASA, y se convierten aquí con Pint: 1 ksi = 6.894757 MPa.
"""

import csv

import pytest

from sextant.format import format_result
from sextant.modules import materials
from sextant.modules.materials import (
    DATA, ashby, browse, call, find, highlight, indices, material, rank, reference, stress_strain,
)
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
    best = [row for _, row in rank("E^0.5/rho", "family!='Compuesto'", top=2).ranking]
    assert [row["family"] for row in best] == ["Madera", "Berilio"]     # balsa y berilio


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


# --- Diagrama de Ashby ---

def test_ashby_chart_by_families():
    p = ashby("Sy-rho", where="family=='Titanio' or family=='Magnesio'")
    assert {s.label for s in p.series} == {"Titanio", "Magnesio"}
    assert p.xscale == p.yscale == "log" and "MIL-HDBK-5J" in p.title


def test_ashby_index_line_has_constant_index():
    p = ashby("E-rho", index="E^0.5/rho", where="family!='Compuesto' and family!='Madera'")
    line = p.series[-1]
    values = [y ** 0.5 / x for x, y in zip(line.xs, line.ys)]
    assert values == pytest.approx([values[0]] * len(values))
    assert p.texts[0][0] == "Beryllium"


@pytest.mark.parametrize("args, message", [
    (("E",), "No conozco el diagrama"), (("E-E",), "No conozco el diagrama"),
    (("E-rho", "Sy/rho"), "tiene que usar"), (("E-rho", "E+rho"), "no es una recta"),
])
def test_ashby_errors(args, message):
    with pytest.raises(ValueError, match=message):
        ashby(*args)


@pytest.mark.parametrize("name", ["g.pdf", "g.svg"])
def test_ashby_export(only_built_in_data, name):
    p = ashby("E-rho", index="E/rho", file=str(only_built_in_data / name))
    assert (only_built_in_data / name).stat().st_size > 1000 and p.file.endswith(name)


# --- En la Hoja y en la CLI ---

def test_in_the_sheet():
    from sextant.sheet import evaluate_sheet

    lines, session = evaluate_sheet("m = material('7075-T651', t=10 [mm])\n"
                           "A = (20 [kN] / m.Sy) [mm^2]\n"
                           "ranking('E^0.5/rho', top=3)\n"
                           "ashby('E-rho', 'E^0.5/rho')")
    assert not any(line.error for line in lines), [line.error for line in lines]
    close(session["A"], 20e3 / session["m"].Sy.to("MPa").magnitude, "mm^2")
    assert "**" not in format_result(lines[2].value)


def test_curve_in_the_sheet():
    from sextant.sheet import evaluate_sheet

    lines, session = evaluate_sheet("m = material('7075-T651', t=10 [mm])\n"
                                    "tension_deformacion(m)\ntension_deformacion('AS4/3501-6')")
    assert not any(line.error for line in lines), [line.error for line in lines]
    assert lines[1].value.series[1].ys == [session["m"].row["Sy"], session["m"].row["Su"]]


def test_cli_composites_and_curve(tmp_path):
    from typer.testing import CliRunner

    from sextant.cli import app

    def run(*args):
        return CliRunner().invoke(app, ["materials", *args])

    hot = run("AS4/3501-6", "--temp", "93", "--wet").output
    assert "93.3 °C" in hot and "probeta con humedad" in hot
    assert "dirección" not in run("AS4/3501-6", "--direction", "2").stderr
    assert "2: transversal" in run("AS4/3501-6", "--direction", "2").output
    assert "Base                        B:" in run("AS4 6k/3502", "--basis", "B").output
    file = tmp_path / "curva.svg"
    assert "guardado" in run("7075-T651", "--curve", "--file", str(file)).output and file.exists()


def test_cli():
    from typer.testing import CliRunner

    from sextant.cli import app

    run = lambda *args: CliRunner().invoke(app, ["materials", *args])
    assert "Fuente: U.S. Department of Defense" in run("7075-T651", "--t", "10mm").output
    assert run("7075", "--bibtex").output.startswith("@techreport")
    assert "1.º" in run("--index", "E^0.5/rho", "--top", "3").output
    assert run("adamantium").exit_code == 1


# --- Compuestos (MIL-HDBK-17-2F) ---

def test_composite_in_the_fibre_direction():     # tabla 4.2.2(a), pág. 4-9: 75 °F, normalizado
    m = material("HITEX 33/E7K8 unidirectional tape")
    close(m.Su, 313, "ksi")
    close(m.E, 18.2e3, "ksi")
    assert m.nu == 0.310 and m.el.magnitude == pytest.approx(1.59)
    assert (m.direction, m.wet, m.basis, m.kind) == ("1", "no", "media", "media")
    close(m.rho, 1590, "kg/m^3")        # pág. 4-8
    assert m.Sy is None                 # el manual no da límite elástico
    assert "4.2.2(a" in m.reference and "MIL-HDBK-17-2F" in m.reference


def test_composite_across_the_fibre():     # tabla 4.2.2(c), pág. 4-11
    m = material("HITEX 33/E7K8 unidirectional tape", direction="2")
    close(m.Su, 6.90, "ksi")
    close(m.E, 1.25e3, "ksi")


def test_composite_hot_and_wet():     # tabla 4.2.2(e), pág. 4-13: 180 °F y 1.5 % de humedad
    m = material("HITEX 33/E7K8 unidirectional tape", temp=Q_(180, "degF"), wet=True)
    close(m.Scu, 136, "ksi")
    assert m.wet == "sí" and "1.5 % de humedad" in m.row["notes"]


def test_composite_wet_tests_go_together():     # cada ensayo describe su humedad a su manera
    m = material("T650-35/976 plain weave fabric", wet=True, temp=Q_(250, "degF"))
    assert None not in (m.E, m.Su, m.Scu, m.G, m.Ss)
    assert "1.09-1.20 % de humedad" in m.row["notes"]


def test_composite_shear_and_basis_values():     # tabla 4.2.16(e), pág. 4-151
    mean, b = material("AS4 6k/3502"), material("AS4 6k/3502", basis="b")
    close(mean.Ss, 12.6, "ksi")
    close(mean.G, 0.514e3, "ksi")
    close(b.Ss, 10.1, "ksi")
    assert b.kind == "mínimo"
    a = material("M55J 6k/954-3", basis="A")     # tabla 4.10.1(a), pág. 4-317
    close(a.Su, 250, "ksi")
    close(material("M55J 6k/954-3", basis="B").Su, 286, "ksi")


def test_composite_name_without_the_tow():
    names = {m.alloy for m in find("AS4/3502").materials}
    assert names == {"AS4 12k/3502", "AS4 6k/3502"}
    assert material("T300/934").alloy == "T-300 3k/934"


def test_composite_errors():
    with pytest.raises(ValueError, match="Hay a: -54, 24, 82 °C"):
        material("HITEX 33/E7K8 unidirectional tape", temp=500)
    with pytest.raises(ValueError, match="no tiene ensayos a otras temperaturas"):
        material("7075-T6", temp=50)


def test_rank_uses_the_fibre_direction_and_warns():
    r = rank("E^0.5/rho", top=5)
    assert r.ranking[0][1]["alloy"] == "M55J 6k/954-3" and r.mixed
    composites = [row for _, row in r.ranking if row["family"] == "Compuesto"]
    assert all(row["direction"] == "1" and row["wet"] == "no" for row in composites)
    text = format_result(r)
    assert "Un laminado real rinde menos" in text and "mezcla mínimos de diseño" in text
    across = rank("E/rho", "family=='Compuesto' and direction=='2'", top=3)
    assert all(row["direction"] == "2" for _, row in across.ranking)


def test_composite_card_says_what_was_tested():
    text = format_result(material("HITEX 33/E7K8 unidirectional tape"))
    for part in ("Carbon - epoxy", "normalizados al 60 %", "Screening", "tabla 4.2.2(d)",
                 "Rotura a compresión Scu", "no un mínimo de diseño", "Fuente:"):
        assert part in text
    assert "Límite elástico Sy" not in text
    assert "ILSS" not in format_result(material("7075-T6"))


def test_ashby_names_do_not_overlap():
    names = [name for name, _, _ in ashby("E-rho", "E^0.5/rho").texts]
    assert names[0] == "M55J 6k/954-3" and "Beryllium" not in names     # están pegados


# --- Curva de tensión-deformación ---

def test_curve_goes_through_its_data():
    m = material("2024 T3", form="Sheet", direction="LT")
    p = stress_strain(m)
    (at_yield, at_break), (sy, su) = p.series[1].xs, p.series[1].ys
    assert [name for name, _, _ in p.texts] == ["Sy", "Su"]
    young = m.row["E"] * 1000
    assert (sy, su) == (m.row["Sy"], m.row["Su"])
    assert at_yield == pytest.approx(100 * sy / young + 0.2)        # 0.2 % de deformación plástica
    assert at_break == pytest.approx(100 * su / young + m.row["el"])
    line = p.series[0]
    assert line.xs == sorted(line.xs) and line.ys[-1] == pytest.approx(su)
    slope = (line.ys[1] - line.ys[0]) / (line.xs[1] - line.xs[0]) * 100
    assert slope == pytest.approx(young, rel=1e-3)      # arranca con el módulo elástico
    assert any("NACA TN-902" in text for text in p.references)


def test_curve_says_where_the_elongation_comes_from():
    assert "el de LT" in stress_strain("7075-T651").title


def test_curve_without_elongation_is_only_elastic():
    p = stress_strain("AISI 1025 Normalized")
    assert "solo el tramo elástico" in p.title and [name for name, _, _ in p.texts] == ["Sy"]


def test_composite_curve_is_a_line():
    p = stress_strain("AS4/3501-6")
    assert len(p.series[0].xs) == 2 and "lineal hasta la rotura" in p.title


def test_curve_without_data_and_export(only_built_in_data):
    with pytest.raises(ValueError, match="no tiene los datos de la curva"):
        stress_strain("T700S 12k/3900-2")
    file = only_built_in_data / "curva.pdf"
    assert stress_strain("7075-T651", file=str(file)).file and file.stat().st_size > 1000


# --- Catálogo ---

def test_browse_by_name_family_and_filter():
    assert len(browse()) == 651
    assert {m.family for m in browse("titanio")} == {"Titanio"}
    assert all("AS4" in m.alloy for m in browse("as4"))
    assert all(m.usual["rho"] < 3000 for m in browse("rho<3000 and Sy>500"))
    assert browse("adamantium") == []


@pytest.mark.parametrize("name", ["7075-T651", "AS4/3501-6", "Ti-6Al-4V annealed", "Sitka spruce",
                                  "Sucupira Bowdichia"])
def test_call_gives_the_same_row(name):
    from sextant.sheet import evaluate_sheet

    for row in material(name).row, browse(name)[0].rows[-1]:
        text, exact = call(row)
        lines, session = evaluate_sheet(f"m = {text}")
        assert not lines[0].error, lines[0].error
        assert session["m"].row is row or not exact


def test_highlighted_material():
    row = material("7075-T651").row
    p = highlight(row, "Su-rho")
    assert [s.label for s in p.series] == ["Los demás", "Aluminio", ""]
    assert (p.series[-1].xs, p.series[-1].ys) == ([row["rho"]], [row["Su"]])
    assert p.texts[0][0] == "7075"
    composite = material("AS4/3501-6").row
    assert highlight(composite, "Sy-rho").texts == []       # sin Sy no hay punto


def test_every_variant_can_be_told_apart_by_its_text():
    from sextant.modules.materials_format import variant_text

    texts = [variant_text(row) for row in browse("AS4/3501-6 unidirectional tape (bleed)")[0].rows]
    assert "dirección 1 · 24 °C · media" in texts and any("con humedad" in t for t in texts)
    assert "base" in variant_text(material("7075-T651").row)


# --- Cerámicas ---

def test_oxide_from_the_nist_fit():     # NISTIR 6853, sección 9.1, pág. 28
    m = material("alúmina")
    close(m.E, 393 * (1 - 1.33e-4 * 23), "GPa")
    close(m.rho, 3.984, "g/cm^3")
    # E, G y ν de un material isótropo: E = 2·G·(1 + ν)
    assert m.E.magnitude == pytest.approx(2 * m.G.magnitude * (1 + m.nu), rel=2e-3)
    assert (m.Sy, m.Su, m.KIC) == (None, None, None)       # el informe no los da: no se completan


def test_ceramic_strength_and_toughness():     # J. Res. NIST 105, 709 (2000), tabla 1, pág. 717
    m = material("TiB2")
    close(m.E, 565, "GPa")
    close(m.Su, 400, "MPa")
    close(m.Scu, 1.8, "GPa")
    close(m.KIC, 6.2, "MPa*m^0.5")
    text = format_result(m)
    assert "Resistencia a flexión Su" in text and "no a tracción" in text
    assert "Límite elástico" not in text and "KIC" not in format_result(material("7075-T6"))


@pytest.mark.parametrize("name, alloy", [
    ("alumina AD-999", "Al2O3 AD-999"), ("NC-132", "Si3N4 NC-132"), ("Al2O3", "Al2O3"),
    ("nitruro de silicio AS800", "Si3N4 AS800"), ("MULLITA", "3Al2O3·2SiO2")])
def test_ceramics_by_formula_spanish_name_or_grade(name, alloy):
    assert material(name).alloy == alloy


def test_ceramics_are_not_found_by_the_metal():
    with pytest.raises(ValueError, match="No encuentro"):
        material("aluminio")        # y no el nitruro de aluminio


def test_ceramic_curve_rank_and_chart():
    curve = stress_strain("TiB2")
    assert curve.series[0].xs[-1] == pytest.approx(100 * 400 / 565e3)
    assert "a flexión" in curve.title
    assert rank("KIC/rho").ranking[0][1]["alloy"] == "Si3N4 AS800"
    assert ashby("KIC-E").series[0].label == "Cerámica"
    assert "sección 9.26, pág. 121" in reference("MgO")


# --- Corrosión ---

@pytest.mark.parametrize("name, options, sea, scc, fresh", [
    ("6061 T6", {}, 2, 3, None),                # WHOI-4-72, pág. 12; MSFC-STD-3029, tabla I-B
    ("7075 T651", {}, 0, 1, None),              # tabla III-B
    ("7075 T7351", {}, 0, 3, None),             # tabla I-B
    ("2024 T851", {"form": "Plate"}, None, 2, None),    # tabla II-C: chapa gruesa y extrusión
    ("2024 T851", {"form": "Bar"}, None, 3, None),      # tabla I-B: barra
    ("5083 O", {}, 2, 2, None), ("5083 H112", {}, 2, 3, None),
    ("Ti-6Al-4V Annealed", {}, 5, 3, None),
    ("17-4PH H1150", {}, 2, 2, 4), ("17-4PH H900", {}, 2, 2, None),
    ("AISI 1025", {}, 1, 3, 1),
    ("D6AC", {}, 1, 1, None),                   # más de 1379 MPa de rotura: tabla III-A
    ("Clad 2024 T3", {}, None, None, None),     # ningún documento lo nombra
])
def test_corrosion_ratings(name, options, sea, scc, fresh):
    m = material(name, **options)
    assert (m.sea, m.scc, m.fresh) == (sea, scc, fresh)


def test_cracking_of_low_alloy_steel_depends_on_its_strength():
    for row in find("AISI 4130").materials + find("AISI 4135").materials:
        for r in row.rows:
            assert r["scc"] == (3 if r["Su"] < 1241 else 2 if r["Su"] < 1379 else 1)


def test_corrosion_says_where_it_comes_from():
    text = format_result(material("6061-T6"))
    for part in ("En agua de mar                regular", "la mejor de las aleaciones",
                 "WHOI-4-72", "tabla I-B, pág. 31", "orientativa"):
        assert part in text, part
    assert "agua" not in format_result(material("TiB2"))
    found = format_result(find(where="sea>=5 and St>800"))
    assert "Ti-6Al-4V" in found and "WHOI-4-72" in found and "no se pueden comprobar" in found


def test_tension_a_material_can_take():
    assert material("7075-T651").St == material("7075-T651").Sy
    composite = material("AS4/3501-6")
    assert composite.St == composite.Su and material("TiB2").St is None


def test_every_corrosion_rule_is_used():
    used = {id(rule) for row in materials._rows() for rule in row["corrosion"]}
    rules = {id(r): r for group in materials._corrosion_rules().values() for r in group}.values()
    assert len(used) == len(rules) and all(r["page"] and (r["note"] or r["table"]) for r in rules)


# --- Coherencia de los datos ---

CERAMICS = {"nistir_6853": 24, "nistir_6153": 24, "jres_105_709": 1, "nasa_tm_2002_211821": 2,
            "nasa_tm_2000_210026": 1}


@pytest.mark.parametrize("source", CERAMICS)
def test_every_ceramic_row_has_origin_and_makes_sense(source):
    with open(DATA / f"{source}.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == CERAMICS[source]
    limits = {"E": (100, 750), "G": (40, 300), "nu": (0.1, 0.35), "rho": (2400, 11000),
              "Su": (300, 900), "Scu": (1500, 2000), "KIC": (1, 10)}
    for row in rows:
        assert row["family"] == "Cerámica" and row["alloy"] and row["temper"]
        assert row["notes"] and row["page"] and row["pdf_page"], row
        for name, (low, high) in limits.items():
            assert not row[name] or low <= float(row[name]) <= high, (name, row)


def test_own_wood_does_not_get_the_warnings_of_the_handbook(monkeypatch, tmp_path):
    from sextant.modules.materials_format import format_result, variant_text

    (tmp_path / "mio.csv").write_text("alloy,family,E,rho,Su,source\n"
                                      "Viga mía,Madera,11,500,40,Ensayo 2025\n", encoding="utf-8")
    monkeypatch.setattr(materials, "USER_DATA", tmp_path)
    mine = material("Viga mía")
    text = format_result(mine)
    assert "Ensayo 2025" in text and "probetas" not in text and variant_text(mine.row) == ""


# --- Polímeros (NASA TM-89104, tabla IV) ---

@pytest.mark.parametrize("name, ksi, msi", [
    ("PEEK", 14.5, 0.45), ("PEI", 15.2, 0.43), ("polisulfona", 10.2, 0.36), ("Xydar", 20, 2.4)])
def test_polymer_values(name, ksi, msi):
    row = material(name).row
    assert row["Sy"] == pytest.approx(ksi * 6.894757, rel=5e-3)
    assert row["E"] == pytest.approx(msi * 6.894757, rel=5e-3)


def test_polymers_without_density_stay_out_of_light_rankings():
    assert material("PEEK").row["St"] == material("PEEK").row["Sy"]
    assert not any(row["source_id"] == "nasa_tm_89104" for _, row in rank("E/rho", top=900).ranking)
    assert any(row["family"] == "Polímero" for _, row in rank("Sy/E", top=20).ranking)


def test_every_polymer_row_has_origin_and_makes_sense():
    with open(DATA / "nasa_tm_89104.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len({row["alloy"] for row in rows}) == 14
    for row in rows:
        assert row["family"] == "Polímero" and row["temper"] and row["notes"], row
        assert row["table"] == "tabla IV" and row["page"] == "10" and "rho" not in row
        assert 2 < float(row["E"]) < 17 and 60 < float(row["Sy"]) < 140, row
        assert 1 < float(row["el"]) <= 60, row


# --- Plásticos comunes (MIL-HDBK-700A, tabla II) ---

@pytest.mark.parametrize("name, prop, low, high, factor", [      # los rangos, en las unidades del manual
    ("HDPE", "E", 0.6, 1.8, 0.6894757), ("PP", "Su", 4300, 5500, 6.894757e-3),
    ("PC", "Su", 8000, 9500, 6.894757e-3), ("PVC rígido", "rho", 1.30, 1.58, 1000),
    ("ABS alto impacto", "el", 5, 70, 1), ("PS", "Scu", 11500, 16000, 6.894757e-3)])
def test_plastic_value_is_the_midpoint_of_its_range(name, prop, low, high, factor):
    row = material(name).row
    assert row[f"{prop}_min"] == pytest.approx(low * factor, rel=5e-3)
    assert row[f"{prop}_max"] == pytest.approx(high * factor, rel=5e-3)
    assert row[prop] == pytest.approx((low + high) / 2 * factor, rel=5e-3)
    assert row["kind"] == "calculado"


@pytest.mark.parametrize("name, alloy, similar", [
    ("PP", "PP", 5), ("polipropileno", "PP impacto", 5), ("PP con vidrio", "PP con vidrio", 1),
    ("PA66", "PA 6/6", 2), ("nailon 6", "PA 6", 3), ("teflón", "PTFE", 1), ("Nylon 6", "PA 6", 3)])
def test_plastics_by_their_usual_names(name, alloy, similar):
    m = material(name)
    assert (m.alloy, m.variants) == (alloy, similar)


def test_plastic_grades_are_listed_together():
    assert {m.alloy for m in browse("PE")} == {"LDPE", "MDPE", "HDPE", "UHMWPE"}
    assert len(browse("PP")) == len(find("PP").materials) == 5
    assert material("PP", form="vidrio").alloy == "PP con vidrio"


def test_plastic_card_shows_the_range_and_the_warning():
    from sextant.modules.materials_format import format_result

    text = format_result(material("PP"))
    assert "(1.1–1.55)" in text and "punto medio" in text and "MIL-HDBK-700A" in text
    assert "Límite elástico" not in text and "50 % de humedad" in format_result(material("PA66"))
    assert "punto medio" not in format_result(material("PEEK"))


def test_common_plastics_in_rankings_and_without_curve():
    row = material("PP").row
    assert row["St"] == row["Su"] and row["Sy"] is None
    assert any(row["family"] == "Polímero" for _, row in rank("E/rho", top=900).ranking)
    assert not rank("E/rho", where="family=='Polímero'").mixed      # ninguno es un mínimo de diseño
    with pytest.raises(ValueError, match="límite elástico"):
        stress_strain("PP")


def test_every_plastic_row_has_origin_and_makes_sense():
    limits = {"E": (0.01, 25), "rho": (880, 2250), "Su": (8, 200), "Scu": (8, 320), "el": (0.1, 800)}
    with open(DATA / "mil_hdbk_700a.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == len({row["alloy"] for row in rows}) == 56
    for row in rows:
        assert row["table"] == "tabla II" and 58 <= int(row["page"]) <= 80 and row["notes"], row
        assert int(row["pdf_page"]) == int(row["page"]) + 17 and row["rho"] and row["Su"], row
        for name, (low, high) in limits.items():
            assert not row[name] or low <= float(row[name]) <= high, (name, row)
            if row[f"{name}_min"]:
                assert float(row[f"{name}_min"]) < float(row[name]) < float(row[f"{name}_max"]), row
                assert row["kind"] == "calculado"


# --- Maderas (Wood Handbook, tablas 5–3a, 5–4a y 5–5a) ---

@pytest.mark.parametrize("name, options, expected", [
    ("White oak", {}, {"E": 12.3, "Su": 105, "Scu": 51.3, "Ss": 13.8}),
    ("White oak", {"wet": "sí"}, {"E": 8.6, "Su": 57}),
    ("Balsa", {}, {"E": 3.4, "Su": 21.6, "Scu": 14.9}),
    ("Pinus radiata", {}, None),        # el nombre botánico es un detalle, no el nombre
])
def test_wood_values(name, options, expected):
    if expected is None:
        with pytest.raises(ValueError):
            material(name, **options)
        return
    row = material(name, **options).row
    assert row["direction"] == "1" and {key: row[key] for key in expected} == expected


def test_wood_density_with_the_example_of_the_handbook():
    # Pág. 4–9: el fresno blanco, con G = 0.55 en verde, pesa 678 kg/m³ al 12 %
    assert 1000 * 0.55 / (1 - 0.265 * 0.55 * (1 - 12 / 30)) * 1.12 == pytest.approx(678, abs=4)
    dry, green = material("White oak").row, material("White oak", wet="sí").row
    assert dry["rho"] == round(1000 * 0.68 * 1.12) and green["rho"] is None


def test_wood_by_its_spanish_name_and_by_origin():
    assert material("roble blanco americano").row["alloy"] == "White oak"
    assert {m.family for m in browse("pino")} == {"Madera"}
    assert material("Sitka spruce", form="Canadá").row["table"] == "5–4a"


def test_wood_has_no_tension_strength_nor_curve():
    assert material("White oak").row["St"] is None
    assert not any(row["family"] == "Madera" for _, row in rank("St/rho", top=900).ranking)
    with pytest.raises(ValueError, match="no hay curva"):
        materials.stress_strain("White oak")


def test_every_wood_row_has_origin_and_makes_sense():
    with open(DATA / "wood_handbook.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 703 and len({row["alloy"] for row in rows}) == 194
    limits = {"1": {"E": (2, 30), "rho": (150, 1450), "Su": (10, 220), "Scu": (5, 130),
                    "Ss": (1, 25)},
              "2": {"rho": (150, 1450), "Su": (0.5, 10), "Sc": (0.5, 25)}}
    for row in rows:
        assert row["family"] == "Madera" and row["alloy"] and row["form"] and row["detail"], row
        assert row["table"] in ("5–3a", "5–4a", "5–5a") and row["page"] and row["pdf_page"]
        assert row["wet"] in ("sí", "no") and not (row["wet"] == "sí" and row["rho"]), row
        assert not row["rho"] or "ρ calculada" in row["notes"], row
        for name in ("E", "rho", "Su", "Sc", "Scu", "Ss"):
            low, high = limits[row["direction"]].get(name, (0, 0))
            assert not row[name] or low <= float(row[name]) <= high, (name, row)


def test_every_composite_row_has_origin_and_makes_sense():
    with open(DATA / "mil_hdbk_17_2f.csv", encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 289 and len({(r["alloy"], r["temper"]) for r in rows}) == 39
    limits = {"E": (5, 350), "G": (0.5, 10), "nu": (0.01, 0.5), "rho": (1400, 2000),
              "Su": (10, 2700), "Scu": (10, 2000), "Ss": (15, 200), "ILSS": (25, 170),
              "el": (0.2, 4), "temp": (-60, 320)}
    means = {}
    for row in rows:
        assert row["alloy"] and row["temper"] and row["form"] and row["temp"], row
        assert row["table"] and row["page"] and "probetas" in row["notes"], row
        assert row["basis"] in ("media", "A", "B") and row["direction"] in ("1", "2")
        for name, (low, high) in limits.items():
            assert not row[name] or low <= float(row[name]) <= high, (name, row)
        if row["basis"] == "media" and row["E"] and row["Su"] and row["el"]:    # σ ≈ E·ε, o menos
            ratio = float(row["Su"]) / (10 * float(row["E"]) * float(row["el"]))
            assert 0.5 < ratio < 1.25, row
        key = (row["alloy"], row["temper"], row["direction"], row["temp"], row["wet"])
        if row["basis"] == "media":
            means.setdefault(key, []).append(row)
        else:       # un valor A o B siempre queda por debajo de su media
            for name in ("Su", "Scu", "Ss", "ILSS"):
                assert not row[name] or any(float(row[name]) < float(mean[name])
                                            for mean in means[key] if mean[name]), row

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


def test_ashby_in_the_terminal_tells_families_apart():
    from sextant.format import format_result

    text = format_result(ashby("E-rho", "E^0.5/rho", "family!='Compuesto'"))
    families = ["Acero", "Aluminio", "Magnesio", "Titanio", "Superaleación", "Berilio", "Cobre",
                "Cerámica", "Madera"]        # los polímeros no tienen densidad
    markers = [line.split(name)[0].strip(" │┤")[-1] for name in families
               for line in [next(l for l in text.splitlines() if f" {name} " in l)]]
    assert len(set(markers)) == len(families)       # una forma para cada una
    beryllium = next(line for line in text.splitlines() if "Beryllium" in line)
    assert markers[5] in beryllium.split("Beryllium")[0][-4:]    # su punto se ve, al lado


def test_ashby_names_do_not_leave_the_chart():
    from sextant.format import format_result

    text = format_result(ashby("Sy-rho", "Sy/rho"))     # el mejor está en el borde derecho
    assert "280 Maraging" in text


def test_find_by_family_and_say_when_data_is_missing():
    found = materials.find("titanio", "rho<5000 and Sy>900").materials
    assert found and {m.family for m in found} == {"Titanio"}
    with pytest.raises(ValueError, match="no da algún dato"):
        materials.find("", "family=='Titanio' and fresh>=3")
