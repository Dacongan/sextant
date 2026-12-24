"""Genera data/mil_hdbk_700a.csv, los plásticos comunes del MIL-HDBK-700A (1975), a partir de lo
transcrito aquí de su tabla II (págs. 58 a 80).

Uso, desde la raíz: python tools/plasticos.py

El manual es un escaneo sin texto: los valores se han copiado mirando cada página. Casi todos son
rangos. El CSV guarda el mínimo y el máximo (columnas _min y _max) y, como valor, el punto medio.
Lo que no se lee bien o parece una errata se deja vacío y se dice en las notas.
"""

import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "src" / "sextant" / "data"
PSI = 6.894757e-3       # MPa por psi
FACTORS = {"E": 1e5 * PSI / 1000, "rho": 1000, "Su": PSI, "Scu": PSI, "el": 1}      # a GPa, kg/m³, MPa y %
DIGITS = {"rho": 4, "el": 4}        # cifras significativas; en las demás, 3
COLUMNS = ["family", "alloy", "temper", "form", "kind",
           *[f"{name}{end}" for name in FACTORS for end in ("", "_min", "_max")],
           "notes", "table", "page", "pdf_page"]
PLAIN, GLASS = "sin refuerzo", "con fibra de vidrio"
FLEXURE = "E a flexión"
CRUSHED = "Scu al 10 % de deformación"
DRY = "en seco"

# (nombre, en español, forma, página, densidad relativa, resistencia a tracción [psi],
#  alargamiento [%], módulo [10⁵ psi], resistencia a compresión [psi], avisos)
# Un rango es (mínimo, máximo); None es que el manual no da el dato.
PLASTICS = [
    ("ABS extrusión", "acrilonitrilo-butadieno-estireno (ABS)", PLAIN, 58,
     (1.02, 1.06), (4000, 7000), (20, 110), (2.3, 3.8), (5200, 10200), []),
    ("ABS alto impacto", "acrilonitrilo-butadieno-estireno (ABS)", PLAIN, 58,
     (1.01, 1.04), (4400, 7500), (5, 70), (2.3, 3.3), (4500, 8000), []),
    ("ABS impacto medio", "acrilonitrilo-butadieno-estireno (ABS)", PLAIN, 58,
     (1.03, 1.06), (6500, 7500), (5, 25), (3.0, 4.5), None,
     ["Scu vacío: el rango del manual (1800-12500 psi) parece una errata"]),
    ("ABS resistente al calor", "acrilonitrilo-butadieno-estireno (ABS)", PLAIN, 58,
     (1.05, 1.08), (6500, 8000), (3, 20), (2.9, 4.2), (7200, 10000), []),
    ("ABS ignífugo", "acrilonitrilo-butadieno-estireno (ABS)", PLAIN, 58,
     (1.16, 1.21), (5000, 8000), (5, 25), (2.2, 4.0), (6500, 7500), []),
    ("ABS 20-40 % vidrio", "acrilonitrilo-butadieno-estireno (ABS)", GLASS, 58,
     (1.23, 1.36), (8500, 19000), (2.5, 3.0), (5.9, 10.3), (12000, 22000), []),
    ("POM homopolímero", "poliacetal (POM, acetal)", PLAIN, 59,
     1.42, 10000, (25, 75), 5.2, 18000, [CRUSHED]),
    ("POM copolímero", "poliacetal (POM, acetal)", PLAIN, 59,
     1.41, 8800, (40, 75), 4.1, 16000, [CRUSHED]),
    ("POM homopolímero 20 % vidrio", "poliacetal (POM, acetal)", GLASS, 59,
     1.56, (8500, 11000), (2, 7), 10.0, 18000, [CRUSHED]),
    ("POM copolímero 25 % vidrio", "poliacetal (POM, acetal)", GLASS, 59,
     1.61, 18500, 3, 12.5, 17000, [CRUSHED]),
    ("PMMA colado", "metacrilato (PMMA, acrílico)", PLAIN, 60,
     (1.17, 1.20), (8000, 11000), (2, 7), (3.5, 4.5), (11000, 19000), []),
    ("PMMA moldeo", "metacrilato (PMMA, acrílico)", PLAIN, 60,
     (1.17, 1.20), (7000, 11000), (2, 10), (3.8, 4.5), (12000, 18000), []),
    ("CA", "acetato de celulosa (CA)", PLAIN, 62,
     (1.22, 1.34), (1900, 9000), (6, 70), (0.65, 4.0), (2000, 36000), []),
    ("CAB", "acetato butirato de celulosa (CAB)", PLAIN, 63,
     (1.15, 1.22), (2600, 6900), (40, 88), (0.5, 2.0), (2100, 22000), []),
    ("Epoxi colada", "resina epoxi (EP)", PLAIN, 63,
     (1.11, 1.40), (4000, 13000), (3, 6), 3.5, (15000, 25000), []),
    ("PTFE", "politetrafluoroetileno (PTFE, teflón)", PLAIN, 65,
     (2.14, 2.20), (2000, 5000), (200, 400), 0.58, 1700, []),
    ("FEP", "etileno-propileno fluorado (FEP)", PLAIN, 65,
     (2.12, 2.17), (2700, 3100), (250, 330), 0.5, 2200, []),
    ("PVDF", "polifluoruro de vinilideno (PVDF)", PLAIN, 65,
     (1.75, 1.78), (5500, 7400), (100, 300), 1.2, 8680, []),
    ("Melamina", "melamina-formaldehído (MF)", "con celulosa", 65,
     (1.47, 1.52), (7000, 13000), (0.6, 0.9), (12.0, 14.0), (40000, 45000), []),
    ("PA 6/6", "nailon 6/6 (PA66, poliamida 66)", PLAIN, 67,
     (1.13, 1.15), 12000, 60, 4.20, 15000,
     [FLEXURE, DRY, dict(Su=11000, el=300, E=1.85)]),
    ("PA 6/6 33 % vidrio", "nailon 6/6 (PA66, poliamida 66)", GLASS, 67,
     1.38, 28000, 3, 13, 29400, [FLEXURE, DRY, dict(Su=22000, el=5)]),
    ("PA 6", "nailon 6 (PA6, poliamida 6)", PLAIN, 67,
     (1.12, 1.14), (10000, 11800), 200, 3.95, 13000, [FLEXURE, DRY, dict(el=300, E=1.4)]),
    ("PA 6 colado", "nailon 6 (PA6, poliamida 6)", PLAIN, 67,
     (1.15, 1.17), (11000, 14000), (30, 320), (3.5, 4.5), None, []),
    ("PA 6 30-35 % vidrio", "nailon 6 (PA6, poliamida 6)", GLASS, 67,
     (1.35, 1.42), 25000, 3, 14.5, 19000, [DRY, dict(Su=13000, E=8.0)]),
    ("PA 6/12", "nailon 6/12 (PA612, poliamida 612)", PLAIN, 67,
     (1.06, 1.08), 8800, 150, 2.9, None, [DRY, dict(el=340, E=1.8)]),
    ("PA 6/10", "nailon 6/10 (PA610, poliamida 610)", PLAIN, 68,
     (1.07, 1.09), 8500, 85, 2.8, None, [DRY, dict(Su=7100, el=300, E=1.6)]),
    ("PA 11", "nailon 11 (PA11, poliamida 11)", PLAIN, 68,
     (1.03, 1.05), 8000, 300, 1.85, None, []),
    ("PA 12", "nailon 12 (PA12, poliamida 12)", PLAIN, 68,
     (1.01, 1.02), (8000, 9250), 300, 1.8, None, []),
    ("Fenólica", "fenol-formaldehído (PF, baquelita)", PLAIN, 69,
     (1.25, 1.30), (7000, 8000), (1.0, 1.5), (7.5, 10.0), (10000, 30000), []),
    ("Fenólica con serrín", "fenol-formaldehído (PF, baquelita)", "con serrín y algodón", 69,
     (1.34, 1.45), (5000, 9000), (0.4, 0.8), (8.0, 17.0), (22000, 36000), []),
    ("Fenólica con vidrio", "fenol-formaldehído (PF, baquelita)", GLASS, 69,
     (1.69, 1.95), (5000, 18000), 0.2, (19.0, 33.0), (16000, 70000), []),
    ("PPO", "polióxido de fenileno (PPO, PPE)", PLAIN, 70,
     (1.06, 1.10), (7800, 9600), (50, 60), (3.55, 3.80), (16000, 16400), ["resina a base de PPO"]),
    ("PPO 20-30 % vidrio", "polióxido de fenileno (PPO, PPE)", GLASS, 70,
     (1.21, 1.36), (14500, 17000), (4, 6), (9.25, 12.0), (17600, 17900), ["resina a base de PPO"]),
    ("PC", "policarbonato (PC)", PLAIN, 71,
     1.2, (8000, 9500), (100, 130), (3.0, 3.5), 12500, []),
    ("PC 10-40 % vidrio", "policarbonato (PC)", GLASS, 71,
     (1.24, 1.52), (12000, 25000), (0.9, 5.0), (5.0, 17.0), (13000, 21000), []),
    ("PC/ABS", "mezcla de policarbonato y ABS", PLAIN, 72,
     (1.10, 1.20), (7500, 8300), (10, 150), (3.0, 3.8), (8500, 11000), []),
    ("Poliéster termoplástico", "poliéster aromático (PBT, PET)", PLAIN, 72,
     (1.31, 1.38), 8200, (50, 300), 2.8, (8600, 14500), ["el manual no separa PBT y PET"]),
    ("Poliéster termoplástico 30 % vidrio", "poliéster aromático (PBT, PET)", GLASS, 72,
     1.52, (17000, 19000), (2, 4), 13, (18000, 23500), ["el manual no separa PBT y PET"]),
    ("Poliéster insaturado", "resina de poliéster (UP)", PLAIN, 73,
     (1.10, 1.46), (6000, 13000), None, (3.0, 6.4), (13000, 30000),
     ["el vacío: el manual solo da un tope del 5 %"]),
    ("LDPE", "polietileno de baja densidad (PEBD, PE)", PLAIN, 74,
     (0.910, 0.925), (600, 2300), (90, 800), (0.14, 0.38), None, []),
    ("MDPE", "polietileno de media densidad (PEMD, PE)", PLAIN, 74,
     (0.926, 0.940), (1200, 3500), (50, 600), (0.25, 0.55), None,
     ["Scu vacío: la cifra del manual no se entiende"]),
    ("HDPE", "polietileno de alta densidad (PEAD, PE)", PLAIN, 74,
     (0.941, 0.965), (3100, 5500), (20, 1300), (0.6, 1.8), (2700, 3600), []),
    ("UHMWPE", "polietileno de ultra alto peso molecular (PE)", PLAIN, 75,
     0.94, (2500, 3500), (300, 500), (0.20, 1.10), None, []),
    ("EVA", "etileno-acetato de vinilo (EVA)", PLAIN, 75,
     (0.920, 0.960), (1440, 2800), (550, 900), (0.02, 0.12), None, []),
    ("PP", "polipropileno (PP)", PLAIN, 76,
     (0.902, 0.910), (4300, 5500), (200, 700), (1.60, 2.25), (5500, 8000), []),
    ("PP copolímero", "polipropileno (PP)", PLAIN, 76,
     (0.890, 0.905), (2900, 4500), (200, 700), (1.0, 1.7), (3700, 8000), []),
    ("PP impacto", "polipropileno (PP)", PLAIN, 76,
     (0.890, 0.91), (2800, 4400), (350, 500), (1.0, 1.7), (4000, 6500), ["modificado con caucho"]),
    ("PP carga mineral", "polipropileno (PP)", "con carga mineral", 76,
     (1.0, 1.3), (4500, 8200), (3, 20), (4.0, 8.0), None, []),
    ("PP con vidrio", "polipropileno (PP)", GLASS, 76,
     (1.05, 1.24), (6000, 14500), (2.0, 3.6), (4.5, 9.0), (5500, 7000), []),
    ("PS", "poliestireno (PS)", PLAIN, 77,
     (1.04, 1.09), (5000, 12000), (1.0, 2.5), (4.0, 6.0), (11500, 16000), []),
    ("PS alto impacto", "poliestireno (PS, HIPS)", PLAIN, 77,
     (1.04, 1.10), (1500, 7000), (2, 90), (1.4, 5.0), (4000, 9000), []),
    ("PS 20-30 % vidrio", "poliestireno (PS)", GLASS, 77,
     (1.20, 1.33), (9000, 15000), (0.75, 1.30), (8.4, 12.9), (13500, 18000), []),
    ("SAN", "estireno-acrilonitrilo (SAN)", PLAIN, 77,
     (1.075, 1.100), (9000, 12000), (1.5, 3.7), (4.0, 5.6), (14000, 17000), []),
    ("Urea", "urea-formaldehído (UF)", "con celulosa", 79,
     (1.47, 1.52), (5500, 13000), (0.5, 1.0), (10.0, 15.0), (25000, 45000), []),
    ("PVC rígido", "policloruro de vinilo (PVC)", PLAIN, 79,
     (1.30, 1.58), (6000, 7500), (40, 80), (3.5, 6.0), (8000, 13000), []),
    ("PVC flexible", "policloruro de vinilo (PVC)", PLAIN, 79,
     (1.16, 1.35), (1500, 3500), (200, 450), None, (900, 1700), ["cambia con el plastificante"]),
]


def cells(name: str, value) -> dict:
    """Las tres columnas de una propiedad, en SI: el valor (el punto medio de un rango), _min y _max."""
    if value is None:
        return {}
    digits = DIGITS.get(name, 3)
    if not isinstance(value, tuple):
        return {name: f"{value * FACTORS[name]:.{digits}g}"}
    low, high = (limit * FACTORS[name] for limit in value)
    return {name: f"{(low + high) / 2:.{digits}g}", f"{name}_min": f"{low:.{digits}g}",
            f"{name}_max": f"{high:.{digits}g}"}


def remark(item) -> str:
    """Un aviso; los datos de un nailon con humedad son un diccionario."""
    if isinstance(item, str):
        return item
    units = {"E": "GPa", "Su": "MPa", "el": "%"}
    return "al 50 % de humedad relativa: " + ", ".join(
        f"{name} = {item[name] * FACTORS[name]:.3g} {units[name]}" for name in units if name in item)


def plastic(name, spanish, form, page, density, tensile, elongation, young, crushing, remarks) -> dict:
    values = {"E": young, "rho": density, "Su": tensile, "Scu": crushing, "el": elongation}
    ranges = any(isinstance(value, tuple) for value in values.values())
    row = dict(family="Polímero", alloy=name, temper=spanish, form=form,
               kind="calculado" if ranges else "típico",
               notes="; ".join(["ASTM D638 (E, el y Su), D695 (Scu) y D792 (ρ)", *map(remark, remarks)]),
               table="tabla II", page=page, pdf_page=page + 17)
    for prop, value in values.items():
        row |= cells(prop, value)
    return row


if __name__ == "__main__":
    with open(DATA / "mil_hdbk_700a.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(plastic(*row) for row in PLASTICS)
    print("mil_hdbk_700a", len(PLASTICS))
