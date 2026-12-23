"""Genera data/nasa_tm_89104.csv, los termoplásticos de altas prestaciones de la NASA, a partir
de lo transcrito aquí de las tablas III (pág. 9) y IV (pág. 10) del informe.

Uso, desde la raíz: python tools/polimeros.py

El informe es un escaneo y sus tablas se han copiado mirando la página. No da la densidad: se deja
vacía, y por eso estos plásticos no entran en los índices con rho.
"""

import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "src" / "sextant" / "data"
COLUMNS = ["family", "alloy", "temper", "form", "detail", "kind", "E", "Sy", "el", "notes", "table",
           "page", "pdf_page"]
KSI = 6.894757      # MPa por ksi
FLEXURE = "E a flexión"
ABOUT = "E aproximado"
MORE = "se alarga más de lo que se indica"

# (nombre, en español, Sy [ksi], E [ksi], alargamiento en la rotura [%], Tg [°C], Tm [°C], avisos)
PLASTICS = [
    ("PEEK", "polieteretercetona", 14.5, 450, 40, 143, 343, [ABOUT, MORE]),
    ("PXM 8505", "poliarilencetona", 12.7, 360, 13, 265, None, []),
    ("PPS", "polisulfuro de fenileno", 12.0, 630, 5, 90, 290, []),
    ("PAS-2", "polisulfuro de arileno", 14.5, 470, 7.3, 215, None, [FLEXURE]),
    ("Torlon C", "poliamida-imida (PAI)", 20.0, 550, 15, 275, None, []),
    ("Torlon PIX638/696", "poliamida-imida (PAI)", 13.0, 400, 30, 243, None,
     ["en la tabla III figura como AIX638/696"]),
    ("Ultem 1000", "polieterimida (PEI)", 15.2, 430, 60, 217, None, []),
    ("Avimid K-III", "poliimida (PI)", 14.8, 546, 14, 251, None, []),
    ("LARC-TPI", "poliimida (PI)", 17.3, 540, 4.8, 264, None, []),
    ("PISO2", "poliimidasulfona", 9.1, 719, 1.3, 273, None, []),
    ("Udel P-1700", "polisulfona (PSU)", 10.2, 360, 50, 190, None, [MORE]),
    ("Radel A400", "poliarilsulfona", 10.4, 310, 60, 220, None, []),
    ("Victrex PES 4100G", "polietersulfona (PES)", 12.2, 380, 40, 230, None, [FLEXURE, MORE]),
    ("Xydar SRT-300", "poliéster", 20.0, 2400, 4.9, 350, 421, []),
]


def plastic(name, spanish, strength, young, elongation, glass, melting, remarks) -> dict:
    temperatures = f"Tg = {glass} °C" + (f" y Tm = {melting} °C" if melting else "")
    return dict(family="Polímero", alloy=name, temper=spanish, form="resina sin refuerzo",
                detail="a 25 °C", kind="típico", E=f"{young * KSI / 1000:.3g}",
                Sy=f"{strength * KSI:.3g}", el=elongation,
                notes="; ".join(["a tracción", *remarks, f"{temperatures} (tabla III)"]),
                table="tabla IV", page="10", pdf_page=11)


if __name__ == "__main__":
    with open(DATA / "nasa_tm_89104.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(plastic(*row) for row in PLASTICS)
    print("nasa_tm_89104", len(PLASTICS))
