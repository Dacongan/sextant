"""Genera las reglas de corrosión (data/whoi_4_72.csv, data/msfc_std_3029.csv y
data/remr_em_cr_1_5.csv) a partir de lo transcrito aquí de tres documentos públicos.

Uso, desde la raíz: python tools/corrosion.py

Cada regla dice a qué aleaciones del MIL-HDBK-5J se aplica una valoración. Solo se incluyen
las aleaciones, tratamientos y formas que el documento nombra: si no la nombra, no hay dato.
`temper` y `form` son expresiones regulares (el tratamiento, desde el principio del texto).
"""

import csv
from pathlib import Path

DATA = Path(__file__).parent.parent / "src" / "sextant" / "data"
COLUMNS = ["property", "alloy", "temper", "form", "su_min", "su_max", "rating", "note",
           "table", "page"]

# WHOI-4-72, págs. 11 y 12: valoración general en agua de mar.
# Inert 5, Excellent 4, Good 3, Fair 2, Poor 1, Very poor 0.
SEA = [
    ("CP-1|CP-2|CP-3|CP-4|CP-70|CP|Ti-6Al-4V", "", 5, "muy resistente a todo tipo de ataque", 11),
    ("Inconel 625", "", 4, "picaduras leves en condiciones extremas", 11),
    ("Inconel 718", "", 3, "picaduras; sin ataque si el agua se mueve a más de 0.9 m/s", 11),
    ("Inconel X-750|Inconel 600", "", 3, "picaduras moderadas", 11),
    ("AISI 301 and Related", "", 2, "picaduras graves, sobre todo bajo incrustaciones", 11),
    ("17-4PH", "", 2, "picaduras y ataque en las soldaduras", 11),
    ("C17200 Copper Beryllium", "", 2, "corrosión uniforme", 11),
    ("6061", "", 2, "picaduras; la mejor de las aleaciones de aluminio", 12),
    ("5456|5086|5083", "", 2, "picaduras", 12),
    ("5052", "", 1, "picaduras", 12),
    ("AISI 1025", "", 1, "0.25–0.38 mm/año al principio; menos de 0.13 tras 5 años", 12),
    ("AISI 4130|AISI 4135|AISI 4340|AISI 8630|AISI 8740|4330V|4335V|D6AC|Hy-Tuf|0.40C 300M|"
     "0.42C 300M", "Quenched and tempered", 1, "menos de 0.08 mm/año, y agrietamiento", 12),
    ("250 Maraging|280 Maraging", "", 1, "menos de 0.08 mm/año, y agrietamiento", 12),
    ("7075", "", 0, "picaduras graves: no se usa sin protección", 12),
]

# MSFC-STD-3029A: agrietamiento por corrosión bajo tensión en agua salada.
# Tabla I, alta (3); tabla II, media (2); tabla III, baja (1).
LOW_ALLOY = ("AISI 4130|AISI 4135|AISI 4340|AISI 8630|AISI 8740|4330V|4335V|D6AC|Hy-Tuf|"
             "0.40C 300M|0.42C 300M")
CRACKING = [    # (tabla, página, aleaciones, tratamiento, forma, Su mín., Su máx.) en MPa
    ("I-A", 30, "AISI 1025|" + LOW_ALLOY, "", "", "", 1241),
    ("II-A", 35, LOW_ALLOY, "", "", 1241, 1379),
    ("III-A", 37, LOW_ALLOY + "|5Cr-Mo-V", "", "", 1379, ""),
    ("I-A", 30, "AISI 301 and Related|A-286|9Ni-4Co-0.20C", "", "", "", ""),
    ("I-A", 30, "AM-355", "SCT ?1000", "", "", ""),
    ("II-A", 35, "AM-350|AM-355", "SCT ?850", "", "", ""),
    ("I-A", 30, "Custom 450|Custom 455|15-5PH", "H1[01]", "", "", ""),
    ("II-A", 35, "Custom 450|Custom 455|15-5PH", "H9", "", "", ""),
    ("II-A", 35, "PH13-8Mo|17-4PH|9Ni-4Co-0.30C", "", "", "", ""),
    ("III-A", 37, "PH15-7Mo|17-7PH", "TH1050", "", "", ""),
    ("III-A", 37, "250 Maraging|280 Maraging", "Maraged at 900", "", "", ""),
    # Aluminio
    ("I-B", 31, "5052|5454|6013|6061|6151|356.0|A356.0|359.0", "", "", "", ""),
    ("I-B", 31, "5083|5086|5456", "H11[1267]|H323|H343", "", "", ""),
    ("II-C", 36, "5083|5086|5456", "O|H321|H3[2468]", "", "", ""),
    ("I-B", 31, "2219", "T[68]", "", "", ""),
    ("I-B", 31, "2618|355.0|C355.0", "T6", "", "", ""),
    ("I-B", 31, "7049|7049/7149|7050|7075|7475", "T73", "", "", ""),
    ("II-C", 36, "2124", "T8", "Plate", "", ""),
    ("II-C", 36, "7050|7175", "T74|T76", "", "", ""),
    ("II-C", 36, "7075|7475", "T76", "", "", ""),
    ("III-B", 38, "2014|2017", "", "", "", ""),
    ("III-B", 38, "2024", "T[34]", "", "", ""),
    ("III-B", 38, "2024", "T62", "[Pp]late", "", ""),
    ("I-B", 31, "2024", "T8", "Bar and rod", "", ""),
    ("II-C", 36, "2024", "T8", "Plate|Extru", "", ""),
    ("II-C", 36, "2024", "T6", "Bar and rod|Extru", "", ""),
    ("III-B", 38, "7075|7175|7475", "T6", "", "", ""),
    # Magnesio, cobre, níquel, titanio y cobalto
    ("II-B", 35, "AZ31B|ZK60A", "", "", "", ""),
    ("III-D", 39, "AZ61A", "", "", "", ""),
    ("I-C", 32, "Copper Beryllium|C17200 Copper Beryllium", "T[FH]", "", "", ""),
    ("I-D", 33, "Hastelloy X|Inconel 718|Inconel X-750|René 41|Waspaloy", "", "", "", ""),
    ("I-D", 33, "Inconel 600|Inconel 625", "Annealed", "", "", ""),
    ("I-E", 34, "L-605|HS 188|Ti-5Al-2.5Sn|Ti-6Al-4V|Ti-10V-2Fe-3Al|Ti-13V-11Cr-3Al", "", "", "", ""),
    ("I-E", 34, "MP35N|MP159", "Solution treated, cold drawn, and aged", "", "", ""),
]
LEVEL = {"I": 3, "II": 2, "III": 1}

# REMR TN EM-CR-1.5: en ríos y embalses. La nota no da una escala: la valoración es la lectura
# que hace Sextant, y la explicación (note) dice en qué se basa.
FRESH = [
    ("AISI 301 and Related", "", 4,
     "la nota da «excelente» para la serie 300 en casi toda el agua dulce, si hay menos de "
     "1000 ppm de cloruros", "", 1),
    ("17-4PH", "H1150", 4, "comparable al 304 en sus grados de menor resistencia", "", 2),
    ("Custom 450", "", 4, "parecida a la del 304", "", 2),
    ("AISI 1025", "", 1,
     "0.03 mm/año y picaduras de hasta 1.4 mm en 8 años en el Misisipi", "1", 2),
]


def rule(name, alloy, temper, rating, note, table, page, form="", low="", high="") -> dict:
    return dict(zip(COLUMNS, (name, alloy, temper, form, low, high, rating, note, table, page)))


def write(name: str, rules: list[dict]) -> None:
    with open(DATA / f"{name}.csv", "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rules)
    print(name, len(rules))


if __name__ == "__main__":
    write("whoi_4_72", [rule("sea", alloy, temper, rating, note, "", page)
                        for alloy, temper, rating, note, page in SEA])
    write("msfc_std_3029", [
        rule("scc", alloy, temper, LEVEL[table.partition("-")[0]], "", f"tabla {table}", page, form, low, high)
        for table, page, alloy, temper, form, low, high in CRACKING])
    write("remr_em_cr_1_5", [rule("fresh", *row) for row in FRESH])
