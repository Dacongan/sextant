"""Extrae las propiedades de las maderas del Wood Handbook (FPL-GTR-190, 2010) a filas de datos.

Herramienta de desarrollo: no forma parte del paquete. Necesita pdfplumber
(pip install pdfplumber), que no es una dependencia de Sextant.

    python tools/extraer_wood_handbook.py manual.pdf            # resumen y comparación
    python tools/extraer_wood_handbook.py manual.pdf salida.csv # escribe el CSV de Sextant

El manual da cada tabla dos veces, en unidades métricas (5–3a, 5–4a y 5–5a) y en libras y
pulgadas (5–3b, 5–4b y 5–5b). Se guardan los valores métricos y se comparan con los otros.
Si no cuadran, en la 5–3 vale el inglés, porque el manual dice que la métrica se convirtió
desde él; en las demás, el valor se deja vacío. En los dos casos se apunta en «notes».
La densidad no está en las tablas: se calcula con la densidad relativa y las ecuaciones 4–11
y 4–12 del propio manual. Ningún otro valor se completa ni se corrige.
"""

import csv
import re
import sys
from types import SimpleNamespace

import pdfplumber

PSI = 0.006894757       # MPa por lbf/in²
MSI = 6.894757          # GPa por 10⁶ lbf/in²
FIBER_SATURATION = 30   # % de humedad (figura 4–6)
# Columnas de cada tabla, en orden, detrás de la humedad. Las que no son de Sextant, con «_».
TABLES = {
    "5–3": ["_G", "MOR", "E", "_work", "_impact", "compression", "crush", "shear", "tension",
            "_hardness"],
    "5–4": ["_G", "MOR", "E", "compression", "crush", "shear"],
    "5–5": ["_G", "MOR", "E", "_work", "compression", "shear", "_hardness"],
}
NAMES = {"_G": "G", "MOR": "Su", "E": "E", "compression": "Scu", "crush": "Sc",
         "shear": "Ss", "tension": "Su"}
ORIGINS = {"AF": "África", "AM": "América", "AS": "Asia"}
COLUMNS = ["family", "alloy", "common", "form", "detail", "basis", "direction", "wet", "kind", "E",
           "rho", "Su", "Sc", "Scu", "Ss", "notes", "table", "page", "pdf_page"]
NUMBER = re.compile(r"^[\d,]*\.?\d+$")

# --- Nombres ---

# Las especies que no se nombran con «variedad + género» (Sitka + spruce).
ALONE = {"Cucumbertree", "Balsam poplar", "Pecan", "Western redcedar", "Eastern redcedar"}
FIXED = {"Balsam, poplar": "Balsam poplar", "Big-toothed": "Bigtooth", "Llomba": "Ilomba",
         "Oak": "Tropical oak"}
GENUS = {"Hickory, pecan": "hickory", "Hickory, true": "hickory", "Oak, red": "oak",
         "Oak, white": "oak", "Douglas-fir": "Douglas-fir", "Shorea, lauan–meranti group": ""}
# Nombre en español, cuando lo tiene.
SPANISH = {
    "Red alder": "aliso rojo", "Black ash": "fresno negro", "Blue ash": "fresno azul",
    "Green ash": "fresno verde", "Oregon ash": "fresno de Oregón", "White ash": "fresno blanco",
    "Bigtooth aspen": "álamo temblón de hoja dentada", "Quaking aspen": "álamo temblón americano",
    "American basswood": "tilo americano", "American beech": "haya americana",
    "Paper birch": "abedul papirífero", "Sweet birch": "abedul dulce",
    "Yellow birch": "abedul amarillo", "Butternut": "nogal blanco americano",
    "Black cherry": "cerezo negro americano", "American chestnut": "castaño americano",
    "Balsam poplar": "chopo balsámico", "Black cottonwood": "chopo negro americano",
    "Eastern cottonwood": "chopo americano", "American elm": "olmo americano",
    "Rock elm": "olmo de roca", "Slippery elm": "olmo rojo americano",
    "Hackberry": "almez americano", "Pecan": "pacana",
    "Honeylocust": "acacia de tres espinas", "Black locust": "falsa acacia",
    "Cucumbertree": "magnolio de hoja aguda", "Southern magnolia": "magnolio",
    "Bigleaf maple": "arce de hoja grande", "Black maple": "arce negro",
    "Red maple": "arce rojo", "Silver maple": "arce plateado", "Sugar maple": "arce azucarero",
    "Black oak": "roble negro americano", "Cherrybark oak": "roble americano",
    "Laurel oak": "roble laurel", "Northern red oak": "roble rojo americano",
    "Pin oak": "roble de los pantanos", "Scarlet oak": "roble escarlata",
    "Southern red oak": "roble rojo del sur", "Water oak": "roble de agua",
    "Willow oak": "roble sauce", "Bur oak": "roble de fruto grande",
    "Chestnut oak": "roble castaño", "Live oak": "roble de Virginia",
    "Overcup oak": "roble americano", "Post oak": "roble de poste",
    "Swamp chestnut oak": "roble castaño de pantano",
    "Swamp white oak": "roble blanco de pantano", "White oak": "roble blanco americano",
    "Sassafras": "sasafrás", "Sweetgum": "liquidámbar", "American sycamore": "plátano americano",
    "Black tupelo": "tupelo negro", "Water tupelo": "tupelo de agua",
    "Black walnut": "nogal negro americano", "Black willow": "sauce negro",
    "Yellow-poplar": "tulípero", "Baldcypress": "ciprés calvo",
    "Atlantic white cedar": "cedro blanco del Atlántico", "Eastern redcedar": "cedro rojo de Virginia",
    "Incense cedar": "cedro de incienso", "Northern white cedar": "tuya occidental",
    "Port-Orford cedar": "cedro de Port Orford", "Western redcedar": "cedro rojo del Pacífico",
    "Yellow cedar": "cedro amarillo de Alaska", "Coast Douglas-fir": "abeto de Douglas de la costa",
    "Interior West Douglas-fir": "abeto de Douglas del interior oeste",
    "Interior North Douglas-fir": "abeto de Douglas del interior norte",
    "Interior South Douglas-fir": "abeto de Douglas del interior sur",
    "Douglas-fir": "abeto de Douglas", "Balsam fir": "abeto balsámico",
    "California red fir": "abeto rojo de California", "Grand fir": "abeto grande",
    "Noble fir": "abeto noble", "Pacific silver fir": "abeto plateado del Pacífico",
    "Subalpine fir": "abeto subalpino", "White fir": "abeto blanco americano",
    "Eastern hemlock": "tsuga del Canadá", "Mountain hemlock": "tsuga de montaña",
    "Western hemlock": "tsuga del Pacífico", "Western larch": "alerce occidental",
    "Eastern white pine": "pino blanco americano", "Jack pine": "pino de Banks",
    "Loblolly pine": "pino taeda", "Lodgepole pine": "pino contorta",
    "Longleaf pine": "pino de hoja larga", "Pitch pine": "pino rígido", "Pond pine": "pino americano",
    "Ponderosa pine": "pino ponderosa", "Red pine": "pino rojo americano",
    "Sand pine": "pino de arena", "Shortleaf pine": "pino de hoja corta",
    "Slash pine": "pino elioti", "Spruce pine": "pino americano", "Sugar pine": "pino de azúcar",
    "Virginia pine": "pino de Virginia", "Western white pine": "pino blanco occidental",
    "Old-growth redwood": "secuoya de árbol viejo", "Young-growth redwood": "secuoya de árbol joven",
    "Black spruce": "pícea negra", "Engelmann spruce": "pícea de Engelmann",
    "Red spruce": "pícea roja", "Sitka spruce": "pícea de Sitka", "White spruce": "pícea blanca",
    "Tamarack": "alerce americano", "Mexican cypress": "ciprés mexicano",
    "Lignumvitae": "guayacán", "African mahogany": "caoba africana", "True mahogany": "caoba",
    "Tropical oak": "roble tropical", "Parana-pine": "pino de Paraná", "Caribbean pine": "pino caribe",
    "Ocote pine": "pino ocote", "Radiata pine": "pino radiata",
    "Brazilian rosewood": "palisandro de Brasil", "Indian rosewood": "palisandro de la India",
    "Spanish-cedar": "cedro americano", "Teak": "teca", "Obeche": "samba",
    "Okoume": "okume", "Purpleheart": "amaranto",
}


def species(group: str, name: str) -> str:
    """«Oak, red» y «Pin» → «Pin oak»; «Alder, red» → «Red alder»."""
    name = FIXED.get(name, name)
    if name in ALONE or name.endswith("meranti"):
        return name
    if group:
        genus = GENUS.get(group, group.lower())
        return f"{name} {genus}"
    first, comma, last = name.partition(", ")
    if not comma:
        return name
    return f"{last[0].upper()}{last[1:]} {first if '-' in first else first.lower()}"


# --- Leer una tabla ---

def lines(page) -> list[SimpleNamespace]:
    """Renglones de la página, sin las llamadas a notas (letra pequeña)."""
    found = []
    words = [w for w in page.extract_words(extra_attrs=["size"], x_tolerance=1.5) if w["size"] > 8]
    for word in sorted(words, key=lambda w: w["bottom"]):
        if not found or word["bottom"] - found[-1].y > 3:
            found.append(SimpleNamespace(y=word["bottom"], words=[]))
        found[-1].words.append(word)
    for line in found:
        line.words.sort(key=lambda w: w["x0"])
        line.x = line.words[0]["x0"]
        line.texts = [w["text"] for w in line.words]
    return found


def pages_of(pdf, table: str) -> list:
    """Páginas donde está la tabla «5–3a», también las de continuación."""
    return [page for page in pdf.pages[95:130]
            if re.search(rf"^Table {table}\. ", page.extract_text(x_tolerance=1.5), re.M)]


def number(text: str) -> float | None:
    return None if text == "—" else float(text.replace(",", ""))


def read_table(pdf, table: str) -> list[SimpleNamespace]:
    """Filas de la tabla: grupo, nombre, humedad y valores."""
    columns, rows = TABLES[table[:3]], []
    group = ""
    for page in pages_of(pdf, table):
        body = lines(page)
        printed = next(line.texts[0] for line in reversed(body)
                       if re.fullmatch(r"5–\d+", line.texts[0]))
        wood, left, opened = "", None, False
        for line in body:
            # La última: «Green» es también el nombre de un fresno.
            moisture = max((i for i, text in enumerate(line.texts)
                            if text == "Green" or re.fullmatch(r"\d\d%", text)), default=None)
            if line.texts[0] in ("Hardwoods", "Softwoods"):
                rows.append(SimpleNamespace(kind=line.texts[0]))
                opened = True
            if moisture is None:
                text = " ".join(line.texts)
                if text.startswith(("names", "Common", "of species")):
                    left, opened = line.x, True
                elif text.endswith(")") and rows and not rows[-1].kind \
                        and rows[-1].name.count("(") > rows[-1].name.count(")"):
                    rows[-1].name = wood = f"{wood} {text}"     # sigue el nombre botánico
                elif opened and left is not None and line.x < left + 3 and len(text) < 40 \
                        and not re.match("Hardwoods|Softwoods|5–", text):
                    group = text.replace("—con.", "")
                continue
            before = " ".join(line.texts[:moisture])
            values = line.texts[moisture + 1:]
            origin = values.pop() if values and values[-1] in ORIGINS else ""
            if len(values) == len(columns) - 1:      # sin densidad relativa al 12 %
                values.insert(0, "—")
            if len(values) != len(columns) or not all(NUMBER.match(v) or v == "—" for v in values):
                print(f"  fuera, pág. {printed}: {' '.join(line.texts)}")
                continue
            green = line.texts[moisture] == "Green"
            if green:
                child = line.x > left + 3
                group = group if child else ""
                wood = before
            elif before:                            # el nombre sigue en el segundo renglón
                wood = f"{wood} {before}"
                rows[-1].name = wood
            rows.append(SimpleNamespace(
                kind="", group=group, name=wood, green=green, moisture=line.texts[moisture],
                origin=origin or (rows[-1].origin if not green else ""), page=printed,
                pdf_page=page.page_number, table=table, doubts=[],
                values=dict(zip(columns, map(number, values)))))
    return rows


# --- De la tabla a Sextant ---

def density(row, green) -> tuple[int | None, str]:
    """(ρ [kg/m³] con su humedad, de dónde sale). En verde depende del agua que lleve: vacía."""
    if row.green:
        return None, ""
    x, given = int(row.moisture[:-1]), row.values["_G"]
    basic = green.values["_G"]
    if given is None and basic is None:
        return None, ""
    relative = given or basic / (1 - 0.265 * basic * (1 - x / FIBER_SATURATION))
    origin = (f"G = {given:g} al {x} %" if given else f"G = {basic:g} en verde")
    return round(1000 * relative * (1 + x / 100)), f"ρ calculada con {origin} (pág. 4–9)"


def to_csv(rows: list[SimpleNamespace]) -> list[dict]:
    """Una fila por especie, humedad y dirección (1, la de la fibra; 2, la perpendicular)."""
    out, kind, green = [], "", None
    for row in rows:
        if row.kind:
            kind = {"Hardwoods": "frondosa", "Softwoods": "conífera"}[row.kind]
            continue
        green = row if row.green else green
        name, _, botanical = row.name.partition(" (")
        if name == "Sucupira":      # dos especies distintas con el mismo nombre
            name = f"Sucupira {botanical.split()[0]}"
        name = species(row.group, name)
        v, (rho, origin) = row.values, density(row, green)
        mpa = {key: None if v.get(key) is None else round(v[key] / 1000, 2)
               for key in ("MOR", "compression", "crush", "shear", "tension", "E")}
        imported = row.table.startswith("5–5")
        common = {
            "family": "Madera", "alloy": name, "common": SPANISH.get(name, ""),
            "form": ORIGINS[row.origin] if imported else
            "Canadá" if row.table.startswith("5–4") else "Estados Unidos",
            "detail": (botanical.rstrip(")") or row.group) if imported else kind, "basis": "media",
            "wet": "sí" if row.green else "no", "kind": "media", "rho": rho,
            "table": row.table, "page": row.page, "pdf_page": row.pdf_page}
        dry = "" if row.green or row.moisture == "12%" else f"ensayo al {row.moisture[:-1]} % de humedad"
        along = {"direction": "1", "E": mpa["E"], "Su": mpa["MOR"], "Scu": mpa["compression"],
                 "Ss": mpa["shear"], "notes": "; ".join(t for t in (dry, origin, *(
                     text for name, text in row.doubts if name not in ("crush", "tension"))) if t)}
        across = {"direction": "2", "Su": mpa["tension"], "Sc": mpa["crush"],
                  "notes": "; ".join(t for t in (dry, origin, *(
                      text for name, text in row.doubts if name in ("crush", "tension"))) if t)}
        for values, needed in ((along, ("E", "Su", "Scu", "Ss")), (across, ("Su", "Sc"))):
            if any(values[key] is not None for key in needed):
                out.append(common | values)
    return out


def compare(metric: list, inches: list) -> int:
    """Compara los valores métricos con los ingleses, contando el redondeo, y cambia o vacía
    los que no cuadran. Devuelve cuántos ha comparado."""
    def key(row):
        name, _, botanical = row.name.partition(" (")
        return species(row.group, name).lower(), botanical[:4].lower(), row.moisture

    others = {key(row): row for row in inches if not row.kind}
    checked = 0
    for a in (row for row in metric if not row.kind):
        b = others.pop(key(a))
        for name, x in a.values.items():
            if name in ("_work", "_impact", "_hardness"):
                continue
            y = b.values[name]
            if y is not None:
                y = round(y * (1 if name == "_G" else MSI * 1000 if name == "E" else PSI * 1000), 2)
            if x is None and y is None:
                continue
            checked += 1
            rounding = 0 if name == "_G" else 1050 if name == "MOR" else 105
            if x is None or y is None or abs(x - y) > rounding + 0.006 * x:
                original = a.table.startswith("5–3")
                a.values[name] = y if original else None
                a.doubts.append((name, f"{NAMES[name]}, " + (
                    "de la tabla inglesa: no cuadra con la métrica" if original else
                    "vacío: la tabla métrica no cuadra con la inglesa")))
                print(f"  pág. {a.page}, {key(a)[0]} {a.moisture}, {name}: {x} ≠ {y}")
    assert not others, others.keys()
    return checked


def main():
    rows = []
    with pdfplumber.open(sys.argv[1]) as pdf:
        for table in TABLES:
            metric, inches = read_table(pdf, table + "a"), read_table(pdf, table + "b")
            print(f"Tabla {table}: {sum(not r.kind for r in metric)} filas; "
                  f"{compare(metric, inches)} valores comparados")
            rows += to_csv(metric)
    print(f"{len({r['alloy'] for r in rows})} maderas, {len(rows)} filas")
    unknown = set(SPANISH) - {r["alloy"] for r in rows}
    if unknown:
        print("Nombres en español sin madera:", unknown)
    if len(sys.argv) > 2:
        with open(sys.argv[2], "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
