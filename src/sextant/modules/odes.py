"""Ecuaciones diferenciales ordinarias: dsolve de SymPy y los métodos numéricos de clase.

solve_ode() resuelve de forma exacta una EDO escrita como en clase: "y'' + 4*y = 0".

Los métodos numéricos (Euler explícito e implícito, Heun, punto medio y RK4) se
hacen a mano a propósito (principio 2 de CLAUDE.md): el objetivo es ver la tabla de
pasos. Resuelven y' = f(x, y) con y(x0) = y0 y comparan cada paso con solve_ivp y,
si dsolve la encuentra, con la solución exacta.

f es una expresión de SymPy en x e y ("x + y", "-50*y"). En lugar de x se puede
usar otra variable independiente (t, por ejemplo) si es la única que aparece.
SymPy y SciPy se importan en diferido.
"""

import math
import re
from types import SimpleNamespace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sympy import Expr

TAB_NAME = "EDOs"
TAB_ORDER = 60

# Métodos de dsolve que dan una solución cerrada y no tardan. Los demás
# (series de potencias, grupos de Lie...) se saltan: la tabla compara con solve_ivp.
FAST_HINTS = ("separable", "1st_linear", "Bernoulli", "1st_exact", "1st_homogeneous_coeff_best")


# --- Solución exacta (dsolve) ---

def _parse(text: str, var, y):
    """Texto de clase → expresión de SymPy: y'' es la derivada segunda de y(var)."""
    from sympy.parsing.sympy_parser import parse_expr

    if "__" in text or "import" in text:
        raise ValueError("Expresión no permitida")
    names = {"y": y(var), var.name: var}
    for order in (3, 2, 1):   # de más a menos comillas, para que y'' no se lea como y' + '
        name = f"Dy{order}"
        text = text.replace("y" + "'" * order, name)
        names[name] = y(var).diff(var, order)
    try:
        return parse_expr(text.replace("^", "**"), local_dict=names)
    except (SyntaxError, TypeError, ValueError) as error:
        raise ValueError(f"No se entiende «{text}»: {error}") from None


def _conditions(text: str, var, y) -> dict:
    """ "y(0)=1, y'(0)=0" → {y(0): 1, y'(0): 0} en el formato de dsolve."""
    import sympy as sp

    conditions = {}
    for item in filter(None, (part.strip() for part in text.split(","))):
        match = re.fullmatch(r"y('*)\s*\((.+)\)\s*=\s*(.+)", item)
        if not match:
            raise ValueError(f"Condición no válida: «{item}». Escribe, por ejemplo, y(0)=1 o y'(0)=0")
        order, point, value = len(match[1]), sp.sympify(match[2]), sp.sympify(match[3])
        key = y(point) if order == 0 else y(var).diff(var, order).subs(var, point)
        conditions[key] = value
    return conditions


def solve_ode(eq: str, ics: str = "") -> "Expr":
    """Solución exacta con dsolve: "y'' + 4*y = 0", condiciones "y(0)=1, y'(0)=0" """
    import sympy as sp

    # La variable independiente es x, o t si aparece t y no x.
    var = sp.Symbol("t" if re.search(r"\bt\b", eq) and not re.search(r"\bx\b", eq) else "x")
    y = sp.Function("y")
    left, equals, right = eq.partition("=")
    equation = sp.Eq(_parse(left, var, y), _parse(right, var, y) if equals else 0)
    try:
        return sp.dsolve(equation, y(var), ics=_conditions(ics, var, y) or None)
    except NotImplementedError:
        raise ValueError("SymPy no sabe resolver esta EDO de forma exacta: "
                         "prueba con un método numérico") from None


# --- Métodos numéricos con tabla de pasos ---

def _variables(f: "Expr"):
    """(x, y) de f: y es siempre y; la independiente es la otra variable (x si no hay)."""
    import sympy as sp

    y = sp.Symbol("y")
    others = f.free_symbols - {y}
    if len(others) > 1:
        names = ", ".join(sorted(str(s) for s in others))
        raise ValueError(f"f solo puede depender de y y de una variable más (aparecen {names})")
    return (others.pop() if others else sp.Symbol("x")), y


def _exact(f: "Expr", x, y, x0: float, y0: float):
    """Solución exacta y(x) de y' = f con y(x0) = y0, o None si dsolve no la da rápido."""
    import sympy as sp

    Y = sp.Function("Y")
    equation = sp.Eq(Y(x).diff(x), f.subs(y, Y(x)))
    try:
        hints = [h for h in sp.classify_ode(equation, Y(x)) if h in FAST_HINTS]
        if not hints:
            return None
        # Con x0 e y0 exactos (0.1 → 1/10) la solución sale como exp(x) y no como 1.0*exp(x).
        ics = {Y(sp.nsimplify(x0)): sp.nsimplify(y0)}
        solution = sp.dsolve(equation, Y(x), ics=ics, hint=hints[0])
    except Exception:   # dsolve falla de muchas formas; sin exacta se compara con solve_ivp
        return None
    if isinstance(solution, list) or solution.rhs.has(Y):
        return None
    return solution.rhs


def _steps(x0: float, h: float, xf: float) -> int:
    """Número de pasos de x0 a xf con paso h (tiene que salir entero)."""
    if h <= 0 or xf <= x0:
        raise ValueError("Hace falta h > 0 y xf > x0")
    n = round((xf - x0) / h)
    if n < 1 or not math.isclose(x0 + n * h, xf, rel_tol=1e-9, abs_tol=1e-12):
        raise ValueError(f"El paso h = {h} no divide [{x0}, {xf}] en partes iguales")
    return n


def _ivp(function, xs: list[float], y0: float) -> list[float] | None:
    """Valores de referencia de solve_ivp en los mismos xₙ (None si no converge)."""
    from scipy.integrate import solve_ivp

    result = solve_ivp(lambda t, Y: [function(t, Y[0])], (xs[0], xs[-1]), [y0],
                       method="LSODA", t_eval=xs, rtol=1e-10, atol=1e-12)
    return result.y[0].tolist() if result.success else None


def _march(name: str, k_names: list[str], step, f, x0, y0, h, xf) -> SimpleNamespace:
    """Avanza paso a paso con step(x, y) → (y siguiente, k's) y monta la tabla."""
    import sympy as sp

    f = sp.sympify(f)
    x, y = _variables(f)
    n = _steps(float(x0), float(h), float(xf))
    x0, y0, h = float(x0), float(y0), float(h)
    lam = sp.lambdify((x, y), f, modules=["scipy", "numpy"])

    def function(a, b):
        return float(lam(a, b))

    xs, ys, ks = [x0], [y0], []
    for i in range(n):
        y_next, k = step(function, xs[i], ys[i], h, i)
        ks.append(k)
        xs.append(x0 + (i + 1) * h)
        ys.append(y_next)
    ks.append(())   # el último punto no tiene k: no hay paso siguiente

    exact = _exact(f, x, y, x0, y0)
    exact_values = None
    if exact is not None:
        exact_fn = sp.lambdify(x, exact, modules=["scipy", "numpy"])
        exact_values = [float(exact_fn(v)) for v in xs]
    ivp_values = _ivp(function, xs, y0)
    reference = exact_values or ivp_values
    errors = None if reference is None else [a - b for a, b in zip(ys, reference)]

    rows = [(i, xs[i], ys[i], ks[i],
             None if ivp_values is None else ivp_values[i],
             None if exact_values is None else exact_values[i],
             None if errors is None else errors[i]) for i in range(n + 1)]
    return SimpleNamespace(
        method=name, f=f, x=x, x0=x0, y0=y0, h=h, n=n, k_names=k_names, rows=rows,
        exact=exact, error_against="exacta" if exact_values else "solve_ivp" if ivp_values else None,
    )


def _explicit_euler_step(f, x, y, h, i):
    k1 = f(x, y)
    return y + h * k1, (k1,)


def _implicit_euler_step(f, x, y, h, i):
    """yₙ₊₁ = yₙ + h·f(xₙ₊₁, yₙ₊₁): se resuelve con fsolve desde el valor de Euler explícito."""
    from scipy.optimize import fsolve

    guess = y + h * f(x, y)
    solution, _, ier, message = fsolve(lambda Y: Y[0] - y - h * f(x + h, Y[0]), [guess],
                                          full_output=True)
    if ier != 1:
        raise ValueError(f"Euler implícito no converge en el paso {i + 1}: {message}")
    return float(solution[0]), ()


def _heun_step(f, x, y, h, i):
    k1 = f(x, y)
    k2 = f(x + h, y + h * k1)
    return y + h / 2 * (k1 + k2), (k1, k2)


def _midpoint_step(f, x, y, h, i):
    k1 = f(x, y)
    k2 = f(x + h / 2, y + h / 2 * k1)
    return y + h * k2, (k1, k2)


def _rk4_step(f, x, y, h, i):
    k1 = f(x, y)
    k2 = f(x + h / 2, y + h / 2 * k1)
    k3 = f(x + h / 2, y + h / 2 * k2)
    k4 = f(x + h, y + h * k3)
    return y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4), (k1, k2, k3, k4)


def explicit_euler(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Euler explícito: yₙ₊₁ = yₙ + h·f(xₙ, yₙ), con su tabla de pasos"""
    return _march("Euler explícito", ["k₁"], _explicit_euler_step, f, x0, y0, h, xf)


def implicit_euler(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Euler implícito: yₙ₊₁ = yₙ + h·f(xₙ₊₁, yₙ₊₁), resuelto en cada paso"""
    return _march("Euler implícito", [], _implicit_euler_step, f, x0, y0, h, xf)


def heun(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Heun: media de las pendientes al principio y al final del paso"""
    return _march("Heun", ["k₁", "k₂"], _heun_step, f, x0, y0, h, xf)


def midpoint(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Punto medio (RK2): pendiente en la mitad del paso"""
    return _march("Punto medio", ["k₁", "k₂"], _midpoint_step, f, x0, y0, h, xf)


def rk4(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Runge-Kutta de orden 4, con k₁…k₄ en cada paso"""
    return _march("RK4", ["k₁", "k₂", "k₃", "k₄"], _rk4_step, f, x0, y0, h, xf)
