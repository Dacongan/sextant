"""Hoja: varias líneas que se evalúan de arriba abajo, como en EES.

Funciones puras: separar comentarios, traducir las unidades entre corchetes,
ver de qué variables depende cada línea, evaluar la hoja entera y leer o
escribir archivos .sx. La Hoja de la TUI solo edita y muestra.

Sintaxis de una línea:
- `P1 = 10 [bar]` asigna; `P1 [kPa]` muestra P1 pasado a kPa.
- Comentarios entre comillas dobles ("...") o tras //.
- El texto de los argumentos va entre comillas simples: sat('R134a', T=-10).
- Matrices al estilo MATLAB: `A = [2 1 -1; -3 -1 2]` (ver evaluator.matrices).
  Con unidad, una sola para toda la matriz: `F = [10; 20] [kN]`.
- Una ecuación con una sola incógnita se despeja: `P_1 * V_1 [m^3] = W_12`
  (el corchete pegado a la incógnita es su unidad de salida). Ver solver.py.
- Sistemas (Ctrl+R, solve_sheet): todas las líneas con «=» son ecuaciones, en
  cualquier orden. `T2 ~ 300 [C]` da el valor inicial de T2 y `0 <= x2 <= 1`
  sus límites (también de un solo lado: `x2 >= 0`).
- Incertidumbres: `V = 230 ± 2 [V]` (o `+/-`) en un dato; se propagan a lo que dependa
  de él, al escribir y con Ctrl+R. Ver uncertainty.py.
- Tablas paramétricas (con Ctrl+R): `barrido(P1, 1 [bar], 9 [bar], eta)`. Ver sweep.py.
"""

import ast
import math
import re
from functools import lru_cache, partial
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

from sextant import __version__
from sextant.evaluator import (
    error_text, evaluate, matrices, raw_strings, reserved_names, result_warning,
)
from sextant.columns import is_column, with_u
from sextant.format import is_plot, is_sweep_table, pretty_name, short_result, unit_label
from sextant.i18n import tr
from sextant.names import used_names
from sextant.modules.plot import update_legend
from sextant.modules.stats import moved_fit
from sextant.modules.units import GAUGE_UNITS, is_angle, is_fraction, parse_unit
from sextant.solver import (
    SYMBOLS, TOLERANCE, line_error, names_in, si_value, solve_equation, solve_system,
    split_equation, system_unknowns, unknowns,
)
from sextant.sweep import is_sweep, parse_sweep, run_sweep
from sextant.uncertainty import (
    FROM_DEVICE, changes, combine, datum_line, half, has_plus_minus, is_column_datum, move, parse_datum,
    rounded_alone, row_u, uncertain_text, with_scatter,
)

# «nombre =» al principio de la línea (y no «==»).
ASSIGNMENT = re.compile(r"^\s*[A-Za-z_]\w*\s*=(?!=)")

# «phi [deg]»: un nombre con su unidad y nada más.
NAME_WITH_UNIT = re.compile(r"^\s*([A-Za-z_]\w*)\s*\[([^\[\]]+)\]\s*$")

# Funciones que devuelven un ángulo en radianes.
ARC_FUNCTIONS = {"asin", "acos", "atan", "atan2"}

# Una matriz o una lista con solo números escritos: [20 30; 40 50].
NUMBERS = re.compile(r"\[[-+\d.eE\s,;]+\]")

# Número con exponente a la izquierda del signo: el «1e» de «1e-3».
EXPONENT = re.compile(r"\d[eE]$")


WHOLE_LINE_UNIT = tr(". El [{}] del final es la unidad de toda la línea; para ponerla solo al número: {}")


class LineResult(NamedTuple):
    """Resultado de una línea de la hoja."""
    code: str              # la línea sin comentarios, tal como la escribió el usuario
    comment: str           # texto de los comentarios
    target: str | None     # variable que asigna (o la del valor inicial o los límites)
    value: object = None   # resultado (None si la línea está vacía o da error)
    error: str | None = None
    note: str | None = None   # aviso: «despejada V₁ · 2 soluciones...»
    # None (línea normal), "guess" (T2 ~ 300 [C]), "limits" (0 <= x2 <= 1),
    # "system" (espera a Ctrl+R) o "solved" (ecuación resuelta con Ctrl+R).
    kind: str | None = None
    warning: str | None = None   # el resultado no es de fiar: «el fluido real es líquido...»
    # Si depende de un dato con ±: lo que da uncertainty.combine (u, parts, note...).
    uncertainty: SimpleNamespace | None = None


def result_text(result: LineResult) -> str:
    """El resultado en una línea, con su incertidumbre si la tiene: '1058 ± 28 W'."""
    found = result.uncertainty
    if found is None or found.u is None:
        return short_result(result.value)
    return uncertain_text(found, written=found.written)


# --- Comentarios ---

@lru_cache(maxsize=2000)
def split_comment(line: str) -> tuple[str, str]:
    """'P = 10 [bar] "presión"' → ('P = 10 [bar]', 'presión')

    Fuera de paréntesis y corchetes, lo que va entre comillas dobles es un
    comentario; dentro, es texto: edo("y'' + 4*y = 0", "y(0)=1, y'(0)=0").
    """
    code, comments = [], []
    i, depth, quote = 0, 0, None   # quote: la comilla que abrió el texto
    while i < len(line):
        char = line[i]
        if quote:
            quote = None if char == quote else quote
        elif char == "'" or (char == '"' and depth > 0):
            quote = char
        elif char == '"':
            end = line.find('"', i + 1)
            end = len(line) if end == -1 else end
            comments.append(line[i + 1:end].strip())
            i = end + 1
            continue
        elif line.startswith("//", i):
            comments.append(line[i + 2:].strip())
            break
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        code.append(char)
        i += 1
    return "".join(code).strip(), " ".join(c for c in comments if c)


# --- Unidades entre corchetes ---

def is_unit(text: str) -> bool:
    """True si el texto de dentro de unos corchetes es una unidad (bar, kJ/kg·K...)."""
    if not text.strip() or re.search(r"[,;'\"]", text) or re.match(r"\s*[-+\d.]", text):
        return False
    if text.strip() in GAUGE_UNITS:
        return True   # al evaluar, parse_unit explica que hace falta la presión absoluta
    try:
        parse_unit(text)
    except ValueError:
        return False
    return True


def _unit_bracket(code: str) -> tuple[int, int, str] | None:
    """Primer corchete con una unidad detrás de un valor: (inicio, fin, unidad)."""
    quote = None   # la comilla que abrió el texto
    for i, char in enumerate(code):
        if quote:
            quote = None if char == quote else quote
            continue
        if char in "'\"":
            quote = char
            continue
        if char != "[":
            continue
        end = code.find("]", i)
        if end == -1 or "[" in code[i + 1:end]:
            continue
        before = code[:i].rstrip()
        if before and (before[-1].isalnum() or before[-1] in "_.)]") \
                and is_unit(code[i + 1:end]):
            return i, end + 1, code[i + 1:end].strip()
    return None


# Un complejo escrito, que es un solo valor aunque lleve un signo en medio: f(3 + 4j [ohm]).
COMPLEX = re.compile(r"(?:^|[(\[,;=])\s*([-+]?[\d.]+(?:[eE][-+]?\d+)?\s*[-+]\s*[\d.]+(?:[eE][-+]?\d+)?j)\s*$")


def _operand_start(code: str, end: int) -> int:
    """Dónde empieza el valor que acaba en `end`: 10, P1, (a+b), agua(P=10).h, [1; 2]..."""
    i = len(code[:end].rstrip())
    while i > 0:
        char = code[i - 1]
        if char in ")]":
            depth = 0
            while i > 0:
                i -= 1
                depth += {")": 1, "]": 1, "(": -1, "[": -1}.get(code[i], 0)
                if depth == 0:
                    break
        elif char.isalnum() or char in "_.":
            i -= 1
        elif char in "+-" and EXPONENT.search(code[:i - 1]):
            i -= 1   # el signo de 1e-3: el número sigue a la izquierda
        else:
            break
    return i


def _gives_radians(expr: str) -> bool:
    """True si la cuenta es solo un arco (atan(1), -acos(0.8)...), que sale en radianes."""
    try:
        node = ast.parse(expr.strip(), mode="eval").body
    except SyntaxError:
        return False
    if isinstance(node, ast.UnaryOp):   # -atan(1)
        node = node.operand
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
        and node.func.id in ARC_FUNCTIONS


def _unit_call(expr: str, unit: str) -> str:
    """"unidad(10, 'bar')". Con %, ppm…, un número escrito va como texto: ya está en esa unidad.

    Un arco se pasa de radianes a la unidad pedida: atan(1) [deg] es 45°.
    """
    if is_angle(unit) and _gives_radians(expr):
        expr = f"unidad({expr}, 'rad')"
    if is_fraction(unit):
        if NUMBERS.fullmatch(expr):
            return f"unidad({expr}, {unit!r}, written=True)"
        try:
            float(expr.strip("() "))
            expr = repr(expr.strip("() "))
        except ValueError:
            if expr.endswith((".HR", ".RH")):   # la humedad relativa de aire(...) ya va de 0 a 100
                expr += "/100"
    return f"unidad({expr}, {unit!r})"


@lru_cache(maxsize=2000)
def replace_units(code: str, whole: bool = True) -> str:
    """'P = 10 [bar]' → "P = unidad(10, 'bar')"

    Si la línea acaba en una unidad y no tiene otra, la unidad es de todo el
    resultado: 'W = m*(h1 - h2) [kJ]'. Si no (o con whole=False, en cada lado
    de una ecuación), cada unidad es del valor que tiene justo delante:
    '10 [kN] * 2 [m]'. Con [%], '50 [%]' es 50 % y 'W/Q [%]' pasa la cuenta a %.
    Con [deg], 'atan(1) [deg]' pasa el arco de radianes a grados.
    """
    code = code.strip()
    first = _unit_bracket(code)
    if first is None:
        return code

    start, end, unit = first
    if whole and end == len(code) and _unit_bracket(code[:start]) is None:
        match = ASSIGNMENT.match(code)
        head = match.group(0) + " " if match else ""
        expr = code[len(head.rstrip()) if match else 0:start].strip()
        return f"{head}{_unit_call(expr, unit)}".strip()

    while (bracket := _unit_bracket(code)) is not None:
        start, end, unit = bracket
        begin = _operand_start(code, start)
        # Con % o grados, 1 + 2j [%] ya valía 1 + 0.02j; con otra unidad era un error.
        if (z := COMPLEX.search(code[:start])) and not is_fraction(unit) and not is_angle(unit):
            begin = z.start(1)
        code = f"{code[:begin]}{_unit_call(code[begin:start].strip(), unit)}{code[end:]}"
    return code


def _unit_hint(code: str, error: Exception) -> str:
    """Si falla «P + 3 [bar]»: el corchete del final es de toda la línea, no solo del 3."""
    match = re.search(r"[+-]\s*([\d.]+)\s*\[([^\[\]]+)\]$", code.strip())
    if type(error).__name__ != "DimensionalityError" or not match or code.count("[") > 1:
        return ""
    if match[2].strip("ºo°") in ("C", "F"):     # sumar grados Celsius tampoco valdría así
        return ""
    return WHOLE_LINE_UNIT.format(match[2], f"({match[1]} [{match[2]}])")


def unit_to_right(code: str, session: dict) -> str:
    """'phi [deg] = 30' → 'phi = 30 [deg]': la unidad del nombre es la del valor.

    La línea queda igual si a la derecha hay incógnitas (W [kJ] = P*V sin P):
    entonces es una ecuación y hay que despejar.
    """
    sides = split_equation(code)
    match = NAME_WITH_UNIT.match(sides[0]) if sides else None
    if match is None or not is_unit(match[2]):
        return code
    right = sides[1].strip()
    try:
        if unknowns(matrices(replace_units(right, whole=False)), session):
            return code
    except ValueError:
        pass   # error de sintaxis: lo dirá el evaluador
    if "[" in right and _operand_start(right, len(right)) > 0:
        right = f"({right})"   # P [bar] = 200 [kPa] → P = (200 [kPa]) [bar]
    return f"{match[1]} = {right} [{match[2]}]"


# --- Dependencias ---

def line_names(code: str) -> tuple[str | None, set[str]]:
    """'W = m*(h1 - h2)' → ('W', {'m', 'h1', 'h2'}). Sin asignación, target es None."""
    try:
        tree = ast.parse(raw_strings(matrices(code.replace("^", "**"))))
    except (SyntaxError, ValueError):
        return None, set()
    target = None
    node = tree.body[0] if len(tree.body) == 1 else None
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        target = node.targets[0].id
        node = node.value
    return target, set(used_names(node or tree))


# --- Ecuaciones ---

def equation_sides(code: str, session: dict) -> tuple[str, str] | None:
    """Los dos lados (con las unidades traducidas) si la línea es una ecuación; si no, None.

    `expr = expr` es una ecuación. `nombre = expr` es una asignación, salvo que
    el nombre ya tenga valor y a la derecha haya una incógnita: W = P*V con W conocida.
    """
    sides = split_equation(code)
    if sides is None:
        return None
    left, right = (replace_units(side, whole=False) for side in sides)
    if ASSIGNMENT.match(code):
        try:
            if sides[0] not in session or not unknowns(right, session):
                return None
        except ValueError:
            return None   # error de sintaxis: lo dirá el evaluador
    return left, right


# --- Valores iniciales y límites (para resolver sistemas) ---

# «T2 ~ 300 [C]»: valor inicial de T2.
GUESS = re.compile(r"^([A-Za-z_]\w*)\s*~\s*(.+)$")


def _variable(name: str) -> bool:
    """True si el nombre es de la hoja y no del evaluador (x y z t s cuentan como de la hoja)."""
    return name not in reserved_names() - SYMBOLS


def guess_or_limits(code: str) -> tuple[str, str, object] | None:
    """'T2 ~ 300 [C]' → ('guess', 'T2', 300 °C); '0 <= x2 <= 1' → ('limits', 'x2', (0, 1)).

    Un límite puede tener un solo lado: 'x2 >= 0' → ('limits', 'x2', (0, None)).
    Los valores son constantes, con unidad o sin ella. None si la línea no es ni
    un valor inicial ni unos límites: 'a < b' compara dos variables.
    """
    match = GUESS.match(code)
    if match:
        name, expr = match.groups()
        if not _variable(name):
            raise ValueError(tr("{} es un nombre del evaluador, no una variable de la hoja", name))
        return "guess", name, evaluate(replace_units(expr), {})
    if "<" not in code and ">" not in code:
        return None

    python = replace_units(code, whole=False).replace("^", "**")
    try:
        node = ast.parse(python, mode="eval").body
    except SyntaxError:
        return None
    if not isinstance(node, ast.Compare) or len(node.ops) > 2:
        return None
    operands = [node.left, *node.comparators]
    if all(isinstance(op, (ast.Gt, ast.GtE)) for op in node.ops):
        operands.reverse()   # 'x2 >= 0' es lo mismo que '0 <= x2'
    elif not all(isinstance(op, (ast.Lt, ast.LtE)) for op in node.ops):
        return None
    found = [i for i, operand in enumerate(operands)
             if isinstance(operand, ast.Name) and _variable(operand.id)]
    if len(found) != 1 or (len(operands) == 3 and found != [1]):
        return None
    i = found[0]
    texts = [ast.get_source_segment(python, operand) for operand in operands]
    if any(_variable(name) for j, text in enumerate(texts) if j != i for name in names_in(text)):
        return None   # a los lados hay otra variable: es una comparación normal
    low = evaluate(texts[i - 1], {}) if i > 0 else None
    high = evaluate(texts[i + 1], {}) if i + 1 < len(operands) else None
    return "limits", operands[i].id, (low, high)


def limits_text(name: str, limits: tuple) -> str:
    """('x_2', (0, 1)) → '0 ≤ x₂ ≤ 1'; ('x2', (0, None)) → 'x2 ≥ 0'."""
    low, high = limits
    name = pretty_name(name)
    if low is None:
        return f"{name} ≤ {short_result(high)}"
    if high is None:
        return f"{name} ≥ {short_result(low)}"
    return f"{short_result(low)} ≤ {name} ≤ {short_result(high)}"


def check_limits(name: str, limits: tuple, session: dict) -> str | None:
    """'✓ dentro' o '✗ x2 = 1.2: fuera' si la variable ya tiene valor; si no, None."""
    if name not in session:
        return None
    value = session[name]
    low, high = limits
    try:
        inside = ((low is None or si_value(value) >= si_value(low))
                  and (high is None or si_value(value) <= si_value(high)))
    except Exception:
        return None   # un complejo, una matriz o unidades que no cuadran: no se comprueba
    return tr("✓ dentro") if inside else tr("✗ {} = {}: fuera",
                                        pretty_name(name), short_result(value))


def _bounds(lines: list[str]) -> tuple[list, dict, dict]:
    """Lo que da guess_or_limits en cada línea (o su error), los valores iniciales y los límites."""
    found_lines, guesses, limits = [], {}, {}
    for line in lines:
        code, _ = split_comment(line)
        try:
            found = guess_or_limits(code) if code else None
        except Exception as error:
            found = error
        found_lines.append(found)
        if isinstance(found, tuple) and found[0] == "guess":
            guesses[found[1]] = found[2]
        elif isinstance(found, tuple):   # 'x >= 0' y 'x <= 1' en dos líneas se juntan
            old_low, old_high = limits.get(found[1], (None, None))
            low, high = found[2]
            limits[found[1]] = (old_low if low is None else low,
                                old_high if high is None else high)
    return found_lines, guesses, limits


def _mentions(lines: list[str], bounds: list) -> dict[str, int]:
    """En cuántas líneas (sin contar valores iniciales ni límites) aparece cada nombre."""
    count: dict[str, int] = {}
    for line, found in zip(lines, bounds):
        code, _ = split_comment(line)
        if not code or found is not None or is_sweep(code):
            continue
        sides = split_equation(code)
        try:
            if sides is not None:
                names = {n for side in sides
                         for n in names_in(matrices(replace_units(side, whole=False)))}
            else:
                target, names = line_names(replace_units(code))
                names = names | {target} - {None}
        except Exception:
            continue
        for name in names:
            count[name] = count.get(name, 0) + 1
    return count


# --- Evaluar la hoja ---

MISSING = object()   # marca de «esta variable aún no existía»


def evaluate_sheet(text: str, cache: dict | None = None) -> tuple[list[LineResult], dict]:
    """Evalúa todas las líneas en orden. Devuelve un resultado por línea y la sesión.

    `cache` guarda los resultados de la vez anterior. Con datos ± se evalúa la hoja y,
    después, dos veces más por cada dato (ver uncertainty.py); la caché tiene una parte
    para cada una de esas pasadas.
    """
    cache = {} if cache is None else cache
    lines = text.splitlines()
    plain, data, errors = _plain_lines(lines)
    results, session, nominal, uses = _evaluate_lines(plain, [cache.get("nominal", {})])
    data |= _csv_data(results, uses, data)
    passes = {"nominal": nominal, "moved": {}}
    shifted = {}
    for datum, sign, moved, fixed in _shifted_lines(plain, data, results, cache.get("moved", {}), passes["moved"]):
        key = (datum.name, datum.row, sign)
        # Lo que no depende del dato se toma de la pasada normal, sin repetirlo.
        found, _, passes[key], _ = _evaluate_lines(moved, [nominal, cache.get(key, {})], fixed)
        shifted[datum, sign] = found

    def fit_pass(key, moved, fixed):
        found, _, passes[key], _ = _evaluate_lines(moved, [nominal, cache.get(key, {})], fixed)
        return found

    raw = results
    passes["fits"] = {}
    fits = _fit_sources(plain, raw, shifted, partial(_dependent_lines, raw, uses), fit_pass,
                        cache.get("fits", {}), passes["fits"])
    results = _add_uncertainty(raw, uses, lines, data, errors, shifted, fits, partial(_dependent_lines, raw, uses))
    few = any(result.error is not None and FIT_CALL.search(result.code) for result in raw)
    if (data or fits) and (few or any(map(NEEDS_U.search, plain))):      # otra pasada, y las columnas ya saben su ±
        passes["columns"] = columns = _column_u(raw, data, shifted, fits, cache.get("columns", {}))
        again, session, passes["again"], used = _evaluate_lines(
            plain, [nominal, cache.get("again", {})], {row: column for row, (*_, column) in columns.items()})
        again = [raw[i] if i in columns else result for i, result in enumerate(again)]
        uses = [uses[i] if i in columns else names for i, names in enumerate(used)]
        depends = partial(_dependent_lines, again, uses)
        if any(getattr(result.value, "stat", None) == "fit" and raw[i].error is not None for i, result in enumerate(again)):
            # Un ajuste que necesita el ±: hasta ahora no se sabía qué depende de él.
            shifted = {(datum, sign): _evaluate_lines(moved, [], fixed)[0]
                       for datum, sign, moved, fixed in _moved_with_u(plain, data, again, shifted, columns)}
            fits = _fit_sources(plain, again, shifted, depends,
                                lambda key, moved, fixed: _evaluate_lines(moved, [passes["again"]], fixed)[0],
                                {}, {}, columns, fits)
        results = _add_uncertainty(again, uses, lines, data, errors, shifted, fits, depends)
    cache.clear()
    cache.update(passes)
    return results, session


def _evaluate_lines(lines: list[str], caches: list[dict], fixed: dict | None = None) -> tuple[
        list[LineResult], dict, dict, list[set]]:
    """Una pasada: resultados, sesión, caché nueva y los nombres que usa cada línea.

    Una línea solo se vuelve a calcular si cambia su texto o alguna de las variables que
    usa, así que un rk4 o un agua(...) que no han cambiado no se repiten al escribir otra
    línea. Se busca en las cachés por orden; no se modifican.
    `fixed` {fila: valor}: líneas que no se calculan, porque ya se sabe lo que valen.

    Una línea que falla porque le falta una variable que sale en otra línea
    (definida más abajo, o incógnita de varias ecuaciones) se marca como
    "system": la resuelve Ctrl+R (solve_sheet).
    """
    cache_now = {}
    session: dict = {}
    results = []
    uses = [set() for _ in lines]
    bounds, guesses, limits = _bounds(lines)
    mentions = None   # se cuentan solo si alguna línea falla
    failed = set()    # variables cuyas líneas han dado un error de verdad

    for i, (line, found) in enumerate(zip(lines, bounds)):
        code, comment = split_comment(line)
        if not code:
            results.append(LineResult(code, comment, None))
            continue
        if isinstance(found, Exception):
            results.append(LineResult(code, comment, None, error=error_text(found)))
            continue
        if fixed and i in fixed:
            target = line_names(replace_units(unit_to_right(code, session)))[0]
            session[target] = session["ans"] = fixed[i]
            results.append(LineResult(code, comment, target, fixed[i]))
            continue
        if found is not None:
            kind, name, value = found
            results.append(LineResult(code, comment, name, value, kind=kind))
            continue
        if is_sweep(code):
            try:
                parse_sweep(replace_units(code))
                error, kind = tr("es una tabla paramétrica: Ctrl+R la calcula"), "system"
            except Exception as exc:
                error, kind = error_text(exc), None
            results.append(LineResult(code, comment, None, error=error, kind=kind))
            continue

        line_code = unit_to_right(code, session)
        sides = equation_sides(line_code, session)
        if sides is None:
            python = replace_units(line_code)
            target, used = line_names(python)
        else:
            python = " = ".join(sides)
            used = line_names(sides[0])[1] | line_names(sides[1])[1]
        uses[i] = used
        # Si cambia el valor inicial o los límites de una incógnita, se vuelve a despejar.
        extra = [(n, guesses.get(n), limits.get(n)) for n in sorted(used)
                 if n in guesses or n in limits]
        key = python + (repr(extra) if extra else "")
        inputs = {name: session.get(name, MISSING) for name in used}
        old = next((entry for entry in (cache.get(key) for cache in caches)
                    if entry is not None and entry[0].keys() == inputs.keys()
                    and all(entry[0][name] is inputs[name] for name in inputs)), None)
        if old is not None:
            target, value, error, note, warning = old[1:]
        else:
            value, error, note, warning = None, None, None, None
            try:
                if sides is None:
                    value = evaluate(python, dict(session))
                    warning = result_warning(python, value, session)
                else:
                    found_names = set(unknowns(sides[0], session) + unknowns(sides[1], session))
                    name = found_names.pop() if len(found_names) == 1 else None
                    target, value, note = solve_equation(*sides, session, guesses.get(name),
                                                         limits.get(name))
                    warning = result_warning(f"({sides[0]}, {sides[1]})", value,
                                             session | {target: value})
            except Exception as exc:
                error = error_text(exc) + _unit_hint(line_code, exc)
                if sides is not None:
                    target = None
        cache_now[key] = (inputs, target, value, error, note, warning)

        kind = None
        if error is not None:
            missing = sorted(n for n in used if n not in session and _variable(n) and n != target)
            if missing and not failed & set(missing):
                if mentions is None:
                    mentions = _mentions(lines, bounds)
                if all(mentions.get(n, 0) >= 2 for n in missing):
                    kind = "system"
                    error = tr("forma parte de un sistema (sin valor: {}); Ctrl+R resuelve la "
                             "hoja entera", ', '.join(missing))
            if kind is None and target:
                failed.add(target)
        else:
            if target:
                session[target] = value
            session["ans"] = value
        results.append(LineResult(code, comment, target, value, error, note, kind, warning))

    # Los límites se comprueban con el valor final de su variable, si lo tiene.
    for i, result in enumerate(results):
        if result.kind == "limits":
            results[i] = result._replace(note=check_limits(result.target, result.value, session))

    return results, session, cache_now, uses


# --- Datos con incertidumbre: V = 230 ± 2 [V] (ver uncertainty.py) ---

def _plain_lines(lines: list[str]) -> tuple[list[str], dict, dict]:
    """La hoja sin los ±, los datos {fila: dato} y los ± mal escritos {fila: error}.

    'V = 230 ± 2 [V]' queda en 'V = 230 [V]', y una línea con un error, vacía.
    """
    plain, data, errors = [], {}, {}
    for i, line in enumerate(lines):
        code, _ = split_comment(line)
        if has_plus_minus(code):
            try:
                data[i] = parse_datum(code)
                line = datum_line(data[i])
            except Exception as error:
                errors[i], line = error_text(error), ""
        plain.append(line)
    return plain, data, errors


# Lo que usa el ± de las columnas para calcular o dibujar, y no solo lo propaga.
NEEDS_U = re.compile(r"\b(plot|grafica_ajuste|fit_plot|tabla_datos|data_table|ponderado|weighted)\b")
FIT_CALL = re.compile(r"\b(ajuste|fit)\w*\s*\(")
# De dónde sale el ± de f.m: lo mayor, o el error típico o lo de propagar las barras.
BARS_NOTE = tr("este ± sale de propagar las barras de error; el error típico de la dispersión es {} ({})")
SCATTER_NOTE = tr("este ± es el error típico de la dispersión; el que sale de propagar las barras de error es {}")
ONLY_SCATTER = tr("este ± es el error típico de la dispersión: los datos no llevan ±")
ONLY_BARS = tr("este ± sale de propagar las barras de error: con tantos puntos como parámetros no hay error típico")
NO_FIT_NAME = tr("este ± sale solo de propagar las barras de error: para contar también la dispersión, dale antes un "
                 "nombre al ajuste, como f = ajuste_lineal(I, V), y usa f.m")
NO_NAME = tr("Sin el ± de {}: dale antes un nombre, como R = V/I")
AFTER_UNKNOWN = tr("Sin el ± de {}: depende de una incógnita, y las barras se calculan antes de resolver el sistema")
AFTER_FIT = tr("Sin el ± de {}: depende de un ajuste que ya usa las barras, y se calculan antes que él")


def _put_u(value, u, own):
    """La columna con sus incertidumbres. De un CSV, u y own son {nombre de la columna: las suyas}."""
    if not isinstance(own, dict):
        return with_u(value, u, own)
    copies = {id(getattr(value, name)): with_u(getattr(value, name), u[name], own[name]) for name in own}
    return SimpleNamespace(**{key: copies.get(id(v), v) for key, v in vars(value).items()})


def _column_u(raw: list[LineResult], data: dict, shifted: dict, fits: list, old: dict) -> dict:
    """{fila: (valor, u, u de cada lectura, el valor con ellas)} de las columnas con ± y de los CSV.

    `old`: lo de la vez anterior. Si no cambia, se devuelve lo mismo, y lo ya calculado con ello vale.
    """
    found = {}
    for row, value in ((i, r.value) for i, r in enumerate(raw) if r.error is None):
        if hasattr(data.get(row), "fields"):
            own, common = data[row].u, data[row].common
            u = {name: [math.hypot(a, b) for a, b in zip(us, common.get(name) or [0.0] * len(us))]
                 for name, us in own.items()}
        elif is_column(value) and len(value):
            moves = _row_moves(row, value, shifted, fits)
            u = row_u(value, [(up, down) for _, up, down in moves])
            read = [datum.row is not None for datum, sign in shifted if sign == 1]        # lo que es de cada lectura
            own = row_u(value, [(up, down) for (_, up, down), yes in zip(moves, read) if yes])
            if not u or not own or not any(u):
                continue
        else:
            continue
        before = old.get(row)
        same = before is not None and before[0] is value and before[1:3] == (u, own)
        found[row] = before if same else (value, u, own, _put_u(value, u, own))
    return found


def _moved_with_u(plain: list[str], data: dict, results: list[LineResult], shifted: dict, columns: dict):
    """Lo mismo que _shifted_lines(), con el ± en las columnas: lo necesitan los ajustes ponderados.

    Al mover un dato no cambian los pesos: son los de los datos tal cual.
    """
    for datum, sign, moved, fixed in _shifted_lines(plain, data, results):
        before = shifted[datum, sign]
        yield datum, sign, moved, fixed | {row: _put_u(before[row].value, u, own)
                                           for row, (_, u, own, _) in columns.items() if before[row].value is not None}


class Datum(NamedTuple):
    """Un dato que se mueve: la línea, su nombre y, en una columna, la fila (desde 0; None, todas a la vez)."""
    line: int
    name: str
    row: int | None = None


def _kept(plain: list[str], results: list[LineResult]) -> list[str]:
    """La hoja que se repite: sin las líneas que ya fallan ni las gráficas y tablas de un barrido.

    Con file='g.pdf' guardarían en el archivo la gráfica del dato movido.
    """
    return ["" if r.error is not None or is_plot(r.value) or is_sweep_table(r.value) else line
            for line, r in zip(plain, results)]


def _shifted_lines(plain: list[str], data: dict, results: list[LineResult], old: dict | None = None,
                   new: dict | None = None):
    """(dato, signo, hoja, {fila: valor movido}) para cada dato, hacia arriba y hacia abajo.

    Un número se mueve en el texto de su línea; una columna, en su valor, que es más rápido.
    `old` y `new`: las columnas ya movidas la vez anterior y las de esta. Si son las mismas, lo que
    se calculó con ellas sigue valiendo.
    """
    kept = _kept(plain, results)
    for i, datum in data.items():
        if results[i].error is not None:
            continue
        if hasattr(datum, "fields"):           # d = columnas('ensayo.csv'): cada columna con ±, por su cuenta
            moves = [(f"{datum.name}.{name}", *m) for name in datum.u for m in _moves(datum.u[name], datum.common.get(name))]
        elif isinstance(datum.u, list):
            moves = [(datum.name, *m) for m in _moves(datum.u, datum.common)]
        else:
            for sign in (1, -1):
                yield Datum(i, datum.name), sign, kept[:i] + [datum_line(datum, sign)] + kept[i + 1:], {}
            continue
        value = results[i].value
        for name, row, u in moves:
            label = name if row is not None else FROM_DEVICE.format(name)
            for sign in (1, -1):
                key = (name, row, sign)
                known = (old or {}).get(key)
                if known is None or known[0] is not value or known[1] != u:
                    change = [sign * x for x in u] if row is None else sign * u
                    known = (value, u, _with_moved_column(value, name.rpartition(".")[2], row, change)
                             if hasattr(datum, "fields") else move(value, row, change))
                if new is not None:
                    new[key] = known
                yield Datum(i, label, row), sign, kept, {i: known[2]}


def _moves(us: list[float], common: list[float] | None) -> list[tuple]:
    """[(fila, lo que se mueve)] de una columna: cada fila por su cuenta y, con la fila None, todas a la vez."""
    return [(row, u) for row, u in enumerate(us) if u] + ([(None, common)] if common and any(common) else [])


def _with_moved_column(table: SimpleNamespace, name: str, row: int | None, change) -> SimpleNamespace:
    """Las columnas de un CSV, con un dato de una de ellas movido."""
    column = getattr(table, name)
    moved = move(column, row, change)
    return SimpleNamespace(**{key: moved if value is column else value for key, value in vars(table).items()})


def _csv_data(results: list[LineResult], uses: list[set], data: dict) -> dict:
    """Los datos con ± que vienen de un CSV con una columna u(V): {fila: dato}, como los escritos."""
    found, names = {}, {results[i].target for i in data}
    for i, result in enumerate(results):
        u = getattr(result.value, "uncertain", None)
        if i in data or not u or uses[i] & names:        # W = d.V ya depende de d
            continue
        name = result.target or "ans"
        found[i] = SimpleNamespace(name=name, u=u, common=result.value.common)
        if isinstance(u, dict):                          # d.V también es d.c1
            found[i].fields = {field for columns in result.value.names for field in columns[:2] if columns[0] in u}
        names.add(name)
    return found


def _uncertain_fields(data: dict) -> dict:
    """{nombre: columnas con ±, con sus dos nombres} de los datos que son un CSV entero."""
    return {datum.name: datum.fields for datum in data.values() if hasattr(datum, "fields")}


def _depends(code: str, used: set, names: set, fields: dict) -> bool:
    """True si la línea usa un nombre con ±. De un CSV, solo si usa una columna que lo lleve: d.V, y no d.t."""
    return any(name not in fields or re.search(rf"\b{name}\b(?!\s*\.)", code)
               or set(re.findall(rf"\b{name}\s*\.\s*(\w+)", code)) & fields[name] for name in used & names)


def _dependent_lines(results: list[LineResult], uses: list[set], data: dict,
                     names: set | None = None) -> dict[int, set]:
    """{fila cuyo resultado depende de algún dato con ±: los nombres que dependen hasta ahí}, de arriba abajo.

    `names`: variables que ya se sabe que dependen (con Ctrl+R, las del sistema).
    """
    names, rows, fields = set(names or ()), {}, _uncertain_fields(data)
    for i, result in enumerate(results):
        if result.error is not None or result.value is None or result.kind in ("guess", "limits"):
            continue
        depends = i in data or _depends(result.code, uses[i], names, fields)
        if depends:
            rows[i] = set(names)
        for name in {result.target, "ans"} - {None}:
            (names.add if depends else names.discard)(name)
    return rows


def _row_moves(row: int, value, shifted: dict, fits: list, part=lambda value: value) -> list[tuple]:
    """[(nombre, valor con +u, valor con -u)] de una línea, con la dispersión de los ajustes (ver with_scatter).

    `part`: lo que se mira de su valor, como un parámetro de un ajuste.
    """
    def take(found):
        return None if found is None or found[row].error is not None or found[row].value is None else part(found[row].value)

    moves = [(datum.name, take(up), take(shifted[datum, -1])) for (datum, sign), up in shifted.items() if sign == 1]
    return with_scatter(value, moves, [(fit, [(take(up), take(down)) for up, down in fit.passes] if row in fit.rows else None)
                                       for fit in fits])


def _fit_sources(plain: list[str], results: list[LineResult], shifted: dict, depends, run, old: dict, new: dict,
                 columns: dict | None = None, before: list | None = None) -> list[SimpleNamespace]:
    """Los ajustes de los que depende otra línea, con la hoja repetida al mover cada parámetro por su error típico.

    Cada uno lleva lo que pide with_scatter() y además row, rows (las líneas que dependen de él) y passes
    [(resultados con el parámetro hacia arriba, hacia abajo)].
    depends: {fila: ...} → las líneas que dependen de ella. run(clave, hoja, {fila: valor}) la repite.
    `old` y `new`: los ajustes ya movidos, como en _shifted_lines(). columns y before: las columnas que ya
    llevan su ± y lo que dio esta función sin él.
    """
    kept = _kept(plain, results)
    fits, seen = [], []
    for row, result in enumerate(results):
        fit = result.value
        if getattr(fit, "stat", None) != "fit" or any(fit is value and row in rows for value, rows in seen):
            continue           # h = f no es otro ajuste
        rows = depends({row: None}).keys() - {row}
        seen.append((fit, rows))
        name = result.target or "ans"
        if not any(kept[i] and getattr(results[i].value, "stat", None) != "data_table" for i in rows):
            continue
        source = SimpleNamespace(name=name, row=row, rows=rows, cov=fit.cov, passes=[], steps=[], changes=[])
        first = next((other for other in before or () if other.row == row), None)
        for n, (_, value, se, *_) in enumerate(fit.params):
            parts = [half(up, down) for up, down in zip(*changes(value, _row_moves(row, value, shifted, fits, lambda f: f.params[n][1])))]
            source.changes.append(parts)
            step = se or math.hypot(*parts)
            source.steps.append(step or 1.0)
            pair = []
            for side, sign in enumerate((1, -1)):
                key = ("fit", name, n, sign)
                known = old.get(key)
                if known is None or known[0] is not fit or known[1] != step:
                    known = (fit, step, moved_fit(fit, n, sign * step))
                new[key] = known
                fixed = {i: column if first is None or i not in first.rows or first.passes[n][side] is None
                         else _put_u(first.passes[n][side][i].value, u, own) for i, (_, u, own, column) in (columns or {}).items()}
                pair.append(run(key, kept, fixed | {row: known[2]}) if step else results)
            source.passes.append(tuple(pair))
        fits.append(source)
    return fits


def _arguments(code: str, places: list[int]) -> list[str]:
    """Lo escrito en esos sitios de una llamada: de plot(I, V/I), el 1 es «V/I»."""
    if not places:
        return []
    tree = ast.parse(raw_strings(matrices(replace_units(code).strip().replace("^", "**"))))
    call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call) and len(node.args) > max(places))
    return [ast.unparse(call.args[n]).replace(" ", "") for n in places]


def _source_note(code: str, fits: dict) -> str | None:
    """De una línea que es solo un parámetro, R = f.m: de dónde sale su ±, y cuánto vale el otro."""
    direct = re.fullmatch(r"(?:\w+\s*(?:\[[^\]]*\]\s*)?=\s*)?(\w+)\s*\.\s*(\w+)\s*(?:\[[^\]]*\])?", code)
    fit = fits.get(direct[1]) if direct else None
    if fit is None or direct[2] not in fit.fields:
        return None
    n = [name for name, *_ in fit.params].index(direct[2])
    se, bar = fit.params[n][2], fit.bars[n]
    if not bar:
        return ONLY_SCATTER if se else None
    if se is None:
        return ONLY_BARS
    unit = "" if fit.param_units[n] is None else f" {unit_label(getattr(fit, f'se_{direct[2]}').units)}".rstrip()
    if se > bar:
        return SCATTER_NOTE.format(rounded_alone(bar) + unit)
    return BARS_NOTE.format(rounded_alone(se) + unit if se else f"0{unit}", f"{direct[1]}.se_{direct[2]}")


def _add_uncertainty(results: list[LineResult], uses: list[set], lines: list[str], data: dict, errors: dict,
                     shifted: dict, fits: list, depends) -> list[LineResult]:
    """Los resultados con su incertidumbre, y las líneas con ± tal como se escribieron.

    shifted: {(dato, signo): resultados con el dato movido, o None si falla}. fits: lo que da
    _fit_sources(). depends: {fila: dato} → las líneas que dependen de alguno.
    """
    results = list(results)
    measured = depends(data)
    rows = depends(data | {fit.row: None for fit in fits})
    for i in data.keys() | errors.keys():
        code, comment = split_comment(lines[i])
        results[i] = results[i]._replace(code=code, comment=comment,
                                         error=errors.get(i, results[i].error))
    named = {}       # {nombre: su ajuste}
    drawn = {}       # {id del ajuste sin barras: el mismo con ellas}, para la leyenda de sus gráficas
    late = {row: None for row, result in enumerate(results) if getattr(result.value, "stat", None) == "fit"
            and (result.value.weighted or result.value.cov is None)}
    late = {results[row].target for row in depends(late)} if late else set()      # lo que depende de un ajuste con barras
    for row in rows:         # primero los ajustes: con Ctrl+R pueden ir debajo de lo que los usa
        result = results[row]
        if getattr(result.value, "stat", None) != "fit":
            continue
        fit = SimpleNamespace(**vars(result.value))
        found = [combine(param[1], _row_moves(row, param[1], shifted, fits, lambda f: f.params[n][1]))
                 for n, param in enumerate(fit.params)]
        fit.bars = [param.u for param in found]
        named[result.target or "ans"] = drawn[id(result.value)] = fit
        warnings = dict.fromkeys(filter(None, [result.warning, *(param.warning for param in found)]))
        results[row] = result._replace(value=fit, warning=" · ".join(warnings) or None)
    for row, names in rows.items():
        result = results[row]
        stat = getattr(result.value, "stat", None)
        bare = [text for text in _arguments(result.code, getattr(result.value, "without_u", ()))
                if _depends(text, set(names_in(text)), names, _uncertain_fields(data))]
        if bare:        # plot(I, V/I): no se sabe el ± de una cuenta sin nombre
            why = {}
            for text in bare:
                note = NO_NAME if not text.isidentifier() else AFTER_FIT if text in late else AFTER_UNKNOWN
                why.setdefault(note, []).append(text)
            results[row] = result = result._replace(warning=" · ".join(filter(None, [
                result.warning, *(note.format(", ".join(texts)) for note, texts in why.items())])))
        if stat in ("fit", "data_table"):
            continue
        if is_plot(result.value):
            update_legend(result.value, drawn)
            continue
        if is_sweep_table(result.value) or isinstance(getattr(result.value, "uncertain", None), dict):
            continue
        found = combine(result.value, _row_moves(row, result.value, shifted, fits))
        if row not in measured and not found.warning and not (any(found.u) if isinstance(found.u, list) else found.u):
            continue         # f.r2, sin datos con ±: la dispersión no lo cambia
        found.written = row in data and not data[row].common      # con comun, el ± es la suma de los dos
        inline = NO_FIT_NAME if found.u and re.search(FIT_CALL.pattern + r".*\)\s*\.\s*(?!se_)\w", result.code) else None
        warnings = [text for text in (result.warning, found.warning, _source_note(result.code, named), inline) if text]
        results[row] = result._replace(uncertainty=found, warning=" · ".join(warnings) or None)
    return results


# --- Resolver la hoja como sistema (Ctrl+R) ---

def solve_sheet(text: str) -> tuple[list[LineResult], dict, SimpleNamespace]:
    """Resuelve la hoja entera como un sistema de ecuaciones escritas en cualquier orden.

    Cada línea con «=» es una ecuación; `T2 ~ 300 [C]` da un valor inicial y
    `0 <= x2 <= 1` unos límites. Las líneas sin «=» se evalúan después, con la
    solución. Devuelve un resultado por línea, la sesión y el informe de
    solver.solve_system (values, solved, blocks, residuals) con uncertainties
    {variable: su incertidumbre}, que está vacío si la hoja no tiene datos con ±.
    Si no se puede resolver: ValueError, con error.line si se sabe la línea.
    """
    lines = text.splitlines()
    plain, data, errors = _plain_lines(lines)
    for i, message in errors.items():
        raise line_error(i + 1, message)
    need = any(NEEDS_U.search(line) or FIT_CALL.search(line) for line in plain)
    columns, before, before_fits = _columns_to_solve(plain, data) if need else ({}, {}, [])
    results, session, report, uses = _solve_lines(plain, fixed={row: column for row, (*_, column, _) in columns.items()})
    for row, (*_, result) in columns.items():
        results[row] = result._replace(kind="solved")
        report.values = {result.target: result.value} | report.values
    data |= _csv_data(results, uses, data)
    columns = {row: column[:4] for row, column in columns.items()}

    def solve_moved(moved, fixed):
        for near in (report.values, None):   # primero, desde la solución, que está cerca
            try:
                return _solve_lines(moved, near, fixed)[0]
            except ValueError:
                pass
        return None   # no hay solución con el dato movido

    def depends(sources):
        """Una incógnita depende de un dato si su bloque usa el dato u otra que dependa de él."""
        rows = {row for (datum, sign), found in before.items() if datum.line in sources
                for row in columns if found[row].value is not columns[row][0]}
        rows |= {row for fit in before_fits if fit.row in sources for row in fit.rows & columns.keys()}
        names, fields = {results[row].target for row in rows}, _uncertain_fields(sources)
        for block, block_lines, _ in report.blocks:
            if any(line - 1 in sources or _depends(results[line - 1].code, uses[line - 1], names, fields)
                   for line in block_lines):
                names |= set(block)
        return _dependent_lines(results, uses, sources, names)

    shifted = {(datum, sign): solve_moved(moved, fixed) for datum, sign, moved, fixed in (
        _moved_with_u(plain, data, results, before, columns) if columns else _shifted_lines(plain, data, results))}
    fits = _fit_sources(plain, results, shifted, depends, lambda key, moved, fixed: solve_moved(moved, fixed),
                        {}, {}, columns, before_fits)
    results = _add_uncertainty(results, uses, lines, data, errors, shifted, fits, depends)
    report.uncertainties = {r.target: r.uncertainty for r in results
                            if r.kind == "solved" and r.uncertainty is not None}
    return results, session, report


def _columns_to_solve(plain: list[str], data: dict) -> tuple[dict, dict, list]:
    """Con Ctrl+R: lo que da _column_u(), con el resultado de su línea detrás, las pasadas con cada dato
    movido y las de cada ajuste.

    Las columnas no se despejan, así que las que no dependen de una incógnita ya se saben al escribir.
    Lo que dibuja o guarda un archivo se deja para después: aquí lo haría dos veces.
    """
    plain = ["" if NEEDS_U.search(line) or re.search(r"\bfile\b", line) else line for line in plain]
    raw, _, nominal, uses = _evaluate_lines(plain, [])
    data = data | _csv_data(raw, uses, data)
    shifted = {(datum, sign): _evaluate_lines(moved, [nominal], fixed)[0]
               for datum, sign, moved, fixed in _shifted_lines(plain, data, raw)}
    fits = _fit_sources(plain, raw, shifted, partial(_dependent_lines, raw, uses),
                        lambda key, moved, fixed: _evaluate_lines(moved, [nominal], fixed)[0], {}, {})
    columns = _column_u(raw, data, shifted, fits, {})
    return {row: (*column, raw[row]) for row, column in columns.items() if raw[row].target}, shifted, fits


def _solve_lines(lines: list[str], near: dict | None = None, fixed: dict | None = None) -> tuple[
        list[LineResult], dict, SimpleNamespace, list[set]]:
    """Resuelve la hoja una vez: resultados, sesión, informe y los nombres que usa cada línea.

    near: valores de los que partir en lugar de los iniciales de la hoja.
    fixed: {fila: valor} de las líneas que no se resuelven, porque ya se sabe lo que valen.
    """
    fixed = fixed or {}
    bounds, guesses, limits = _bounds(lines)
    if near is not None:
        guesses = {name: near[name] for name in guesses if name in near}
    equations, parts, known = [], [], {}
    for number, (line, found) in enumerate(zip(lines, bounds), 1):
        code, comment = split_comment(line)
        if isinstance(found, Exception):
            raise line_error(number, error_text(found))
        sides = split_equation(unit_to_right(code, {})) if code and found is None else None
        if sides is not None:
            # «W = m*(h1 - h2) [kW]»: la unidad del final es de todo el lado derecho.
            whole = re.fullmatch(r"[A-Za-z_]\w*", sides[0]) is not None
            right = replace_units(sides[1], whole=whole)
            if NAME_WITH_UNIT.match(sides[0]) and _gives_radians(right):
                right = f"unidad({right}, 'rad')"   # phi [deg] = atan(Q/P)
            if number - 1 in fixed:
                name = NAME_WITH_UNIT.match(sides[0])
                known[name[1] if name else sides[0].strip()] = fixed[number - 1]
            else:
                equations.append((number, replace_units(sides[0], whole=False), right))
        parts.append((code, comment, found, sides))
    if not equations and not known:
        raise ValueError(tr("La hoja no tiene ecuaciones que resolver (líneas con «=»)"))

    names = system_unknowns(equations, known) if equations else []
    for number, found in enumerate(bounds, 1):
        if isinstance(found, tuple) and found[1] not in names:
            message = (tr("{} tiene valor inicial, pero no sale en ninguna ecuación", found[1])
                       if found[0] == "guess" else
                       tr("{} tiene límites, pero no sale en ninguna ecuación", found[1]))
            raise line_error(number, message)

    report = (solve_system(equations, known, guesses, limits) if equations else
              SimpleNamespace(values={}, solved={}, blocks=[], residuals=[]))
    session = known | report.values
    blocks = {line: (block, method) for block, block_lines, method in report.blocks
              for line in block_lines}
    both_sides = {number: f"({left}, {right})" for number, left, right in equations}
    uses = [line_names(both_sides.get(number, replace_units(code)))[1] if code else set()
            for number, (code, *_) in enumerate(parts, 1)]
    results = []
    for number, (code, comment, found, sides) in enumerate(parts, 1):
        if not code:
            results.append(LineResult(code, comment, None))
        elif found is not None:
            kind, name, value = found
            note = check_limits(name, value, session) if kind == "limits" else None
            results.append(LineResult(code, comment, name, value, note=note, kind=kind))
        elif number - 1 in fixed:
            results.append(LineResult(code, comment, None, fixed[number - 1], kind="solved"))
            if sides is None:
                session["ans"] = fixed[number - 1]
        elif sides is not None:
            name = report.solved[number]
            block, method = blocks[number]
            note = tr("resuelve {} · {}", name, block_text(block, method))
            warning = result_warning(both_sides[number], session[name], report.values)
            results.append(LineResult(code, comment, name, session[name], note=note, kind="solved",
                                      warning=warning))
        elif is_sweep(code):
            try:
                table = run_sweep(parse_sweep(replace_units(code)), equations, report.values,
                                  guesses, limits)
                results.append(LineResult(code, comment, None, table))
            except Exception as exc:
                results.append(LineResult(code, comment, None, error=error_text(exc)))
        else:
            try:
                value = evaluate(replace_units(code), dict(session))
                warning = result_warning(replace_units(code), value, session)
            except Exception as exc:
                results.append(LineResult(code, comment, None, error=error_text(exc)))
                continue
            session["ans"] = value
            results.append(LineResult(code, comment, None, value, warning=warning))
    return results, session, report, uses


def block_text(names: list[str], method: str) -> str:
    """'directa', o 'bloque de 2 (T2, P2) · numérica' si se resuelven a la vez."""
    if len(names) == 1:
        return method
    return tr("bloque de {} ({}) · {}", len(names), ', '.join(names), method)


def solution_rows(report: SimpleNamespace) -> list[tuple[str, str]]:
    """[(variable, valor)] de la solución, en el orden en que aparecen las incógnitas.

    La variable va tal cual se escribe (Q_dot_in): la Hoja y la CLI la muestran con name_parts.
    """
    def text(name, value):
        found = report.uncertainties.get(name)
        return (short_result(value) if found is None or found.u is None
                else uncertain_text(found, written=found.written))

    return [(name, text(name, value)) for name, value in report.values.items()]


def block_rows(report: SimpleNamespace) -> list[str]:
    """'2. T2, P2 · numérica · líneas 4, 7': los bloques en el orden en que se resuelven."""
    rows = []
    for i, (names, lines, method) in enumerate(report.blocks, 1):
        where = (tr("línea {}", lines[0]) if len(lines) == 1 else
                 tr("líneas {}", ', '.join(map(str, lines))))
        rows.append(f"{i}. {', '.join(map(pretty_name, names))} · {method} · {where}")
    return rows


def solution_summary(report: SimpleNamespace) -> str:
    """'8 incógnitas en 5 bloques · residuo máximo 3.2e-13 (línea 4)'."""
    n, m = len(report.values), len(report.blocks)
    unknowns = tr("1 incógnita") if n == 1 else tr("{} incógnitas", n)
    parts = [tr("{} en 1 bloque", unknowns) if m == 1 else tr("{} en {} bloques", unknowns, m)]
    if not report.residuals:
        return parts[0]
    line, worst = max(report.residuals, key=lambda item: item[1])
    parts.append(tr("residuo máximo {:.1e} (línea {})", worst, line))
    high = [str(line) for line, residual in report.residuals if residual > TOLERANCE]
    if len(high) == 1:
        parts.append(tr("⚠ por encima de {:g} en la línea {}", TOLERANCE, high[0]))
    elif high:
        parts.append(tr("⚠ por encima de {:g} en las líneas {}", TOLERANCE, ', '.join(high)))
    return " · ".join(parts)


# --- Líneas que envían Termo y Psicro ---

# Número y, opcionalmente, su unidad: «10 bar», «300C», «-10 °C», «1e5 Pa».
NUMBER_AND_UNIT = re.compile(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)$")


def bracket_units(text: str) -> str:
    """'10 bar' → '10 [bar]', '300C' → '300 [C]', '50' → '50' (como se escribe en la Hoja)."""
    match = NUMBER_AND_UNIT.match(text.strip())
    if match is None:
        return text.strip()
    number, unit = match.groups()
    return f"{number} [{unit.strip()}]" if unit.strip() else number


def assigned_names(text: str) -> set[str]:
    """Variables que asigna alguna línea de la hoja."""
    names = set()
    for line in text.splitlines():
        code, _ = split_comment(line)
        if ASSIGNMENT.match(code):
            names.add(code.split("=", 1)[0].strip())
    return names


def free_name(text: str, prefix: str, start: int = 1) -> str:
    """Primer nombre libre de la hoja: e1, y si ya se usa, e2, e3..."""
    used = assigned_names(text)
    n = start
    while f"{prefix}{n}" in used:
        n += 1
    return f"{prefix}{n}"


class FreeNames:
    """Da nombres que no están en la hoja ni en Sextant. `own`: los del dibujo que se envía."""

    def __init__(self, sheet: str, own: set[str]) -> None:
        # Una incógnita de la hoja no está asignada, pero también es suya.
        self.used = assigned_names(sheet) | set(re.findall(r"[^\W\d]\w*", sheet)) | (reserved_names() - SYMBOLS)
        self.own = own

    def new(self, name: str, mine: bool = False) -> str:
        """`name`, si está libre; si no, name_2, name_3... `mine` si es un nombre del dibujo."""
        n, free = 1, name
        while free in self.used or free in self.own and not (mine and n == 1):
            n += 1
            free = f"{name}_{n}"
        self.used.add(free)
        return free

    def series(self, prefixes: tuple[str, ...], count: int) -> list[str]:
        """Nombres numerados, U_1, U_2..., con el primer prefijo que los tenga todos libres."""
        for prefix in prefixes:
            found = [f"{prefix}{k}" for k in range(1, count + 1)]
            if not (self.used | self.own) & set(found):
                self.used.update(found)
                return found
        return [self.new(name) for name in found]


def find_assignment(text: str, expr: str) -> str | None:
    """Nombre de la variable de la hoja que ya vale exactamente `expr`, si la hay."""
    for line in text.splitlines():
        code, _ = split_comment(line)
        if ASSIGNMENT.match(code):
            name, value = (part.strip() for part in code.split("=", 1))
            if value == expr:
                return name
    return None


# --- Archivos .sx ---
#
# Cada archivo empieza con una cabecera «// sx-format: 1 · Sextant 0.8.0». Es un
# comentario, así que la hoja sigue valiendo si se pega en otra parte. La clave
# «sx-format» no se traduce. Un archivo sin cabecera es de la versión 1. La
# cabecera no llega al editor: read_sheet la quita y write_sheet la vuelve a poner.

# Versión más nueva del formato que lee este Sextant. La 2 añade los datos con ±; una hoja
# sin ellos se guarda con la 1, para que se abra sin avisos en un Sextant anterior.
SX_FORMAT = 3

HEADER = "// sx-format: {} · Sextant {}"
HEADER_LINE = re.compile(r"^//\s*sx-format:\s*(\d+)\b.*(\n|$)")
# Saltos de línea raros (de página, U+2028...): el editor los cambia por \n, y la hoja saldría
# con cambios sin guardar nada más abrirla.
ODD_NEWLINES = re.compile("[\v\f\x1c-\x1e\x85\u2028\u2029]")

NEWER_FORMAT = tr("Esta hoja usa el formato {} y este Sextant {} solo lee hasta el {}: "
                "puede que algunas líneas no funcionen. Actualiza Sextant. "
                "Si la guardas, se guardará con un formato anterior.")


def sheet_format(text: str) -> int:
    """La versión del formato que necesita la hoja: 3 si tiene una columna con ±; 2, si algún ±; si no, 1."""
    data = [code for code, _ in map(split_comment, text.splitlines()) if has_plus_minus(code)]
    return 3 if any(map(is_column_datum, data)) else 2 if data else 1


def split_header(text: str) -> tuple[str, int]:
    """Separa la cabecera del texto: (texto sin cabecera, versión del formato)."""
    header = HEADER_LINE.match(text)
    if header is None:
        return text, 1
    return text[header.end():], int(header.group(1))


def read_sheet(path: str | Path) -> tuple[str, int]:
    """Texto de una hoja guardada en un archivo .sx, sin la cabecera, y su versión de formato."""
    # utf-8-sig: el Bloc de notas de Windows añade una marca BOM al principio.
    text, version = split_header(Path(path).read_text(encoding="utf-8-sig"))
    return ODD_NEWLINES.sub("\n", text), version


def sheet_path(path: str | Path) -> Path:
    """El archivo en el que se guarda una hoja: añade la extensión .sx si falta."""
    path = Path(path)
    return path if path.suffix == ".sx" else path.with_name(path.name + ".sx")


def write_sheet(path: str | Path, text: str) -> Path:
    """Guarda la hoja en un archivo .sx con su cabecera (añade la extensión si falta)."""
    path = sheet_path(path)
    text, _ = split_header(text)   # una cabecera pegada en el editor no se duplica
    header = HEADER.format(sheet_format(text), __version__)
    body = text if text.endswith("\n") or not text else text + "\n"
    # newline="\n": el mismo archivo en Windows, macOS y Linux.
    path.write_text(f"{header}\n{body}", encoding="utf-8", newline="\n")
    return path


def newer_format_warning(version: int) -> str | None:
    """Aviso si la hoja es de un formato más nuevo que el de este Sextant; si no, None."""
    if version <= SX_FORMAT:
        return None
    return NEWER_FORMAT.format(version, __version__, SX_FORMAT)
