"""Evalúa las expresiones de la Hoja y de `sextant calc`.

AVISO: el filtro de este archivo NO es un sandbox. Solo evita errores y usos
obvios (import, open, __class__...). Sextant evalúa lo que escribe el propio
usuario en su terminal; no uses este evaluador con texto que venga de otra
persona o de internet.

Hay dos caminos:
- Rápido: números con cmath (sqrt(-4) da 2j). No importa SymPy.
- Simbólico: si la expresión usa x, solve, diff... se evalúa con SymPy y el
  resultado es exacto (sqrt(8) da 2*sqrt(2)).
"""

import ast
import cmath
import io
import math
import operator
import re
import tokenize
import warnings
from functools import lru_cache, wraps

from sextant.columns import as_lists, by_rows, field, gap_warning, item, operate, whole
from sextant import csv_columns
from sextant.format import is_quantity, is_sympy, unit_label
from sextant.i18n import tr
from sextant.modules import (beams, buckling, calculus, elements, ideal_gas, laplace, materials, naval, odes, phasors, plot,
                             psychro, sections, stats, stresses, systems, thermo, three_phase, units)
from sextant.names import FREE_NAMES, shown_name, to_spanish
from sextant.uncertainty import USAGE as PLUS_MINUS_USAGE, common, has_plus_minus


def water(**props):
    """agua(P=10, T=300): estado del agua con dos propiedades"""
    return thermo.state("Water", **props)


def sat(fluid: str = "Water", ref: str = "ASHRAE", **prop):
    """sat(P=10) o sat("R134a", T=-10): saturación (agua si no se dice el fluido)"""
    return thermo.saturation(fluid, ref, **prop)


PSYCHRO = (["psicro"], ["psychro"])     # el tipo de diagrama, como lo escribe el usuario


def diagram(*items, file: str = "", join: bool = True, fluid: str = "", ref: str = "ASHRAE",
            P=None, altitude=None):
    """diagrama(e1, e2, 'p-h') de Termo o diagrama(a1, a2) psicrométrico; file='d.pdf' lo exporta"""
    kinds = [i for i in items if isinstance(i, str)]
    states = [s for i in items if not isinstance(i, str)
              for s in (i if isinstance(i, (list, tuple)) else [i])]
    air = [hasattr(s, "Twb") for s in states]
    if any(air) and not all(air):
        raise ValueError(tr("Mezclas estados de Termo y de Psicro: van en diagramas distintos"))
    if len(kinds) > 1:
        raise ValueError(tr("Da un solo tipo de diagrama, no {}", ', '.join(kinds)))
    wants_air = (states and all(air)) or kinds in PSYCHRO or P is not None \
        or altitude is not None
    if wants_air:
        if states and not all(air):
            raise ValueError(tr("P y altitude son del diagrama psicrométrico, no de Termo"))
        if fluid or (kinds and kinds not in PSYCHRO):
            raise ValueError(tr("El diagrama psicrométrico no tiene tipos ni fluido: diagrama(a1, a2)"))
        if states:
            return psychro.diagram(states, join=join, file=file, P=P, altitude=altitude)
        return psychro.diagram(file=file, P=P, altitude=altitude)
    if not states and not fluid:
        raise ValueError(tr("Da estados, fluid='agua' para la campana sola o 'psicro' "
                            "para el diagrama psicrométrico vacío"))
    return thermo.diagram(states, kinds[0] if kinds else "T-s", file=file, fluid=fluid, ref=ref)


def conj(z):
    """conj(I): conjugado de un complejo, con su unidad si la tiene"""
    if type(z).__module__.startswith("sympy"):
        import sympy as sp
        return sp.conjugate(z)
    return z.conjugate()


def real_part(z):
    """re(S): parte real (P de una potencia compleja), con su unidad si la tiene"""
    if type(z).__module__.startswith("sympy"):
        import sympy as sp
        return sp.re(z)
    return z.real


def imag_part(z):
    """im(S): parte imaginaria (Q de una potencia compleja), con su unidad si la tiene"""
    if type(z).__module__.startswith("sympy"):
        import sympy as sp
        return sp.im(z)
    return z.imag


def sweep(variable, start, stop, *outputs, n=10, file=""):
    """Tabla paramétrica con Ctrl+R: barrido(P1, 1 [bar], 9 [bar], eta, n=20)"""
    # En la Hoja, la línea barrido(...) la calcula sweep.py. Aquí solo se llega desde otro sitio.
    raise ValueError(tr("barrido(...) va sola en una línea de la Hoja y se calcula con Ctrl+R"))


# Atajos de los módulos, disponibles en los dos caminos (rápido y simbólico).
SHORTCUTS = {
    "conj": conj, "re": real_part, "im": imag_part,
    "pol": phasors.polar, "polar": phasors.polar, "rect": phasors.rect,
    "par": phasors.par, "power": phasors.power, "roots": phasors.roots,
    "trifasica": three_phase.three_phase, "compensar": three_phase.compensate,
    "linear": systems.linear,
    "agua": water, "estado": thermo.state, "sat": sat, "tabla": thermo.table,
    "gas_ideal": ideal_gas.ideal_gas,
    "aire": psychro.air, "mezcla": psychro.mix, "proceso": psychro.process,
    "sensible": psychro.sensible, "bateria": psychro.cooling_coil,
    "humidificar": psychro.steam, "evaporativo": psychro.evaporative,
    "impulsion": psychro.supply, "altitud": psychro.pressure_at,
    "primitiva": calculus.antiderivative, "integral": calculus.definite,
    "derivada": calculus.derivative, "limite": calculus.limit_at,
    "trapecios": calculus.trapezoid, "simpson": calculus.simpson,
    "simpson38": calculus.simpson38,
    "edo": odes.solve_ode, "euler": odes.explicit_euler, "euler_exp": odes.explicit_euler,
    "euler_imp": odes.implicit_euler, "heun": odes.heun,
    "rk2": odes.midpoint, "punto_medio": odes.midpoint, "rk4": odes.rk4,
    "euler_sis": odes.explicit_euler_system, "euler_imp_sis": odes.implicit_euler_system,
    "rk4_sis": odes.rk4_system,
    "laplace": laplace.laplace, "laplace_inversa": laplace.inverse,
    "plot": plot.plot, "diagrama": diagram, "barrido": sweep,
    "gauss": systems.gauss, "det": systems.det, "inv": systems.inv,
    "rango": systems.rank, "rank": systems.rank, "autovalores": systems.eigen,
    "normal": stats.normal, "zq": stats.zq, "t_student": stats.t_dist, "tq": stats.tq,
    "chi2": stats.chi2, "chi2q": stats.chi2q, "f_snedecor": stats.f_dist, "fq": stats.fq,
    "binomial": stats.binomial, "poisson": stats.poisson, "exponencial": stats.exponential,
    "media": stats.mean, "desviacion": stats.deviation, "describir": stats.describe,
    "ic_media": stats.ci_mean, "ic_proporcion": stats.ci_proportion,
    "ic_varianza": stats.ci_variance,
    "contraste_media": stats.test_mean, "contraste_proporcion": stats.test_proportion,
    "contraste_varianza": stats.test_variance, "contraste_medias": stats.test_two_means,
    "contraste_varianzas": stats.test_two_variances, "anova": stats.anova,
    "ajuste_lineal": stats.fit_linear, "ajuste_pol": stats.fit_poly,
    "ajuste_exp": stats.fit_exp, "ajuste_pot": stats.fit_power, "ajuste": stats.fit_curve,
    "grafica_ajuste": stats.fit_plot, "tabla_datos": stats.data_table, "comun": common, "columnas": stats.read_columns,
    "flotacion": naval.waterplane, "carena_cuadernas": naval.sections_volume,
    "carena_flotaciones": naval.waterlines_volume, "hidrostaticas": naval.hydrostatics,
    "estabilidad": naval.stability,
    "curva_gz": naval.righting_curve, "diagrama_gz": naval.righting_plot,
    "seccion": sections.section, "rectangulo": sections.rectangle, "circulo": sections.circle,
    "tubo": sections.tube, "triangulo": sections.triangle, "poligono": sections.polygon,
    "viga": beams.beam, "apoyo": beams.support, "empotrado": beams.fixed, "rotula": beams.hinge, "carga": beams.load,
    "repartida": beams.distributed, "momento": beams.moment, "mohr": stresses.mohr, "pandeo": buckling.buckling,
    "perfil_I": sections.profile_i, "perfil_U": sections.profile_u, "perfil": sections.profile,
    "material": materials.material, "buscar_material": materials.find,
    "ranking": materials.rank, "indices": materials.indices, "ashby": materials.ashby,
    "tension_deformacion": materials.stress_strain,
    "referencia": materials.reference, "elemento": elements.element,
    # La Hoja traduce «10 [bar]» a «unidad(10, 'bar')».
    "unidad": units.with_unit,
    "convert": units.convert, "converttemp": units.converttemp,
}

# Los que saben de columnas; los demás reciben la lista de siempre. Los de ROWS no admiten listas:
# con una columna se calculan en cada fila.
MEASURED = {"unidad", "media", "desviacion", "describir", "plot", "tabla_datos",
            "ajuste_lineal", "ajuste_pol", "ajuste_exp", "ajuste_pot", "ajuste"}
ROWS = {"conj", "re", "im", "agua", "estado", "sat", "gas_ideal", "aire", "altitud"}


# Los que escriben los nombres de sus columnas, como están en la hoja: tabla_datos(V, d.I, V/I).
NAMED = {"plot", "tabla_datos"}
PLAIN_NAME = re.compile(r"[A-Za-z_][\w.]*([-+*/][A-Za-z_][\w.]*)*")

# Resultados de una muestra: si a la columna le faltan datos, dicen cuántas filas quedan fuera.
SAMPLES = ("describe", "interval", "variance_interval", "test", "anova")


def _with_lists(function, convert=as_lists):
    @wraps(function)
    def call(*args, **named):
        result = function(*map(convert, args), **{name: convert(v) for name, v in named.items()})
        if getattr(result, "stat", None) in SAMPLES:
            result.gap_warning = gap_warning([*args, *named.values()])
        return result
    return call


CALLS = {name: by_rows(f, slow=name not in ("conj", "re", "im")) if name in ROWS else _with_lists(f, (lambda v: v) if name in MEASURED else as_lists)
         for name, f in SHORTCUTS.items()}
CALLS["columnas"] = csv_columns.read

# Texto prohibido. "os", "open"... van como palabra entera para no bloquear "cos".
FORBIDDEN = re.compile(r"import|__|\b(open|exec|eval|os)\b")

# Nombres que obligan a usar SymPy.
SYMBOLIC_NAMES = {
    "x", "y", "z", "t", "s",
    "solve", "nsolve", "diff", "integrate", "limit", "series",
    "simplify", "expand", "factor", "Matrix", "symbols", "Eq",
    "Rational", "oo", "I", "N", "transpose", "matrix",
}


# --- Matrices al estilo MATLAB: [2 1 -1; -3 -1 2] → matrix([[2, 1, -1], [-3, -1, 2]]) ---

OPENING, CLOSING = "([{", ")]}"
OPERATORS = set("+-*/%=<>!")
# Un corchete con esto dentro es Python (una lista por comprensión), no una matriz.
PYTHON_LIST = re.compile(r"\b(for|lambda|if)\b")


MATRIX_UNITS = tr("Los elementos de una matriz van sin unidad: la unidad va detrás "
                "y es la misma para todos, [1 2; 3 4] [kN]")


def _split_top(text: str, separator: str) -> list[str]:
    """Parte el texto por `separator` fuera de paréntesis, corchetes y comillas."""
    parts, depth, quote, start = [], 0, None, 0
    for i, char in enumerate(text):
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == separator and depth == 0:
            parts.append(text[start:i])
            start = i + 1
        elif char in OPENING:
            depth += 1
        elif char in CLOSING:
            depth -= 1
    parts.append(text[start:])
    return parts


def _elements(piece: str) -> list[str]:
    """Elementos separados por espacios, como en MATLAB: '1 -2' son dos y '1 - 2' uno."""
    elements, depth, quote, start, i = [], 0, None, 0, 0
    while i < len(piece):
        char = piece[i]
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char in OPENING:
            depth += 1
        elif char in CLOSING:
            depth -= 1
        elif char.isspace() and depth == 0:
            end = i
            while end < len(piece) and piece[end].isspace():
                end += 1
            before = piece[start:i].strip()
            following, after = piece[end:end + 1], piece[end + 1:end + 2]
            # El espacio no separa si está junto a una operación: «1 - 2», «2 *3», «a+ b».
            joined = (before[-1:] in OPERATORS or following in OPERATORS - {"+", "-"}
                      or (following in ("+", "-") and (not after or after.isspace())))
            if before and following and not joined:
                elements.append(before)
                start = end
            i = end
            continue
        i += 1
    last = piece[start:].strip()
    return elements + [last] if last else elements


def _matrix(content: str) -> str | None:
    """El texto de dentro de unos corchetes como matrix(...), o None si es una lista de Python."""
    if PYTHON_LIST.search(content):
        return None
    rows = [[_elements(piece) for piece in _split_top(row, ",")]
            for row in _split_top(content, ";")]
    spaced = any(len(elements) > 1 for row in rows for elements in row)
    if len(rows) == 1 and not spaced:
        return None   # [1, 2] sigue siendo una lista: y0=[1, 0], linear([[2, 1], [1, 3]], ...)

    table = [[e for elements in row for e in elements] for row in rows]
    table = [row for row in table if row]   # un ; al final no añade una fila vacía
    if not table:
        return None
    for n, row in enumerate(table[1:], start=2):
        if len(row) != len(table[0]):
            if len(row) == 1:
                raise ValueError(tr("Fila {}: 1 elemento, se esperaban {}", n, len(table[0])))
            raise ValueError(tr("Fila {}: {} elementos, se esperaban {}",
                                n, len(row), len(table[0])))
    return "matrix([" + ", ".join("[" + ", ".join(row) + "]" for row in table) + "])"


def matrix(rows: list[list]):
    """Matriz de SymPy a partir de sus filas (la que escribe matrices())."""
    import sympy as sp

    if any(is_quantity(v) for row in rows for v in row):
        raise ValueError(MATRIX_UNITS)
    return sp.Matrix(rows)


def raw_strings(text: str) -> str:
    """Lee los textos entre comillas tal cual, sin escapes: file='C:\\Users\\yo\\g.pdf' vale en Windows."""
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(text).readline))
    except (tokenize.TokenError, SyntaxError):
        return text   # comillas sin cerrar: ast.parse dará el error
    starts = [0]
    for line in text.splitlines(keepends=True):
        starts.append(starts[-1] + len(line))
    for token in reversed(tokens):
        if token.type == tokenize.STRING and token.string[0] in "'\"":
            at = starts[token.start[0] - 1] + token.start[1]
            text = text[:at] + "r" + text[at:]
    return text


def matrices(text: str) -> str:
    """Traduce las matrices al estilo MATLAB: '[1 2; 3 4]' → 'matrix([[1, 2], [3, 4]])'.

    `;` separa filas y un espacio o una coma separan elementos. Un corchete solo
    con comas es una lista de Python, y uno pegado a un nombre o a `)` es un
    índice (A[0, 1]).
    """
    out, quote, i = [], None, 0
    while i < len(text):
        char = text[i]
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char == "[":
            end = i + 1 + len(_split_top(text[i + 1:], "]")[0])
            if end >= len(text):
                break   # sin cerrar: que lo diga el analizador de Python
            inner = matrices(text[i + 1:end])
            before = text[:i][-1:]
            index = before.isalnum() or before in ("_", ")", "]")
            out.append(f"[{inner}]" if index else _matrix(inner) or f"[{inner}]")
            i = end + 1
            continue
        out.append(char)
        i += 1
    return "".join(out) + text[i:]


def parse_assignments(texts: list[str]) -> dict[str, str]:
    """["P=10 bar", "T=300C"] → {"P": "10 bar", "T": "300C"} (para Termo y la CLI)."""
    props = {}
    for text in texts:
        name, equals, value = text.partition("=")
        name, value = name.strip(), value.strip()
        name = {"RH": "HR", "altitude": "altitud"}.get(name, name)      # en inglés
        if not equals or not name or not value:
            raise ValueError(tr("Escribe propiedad=valor, por ejemplo P=10 bar (no «{}»)", text))
        if name in props:
            raise ValueError(tr("{} aparece dos veces", name))
        props[name] = value
    return props


# --- Mensajes de error ---

DECIMAL_COMMA = tr("La coma separa datos: los decimales llevan punto (1.5)")
UNITS_DIFFER = tr("Las unidades no cuadran: {} frente a {}")
NO_UNIT = tr("sin unidad")
OFFSET = tr("Con °C o °F esa cuenta es ambigua: pasa antes las temperaturas a kelvin")
DEGREES = tr("Para sumar o restar 5 grados: T + (5 [ΔC])")
COMPARED = tr("No se puede comparar un valor con unidad con otro sin ella")
OUT_OF_DOMAIN = tr("Ese valor está fuera del dominio de la función (por ejemplo, log(0))")
TOO_BIG = tr("El resultado es demasiado grande")
SIZES = tr("Los tamaños de las matrices no casan: {}")
NOT_A_FUNCTION = tr("Falta un operador antes del paréntesis: 3*(4), no 3(4)")
NOT_A_LIST = tr("Ese valor no tiene elementos: los corchetes [0] son para listas y matrices")
NO_ELEMENT = tr("No hay ningún elemento en esa posición (la primera es la 0)")
MISSING = tr("A la función le faltan datos: {}")
TOO_MANY = tr("A la función le sobran datos")
REPEATED = tr("El dato «{}» está dos veces: una por su sitio y otra por su nombre")
UNKNOWN_ARGUMENT = tr("La función no tiene ningún dato llamado «{}»")
WRITTEN = tr("{}. Se escribe así: {}")
# Las funciones con muchos datos enseñan un ejemplo cuando la llamada está mal: nombre en su módulo → ejemplo.
CALL_EXAMPLES = {"three_phase": three_phase.EXAMPLE, "compensate": three_phase.COMPENSATE_EXAMPLE,
                 "rectangle": sections.RECTANGLE_EXAMPLE, "circle": sections.CIRCLE_EXAMPLE, "tube": sections.TUBE_EXAMPLE,
                 "triangle": sections.TRIANGLE_EXAMPLE, "polygon": sections.POLYGON_EXAMPLE, "profile": sections.PROFILE_EXAMPLE,
                 "beam": beams.BEAM_EXAMPLE, "support": beams.SUPPORT_EXAMPLE, "fixed": beams.FIXED_EXAMPLE, "hinge": beams.HINGE_EXAMPLE,
                 "load": beams.LOAD_EXAMPLE, "distributed": beams.DISTRIBUTED_EXAMPLE, "moment": beams.MOMENT_EXAMPLE, "mohr": stresses.MOHR_EXAMPLE, "buckling": buckling.BUCKLING_EXAMPLE,
                 "profile_i": sections.PROFILE_I_EXAMPLE, "profile_u": sections.PROFILE_U_EXAMPLE}
NO_FIELD = tr("Ese resultado no tiene «{}»")
UNKNOWN_NAME = tr("Nombre desconocido: {}")
DID_YOU_MEAN = tr("Nombre desconocido: {} (¿quieres decir {}?)")
SPANISH_FUNCTIONS = {"sen": "sin", "tg": "tan", "raiz": "sqrt", "raíz": "sqrt", "arcsen": "asin",
                     "arccos": "acos", "arctg": "atan", "senh": "sinh", "tgh": "tanh"}


def error_text(error: Exception) -> str:
    """Un error, explicado en español: los de Python, Pint y SymPy llegan en inglés."""
    kind, text = type(error).__name__, str(error)
    if kind == "DimensionalityError":
        sides = [_error_unit(u) for u in (error.units1, error.units2)]
        text = UNITS_DIFFER.format(*sides)
        return f"{text}. {DEGREES}" if NO_UNIT in sides and {"°C", "°F"} & set(sides) else text
    if kind == "OffsetUnitCalculusError":
        return f"{OFFSET}. {DEGREES}"
    if text.startswith("Cannot compare"):
        return COMPARED
    if kind == "ShapeError":
        return SIZES.format(tr(" y ").join(re.findall(r"\(\d+, \d+\)", text)) or text)
    if text == "math domain error":
        return OUT_OF_DOMAIN
    if isinstance(error, OverflowError):
        return TOO_BIG
    if isinstance(error, IndexError) and "out of range" in text:
        return NO_ELEMENT
    if isinstance(error, AttributeError) and error.name:
        return NO_FIELD.format(error.name)
    if isinstance(error, TypeError):
        if "not callable" in text:
            return NOT_A_FUNCTION
        if "not subscriptable" in text:
            return NOT_A_LIST
        if found := _call_error(text):
            example = CALL_EXAMPLES.get(text.split("()")[0])
            return WRITTEN.format(found, example) if example else found
    return text or kind


def _call_error(text: str) -> str | None:
    """Una llamada con datos de más, de menos o que no existen, con sus nombres en la Hoja."""
    names = [shown_name(name) for name in re.findall(r"'(\w+)'", text)]
    if "missing" in text and "argument" in text:
        return MISSING.format(", ".join(names))
    if "unexpected keyword argument" in text:
        return UNKNOWN_ARGUMENT.format(names[0])
    if "multiple values for argument" in text:
        return REPEATED.format(names[0])
    if re.search(r"takes .*positional arguments? but", text):
        return TOO_MANY
    return None


def _error_unit(unit) -> str:
    """Unidad de un DimensionalityError, que a veces llega como texto."""
    if str(unit) in ("dimensionless", ""):
        return NO_UNIT
    return unit if isinstance(unit, str) else unit_label(units.registry().Unit(unit))


def _has_decimal_comma(node: ast.expr, text: str) -> bool:
    """¿Es «1,5» (una tupla sin paréntesis) o «1,5 [bar]»?"""
    if isinstance(node, ast.Tuple):
        return not ast.get_source_segment(text, node).startswith("(")
    return (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "unidad"
            and len(node.args) > 2)


def _sqrt(f):
    """La raíz, también de una magnitud: sqrt(2 [m^2]) → 1.4142 m."""
    return lambda value: value ** 0.5 if is_quantity(value) else f(value)


# Las funciones de un número: con una columna, van fila a fila.
NUMBER_FUNCTIONS = ["sqrt", "exp", "log", "ln", "log10", "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
                    "sinh", "cosh", "tanh", "abs", "round", "degrees", "radians", "phase"]


def _for_columns(namespace: dict) -> dict:
    """Las funciones del evaluador, también para columnas: sin(V) en cada fila; sum(V), con toda la columna."""
    for name in NUMBER_FUNCTIONS:
        namespace[name] = by_rows(namespace[name])
    for name in ("sum", "min", "max"):
        namespace[name] = whole(namespace[name], name)
    return namespace


def _real_if_possible(f):
    """Envuelve una función de cmath para que devuelva float si no hay parte imaginaria."""

    def wrapper(*args):
        result = f(*args)
        if isinstance(result, complex) and result.imag == 0:
            return result.real
        return result

    return wrapper


def _fast_namespace() -> dict:
    """Namespace numérico: complejos con cmath, sin SymPy."""
    namespace = {
        "j": 1j, "pi": math.pi, "e": math.e, "inf": math.inf,
        "abs": abs, "round": round, "min": min, "max": max, "sum": sum,
        "degrees": math.degrees, "radians": math.radians, "atan2": math.atan2,
        "phase": cmath.phase,
    }
    for name in ["sqrt", "exp", "log", "log10", "sin", "cos", "tan",
                 "asin", "acos", "atan", "sinh", "cosh", "tanh"]:
        namespace[name] = _real_if_possible(getattr(cmath, name))
    namespace["ln"] = namespace["log"]
    namespace["sqrt"] = _sqrt(namespace["sqrt"])
    return _for_columns(namespace)


def _symbolic_namespace() -> dict:
    """Namespace simbólico: todo con SymPy, resultados exactos."""
    import sympy as sp

    x, y, z, t, s = sp.symbols("x y z t s")
    namespace = {
        "j": sp.I, "I": sp.I, "pi": sp.pi, "e": sp.E, "oo": sp.oo, "inf": sp.oo,
        "abs": sp.Abs, "ln": sp.log, "phase": sp.arg,
        "x": x, "y": y, "z": z, "t": t, "s": s,
        "min": sp.Min, "max": sp.Max, "round": round, "sum": sum,
    }
    for name in ["sqrt", "exp", "log", "sin", "cos", "tan", "asin", "acos",
                 "atan", "atan2", "sinh", "cosh", "tanh",
                 "solve", "nsolve", "diff", "integrate", "limit", "series",
                 "simplify", "expand", "factor", "Matrix", "symbols", "Eq",
                 "Rational", "N"]:
        namespace[name] = getattr(sp, name)
    namespace["sqrt"] = _sqrt(sp.sqrt)
    namespace["matrix"] = matrix
    namespace["transpose"] = lambda A: A.T   # la de SymPy no admite matrices con unidad
    namespace["degrees"] = lambda a: a * 180 / sp.pi
    namespace["radians"] = lambda a: a * sp.pi / 180
    namespace["log10"] = lambda a: sp.log(a, 10)
    return _for_columns(namespace)


def reserved_names() -> set[str]:
    """Nombres que ya tienen significado: funciones, constantes, atajos y símbolos."""
    return (set(_fast_namespace()) | set(SHORTCUTS) | SYMBOLIC_NAMES | {"ans"}) - FREE_NAMES


def _check(tree: ast.Module) -> tuple[str | None, ast.expr]:
    """Comprueba el árbol y devuelve (variable a asignar o None, expresión)."""
    if len(tree.body) != 1:
        raise ValueError(tr("Escribe una sola expresión"))
    node = tree.body[0]
    target = None
    if isinstance(node, ast.Assign):
        if len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
            raise ValueError(tr("Solo se admite asignar a un nombre: a = ..."))
        target = node.targets[0].id
    elif not isinstance(node, ast.Expr):
        raise ValueError(tr("Solo se admiten expresiones y asignaciones"))

    for child in ast.walk(node):
        if isinstance(child, ast.Attribute) and child.attr.startswith("_"):
            raise ValueError(tr("Atributo no permitido: {}", child.attr))
        if isinstance(child, ast.Name) and child.id.startswith("_"):
            raise ValueError(tr("Nombre no permitido: {}", child.id))
    return target, node.value


class _Operations(ast.NodeTransformer):
    """Cambia a + b por _operate(_Add, a, b), y e.h por _field(e, 'h'): así valen también para columnas."""

    FUNCTIONS = {"Add": operator.add, "Sub": operator.sub, "Mult": operator.mul, "Div": operator.truediv,
                 "Pow": operator.pow, "Mod": operator.mod, "FloorDiv": operator.floordiv,
                 "USub": operator.neg, "UAdd": operator.pos}
    NAMESPACE = {"_operate": operate, "_field": field, "_item": item, **{f"_{name}": f for name, f in FUNCTIONS.items()},
                 **{f"_{name}": CALLS[name] for name in FREE_NAMES}}

    def _call(self, node, function: str, *args):
        name = lambda text: ast.Name(text, ast.Load())
        call = ast.Call(name(function), [name(a) if isinstance(a, str) else a for a in args], [])
        return ast.fix_missing_locations(ast.copy_location(call, node))

    def visit_BinOp(self, node):
        self.generic_visit(node)
        kind = type(node.op).__name__
        return self._call(node, "_operate", f"_{kind}", node.left, node.right) if kind in self.FUNCTIONS else node

    def visit_UnaryOp(self, node):
        self.generic_visit(node)
        kind = type(node.op).__name__
        if kind not in self.FUNCTIONS or isinstance(node.operand, ast.Constant):
            return node
        return self._call(node, "_operate", f"_{kind}", node.operand)

    def visit_Call(self, node):
        if getattr(node.func, "id", "") in NAMED and "names" not in [k.arg for k in node.keywords]:
            texts = [ast.unparse(a).replace(" ", "") for a in node.args]
            names = [text if PLAIN_NAME.fullmatch(text) else "" for text in texts]
            node.keywords.append(ast.keyword("names", ast.Constant(tuple(names))))
            ast.fix_missing_locations(node)
        self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id in FREE_NAMES:
            node.func.id = f"_{node.func.id}"       # aunque haya una variable con ese nombre
        return node

    def visit_Subscript(self, node):
        self.generic_visit(node)
        if any(isinstance(n, ast.Slice) for n in ast.walk(node.slice)):       # A[0:2]
            return node
        return self._call(node, "_item", node.value, node.slice)

    def visit_Attribute(self, node):
        self.generic_visit(node)
        return self._call(node, "_field", node.value, ast.Constant(node.attr))


@lru_cache(maxsize=2000)
def _prepare(expr: str) -> tuple:
    """(variable a asignar o None, código compilado, nombres que usa). Con ±, cada línea se evalúa muchas veces."""
    text = expr.strip().replace("^", "**")
    if not text:
        raise ValueError(tr("Expresión vacía"))
    if FORBIDDEN.search(text):
        raise ValueError(tr("Expresión no permitida"))
    text = raw_strings(matrices(text))

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)      # los de Python, en inglés
        try:
            tree = ast.parse(text, mode="exec")
        except SyntaxError:
            if has_plus_minus(text):
                raise ValueError(PLUS_MINUS_USAGE) from None
            raise ValueError(tr("Sintaxis no válida")) from None
        to_spanish(tree)
        target, value_node = _check(tree)
        if _has_decimal_comma(value_node, text):
            raise ValueError(DECIMAL_COMMA)
        names = frozenset(n.id for n in ast.walk(value_node) if isinstance(n, ast.Name))
        code = compile(ast.Expression(body=_Operations().visit(value_node)), "<calc>", "eval")
    return target, code, names


def evaluate(expr: str, session: dict) -> object:
    """Evalúa una expresión de la Hoja y guarda el resultado en session["ans"]."""
    target, code, names = _prepare(expr)
    # Elegir camino: simbólico si aparece un nombre simbólico o una variable de SymPy.
    # Un nombre guardado en la sesión (z = 3+4j) ya no cuenta como símbolo.
    symbolic = bool((names - session.keys()) & SYMBOLIC_NAMES) or any(
        is_sympy(session[n]) for n in names if n in session
    )
    namespace = _symbolic_namespace() if symbolic else _fast_namespace()
    namespace.update(CALLS)
    namespace.update(session)
    namespace.update(_Operations.NAMESPACE)
    namespace["__builtins__"] = {}

    try:
        result = eval(code, namespace)
    except NameError as error:
        meant = SPANISH_FUNCTIONS.get(error.name)
        raise ValueError(DID_YOU_MEAN.format(error.name, meant) if meant
                         else UNKNOWN_NAME.format(error.name)) from None
    except ZeroDivisionError:
        raise ValueError(tr("División por cero")) from None

    if target:
        session[target] = result
    session["ans"] = result
    return result


# Funciones que avisan de algo que ya no se ve si de su resultado solo se usa un número.
WITH_WARNING = ("gas_ideal", "ideal_gas", "perfil", "profile", "perfil_I", "profile_I", "perfil_U", "profile_U")


def result_warning(expr: str, value, session: dict) -> str | None:
    """El aviso del valor (gas ideal, huecos, condensadores, alas inclinadas) o el de lo que haya en la expresión, o None.

    De gas_ideal(...).h o de seccion(perfil('UPN 180')).Iy solo queda un número, sin su aviso: por eso
    se vuelven a calcular los estados y los perfiles que haya escritos en la expresión.
    """
    if isinstance(value, list):     # una columna de estados
        value = next((v for v in value if getattr(v, "ideal_warning", None)), value)
    warning = getattr(value, "ideal_warning", None) or getattr(value, "gap_warning", None) or getattr(value, "notice", None)
    if warning or not any(name in expr for name in WITH_WARNING):
        return warning
    tree = ast.parse(raw_strings(matrices(expr.strip().replace("^", "**"))))
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") in WITH_WARNING:
            found = evaluate(ast.unparse(node), dict(session))
            warning = getattr(found, "ideal_warning", None) or getattr(found, "notice", None)
            if warning:
                return warning
    return None
