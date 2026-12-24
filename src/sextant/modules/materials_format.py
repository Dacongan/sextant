"""Cómo se muestran los resultados de materials.py. La primera línea es el resumen que
sale en la columna de la Hoja; al pie va siempre la referencia de los datos.
"""

from types import SimpleNamespace

from sextant.format import EMPTY, cell, columns, number, quantity_text
from sextant.i18n import tr
from sextant.modules.materials import (
    MEAN, MINIMUM as MINIMUM_KIND, RANGED, UNITS, YES, is_ceramic, is_composite, is_polymer, is_wood,
    reference,
)

LABELS = [
    ("E", tr("Módulo elástico E")), ("G", tr("Módulo de cortante G")), ("nu", tr("Coef. de Poisson ν")),
    ("rho", tr("Densidad ρ")), ("Sy", tr("Límite elástico Sy")), ("Su", tr("Rotura Su")),
    ("Sc", tr("Límite el. a compresión Sc")), ("Ss", tr("Rotura a cortante Ss")),
    ("Scu", tr("Rotura a compresión Scu")), ("ILSS", tr("Cortante interlaminar ILSS")),
    ("KIC", tr("Tenacidad a la fractura KIC")), ("el", tr("Alargamiento el")),
]
FLEXURE = tr("Resistencia a flexión Su")        # en las cerámicas y las maderas
TENSILE = tr("Resistencia a tracción Su")       # en los plásticos: en el límite elástico o en la rotura
CRUSH = tr("Compresión perpendicular Sc")       # en las maderas, hasta el límite elástico
# Propiedades que una clase de material no tiene: solo salen si la fuente da el dato.
NOT_IN_METALS = ("Scu", "ILSS", "KIC")
NOT_IN_COMPOSITES = ("Sy", "Sc", "KIC")
NOT_IN_CERAMICS = ("Sy", "Sc", "Ss", "ILSS", "el")
NOT_IN_POLYMERS = ("G", "nu", "Sy", "Su", "Sc", "Ss", "Scu", "ILSS", "KIC")
NOT_IN_WOODS = ("G", "nu", "Sy", "Sc", "ILSS", "KIC", "el")
DIRECTIONS = {"1": tr("1: la de la fibra (en un tejido, la urdimbre)"),
              "2": tr("2: transversal a la fibra (en un tejido, la trama)")}
GRAIN = {"1": tr("1: paralela a la fibra"), "2": tr("2: perpendicular a la fibra")}
HEAD_UNITS = {"temp": "T [°C]", "E": "E [GPa]", "G": "G [GPa]", "nu": "ν", "rho": "ρ [kg/m³]",
              "KIC": "KIC [MPa·m½]", "el": "el [%]"}
WATER = [tr("muy mala"), tr("mala"), tr("regular"), tr("buena"), tr("excelente"), tr("inerte")]     # de 0 a 5
CRACKING = ["", tr("resistencia baja"), tr("resistencia media"), tr("resistencia alta")]
CORROSION = [       # (propiedad, nombre, palabra de cada valor)
    ("sea", tr("En agua de mar"), WATER), ("fresh", tr("En agua dulce"), WATER),
    ("scc", tr("Agrietamiento en agua salada"), CRACKING),
]
CORROSION_GUIDE = tr("La corrosión es una valoración orientativa: depende también del oxígeno, la "
                   "velocidad y la temperatura del agua y de los metales en contacto.")
BASES = {
    "A": tr("A: lo supera el 99 % de la población, con un 95 % de confianza"),
    "B": tr("B: lo supera el 90 % de la población, con un 95 % de confianza"),
    "S": tr("S: mínimo de la especificación"),
    MEAN: tr("media de los ensayos, no un mínimo de diseño"),
}
MINIMUM = tr("Son mínimos de diseño, no valores típicos.")
OLD = tr("El MIL-HDBK-5J ya no está en vigor (lo sustituye el MMPDS): no vale para certificar.")
MIXED = tr("⚠ El ranking mezcla mínimos de diseño con otros tipos de valor: no son comparables.")
VARIANTS = tr("Es la variante de menor Sy de las {} que hay; acota con form, t, basis o direction.")
COMPOSITE = tr("Los compuestos son ensayos de una lámina, en la dirección de la fibra, a temperatura "
             "ambiente y sin humedad si no se pide otra cosa. Un laminado real rinde menos.")
OLD_17 = tr("El MIL-HDBK-17-2F es de 2002 y muchos ensayos son de pocas probetas (Screening): "
          "no vale para certificar. Le sigue el CMH-17.")
CERAMIC = tr("En las cerámicas, Su es la resistencia a flexión, no a tracción. Son valores típicos, "
           "no mínimos: cambian con la porosidad, el grano y el proceso.")
WOOD = tr("Las maderas son medias de probetas pequeñas, sin nudos ni defectos: una pieza real "
        "aguanta menos y se calcula con las tablas de su clase resistente. Su es a flexión y E no "
        "corrige la flecha por cortante (con ella, sube un 10 %).")
POLYMER = tr("Los datos de los plásticos son típicos y salen casi todos de catálogos de "
             "fabricantes: cambian con el grado, el proceso, la temperatura y la velocidad de "
             "carga. Bajo carga mantenida, el plástico cede con el tiempo.")
PLASTIC = tr("De los plásticos comunes el manual da rangos: el valor es el punto medio, calculado, y "
             "en la ficha va el rango entre paréntesis. Su es la resistencia a tracción, que puede "
             "ser la del límite elástico o la de rotura.")
OLD_700 = tr("El MIL-HDBK-700A es de 1975 y no dice de dónde salen sus valores: sirven para comparar y "
             "preseleccionar; para calcular, usa la hoja técnica del fabricante.")
WOOD_VARIANTS = tr("Hay {} datos que encajan; acota con form (origen), direction o wet (en verde).")
SIMILAR = tr("Hay {} materiales que encajan con ese nombre; escribe el nombre completo.")
CONDITIONS = tr("Hay {} ensayos que encajan; acota con direction, temp, wet o basis.")
WITHOUT_DATA = tr("Otros {} materiales no se pueden comprobar: su fuente no da algún dato del filtro.")
TESTS = tr("Ensayos: {}")
MAX_LISTED = 40


def _title(row) -> str:
    return " · ".join(text for text in (row["alloy"], row["temper"]) if text)


def _thickness(row) -> str:
    low, high = row["t_min"], row["t_max"]
    if low is None and high is None:
        return ""
    if low is None:
        return tr("hasta {} mm", number(high))
    if high is None:
        return tr("desde {} mm", number(low))
    return f"{number(low)} mm" if low == high else f"{number(low)}–{number(high)} mm"


def _is_metal(row) -> bool:
    return not (is_ceramic(row) or is_composite(row) or is_wood(row) or is_polymer(row))


def warnings(rows) -> list[str]:
    out = [MINIMUM] if any(row.get("kind") == MINIMUM_KIND for row in rows) else []
    out += [COMPOSITE] if any(is_composite(row) for row in rows) else []
    out += [CERAMIC] if any(is_ceramic(row) for row in rows) else []
    # Estos hablan de una fuente concreta: no valen para los materiales del usuario.
    about = (("mil_hdbk_5j", OLD), ("mil_hdbk_17_2f", OLD_17), ("wood_handbook", WOOD),
             ("nasa_tm_89104", POLYMER), ("mil_hdbk_700a", PLASTIC), ("mil_hdbk_700a", OLD_700))
    return out + [text for source, text in about
                  if any(row["source_id"] == source for row in rows)]


def test_notes(row) -> str:
    """Cómo se han obtenido los valores; en los metales lo dice ya la base (A, B o S)."""
    notes = "" if _is_metal(row) else row.get("notes")
    return TESTS.format(notes) if notes else ""


def variant_text(row) -> str:
    """Lo que distingue a una variante: «Sheet · 0.5–1.2 mm · base A · L» o «2 · 82 °C · húmeda»."""
    if is_composite(row):
        parts = [tr("dirección {}", row['direction']), f"{row['temp']:.0f} °C",
                 tr("con humedad") if row["wet"] == YES else "", _basis_text(row)]
    elif is_wood(row):
        parts = [row["form"], {YES: tr("en verde"), "no": tr("seca")}.get(row["wet"], ""),
                 tr("dirección {}", row['direction']) if row["direction"] else ""]
    else:
        parts = [row["form"], _thickness(row), row.get("detail", ""), _basis_text(row),
                 row["direction"]]
    return " · ".join(part for part in parts if part)


def _basis_text(row) -> str:
    return tr("base {}", row['basis']) if len(row["basis"]) == 1 else row["basis"]


def about_rows(m: SimpleNamespace) -> list[tuple[str, str]]:
    """De qué es la ficha: familia, forma, espesor, condiciones y base."""
    row, composite, wood = m.row, is_composite(m.row), is_wood(m.row)
    form = tr("Fibra y matriz") if composite else tr("Origen") if wood else tr("Forma")
    moisture = ({YES: tr("en verde, recién cortada"), "no": tr("seca, al 12 % si no se dice otra")}
                if wood else
                {YES: tr("probeta con humedad"), "no": tr("probeta sin acondicionar")})
    about = [(tr("Familia"), m.family), (form, m.form),
             (tr("Espesor"), _thickness(row)),
             (tr("Detalle"), m.detail), (tr("Especificación"), m.spec),
             (tr("Dirección"), (GRAIN if wood else DIRECTIONS).get(m.direction, m.direction)),
             (tr("Temperatura"), f"{number(row['temp'])} °C" if composite else ""),
             (tr("Humedad"), moisture.get(m.wet, m.wet)),
             (tr("Base"), BASES.get(m.basis, m.basis))]
    return [(label, text) for label, text in about if text]


def value_rows(m: SimpleNamespace) -> list[tuple[str, str]]:
    """Las propiedades con su unidad; «—» si la fuente no da el dato."""
    flexure = is_ceramic(m.row) or (is_wood(m.row) and m.direction != "2")
    hidden = (NOT_IN_CERAMICS if is_ceramic(m.row) else NOT_IN_WOODS if is_wood(m.row) else
              NOT_IN_POLYMERS if is_polymer(m.row) else
              NOT_IN_COMPOSITES if is_composite(m.row) else NOT_IN_METALS)
    labels = dict(LABELS) | ({"Su": FLEXURE} if flexure else {}) | (
        {"Sc": CRUSH} if is_wood(m.row) else {"Su": TENSILE} if is_polymer(m.row) else {})
    return [(label, EMPTY if getattr(m, name) is None else quantity_text(getattr(m, name))
             + _limits(m.row, name) if UNITS[name] else number(getattr(m, name)))
            for name, label in labels.items()
            if name not in hidden or getattr(m, name) is not None]


def _limits(row, name: str) -> str:
    """El rango que da la fuente: « (1.10–1.55)», en las unidades del valor."""
    if name not in RANGED or row.get(f"{name}_min") is None:
        return ""
    return f" ({number(row[f'{name}_min'])}–{number(row[f'{name}_max'])})"


def corrosion_rows(m: SimpleNamespace) -> list[tuple[str, str]]:
    """Cómo resiste al agua, en palabras; las fuentes solo valoran metales."""
    if not _is_metal(m.row):
        return []
    return [(name, EMPTY if getattr(m, key) is None else words[int(getattr(m, key))])
            for key, name, words in CORROSION]


def corrosion_notes(row) -> list[str]:
    """De dónde sale cada valoración, con lo que explica la fuente."""
    names = {key: name for key, name, _ in CORROSION}
    unexplained = tr("según tratamiento y resistencia")
    lines = [tr("{}: {}. Fuente: {}", names[rule["property"]], rule["note"] or unexplained,
                reference(rule)) for rule in row["corrosion"]]
    return [*lines, CORROSION_GUIDE] if lines else []


def _material(m: SimpleNamespace) -> str:
    row, composite = m.row, is_composite(m.row)
    short = [f"{name} = {quantity_text(getattr(m, name))}" for name in ("E", "rho", "Sy", "Su", "KIC")
             if getattr(m, name) is not None]
    lines = [f"{_title(row)}: {', '.join(short)}"]
    lines.append(columns([list(v) for v in [*about_rows(m), ("", ""), *value_rows(m),
                                          *corrosion_rows(m)]]))
    if m.variants > 1:
        text = (SIMILAR if is_ceramic(row) or is_polymer(row) else CONDITIONS if composite else
                WOOD_VARIANTS if is_wood(row) else VARIANTS)
        lines.append(text.format(m.variants))
    if test_notes(row):
        lines.append(test_notes(row))
    return "\n".join([*lines, *warnings([row]), tr("Fuente: {}", m.reference), *corrosion_notes(row)])


def _ranking(r: SimpleNamespace) -> str:
    first = r.ranking[0]
    lines = [tr("{}: 1.º {} ({})", r.index, _title(first[1]), number(first[0]))]
    head = ["", r.index, *[HEAD_UNITS.get(n, f"{n} [{UNITS[n]}]")
                           for n in r.names], tr("Material"), tr("Forma"), tr("Base"), tr("Tabla · página")]
    rows = [head]
    for i, (value, row) in enumerate(r.ranking, start=1):
        rows.append([str(i), number(value), *[cell(row[n]) for n in r.names], _title(row),
                     row["form"], " ".join(t for t in (row["basis"], row["direction"]) if t),
                     " · ".join(t for t in (row.get("table"), row.get("page")) if t) or EMPTY])
    lines.append(columns(rows))
    lines.append(tr("{} de {} materiales; de cada uno, su variante más desfavorable. E y G en "
                    "GPa, resistencias en MPa y ρ en kg/m³.", len(r.ranking), r.total))
    if r.mixed:
        lines.append(MIXED)
    return "\n".join([*lines, *warnings([row for _, row in r.ranking]),
                      *[tr("Fuente: {}", text) for text in r.references]])


def _range(rows, name: str) -> str:
    values = [row[name] for row in rows if row[name] is not None]
    if not values:
        return EMPTY
    low, high = min(values), max(values)
    return cell(low) if low == high else f"{cell(low)}–{cell(high)}"


def _found(r: SimpleNamespace) -> str:
    lines = [tr("{} materiales", len(r.materials))]
    rows = [[tr("Material"), tr("Familia"), "E [GPa]", "ρ [kg/m³]", "Sy [MPa]", "Su [MPa]"]]
    for m in r.materials[:MAX_LISTED]:
        rows.append([_title(m.rows[0]), m.family,
                     *[_range(m.rows, name) for name in ("E", "rho", "Sy", "Su")]])
    lines.append(columns(rows))
    if len(r.materials) > MAX_LISTED:
        lines.append(tr("… y {} más: acota con un nombre o un filtro.",
                        len(r.materials) - MAX_LISTED))
    if r.without_data:
        lines.append(WITHOUT_DATA.format(r.without_data))
    return "\n".join([*lines, *warnings([m.rows[0] for m in r.materials]),
                      *[tr("Fuente: {}", text) for text in r.references]])


def format_result(value) -> str | None:
    """Texto de un resultado de materials.py, o None si no es suyo."""
    if hasattr(value, "ranking"):
        return _ranking(value)
    if hasattr(value, "materials"):
        return _found(value)
    if hasattr(value, "ashby"):
        rows = [[tr("Índice"), tr("Para")], *[list(item) for item in value.ashby]]
        return "\n".join([tr("{} índices", len(value.ashby)), columns(rows),
                          tr("Fuente: {}", value.reference)])
    if hasattr(value, "variants") and hasattr(value, "row"):
        return _material(value)
    return None
