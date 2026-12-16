"""Resolvedor de la Hoja: despeja la única incógnita de una ecuación.

`P_1 * V_1 = W_12` con P_1 y W_12 conocidas define V_1. Los pasos:

1. Las incógnitas son los nombres sin valor (ni en la hoja ni en el evaluador).
   Tiene que haber exactamente una; los sistemas llegarán en la v0.7.
2. La unidad de la incógnita sale del análisis dimensional con Pint, probando
   valores de prueba. Si ninguna unidad hace compatibles los dos lados, error.
3. Se resuelve el residuo (izquierda − derecha) pasado a SI y sin unidades:
   primero sympy.solve y, si no hay solución analítica, scipy.optimize. Las
   variables conservan sus unidades hasta el final, así que una función como
   estado(P=P1) recibe la presión con su unidad y no un número ambiguo.

Funciones puras: la Hoja (sheet.py) traduce los corchetes y llama a solve_equation.
"""

import ast
import re

from sextant.evaluator import evaluate, reserved_names
from sextant.format import is_quantity, short_result
from sextant.modules.units import registry, with_unit

# x y z t s son símbolos del evaluador, pero en una ecuación cuentan como incógnitas.
SYMBOLS = {"x", "y", "z", "t", "s"}

# Unidad SI de cada dimensión base de Pint.
SI_BASE = {"[length]": "m", "[mass]": "kg", "[time]": "s", "[temperature]": "K",
           "[current]": "A", "[substance]": "mol", "[luminosity]": "cd"}

# Unidad de la incógnita pegada a ella: «V_1 [m^3]», que la Hoja traduce a unidad(V_1, 'm^3').
UNIT_CALL = r"unidad\(\s*{name}\s*,\s*'([^']*)'\s*\)"
LITERAL_UNIT = re.compile(r"unidad\([^()]*,\s*'([^']*)'\s*\)")


# --- Separar la ecuación y buscar las incógnitas ---

def split_equation(code: str) -> tuple[str, str] | None:
    """'P_1 * V_1 = W_12' → ('P_1 * V_1', 'W_12'). None si no hay un «=» suelto.

    No cuentan ==, <=, >= ni !=, ni los = de dentro de paréntesis (agua(P=10)),
    corchetes o textos entre comillas simples.
    """
    depth, quote = 0, False
    for i, char in enumerate(code):
        if char == "'":
            quote = not quote
        elif quote:
            continue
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
        tree = ast.parse(code.replace("^", "**"), mode="eval")
    except SyntaxError:
        raise ValueError("Sintaxis no válida") from None
    nodes = sorted((n for n in ast.walk(tree) if isinstance(n, ast.Name)),
                   key=lambda n: (n.lineno, n.col_offset))
    return list(dict.fromkeys(n.id for n in nodes))


def unknowns(code: str, session: dict) -> list[str]:
    """Nombres de la expresión que aún no tienen valor."""
    fixed = reserved_names() - SYMBOLS
    return [n for n in names_in(code) if n not in session and n not in fixed]


# --- Unidades ---

def _dims(value):
    """Dimensiones de un valor (vacías si no es una magnitud de Pint)."""
    return value.dimensionality if is_quantity(value) else registry().Quantity(1).dimensionality


def _si_unit(dims) -> str:
    """Dimensiones → unidad SI: [length]**3 → 'm**3'. Vacía si es adimensional."""
    return "*".join(f"{SI_BASE[d]}**{e:g}" for d, e in dict(dims).items())


def _unit_text(unit: str) -> str:
    """Una unidad como se lee en clase: J en vez de kg·m²/s²."""
    if not unit:
        return "adimensional"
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
    """Unidad SI de la incógnita que hace compatibles los dos lados ('' si es adimensional)."""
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
            raise ValueError(f"No se pudo despejar {name}: {failures[-1]}. Si {name} va dentro "
                             "de una función (estado, aire...), eso llegará en la v0.7")
        raise ValueError("Las unidades de la ecuación no son compatibles")
    unit, l_value, r_value = tried[-1]
    where = f" (con {name} en {_unit_text(unit)})" if unit else ""
    raise ValueError(
        f"Las unidades no cuadran{where}: el lado izquierdo da "
        f"{_unit_text(_si_unit(_dims(l_value)))} y el derecho {_unit_text(_si_unit(_dims(r_value)))}")


# --- Resolver ---

def _unknown(value, unit: str):
    """El valor de prueba de la incógnita, con su unidad si la tiene."""
    return registry().Quantity(value, unit) if unit else value


def _residual(left: str, right: str, session: dict, name: str, value):
    """Lado izquierdo menos lado derecho, en SI y sin unidades, con la incógnita valiendo `value`."""
    values = dict(session)
    values[name] = value
    difference = evaluate(left, dict(values)) - evaluate(right, dict(values))
    return difference.to_base_units().magnitude if is_quantity(difference) else difference


def _symbolic_solutions(left: str, right: str, session: dict, name: str,
                        unit: str) -> list | None:
    """Soluciones (en SI) de sympy.solve como números; None si no hay solución analítica."""
    import sympy as sp

    symbol = sp.Symbol(name)
    try:
        expr = sp.sympify(_residual(left, right, session, name, _unknown(symbol, unit)))
        if symbol not in expr.free_symbols:
            raise ValueError(f"{name} desaparece al despejar: la ecuación no depende de {name}")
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


def _numeric_solution(left: str, right: str, session: dict, name: str, unit: str) -> float:
    """Raíz (en SI) con scipy.optimize partiendo de 1."""
    from scipy.optimize import fsolve

    def f(v):
        value = _unknown(float(v[0]), unit)
        return [float(_real(_residual(left, right, session, name, value)))]

    try:
        root, info, ok, _ = fsolve(f, [1.0], full_output=True)
    except Exception as error:
        raise ValueError(f"No se pudo despejar {name}: {error}") from None
    if ok != 1 or abs(info["fvec"][0]) > 1e-9 * max(1.0, abs(root[0])):
        raise ValueError(f"No se encontró solución para {name} (numérica, desde {name} = 1 en SI)")
    return float(root[0])


def _real(value):
    if isinstance(value, complex):
        if abs(value.imag) > 1e-12 * max(1, abs(value)):
            raise ValueError("el resultado es complejo")
        return value.real
    return value


def _choose(solutions: list):
    """La primera solución real positiva; si no hay, la primera real; si no, la primera."""
    real = [s for s in solutions if not isinstance(s, complex)]
    positive = [s for s in real if s > 0]
    return (positive or real or solutions)[0]


def solve_equation(left: str, right: str, session: dict) -> tuple[str, object, str]:
    """Despeja la única incógnita. Devuelve (nombre, valor, nota para el usuario).

    `left` y `right` ya vienen con los corchetes traducidos a unidad(...).
    """
    found = list(dict.fromkeys(unknowns(left, session) + unknowns(right, session)))
    if not found:
        raise ValueError("0 incógnitas: todas las variables tienen valor "
                         "(para comprobar una igualdad usa ==)")
    if len(found) > 1:
        raise ValueError(f"{len(found)} incógnitas ({', '.join(found)}): "
                         "resolver sistemas llegará en la v0.7")
    name = found[0]

    # La unidad pegada a la incógnita («V_1 [m^3]») es su unidad de salida.
    pattern = re.compile(UNIT_CALL.format(name=re.escape(name)))
    wanted = dict.fromkeys(pattern.findall(left) + pattern.findall(right))
    if len(wanted) > 1:
        raise ValueError(f"{name} lleva dos unidades distintas: {', '.join(wanted)}")
    left, right = pattern.sub(name, left), pattern.sub(name, right)

    unit = unknown_unit(left, right, session, name)
    notes = [f"despejada {name}"]
    solutions = _symbolic_solutions(left, right, session, name, unit)
    if solutions is None:
        solutions = [_numeric_solution(left, right, session, name, unit)]
        notes.append(f"solución numérica (scipy, desde {name} = 1 en SI)")

    results = [_with_unit(s, unit, next(iter(wanted), None), left, right, session, name)
               for s in solutions]
    value = results[solutions.index(_choose(solutions))]
    if len(results) > 1:
        notes.append(f"{len(results)} soluciones: {', '.join(short_result(r) for r in results)}; "
                     f"se asigna {short_result(value)}")
    return name, value, " · ".join(notes)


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
            raise ValueError(f"{name} sale en {_unit_text(unit)} y [{wanted}] "
                             "no es compatible") from None
    for candidate in _line_units(left, right, session):
        if registry().Quantity(1, candidate).dimensionality == q.dimensionality:
            return q.to(candidate)
    return q.to_preferred(_preferred())
