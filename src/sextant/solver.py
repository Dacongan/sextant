"""Resolvedor de la Hoja: despeja una incógnita o resuelve un sistema de ecuaciones.

Despejar (solve_equation): `P_1 * V_1 = W_12` con P_1 y W_12 conocidas define V_1.

1. Las incógnitas son los nombres sin valor (ni en la hoja ni en el evaluador).
   Tiene que haber exactamente una.
2. La unidad de la incógnita sale del análisis dimensional con Pint, probando
   valores de prueba. Si ninguna unidad hace compatibles los dos lados, error.
3. Se resuelve el residuo (izquierda − derecha) pasado a SI y sin unidades:
   primero sympy.solve y, si no hay solución analítica, scipy.optimize. Las
   variables conservan sus unidades hasta el final, así que una función como
   estado(P=P1) recibe la presión con su unidad y no un número ambiguo.

Sistemas (solve_system): las ecuaciones en cualquier orden, separadas en bloques
mínimos que se resuelven uno tras otro, como en EES. Ver la sección del final.

Funciones puras: la Hoja (sheet.py) traduce los corchetes y llama a solve_equation.
"""

import ast
import re
from types import SimpleNamespace

from sextant.columns import is_column
from sextant.evaluator import error_text, evaluate, matrices, raw_strings, reserved_names
from sextant.format import is_quantity, pretty_name, short_result, unit_label
from sextant.i18n import tr
from sextant.names import to_spanish, used_names
from sextant.modules import psychro, thermo
from sextant.modules.units import registry, with_unit

# x y z t s son símbolos del evaluador, pero en una ecuación cuentan como incógnitas.
SYMBOLS = {"x", "y", "z", "t", "s"}

# Unidad SI de cada dimensión base de Pint.
SI_BASE = {"[length]": "m", "[mass]": "kg", "[time]": "s", "[temperature]": "K",
           "[current]": "A", "[substance]": "mol", "[luminosity]": "cd"}

# Residuo relativo máximo para dar una ecuación por resuelta.
TOLERANCE = 1e-8

# Unidad de la incógnita pegada a ella: «V_1 [m^3]», que la Hoja traduce a unidad(V_1, 'm^3').
UNIT_CALL = r"unidad\(\s*{name}\s*,\s*'([^']*)'\s*\)"
LITERAL_UNIT = re.compile(r"unidad\([^()]*,\s*'([^']*)'\s*\)")

# Unidad que toma cada función un dato escrito sin ella: P=10 son 10 bar en estado(...).
ARGUMENT_UNITS = {name: {key: unit for key, (_, _, unit) in thermo.INPUTS.items()}
                  for name in ("estado", "agua", "sat", "gas_ideal")}
ARGUMENT_UNITS["aire"] = {key: unit for key, (_, _, unit) in psychro.INPUTS.items()} | {"P": "kPa"}

# Cómo se ha resuelto cada incógnita.
DIRECT, NUMERIC, SOLVED_FOR = tr("directa"), tr("numérica"), tr("despejada")
NUMERIC_SOLUTION = tr("solución numérica")


# --- Separar la ecuación y buscar las incógnitas ---

def split_equation(code: str) -> tuple[str, str] | None:
    """'P_1 * V_1 = W_12' → ('P_1 * V_1', 'W_12'). None si no hay un «=» suelto.

    No cuentan ==, <=, >= ni !=, ni los = de dentro de paréntesis (agua(P=10)),
    corchetes o textos entre comillas.
    """
    depth, quote = 0, None   # quote: la comilla que abrió el texto
    for i, char in enumerate(code):
        if quote:
            quote = None if char == quote else quote
        elif char in "'\"":
            quote = char
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == "=" and depth == 0:
            before, after = code[i - 1:i], code[i + 1:i + 2]
            if before in ("=", "<", ">", "!") or after == "=":
                continue
            return code[:i].strip(), code[i + 1:].strip()
    return None


def names_in(code: str) -> list[str]:
    """Nombres que aparecen en la expresión, en el orden en que se escriben."""
    try:
        tree = ast.parse(raw_strings(code.replace("^", "**")), mode="eval")
    except SyntaxError:
        raise ValueError(tr("Sintaxis no válida")) from None
    return used_names(tree)


def unknowns(code: str, session: dict) -> list[str]:
    """Nombres de la expresión que aún no tienen valor."""
    fixed = reserved_names() - SYMBOLS
    return [n for n in names_in(code) if n not in session and n not in fixed]


# --- Unidades ---

def _dims(value):
    """Dimensiones de un valor (vacías si no es una magnitud de Pint)."""
    return value.dimensionality if is_quantity(value) else registry().Quantity(1).dimensionality


def _si_unit(dims) -> str:
    """Dimensiones → unidad SI: [length]**3 → 'm**3'. Vacía si no lleva unidad."""
    return "*".join(f"{SI_BASE[d]}**{e:g}" for d, e in dict(dims).items())


def _unit_text(unit: str) -> str:
    """Una unidad como se lee en clase: J en vez de kg·m²/s²."""
    if not unit:
        return tr("sin unidad")
    return f"{registry().Quantity(1, unit).to_preferred(_preferred()).units:~P}"


def _preferred() -> list:
    u = registry()
    return [u.J, u.W, u.Pa, u.N, u.m, u.kg, u.s, u.K, u.A, u.V, u.ohm, u.mol]


def _line_units(left: str, right: str, session: dict) -> list[str]:
    """Unidades que aparecen en la línea: las de las variables y las de los corchetes."""
    found = []
    for name in names_in(left) + names_in(right):
        if is_quantity(session.get(name)):
            found.append(str(session[name].units))
    found += LITERAL_UNIT.findall(left + " " + right)
    return list(dict.fromkeys(found))


def _probe(left: str, right: str, session: dict, name: str, unit: str, failures: list):
    """Los dos lados con la incógnita valiendo 1 en la unidad dada (None si falla)."""
    values = dict(session)
    values[name] = registry().Quantity(1.0, unit or "dimensionless")
    try:
        return evaluate(left, dict(values)), evaluate(right, dict(values))
    except Exception as error:
        failures.append(error)
        return None


def unknown_unit(left: str, right: str, session: dict, name: str) -> str:
    """Unidad SI de la incógnita que hace compatibles los dos lados ('' si no lleva unidad)."""
    tried = []      # (unidad probada, lado izquierdo, lado derecho) que se pudieron evaluar
    failures = []   # errores de las pruebas que no se pudieron evaluar
    first = _probe(left, right, session, name, "", failures)
    if first is not None:
        dims_left, dims_right = _dims(first[0]), _dims(first[1])
        if dims_left == dims_right:
            return ""
        tried.append(("", *first))
        # Con la incógnita en metros, la longitud cambia tantas veces como su exponente.
        second = _probe(left, right, session, name, "m", failures)
        if second is not None:
            ratio = dims_left / dims_right
            power = dict(_dims(second[0]) / _dims(second[1])).get("[length]", 0) \
                - dict(ratio).get("[length]", 0)
            if power:
                unit = _si_unit(ratio ** (-1 / power))
                third = _probe(left, right, session, name, unit, failures)
                if third is not None and _dims(third[0]) == _dims(third[1]):
                    return unit
    # Si la incógnita se suma a algo, su unidad es la de alguna magnitud de la línea.
    for candidate in _line_units(left, right, session):
        unit = _si_unit(registry().Quantity(1, candidate).dimensionality)
        result = _probe(left, right, session, name, unit, failures)
        if result is not None:
            if _dims(result[0]) == _dims(result[1]):
                return unit
            tried.append((unit, *result))
    if not tried:
        pint_errors = [e for e in failures if type(e).__module__.startswith("pint")]
        if failures and len(pint_errors) < len(failures):
            # Falló algo que no son las unidades: suele ser la incógnita dentro de una función.
            raise ValueError(tr("No se pudo despejar {}: {}. Si {} va dentro de una función "
                                "(estado, aire...), dale un valor inicial con su unidad ({} ~ "
                                "300 [C], por ejemplo)", name, failures[-1], name, name))
        raise ValueError(tr("Las unidades de la ecuación no son compatibles"))
    unit, l_value, r_value = tried[-1]
    where = tr(" (con {} en {})", name, _unit_text(unit)) if unit else ""
    raise ValueError(
        tr("Las unidades no cuadran{}: el lado izquierdo da {} y el derecho {}",
           where, _unit_text(_si_unit(_dims(l_value))), _unit_text(_si_unit(_dims(r_value)))))


def argument_start(name: str, *sides: str):
    """1 en la unidad que espera la función si la incógnita es un argumento: P=P4 → 1 bar; si no, None."""
    for code in sides:
        tree = ast.parse(raw_strings(code.strip().replace("^", "**")), mode="eval")
        to_spanish(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                units = ARGUMENT_UNITS.get(node.func.id, {})
                for argument in node.keywords:
                    if isinstance(argument.value, ast.Name) and argument.value.id == name \
                            and units.get(argument.arg):
                        return registry().Quantity(1.0, units[argument.arg])
    return None


def _start_hint(name: str, start) -> str:
    """El consejo si no se llega a la solución desde argument_start."""
    return tr(". Dale un valor inicial cercano: {} ~ … [{}]", name, unit_label(start.units))


# --- Resolver ---

def _unknown(value, unit: str):
    """El valor de prueba de la incógnita, con su unidad si la tiene."""
    return registry().Quantity(value, unit) if unit else value


def _both(left: str, right: str, values: dict) -> tuple:
    """Los dos lados de una ecuación, que tienen que ser números: de una columna no se despeja."""
    sides = evaluate(left, dict(values)), evaluate(right, dict(values))
    if any(map(is_column, sides)):
        raise ValueError(tr("con columnas no se despeja: escribe la cuenta, como R = V/I"))
    return sides


def _residual(left: str, right: str, session: dict, name: str, value):
    """Lado izquierdo menos lado derecho, en SI y sin unidades, con la incógnita valiendo `value`."""
    values = dict(session)
    values[name] = value
    l_value, r_value = _both(left, right, values)
    difference = l_value - r_value
    return difference.to_base_units().magnitude if is_quantity(difference) else difference


def _symbolic_solutions(left: str, right: str, session: dict, name: str,
                        unit: str) -> list | None:
    """Soluciones (en SI) de sympy.solve como números; None si no hay solución analítica."""
    import sympy as sp

    symbol = sp.Symbol(name)
    try:
        expr = sp.sympify(_residual(left, right, session, name, _unknown(symbol, unit)))
        if symbol not in expr.free_symbols:
            raise ValueError(tr("{} desaparece al despejar: la ecuación no depende de {}",
                                name, name))
        found = sp.solve(expr, symbol)
    except ValueError:
        raise
    except Exception:
        return None
    numbers = []
    for solution in found:
        if solution.free_symbols:
            return None
        number = complex(solution.evalf())
        numbers.append(number.real if abs(number.imag) < 1e-12 * max(1, abs(number)) else number)
    return numbers or None


def _numeric_solution(left: str, right: str, session: dict, name: str, unit: str,
                      start: float = 1.0, bounds: tuple | None = None) -> float:
    """Raíz (en SI) con scipy.optimize partiendo de `start`, y dentro de `bounds` si los hay."""
    from scipy.optimize import fsolve, least_squares

    def f(v):
        value = _unknown(float(v[0]), unit)
        return [float(_real(_residual(left, right, session, name, value)))]

    try:
        if bounds:
            root = least_squares(f, [_inside(start, *bounds)], bounds=bounds).x
        else:
            root, info, ok, _ = fsolve(f, [start], full_output=True)
    except Exception as error:
        raise ValueError(tr("No se pudo despejar {}: {}", name, _message(error))) from None
    values = dict(session)
    values[name] = _unknown(float(root[0]), unit)
    if relative_residual(left, right, values) > TOLERANCE:
        raise ValueError(tr("No se encontró solución para {} (numérica, desde {} = {:g} en SI)",
                            name, name, start))
    return float(root[0])


def si_value(value) -> float | complex:
    """Un valor en SI sin unidades: 20 °C → 293.15, 2 bar → 200000."""
    return value.to_base_units().magnitude if is_quantity(value) else value


def si_bounds(limits: tuple | None) -> tuple | None:
    """(bajo, alto) en SI, con ±inf donde no hay límite; None si no hay ninguno."""
    if not limits or all(x is None for x in limits):
        return None
    low, high = limits
    return (float("-inf") if low is None else float(si_value(low)),
            float("inf") if high is None else float(si_value(high)))


def _inside(start: float, low: float, high: float) -> float:
    """El valor inicial, metido dentro de los límites (least_squares lo exige)."""
    if low < start < high:
        return start
    if low > float("-inf") and high < float("inf"):
        return (low + high) / 2
    return low + max(1.0, abs(low)) * 1e-3 if low > float("-inf") else high - max(1.0, abs(high)) * 1e-3


def relative_residual(left: str, right: str, values: dict) -> float:
    """|izquierda − derecha| / el mayor de los dos lados (absoluto si los dos son casi 0).

    Con un lado igual a 0 (m*(h1 - h2) - W = 0) se compara con sus sumandos: el otro lado es
    solo el error de redondeo, y dividirlo entre sí mismo daría siempre 1.
    """
    l_value, r_value = evaluate(left, dict(values)), evaluate(right, dict(values))
    size = 0.0
    if si_value(l_value) == 0 or si_value(r_value) == 0:
        size = max(_terms_size(code, values) for code in (left, right))
    return _relative_difference(l_value, r_value, size)


def _relative_difference(l_value, r_value, size: float = 0.0) -> float:
    """El residuo relativo de dos lados ya evaluados; `size`, el tamaño de sus sumandos."""
    difference = abs(complex(si_value(l_value - r_value)))
    scale = max(abs(complex(si_value(l_value))), abs(complex(si_value(r_value))), size)
    return difference / scale if scale > 1e-12 else difference


def _terms_size(code: str, values: dict) -> float:
    """El mayor sumando de una expresión, en SI y sin signo: m*(h1 - h2) - W → el mayor de m·h1, m·h2 y W."""
    def size(node) -> float:
        if isinstance(node, ast.UnaryOp):
            return size(node.operand)
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, (ast.Add, ast.Sub)):
                return max(size(node.left), size(node.right))
            if isinstance(node.op, ast.Mult):
                return size(node.left) * size(node.right)
            if isinstance(node.op, ast.Div):
                return size(node.left) / value(node.right)
        return value(node)

    def value(node) -> float:
        return abs(complex(si_value(evaluate(ast.unparse(node), dict(values)))))

    return size(ast.parse(raw_strings(code.strip().replace("^", "**")), mode="eval").body)


def _real(value):
    if isinstance(value, complex):
        if abs(value.imag) > 1e-12 * max(1, abs(value)):
            raise ValueError(tr("el resultado es complejo"))
        return value.real
    return value


def _choose(solutions: list):
    """La primera solución real positiva; si no hay, la primera real; si no, la primera."""
    real = [s for s in solutions if not isinstance(s, complex)]
    positive = [s for s in real if s > 0]
    return (positive or real or solutions)[0]


def solve_equation(left: str, right: str, session: dict, guess=None,
                   limits: tuple | None = None) -> tuple[str, object, str]:
    """Despeja la única incógnita. Devuelve (nombre, valor, nota para el usuario).

    `left` y `right` ya vienen con los corchetes traducidos a unidad(...).
    `guess` es el valor inicial (con su unidad si la tiene) y `limits` los
    límites (bajo, alto), cada uno con unidad, número o None.
    """
    found = list(dict.fromkeys(unknowns(left, session) + unknowns(right, session)))
    if not found:
        raise ValueError(tr("0 incógnitas: todas las variables tienen valor "
                            "(para comprobar una igualdad usa ==)"))
    if len(found) > 1:
        raise ValueError(tr("{} incógnitas ({}): es un sistema: escribe sus ecuaciones y pulsa "
                            "Ctrl+R", len(found), ', '.join(found)))
    name = found[0]

    # La unidad pegada a la incógnita («V_1 [m^3]») es su unidad de salida.
    pattern = re.compile(UNIT_CALL.format(name=re.escape(name)))
    wanted = dict.fromkeys(pattern.findall(left) + pattern.findall(right))
    if len(wanted) > 1:
        raise ValueError(tr("{} lleva dos unidades distintas: {}", name, ', '.join(wanted)))
    left, right = pattern.sub(name, left), pattern.sub(name, right)

    automatic = argument_start(name, left, right) if guess is None and not wanted else None
    if automatic is not None:
        guess = automatic   # estado(P=P4): P4 en bar, desde 1 bar
    if is_quantity(guess):
        unit = _si_unit(guess.dimensionality)
    else:
        unit = unknown_unit(left, right, session, name)
    start = 1.0 if guess is None else si_value(guess)
    bounds = si_bounds(limits)
    notes = [tr("despejada {}", pretty_name(name))]
    solutions = _symbolic_solutions(left, right, session, name, unit)
    if solutions is not None and bounds:
        inside = [s for s in solutions if not isinstance(s, complex)
                  and bounds[0] <= s <= bounds[1]]
        if not inside:
            raise ValueError(tr("Ninguna solución de {} está dentro de sus límites", name))
        solutions = inside
    if solutions is None:
        try:
            solutions = [_numeric_solution(left, right, session, name, unit, start, bounds)]
        except ValueError as error:
            if automatic is None:
                raise
            raise ValueError(f"{error}{_start_hint(name, automatic)}") from None
        notes.append(tr("{} (scipy, desde {} = {:g} en SI)", NUMERIC_SOLUTION, name, start))

    output = next(iter(wanted), None) or guess_unit(guess)
    results = [_with_unit(s, unit, output, left, right, session, name) for s in solutions]
    if guess is None:
        chosen = _choose(solutions)
    else:
        chosen = min(solutions, key=lambda s: abs(s - start))   # la más cercana al valor inicial
    value = results[solutions.index(chosen)]
    if len(results) > 1:
        notes.append(tr("{} soluciones: {}; se asigna {}",
                        len(results), ', '.join(short_result(r) for r in results), short_result(value)))
    return name, value, " · ".join(notes)


def guess_unit(guess) -> str | None:
    """La unidad del valor inicial (T2 ~ 300 [C] → °C), para dar la solución en ella."""
    return f"{guess.units}" if is_quantity(guess) and not guess.dimensionless else None


def _with_unit(number, unit: str, wanted: str | None, left: str, right: str,
               session: dict, name: str):
    """El número en SI con su unidad: la pedida, la de una magnitud de la línea o la SI."""
    if not unit and wanted is None:
        return number
    q = registry().Quantity(number, unit or "dimensionless")
    if wanted is not None:
        try:
            return with_unit(q, wanted)
        except Exception:
            raise ValueError(tr("{} sale en {} y [{}] no es compatible",
                                name, _unit_text(unit), wanted)) from None
    for candidate in _line_units(left, right, session):
        if registry().Quantity(1, candidate).dimensionality == q.dimensionality:
            return q.to(candidate)
    return q.to_preferred(_preferred())


# --- Sistemas de ecuaciones (v0.7) ---
#
# Como en EES: las ecuaciones van en cualquier orden. Se ve qué incógnitas
# aparece en cada una, se separan en bloques mínimos (los que hay que resolver
# a la vez) y se resuelven en orden: un bloque de una ecuación se despeja como
# arriba; uno mayor, con scipy.optimize. Por dentro, el resolvedor trabaja con
# floats en SI y les pone su unidad antes de evaluar cada ecuación, porque
# funciones como estado(P=P2) necesitan la magnitud con unidad.

def _message(error: Exception) -> str:
    """El texto de un error, con los de unidades de Pint en español."""
    # Pint no siempre da las dimensiones (2 [m] + 3): entonces, las unidades del error.
    if type(error).__name__ == "DimensionalityError" and error.dim1 and error.dim2:
        return tr("las unidades no cuadran: {} frente a {}",
                _unit_text(_si_unit(error.dim1)), _unit_text(_si_unit(error.dim2)))
    return error_text(error)


def line_error(line: int, message: str) -> ValueError:
    """Un error que dice en qué línea está: error.line = 7."""
    error = ValueError(tr("Línea {}: {}", line, message))
    error.line = line
    return error


def _bare_name(code: str) -> str | None:
    """El nombre si el lado es solo un nombre («h2»); si no, None."""
    code = code.strip()
    return code if re.fullmatch(r"[A-Za-z_]\w*", code) else None


def _equation_names(left: str, right: str) -> list[str]:
    return list(dict.fromkeys(names_in(left) + names_in(right)))


def system_unknowns(equations: list[tuple[int, str, str]], known: dict) -> list[str]:
    """Incógnitas del sistema: nombres sin valor, en el orden en que aparecen.

    Un nombre del evaluador (g, R...) es incógnita si alguna línea lo asigna: «g = 9.8».
    Las matrices pueden venir sin traducir («Y = [1 2; 3 4]»), como en solve_system.
    """
    equations = [(line, matrices(left), matrices(right)) for line, left, right in equations]
    targets = {_bare_name(left) for _, left, _ in equations} - {None}
    fixed = reserved_names() - SYMBOLS
    found = []
    for line, left, right in equations:
        try:
            names = _equation_names(left, right)
        except ValueError as error:
            raise line_error(line, str(error)) from None
        found += [n for n in names if n not in known and (n not in fixed or n in targets)]
    return list(dict.fromkeys(found))


def _matching(uses: list[list[int]], columns: int):
    """Empareja cada fila con una columna distinta: array fila → columna (−1 si no hay)."""
    import numpy as np
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import maximum_bipartite_matching

    rows = [i for i, cols in enumerate(uses) for _ in cols]
    cols = [k for ks in uses for k in ks]
    incidence = csr_matrix((np.ones(len(rows), dtype=np.int8), (rows, cols)),
                           shape=(len(uses), columns))
    return maximum_bipartite_matching(incidence, perm_type="column")


def _definitions(equations, unknowns: list[str], guesses) -> dict[str, int]:
    """Incógnitas que define una sola línea «v = expr» (sin v en expr): {v: su ecuación}."""
    lefts = [_bare_name(left) for _, left, _ in equations]
    return {target: i for i, (target, (_, _, right)) in enumerate(zip(lefts, equations))
            if target in unknowns and target not in guesses and lefts.count(target) == 1
            and target not in names_in(right)}


def _match_with_definitions(uses, definitions, index):
    """Cada definición con su variable; las demás ecuaciones ven lo que hay dentro de ellas.

    Así «e = estado(..., T=T2)» y «e.h = 3000 [kJ/kg]» quedan en el mismo bloque y
    T2 se itera, en lugar de pedirle a «e.h = ...» que calcule el estado e.
    """
    defined = {index[v]: i for v, i in definitions.items()}

    def inside(k, seen):   # incógnitas no definidas de las que depende la incógnita k
        if k not in defined:
            return {k}
        if k in seen:
            return set()
        seen.add(k)
        return set().union(*[inside(j, seen) for j in uses[defined[k]] if j != k], set())

    rows = [i for i in range(len(uses)) if i not in defined.values()]
    free = [k for k in range(len(index)) if k not in defined]
    position = {k: p for p, k in enumerate(free)}
    expanded = [sorted({position[j] for k in uses[i] for j in inside(k, set())}) for i in rows]
    partial = _matching(expanded, len(free))
    if len(rows) != len(free) or any(p < 0 for p in partial):
        return None
    match = [-1] * len(uses)
    for k, i in defined.items():
        match[i] = k
    for i, p in zip(rows, partial):
        match[i] = free[p]
    return match


def blocks(equations: list[tuple[int, str, str]], unknowns: list[str],
           guesses=()) -> list[tuple]:
    """Bloques mínimos en orden de resolución: [(índices de ecuaciones, incógnitas)].

    Se empareja cada ecuación con una incógnita (maximum_bipartite_matching). Si
    sobra o falta alguna, el sistema no se puede resolver. Luego, las ecuaciones
    que dependen unas de otras en ciclo forman un bloque (connected_components).
    """
    import numpy as np
    from graphlib import TopologicalSorter
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components

    index = {name: k for k, name in enumerate(unknowns)}
    uses = [[index[n] for n in _equation_names(left, right) if n in index]
            for _, left, right in equations]
    match = _match_with_definitions(uses, _definitions(equations, unknowns, guesses), index)
    if match is None:
        match = _matching(uses, len(unknowns))

    extra = [equations[i][0] for i in range(len(equations)) if match[i] < 0]
    used = {int(k) for k in match if k >= 0}
    missing = [name for k, name in enumerate(unknowns) if k not in used]
    problems = []
    if extra:
        problems.append(tr("sobran ecuaciones (líneas {})", ', '.join(map(str, extra))))
    if missing:
        problems.append(tr("faltan ecuaciones para {}", ', '.join(missing)))
    if problems:
        n, m = len(equations), len(unknowns)
        found = tr("1 ecuación") if n == 1 else tr("{} ecuaciones", n)
        wanted = tr("1 incógnita") if m == 1 else tr("{} incógnitas", m)
        raise ValueError(tr("{} y {}: {}", found, wanted, "; ".join(problems)))

    owner = {int(k): i for i, k in enumerate(match)}   # incógnita → su ecuación
    edges = [(i, owner[k]) for i, ks in enumerate(uses) for k in ks if owner[k] != i]
    graph = csr_matrix((np.ones(len(edges), dtype=np.int8),
                        ([a for a, _ in edges], [b for _, b in edges])),
                       shape=(len(equations), len(equations)))
    _, labels = connected_components(graph, directed=True, connection="strong")

    needs = {int(label): set() for label in labels}
    for a, b in edges:
        if labels[a] != labels[b]:
            needs[int(labels[a])].add(int(labels[b]))
    result = []
    for label in TopologicalSorter(needs).static_order():
        members = [i for i in range(len(equations)) if labels[i] == label]
        result.append((members, [unknowns[int(match[i])] for i in members]))
    return result


def _substitute(code: str, definitions: dict[str, str]) -> str:
    """Cambia cada nombre definido por su expresión entre paréntesis."""
    tree = ast.parse(code.replace("^", "**"), mode="eval")
    to_spanish(tree)    # que una variable «state» no sustituya a la función state(...)
    for node in ast.walk(tree):
        for field, child in ast.iter_fields(node):
            if isinstance(child, ast.Name) and child.id in definitions:
                setattr(node, field, ast.parse(definitions[child.id], mode="eval").body)
            elif isinstance(child, list):
                for k, item in enumerate(child):
                    if isinstance(item, ast.Name) and item.id in definitions:
                        child[k] = ast.parse(definitions[item.id], mode="eval").body
    if isinstance(tree.body, ast.Name) and tree.body.id in definitions:
        return definitions[tree.body.id]
    return ast.unparse(tree)


def _split_definitions(block: list[tuple[int, str, str]], names: list[str], guesses: dict):
    """Separa las definiciones «v = expr» (se calculan) de las ecuaciones que hay que iterar.

    Devuelve (definiciones {v: (línea, expr)} en orden de cálculo, ecuaciones restantes).
    """
    from graphlib import CycleError, TopologicalSorter

    definitions, rest = {}, []
    for line, left, right in block:
        target = _bare_name(left)
        if (target in names and target not in definitions and target not in guesses
                and target not in names_in(right)):
            definitions[target] = (line, right)
        else:
            rest.append((line, left, right))
    while True:   # si las definiciones forman un ciclo, una de ellas se itera
        needs = {v: {n for n in names_in(expr) if n in definitions}
                 for v, (_, expr) in definitions.items()}
        try:
            order = list(TopologicalSorter(needs).static_order())
            break
        except CycleError as error:
            name = error.args[1][0]
            line, expr = definitions.pop(name)
            rest.append((line, name, expr))
    return {v: definitions[v] for v in order}, rest


PROBE = "sx_probe"   # nombre de prueba para deducir la unidad común de varias incógnitas


def _block_units(rest, torn, known, guesses, wanted) -> dict[str, str]:
    """Unidad SI de cada incógnita iterada: la pegada, la del valor inicial o la deducida."""
    units = {}
    for name in torn:
        if name in wanted:
            units[name] = _si_unit(registry().Quantity(1, wanted[name]).dimensionality)
        elif is_quantity(guesses.get(name)):
            units[name] = _si_unit(guesses[name].dimensionality)
    progress = True
    while progress:   # cada ecuación con una sola unidad por saber la deduce
        progress = False
        for _, left, right in rest:
            pending = [n for n in _equation_names(left, right) if n in torn and n not in units]
            if len(pending) != 1:
                continue
            trial = dict(known)
            trial.update({n: _unknown(_start(n, guesses), units[n])
                          for n in torn if n in units})
            try:
                units[pending[0]] = unknown_unit(left, right, trial, pending[0])
                progress = True
            except ValueError:
                pass
        if not progress:   # todas con dos o más por saber: se prueban juntas, como una sola
            for _, left, right in rest:
                pending = [n for n in _equation_names(left, right) if n in torn and n not in units]
                if not pending:
                    continue
                together = {n: PROBE for n in pending}
                trial = dict(known)
                trial.update({n: _unknown(_start(n, guesses), units[n])
                              for n in torn if n in units})
                try:
                    unit = unknown_unit(_substitute(left, together), _substitute(right, together),
                                        trial, PROBE)
                except ValueError:
                    continue
                units.update({n: unit for n in pending})
                progress = True
                break
    return units


def _start(name: str, guesses: dict):
    """Valor inicial en SI (1 si no hay)."""
    return si_value(guesses[name]) if name in guesses else 1.0


def _solve_block(block, names, known, guesses, limits, wanted) -> tuple[dict, str]:
    """Resuelve un bloque de varias ecuaciones. Devuelve ({nombre: valor}, método)."""
    import numpy as np
    from scipy.optimize import least_squares, root

    definitions, rest = _split_definitions(block, names, guesses)
    expanded = {}
    for name, (_, expr) in definitions.items():
        expanded[name] = f"({_substitute(expr, expanded)})"
    rest = [(line, _substitute(left, expanded), _substitute(right, expanded))
            for line, left, right in rest]
    torn = [n for n in names if n not in definitions]
    units = _block_units(rest, torn, known, guesses, wanted)
    # Las que siguen sin unidad y son un argumento (estado(P=P4)) toman la de la función.
    sides = [side for _, left, right in rest for side in (left, right)]
    starts = {n: argument_start(n, *sides) for n in torn if n not in units}
    starts = {n: start for n, start in starts.items() if start is not None}
    if starts:
        guesses = guesses | starts
        units = _block_units(rest, torn, known, guesses, wanted)
    lines = ", ".join(str(line) for line, *_ in block)
    nameless = [n for n in torn if n not in units]
    for name in nameless:
        units[name] = ""

    def values_at(z, complex_mode):
        values = dict(known)
        for k, name in enumerate(torn):
            number = complex(z[2 * k], z[2 * k + 1]) if complex_mode else float(z[k])
            values[name] = _unknown(number, units[name])
        return values

    # Punto inicial: unidades y si el bloque es complejo, antes de iterar.
    start = [_start(n, guesses) for n in torn]
    complex_mode = any(isinstance(v, complex) for v in start)
    z0 = (np.array([c for v in start for c in (complex(v).real, complex(v).imag)])
          if complex_mode else np.array(start, dtype=float))
    values = values_at(z0, complex_mode)
    scales = []
    for line, left, right in rest:
        try:
            l_value, r_value = _both(left, right, values)
        except Exception as error:
            hint = (tr(". Da un valor inicial con su unidad, por ejemplo {} ~ 300 [C]",
                       nameless[0])
                    if nameless else "".join(_start_hint(n, s) for n, s in list(starts.items())[:1]))
            raise line_error(line, tr("no se puede evaluar en el punto inicial: {}{}",
                                      _message(error), hint)) from None
        if _dims(l_value) != _dims(r_value):
            if nameless:
                raise line_error(line, tr("no se puede deducir la unidad de {}: pégasela ({} "
                                          "[m]) o dale un valor inicial con unidad ({} ~ 1 [m])",
                                          ', '.join(nameless), nameless[0], nameless[0]))
            raise line_error(line, tr("las unidades no cuadran: el lado izquierdo da {} y el "
                                      "derecho {}",
                                      _unit_text(_si_unit(_dims(l_value))), _unit_text(_si_unit(_dims(r_value)))))
        sides = [si_value(l_value), si_value(r_value)]
        complex_mode = complex_mode or any(isinstance(v, complex) and v.imag for v in sides)
        scales.append(max(1e-12, *(abs(complex(v)) for v in sides)) if any(sides) else 1.0)
    if complex_mode and z0.size == len(torn):
        z0 = np.array([c for v in start for c in (complex(v).real, complex(v).imag)])

    def residuals(z):
        values = values_at(z, complex_mode)
        out = []
        for (_, left, right), scale in zip(rest, scales):
            try:
                diff = complex(si_value(evaluate(left, dict(values)) - evaluate(right, dict(values))))
            except Exception:
                diff = complex(1e10 * scale)   # fuera del dominio (CoolProp...): lejos de 0
            out += [diff.real / scale, diff.imag / scale] if complex_mode else [diff.real / scale]
        return np.array(out)

    bounds = [si_bounds(limits.get(n)) or (-np.inf, np.inf) for n in torn]
    method = "scipy root"
    if any(b != (-np.inf, np.inf) for b in bounds) and not complex_mode:
        low, high = [b[0] for b in bounds], [b[1] for b in bounds]
        z0 = np.array([_inside(v, lo, hi) for v, lo, hi in zip(z0, low, high)])
        z = least_squares(residuals, z0, bounds=(low, high), xtol=1e-15, ftol=1e-15).x
        method = tr("scipy least_squares, con límites")
        # least_squares se para cerca de la raíz; root la afina si no se sale de los límites.
        polished = root(residuals, z, method="hybr", options={"xtol": 1e-13}).x
        if (np.all((polished >= low) & (polished <= high))
                and np.max(np.abs(residuals(polished))) < np.max(np.abs(residuals(z)))):
            z = polished
    else:
        z = root(residuals, z0, method="hybr", options={"xtol": 1e-13}).x
        if np.max(np.abs(residuals(z))) > TOLERANCE:
            z = least_squares(residuals, z0, xtol=1e-15, ftol=1e-15).x
    worst = float(np.max(np.abs(residuals(z))))
    if not worst <= TOLERANCE:
        raise ValueError(tr("El bloque {{{}}} (líneas {}) no converge (residuo {:.2g}). Prueba "
                            "con valores iniciales: {} ~ …",
                            ', '.join(names), lines, worst, torn[0]))

    values = values_at(z, complex_mode)
    found = {}
    for name in torn:
        number = values[name].to_base_units().magnitude if is_quantity(values[name]) \
            else values[name]
        if complex_mode and abs(complex(number).imag) <= 1e-12 * max(1, abs(number)):
            number = complex(number).real
        line, left, right = next((eq for eq in rest if name in _equation_names(*eq[1:])),
                                 rest[0])
        found[name] = _with_unit(number, units[name],
                                 wanted.get(name) or guess_unit(guesses.get(name)),
                                 left, right, values, name)
        values[name] = found[name]
    for name, (_, expr) in definitions.items():
        found[name] = values[name] = evaluate(expr, dict(values))
    return found, method + (tr(" · complejo") if complex_mode else "")


def solve_system(equations: list[tuple[int, str, str]], known: dict | None = None,
                 guesses: dict | None = None, limits: dict | None = None) -> SimpleNamespace:
    """Resuelve un sistema de ecuaciones escritas en cualquier orden.

    equations: [(línea, izquierda, derecha)] con los corchetes ya traducidos a unidad(...).
    known: valores que ya se saben. guesses: {nombre: valor inicial}.
    limits: {nombre: (bajo, alto)}, con None donde no hay límite.

    Devuelve values {nombre: valor}, solved {línea: nombre que resuelve},
    blocks [(nombres, líneas, método)] en orden y residuals [(línea, residuo relativo)].
    Si algo falla, ValueError; con error.line si se sabe la línea.
    """
    known, guesses, limits = dict(known or {}), dict(guesses or {}), dict(limits or {})
    equations = [(line, matrices(left), matrices(right)) for line, left, right in equations]

    # La unidad pegada a una incógnita («V_1 [m^3]») es su unidad de salida.
    unknowns = system_unknowns(equations, known)
    wanted = {}
    cleaned = []
    for line, left, right in equations:
        for name in _equation_names(left, right):
            pattern = re.compile(UNIT_CALL.format(name=re.escape(name)))
            units = pattern.findall(left) + pattern.findall(right)
            if units and name in unknowns:
                if wanted.setdefault(name, units[0]) != units[0] or len(set(units)) > 1:
                    raise line_error(line, tr("{} lleva dos unidades distintas", name))
                left, right = pattern.sub(name, left), pattern.sub(name, right)
        cleaned.append((line, left, right))
    original, equations = equations, cleaned

    for name in list(guesses) + list(limits):
        if name not in unknowns:
            raise ValueError(tr("{} tiene valor inicial o límites, pero no es una incógnita",
                                name))

    session = dict(known)
    solved, report = {}, []
    direct = {}   # {línea: (nombre, expresión, unidad)} de las directas con unidad
    for members, names in blocks(equations, unknowns, guesses):
        block = [equations[i] for i in members]
        if len(block) == 1:
            line, left, right = block[0]
            name = names[0]
            try:
                if _bare_name(left) == name and name not in names_in(right):
                    expr, method = right, DIRECT
                elif _bare_name(right) == name and name not in names_in(left):
                    expr, method = left, DIRECT
                else:
                    _, value, note = solve_equation(*original[members[0]][1:], session,
                                                    guesses.get(name), limits.get(name))
                    method = NUMERIC if NUMERIC_SOLUTION in note else SOLVED_FOR
                if method == DIRECT:
                    value = evaluate(expr, dict(session))
                    if name in wanted:
                        value = with_unit(value, wanted[name])
                        direct[line] = (name, expr, wanted[name])
            except Exception as error:
                if getattr(error, "line", None):
                    raise
                raise line_error(line, _message(error)) from None
            found = {name: value}
        else:
            try:
                found, method = _solve_block(block, names, session, guesses, limits, wanted)
            except ValueError:
                raise
            except Exception as error:
                raise ValueError(tr("Bloque {{{}}}: {}", ', '.join(names), error)) from None
        session.update(found)
        for (line, *_), name in zip(block, names):
            solved[line] = name
        report.append((names, [line for line, *_ in block], method))

    residuals = []
    for line, left, right in equations:
        try:
            if line in direct:   # phi [deg] = 30: el 30 son grados, como al resolver
                name, expr, unit = direct[line]
                residual = _relative_difference(
                    session[name], with_unit(evaluate(expr, dict(session)), unit))
            else:
                residual = relative_residual(left, right, session)
            residuals.append((line, residual))
        except Exception:
            pass   # lados que no son números (un estado, una matriz...): no hay residuo
    values = {name: session[name] for name in unknowns}
    return SimpleNamespace(values=values, solved=solved, blocks=report, residuals=residuals)
