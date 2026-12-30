"""Estadística con scipy.stats: normal, t, χ² y F; descriptiva, intervalos de confianza,
contrastes de hipótesis y ajustes por mínimos cuadrados.

Los datos se dan como lista o como fila o columna de la Hoja ([1 2 3] o [1; 2; 3]).
Los intervalos y contrastes aceptan también el resumen de la muestra (mean, s, n).
Los ajustes aceptan x e y por separado o una matriz de dos columnas [x1 y1; x2 y2; …],
y read_columns() lee las columnas de un CSV.
"""

from math import fsum, sqrt
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules.units import registry
from sextant.names import shown_name

CATEGORY = tr("Estadística")
CATEGORY_ORDER = 70


# --- Datos ---

class Column(list):
    """Una columna de un CSV. Donde falta una celda hay un nan, para que cada dato siga en su fila."""
    file = ""                         # de qué archivo: dos columnas del mismo se emparejan por filas


def _data(values) -> list[float]:
    """Lo mismo que _floats, sin las celdas vacías."""
    return [v for v in _floats(values) if v == v]     # un nan no es igual a sí mismo


def _floats(values) -> list[float]:
    """Lista, tupla o fila/columna de SymPy → lista de floats."""
    shape = getattr(values, "shape", None)
    if shape is not None and len(shape) == 2 and min(shape) > 1:
        raise ValueError(tr("Los datos deben ser una fila o una columna, no una matriz"))
    if hasattr(values, "tolist"):
        values = values.tolist()
    flat = []
    for v in values:
        flat.extend(v if isinstance(v, (list, tuple)) else [v])
    try:
        return [float(v) for v in flat]
    except TypeError as error:
        raise ValueError(tr("Los datos deben ser números (sin unidades)")) from error


def _sample(data, mean, s, n) -> tuple[float, float, int]:
    """(media, s, n) de los datos o del resumen dado."""
    if data is not None:
        values = _data(data)
        if len(values) < 2:
            raise ValueError(tr("Hacen falta al menos 2 datos"))
        import numpy as np

        return float(np.mean(values)), float(np.std(values, ddof=1)), len(values)
    if mean is None or s is None or n is None:
        raise ValueError(tr("Da los datos o el resumen de la muestra (mean, s y n)"))
    if n < 2:
        raise ValueError(tr("n debe ser al menos 2"))
    return float(mean), float(s), int(n)


def _spread(data, s, n) -> tuple[float, int]:
    """(s, n) de los datos o del resumen dado (sin la media)."""
    if data is None and (s is None or n is None):
        raise ValueError(tr("Da los datos o el resumen de la muestra (s y n)"))
    _, s, n = _sample(data, 0, s, n)
    return s, n


def _check(value: float, name: str) -> None:
    if not 0 < value < 1:
        raise ValueError(tr("{} debe estar entre 0 y 1 (no {})", name, value))


# --- Distribuciones ---

def _probability(dist, x: float, name: str, symbol: str) -> SimpleNamespace:
    """Cola izquierda, cola derecha, dos colas y densidad en x."""
    left, right = float(dist.cdf(x)), float(dist.sf(x))
    return SimpleNamespace(stat="probability", name=name, symbol=symbol, x=float(x),
                           left=left, right=right, both=min(1.0, 2 * min(left, right)),
                           density=float(dist.pdf(x)))


def normal(x: float, mu: float = 0, sigma: float = 1) -> SimpleNamespace:
    """Normal: P(Z ≤ x), colas y densidad"""
    from scipy import stats

    name = tr("Normal estándar") if (mu, sigma) == (0, 1) else f"Normal(μ={mu}, σ={sigma})"
    return _probability(stats.norm(mu, sigma), x, name, "Z" if (mu, sigma) == (0, 1) else "X")


def zq(p: float, mu: float = 0, sigma: float = 1) -> float:
    """Normal inversa: z con P(Z ≤ z) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.norm.ppf(p, mu, sigma))


def t_dist(t: float, df: float) -> SimpleNamespace:
    """t de Student: P(T ≤ t), colas y densidad"""
    from scipy import stats

    return _probability(stats.t(df), t, tr("t de Student ({:g} g.l.)", df), "T")


def tq(p: float, df: float) -> float:
    """t de Student inversa: t con P(T ≤ t) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.t.ppf(p, df))


def chi2(x: float, df: float) -> SimpleNamespace:
    """χ²: P(X ≤ x), colas y densidad"""
    from scipy import stats

    return _probability(stats.chi2(df), x, tr("χ² ({:g} g.l.)", df), "χ²")


def chi2q(p: float, df: float) -> float:
    """χ² inversa: x con P(X ≤ x) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.chi2.ppf(p, df))


def f_dist(x: float, df1: float, df2: float) -> SimpleNamespace:
    """F de Snedecor: P(F ≤ x), colas y densidad"""
    from scipy import stats

    return _probability(stats.f(df1, df2), x, tr("F ({:g}, {:g} g.l.)", df1, df2), "F")


def fq(p: float, df1: float, df2: float) -> float:
    """F inversa: x con P(F ≤ x) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.f.ppf(p, df1, df2))


def _plain(value, name: str) -> float:
    """El dato como número; error claro si lleva unidades o no es un número."""
    try:
        return float(value)
    except Exception:         # una unidad de Pint, un símbolo, una lista...
        raise ValueError(tr("{} tiene que ser un número sin unidades", name)) from None


def _whole(value, name: str) -> int:
    number = _plain(value, name)
    if number != int(number) or number < 0:
        raise ValueError(tr("{} tiene que ser un número entero, 0 o mayor (no {:g})", name, number))
    return int(number)


def _distribution(kind: str, dist, x: float, mean: float, var: float, **data) -> SimpleNamespace:
    """Probabilidades hasta x, media, varianza y, si es discreta, los sumandos de P(X ≤ x)."""
    discrete = kind != "exponential"
    found = SimpleNamespace(stat="distribution", kind=kind, x=x, mean=mean, var=var, **data)
    found.left, found.right = float(dist.cdf(x)), float(dist.sf(x))                 # P(X ≤ x), P(X > x)
    found.density = float(dist.pmf(x) if discrete else dist.pdf(x))                 # P(X = x) o f(x)
    found.terms = [float(p) for p in dist.pmf(range(x + 1))] if discrete else []
    found.below = float(dist.cdf(x - 1)) if discrete else found.left                # P(X < x)
    found.at_least = float(dist.sf(x - 1)) if discrete else found.right             # P(X ≥ x)
    return found


def binomial(k: int, n: int, p: float) -> SimpleNamespace:
    """Binomial: P(X = k), P(X ≤ k) y colas, con n pruebas de probabilidad p"""
    from scipy import stats

    k, n, p = _whole(k, "k"), _whole(n, "n"), _plain(p, "p")
    _check(p, "p")
    if n == 0 or k > n:
        raise ValueError(tr("k tiene que estar entre 0 y n, y n ser al menos 1 (k = {}, n = {})", k, n))
    return _distribution("binomial", stats.binom(n, p), k, n * p, n * p * (1 - p), n=n, p=p)


def poisson(k: int, lam: float) -> SimpleNamespace:
    """Poisson: P(X = k), P(X ≤ k) y colas, con media λ"""
    from scipy import stats

    k, lam = _whole(k, "k"), _plain(lam, "λ")
    if not 0 < lam < float("inf"):
        raise ValueError(tr("λ tiene que ser mayor que 0"))
    return _distribution("poisson", stats.poisson(lam), k, lam, lam, lam=lam)


def exponential(x: float, lam: float) -> SimpleNamespace:
    """Exponencial: P(X ≤ x), P(X > x) y densidad, con tasa λ (media 1/λ)"""
    from scipy import stats

    x, lam = _plain(x, "x"), _plain(lam, "λ")
    if not 0 < lam < float("inf"):
        raise ValueError(tr("λ tiene que ser mayor que 0"))
    if x < 0:
        raise ValueError(tr("x no puede ser negativa en una exponencial"))
    return _distribution("exponential", stats.expon(scale=1 / lam), x, 1 / lam, 1 / lam**2, lam=lam)


# --- Descriptiva ---

def _measured(data) -> tuple[list[float], object, object]:
    """(números, poner la unidad de los datos, poner la de una diferencia entre ellos: °C → Δ°C)."""
    from sextant.columns import numbers_of     # aquí: columns.py usa este módulo

    values, units = numbers_of(data)
    if units is None:
        return _floats(values), float, float
    make = registry().Quantity
    apart = (make(1.0, units) - make(0.0, units)).units
    return _floats(values), lambda x: make(float(x), units), lambda x: make(float(x), apart)


def _complete(data, name: str) -> tuple[list[float], object, object]:
    """Lo mismo que _measured, con un error si a la columna le faltan datos."""
    from sextant.columns import complete

    if isinstance(data, list) or hasattr(data, "units"):
        complete(data, shown_name(name))
    return _measured(data)


def mean(data: list[float]) -> float:
    """Media de una columna, con su unidad"""
    values, place, _ = _complete(data, "media")
    if not values:
        raise ValueError(tr("Hace falta al menos un dato"))
    return place(fsum(values) / len(values))


def deviation(data: list[float]) -> float:
    """Desviación típica muestral (n − 1) de una columna, con su unidad"""
    import numpy as np

    values, _, apart = _complete(data, "desviacion")
    if len(values) < 2:
        raise ValueError(tr("Hacen falta al menos 2 datos"))
    return apart(np.std(values, ddof=1))


def describe(data: list[float]) -> SimpleNamespace:
    """Media, desviación típica, mediana, cuartiles…"""
    import numpy as np

    values, place, apart = _measured(data)
    values = [v for v in values if v == v]     # un nan no es igual a sí mismo
    if len(values) < 2:
        raise ValueError(tr("Hacen falta al menos 2 datos"))
    s = float(np.std(values, ddof=1))
    q1, median, q3 = (place(q) for q in np.percentile(values, [25, 50, 75]))
    return SimpleNamespace(stat="describe", n=len(values), mean=place(np.mean(values)),
                           s=apart(s), var=apart(s)**2, se=apart(s / sqrt(len(values))), median=median,
                           q1=q1, q3=q3, min=place(min(values)), max=place(max(values)))


# --- Intervalos de confianza ---

def _interval(what, estimate, margin, conf, crit_name, crit, se, note="") -> SimpleNamespace:
    return SimpleNamespace(stat="interval", what=what, estimate=estimate,
                           low=estimate - margin, high=estimate + margin, margin=margin,
                           conf=conf, crit_name=crit_name, crit=crit, se=se, note=note)


def ci_mean(data: list[float] | None = None, conf: float = 0.95, sigma: float | None = None,
            mean: float | None = None, s: float | None = None,
            n: int | None = None) -> SimpleNamespace:
    """Intervalo de la media (z si se da σ; t si no)"""
    from scipy import stats

    _check(conf, "conf")
    mean, s, n = _sample(data, mean, s, n)
    p = (1 + conf) / 2
    if sigma is not None:
        crit, crit_name, se = float(stats.norm.ppf(p)), f"z({p:g})", sigma / sqrt(n)
    else:
        crit, crit_name, se = float(stats.t.ppf(p, n - 1)), f"t({p:g}; {n - 1})", s / sqrt(n)
    return _interval("μ", mean, crit * se, conf, crit_name, crit, se)


def ci_proportion(x: int, n: int, conf: float = 0.95) -> SimpleNamespace:
    """Intervalo de una proporción (aproximación normal)"""
    from scipy import stats

    _check(conf, "conf")
    if not 0 <= x <= n:
        raise ValueError(tr("x debe estar entre 0 y n"))
    p_hat = x / n
    p = (1 + conf) / 2
    crit = float(stats.norm.ppf(p))
    se = sqrt(p_hat * (1 - p_hat) / n)
    note = ""
    if min(n * p_hat, n * (1 - p_hat)) < 5:
        note = tr("n·p̂ o n·(1 − p̂) < 5: la aproximación normal no es fiable")
    return _interval("p", p_hat, crit * se, conf, f"z({p:g})", crit, se, note)


def ci_variance(data: list[float] | None = None, conf: float = 0.95,
                s: float | None = None, n: int | None = None) -> SimpleNamespace:
    """Intervalo de la varianza y de σ (χ²)"""
    from scipy import stats

    _check(conf, "conf")
    s, n = _spread(data, s, n)
    alpha = 1 - conf
    upper = float(stats.chi2.ppf(1 - alpha / 2, n - 1))
    lower = float(stats.chi2.ppf(alpha / 2, n - 1))
    low, high = (n - 1) * s**2 / upper, (n - 1) * s**2 / lower
    return SimpleNamespace(stat="variance_interval", estimate=s**2, low=low, high=high,
                           sigma_low=sqrt(low), sigma_high=sqrt(high), conf=conf, df=n - 1,
                           crit_low=lower, crit_high=upper)


# --- Contrastes de hipótesis ---

ALTERNATIVES = {"two-sided": "two-sided", "≠": "two-sided", "!=": "two-sided",
                "less": "less", "<": "less", "greater": "greater", ">": "greater"}
RELATION = {"two-sided": "≠", "less": "<", "greater": ">"}


def _test(dist, value, symbol, dist_name, param, null, alt, alpha) -> SimpleNamespace:
    """p-valor, región crítica y decisión del estadístico `value` con la distribución `dist`."""
    if alt not in ALTERNATIVES:
        raise ValueError(tr("alt debe ser 'two-sided' (≠), 'less' (<) o 'greater' (>)"))
    _check(alpha, "alpha")
    alt = ALTERNATIVES[alt]
    left, right = float(dist.cdf(value)), float(dist.sf(value))
    if alt == "less":
        p, crit = left, (float(dist.ppf(alpha)), None)
    elif alt == "greater":
        p, crit = right, (None, float(dist.ppf(1 - alpha)))
    else:
        p = min(1.0, 2 * min(left, right))
        crit = (float(dist.ppf(alpha / 2)), float(dist.ppf(1 - alpha / 2)))
    return SimpleNamespace(stat="test", symbol=symbol, value=float(value), dist=dist_name,
                           h0=f"{param} = {null}", h1=f"{param} {RELATION[alt]} {null}",
                           alt=alt, alpha=alpha, p=p, crit=crit, reject=p < alpha)


def test_mean(data: list[float] | None = None, mu0: float = 0, alt: str = "two-sided",
              alpha: float = 0.05, sigma: float | None = None, mean: float | None = None,
              s: float | None = None, n: int | None = None) -> SimpleNamespace:
    """Contraste de la media (z si se da σ; t si no)"""
    from scipy import stats

    mean, s, n = _sample(data, mean, s, n)
    if sigma is not None:
        return _test(stats.norm(), (mean - mu0) / (sigma / sqrt(n)), "z", "normal",
                     "μ", f"{mu0:g}", alt, alpha)
    return _test(stats.t(n - 1), (mean - mu0) / (s / sqrt(n)), "t", tr("t con {} g.l.", n - 1),
                 "μ", f"{mu0:g}", alt, alpha)


def test_proportion(x: int, n: int, p0: float, alt: str = "two-sided",
                    alpha: float = 0.05) -> SimpleNamespace:
    """Contraste de una proporción (aproximación normal)"""
    from scipy import stats

    _check(p0, "p0")
    z = (x / n - p0) / sqrt(p0 * (1 - p0) / n)
    return _test(stats.norm(), z, "z", "normal", "p", f"{p0:g}", alt, alpha)


def test_variance(data: list[float] | None = None, var0: float = 1, alt: str = "two-sided",
                  alpha: float = 0.05, s: float | None = None,
                  n: int | None = None) -> SimpleNamespace:
    """Contraste de la varianza (χ²)"""
    from scipy import stats

    s, n = _spread(data, s, n)
    value = (n - 1) * s**2 / var0
    return _test(stats.chi2(n - 1), value, "χ²", tr("χ² con {} g.l.", n - 1),
                 "σ²", f"{var0:g}", alt, alpha)


def test_two_means(data1: list[float] | None = None, data2: list[float] | None = None,
                   alt: str = "two-sided", alpha: float = 0.05, equal_var: bool = True,
                   mean1: float | None = None, s1: float | None = None, n1: int | None = None,
                   mean2: float | None = None, s2: float | None = None,
                   n2: int | None = None) -> SimpleNamespace:
    """Contraste de dos medias (t; varianzas iguales o Welch)"""
    from scipy import stats

    mean1, s1, n1 = _sample(data1, mean1, s1, n1)
    mean2, s2, n2 = _sample(data2, mean2, s2, n2)
    a, b = s1**2 / n1, s2**2 / n2
    if equal_var:
        df = n1 + n2 - 2
        pooled = ((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / df
        se, name = sqrt(pooled * (1 / n1 + 1 / n2)), tr("t con {} g.l. (varianzas iguales)", df)
    else:
        df = (a + b) ** 2 / (a**2 / (n1 - 1) + b**2 / (n2 - 1))
        se, name = sqrt(a + b), tr("t con {:.4g} g.l. (Welch)", df)
    return _test(stats.t(df), (mean1 - mean2) / se, "t", name, "μ₁ − μ₂", "0", alt, alpha)


def test_two_variances(data1: list[float] | None = None, data2: list[float] | None = None,
                       alt: str = "two-sided", alpha: float = 0.05,
                       s1: float | None = None, n1: int | None = None,
                       s2: float | None = None, n2: int | None = None) -> SimpleNamespace:
    """Contraste de dos varianzas (F = s₁²/s₂²)"""
    from scipy import stats

    s1, n1 = _spread(data1, s1, n1)
    s2, n2 = _spread(data2, s2, n2)
    return _test(stats.f(n1 - 1, n2 - 1), s1**2 / s2**2, "F", tr("F con ({}, {}) g.l.",
                                                                 n1 - 1, n2 - 1),
                 "σ₁²/σ₂²", "1", alt, alpha)


def anova(*groups: list[float], alpha: float = 0.05) -> SimpleNamespace:
    """ANOVA de un factor: ¿tienen la misma media todos los grupos?"""
    import numpy as np
    from scipy import stats

    _check(alpha, "alpha")
    data = [_data(group if isinstance(group, (list, tuple)) or hasattr(group, "tolist") else [group])
            for group in groups]
    if len(data) < 2:
        raise ValueError(tr("Hacen falta al menos 2 grupos: anova([1, 2, 3], [2, 3, 4])"))
    if any(len(group) < 2 for group in data):
        raise ValueError(tr("Cada grupo necesita al menos 2 datos"))
    found = [SimpleNamespace(n=len(group), mean=float(np.mean(group)), var=float(np.var(group, ddof=1)))
             for group in data]
    total = sum(group.n for group in found)
    mean = float(np.mean(np.concatenate(data)))
    between = sum(group.n * (group.mean - mean)**2 for group in found)
    within = sum((group.n - 1) * group.var for group in found)
    df1, df2 = len(found) - 1, total - len(found)
    if within <= 1e-24 * sum(x**2 for group in data for x in group):
        raise ValueError(tr("Dentro de cada grupo todos los datos son iguales: no hay variación con la que comparar"))
    f = (between / df1) / (within / df2)
    p = float(stats.f.sf(f, df1, df2))
    return SimpleNamespace(stat="anova", groups=found, n=total, mean=mean, between=between, within=within,
                           df1=df1, df2=df2, ms1=between / df1, ms2=within / df2, value=f, p=p, alpha=alpha,
                           crit=float(stats.f.ppf(1 - alpha, df1, df2)), reject=p < alpha)


# --- Ajustes por mínimos cuadrados ---

def _pairs(x, y, minimum: int) -> tuple:
    """(xs, ys, cuántas filas sobran) como arrays de numpy, de x e y o de una matriz de dos columnas.

    De un CSV solo entran las filas completas.
    """
    import numpy as np

    if y is None:
        rows = x.tolist() if hasattr(x, "tolist") else list(x)
        if not rows or not all(isinstance(r, (list, tuple)) and len(r) == 2 for r in rows):
            raise ValueError(tr("Da x e y, o una matriz de dos columnas [x1 y1; x2 y2; …]"))
        x, y = [r[0] for r in rows], [r[1] for r in rows]
    rows = max(len(x), len(y))
    if isinstance(x, Column) and isinstance(y, Column) and x.file == y.file:
        x, y = x[:len(y)], y[:len(x)]     # a una le faltan las últimas celdas
    xs, ys = np.array(_floats(x)), np.array(_floats(y))
    if len(xs) != len(ys):
        raise ValueError(tr("x tiene {} datos e y tiene {}: deben ser los mismos",
                            len(xs), len(ys)))
    whole = ~(np.isnan(xs) | np.isnan(ys))
    xs, ys = xs[whole], ys[whole]
    if len(xs) < minimum:
        raise ValueError(tr("Hacen falta al menos {} datos para este ajuste", minimum))
    return xs, ys, rows - len(xs)


def _param(name: str, value: float, se: float, crit: float) -> tuple:
    """(nombre, valor, error típico, extremo inferior, extremo superior) de un parámetro."""
    return name, float(value), float(se), float(value - crit * se), float(value + crit * se)


def _quality(ys, fitted, n_params: int) -> tuple[float, float]:
    """r² y desviación típica residual s = √(SSres / (n − parámetros))."""
    import numpy as np

    ss_res = float(np.sum((ys - fitted) ** 2))
    ss_tot = float(np.sum((ys - np.mean(ys)) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return r2, sqrt(ss_res / (len(ys) - n_params))


def _rounded(expr):
    """La expresión de SymPy con los números a 5 cifras, para la ecuación y la leyenda."""
    import sympy as sp

    return expr.xreplace({f: sp.Float(f, 5) for f in expr.atoms(sp.Float)})


def _without_noise(expr, xs, ys):
    """La curva sin los términos que son solo redondeo: x^2 y no x^2 - 1.2e-15*x + 1.6e-15."""
    import sympy as sp

    size, limit = max(abs(ys)), float(max(abs(xs)))
    terms = [t for t in sp.Add.make_args(expr)
             if not t.is_polynomial() or abs(t.subs({s: limit for s in t.free_symbols})) > 1e-12 * size]
    return sp.Add(*terms)


def _fit(model, expr, xs, ys, params, conf, r2, s, skipped, r=None, note="") -> SimpleNamespace:
    """Resultado de un ajuste: expr es la curva en x con los parámetros ya sustituidos."""
    import sympy as sp

    return SimpleNamespace(stat="fit", model=model, expr=expr,
                           equation=f"y = {sp.sstr(_rounded(_without_noise(expr, xs, ys)))}".replace("**", "^"),
                           params=params, n=len(xs), r2=r2, r=r, s=s, conf=conf, note=note, skipped=skipped,
                           x=xs.tolist(), y=ys.tolist())


def _crit(conf: float, df: int) -> float:
    from scipy import stats

    _check(conf, "conf")
    return float(stats.t.ppf((1 + conf) / 2, df))


def fit_linear(x: list[float], y: list[float] | None = None,
               conf: float = 0.95) -> SimpleNamespace:
    """Recta y = m·x + b con ± error típico de m y b, r y r²"""
    import sympy as sp
    from scipy import stats

    xs, ys, skipped = _pairs(x, y, 3)
    crit = _crit(conf, len(xs) - 2)
    line = stats.linregress(xs, ys)
    params = [_param("m", line.slope, line.stderr, crit),
              _param("b", line.intercept, line.intercept_stderr, crit)]
    r2, s = _quality(ys, line.slope * xs + line.intercept, 2)
    expr = sp.Float(line.slope) * sp.Symbol("x") + sp.Float(line.intercept)
    return _fit(tr("lineal"), expr, xs, ys, params, conf, r2, s, skipped, r=float(line.rvalue))


def fit_poly(x: list[float], y: list[float] | None = None, degree: int = 2,
             conf: float = 0.95) -> SimpleNamespace:
    """Polinomio de grado n: coeficientes a₀, a₁… ± error típico y r²"""
    import numpy as np
    import sympy as sp

    degree = int(degree)
    if degree < 1:
        raise ValueError(tr("El grado debe ser 1 o mayor"))
    xs, ys, skipped = _pairs(x, y, degree + 2)
    crit = _crit(conf, len(xs) - degree - 1)
    coeffs, cov = np.polyfit(xs, ys, degree, cov=True)
    coeffs, errors = coeffs[::-1], np.sqrt(np.diag(cov))[::-1]   # de a₀ a aₙ
    params = [_param(f"a{i}", c, e, crit) for i, (c, e) in enumerate(zip(coeffs, errors))]
    r2, s = _quality(ys, np.polyval(coeffs[::-1], xs), degree + 1)
    X = sp.Symbol("x")
    expr = sum(sp.Float(c) * X**i for i, c in enumerate(coeffs))
    return _fit(tr("polinómico de grado {}", degree), expr, xs, ys, params, conf, r2, s, skipped)


def _log_fit(model, xs, ys, skipped: int, ln_x: bool, conf: float, note: str) -> SimpleNamespace:
    """y = a·e^(b·x) o y = a·x^b, ajustando la recta de ln y frente a x o a ln x."""
    import numpy as np
    import sympy as sp
    from scipy import stats

    if np.any(ys <= 0):
        raise ValueError(tr("El ajuste {} necesita y > 0 (se toma ln y)", model))
    if ln_x and np.any(xs <= 0):
        raise ValueError(tr("El ajuste {} necesita x > 0 (se toma ln x)", model))
    crit = _crit(conf, len(xs) - 2)
    lx, ly = (np.log(xs) if ln_x else xs), np.log(ys)
    line = stats.linregress(lx, ly)
    a, b = float(np.exp(line.intercept)), float(line.slope)
    se_a = a * line.intercept_stderr   # propagación: σ(a) ≈ a·σ(ln a)
    margin = crit * line.intercept_stderr
    params = [("a", a, se_a, a * float(np.exp(-margin)), a * float(np.exp(margin))),
              _param("b", b, line.stderr, crit)]
    r2, s = _quality(ly, line.intercept + line.slope * lx, 2)
    X = sp.Symbol("x")
    expr = sp.Float(a) * (X ** sp.Float(b) if ln_x else sp.exp(sp.Float(b) * X))
    return _fit(model, expr, xs, ys, params, conf, r2, s, skipped, r=float(line.rvalue), note=note)


def fit_exp(x: list[float], y: list[float] | None = None,
            conf: float = 0.95) -> SimpleNamespace:
    """Exponencial y = a·e^(b·x), linealizando ln y = ln a + b·x"""
    xs, ys, skipped = _pairs(x, y, 3)
    return _log_fit(tr("exponencial"), xs, ys, skipped, False, conf,
                    tr("ajuste linealizado: recta ln y = ln a + b·x (r, r² y s son los de la recta)"))


def fit_power(x: list[float], y: list[float] | None = None,
              conf: float = 0.95) -> SimpleNamespace:
    """Potencial y = a·x^b, linealizando ln y = ln a + b·ln x"""
    xs, ys, skipped = _pairs(x, y, 3)
    return _log_fit(tr("potencial"), xs, ys, skipped, True, conf,
                    tr("ajuste linealizado: recta ln y = ln a + b·ln x (r, r² y s son los de la recta)"))


def fit_curve(model: str, x: list[float], y: list[float] | None = None,
              p0: list[float] | None = None, conf: float = 0.95) -> SimpleNamespace:
    """Ajuste no lineal de un modelo en x: 'a*exp(-b*x) + c' (curve_fit)"""
    import numpy as np
    import sympy as sp
    from scipy.optimize import curve_fit
    from sympy.parsing.sympy_parser import parse_expr

    text = model.split("=", 1)[1] if "=" in model else model   # admite "y = a*x + b"
    if "__" in text:
        raise ValueError(tr("Modelo no válido"))
    X = sp.Symbol("x")
    try:
        expr = parse_expr(text.replace("^", "**"), local_dict={"x": X, "e": sp.E})
    except Exception as error:
        raise ValueError(tr("No entiendo el modelo «{}»", model)) from error
    if X not in expr.free_symbols:
        raise ValueError(tr("El modelo debe depender de x: 'a*exp(-b*x) + c'"))
    names = sorted(expr.free_symbols - {X}, key=str)
    if not names:
        raise ValueError(tr("El modelo no tiene parámetros que ajustar"))
    xs, ys, skipped = _pairs(x, y, len(names) + 1)
    start = [1.0] * len(names) if p0 is None else _data(p0)
    if len(start) != len(names):
        raise ValueError(tr("p0 debe tener {} valores ({})",
                            len(names), ', '.join(map(str, names))))
    f = sp.lambdify([X, *names], expr, "numpy")
    try:
        values, cov = curve_fit(lambda xv, *p: f(xv, *p) * np.ones_like(xv), xs, ys, p0=start)
    except RuntimeError as error:
        raise ValueError(tr("curve_fit no converge: prueba otros valores iniciales con p0")) from error
    errors = np.sqrt(np.diag(cov))
    if not np.all(np.isfinite(errors)):
        raise ValueError(tr("No se pueden estimar los errores: faltan datos o sobran parámetros"))
    crit = _crit(conf, len(xs) - len(names))
    params = [_param(str(n), v, e, crit) for n, v, e in zip(names, values, errors)]
    r2, s = _quality(ys, f(xs, *values) * np.ones_like(xs), len(names))
    fitted = expr.subs({n: sp.Float(float(v)) for n, v in zip(names, values)})
    return _fit(tr("no lineal: {}", text.strip()), fitted, xs, ys, params, conf, r2, s, skipped)


def fit_plot(fit: SimpleNamespace, file: str = "", xlabel: str = "x",
             ylabel: str = "y") -> SimpleNamespace:
    """Gráfica de los datos y la curva ajustada; file="ajuste.pdf" la exporta"""
    import numpy as np
    import sympy as sp

    if getattr(fit, "stat", None) != "fit":
        raise ValueError(tr("fit_plot necesita el resultado de un ajuste (fit_linear, fit_poly…)"))
    X = sp.Symbol("x")
    xs = np.linspace(min(fit.x), max(fit.x), 400)
    ys = sp.lambdify(X, fit.expr, "numpy")(xs) * np.ones_like(xs)
    tex = f"$y = {sp.latex(_rounded(fit.expr))}$"
    series = [SimpleNamespace(kind="points", style="dots", label=tr("datos"), tex=tr("datos"),
                              xs=list(fit.x), ys=list(fit.y)),
              SimpleNamespace(kind="line", style="main", label=fit.equation, tex=tex,
                              xs=xs.tolist(), ys=ys.tolist())]
    result = SimpleNamespace(dim=2, labels=(xlabel, ylabel), tex_labels=(xlabel, ylabel),
                             series=series, view=None, file="",
                             title=tr("Ajuste {} · r² = {:.5g}", fit.model.split(':')[0], fit.r2))
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result


# --- Datos desde CSV ---

COLUMN_FIELDS = {"stat", "file", "names", "rows", "gaps", "uncertain", "common", "no_unit"}   # nombres que no puede usar una columna


def _number(text: str, decimal_comma: bool) -> float:
    return float(text.replace(",", ".") if decimal_comma else text)


def _column_name(header: str, i: int) -> str:
    """Cabecera → nombre de atributo ('T (°C)' → 'T'); vacío si no vale."""
    import re

    name = re.sub(r"\W+", "_", header.split("(")[0].split("[")[0].strip(), flags=re.ASCII)
    name = name.strip("_")
    if not name or name[0].isdigit() or name in COLUMN_FIELDS:
        return ""
    return name


def read_columns(file: str) -> SimpleNamespace:
    """Columnas de un CSV: d.T o d.c0, d.c1… (separador , ; o tabulador)"""
    import csv
    from pathlib import Path

    path = Path(file).expanduser()
    if not path.is_file():
        raise ValueError(tr("No existe el archivo «{}»", file))
    text = path.read_text(encoding="utf-8-sig")
    try:
        delimiter = csv.Sniffer().sniff(text[:2000], delimiters=",;\t").delimiter
    except csv.Error:
        delimiter = ","
    decimal_comma = delimiter != ","
    reader = csv.reader(text.splitlines(), delimiter=delimiter)
    numbered = [(reader.line_num, r) for r in reader if any(c.strip() for c in r)]
    rows = [r for _, r in numbered]
    if not rows:
        raise ValueError(tr("«{}» está vacío", file))
    try:
        [_number(c, decimal_comma) for c in rows[0] if c.strip()]
        headers = [""] * len(rows[0])
    except ValueError:
        headers, rows, numbered = rows[0], rows[1:], numbered[1:]
    width = max(len(headers), *(len(r) for r in rows)) if rows else len(headers)
    values = [Column() for _ in range(width)]
    gaps = [[] for _ in range(width)]     # de cada columna, las filas del archivo sin su celda
    for line, row in numbered:
        for i, cell in enumerate(row + [""] * (width - len(row))):
            try:
                values[i].append(_number(cell.strip(), decimal_comma) if cell.strip() else float("nan"))
            except ValueError:
                raise ValueError(tr("Fila {}, columna {}: «{}» no es un número",
                                    line, i + 1, cell)) from None
            if not cell.strip():
                gaps[i].append(line)
    result = SimpleNamespace(stat="columns", file=str(path), names=[], rows=len(rows), gaps=gaps)
    for i, column in enumerate(values):
        column.file = str(path)
        while column and column[-1] != column[-1]:     # las celdas que faltan al final solo la hacen más corta
            column.pop()
            gaps[i].pop()
        header = headers[i] if i < len(headers) else ""
        name = _column_name(header, i)
        if name and not hasattr(result, name):
            setattr(result, name, column)
        setattr(result, f"c{i}", column)
        result.names.append((name or f"c{i}", f"c{i}", header))
    return result
