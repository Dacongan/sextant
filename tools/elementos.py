"""Prepara src/sextant/data/elements.csv con los datos de la tabla periódica.

Herramienta de desarrollo: no forma parte del paquete. Junta tres fuentes ya descargadas
en una carpeta (nada se escribe de memoria, salvo los nombres en español):

- ciaaw.html    https://www.ciaaw.org/abridged-atomic-weights.htm   (masas atómicas)
- aw.txt        https://physics.nist.gov/cgi-bin/Compositions/stand_alone.pl?ele=&ascii=ascii2&isotype=some
                (número másico de los que no tienen masa estándar)
- ie.txt        https://physics.nist.gov/cgi-bin/ASD/ie.pl  (H-Og I, format=3: ionización)
- pubchem.csv   https://pubchem.ncbi.nlm.nih.gov/rest/pug/periodictable/CSV  (lo demás)

    python tools/elementos.py carpeta src/sextant/data/elements.csv
"""

import csv
import html
import re
import sys
from pathlib import Path

NAMES = """Hidrógeno Helio Litio Berilio Boro Carbono Nitrógeno Oxígeno Flúor Neón Sodio Magnesio
Aluminio Silicio Fósforo Azufre Cloro Argón Potasio Calcio Escandio Titanio Vanadio Cromo Manganeso
Hierro Cobalto Níquel Cobre Zinc Galio Germanio Arsénico Selenio Bromo Kriptón Rubidio Estroncio
Itrio Circonio Niobio Molibdeno Tecnecio Rutenio Rodio Paladio Plata Cadmio Indio Estaño Antimonio
Telurio Yodo Xenón Cesio Bario Lantano Cerio Praseodimio Neodimio Prometio Samario Europio Gadolinio
Terbio Disprosio Holmio Erbio Tulio Iterbio Lutecio Hafnio Tantalio Wolframio Renio Osmio Iridio
Platino Oro Mercurio Talio Plomo Bismuto Polonio Astato Radón Francio Radio Actinio Torio
Protactinio Uranio Neptunio Plutonio Americio Curio Berkelio Californio Einstenio Fermio Mendelevio
Nobelio Lawrencio Rutherfordio Dubnio Seaborgio Bohrio Hasio Meitnerio Darmstatio Roentgenio
Copernicio Nihonio Flerovio Moscovio Livermorio Teneso Oganesón""".split()
CATEGORIES = {
    "Actinide": "Actínido", "Alkali metal": "Metal alcalino",
    "Alkaline earth metal": "Metal alcalinotérreo", "Halogen": "Halógeno",
    "Lanthanide": "Lantánido", "Metalloid": "Semimetal", "Noble gas": "Gas noble",
    "Nonmetal": "No metal", "Post-transition metal": "Metal del bloque p",
    "Transition metal": "Metal de transición"}
STATES = {"Gas": "Gas", "Liquid": "Líquido", "Solid": "Sólido",
          "Expected to be a Gas": "Gas (previsto)", "Expected to be a Solid": "Sólido (previsto)"}
KINDS = {"(": "calculado", "[": "estimado", "": "medido"}   # así los marca el NIST
# Valores de PubChem que otra base (mendeleev) no confirma: difieren más de un 5 %
# (2 % en la fusión). Se dejan vacíos.
UNCONFIRMED = {"EA": {"Fe", "Ga", "Ge", "Sn", "La", "Ce", "Tl"}, "rho": {"Am", "Bk"},
               "Tm": {"Bk"}}
NOBLE = [0, 2, 10, 18, 36, 54, 86, 118]
FIELDS = ["Z", "symbol", "name", "mass", "mass_number", "group", "period", "block", "category",
          "state", "config", "oxidation", "EN", "radius", "IE", "IE_kind", "EA", "Tm", "Tb",
          "rho", "year"]


def place(z: int) -> tuple:
    """(grupo, periodo, bloque). Lu y Lr van en el grupo 3 y La-Yb y Ac-No en el bloque f."""
    period = next(i for i, last in enumerate(NOBLE) if z <= last)
    order, length = z - NOBLE[period - 1], NOBLE[period] - NOBLE[period - 1]
    if z == 2:
        return 18, 1, "s"
    if order <= 2:
        return order, period, "s"
    if length == 32 and order <= 16:
        return "", period, "f"
    group = 18 - (length - order)
    return group, period, "p" if group > 12 else "d"


def weights(folder: Path) -> dict:
    text = (folder / "ciaaw.html").read_text(encoding="utf-8", errors="replace")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", text, re.S):
        cells = [html.unescape(re.sub("<[^>]+>", "", c)).strip()
                 for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if cells and cells[0].isdigit() and cells[3][0].isdigit():
            out[int(cells[0])] = cells[3].split("±")[0].strip()
    return out


def mass_numbers(folder: Path) -> dict:
    text = (folder / "aw.txt").read_text(encoding="utf-8", errors="replace")
    found = re.findall(r"Atomic Number = (\d+)(?:(?!Atomic Number).)*?"
                       r"Standard Atomic Weight = \[(\d+)\]", text, re.S)
    return {int(z): a for z, a in found}


def ionization(folder: Path) -> dict:
    out = {}
    for line in (folder / "ie.txt").read_text(encoding="utf-8").splitlines():
        cells = [c.strip('"') for c in line.split("\t")]
        if cells[0].isdigit() and cells[3]:
            out[int(cells[0])] = (f"{float(cells[3]):.6g}", KINDS[cells[2]])
    return out


def main() -> None:
    folder = Path(sys.argv[1])
    mass, numbers, energy = weights(folder), mass_numbers(folder), ionization(folder)
    with open(folder / "pubchem.csv", encoding="utf-8", newline="") as file:
        raw = list(csv.DictReader(file))
    rows = []
    for r, name in zip(raw, NAMES, strict=True):
        z, symbol = int(r["AtomicNumber"]), r["Symbol"]
        group, period, block = place(z)
        density = f"{float(r['Density']) * 1000:.5g}" if r["Density"] else ""
        row = {
            "Z": z, "symbol": symbol, "name": name, "mass": mass.get(z, ""),
            "mass_number": "" if z in mass
            else numbers.get(z) or round(float(r["AtomicWeight"])), "group": group,
            "period": period, "block": block, "category": CATEGORIES[r["GroupBlock"]],
            "state": STATES[r["StandardState"]],
            "config": re.sub(r"\]\s*", "] ", r["ElectronConfiguration"])
            .replace("(predicted)", "(prevista)").replace("(calculated)", "(calculada)").strip(),
            "oxidation": r["OxidationStates"], "EN": r["Electronegativity"],
            "radius": r["AtomicRadius"], "IE": energy.get(z, ("", ""))[0],
            "IE_kind": energy.get(z, ("", ""))[1], "EA": r["ElectronAffinity"],
            "Tm": r["MeltingPoint"], "Tb": r["BoilingPoint"], "rho": density,
            "year": r["YearDiscovered"].replace("Ancient", "Antigüedad")}
        for field, symbols in UNCONFIRMED.items():
            if symbol in symbols:
                row[field] = ""
        rows.append(row)
    with open(sys.argv[2], "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} elementos en {sys.argv[2]}")


if __name__ == "__main__":
    main()
