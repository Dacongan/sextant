"""Genera los CSV de cerámicas (data/nistir_6853.csv, nistir_6153.csv…) a partir de lo
transcrito aquí de informes públicos del NIST y de la NASA.

Uso, desde la raíz: python tools/ceramicas.py

Los informes del NIST son escaneos y sus tablas se han copiado mirando la página, con un OCR
como segunda lectura. No se usan las bases SRD 30 y SRD 150 del NIST: tienen derechos de autor.
"""

import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "src" / "sextant" / "data"
COLUMNS = ["family", "alloy", "temper", "form", "detail", "kind", "E", "G", "nu", "rho", "Su", "Scu",
           "KIC", "notes", "table", "page", "pdf_page"]
T = 23      # °C

# Los nombres van como «fórmula y grado | nombre en español».

# NISTIR 6853: E = E0·(1 - a·T)·(1 - φ)^n (ec. 15) y B = B0·(1 - b·T)·(1 - φ)^m (ec. 16).
# (sección, página del PDF, nombre, ρ teórica [g/cm³], E0 [GPa], a [1e-4/°C], B0 [GPa], b, estimado)
OXIDES = [
    ("9.1", 32, "Al2O3 | alúmina", 3.984, 393, 1.33, 241, 0.84, ""),
    ("9.2", 49, "3Al2O3·2SiO2 | mullita", 3.17, 229, 1.17, 166, 1.16, "b"),
    ("9.4", 55, "BeO | berilia", 3.01, 386, 0.77, 350, 1.18, ""),
    ("9.8", 67, "Dy2O3 | disprosia", 8.161, 186, 1.37, 144, 1.37, "b"),
    ("9.9", 71, "Er2O3 | erbia", 8.651, 179, 1.14, 160, 1.14, ""),
    ("9.10", 77, "Gd2O3 | gadolinia", 8.348, 157, 1.46, 114, 1.47, ""),
    ("9.15", 96, "HfO2 parcialmente estabilizada | hafnia", None, 263, 2.29, 162, 2.29, "todo"),
    ("9.18", 101, "HfO2 cúbica con Pr2O3 | hafnia", None, 251, 1.21, 183, 1.21, "b"),
    ("9.19", 104, "HfO2 cúbica con Tb2O3 | hafnia", None, 229, 1.41, 186, 1.41, "b"),
    ("9.21", 108, "HfO2 cúbica | hafnia", None, 256, 1.52, 200, 1.70, "todo"),
    ("9.22", 109, "Ho2O3 | holmia", 8.414, 175, 1.08, 155, 0.98, ""),
    ("9.24", 117, "Lu2O3 | lutecia", 9.423, 204, 1.03, 161, 0.24, ""),
    ("9.25", 120, "MgAl2O4 | espinela", 3.572, 278, 1.98, 187, 1.97, ""),
    ("9.26", 125, "MgO | magnesia", 3.58, 310, 1.63, 164, 1.23, ""),
    ("9.28", 134, "Sc2O3 | escandia", 3.841, 229, 1.22, 148, 0.98, ""),
    ("9.31", 158, "Sm2O3 | samaria", 7.748, 150, 2.00, 125, 1.73, ""),
    ("9.32", 162, "ThO2 | toria", 10.0, 258, 1.68, 187, 1.66, "b"),
    ("9.33", 165, "TiO2 | titania", 4.25, 286, 1.52, 200, 2.20, "B"),
    ("9.34", 168, "Tm2O3 | tulia", 8.889, 185, 0.88, 147, 1.63, ""),
    ("9.36", 176, "YBa2Cu3O7-x | YBCO", 6.37, 150, 1.54, 69, 1.84, ""),
    ("9.38", 189, "Y2O3 | itria", 5.03, 176, 1.37, 147, 1.93, ""),
    ("9.41", 200, "Yb2O3 | iterbia", 9.2932, 199, 0.90, 155, 1.24, ""),
    ("9.43", 207, "ZrO2 monoclínica | circona", 5.6, 244, 2.86, 170, 3.19, ""),
    ("9.50", 229, "ZrO2 cúbica | circona", None, 227, 1.50, 183, 1.48, "todo"),
]
ESTIMATED = {
    "": "",
    "b": "; el informe estima b, el coeficiente de temperatura de B",
    "B": "; el informe estima el módulo volumétrico, así que G y ν son orientativos",
    "todo": "; el informe lo estima juntando los datos de varios estabilizantes",
}

# NISTIR 6153, a 23 °C. Todos los valores de una fila son de la misma probeta.
# (página, nombre, forma, KIC [MPa·m^½], método, E [GPa], ν, ρ [g/cm³])
TOUGHNESS = [
    (12, "AlN | nitruro de aluminio", "", 2.79, "SCF", 323, None, 3.26),
    (29, "Al2O3 AD-999 | alúmina", "", 3.39, "SCF", 386, 0.21, 3.96),
    (52, "B4C | carburo de boro", "", 3.08, "SCF", 455, None, 2.48),
    (79, "Pyroceram 9606 | vitrocerámica", "", 2.25, "SCF", 132, None, 2.59),
    (91, "SiC Hexoloy SA | carburo de silicio", "sinterizado", 3.01, "SCF", None, None, None),
    (94, "SiC NC-203 | carburo de silicio", "", 4.37, "SCF", 460, 0.17, 3.36),
    (96, "SiC NC-435 | carburo de silicio", "", 3.70, "SCF", 350, 0.18, 2.99),
    (107, "Si3N4 EC-141 | nitruro de silicio", "", 5.22, "SCF", 310, 0.26, 3.22),
    (108, "Si3N4 EKasin | nitruro de silicio", "", 5.22, "SCF", 315, 0.27, 3.18),
    (115, "Si3N4 NBD-200 | nitruro de silicio", "", 5.4, "SCF", 320, 0.26, 3.16),
    (118, "Si3N4 NC-350 | nitruro de silicio", "", 1.65, "SCF", 180, 0.22, 2.53),
    (119, "Si3N4 NCX-34 | nitruro de silicio", "", 6.35, "SCF", 310, 0.27, 3.37),
    (120, "Si3N4 NCX-5102 | nitruro de silicio", "", 5.36, "SCF", None, None, 3.23),
    (121, "Si3N4 NT-154 | nitruro de silicio", "", 3.70, "SCF", 320, 0.27, 3.23),
    (122, "Si3N4 NT-164 | nitruro de silicio", "", 4.0, "ICS", 306, None, 3.1),
    (123, "Si3N4 SNW-1000 | nitruro de silicio", "", 6.4, "SCF", 281, None, 3.29),
    (131, "TiC | carburo de titanio", "", 3.8, "SENB", 400, None, None),
    (132, "TiN | nitruro de titanio", "", 5.0, "SENB", 465, None, None),
    (133, "TiO2 densa | titania", "", 2.8, "ICS", 270, None, 4.21),
    (136, "WC, 0.5 % Co | carburo de wolframio", "", 8.9, "SENB", 680, None, None),
    (145, "ZrO2 cúbica, 20 % Y2O3 | circona", "", 1.6, "ICS", 233, None, 5.91),
    (145, "ZrO2 cúbica, 9 % CaO | circona", "", 2.5, "ICS", 210, None, 5.68),
    (146, "ZrO2 PSZ, 2.8 % MgO | circona", "", 4.8, "ICS", 200, None, 5.79),
    (146, "ZrO2 PSZ, 4 % CaO | circona", "", 4.0, "ICS", 210, None, 5.85),
]
METHODS = {"SCF": "grieta superficial a flexión (SCF)", "ICS": "indentación (ICS)",
           "SENB": "viga con entalla (SENB)"}

FLEXURE = "Su, a flexión en cuatro puntos: media ± desviación {} MPa"
OTHERS = {
    "jres_105_709": [
        dict(alloy="TiB2 | diboruro de titanio", form="policristalino",
             detail="ρ = 4.5 ± 0.1 g/cm³, grano de 9 ± 1 µm, a 20 °C", E=565, G=255, nu=0.108,
             rho=4500, Su=400, Scu=1800, KIC=6.2, table="1", page="717", pdf_page=9,
             notes="valores de tendencia; incertidumbre relativa: E y G 5 %, KIC 15 %, "
                   "Su 25 %, ν 70 %; la de Scu no se conoce | a flexión")],
    "nasa_tm_2002_211821": [
        dict(alloy="Si3N4 AS800 | nitruro de silicio", E=309, nu=0.27, rho=3270, Su=775, KIC=8.1,
             table="1 y 2", page="3, 5 y 9", pdf_page=7,
             notes=FLEXURE.format("775 ± 45") + "; KIC por SEPB, ± 0.3"),
        dict(alloy="Si3N4 SN282 | nitruro de silicio", E=304, nu=0.28, rho=3320, Su=595, KIC=5.5,
             table="1 y 2", page="3, 5 y 9", pdf_page=7,
             notes=FLEXURE.format("595 ± 64") + "; KIC por SEPB, ± 0.2")],
    "nasa_tm_2000_210026": [
        dict(alloy="Si3N4 NC-132 | nitruro de silicio", form="prensado en caliente", E=315, nu=0.30,
             rho=3200, Su=688, KIC=4.64, page="2", pdf_page=6,
             notes=FLEXURE.format("688 ± 129") + "; KIC por SEPB, ± 0.42")],
}


def oxide(section, pdf_page, name, density, e0, a, b0, b, estimated) -> dict:
    """Óxido sin poros a 23 °C, con G y ν a partir de E y B. | ec. 17"""
    young, bulk = e0 * (1 - a * 1e-4 * T), b0 * (1 - b * 1e-4 * T)
    shear = 3 * bulk * young / (9 * bulk - young)
    return dict(alloy=name, form="policristalino",
                detail=f"denso (0 % de porosidad), a {T} °C", E=f"{young:.4g}", G=f"{shear:.4g}",
                nu=f"{0.5 - young / (6 * bulk):.3f}", rho=round(density * 1000) if density else "",
                notes=f"ajuste del informe: E0 = {e0} GPa, B0 = {b0} GPa; ρ teórica"
                      f"{ESTIMATED[estimated]}",
                table=f"sección {section}", page=str(pdf_page - 4), pdf_page=pdf_page)


def tough(page, name, form, kic, method, young, nu, density) -> dict:
    return dict(alloy=name, form=form or "policristalino", detail=f"a {T} °C", E=young, nu=nu,
                rho=round(density * 1000) if density else "", KIC=kic,
                notes=f"KIC por {METHODS[method]}", page=str(page), pdf_page=page + 4)


def write(name: str, rows: list[dict]) -> None:
    with open(DATA / f"{name}.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, restval="", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            alloy, _, spanish = row["alloy"].partition(" | ")
            writer.writerow(row | {"family": "Cerámica", "kind": "típico", "alloy": alloy,
                                   "temper": spanish})
    print(name, len(rows))


if __name__ == "__main__":
    write("nistir_6853", [oxide(*row) for row in OXIDES])
    write("nistir_6153", [tough(*row) for row in TOUGHNESS])
    for source, rows in OTHERS.items():
        write(source, rows)
