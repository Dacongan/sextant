"""Materiales: búsqueda, ficha, ranking por índices de Ashby y referencia de cada dato.

Los datos están en data/*.csv, un archivo por fuente, y data/sources.csv describe cada
fuente. El usuario puede añadir los suyos en ~/.config/sextant/materials/*.csv con las
mismas columnas; ahí es obligatoria la columna «source», con la referencia.

Propiedades (y nombre en los filtros y en los índices):
    E, G [GPa] · nu · rho [kg/m³] · Sy límite elástico, Su rotura, Sc límite elástico a
    compresión, Ss rotura a cortante [MPa] · el alargamiento [%] · t_min, t_max espesor [mm]
    Solo compuestos: Scu rotura a compresión, ILSS cortante interlaminar [MPa] · temp [°C]
    Solo cerámicas: KIC tenacidad a la fractura [MPa·m^½]; ahí Su es la resistencia a flexión
    St lo que aguanta a tracción [MPa]: Sy en los metales y Su en los compuestos y en los
    plásticos sin Sy (en las cerámicas no hay dato: solo se ensayan a flexión)
    sea corrosión general en agua de mar, de 0 (muy mala) a 5 (inerte) · fresh lo mismo en agua
    dulce · scc resistencia al agrietamiento en agua salada: 1 baja, 2 media, 3 alta
Textos: alloy, family, temper, form, basis (A, B, S o media), direction (L, LT, ST o T; en un
compuesto, 1 en la fibra y 2 transversal) y wet (sí o no: probeta con humedad).

Si la fuente da un rango, las columnas E_min y E_max (y las de RANGED) lo guardan, y E es el
punto medio. Un dato que falta en la fuente queda vacío (None): nunca se completa.
"""

import ast
import csv
import math
import operator
import re
import unicodedata
from functools import cache
from itertools import product
from pathlib import Path
from types import SimpleNamespace

from sextant.i18n import both, data_text, known_text, language, tr
from sextant.modules.units import Q_, quantity

CATEGORY = tr("Materiales")
CATEGORY_ORDER = 85

DATA = Path(__file__).parent.parent / "data"
USER_DATA = Path.home() / ".config" / "sextant" / "materials"

# Propiedad → unidad de Pint en la que está guardada.
UNITS = {"E": "GPa", "G": "GPa", "nu": "", "rho": "kg/m^3", "Sy": "MPa", "Su": "MPa",
         "Sc": "MPa", "Ss": "MPa", "Scu": "MPa", "ILSS": "MPa", "KIC": "MPa*m^0.5",
         "el": "percent",
         "t_min": "mm", "t_max": "mm", "temp": "degC", "St": "MPa", "sea": "", "scc": "",
         "fresh": ""}
RANGED = ("E", "rho", "Su", "Scu", "el")     # las que pueden llevar su rango en _min y _max
CORROSION = ("whoi_4_72", "msfc_std_3029", "remr_em_cr_1_5")   # fuentes de sea, scc y fresh
TEXTS = ("alloy", "family", "temper", "form", "basis", "direction", "wet")
ROOM = (20, 26)     # temperatura ambiente [°C]: los ensayos la dan entre 70 y 75 °F

ASHBY = tr("M. F. Ashby, Materials Selection in Mechanical Design, 6.ª ed.")
# Índices para el mínimo peso: (índice, qué maximiza).
INDICES = [
    ("E/rho", tr("Tirante rígido y ligero")),
    ("E^(1/2)/rho", tr("Viga rígida y ligera")),
    ("E^(1/3)/rho", tr("Panel rígido y ligero")),
    ("Sy/rho", tr("Tirante resistente y ligero")),
    ("Sy^(2/3)/rho", tr("Viga resistente y ligera")),
    ("Sy^(1/2)/rho", tr("Panel resistente y ligero")),
    ("Sy^2/E", tr("Muelle de poco volumen")),
    ("Sy^2/(E*rho)", tr("Muelle ligero")),
]


# Columnas que se traducen al leer un CSV, y las palabras que mira el código.
TRANSLATED = ("family", "alloy", "temper", "form", "detail", "basis", "wet", "kind", "notes", "table",
              "page")
CERAMIC, WOOD, MINIMUM = data_text("Cerámica"), data_text("Madera"), data_text("mínimo")
POLYMER, MEAN, YES = data_text("Polímero"), data_text("media"), data_text("sí")
PLAIN_RESIN = data_text("sin refuerzo")


# --- Lectura de los CSV ---

def _read(path: Path) -> list[dict]:
    with open(path, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def _row(raw: dict, path: Path, line: int, translate) -> dict:
    """Fila del CSV con sus números y sus textos en el idioma elegido; una celda vacía es None."""
    row = {name: (raw.get(name) or "").strip() for name in raw if name}
    for name in TRANSLATED:
        if row.get(name):
            row[name] = translate(row[name])
    for name in TEXTS:
        row.setdefault(name, "")
    for name in [*UNITS, *(f"{name}{end}" for name in RANGED for end in ("_min", "_max"))]:
        text = row.get(name, "")
        try:
            row[name] = float(text) if text else None
        except ValueError:
            raise ValueError(tr("{}, línea {}: «{}» no es un número (columna {})",
                                path.name, line, text, name)) from None
    return row


@cache
def _corrosion_rules() -> dict[str, list[dict]]:
    """{aleación: [reglas]}: la valoración que da cada documento de corrosión."""
    rules = {}
    for name in CORROSION:
        for rule in _read(DATA / f"{name}.csv"):
            rule["source_id"] = name
            for column in ("note", "table", "page"):
                rule[column] = data_text(rule.get(column) or "")
            for alloy in rule["alloy"].split("|"):
                rules.setdefault(alloy, []).append(rule)
    return rules


def _with_corrosion(row: dict) -> dict:
    """La fila con su valoración en agua de mar, salada y dulce; sin regla, sin dato."""
    row["corrosion"] = []
    for rule in _corrosion_rules().get(row["alloy"], []):
        low, high = float(rule["su_min"] or 0), float(rule["su_max"] or "inf")
        if (row[rule["property"]] is None and re.match(rule["temper"], row["temper"])
                and re.search(rule["form"], row["form"]) and low <= (row["Su"] or 0) < high):
            row[rule["property"]] = float(rule["rating"])
            row["corrosion"].append(rule)
    return row


@cache
def _load(user_folder: Path) -> tuple[list[dict], dict]:
    """(filas de todos los CSV, fuentes por su id)."""
    sources = {s["id"]: s | {"author": data_text(s["author"])}
               for s in _read(DATA / "sources.csv")}
    rows = []
    for name in sources:
        if name in CORROSION:
            continue
        path = DATA / f"{name}.csv"
        for line, raw in enumerate(_read(path), start=2):
            row = _row(raw, path, line, data_text) | {"source_id": name}
            row["St"] = (None if is_ceramic(row) or is_wood(row) else
                         row["Su"] if is_composite(row) or (is_polymer(row) and not row["Sy"])
                         else row["Sy"])
            if language() == "es" and row.get("common"):
                row["temper"] = row["common"]       # «White oak · roble blanco americano»
            rows.append(_with_corrosion(row))
    for path in sorted(user_folder.glob("*.csv")):
        for line, raw in enumerate(_read(path), start=2):
            row = _row(raw, path, line, known_text)    # de lo suyo, solo palabras sueltas
            if not row["alloy"]:
                raise ValueError(tr("{}, línea {}: falta el nombre (columna alloy)",
                                    path.name, line))
            if not row.get("source"):
                raise ValueError(tr("{}, línea {}: falta la fuente del dato (columna source)",
                                    path.name, line))
            row["St"] = row["St"] or row["Sy"]
            rows.append(row | {"source_id": "", "corrosion": []})
    return rows, sources


def _rows() -> list[dict]:
    return _load(USER_DATA)[0]


# --- Fórmulas: un índice (E^0.5/rho) o un filtro (rho<3000 and Sy>300) ---

OPERATIONS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg,
    ast.Lt: operator.lt, ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge,
    ast.Eq: operator.eq, ast.NotEq: operator.ne,
}


def _shown(text: str) -> str:
    """La fórmula con ^ (la Hoja cambia ^ por ** antes de llamar)."""
    return text.strip().replace("**", "^")


def _formula(text: str) -> ast.expr:
    try:
        return ast.parse(_shown(text).replace("^", "**"), mode="eval").body
    except SyntaxError:
        raise ValueError(tr("No entiendo la fórmula «{}». Ejemplos: E^0.5/rho, rho<3000 and "
                            "Sy>300", text)) from None


def _names(node: ast.expr) -> list[str]:
    """Propiedades que usa la fórmula, comprobando que existen."""
    names = sorted({n.id for n in ast.walk(node) if isinstance(n, ast.Name)})
    for name in names:
        if name not in UNITS and name not in TEXTS:
            raise ValueError(tr("No conozco la propiedad «{}». Hay: {}",
                                name, ', '.join([*UNITS, *TEXTS])))
    return names


def _value(node: ast.expr, row: dict):
    """Valor de la fórmula para una fila. Solo admite cuentas y comparaciones."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return known_text(node.value)       # family=='Titanio' o family=='Titanium'
    if isinstance(node, ast.Name):
        return row[node.id]
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPERATIONS:
        return OPERATIONS[type(node.op)](_value(node.operand, row))
    if isinstance(node, ast.BinOp) and type(node.op) in OPERATIONS:
        return OPERATIONS[type(node.op)](_value(node.left, row), _value(node.right, row))
    if isinstance(node, ast.BoolOp):
        found = (_value(v, row) for v in node.values)
        return all(found) if isinstance(node.op, ast.And) else any(found)
    if isinstance(node, ast.Compare) and all(type(op) in OPERATIONS for op in node.ops):
        values = [_value(v, row) for v in (node.left, *node.comparators)]
        return all(OPERATIONS[type(op)](a, b)
                   for op, a, b in zip(node.ops, values, values[1:]))
    raise ValueError(tr("En la fórmula solo valen + - * / ^, comparaciones, and y or"))


def _evaluate(node: ast.expr, names: list[str], row: dict):
    """Valor de la fórmula, o None si a la fila le falta algún dato."""
    if any(row[name] is None for name in names):
        return None
    try:
        return _value(node, row)
    except TypeError:
        raise ValueError(tr("La fórmula mezcla textos y números. Los textos van entre "
                            "comillas: family=='Titanio'")) from None
    except (ZeroDivisionError, OverflowError):
        return None


def _filter(rows: list[dict], where: str) -> list[dict]:
    """Filas que cumplen el filtro; sin el dato que se pide, no se cumple."""
    if not where.strip():
        return rows
    node = _formula(where)
    names = _names(node)
    if not isinstance(node, (ast.Compare, ast.BoolOp)):
        raise ValueError(tr("El filtro «{}» no compara nada. Ejemplo: rho<3000", where))
    return [row for row in rows if _evaluate(node, names, row)]


NOTHING = tr("Ningún material cumple lo que pides")
NOTHING_MISSING = tr("Ningún material cumple lo que pides. A {} no se les puede comprobar: "
                   "su fuente no da algún dato del filtro")


def without_data(where: str) -> int:
    """Cuántos materiales quedan fuera del filtro solo porque la fuente no da algún dato"""
    names = _names(_formula(where))
    return sum(all(any(row[name] is None for name in names) for row in rows)
               for rows in _groups(_rows()).values())


# --- Búsqueda por nombre ---

def _plain(text: str) -> str:
    """«AISI 4130» → «aisi4130»: sin espacios, guiones, tildes ni mayúsculas."""
    letters = unicodedata.normalize("NFD", re.sub(r"[\s\-_/]", "", text).lower())
    return "".join(c for c in letters if not unicodedata.combining(c))


def _matches(row: dict, name: str) -> bool:
    """¿La fila es el material «7075», «7075-T6» o «AS4/3502» (sin el 12k de la mecha)?"""
    if is_ceramic(row) or is_wood(row) or is_polymer(row):     # «alúmina», «pino», «PEI»
        words = [_plain(word) for word in name.split()]
        names = [_plain(word) for text in (*both(row["alloy"]), row.get("common", ""))
                 for word in text.split()]
        names += [_plain(temper) for temper in both(row["temper"])]
        names += _short_names(row)
        return (any(text.startswith(words[0]) for text in names)
                and all(word in "".join(names) for word in words))
    no_tow = re.sub(r" [\d.]+k(?=[ /])", "", row["alloy"])
    return any(_is_named(row, alloy, _plain(name)) for alloy in {row["alloy"], no_tow})


def _short_names(row: dict) -> list[str]:
    """Lo que va entre paréntesis: «nailon 6 (PA6, poliamida 6)» → pa6 y poliamida6."""
    return [_plain(short) for group in re.findall(r"\(([^)]+)\)", row["temper"])
            for short in group.split(",")]


def _plastics(name: str) -> list[dict]:
    """Todos los grados del plástico que se llama justo así: «PP», «PA6», «nailon 6»."""
    found = []
    for row in filter(is_polymer, _rows()):
        spanish_and_english = [temper.partition("(")[0] for temper in both(row["temper"])]
        names = (*both(row["alloy"]), *spanish_and_english, *_short_names(row))
        if _plain(name) in map(_plain, names):
            found.append(row)
    return found


def _basic(rows: list[dict], name: str) -> list[dict]:
    """De un plástico, el grado que se llama justo así («PP») o, si no, los que van sin refuerzo."""
    if not all(is_polymer(row) for row in rows):
        return rows
    return ([row for row in rows if _plain(name) in map(_plain, both(row["alloy"]))]
            or [row for row in rows if row["form"] == PLAIN_RESIN] or rows)


def _is_named(row: dict, alloy: str, wanted: str) -> bool:
    alloy = _plain(alloy)
    if wanted in alloy:
        return True
    start = wanted.find(alloy)
    core = alloy.removeprefix("aisi").removeprefix("clad")
    if start < 0:       # «4130 normalized»: sin «AISI»
        start, alloy = wanted.find(core), core
    if start != 0:
        return False
    temper = wanted[len(alloy):]
    marks = [_plain(word) for word in re.split(r"[\s,()]+", row["temper"])]
    return temper in marks or (len(temper) > 4 and temper in _plain(row["temper"]))


def _search(name: str) -> list[dict]:
    """Filas del material; si alguna se llama justo así, solo esas (7075 y no Clad 7075)."""
    rows = [row for row in _rows() if _matches(row, name)]
    whole = [row for row in rows if _plain(name) in
             [_plain(f"{alloy} {temper}") for alloy, temper in
              product(both(row["alloy"]), both(row["temper"]))]]
    if whole:       # el nombre completo, con su tratamiento
        return whole
    if plastics := _plastics(name):
        return plastics
    exact = [row for row in rows
             if any(_plain(name).startswith(_plain(alloy)) for alloy in both(row["alloy"]))]
    return exact or rows


def _in_family(name: str) -> list[dict]:
    """Filas de una familia por su nombre o el principio: «titanio», «acero inox»."""
    return [row for row in _rows()
            if any(_plain(name) in _plain(family) for family in both(row["family"]))]


def _nothing(where: str) -> str:
    """Por qué no sale nada: el filtro no se cumple, o a la fuente le falta el dato."""
    missing = without_data(where) if where.strip() else 0
    return NOTHING_MISSING.format(missing) if missing else NOTHING


def _groups(rows: list[dict]) -> dict:
    """Filas agrupadas por fuente, aleación y tratamiento."""
    groups = {}
    for row in rows:
        key = (row["source_id"], row["alloy"], row["temper"])
        groups.setdefault(key, []).append(row)
    return groups


# --- Cerámicas, maderas, polímeros y compuestos ---

def is_ceramic(row: dict) -> bool:
    return row["family"] == CERAMIC


def is_wood(row: dict) -> bool:
    return row["family"] == WOOD


def is_polymer(row: dict) -> bool:
    return row["family"] == POLYMER


def is_composite(row: dict) -> bool:
    """Los compuestos dan la temperatura del ensayo; los metales, no."""
    return row["temp"] is not None


def is_brittle(row: dict) -> bool:
    """Las cerámicas y la fibra son casi lineales hasta que se rompen, sin límite elástico."""
    return is_ceramic(row) or is_composite(row)


USUAL = {       # lo habitual de un compuesto o una madera, si no se pide otra cosa
    "direction": lambda row: row["direction"] == "1",
    "temp": lambda row: row["temp"] is None or ROOM[0] <= row["temp"] <= ROOM[1],
    "wet": lambda row: row["wet"] != YES,
    "basis": lambda row: row["basis"] == MEAN,
}


def _usual(rows: list[dict], asked: list[str]) -> list[dict]:
    """Las filas habituales de un material, sin tocar lo que ya se ha pedido."""
    if not all(is_composite(row) or is_wood(row) for row in rows):
        return rows
    for name, test in USUAL.items():
        if name not in asked:
            rows = [row for row in rows if test(row)] or rows
    return rows


def _pool(rows: list[dict], where: str) -> list[dict]:
    """Filas que cumplen el filtro; de cada compuesto o madera, solo las habituales."""
    asked = _names(_formula(where)) if where.strip() else []
    usual = [row for group in _groups(rows).values() for row in _usual(group, asked)]
    return _filter(usual, where)


def _at(rows: list[dict], temp) -> list[dict]:
    """Filas ensayadas a esa temperatura (± 3 °C)."""
    celsius = quantity(temp, "degC").to("degC").magnitude
    found = [r for r in rows if is_composite(r) and abs(r["temp"] - celsius) <= 3]
    if not found:
        there = sorted({round(r["temp"]) for r in rows if is_composite(r)})
        raise ValueError(tr("Sin ensayos a esa temperatura. Hay a: {} °C",
                            ', '.join(map(str, there)))
                         if there else tr("Ese material no tiene ensayos a otras temperaturas"))
    return found


# --- Funciones públicas ---

def find(name: str = "", where: str = "") -> SimpleNamespace:
    """Materiales que cumplen un nombre o un filtro (rho<3000 and Sy>300)"""
    rows = _pool(_search(name) or _in_family(name) if name.strip() else _rows(), where)
    if not rows:
        raise ValueError(_nothing(where))
    found = [SimpleNamespace(
        alloy=group[0]["alloy"], temper=group[0]["temper"], family=group[0]["family"],
        rows=group) for group in _groups(rows).values()]
    return SimpleNamespace(materials=found, references=_references(rows, where),
                           without_data=without_data(where) if where.strip() else 0)


def material(name: str, form: str = "", t: float | None = None, basis: str = "",
             direction: str = "", temp: float | None = None,
             wet: bool = False) -> SimpleNamespace:
    """Ficha de un material: propiedades con unidades y su referencia"""
    rows = _search(name)
    if not rows:
        raise ValueError(tr("No encuentro «{}». Con buscar_material('{}') ves los nombres "
                            "parecidos", name, name[:4]))
    if form:
        rows = [r for r in rows if any(_plain(form) in _plain(f) for f in both(r["form"]))]
    if t is not None:
        mm = quantity(t, "mm").to("mm").magnitude
        rows = [r for r in rows if (r["t_min"] or 0) <= mm <= (r["t_max"] or float("inf"))]
    if basis:
        rows = [r for r in rows if r["basis"].upper() == known_text(basis).upper()]
    if direction:
        rows = [r for r in rows if r["direction"] in ("", str(direction).upper())]
    if wet:
        rows = [r for r in rows if r["wet"] == YES]
    if not rows:
        raise ValueError(tr("«{}» no tiene datos con esa forma, espesor, base, dirección o "
                            "humedad", name))
    if temp is not None:
        rows = _at(rows, temp)
    variants = len(rows)
    given = {"basis": basis, "direction": direction, "wet": wet, "temp": temp is not None}
    rows = [row for group in _groups(rows).values()
            for row in _usual(group, [key for key, value in given.items() if value])]
    return card(_worst(_basic(rows, name)), variants)


def _worst(rows: list[dict]) -> dict:
    """La fila más desfavorable. Todos los valores de una ficha salen de la misma fila."""
    return min(rows, key=lambda r: (r["Sy"] or float("inf"), r["Su"] or float("inf")))


def card(row: dict, variants: int = 1) -> SimpleNamespace:
    """Ficha de una fila de datos: cada propiedad con su unidad, y la referencia"""
    values = {name: None if row[name] is None else Q_(row[name], unit) if unit else row[name]
              for name, unit in UNITS.items()}
    texts = {name: row[name] for name in TEXTS}
    return SimpleNamespace(**values, **texts, detail=row.get("detail", ""), row=row,
                           spec=row.get("spec", ""), kind=row.get("kind", ""),
                           variants=variants, reference=reference(row))


def rank(index: str, where: str = "", top: int = 10, name: str = "") -> SimpleNamespace:
    """Ranking de materiales por un índice de Ashby, de mayor a menor (E^0.5/rho)"""
    if top < 1:
        raise ValueError(tr("top debe ser al menos 1"))
    node = _formula(index)
    names = _names(node)
    if not names or any(n in TEXTS for n in names) or isinstance(node, (ast.Compare, ast.BoolOp)):
        raise ValueError(tr("«{}» no es un índice. Ejemplo: E^0.5/rho", index))
    rows = _pool(_search(name) or _in_family(name) if name.strip() else _rows(), where)
    best = []
    for group in _groups(rows).values():
        # De cada aleación y tratamiento, su variante más desfavorable.
        values = [(v, i) for i, row in enumerate(group)
                  if isinstance(v := _evaluate(node, names, row), float)]
        if values:
            value, i = min(values)
            best.append((value, group[i]))
    if not best:
        raise ValueError(tr("Ningún material cumple lo que pides y tiene esos datos"))
    best.sort(key=lambda item: -item[0])
    shown = best[:top]
    kinds = {row.get("kind", "") for _, row in shown}
    return SimpleNamespace(index=_shown(index), where=where, names=names, ranking=shown,
                           total=len(best), mixed=len(kinds) > 1 and MINIMUM in kinds,
                           references=_references([row for _, row in shown], where))


def indices() -> SimpleNamespace:
    """Índices de Ashby habituales para el mínimo peso o volumen"""
    return SimpleNamespace(ashby=INDICES, reference=ASHBY)


# --- Diagrama de Ashby ---

AXIS_LABELS = {
    "E": ("E [GPa]", "$E$ [GPa]"), "G": ("G [GPa]", "$G$ [GPa]"), "nu": ("ν", r"$\nu$"),
    "rho": ("ρ [kg/m³]", r"$\rho$ [kg/m³]"), "Sy": ("Sy [MPa]", "$S_y$ [MPa]"),
    "Su": ("Su [MPa]", "$S_u$ [MPa]"), "Sc": ("Sc [MPa]", "$S_c$ [MPa]"),
    "Ss": ("Ss [MPa]", "$S_s$ [MPa]"), "Scu": ("Scu [MPa]", "$S_{cu}$ [MPa]"),
    "ILSS": ("ILSS [MPa]", "ILSS [MPa]"), "el": ("el [%]", tr("Alargamiento [%]")),
    "KIC": ("KIC [MPa·m½]", r"$K_{IC}$ [MPa·m$^{1/2}$]"),
}
BEST = 5        # la recta del índice deja por encima a los mejores


def ashby(diagram: str = "E-rho", index: str = "", where: str = "",
          file: str = "") -> SimpleNamespace:
    """Diagrama de Ashby por familias (E-rho), con la recta de un índice; file="g.pdf" lo exporta"""
    y, _, x = diagram.replace(" ", "").partition("-")
    if x not in AXIS_LABELS or y not in AXIS_LABELS or x == y:
        raise ValueError(tr("No conozco el diagrama «{}». Ejemplos: E-rho, Sy-rho, Sy-E "
                            "(propiedades: {})", diagram, ', '.join(AXIS_LABELS)))
    families, used = {}, []
    for group in _groups(_pool(_rows(), where)).values():
        rows = [row for row in group if row[x] and row[y]]
        if rows:        # de cada material, su variante más desfavorable en vertical
            row = min(rows, key=lambda r: r[y])
            families.setdefault(row["family"] or tr("Otros"), []).append(row)
            used.append(row)
    if not used:
        raise ValueError(tr("Ningún material cumple lo que pides y tiene esos datos"))
    series = [SimpleNamespace(kind="points", label=family, tex=family, style="cloud",
                              xs=[row[x] for row in rows], ys=[row[y] for row in rows])
              for family, rows in families.items()]
    texts = []
    if index.strip():
        line, texts = _index_line(index, x, y, used)
        series.append(line)
    editions = _load(USER_DATA)[1]
    names = sorted({editions[r["source_id"]]["edition"] if r["source_id"] else r["source"]
                    for r in used})
    result = SimpleNamespace(
        dim=2, view=None, file="", series=series, texts=texts,
        labels=(AXIS_LABELS[x][0], AXIS_LABELS[y][0]),
        tex_labels=(AXIS_LABELS[x][1], AXIS_LABELS[y][1]), xscale="log", yscale="log",
        title=f"{y}-{x} · " + (tr("{} fuentes", len(names)) if len(names) > 2 else
                               tr("Fuente: {}", ', '.join(names))), references=_references(used))
    for axis, name in (("xlim", x), ("ylim", y)):
        values = [row[name] for row in used]
        setattr(result, axis, (min(values) / 1.15, max(values) * 1.15))
    left, right = result.xlim       # un tercio del ancho, a la izquierda, para la leyenda
    result.xlim = (left / (right / left) ** 0.5, right)
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result


def _index_line(index: str, x: str, y: str, rows: list[dict]) -> tuple:
    """Recta de índice constante, en ejes logarítmicos, y el nombre de los tres mejores."""
    node = _formula(index)
    names = _names(node)
    if not set(names) <= {x, y} or y not in names:
        raise ValueError(tr("El índice «{}» tiene que usar las propiedades del diagrama: {} y {}",
                            _shown(index), y, x))

    def value(a, b):
        return _evaluate(node, names, {x: a, y: b})

    def slopes(a, b):
        base = value(a, b)
        return [math.log(v / base) / math.log(2) for v in (value(2 * a, b), value(a, 2 * b))]

    try:
        (p, q), other = slopes(1.0, 1.0), slopes(7.0, 3.0)
        straight = all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip((p, q), other)) and q
    except (TypeError, ValueError, ZeroDivisionError):
        straight = False
    if not straight:
        raise ValueError(tr("El índice «{}» no es un producto de potencias: no es una recta en "
                            "el diagrama", _shown(index)))
    best = sorted(rows, key=lambda r: -value(r[x], r[y]))
    level = value(best[min(BEST, len(best)) - 1][x], best[min(BEST, len(best)) - 1][y])
    low, high = min(r[x] for r in rows), max(r[x] for r in rows)
    xs = [low * (high / low) ** (i / 40) for i in range(41)]
    ys = [(level / value(1.0, 1.0) / a ** p) ** (1 / q) for a in xs]
    # Solo el tramo que cae dentro del diagrama.
    bottom, top = min(r[y] for r in rows) / 1.15, max(r[y] for r in rows) * 1.15
    inside = [(a, b) for a, b in zip(xs, ys) if bottom <= b <= top]
    line = SimpleNamespace(kind="line", label="", tex="", style="guide",
                           xs=[a for a, _ in inside], ys=[b for _, b in inside])
    named = []
    for row in best:    # sin escribir un nombre encima de otro (se escriben a la derecha)
        near = any(abs(math.log(row[x] / a)) < 0.4 and abs(math.log(row[y] / b)) < 0.2
                   for _, a, b in named)
        if not near and len(named) < 3:
            named.append((row["alloy"], row[x], row[y]))
    return line, named


def _passing(diagram: str, where: str) -> list[tuple[float, float]]:
    """Puntos del diagrama de los materiales que cumplen un filtro."""
    try:
        return [point for s in ashby(diagram, where=where).series for point in zip(s.xs, s.ys)]
    except ValueError:      # ninguno tiene las dos propiedades del diagrama
        return []


def highlight(row: dict, diagram: str = "E-rho", where: str = "") -> SimpleNamespace:
    """El diagrama de Ashby con un material destacado entre los de su familia o su filtro"""
    p = ashby(diagram)
    y, _, x = diagram.partition("-")
    family = row["family"] or tr("Otros")
    own = [s for s in p.series if s.label == family]
    others = SimpleNamespace(kind="points", label=tr("Los demás"), tex=tr("Los demás"), style="cloud",
                             xs=[v for s in p.series if s.label != family for v in s.xs],
                             ys=[v for s in p.series if s.label != family for v in s.ys])
    if where:       # en lugar de su familia, los que cumplen el filtro
        others.xs, others.ys = ([v for s in p.series for v in values(s)]
                                for values in (lambda s: s.xs, lambda s: s.ys))
        passing = _passing(diagram, where)
        own = [SimpleNamespace(kind="points", label=tr("Cumplen el filtro"), tex=tr("Cumplen el filtro"),
                               style="cloud", xs=[a for a, _ in passing],
                               ys=[b for _, b in passing])]
    p.series, p.texts = [others, *own], []
    if row[x] and row[y]:
        p.series.append(SimpleNamespace(kind="points", label="", tex="", style="dots",
                                        xs=[row[x]], ys=[row[y]]))
        p.texts = [(row["alloy"], row[x], row[y])]
    return p


# --- Curva de tensión-deformación ---

RAMBERG_OSGOOD = tr("W. Ramberg y W. R. Osgood, Description of Stress-Strain Curves by Three "
                  "Parameters, NACA TN-902, 1943")
OFFSET = 0.002      # deformación plástica en el límite elástico (0.2 %)
CURVE_POINTS = 200


def stress_strain(item, file: str = "") -> SimpleNamespace:
    """Curva de tensión-deformación aproximada de un material; file="g.pdf" la exporta"""
    row = (item if isinstance(item, dict) else
           material(item).row if isinstance(item, str) else item.row)
    name = " · ".join(text for text in (row["alloy"], row["temper"]) if text)
    if is_wood(row):
        raise ValueError(tr("De las maderas no hay curva: a flexión dejan de ser lineales antes de "
                            "romperse y el manual no da ese tramo"))
    if is_polymer(row) and not row["Sy"]:
        raise ValueError(tr("Sin curva: la fuente de «{}» no da el límite elástico", name))
    if not row["E"] or not (row["Su"] if is_brittle(row) else row["Sy"]):
        raise ValueError(tr("«{}» no tiene los datos de la curva (E y resistencia)", name))
    strains, stresses, marks, shape = _curve(row)
    series = [
        SimpleNamespace(kind="line", label="", tex="", style="main", xs=strains, ys=stresses),
        SimpleNamespace(kind="points", label="", tex="", style="dots",
                        xs=[x for _, x, _ in marks], ys=[y for _, _, y in marks])]
    # El nombre, a la derecha de su punto y no encima.
    texts = [(name, x + 0.03 * max(strains), y) for name, x, y in marks]
    source = _load(USER_DATA)[1].get(row["source_id"])
    result = SimpleNamespace(
        dim=2, view=None, file="", series=series, texts=texts, shape=shape,
        labels=("ε [%]", "σ [MPa]"), tex_labels=(r"$\varepsilon$ [%]", r"$\sigma$ [MPa]"),
        xlim=(0.0, max(strains) * 1.15), ylim=(0.0, max(stresses) * 1.15),
        title=f"{row['alloy']} · {shape} · {source['edition'] if source else row['source']}",
        references=[reference(row), *([RAMBERG_OSGOOD] if "Ramberg" in shape else [])])
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result


def _curve(row: dict) -> tuple[list, list, list, str]:
    """(deformaciones [%], tensiones [MPa], puntos con nombre, cómo se ha calculado)."""
    young = row["E"] * 1000
    if is_brittle(row):
        end = 100 * row["Su"] / young
        return [0.0, end], [0.0, row["Su"]], [("Su", end, row["Su"])], (
            tr("lineal hasta la rotura, a flexión") if is_ceramic(row) else
            tr("lineal hasta la rotura"))
    sy, su, (percent, where) = row["Sy"], row["Su"], _elongation(row)
    plastic = (percent or 0) / 100
    if not su or su <= sy or plastic <= OFFSET:
        end = 100 * sy / young
        return [0.0, end], [0.0, sy], [("Sy", end, sy)], tr("solo el tramo elástico")
    # ε = σ/E + 0.002·(σ/Sy)^n, con n para que en la rotura quede el alargamiento.
    n = math.log(plastic / OFFSET) / math.log(su / sy)

    def strain(stress):
        return 100 * (stress / young + OFFSET * (stress / sy) ** n)

    stresses = [su * i / CURVE_POINTS for i in range(CURVE_POINTS + 1)]
    marks = [("Sy", strain(sy), sy), ("Su", strain(su), su)]
    borrowed = tr(", el de {}", where) if where else ""
    return ([strain(s) for s in stresses], stresses, marks,
            tr("aproximada (Ramberg-Osgood{})", borrowed))


def _elongation(row: dict) -> tuple[float | None, str]:
    """(alargamiento de la fila, dirección de la que sale si no es la suya).

    El manual lo da una sola vez por columna doble: vale el de la misma pieza en la otra
    base y, si tampoco está, el de otra dirección.
    """
    if row["el"]:
        return row["el"], ""
    same = ("source_id", "alloy", "temper", "form", "t_min", "t_max", "detail", "table")
    piece = [r for r in _rows() if r["el"] and all(r.get(n) == row.get(n) for n in same)]
    own = [r["el"] for r in piece if r["direction"] == row["direction"]]
    if own:
        return min(own), ""
    other = min(piece, key=lambda r: r["el"], default=None)
    return (other["el"], other["direction"]) if other else (None, "")


# --- Catálogo: buscar, ver las variantes y escribir la llamada de una ---

def browse(text: str = "") -> list[SimpleNamespace]:
    """Materiales con todas sus variantes, por nombre, por familia o con un filtro (rho<3000)"""
    text = text.strip()
    if re.search("[<>=]", text):
        found = _pool(_rows(), text)
    else:
        found = _plastics(text) or _in_family(text) or _search(text)
    wanted = _groups(found)
    return [SimpleNamespace(alloy=key[1], temper=key[2], family=rows[0]["family"] or tr("Otros"),
                            rows=rows, usual=_worst(_usual(wanted[key], [])))
            for key, rows in _groups(_rows()).items() if key in wanted]


def call(row: dict) -> tuple[str, bool]:
    """(la llamada a material(...) que da esa fila, si da justo esa y no otra parecida)"""
    name = f"{row['alloy']} {row['temper']}".strip()
    low, high = row["t_min"], row["t_max"]
    options = {"form": row["form"] if not is_composite(row) else "", "basis": row["basis"],
               "direction": row["direction"], "wet": row["wet"] == YES,
               "temp": None if row["temp"] is None else round(row["temp"]),
               "t": None if low is None and high is None else
               float(f"{((low or 0) + high) / 2 if high else low * 1.1:.3g}")}
    options = {key: value for key, value in options.items() if value not in ("", None, False)}

    def gives(chosen: dict) -> bool:
        try:
            return material(name, **chosen).row is row
        except ValueError:
            return False

    exact = gives(options)
    for key in list(options):       # fuera lo que no hace falta
        fewer = {k: v for k, v in options.items() if k != key}
        if exact and gives(fewer):
            options = fewer
    units = {"t": " [mm]", "temp": " [C]"}
    written = [f"{key}={value!r}{units.get(key, '')}" for key, value in options.items()]
    return f"material({', '.join([repr(name), *written])})", exact


# --- Referencias ---

def reference(item, bibtex: bool = False) -> str:
    """Referencia de los datos de un material, para la bibliografía (o en BibTeX)"""
    if isinstance(item, str):
        item = material(item)
    row = item if isinstance(item, dict) else item.row
    source = _load(USER_DATA)[1].get(row["source_id"])
    if source is None:      # un CSV del usuario: su propia referencia
        return row["source"]
    place = _place(row)
    if bibtex:
        return "\n".join([
            f"@techreport{{{row['source_id']},",
            f"  title       = {{{source['title']}}},",
            f"  institution = {{{source['author']}}},",
            f"  number      = {{{source['edition']}}},",
            f"  year        = {{{source['year']}}},",
            f"  note        = {{{place.capitalize()}}},",
            f"  url         = {{{source['url']}}}",
            "}"])
    return (f"{source['author']}, {source['title']}, {source['edition']}, {source['date']}, "
            f"{place}. {source['url']}")


def _place(row: dict) -> str:
    """«tabla 3.7.6.0(b1), pág. 3-371», «sección 9.1, pág. 28» o solo la página."""
    table = row.get("table", "")
    if table[:1].isdigit():
        table = tr("tabla {}", table)
    return ", ".join(text for text in (table, tr("pág. {}", row['page'])) if text)


def _references(rows: list[dict], where: str = "") -> list[str]:
    """Una línea por fuente, sin tabla ni página: esas van en cada fila.

    Si el filtro usa sea, scc o fresh, también las de la corrosión.
    """
    sources = _load(USER_DATA)[1]
    asked = _names(_formula(where)) if where.strip() else []
    rules = [rule for row in rows for rule in row["corrosion"] if rule["property"] in asked]
    lines = []
    for row in [*rows, *rules]:
        s = sources.get(row["source_id"])
        line = (f"{s['author']}, {s['title']}, {s['edition']}, {s['date']}. {s['url']}"
                if s else row["source"])
        if line not in lines:
            lines.append(line)
    return lines
