"""Ecuaciones diferenciales ordinarias: dsolve de SymPy y los métodos numéricos de clase.

solve_ode() resuelve de forma exacta una EDO escrita como en clase: "y'' + 4*y = 0".

Los métodos numéricos (Euler explícito e implícito, Heun, punto medio y RK4) se
hacen a mano a propósito (principio 2 de CLAUDE.md): el objetivo es ver la tabla de
pasos. Resuelven y' = f(x, y) con y(x0) = y0 y comparan cada paso con solve_ivp y,
si dsolve la encuentra, con la solución exacta.

f es una expresión de SymPy en x e y ("x + y", "-50*y"). En lugar de x se puede
usar otra variable independiente (t, por ejemplo) si es la única que aparece.

Para sistemas (Euler explícito, implícito y RK4) las ecuaciones van como texto:
"y' = z, z' = -4*y", o una EDO de orden superior, "y'' + 4*y = 0", que se pasa
a sistema con y1 = y, y2 = y'. Las condiciones iniciales van en una lista.
SymPy y SciPy se importan en diferido.
"""

import math
import re
from types import SimpleNamespace
from typing import TYPE_CHECKING

from sextant.i18n import tr

if TYPE_CHECKING:
    from sympy import Expr

CATEGORY = tr("EDOs")
CATEGORY_ORDER = 60

# Métodos de dsolve que dan una solución cerrada y no tardan. Los demás
# (series de potencias, grupos de Lie...) se saltan: la tabla compara con solve_ivp.
FAST_HINTS = ("separable", "1st_linear", "Bernoulli", "1st_exact", "1st_homogeneous_coeff_best")


# --- Solución exacta (dsolve) ---

def _independent(text: str, unknowns: tuple = ()):
    """Variable independiente: x, o t si aparece t y no x (o si x es una incógnita)."""
    import sympy as sp

    uses_t = re.search(r"\bt\b", text) and not re.search(r"\bx\b", text)
    return sp.Symbol("t" if uses_t or "x" in unknowns else "x")


def _parse(text: str, var, y):
    """Texto de clase → expresión de SymPy: y'' es la derivada segunda de y(var)."""
    from sympy.parsing.sympy_parser import parse_expr

    if "__" in text or "import" in text:
        raise ValueError(tr("Expresión no permitida"))
    names = {"y": y(var), var.name: var}
    for order in (3, 2, 1):   # de más a menos comillas, para que y'' no se lea como y' + '
        name = f"Dy{order}"
        text = text.replace("y" + "'" * order, name)
        names[name] = y(var).diff(var, order)
    try:
        return parse_expr(text.replace("^", "**"), local_dict=names)
    except (SyntaxError, TypeError, ValueError) as error:
        raise ValueError(tr("No se entiende «{}»: {}", text, error)) from None


def _conditions(text: str, var, y) -> dict:
    """ "y(0)=1, y'(0)=0" → {y(0): 1, y'(0): 0} en el formato de dsolve."""
    import sympy as sp

    conditions = {}
    for item in filter(None, (part.strip() for part in text.split(","))):
        match = re.fullmatch(r"y('*)\s*\((.+)\)\s*=\s*(.+)", item)
        if not match:
            raise ValueError(tr("Condición no válida: «{}». Escribe, por ejemplo, y(0)=1 o "
                                "y'(0)=0", item))
        order, point, value = len(match[1]), sp.sympify(match[2]), sp.sympify(match[3])
        key = y(point) if order == 0 else y(var).diff(var, order).subs(var, point)
        conditions[key] = value
    return conditions


def solve_ode(eq: str, ics: str = "") -> "Expr":
    """Solución exacta con dsolve: "y'' + 4*y = 0", condiciones "y(0)=1, y'(0)=0" """
    import sympy as sp

    var = _independent(eq)
    y = sp.Function("y")
    left, equals, right = eq.partition("=")
    equation = sp.Eq(_parse(left, var, y), _parse(right, var, y) if equals else 0)
    try:
        return sp.dsolve(equation, y(var), ics=_conditions(ics, var, y) or None)
    except NotImplementedError:
        raise ValueError(tr("SymPy no sabe resolver esta EDO de forma exacta: "
                            "prueba con un método numérico")) from None


# --- Métodos numéricos con tabla de pasos ---

def _variables(f: "Expr"):
    """(x, y) de f: y es siempre y; la independiente es la otra variable (x si no hay)."""
    import sympy as sp

    y = sp.Symbol("y")
    others = f.free_symbols - {y}
    if len(others) > 1:
        names = ", ".join(sorted(str(s) for s in others))
        raise ValueError(tr("f solo puede depender de y y de una variable más (aparecen {})",
                            names))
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
        raise ValueError(tr("Hace falta h > 0 y xf > x0"))
    n = round((xf - x0) / h)
    if n < 1 or not math.isclose(x0 + n * h, xf, rel_tol=1e-9, abs_tol=1e-12):
        raise ValueError(tr("El paso h = {} no divide [{}, {}] en partes iguales", h, x0, xf))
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
        exact=exact, error_against=tr("exacta") if exact_values else "solve_ivp" if ivp_values else None,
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
        raise ValueError(tr("Euler implícito no converge en el paso {}: {}", i + 1, message))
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
    return _march(tr("Euler explícito"), ["k₁"], _explicit_euler_step, f, x0, y0, h, xf)


def implicit_euler(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Euler implícito: yₙ₊₁ = yₙ + h·f(xₙ₊₁, yₙ₊₁), resuelto en cada paso"""
    return _march(tr("Euler implícito"), [], _implicit_euler_step, f, x0, y0, h, xf)


def heun(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Heun: media de las pendientes al principio y al final del paso"""
    return _march("Heun", ["k₁", "k₂"], _heun_step, f, x0, y0, h, xf)


def midpoint(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Punto medio (RK2): pendiente en la mitad del paso"""
    return _march(tr("Punto medio"), ["k₁", "k₂"], _midpoint_step, f, x0, y0, h, xf)


def rk4(f: "Expr", x0: float, y0: float, h: float, xf: float) -> SimpleNamespace:
    """Runge-Kutta de orden 4, con k₁…k₄ en cada paso"""
    return _march("RK4", ["k₁", "k₂", "k₃", "k₄"], _rk4_step, f, x0, y0, h, xf)


# --- Sistemas de EDOs (y'' pasada a sistema) ---

def _split(text: str) -> list[str]:
    """Separa las ecuaciones por comas, ';' o saltos de línea (no las de dentro de paréntesis)."""
    parts, depth, current = [], 0, ""
    for char in text:
        depth += (char in "([") - (char in ")]")
        if depth == 0 and char in ",;\n":
            parts.append(current)
            current = ""
        else:
            current += char
    parts.append(current)
    return [part.strip() for part in parts if part.strip()]


def _parse_system(eqs: str):
    """Texto → (x, nombres, incógnitas, [f₁, f₂…], cambio de variable o "").

    "y' = z, z' = -4*y" es un sistema; "y'' + 4*y = 0" se pasa a sistema con
    y1 = y, y2 = y'.
    """
    import sympy as sp
    from sympy.parsing.sympy_parser import parse_expr

    if "__" in eqs or "import" in eqs:
        raise ValueError(tr("Expresión no permitida"))
    parts = _split(eqs)
    if not parts:
        raise ValueError(tr("Escribe las ecuaciones: \"y' = z, z' = -4*y\" o \"y'' + 4*y = 0\""))
    matches = [re.fullmatch(r"([A-Za-z]\w*)'\s*=\s*(.+)", part) for part in parts]

    if len(parts) == 1 and not matches[0]:
        return _higher_order(parts[0])
    if not all(matches):
        raise ValueError(tr("En un sistema, cada ecuación es de primer orden y empieza "
                            "por la derivada: y' = z, z' = -4*y"))

    names = [m[1] for m in matches]
    if len(set(names)) < len(names):
        raise ValueError(tr("Hay una incógnita repetida a la izquierda"))
    x = _independent(eqs, tuple(names))
    if x.name in names:
        raise ValueError(tr("{} es la variable independiente: no puede ser una incógnita", x))
    unknowns = [sp.Symbol(name) for name in names]
    local = {name: u for name, u in zip(names, unknowns)} | {x.name: x}
    functions = []
    for m in matches:
        try:
            f = parse_expr(m[2].replace("^", "**"), local_dict=local)
        except (SyntaxError, TypeError, ValueError) as error:
            raise ValueError(tr("No se entiende «{}»: {}", m[2], error)) from None
        extra = f.free_symbols - set(unknowns) - {x}
        if extra:
            raise ValueError(tr("En «{}» aparece {}, que no es ninguna incógnita ({}) ni {}",
                                m[0], ', '.join(sorted(map(str, extra))), ', '.join(names), x))
        functions.append(f)
    return x, names, unknowns, functions, ""


def _higher_order(text: str):
    """ "y'' + 4*y = 0" → y1' = y2, y2' = -4*y1, con y1 = y, y2 = y'."""
    import sympy as sp

    x = _independent(text)
    y = sp.Function("y")
    left, equals, right = text.partition("=")
    expr = _parse(left, x, y) - (_parse(right, x, y) if equals else 0)
    order = max((d.derivative_count for d in expr.atoms(sp.Derivative)), default=0)
    if order == 0:
        raise ValueError(tr("No hay derivadas: escribe la EDO con y', y''…"))
    highest = y(x).diff(x, order)
    solutions = sp.solve(expr, highest)
    if len(solutions) != 1:
        raise ValueError(tr("No se puede despejar y{} de forma única", chr(39) * order))

    names = [f"y{i + 1}" for i in range(order)]
    unknowns = [sp.Symbol(name) for name in names]
    changes = [(y(x).diff(x, k), unknowns[k]) for k in range(order - 1, 0, -1)]
    last = solutions[0].subs(changes + [(y(x), unknowns[0])])
    if last.has(y):
        raise ValueError(tr("No se puede pasar a sistema: revisa la EDO"))
    change = ", ".join(f"{name} = y{chr(39) * k}" for k, name in enumerate(names))
    return x, names, unknowns, unknowns[1:] + [last], f"{text}  →  {change}"


def _exact_system(functions, unknowns, x, x0: float, y0: list[float]):
    """Solución exacta [y1(x), y2(x)…] si el sistema es lineal de coeficientes constantes.

    Se puede tener un término que solo dependa de x. Si no es lineal, None: dsolve
    podría tardar mucho, así que se compara con solve_ivp.
    """
    import sympy as sp

    jacobian = sp.Matrix(functions).jacobian(unknowns)
    if any(jacobian.has(s) for s in [*unknowns, x]):
        return None
    Y = [sp.Function(f"Y{i}") for i in range(len(unknowns))]
    # Con coeficientes exactos (0.5 → 1/2) la solución sale limpia, sin flotantes sueltos.
    equations = [sp.Eq(Yi(x).diff(x), sp.nsimplify(f, rational=True).subs(
                     {u: Yj(x) for u, Yj in zip(unknowns, Y)}))
                 for Yi, f in zip(Y, functions)]
    ics = {Yi(sp.nsimplify(x0)): sp.nsimplify(v) for Yi, v in zip(Y, y0)}
    try:
        solutions = sp.dsolve(equations, [Yi(x) for Yi in Y], ics=ics)
        by_function = {s.lhs: sp.simplify(s.rhs) for s in solutions}
        exact = [by_function[Yi(x)] for Yi in Y]
    except Exception:   # dsolve falla de muchas formas; sin exacta se compara con solve_ivp
        return None
    if any(e.has(sp.Integral) or any(e.has(Yi) for Yi in Y) for e in exact):
        return None
    return exact


def _ivp_system(function, xs: list[float], y0: list[float]) -> list[list[float]] | None:
    """Valores de solve_ivp en los mismos xₙ, uno por paso (None si no converge)."""
    from scipy.integrate import solve_ivp

    result = solve_ivp(function, (xs[0], xs[-1]), y0,
                       method="LSODA", t_eval=xs, rtol=1e-10, atol=1e-12)
    return result.y.T.tolist() if result.success else None


def _march_system(name: str, k_names: list[str], step, eqs, x0, y0, h, xf) -> SimpleNamespace:
    """Como _march, pero con un vector de incógnitas: cada yₙ y cada k es una lista."""
    import sympy as sp

    x, names, unknowns, functions, change = _parse_system(eqs)
    y0 = [float(v) for v in (y0 if isinstance(y0, (list, tuple)) else [y0])]
    if len(y0) != len(names):
        raise ValueError(tr("Hay {} incógnitas ({}) y {} valores iniciales",
                            len(names), ', '.join(names), len(y0)))
    n = _steps(float(x0), float(h), float(xf))
    x0, h = float(x0), float(h)
    lam = sp.lambdify((x, *unknowns), functions, modules=["scipy", "numpy"])

    def function(a, Y):
        return [float(v) for v in lam(a, *Y)]

    xs, ys, ks = [x0], [y0], []
    for i in range(n):
        y_next, k = step(function, xs[i], ys[i], h, i)
        ks.append(k)
        xs.append(x0 + (i + 1) * h)
        ys.append(y_next)
    ks.append(())   # el último punto no tiene k: no hay paso siguiente

    exact = _exact_system(functions, unknowns, x, x0, y0)
    exact_values = None
    if exact is not None:
        exact_fn = sp.lambdify(x, exact, modules=["scipy", "numpy"])
        exact_values = [[float(v) for v in exact_fn(a)] for a in xs]
    ivp_values = _ivp_system(function, xs, y0)
    reference = exact_values or ivp_values
    errors = None if reference is None else [[a - b for a, b in zip(ys[i], reference[i])]
                                             for i in range(n + 1)]

    rows = [(i, xs[i], ys[i], ks[i],
             None if ivp_values is None else ivp_values[i],
             None if exact_values is None else exact_values[i],
             None if errors is None else errors[i]) for i in range(n + 1)]
    return SimpleNamespace(
        method=name, system=True, names=names, functions=functions, change=change,
        x=x, x0=x0, y0=y0, h=h, n=n, k_names=k_names, rows=rows, exact=exact,
        error_against=tr("exacta") if exact_values else "solve_ivp" if ivp_values else None,
    )


def _explicit_euler_system_step(f, x, Y, h, i):
    k1 = f(x, Y)
    return [y + h * a for y, a in zip(Y, k1)], (k1,)


def _implicit_euler_system_step(f, x, Y, h, i):
    """Yₙ₊₁ = Yₙ + h·f(xₙ₊₁, Yₙ₊₁): fsolve con el vector entero, desde Euler explícito."""
    from scipy.optimize import fsolve

    guess = [y + h * a for y, a in zip(Y, f(x, Y))]
    solution, _, ier, message = fsolve(
        lambda Z: [z - y - h * fz for z, y, fz in zip(Z, Y, f(x + h, Z))], guess,
        full_output=True)
    if ier != 1:
        raise ValueError(tr("Euler implícito no converge en el paso {}: {}", i + 1, message))
    return [float(v) for v in solution], ()


def _rk4_system_step(f, x, Y, h, i):
    k1 = f(x, Y)
    k2 = f(x + h / 2, [y + h / 2 * a for y, a in zip(Y, k1)])
    k3 = f(x + h / 2, [y + h / 2 * a for y, a in zip(Y, k2)])
    k4 = f(x + h, [y + h * a for y, a in zip(Y, k3)])
    y_next = [y + h / 6 * (a + 2 * b + 2 * c + d) for y, a, b, c, d in zip(Y, k1, k2, k3, k4)]
    return y_next, (k1, k2, k3, k4)


def explicit_euler_system(eqs: str, x0: float, y0: list, h: float, xf: float) -> SimpleNamespace:
    """Euler explícito para sistemas: "y' = z, z' = -4*y" o "y'' + 4*y = 0", y0 = [1, 0]"""
    return _march_system(tr("Euler explícito"), ["k₁"], _explicit_euler_system_step,
                         eqs, x0, y0, h, xf)


def implicit_euler_system(eqs: str, x0: float, y0: list, h: float, xf: float) -> SimpleNamespace:
    """Euler implícito para sistemas, resuelto en cada paso con fsolve"""
    return _march_system(tr("Euler implícito"), [], _implicit_euler_system_step,
                         eqs, x0, y0, h, xf)


def rk4_system(eqs: str, x0: float, y0: list, h: float, xf: float) -> SimpleNamespace:
    """RK4 para sistemas, con k₁…k₄ de cada incógnita en cada paso"""
    return _march_system("RK4", ["k₁", "k₂", "k₃", "k₄"], _rk4_system_step,
                         eqs, x0, y0, h, xf)
