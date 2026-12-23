"""Extrae las tablas de propiedades del MIL-HDBK-5J (PDF) a filas de datos.

Herramienta de desarrollo: no forma parte del paquete. Necesita pdfplumber
(pip install pdfplumber), que no es una dependencia de Sextant.

    python tools/extraer_mil_hdbk_5j.py 5j.pdf 71 673 945     # enseña esas páginas del PDF
    python tools/extraer_mil_hdbk_5j.py 5j.pdf                # resumen de todas las tablas
    python tools/extraer_mil_hdbk_5j.py 5j.pdf salida.csv     # escribe el CSV de Sextant

Cómo lee una tabla: el PDF dibuja las líneas que separan las celdas. Cada letra de la
fila «Basis» (A, B o S) es una columna de datos. Para cada columna y cada fila se busca
la celda que la contiene, y su texto. Ningún valor se completa ni se corrige: lo que no
se puede leer con seguridad se apunta en «problems».
"""

import csv
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import pdfplumber

TITLE = re.compile(r"^Table\s*([\d.]+\([a-z]+\d*\)|[\d.]+)\.?\s*(Design Mechanical.*)")
DIRECTION = re.compile(r"^(LT|L|ST|T)(\(S-?[Bb]asis\))?$")
PROPERTY = re.compile(r"^(F(?:tu|ty|cy|su)|(?:Ec|E|G|e)(?=[,:(]|10)|[µμω])(.*)$")
# Caracteres que el PDF da con el número de su fuente.
SYMBOLS = {"(cid:6)": "≤", "(cid:7)": "≥", "(cid:40)": "°", "(cid:550)": "ω", "(cid:302)": "α"}
NUMBER = re.compile(r"^\d+(\.\d+)?$")
EMPTY = re.compile(r"^([.\-—…]*|\.*[a-z]\.*)$")      # «...» o solo una llamada a una nota

# Etiqueta de la fila en el manual → nombre de la propiedad (en las unidades del manual).
PROPERTIES = {"Ftu": "Ftu", "Fty": "Fty", "Fcy": "Fcy", "Fsu": "Fsu", "e": "e",
              "E": "E", "Ec": "Ec", "G": "G", "µ": "mu", "μ": "mu", "ω": "density"}
ELASTIC = ("E", "Ec", "G", "mu", "density")     # un solo valor vale para toda la celda
HEADERS = {"alloy": "alloy", "designation": "designation", "specification": "spec", "form": "form", "temper": "temper",
           "condition": "temper", "thickness": "thickness", "diameter": "thickness",
           "wall": "thickness", "outside": "diameter", "location": "location",
           "strength class": "class", "width": "width", "nominal": "thickness",
           "cross-section": "area", "basis": "basis"}


# --- Página: caracteres y líneas, con el texto siempre en horizontal ---

def read_page(page) -> SimpleNamespace:
    """Caracteres y líneas de la página; si la tabla está girada, la endereza."""
    turned = sum(not c["upright"] for c in page.chars) > len(page.chars) / 2

    def box(o):
        if turned:
            return page.height - o["bottom"], o["x0"], page.height - o["top"], o["x1"]
        return o["x0"], o["top"], o["x1"], o["bottom"]

    chars = []
    for c in page.chars:
        if c["upright"] == turned or not c["text"].strip() or not c["text"].isprintable():
            continue        # el encabezado de una página girada, o un espacio
        x0, y0, x1, y1 = box(c)
        a, b, _, _, e, f = c["matrix"]
        text = c["text"]
        if text in SYMBOLS:
            text = SYMBOLS[text]
        chars.append(SimpleNamespace(
            text=text, x0=x0, x1=x1, y=e if turned else page.height - f,
            size=max(abs(a), abs(b)) * (1 if max(abs(a), abs(b)) > 1.5 else c["size"])))
    across, down = [], []
    for r in page.rects + page.lines:
        x0, y0, x1, y1 = box(r)
        if y1 - y0 < 2 < x1 - x0:
            across.append((x0, x1, (y0 + y1) / 2))
        elif x1 - x0 < 2 < y1 - y0:
            down.append((y0, y1, (x0 + x1) / 2))
    foot = [c for c in page.chars if c["upright"] and c["top"] > page.height - 90]
    last = max((c["top"] for c in foot), default=0)     # el número impreso va al final
    foot = "".join(c["text"] for c in foot if c["top"] > last - 3).strip()
    printed = re.search(r"^\d-\d+$", foot)
    return SimpleNamespace(chars=chars, across=across, down=down,
                           printed=printed[0] if printed else "")


def text_lines(chars) -> list[SimpleNamespace]:
    """Renglones: caracteres con la misma línea base. Los índices van con el suyo."""
    if not chars:
        return []
    sizes = sorted(c.size for c in chars if c.text != ".") or [c.size for c in chars]
    normal = sizes[len(sizes) // 2]
    lines, alone = [], []
    for c in sorted((c for c in chars if c.size > 0.8 * normal), key=lambda c: c.y):
        c.mark = ""
        if lines and abs(lines[-1].y - c.y) < 1.5:
            lines[-1].chars.append(c)
        else:
            lines.append(SimpleNamespace(y=c.y, chars=[c]))
    for c in (c for c in chars if c.size <= 0.8 * normal):
        near = min(lines, key=lambda line: abs(line.y - c.y), default=None)
        if near and abs(near.y - c.y) < 6:
            c.mark = "sup" if c.y < near.y - 1 else "sub"
            near.chars.append(c)
        else:
            alone.append(c)
    lines += text_lines(alone)      # texto pequeño que no es índice de ningún renglón
    for line in lines:
        line.chars.sort(key=lambda c: c.x0)
    return sorted(lines, key=lambda line: line.y)


def words(chars) -> list[SimpleNamespace]:
    """Palabras de un renglón: texto, posición y llamadas a notas (superíndices)."""
    out = []
    for c in chars:
        sup = c.mark == "sup"
        gap = c.x0 - out[-1].x1 if out else 0
        dots = out and c.text == "." and set(out[-1].text) == {"."}    # «. . .» es una palabra
        if out and gap < (0.8 if dots else 0.18) * max(c.size, 6):
            word = out[-1]
        else:
            word = SimpleNamespace(text="", notes="", x0=c.x0, x1=c.x1)
            out.append(word)
        if sup:
            word.notes += c.text
        else:
            word.text += c.text
            word.end = c.x1
        word.x1 = max(word.x1, c.x1)
    for w in out:       # el centro, sin contar la llamada a la nota
        w.x = (w.x0 + getattr(w, "end", w.x1)) / 2
    return out


def line_text(chars) -> str:
    return " ".join(w.text for w in words(chars) if w.text)


# --- Celdas ---

def limits(page, x: float, y: float) -> tuple[float, float]:
    """Líneas verticales a izquierda y derecha del punto."""
    xs = [v for y0, y1, v in page.down if y0 - 1 <= y <= y1 + 1]
    return (max((v for v in xs if v < x), default=page.left),
            min((v for v in xs if v > x), default=page.right))


def cell_text(page, x: float, y: float) -> tuple[str, str]:
    """(texto, notas) de la celda que contiene el punto."""
    left, right = limits(page, x, y)
    ys = [v for x0, x1, v in page.across if x0 - 1 <= x <= x1 + 1]
    top = max((v for v in ys if v < y), default=page.top)
    bottom = min((v for v in ys if v > y), default=page.bottom)
    inside = [c for c in page.body if left < (c.x0 + c.x1) / 2 < right and top < c.y < bottom]
    found = [w for line in text_lines(inside) for w in words(line.chars)]
    return " ".join(w.text for w in found if w.text), "".join(w.notes for w in found)


# --- Tabla ---

def read_table(page) -> SimpleNamespace | None:
    """Tabla de la página: título, columnas de datos y problemas. None si no hay tabla."""
    lines = text_lines(page.chars)
    titles = [(i, m) for i, line in enumerate(lines)
              if (m := TITLE.match(line_text(line.chars)))]
    if not titles or not page.down:
        return None
    first, match = titles[0]
    page.top = min(v for v in (a[2] for a in page.across) if v > lines[first].y)
    page.bottom = max(a[2] for a in page.across) + 1
    page.left = min(d[2] for d in page.down)
    page.right = max(a[1] for a in page.across) + 1
    title = " ".join([match[2]] + [line_text(line.chars) for line in lines[first + 1:]
                                   if line.y < page.top])
    inside = [c for c in page.chars if page.top < c.y < page.bottom]
    page.body = [c for c in inside if c.x0 > page.left]
    labels = text_lines([c for c in inside if c.x0 <= page.left])
    table = SimpleNamespace(number=match[1], title=title, columns=[], problems=[],
                            printed=page.printed)

    basis = next((line for line in labels if line_text(line.chars).startswith("Basis")), None)
    if basis is None:
        table.problems.append("sin fila Basis")
        return table
    rows = sorted(text_lines(page.body), key=lambda r: abs(r.y - basis.y))
    for r in rows:
        r.words = [w for w in words(r.chars) if w.text.strip(".")]
    rows = [r for r in rows if abs(r.y - basis.y) < 30 and r.words
            and {w.text for w in r.words} <= {"A", "B", "S"}]
    if not rows:
        table.problems.append("fila Basis sin A, B o S")
    for line in rows[:1]:
        for w in line.words:
            table.columns.append(SimpleNamespace(
                x=w.x, basis=w.text, headers={}, values={}, notes=set(w.notes)))
    table.columns.sort(key=lambda c: c.x)

    # En algunas páginas las celdas van más abajo que sus etiquetas.
    shift = rows[0].y - basis.y if rows and rows[0].y - basis.y > 20 else 0
    for line in labels:
        text = line_text(line.chars)
        name = next((v for k, v in HEADERS.items() if text.lower().startswith(k)), None)
        if line.y > basis.y - 1 or name in (None, "basis"):
            continue
        for col in table.columns:
            value, notes = cell_text(page, col.x, line.y + shift)
            if name in col.headers and not col.headers[name]:
                del col.headers[name]
            col.headers.setdefault(name, value)
            col.notes.update(notes)
    read_values(page, table, [line for line in labels if line.y > basis.y + 1])
    for i, col in enumerate(table.columns):
        col.notes = {n for n in col.notes if n.isalpha()}
        if not any(k.startswith("Ftu") for k in col.values):
            table.problems.append(f"columna {i + 1} sin Ftu")
    return table


def label_of(line) -> str:
    """Etiqueta de la fila sin puntos de relleno: «F tu , ksi . . .» → «Ftu, ksi»."""
    text = "".join(c.text for c in line.chars if c.mark != "sup")
    return re.sub(r"\.{2,}.*$", "", text).strip(" .:")


def read_values(page, table, labels) -> None:
    """Rellena los valores de cada columna, fila a fila."""
    group = ""
    rows = [r for r in text_lines(page.body) if labels and r.y > labels[0].y - 6]
    pairs = {}      # cada renglón de valores, con la etiqueta más cercana
    near = sorted((abs(line.y - r.y), i, j) for i, line in enumerate(labels)
                  for j, r in enumerate(rows) if abs(line.y - r.y) < 6)
    used = set()
    for _, i, j in near:
        if id(labels[i]) not in pairs and j not in used:
            pairs[id(labels[i])] = rows[j]
            used.add(j)
    for j, r in enumerate(rows):
        base = min((rows[i] for i in used), key=lambda b: abs(b.y - r.y), default=None)
        if j not in used and base and abs(base.y - r.y) < 6 and not any(
                a.x0 < b.x1 + 3 and b.x0 < a.x1 + 3 for a in r.chars for b in base.chars):
            base.chars = sorted(base.chars + r.chars, key=lambda c: c.x0)
        elif j not in used and any(NUMBER.match(w.text) for w in words(r.chars)):
            table.problems.append(f"renglón sin etiqueta «{line_text(r.chars)[:40]}»")
    for line in labels:
        label = label_of(line)
        found = PROPERTY.match(label)
        side = DIRECTION.match(label.rpartition(":")[2])
        direction = side[1] if side else ""
        if "Estimate" in label:
            group = ""
            continue        # estimaciones del manual, no valores de diseño
        if found:
            key = group = PROPERTIES[found[1]]
        elif group and (side or label == "Primary"):
            key = group     # «Primary»: módulo de la chapa plaqueada en el tramo elástico
        else:
            if not label.startswith("(") and label != "Secondary":
                group = ""
            continue        # aplastamiento (Fbru, Fbry), C, K, α, títulos
        near = pairs.get(id(line))
        if near is None:
            continue        # la fila solo da nombre a las siguientes (L, LT, ST)
        found = words(near.chars)
        for i, col in enumerate(table.columns):
            left, right = limits(page, col.x, near.y)
            cell = [w for w in found if left < w.x < right]
            inside = [c for c in table.columns if left < c.x < right]
            word = pick(cell, col, inside, (left + right) / 2, key in ELASTIC)
            name = f"{key} {direction}".strip()
            if word is None:
                table.problems.append(f"{name}, columna {i + 1}: sin asignar "
                                      f"«{' '.join(w.text for w in cell)}»")
            elif NUMBER.match(word.text):
                col.values[name] = word.text
                col.notes.update(word.notes)
            elif not EMPTY.match(word.text):
                table.problems.append(f"{name}, columna {i + 1}: «{word.text}»")


def pick(cell, col, inside, middle, elastic):
    """Palabra de la celda que corresponde a la columna; None si no está claro."""
    if not cell:
        return SimpleNamespace(text="", notes="")
    if any(re.search("[A-Za-z]{2}", w.text) for w in cell):
        return SimpleNamespace(text="...", notes="")      # «See Table 2.3.1.0(d)»
    if elastic and any("(" in w.text for w in cell):
        return SimpleNamespace(text="...", notes="")      # «0.282 (H900), 0.283 (H1075)»
    if len(cell) == 1 and (len(inside) == 1 or elastic or abs(cell[0].x - middle) < 8):
        return cell[0]                                    # un valor para toda la celda
    if len({w.text for w in cell}) == 1:
        return cell[0]                                    # el mismo valor, repetido
    near = min(cell, key=lambda w: abs(w.x - col.x))
    if len(cell) == len(inside) and abs(near.x - col.x) < 8:
        return near
    return None


# --- Filas del CSV ---

FIELDS = ["family", "alloy", "temper", "form", "t_min", "t_max", "detail", "basis",
          "direction", "kind", "E", "G", "nu", "rho", "Sy", "Su", "Sc", "Ss", "el",
          "spec", "notes", "table", "page", "pdf_page"]
# Columna del CSV: (propiedad del manual, factor a la unidad del CSV)
KSI = 6.894757          # MPa
COLUMNS = {"E": ("E", KSI), "G": ("G", KSI), "nu": ("mu", 1), "rho": ("density", 27679.90),
           "Sy": ("Fty", KSI), "Su": ("Ftu", KSI), "Sc": ("Fcy", KSI), "Ss": ("Fsu", KSI),
           "el": ("e", 1)}
FAMILIES = [("2.6", "Acero inoxidable"), ("2.7", "Acero inoxidable"), ("2", "Acero"),
            ("3", "Aluminio"), ("4", "Magnesio"), ("5", "Titanio"), ("6", "Superaleación"),
            ("7.2", "Berilio"), ("7.3", "Cobre"), ("7.4", "Cobalto-níquel")]
FORM_WORDS = re.compile(r"\s(Sheet|Plate|Bars?|Rod|Extru\w*|Die|Hand|Forgings?|Drawn|Rolled|"
                        r"Castings?|Investment|Strip|Tub\w*|Mechanical|Aircraft)\b.*")


def alloy_name(title: str) -> str:
    """«… of Clad 7075 Alu- minum Alloy Sheet—Continued» → «Clad 7075»."""
    name = re.sub(r"^Design Mechanical.*?Properties of ", "", title)
    name = re.sub(r"(?<=[a-z\d])- (?=[a-zT\d])", lambda m: "" if name[m.start() - 1].isalpha()
                  and name[m.start() - 1].islower() and name[m.end()].islower() else "-", name)
    name = FORM_WORDS.sub("", re.split("—| — ", name)[0]).replace("301and", "301 and")
    name = name.replace("HAYNES230", "HAYNES 230").replace("Commercially Pure", "CP")
    name = re.sub(r"\s*(Aluminum|Magnesium|Titanium|Stainless|Carbon)?\s*(Alloy|Steels?)?$", "",
                  name.strip()) or name
    name = re.sub(r"^(Bare|Alclad) ", lambda m: "" if m[1] == "Bare" else "Clad ", name)
    return re.sub(r"^((?:Clad )?\d{4})-T\d+$", r"\1", name)


def bounds(text: str) -> tuple:
    """Espesor en pulgadas → (mínimo, máximo) en mm; vacío donde no hay límite."""
    text = text.replace(" ", "").replace("to", "-").removesuffix("wall").replace("Up-", "≤")
    if m := re.match(r"^>?(\d*\.?\d+)-(\d*\.?\d+)$", text):
        low, high = m[1], m[2]
    elif m := re.match(r"^([<≤])(\d*\.?\d+)$", text):
        low, high = "", m[2]
    elif m := re.match(r"^([>≥])(\d*\.?\d+)$", text):
        low, high = m[2], ""
    elif m := re.match(r"^(\d*\.\d+)$", text):
        low = high = m[1]
    else:
        return "", ""
    return tuple(f"{float(v) * 25.4:.4g}" if v else "" for v in (low, high))


def suspicious(col, pair) -> str:
    """Motivo para dejar fuera la columna, o vacío. `pair` es su columna B si es A."""
    v = {k: float(x) for k, x in col.values.items()}
    for name in v:
        if name.startswith("Fty") and v[name] > v.get(name.replace("Fty", "Ftu"), 1e9):
            return f"{name} mayor que Ftu"
    if {"E", "G", "mu"} <= v.keys() and abs(v["E"] / (2 * v["G"] * (1 + v["mu"])) - 1) > 0.06:
        return "E, G y ν no cuadran"
    if pair:
        for name in v:
            if name[0] == "F" and v[name] > float(pair.values.get(name, 1e9)):
                return f"{name}: base A mayor que base B"
    return ""


def table_rows(number: int, table) -> tuple[list[dict], list[str]]:
    """(filas del CSV, columnas que se dejan fuera y por qué)."""
    family = next((f for start, f in FAMILIES if table.number.startswith(start)), "")
    if not family:
        return [], [f"pág. {number}, tabla {table.number}: laminado con fibra, no es un metal"]
    if not table.columns:
        return [], [f"pág. {number}, tabla {table.number}: sin base estadística (A, B o S)"]
    rows, out = [], []
    same = Counter((tuple(c.headers.items()), c.basis) for c in table.columns)
    skip = set()
    for i, col in enumerate(table.columns):
        after = table.columns[i + 1] if i + 1 < len(table.columns) else None
        pair = after if after and (col.basis, after.basis) == ("A", "B") \
            and after.headers == col.headers else None
        if reason := suspicious(col, pair):
            out.append(f"pág. {number}, tabla {table.number}, columna {i + 1}: {reason}")
            skip |= {i, i + 1} if "base" in reason else {i}
    for i, col in enumerate(table.columns):
        if i in skip:
            continue
        head = dict(col.headers)
        temper, place = head.get("temper", ""), head.get("location", "")
        if re.match(r"^T\d+$", place):
            temper, place = place, ""       # tabla 3.9.3.0(b): el tratamiento, en otra fila
        temper = "" if re.match(r"^([a-z,]*|All)$", temper) else re.sub("^0$", "O", temper)
        if same[tuple(col.headers.items()), col.basis] > 1 and "Ftu" in col.values:
            temper = f"{temper} (Ftu {col.values['Ftu']} ksi)".strip()
        low, high = bounds(head.get("thickness", ""))
        detail = [f"{label} {head[k]}" for k, label in
                  (("area", "área, in²:"), ("width", "ancho, in:"), ("diameter", "Ø ext., in:"),
                   ("location", "zona:"), ("class", "clase")) if len(head.get(k, "")) > 0
                  and head[k] not in ("...", "a,b") and (k != "location" or place)]
        common = {
            "family": family, "alloy": head.get("alloy") or head.get("designation")
            or alloy_name(table.title), "temper": temper, "form": head.get("form", ""),
            "t_min": low, "t_max": high, "detail": "; ".join(detail), "basis": col.basis,
            "kind": "mínimo", "spec": head.get("spec", ""),
            "notes": "".join(sorted(col.notes)), "table": table.number,
            "page": table.printed, "pdf_page": number}
        sides = sorted({k.split()[1] for k in col.values if " " in k}) or [""]
        for side in sides:
            row = common | {"direction": side}
            for field, (name, factor) in COLUMNS.items():
                value = col.values.get(f"{name} {side}".strip(), col.values.get(name))
                if value is not None:
                    row[field] = f"{float(value) * factor:.4g}"
            if "Su" in row or "Sy" in row:
                rows.append(row)
    return rows, out


# --- Salida ---

def extract(path: str, number: int) -> tuple[int, SimpleNamespace | None]:
    with pdfplumber.open(path) as pdf:
        return number, read_table(read_page(pdf.pages[number - 1]))


def extract_many(args) -> list:
    path, numbers = args
    with pdfplumber.open(path) as pdf:
        return [(n, read_table(read_page(pdf.pages[n - 1]))) for n in numbers]


def write(path: str, tables) -> None:
    """Escribe el CSV y enseña lo que se queda fuera."""
    rows, out = [], []
    for number, table in tables:
        new, left_out = table_rows(number, table)
        rows += new
        out += left_out + [f"pág. {number}, tabla {table.number}: {p}" for p in table.problems]
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} filas en {path}. Fuera:")
    for line in out:
        print(" ", line)


def show(number: int, table) -> None:
    print(f"\n=== PDF, pág. {number} · Tabla {table.number} · {table.title}")
    for col in table.columns:
        print(f"[{col.basis}]", " | ".join(f"{k}: {v}" for k, v in col.headers.items()))
        print("    ", "  ".join(f"{k}={v}" for k, v in col.values.items()),
              f"  notas: {''.join(sorted(col.notes))}" if col.notes else "")
    for problem in table.problems:
        print("  !", problem)


def all_tables(path: str) -> list:
    """[(página del PDF, tabla)] de todo el manual, repartido entre 8 procesos."""
    with pdfplumber.open(path) as pdf:
        total = len(pdf.pages)
    parts = [(path, range(i + 1, total + 1, 8)) for i in range(8)]
    with ProcessPoolExecutor(8) as pool:
        found = [(n, t) for part in pool.map(extract_many, parts) for n, t in part if t]
    return sorted(found, key=lambda item: item[0])


def main() -> None:
    path, rest = sys.argv[1], sys.argv[2:]
    if rest and rest[0].isdigit():
        for n in rest:
            show(*extract(path, int(n)))
        return
    tables = all_tables(path)
    if rest:
        write(rest[0], tables)
        return
    clean = [t for _, t in tables if t.columns and not t.problems]
    print(f"{len(tables)} tablas, {len(clean)} sin problemas, "
          f"{sum(len(t.columns) for _, t in tables)} columnas de datos, "
          f"{sum(len(c.values) for _, t in tables for c in t.columns)} valores")
    for n, t in tables:
        if t.problems or not t.columns:
            print(n, t.number, len(t.columns), "columnas:", "; ".join(t.problems[:3]))


if __name__ == "__main__":
    main()
