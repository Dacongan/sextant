"""Lógica del menú de funciones (Ctrl+F en la Hoja) y del autocompletado con Tab.

Funciones puras, sin Textual: qué funciones salen en cada categoría, cómo se escribe
la llamada que se inserta en la Hoja y qué nombres completa Tab. La vista está en
tui/function_menu.py y tui/module_tab.py.

Cada función sale con su nombre en la Hoja (el primer atajo de evaluator.SHORTCUTS)
y en la categoría que declara su módulo (CATEGORY y CATEGORY_ORDER). Un módulo nuevo
aparece solo en cuanto sus funciones tengan atajo en la Hoja.
"""

import inspect
import re
import sys
import unicodedata

from sextant.evaluator import SHORTCUTS, evaluate, result_warning
from sextant.i18n import tr
from sextant.names import ENGLISH_NAMES, shown_name
from sextant.sheet import replace_units, split_comment

# Atajos de evaluator.py y units.py, que no son módulos del menú: su categoría.
EXTRA_CATEGORIES = {"conj": tr("Complejos"), "re": tr("Complejos"), "im": tr("Complejos"),
                    "diagrama": tr("Gráficas"),
                    "convert": tr("Unidades"), "converttemp": tr("Unidades")}

# Atajos que no salen en el menú: el formulario de Termo ya escribe agua(...) y
# sat(...) como estado(...), las unidades van entre corchetes y barrido(...) necesita
# la hoja entera, así que no tiene vista previa (se completa con Tab).
# Ejemplos para las casillas de los formularios: por parámetro o por (función, parámetro).
# Es opcional: sin ejemplo, la casilla dice el tipo de dato.
EXAMPLES = {
    "where": "rho<3000 and Sy>400", "index": "E^0.5/rho", "file": tr("g.pdf, g.svg o g.png"),
    ("buscar_material", "name"): tr("7075, titanio…"), ("ranking", "name"): "7075",
    ("material", "name"): "7075-T651, AS4/3501-6…", ("material", "form"): "plate, sheet, bar…",
    ("material", "t"): tr("espesor: 10 [mm]"), ("material", "basis"): tr("A, B, S o media"),
    ("material", "direction"): tr("L, LT o ST; 1 o 2 en compuestos"),
    ("material", "temp"): tr("del ensayo: 82 [C]"), ("material", "wet"): tr("True: probeta con humedad"),
    ("ranking", "top"): tr("cuántos"), ("ashby", "diagram"): "E-rho, Su-rho, KIC-E…",
    "item": tr("'7075-T651' o m1"), ("elemento", "name"): tr("Fe, hierro o 26"),
    "bibtex": tr("True para BibTeX"), "f": "x^2*sin(x)", "var": tr("la variable, si no es x"),
    "point": "0, oo…", "df": tr("grados de libertad"), "p": tr("probabilidad, de 0 a 1"),
    "conf": tr("nivel de confianza"), "alpha": tr("nivel de significación"), "mu": tr("media"),
    "sigma": tr("desviación típica"), "k": tr("cuántas veces"),
    ("binomial", "n"): tr("número de pruebas"), ("poisson", "lam"): tr("media"),
    ("exponencial", "lam"): tr("tasa: 1/media"), "groups": "[1, 2, 3], [2, 3, 5]", "h": tr("paso"), "xf": tr("x final"), "x0": tr("x inicial"),
    ("trapecios", "f"): "x^2, o [1, 4, 9]", ("simpson", "f"): "x^2, o [1, 4, 9]",
    ("simpson38", "f"): "x^2, o [1, 4, 9, 16]", ("edo", "eq"): "y'' + 4*y = 0",
    ("edo", "ics"): "y(0)=1, y'(0)=0", "eqs": "y'' + 4*y = 0", "data": "[1.2, 1.4, 1.3]",
    ("laplace", "f"): "exp(-2*t)*sin(3*t)", ("laplace_inversa", "F"): "1/(s^2 + 2*s + 5)",
    ("trifasica", "U"): "400 [V]", ("trifasica", "Z"): tr("una para las tres fases, o [Z_R, Z_S, Z_T]"),
    ("trifasica", "load"): tr("'estrella' o 'triangulo'"), "neutral": tr("0 [ohm] si es ideal"), "line": "0.2+0.4j [ohm]",
    "sequence": tr("'directa' o 'inversa'"), ("trifasica", "voltage"): tr("'linea' o 'fase'"), "origin": tr("'ST' o 'RS'"),
    ("compensar", "load"): tr("c, el resultado de trifasica, o 20 [kW]"), "pf": "0.95", ("compensar", "f"): "50 [Hz]",
    ("compensar", "voltage"): tr("solo con 20 [kW]: 400 [V]"), "from_pf": tr("solo con 20 [kW]: 0.7"),
    "nature": tr("'i' (inductivo) o 'c' (capacitivo)"),
    "pieces": tr("rectangulo(12 [cm], 1 [cm]), perfil('IPE 300')…"),
    ("rectangulo", "b"): "12 [cm]", ("rectangulo", "h"): "1 [cm]", ("circulo", "d"): "10 [cm]", ("tubo", "d"): "10 [cm]",
    ("tubo", "t"): "5 [mm]", ("triangulo", "b"): "6 [cm]", ("triangulo", "h"): "9 [cm]", "points": "[0 0; 5 0; 0 8] [cm]",
    ("perfil_I", "h"): "300 [mm]", ("perfil_I", "b"): "150 [mm]", ("perfil_U", "h"): "180 [mm]", ("perfil_U", "b"): "70 [mm]",
    "tw": tr("alma: 7.1 [mm]"), "tf": tr("alas: 10.7 [mm]"), "r": tr("radio de acuerdo: 15 [mm]"), ("perfil", "name"): "IPE 300",
    "rotation": tr("grados, antihorario: 180"), "hole": tr("True: quita material"),
    ("perfil", "file"): tr("otro CSV de perfiles"),
    **{(name, axis): tr("la {} de su centroide: 15 [cm]", axis) for axis in "xy" for name in
       ("rectangulo", "circulo", "tubo", "triangulo", "poligono", "perfil_I", "perfil_U", "perfil")},
    ("viga", "length"): "8 [m]", "items": tr("apoyo(0 [m]), apoyo(8 [m]), carga(20 [kN], 4 [m])"), "section": tr("s, el resultado de seccion"),
    ("viga", "E"): "210 [GPa]", "sigma_e": "275 [MPa]", "gamma_M": "1.05", "pinned": tr("True: fijo; False: deslizante"),
    "angle": tr("grados desde la vertical: 30"), ("carga", "P"): "20 [kN]", ("momento", "M"): "12 [kN*m]", ("repartida", "q"): "5 [kN/m]",
    ("repartida", "a"): "0 [m]", ("repartida", "b"): "8 [m]", ("repartida", "q2"): tr("solo si es trapecial: 12 [kN/m]"),
    **{(name, "x"): "4 [m]" for name in ("apoyo", "empotrado", "rotula", "carga", "momento")},
    "sx": tr("80 [MPa], + si es tracción"), "sy": "-20 [MPa]", "txy": tr("30 [MPa], + si sube en la cara derecha"),
    ("pandeo", "L"): tr("4 [m]; o uno por plano: (6 [m], 3 [m])"), ("pandeo", "E"): "210 [GPa]", "beta": tr("0.7; o uno por plano: (1, 0.5)"),
    "supports": tr("'empotrada-libre', 'biarticulada'…"), ("pandeo", "N"): "160 [kN]", "curve": tr("Eurocódigo 3: 'a'; o una por plano: ('b', 'c')"),
    "gamma_M1": "1.05",
    "A": "[2 1; 1 3]", "b": "[1; 2]", ("integral", "b"): "10, oo…",
    ("trapecios", "b"): tr("límite superior"), ("simpson", "b"): tr("límite superior"),
    ("simpson38", "b"): tr("límite superior"), "alt": tr("two-sided, less o greater"),
    "flow": tr("caudal: 1 [kg/s]"), "inlet": tr("un estado: a1"), "outlet": tr("un estado: a2"),
    "unit_from": "bar", "unit_to": "psi",
}
HIDDEN = {"agua", "sat", "unidad", "barrido"}


def _module_of(func):
    return sys.modules[func.__module__]


def catalog() -> dict[str, list[tuple[str, object]]]:
    """{categoría: [(nombre en la Hoja, función), ...]}, en el orden del menú.

    Dentro de cada categoría, las funciones van en el orden en que se definen en
    su módulo; las de EXTRA_CATEGORIES, al final.
    """
    seen, entries = set(), []
    for name, func in SHORTCUTS.items():
        if func in seen or name in HIDDEN:
            continue
        seen.add(func)
        module = _module_of(func)
        category = EXTRA_CATEGORIES.get(name) or getattr(module, "CATEGORY", None)
        if category is None:
            continue
        entries.append((category, name, func))

    orders = {}
    for name, func in SHORTCUTS.items():
        module = _module_of(func)
        if hasattr(module, "CATEGORY"):
            orders[module.CATEGORY] = module.CATEGORY_ORDER

    def position(entry):
        category, name, func = entry
        line = 10**6 if name in EXTRA_CATEGORIES else func.__code__.co_firstlineno
        return orders.get(category, 1000), line

    result: dict[str, list] = {}
    for category, name, func in sorted(entries, key=position):
        result.setdefault(category, []).append((shown_name(name), func))
    return result


def label(func) -> str:
    """Primera línea del docstring: la etiqueta de la función en el menú."""
    doc = (func.__doc__ or "").strip().splitlines()
    return tr(doc[0]) if doc else ""


def example(name: str, param: str) -> str:
    """Ejemplo para una casilla del formulario de una función, o "" si no hay."""
    return EXAMPLES.get((ENGLISH_NAMES.get(name, name), param)) or EXAMPLES.get(param, "")


def search(menu: dict, text: str) -> list[tuple[str, object]]:
    """Funciones que tienen todas las palabras en el nombre, la etiqueta o la categoría.

    Van primero las que las tienen en el nombre.
    """
    words = _plain(text).split()
    found = [(name, func) for category, entries in menu.items() for name, func in entries
             if all(word in _plain(f"{name} {label(func)} {category}") for word in words)]
    return sorted(found, key=lambda entry: not all(word in _plain(entry[0]) for word in words))


def _plain(text: str) -> str:
    """Sin tildes ni mayúsculas."""
    letters = unicodedata.normalize("NFD", text.lower())
    return "".join(c for c in letters if not unicodedata.combining(c))


def quote(text: str) -> str:
    """Texto como argumento de la Hoja, entre comillas simples ('R134a').

    Si ya viene entre comillas, se deja; si lleva comillas simples dentro (y'' en
    una EDO), va entre dobles.
    """
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text
    return f'"{text}"' if "'" in text else f"'{text}'"


def call_text(name: str, func, texts: list[str]) -> str:
    """La llamada que se escribe en la Hoja, con lo escrito en cada casilla.

    Un texto por parámetro de la función, en orden. Las casillas vacías de los
    parámetros opcionales se omiten, y los que van detrás se pasan por su nombre.
    Los parámetros de tipo str van entre comillas. Falta un obligatorio → ValueError.
    """
    args, by_name = [], False
    for param, text in zip(inspect.signature(func).parameters.values(), texts):
        text = text.strip()
        if not text:
            if param.default is inspect.Parameter.empty and param.kind is not param.VAR_POSITIONAL:
                raise ValueError(tr("Falta el valor de {}", param.name))
            by_name = True
            continue
        if param.annotation is str:
            text = quote(text)
        if param.kind is param.VAR_POSITIONAL:
            args.append(text)
        elif by_name or param.kind is param.KEYWORD_ONLY:
            args.append(f"{shown_name(param.name)}={text}")
        else:
            args.append(text)
    return f"{name}({', '.join(args)})"


def preview(call: str, session: dict):
    """Valor de la llamada como lo calcularía la Hoja, sin cambiar la sesión."""
    code, _ = split_comment(call)
    return evaluate(replace_units(code), dict(session))


def preview_warning(call: str, value, session: dict) -> str | None:
    """El aviso que daría la Hoja con esa llamada, o None."""
    code, _ = split_comment(call)
    return result_warning(replace_units(code), value, session)


def sheet_names() -> list[str]:
    """Nombres de función que Tab completa en la Hoja, sin repetir, en el idioma de la interfaz."""
    return sorted({shown_name(name) for name in SHORTCUTS})


def completions(prefix: str) -> list[str]:
    """Nombres de función que empiezan por `prefix`; si no hay ninguno, los del otro idioma."""
    if not prefix:
        return []
    names = [name for name in sheet_names() if name.startswith(prefix)]
    return names or sorted(n for n in {*SHORTCUTS, *ENGLISH_NAMES} if n.startswith(prefix))


def common_prefix(names: list[str]) -> str:
    """Lo que tienen en común al principio todos los nombres ('rk4', 'rk4_sis' → 'rk4')."""
    if not names:
        return ""
    first, last = min(names), max(names)
    n = 0
    while n < len(first) and first[n] == last[n]:
        n += 1
    return first[:n]


def signature_hint(name: str) -> str:
    """La firma de un atajo con su etiqueta: 'pol(z: complex)  Binómica → polar ...'."""
    func = SHORTCUTS[ENGLISH_NAMES.get(name, name)]
    try:
        signature = str(inspect.signature(func)).split(" -> ")[0]
    except (TypeError, ValueError):
        signature = "(...)"
    signature = re.sub(r"(?<=[(\s*])\w+(?=[:=,)])", lambda found: shown_name(found[0]), signature)
    return f"{name}{signature}  {label(func)}".rstrip()
