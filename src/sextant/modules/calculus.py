"""Cálculo: primitivas, integrales definidas e impropias, derivadas y límites con SymPy,
y las reglas de integración de clase (trapecios, Simpson 1/3 y 3/8) con su tabla.

Las funciones reciben expresiones de SymPy: en la Hoja, "x**2*sin(x)"
ya llega así porque x es un símbolo. Si no se dice la variable, se usa la única
que aparece en la expresión (o x si hay varias o ninguna).

Las reglas de integración se hacen a mano para ver la tabla de pasos. Se comparan
con scipy.integrate.quad.
SymPy y SciPy se importan en diferido.
"""

import math
from types import SimpleNamespace
from typing import TYPE_CHECKING

from sextant.i18n import tr

if TYPE_CHECKING:
    from sympy import Expr, Symbol

CATEGORY = tr("Cálculo")
CATEGORY_ORDER = 50


def _expression(f) -> "Expr":
    import sympy as sp

    return sp.sympify(f)


def _variable(f: "Expr", var) -> "Symbol":
    """La variable dada o, si no se da, la única de la expresión (x si no hay una sola)."""
    import sympy as sp

    if var is not None:
        return var
    free = list(f.free_symbols)
    return free[0] if len(free) == 1 else sp.Symbol("x")


def _bound(value):
    """Extremo o punto: inf de Python → oo de SymPy; lo demás, a SymPy."""
    import sympy as sp

    if isinstance(value, float) and math.isinf(value):
        return sp.oo if value > 0 else -sp.oo
    return sp.sympify(value)


def _numeric(f: "Expr", var: "Symbol"):
    """f como función de Python que devuelve float (para quad y las tablas)."""
    import sympy as sp

    extra = f.free_symbols - {var}
    if extra:
        names = ", ".join(sorted(str(s) for s in extra))
        raise ValueError(tr("Da un valor numérico a {}: solo puede quedar la variable {}",
                            names, var))
    function = sp.lambdify(var, f, modules=["scipy", "numpy"])
    return lambda t: float(function(t))


def _quad(function, a: float, b: float) -> tuple[float, float, bool]:
    """(valor, error estimado, si quad avisa de que puede no converger)."""
    import warnings

    from scipy.integrate import IntegrationWarning, quad

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", IntegrationWarning)
        value, error = quad(function, a, b, limit=200)
    return value, error, any(issubclass(w.category, IntegrationWarning) for w in caught)


def antiderivative(f: "Expr", var: "Symbol | None" = None) -> "Expr":
    """Primitiva ∫ f dx (sin la constante C)"""
    import sympy as sp

    f = _expression(f)
    result = sp.integrate(f, _variable(f, var))
    if result.has(sp.Integral):
        raise ValueError(tr("SymPy no encuentra una primitiva elemental; "
                            "para un valor numérico usa la integral definida"))
    return result


def definite(f: "Expr", a: float, b: float, var: "Symbol | None" = None) -> SimpleNamespace:
    """Integral definida o impropia de a a b (numérica con quad si no hay primitiva)"""
    import sympy as sp

    f = _expression(f)
    var = _variable(f, var)
    a, b = _bound(a), _bound(b)
    exact = sp.integrate(f, (var, a, b))
    result = SimpleNamespace(integrand=f, var=var, a=a, b=b, exact=None, value=None,
                             quad_error=None, warning=None)
    if not exact.has(sp.Integral):
        result.exact = exact
        if exact.is_number and exact.is_extended_real:
            result.value = float(exact)
        return result

    value, error, unsure = _quad(_numeric(f, var), float(a), float(b))
    result.value, result.quad_error = value, error
    result.warning = tr("SymPy no encuentra primitiva: resultado numérico con quad")
    if unsure:
        result.warning += tr(" (quad avisa de que puede no converger)")
    return result


def derivative(f: "Expr", var: "Symbol | None" = None, n: int = 1) -> "Expr":
    """Derivada n-ésima d^n f / dx^n"""
    import sympy as sp

    if n != int(n) or n < 1:
        raise ValueError(tr("El orden de la derivada tiene que ser un entero ≥ 1"))
    f = _expression(f)
    return sp.diff(f, _variable(f, var), int(n))


def limit_at(f: "Expr", point: float, var: "Symbol | None" = None, side: str = "+-") -> "Expr":
    """Límite de f cuando x → point (side "+" o "-" para los laterales)"""
    import sympy as sp

    if side not in ("+", "-", "+-"):
        raise ValueError(tr('El lado tiene que ser "+", "-" o "+-" (los dos)'))
    f = _expression(f)
    var = _variable(f, var)
    target = _bound(point)
    if target.is_infinite:
        return sp.limit(f, var, target)
    try:
        result = sp.limit(f, var, target, dir=side)
    except ValueError:
        result = sp.zoo
    if result is sp.zoo:  # los laterales no coinciden (1/x en 0 da ±∞)
        left, right = sp.limit(f, var, target, "-"), sp.limit(f, var, target, "+")
        left, right = (str(v).replace("oo", "∞") for v in (left, right))
        raise ValueError(tr("Los límites laterales no coinciden: {} por la izquierda y {} por "
                            'la derecha. Usa side="-" o side="+"', left, right))
    return result


# --- Reglas de integración de clase, con su tabla de pasos ---

def _samples(f, a, b, n, h) -> tuple[list[float], list[float], float, object]:
    """Puntos xᵢ, valores f(xᵢ), paso h y la función (None si se dan valores)."""
    if isinstance(f, (list, tuple)):
        if b is not None or n is not None:
            raise ValueError(tr("Con una lista de valores da solo su paso h (y a, la primera x)"))
        if h is None:
            raise ValueError(tr("Con una lista de valores hace falta su paso h"))
        if len(f) < 2:
            raise ValueError(tr("Hacen falta al menos dos valores"))
        if any(y != y for y in f):        # un nan: una celda vacía de un CSV
            raise ValueError(tr("Falta el valor {} de la lista: para integrar no puede haber huecos",
                                next(i for i, y in enumerate(f, 1) if y != y)))
        a, h = float(a), float(h)
        return [a + i * h for i in range(len(f))], [float(y) for y in f], h, None

    if b is None:
        raise ValueError(tr("Falta el extremo b"))
    a, b = float(a), float(b)
    if not (math.isfinite(a) and math.isfinite(b)) or a == b:
        raise ValueError(tr("Los extremos tienen que ser finitos y distintos"))
    if (n is None) == (h is None):
        raise ValueError(tr("Da el número de intervalos n o el paso h (uno de los dos)"))
    if n is None:
        n = round((b - a) / h)
        if n < 1 or not math.isclose(a + n * h, b, rel_tol=1e-9, abs_tol=1e-12):
            raise ValueError(tr("El paso h = {} no divide [{}, {}] en partes iguales", h, a, b))
    if n != int(n) or n < 1:
        raise ValueError(tr("El número de intervalos n tiene que ser un entero ≥ 1"))
    n = int(n)
    h = (b - a) / n
    expression = _expression(f)
    function = _numeric(expression, _variable(expression, None))
    xs = [a + i * h for i in range(n + 1)]
    return xs, [function(x) for x in xs], h, function


def _intervals_text(f, n: int) -> str:
    """«n = 5» o, con una lista, «6 valores = 5 intervalos»."""
    return tr("{} valores = {} intervalos", len(f), n) if isinstance(f, (list, tuple)) else f"n = {n}"


def _rule(name: str, factor: str, fraction: float, weights, f, a, b, n, h) -> SimpleNamespace:
    """Tabla (i, xᵢ, f(xᵢ), multiplicador, producto), resultado y comparación con quad."""
    xs, ys, h, function = _samples(f, a, b, n, h)
    n = len(xs) - 1
    multipliers = weights(n, _intervals_text(f, n))
    products = [m * y for m, y in zip(multipliers, ys)]
    total = sum(products)
    value = fraction * h * total
    reference = None if function is None else _quad(function, xs[0], xs[-1])[0]
    return SimpleNamespace(
        rule=name, n=n, h=h, factor=factor,
        rows=list(zip(range(n + 1), xs, ys, multipliers, products)),
        sum=total, value=value, reference=reference,
        error=None if reference is None else value - reference,
    )


def _trapezoid_weights(n: int, intervals: str) -> list[int]:
    return [1] + [2] * (n - 1) + [1]


def _simpson_weights(n: int, intervals: str) -> list[int]:
    if n % 2:
        raise ValueError(tr("Simpson 1/3 necesita un número par de intervalos ({})", intervals))
    return [1] + [4 if i % 2 else 2 for i in range(1, n)] + [1]


def _simpson38_weights(n: int, intervals: str) -> list[int]:
    if n % 3:
        raise ValueError(tr("Simpson 3/8 necesita un número de intervalos múltiplo de 3 ({})",
                            intervals))
    return [1] + [2 if i % 3 == 0 else 3 for i in range(1, n)] + [1]


def trapezoid(f: "Expr | list[float]", a: float = 0, b: float | None = None,
              n: int | None = None, h: float | None = None) -> SimpleNamespace:
    """Trapecios con su tabla: f con a, b y n (o h), o una lista de valores con su paso h"""
    return _rule(tr("Trapecios"), "h/2", 1 / 2, _trapezoid_weights, f, a, b, n, h)


def simpson(f: "Expr | list[float]", a: float = 0, b: float | None = None,
            n: int | None = None, h: float | None = None) -> SimpleNamespace:
    """Simpson 1/3 con su tabla (n par): f con a, b y n (o h), o valores con su paso h"""
    return _rule("Simpson 1/3", "h/3", 1 / 3, _simpson_weights, f, a, b, n, h)


def simpson38(f: "Expr | list[float]", a: float = 0, b: float | None = None,
              n: int | None = None, h: float | None = None) -> SimpleNamespace:
    """Simpson 3/8 con su tabla (n múltiplo de 3): f con a, b y n (o h), o valores con h"""
    return _rule("Simpson 3/8", "3h/8", 3 / 8, _simpson38_weights, f, a, b, n, h)
