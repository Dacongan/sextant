"""Extrae las tablas de propiedades del MIL-HDBK-17-2F (PDF) a filas de datos.

Herramienta de desarrollo: no forma parte del paquete. Necesita pdfplumber
(pip install pdfplumber), que no es una dependencia de Sextant.

    python tools/extraer_mil_hdbk_17_2f.py 17-2f.pdf 80 222     # enseña esas páginas del PDF
    python tools/extraer_mil_hdbk_17_2f.py 17-2f.pdf            # resumen y lo que queda fuera
    python tools/extraer_mil_hdbk_17_2f.py 17-2f.pdf salida.csv # escribe el CSV de Sextant

Cómo lee una tabla: cada página es un ensayo (tracción en la dirección 1…) y cada columna,
una condición (temperatura y humedad). Las filas van en bloques que empiezan en «Mean»: la
resistencia, el módulo, el coeficiente de Poisson y la deformación. Si la columna da el valor
normalizado y el medido, se toma el normalizado, que es el que recomienda el manual para
comparar. Ningún valor se completa ni se corrige: lo dudoso se apunta en «problems».
"""

import csv
import re
import sys
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import pdfplumber

FIRST, LAST = 72, 455       # páginas del PDF con tablas de datos (capítulos 4 a 10)
KSI = 6.894757              # MPa por ksi, y GPa por Msi
ROWS = ("Mean", "Minimum", "Maximum", "C.V.(%)", "A-value/B-value", "B-value", "Distribution", "C1",
        "C2", "No. Specimens", "No. Batches", "Data Class")
# Título del ensayo → (dirección, {bloque: propiedad}).
TESTS = {
    "Tension, 1-axis": ("1", {"F": "Su", "E": "E", "ν": "nu", "ε": "el"}),
    "Tension, 2-axis": ("2", {"F": "Su", "E": "E", "ν": "nu", "ε": "el"}),
    "Compression, 1-axis": ("1", {"F": "Scu"}),
    "Compression, 2-axis": ("2", {"F": "Scu"}),
    "Shear, 12-plane": ("12", {"F": "Ss", "G": "G"}),
    "SBS, 31-plane": ("1", {"F": "ILSS"}),
    "SBS, 13-axis": ("1", {"F": "ILSS"}),      # pág. PDF 427; su resumen lo llama 31-plane
}
STRENGTHS = ("Su", "Scu", "Ss", "ILSS")
CLASSES = ("A75", "A55", "B30", "B18", "Mean", "Interim", "Screening")
NUMBER = re.compile(r"^(\d+\.?\d*|\.\d+)$")     # el manual escribe también «90.» y «.47»
# Nombres mal escritos en las tablas → como salen en el índice del propio manual (pág. iv).
FIXED_NAMES = {"3k 976": "3k/976", "AS4/E7K8 plain": "AS4 3k/E7K8 plain",
               "800H 12k": "T800HB 12k"}
CHAPTERS = {"4.2": "Carbon - epoxy", "4.4": "Carbon - bismaleimide", "4.5": "Carbon - polyimide",
            "4.9": "Carbon - PEEK", "4.10": "Carbon - cyanate ester", "6.2": "Glass - epoxy",
            "10.4": "Quartz - bismaleimide"}
COLUMNS = ["family", "alloy", "temper", "form", "detail", "basis", "direction", "temp", "wet",
           "kind", "E", "G", "nu", "rho", "Su", "Scu", "Ss", "ILSS", "el", "notes", "table",
           "page", "pdf_page"]


# --- Leer una página ---

def text_rows(words) -> list[SimpleNamespace]:
    """Renglones de la página, de arriba abajo; los índices van con el suyo."""
    rows = []
    for word in sorted(words, key=lambda w: w["bottom"]):
        if rows and word["bottom"] - rows[-1].y < 4.5:
            rows[-1].words.append(word)
        else:
            rows.append(SimpleNamespace(y=word["bottom"], words=[word]))
    for row in rows:
        row.words.sort(key=lambda w: w["x0"])
        row.text = " ".join(w["text"] for w in row.words)
    return rows


def between(row, left: float, right: float) -> list[dict]:
    """Palabras del renglón con el centro entre dos líneas verticales."""
    return [w for w in row.words if left <= (w["x0"] + w["x1"]) / 2 < right]


def joined(words) -> str:
    return " ".join(w["text"] for w in words)


def borders(page, y: float) -> list[float]:
    """Líneas verticales que cruzan la altura y."""
    found = sorted((r["x0"] + r["x1"]) / 2 for r in page.rects + page.lines
                   if r["x1"] - r["x0"] < 2 and r["top"] - 1 <= y <= r["bottom"] + 1)
    out = []
    for x in found:
        if not out or x - out[-1] > 4:
            out.append(x)
    return out


def read_header(rows) -> dict:
    """Datos de la cabecera: material, tabla, ensayo, laminado y densidad."""
    text = "\n".join(r.text for r in rows)
    head = {}
    for name, pattern in (
            ("table", r"Table\s+(\d+\.\d+\.\d+\(\w+\))"),
            ("test", r"((?:Tension|Compression|Shear|SBS|OHT|OHC|CAI|Bearing|GIc|GIIc)[^\n\[]*?"
                     r"\d*\w?[- ](?:axis|plane))"),
            ("layup", r"(\[[^\n]*\]\s*\w*)\s*$"),
            ("density", r"DENSITY:\s*([\d.]+(?:\s*-\s*[\d.]+)?)"),
            ("fiber_volume", r"FIBER VOLUME:\s*([\d.]+(?:\s*-\s*[\d.]+)?)"),
            ("normalized", r"NORMALIZED BY:.*?to (\d+) ?%"),
            ("page", r"(?m)^(\d+-\d+)$")):
        found = re.search(pattern, text, re.M)
        head[name] = found.group(1).strip() if found else ""
    head["layup"] = head["layup"].replace(" ", "")
    material = next((r for r in rows if r.text.startswith("MATERIAL:")), None)
    if material:
        left = [w for w in material.words if w["text"] != "MATERIAL:"]
        name = []
        for word in left:       # el nombre acaba donde empieza la casilla de la derecha
            if name and word["x0"] - name[-1]["x1"] > 12:
                break
            if word["text"] == "Table":
                break
            name.append(word)
        head["material"] = joined(name)
    return head


def read_table(page) -> SimpleNamespace | None:
    """Tabla de la página: cabecera, columnas y problemas. None si no hay tabla."""
    rows = text_rows(page.extract_words(x_tolerance=1.5, y_tolerance=2))
    if not any(r.text.startswith("MATERIAL:") for r in rows):
        return None
    start = next((i for i, r in enumerate(rows) if re.match(r"Temperature ?\(", r.text)), None)
    if start is None:
        return None
    head = read_header(rows[:start] + rows[-3:])
    table = SimpleNamespace(**head, columns=[], problems=[])
    body = rows[start:]
    means = [i for i, r in enumerate(body) if re.search(r"(^|\s)Mean(\s|$)", r.text)]
    if not means:
        return None
    first = body[means[0]]
    lines = borders(page, first.y - 4)
    data = [x for x in lines if x > 160]
    if len(data) < 2:
        table.problems.append("sin columnas")
        return table
    names = next(w["x0"] for w in first.words if w["text"] == "Mean") - 3   # etiqueta | fila
    # «Mean» también es una clase de dato: solo cuenta en la columna de los nombres.
    means = [i for i in means if any(w["text"] == "Mean" and names <= w["x0"] < data[0]
                                     for w in body[i].words)]
    for left, right in zip(data, data[1:]):
        table.columns.append(SimpleNamespace(left=left, right=right, temp="", moisture="",
                                             equilibrium="", pair=False, blocks={}))
    for row in body[:means[0]]:
        for name, label in (("temp", "Temperature"), ("moisture", "Moisture"),
                            ("equilibrium", "Equilibrium")):
            if row.text.startswith(label):
                for col in table.columns:
                    setattr(col, name, joined(between(row, col.left, col.right)))
        for col in table.columns:
            if "Normalized Measured" in joined(between(row, col.left, col.right)):
                col.pair = True
    end = next((i for i, r in enumerate(body) if i > means[-1] and r.text.startswith("(1)")),
               len(body))
    for n, begin in enumerate(means):
        stop = means[n + 1] if n + 1 < len(means) else end
        read_block(table, body[begin:stop], names, data[0])
    table.notes = [r.text for r in body[end:] if not re.match(r"^\d+-\d+$", r.text)]
    return table


def read_summary(page) -> SimpleNamespace | None:
    """Páginas de resumen de un material: su sección y su densidad nominal."""
    text = page.extract_text() or ""
    section = re.search(r"^(\d+\.\d+)\.(\d+) +(?=\S.*(tape|fabric|weave|satin))", text, re.M)
    density = re.search(r"^Composite Density +\(g/cm3\) +(\d\.\d+)(?! ?-)\b", text, re.M)
    if not section and not density:
        return None
    return SimpleNamespace(section=section and section.group(1), columns=[],
                           density=density and density.group(1))


def read_block(table, rows, names: float, first: float) -> None:
    """Un bloque de filas (Mean, Minimum…): su letra y sus valores en cada columna."""
    label = "".join(joined([w for w in r.words if w["x1"] <= names + 2]) for r in rows)
    letter = next((c for c in label if c in "FEGνεγM"), "")
    if not letter:
        table.problems.append(f"bloque sin etiqueta: «{label}»")
        return
    for row in rows:
        name = joined([w for w in row.words if names <= w["x0"] and w["x1"] <= first + 2])
        name = name.replace("C 1", "C1").replace("C 2", "C2").replace("V. (", "V.(")
        if name not in ROWS:
            continue
        for col in table.columns:
            words = between(row, col.left, col.right)
            if words:
                col.blocks.setdefault(letter, {})[name] = pick(words, col, name)


def pick(words, col, name: str) -> str:
    """Texto de la celda; si hay normalizado y medido, el normalizado (a la izquierda)."""
    if not col.pair or name in ("Data Class", "No. Specimens", "No. Batches"):
        return joined(words)
    middle = (col.left + col.right) / 2
    left = [w for w in words if w["x1"] <= middle + 1]
    return joined(left or words)


# --- De las tablas a las filas del CSV ---

def number(text: str | None) -> float | None:
    """Número de la celda, sin sus llamadas a notas; None si no lo es."""
    text = re.sub(r"\s*\(\w\)", "", text or "").replace(",", "").strip()
    return float(text) if NUMBER.match(text) else None


def rounded(value: float | None) -> str:
    return "" if value is None else f"{value:.4g}" if abs(value) < 1000 else f"{value:.0f}"


def celsius(text: str) -> float | None:
    found = re.match(r"^-?\d+(\.\d+)?$", text.replace("–", "-").replace("- ", "-").strip())
    return round((float(found.group()) - 32) / 1.8, 1) if found else None


def split_name(material: str) -> tuple[str, str]:
    """«AS4 12k/3502 unidirectional tape*» → («AS4 12k/3502», «unidirectional tape»)."""
    name = re.sub(r"\s+", " ", material.replace("*", "").replace("∗", "")).strip()
    for wrong, right in FIXED_NAMES.items():
        name = name.replace(wrong, right)
    bleed = re.search(r"\((no )?bleed\)", name, re.I)
    name = re.sub(r"\s*\((no )?bleed\)", "", name, flags=re.I)
    found = re.search(r"[ /](unidirectional tape|plain weave( fabric)?|"
                      r"(\d-)?harness satin( weave)?( fabric)?)$", name)
    if not found:
        return name, ""
    weave = found.group(1) + (f" ({bleed.group(0)[1:-1].lower()})" if bleed else "")
    return name[:found.start()].strip(), weave


def basis_values(block: dict) -> tuple[float | None, float | None]:
    """(valor A, valor B) del bloque; None si el manual no lo da."""
    a, _, b = block.get("A-value/B-value", "").partition("/")
    return number(a), number(b) or number(block.get("B-value"))


def check(block: dict) -> str:
    """Motivo para dudar del bloque, o vacío."""
    low, mean, high = (number(block.get(k)) for k in ("Minimum", "Mean", "Maximum"))
    a, b = basis_values(block)
    if mean is None:
        return "la media no es un número"
    if (low is not None and low > mean) or (high is not None and high < mean):
        return f"media fuera del intervalo: {low} {mean} {high}"
    if b is not None and b >= mean or a is not None and b is not None and a > b:
        return f"valor A o B incoherente: {a} {b} {mean}"
    if block.get("Data Class", "").split(" ")[0] not in CLASSES:
        return f"clase «{block.get('Data Class')}»"
    return ""


def moisture(col, notes: list[str]) -> str:
    """Humedad de la probeta y cómo se acondicionó; vacío si es la del ambiente."""
    text = f"{col.moisture} {col.equilibrium}"
    if re.search("ambient", text, re.I):
        return ""
    amount = re.sub(r"\(\d\)|wet", "", col.moisture, flags=re.I).strip()
    call = re.search(r"\(\d\)", text)
    said = [re.sub(r"^\(\d\) ?", "", n) for n in notes if call and n.startswith(call.group())]
    exposure = re.sub(r"\(\d\)|wet", "", col.equilibrium, flags=re.I).strip()
    return "; ".join(t for t in (f"{amount} % de humedad" if amount else "", exposure, *said) if t)


def readings(number_page: int, table) -> tuple[list[SimpleNamespace], list[str]]:
    """(valores sueltos de la tabla, lo que se deja fuera y por qué)."""
    where = f"pág. PDF {number_page}, tabla {table.table}, {table.test or '¿ensayo?'}"
    out = [f"{where}: {p}" for p in table.problems]
    test = re.sub(r"\s+", " ", table.test).replace("31 plane", "31-plane")
    if test not in TESTS:
        return [], [*out, f"{where}: ensayo que no se recoge"]
    direction, properties = TESTS[test]
    found = []
    for col in table.columns:
        blocks = {k: b for k, b in col.blocks.items() if k in properties and b.get("Mean")}
        if not blocks:
            continue
        temp = celsius(col.temp)
        if temp is None:
            out.append(f"{where}: temperatura «{col.temp}»")
            continue
        condition = moisture(col, table.notes)
        soaked = re.search(r"fluid|fuel|oil|solvent|ketone", condition, re.I)
        for letter, block in blocks.items():
            problem = check(block)
            if soaked:
                problem = "ensayo tras sumergirlo en un fluido"
            if problem:
                out.append(f"{where}, {col.temp} °F {col.moisture}, {letter}: {problem}")
                continue
            found.append(SimpleNamespace(
                normalized=table.normalized if col.pair else "",
                material=table.material, direction=direction, name=properties[letter], temp=temp,
                moisture=condition, block=block, layup=table.layup, table=table.table,
                fiber_volume=table.fiber_volume, density=table.density, page=table.page, pdf_page=number_page))
    return found, out


def csv_rows(found: list, sections: dict) -> list[dict]:
    """Une los ensayos de un material en las mismas condiciones: una fila por dirección.

    Como en los resúmenes del manual, la humedad es «ambiente» o «húmeda»; la de cada ensayo
    va en sus notas. Un ensayo repetido con otro laminado va en otra fila. El cortante en el plano (12) vale
    para las dos direcciones. Cada valor A o B va en su propia fila, con basis A o B.
    """
    groups = {}
    for item in found:
        warm = 21 <= item.temp <= 24        # 70 a 75 °F: temperatura ambiente
        key = (split_name(item.material), "ambiente" if warm else item.temp, bool(item.moisture))
        groups.setdefault(key, []).append(item)
    out = []
    for items in groups.values():
        shear = [i for i in items if i.direction == "12"]
        for direction in ("1", "2"):
            own = [i for i in items if i.direction == direction]
            for bundle in bundles(own + shear):
                if direction == "1" or any(i.direction == "2" for i in bundle):
                    out += basis_rows(bundle, direction, sections)
    return out


def bundles(items: list) -> list[list]:
    """Reparte los valores en filas sin repetir propiedad; cada columna va entera a la misma."""
    out = []
    for column in dict.fromkeys((i.table, i.temp, i.moisture) for i in items):
        part = [i for i in items if (i.table, i.temp, i.moisture) == column]
        names = {i.name for i in part}
        free = [b for b in out if not names & {i.name for i in b}]
        same = [b for b in free if b[0].moisture == part[0].moisture]
        place = next(iter(same or free), None)
        if place is None:
            out.append(part)
        else:
            place += part
    return out


def short_tables(tables) -> str:
    """«4.2.2(a)», «4.2.2(d)» → «4.2.2(a, d)»."""
    letters = {}
    for table in tables:
        section, _, letter = table.rstrip(")").partition("(")
        letters.setdefault(section, []).append(letter)
    return ", ".join(f"{section}({', '.join(found)})" for section, found in letters.items())


def origin(items: list) -> dict:
    """De dónde sale cada propiedad: clase del dato, probetas, tabla, laminado y página."""
    tables = {}
    for i in items:
        where = f"{i.table} {i.layup}" + (f" [{i.moisture}]" if i.moisture else "")
        names = tables.setdefault(where, [])
        names.append(f"{i.name} ({i.block['Data Class'].split(' ')[0]}, "
                     f"{i.block.get('No. Specimens', '?')} probetas)")
    return {"notes": "; ".join(f"{', '.join(names)}: tabla {where}"
                               for where, names in tables.items()),
            "table": short_tables(dict.fromkeys(i.table for i in items)),
            "page": ", ".join(dict.fromkeys(i.page for i in items)),
            "pdf_page": ", ".join(dict.fromkeys(str(i.pdf_page) for i in items))}


def basis_rows(items: list, direction: str, sections: dict) -> list[dict]:
    """Fila de medias y, si el manual los da, las de valores A y B."""
    first = items[0]
    chapter, density = sections[first.pdf_page]
    # Sin densidad nominal, la de la tabla; si es un intervalo, se deja vacía y se anota.
    density = density or first.density
    alone = NUMBER.match(density)
    alloy, weave = split_name(first.material)
    # La cantidad de fibra manda en las propiedades: se dice siempre.
    detail = [f"fibra {first.fiber_volume} % en volumen" if first.fiber_volume else "",
              f"valores normalizados al {first.normalized} % de fibra" if first.normalized else "",
              "" if alone else f"densidad {density} g/cm³"]
    base = {
        "family": "Compuesto", "alloy": alloy, "temper": weave, "form": CHAPTERS[chapter],
        "detail": "; ".join(d for d in detail if d), "direction": direction,
        "temp": first.temp, "wet": "sí" if first.moisture else "no",
        "rho": f"{float(density) * 1000:.0f}" if alone else ""}
    values = {i.name: number(i.block["Mean"]) for i in items}
    for name, value in values.items():
        values[name] = value / 1e4 if name == "el" else value if name == "nu" else value * KSI
    doubt = ""
    if {"Su", "E", "el"} <= values.keys() and values["Su"] > 12.5 * values["E"] * values["el"]:
        # Se rompe mucho antes de lo que piden su tensión y su módulo: no puede ser.
        del values["el"]
        items = [i for i in items if i.name != "el"]
        doubt = "; el: se deja vacío, en el manual no cuadra con Su y E"
    mean = origin(items)
    mean["notes"] += doubt
    out = [base | {"basis": "media", "kind": "media"} | mean | values]
    for n, basis in enumerate("AB"):
        limits = {i.name: basis_values(i.block)[n] for i in items if i.name in STRENGTHS}
        limits = {name: value * KSI for name, value in limits.items() if value}
        if limits:
            stiff = {k: v for k, v in values.items() if k in ("E", "G", "nu")}
            used = [i for i in items if i.name in limits or i.name in stiff]
            out.append(base | {"basis": basis, "kind": "mínimo"} | origin(used) | stiff | limits)
    return [{k: rounded(v) if isinstance(v, float) and k != "temp" else v
             for k, v in row.items()} for row in out]


def sections_of(pages: list) -> dict:
    """{página de una tabla: (sección, densidad nominal de su resumen)}."""
    out, section, density = {}, "", None
    for n, item in pages:
        if hasattr(item, "section"):
            if item.section:
                section, density = item.section, None
            density = item.density or density
        else:
            out[n] = (section, density)
    return out


# --- Uso ---

def extract(args) -> list:
    """[(página, tabla)] de unas cuantas páginas del PDF."""
    path, numbers = args
    with pdfplumber.open(path) as pdf:
        return [(n, read_table(pdf.pages[n - 1]) or read_summary(pdf.pages[n - 1]))
                for n in numbers]


def all_tables(path: str, numbers: Iterable[int] = range(FIRST, LAST + 1)) -> list:
    """[(página, tabla)] del manual, repartido entre 8 procesos."""
    parts = [(path, list(numbers)[i::8]) for i in range(8)]
    with ProcessPoolExecutor(8) as pool:
        found = [item for part in pool.map(extract, parts) for item in part]
    return sorted(((n, t) for n, t in found if t), key=lambda item: item[0])


def show(number_page: int, table) -> None:
    print(f"== {number_page}: {table.material} · {table.table} · {table.test} · {table.layup} · "
          f"ρ {table.density} · pág. {table.page} {table.problems}")
    for col in table.columns:
        print(f"  {col.temp} °F, {col.moisture}, {col.equilibrium}", "(par)" if col.pair else "")
        for letter, block in col.blocks.items():
            print("     ", letter, block)


def main() -> None:
    path, args = sys.argv[1], sys.argv[2:]
    if args and args[0].isdigit():
        for n, table in all_tables(path, [int(a) for a in args]):
            if hasattr(table, "test"):
                show(n, table)
        return
    pages = all_tables(path)
    found, out = [], []
    for n, table in pages:
        if hasattr(table, "test"):
            good, bad = readings(n, table)
            found += good
            out += bad
    rows = csv_rows(found, sections_of(pages))
    print(f"{len(found)} valores, {len(rows)} filas")
    print("\n".join(out))
    if args:
        with open(args[0], "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, COLUMNS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    main()
