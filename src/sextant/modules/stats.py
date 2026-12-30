"""Estadística con scipy.stats: normal, t, χ² y F; descriptiva, intervalos de confianza,
contrastes de hipótesis y ajustes por mínimos cuadrados.

Los datos se dan como lista o como fila o columna de la Hoja ([1 2 3] o [1; 2; 3]).
Los intervalos y contrastes aceptan también el resumen de la muestra (mean, s, n).
Los ajustes aceptan x e y por separado o una matriz de dos columnas [x1 y1; x2 y2; …],
y read_columns() lee las columnas de un CSV.
"""

import warnings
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

def _numbers(column) -> tuple[list, object]:
    """(los números de una columna, su unidad o None). Lo demás (tuplas, filas de SymPy) va tal cual, sin unidad."""
    from sextant.columns import numbers_of     # aquí: columns.py usa este módulo

    return numbers_of(column) if isinstance(column, list) or hasattr(column, "units") else (column, None)


def _pairs(x, y, n_params: int, weighted: bool = False) -> tuple:
    """(xs, ys, lo demás de los datos) con arrays de numpy, de x e y o de una matriz de dos columnas.

    Lo demás: skipped (cuántas filas sobran), units (la de x y la de y, o None), ux y uy (las barras
    de error, o None) y w (1/u, si se pondera). De un CSV solo entran las filas completas.
    Con tantos datos como parámetros no hay dispersión: solo vale si llevan su ±.
    """
    import numpy as np

    if y is None:
        rows = x.tolist() if hasattr(x, "tolist") else list(x)
        if not rows or not all(isinstance(r, (list, tuple)) and len(r) == 2 for r in rows):
            raise ValueError(tr("Da x e y, o una matriz de dos columnas [x1 y1; x2 y2; …]"))
        x, y = [r[0] for r in rows], [r[1] for r in rows]
    # Las incertidumbres las pone la Hoja en las columnas: ver uncertainty.with_u().
    errors = [getattr(x, "u_rows", None), getattr(y, "u_rows", None), getattr(y, "u_own", None)]
    (x, x_unit), (y, y_unit) = _numbers(x), _numbers(y)
    rows = max(len(x), len(y))
    if isinstance(x, Column) and isinstance(y, Column) and x.file and x.file == y.file:
        x, y = x[:len(y)], y[:len(x)]     # a una le faltan las últimas celdas
    xs, ys = np.array(_floats(x)), np.array(_floats(y))
    if len(xs) != len(ys):
        raise ValueError(tr("x tiene {} datos e y tiene {}: deben ser los mismos",
                            len(xs), len(ys)))
    whole = ~(np.isnan(xs) | np.isnan(ys))
    ux, uy, own = (None if u is None else np.array(u[:len(xs)])[whole] for u in errors)
    if weighted and own is None:
        raise ValueError(tr("Para ponderar, y tiene que llevar su ±: V = [1.02, 2.05] ± 0.02 [V]. "
                            "Si es una cuenta, dale antes un nombre: R = V/I"))
    if weighted and not own.all():
        raise ValueError(tr("Para ponderar, la incertidumbre de cada lectura no puede ser 0 (la de comun(...) no cuenta)"))
    xs, ys = xs[whole], ys[whole]
    if len(xs) < n_params + (ux is None and uy is None):
        raise ValueError(tr("Hacen falta al menos {} datos para este ajuste", n_params + 1))
    return xs, ys, SimpleNamespace(skipped=rows - len(xs), units=(x_unit, y_unit), ux=ux, uy=uy,
                                   w=1 / own if weighted else None)


def _unit(data, y_power: int, x_power: int):
    """La unidad de un parámetro: y^a·x^b, con °C como una diferencia. None si los datos no llevan."""
    if data.units == (None, None):
        return None
    from sextant.format import electric

    result = registry().Quantity(1.0)
    for unit, power in zip(data.units, (x_power, y_power)):
        if unit is not None:
            make = registry().Quantity
            result = result * make(1.0, (make(1.0, unit) - make(0.0, unit)).units) ** power
    named = electric(result)       # V/A es Ω, pero V/mA se queda como está
    return named.units if abs(named.magnitude - 1) < 1e-9 else result.units


def _param(name: str, value: float, se: float, crit: float) -> tuple:
    """(nombre, valor, error típico, extremo inferior, extremo superior) de un parámetro."""
    return name, float(value), float(se), float(value - crit * se), float(value + crit * se)


def _params(names: list[str], values, cov, crit: float | None) -> list[tuple]:
    """[(nombre, valor, error típico, extremo inferior, extremo superior)]; sin cov, None en los tres últimos."""
    if cov is None:
        return [(name, float(value), None, None, None) for name, value in zip(names, values)]
    return [_param(name, value, sqrt(cov[i, i]), crit) for i, (name, value) in enumerate(zip(names, values))]


def _quality(ys, fitted, n_params: int, w=None) -> tuple[float, float | None]:
    """r² y desviación típica residual s = √(SSres / (n − parámetros)). Con pesos w = 1/u, s² es χ²/ν.

    Con tantos datos como parámetros no hay s: la curva pasa por todos.
    """
    import numpy as np

    w = np.ones_like(ys) if w is None else w
    ss_res = float(np.sum((w * (ys - fitted)) ** 2))
    ss_tot = float(np.sum((w * (ys - np.average(ys, weights=w**2))) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 1.0
    return r2, sqrt(ss_res / (len(ys) - n_params)) if len(ys) > n_params else None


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


def _line(xs, ys, w=None) -> tuple:
    """(m, b, covarianza de m y b, r) de la recta. Ponderada, los pesos solo cuentan entre sí, y no hay r.

    La covarianza sale de la dispersión de los puntos: sus diagonales son los errores típicos al
    cuadrado. Con dos puntos es None.
    """
    import numpy as np
    from scipy import stats

    if w is not None:
        (m, b), cov = np.polyfit(xs, ys, 1, w=w, cov=True) if len(xs) > 2 else (np.polyfit(xs, ys, 1, w=w), None)
        return m, b, cov, None
    line = stats.linregress(xs, ys)
    both = -np.mean(xs) * line.stderr**2
    cov = np.array([[line.stderr**2, both], [both, line.intercept_stderr**2]])
    return line.slope, line.intercept, cov if len(xs) > 2 else None, line.rvalue


def _fit(model, expr, xs, ys, params, cov, conf, r2, s, data, units=None, r=None, note="", form="") -> SimpleNamespace:
    """Resultado de un ajuste: expr es la curva en x con los parámetros ya sustituidos.

    cov: la covarianza de los parámetros, por la dispersión. units: la unidad de cada uno.
    Cada parámetro se usa como f.m, y su error típico, como f.se_m.
    form: qué curva es, para escribirla en LaTeX: "poly", "exp", "power" o la expresión del modelo.
    """
    import sympy as sp

    units = units or [None] * len(params)
    fit = SimpleNamespace(stat="fit", model=model, expr=expr, shown=_rounded(_without_noise(expr, xs, ys)),
                           equation=f"y = {sp.sstr(_rounded(_without_noise(expr, xs, ys)))}".replace("**", "^"),
                           params=params, n=len(xs), r2=r2, r=None if r is None else float(r), s=s, conf=conf, note=note,
                           skipped=data.skipped, x=xs.tolist(), y=ys.tolist(), weighted=data.w is not None,
                           ux=None if data.ux is None else data.ux.tolist(), uy=None if data.uy is None else data.uy.tolist(),
                           param_units=units, data_units=data.units, cov=cov, form=form,
                           bars=None)     # bars: lo que sale de propagar los ±
    make = registry().Quantity
    fit.fields = [name for name, *_ in params if not hasattr(fit, name)]      # en 'n*x', f.n son los datos
    for (name, value, se, *_), unit in zip(params, units):
        shown = [value if unit is None else make(value, unit)]
        if se is not None:
            shown.append(se if unit is None else make(value + se, unit) - make(value, unit))
        for field, quantity in zip((name, f"se_{name}"), shown):
            if field in fit.fields or not hasattr(fit, field):
                setattr(fit, field, quantity)
    return fit


def moved_fit(fit: SimpleNamespace, n: int, change: float) -> SimpleNamespace:
    """El ajuste con el valor de un parámetro (f.m) cambiado, para propagar su dispersión en la Hoja."""
    moved = SimpleNamespace(**vars(fit))
    (name, value, *_), unit = fit.params[n], fit.param_units[n]
    if name in fit.fields:
        setattr(moved, name, value + change if unit is None else registry().Quantity(value + change, unit))
    return moved


def _crit(conf: float, df: int) -> float | None:
    from scipy import stats

    _check(conf, "conf")
    if df == 0:
        return None
    return float(stats.t.ppf((1 + conf) / 2, df))


def fit_linear(x: list[float], y: list[float] | None = None,
               conf: float = 0.95, weighted: bool = False) -> SimpleNamespace:
    """Recta y = m·x + b con ± error típico de m y b, r y r²"""
    import sympy as sp

    xs, ys, data = _pairs(x, y, 2, weighted)
    m, b, cov, r = _line(xs, ys, data.w)
    params = _params(["m", "b"], (m, b), cov, _crit(conf, len(xs) - 2))
    r2, s = _quality(ys, m * xs + b, 2, data.w)
    expr = sp.Float(m) * sp.Symbol("x") + sp.Float(b)
    return _fit(tr("lineal"), expr, xs, ys, params, cov, conf, r2, s, data, [_unit(data, 1, -1), data.units[1]],
                r=r, form="poly")


def fit_poly(x: list[float], y: list[float] | None = None, degree: int = 2,
             conf: float = 0.95, weighted: bool = False) -> SimpleNamespace:
    """Polinomio de grado n: coeficientes a₀, a₁… ± error típico y r²"""
    import numpy as np
    import sympy as sp

    degree = int(degree)
    if degree < 1:
        raise ValueError(tr("El grado debe ser 1 o mayor"))
    xs, ys, data = _pairs(x, y, degree + 1, weighted)
    if len(xs) > degree + 1:
        coeffs, cov = np.polyfit(xs, ys, degree, w=data.w, cov=True)
        cov = cov[::-1, ::-1]
    else:
        coeffs, cov = np.polyfit(xs, ys, degree, w=data.w), None
    coeffs = coeffs[::-1]          # de a₀ a aₙ
    params = _params([f"a{i}" for i in range(degree + 1)], coeffs, cov, _crit(conf, len(xs) - degree - 1))
    r2, s = _quality(ys, np.polyval(coeffs[::-1], xs), degree + 1, data.w)
    X = sp.Symbol("x")
    expr = sum(sp.Float(c) * X**i for i, c in enumerate(coeffs))
    return _fit(tr("polinómico de grado {}", degree), expr, xs, ys, params, cov, conf, r2, s, data,
                [data.units[1], *(_unit(data, 1, -i) for i in range(1, degree + 1))], form="poly")


def _log_fit(model, xs, ys, data, ln_x: bool, conf: float, note: str) -> SimpleNamespace:
    """y = a·e^(b·x) o y = a·x^b, ajustando la recta de ln y frente a x o a ln x."""
    import numpy as np
    import sympy as sp

    if np.any(ys <= 0):
        raise ValueError(tr("El ajuste {} necesita y > 0 (se toma ln y)", model))
    if ln_x and np.any(xs <= 0):
        raise ValueError(tr("El ajuste {} necesita x > 0 (se toma ln x)", model))
    crit = _crit(conf, len(xs) - 2)
    lx, ly = (np.log(xs) if ln_x else xs), np.log(ys)
    w = None if data.w is None else data.w * ys       # u(ln y) = u(y)/y
    b, ln_a, cov, r = _line(lx, ly, w)
    a, b = float(np.exp(ln_a)), float(b)
    if cov is not None:
        cov = cov[::-1, ::-1] * np.outer([a, 1], [a, 1])   # de (ln a, b) a (a, b): σ(a) ≈ a·σ(ln a)
    params = _params(["a", "b"], (a, b), cov, crit)
    if cov is not None:
        margin = crit * params[0][2] / a
        params[0] = (*params[0][:3], a * float(np.exp(-margin)), a * float(np.exp(margin)))
    r2, s = _quality(ly, ln_a + b * lx, 2, w)
    X = sp.Symbol("x")
    expr = sp.Float(a) * (X ** sp.Float(b) if ln_x else sp.exp(sp.Float(b) * X))
    return _fit(model, expr, xs, ys, params, cov, conf, r2, s, data, [None if ln_x else data.units[1], None if ln_x else _unit(data, 0, -1)],
                r=r, note=note, form="power" if ln_x else "exp")


def fit_exp(x: list[float], y: list[float] | None = None,
            conf: float = 0.95, weighted: bool = False) -> SimpleNamespace:
    """Exponencial y = a·e^(b·x), linealizando ln y = ln a + b·x"""
    xs, ys, data = _pairs(x, y, 2, weighted)
    return _log_fit(tr("exponencial"), xs, ys, data, False, conf,
                    tr("ajuste linealizado: recta ln y = ln a + b·x (r, r² y s son los de la recta)"))


def fit_power(x: list[float], y: list[float] | None = None,
              conf: float = 0.95, weighted: bool = False) -> SimpleNamespace:
    """Potencial y = a·x^b, linealizando ln y = ln a + b·ln x"""
    xs, ys, data = _pairs(x, y, 2, weighted)
    return _log_fit(tr("potencial"), xs, ys, data, True, conf,
                    tr("ajuste linealizado: recta ln y = ln a + b·ln x (r, r² y s son los de la recta)"))


def fit_curve(model: str, x: list[float], y: list[float] | None = None,
              p0: list[float] | None = None, conf: float = 0.95,
              weighted: bool = False) -> SimpleNamespace:
    """Ajuste no lineal de un modelo en x: 'a*exp(-b*x) + c' (curve_fit)"""
    import numpy as np
    import sympy as sp
    from scipy.optimize import OptimizeWarning, curve_fit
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
    xs, ys, data = _pairs(x, y, len(names), weighted)
    start = [1.0] * len(names) if p0 is None else _data(p0)
    if len(start) != len(names):
        raise ValueError(tr("p0 debe tener {} valores ({})",
                            len(names), ', '.join(map(str, names))))
    f = sp.lambdify([X, *names], expr, "numpy")
    try:
        with warnings.catch_warnings():
            if len(xs) == len(names):         # sin puntos de más no hay dispersión, y ya se dice
                warnings.simplefilter("ignore", OptimizeWarning)
            values, cov = curve_fit(lambda xv, *p: f(xv, *p) * np.ones_like(xv), xs, ys, p0=start,
                                    sigma=None if data.w is None else 1 / data.w)
    except RuntimeError as error:
        raise ValueError(tr("curve_fit no converge: prueba otros valores iniciales con p0")) from error
    if len(xs) == len(names):
        cov = None
    elif not np.all(np.isfinite(cov)):
        raise ValueError(tr("No se pueden estimar los errores: faltan datos o sobran parámetros"))
    params = _params([str(n) for n in names], values, cov, _crit(conf, len(xs) - len(names)))
    r2, s = _quality(ys, f(xs, *values) * np.ones_like(xs), len(names), data.w)
    fitted = expr.subs({n: sp.Float(float(v)) for n, v in zip(names, values)})
    return _fit(tr("no lineal: {}", text.strip()), fitted, xs, ys, params, cov, conf, r2, s, data, form=expr)


def axis_label(name: str, unit) -> str:
    """'I [A]'; el nombre solo si no lleva unidad o si ya la tiene escrita"""
    from sextant.format import unit_label

    return name if unit is None or "[" in name or not unit_label(unit) else f"{name} [{unit_label(unit)}]"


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
                              xs=list(fit.x), ys=list(fit.y), ux=fit.ux, uy=fit.uy),
              SimpleNamespace(kind="line", style="main", label=fit.equation, tex=tex,
                              xs=xs.tolist(), ys=ys.tolist())]
    labels = tuple(axis_label(name, unit) for name, unit in zip((xlabel, ylabel), fit.data_units))
    result = SimpleNamespace(dim=2, labels=labels, tex_labels=labels,
                             series=series, view=None, file="",
                             title=tr("Ajuste {} · r² = {:.5g}", fit.model.split(':')[0], fit.r2))
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result


# --- La tabla de los datos ---

def short_name(name: str) -> str:
    """El nombre de una columna sin el de su CSV: d.V → V, d.V/d.I → V/I"""
    import re

    return re.sub(r"[A-Za-z_]\w*\.", "", name)


def data_table(*columns: list[float], digits: int = 0, names: tuple = ()) -> SimpleNamespace:
    """Tabla con los datos de varias columnas, su unidad y su ±: tabla_datos(V, I, V/I, cifras=2)"""
    from sextant.columns import is_array, is_column, pack
    from sextant.format import electric, unit_label

    if not columns or not all(map(is_column, columns)):
        raise ValueError(tr("tabla_datos necesita columnas: tabla_datos(V, I)"))
    if digits not in (0, 1, 2):
        raise ValueError(tr("La incertidumbre se enseña con 1 o 2 cifras: cifras=2"))
    names = [*names, *[""] * (len(columns) - len(names))]
    short = [short_name(name) for name in names]
    names = short if len(set(short) - {""}) == len([name for name in short if name]) else names      # d.V y e.V
    rows = max(map(len, columns))
    found = []
    for n, (column, name) in enumerate(zip(columns, names), 1):
        file = getattr(column, "file", "")
        if len(column) != rows and not file:
            raise ValueError(tr("Las columnas no tienen los mismos datos: una tiene {} y la otra, {}", rows, len(column)))
        u, unit = getattr(column, "u_rows", None), None
        column = pack(column) if type(column) is list else column
        if is_array(column):
            shown = electric(column)
            make = registry().Quantity
            scale = (make(1.0, column.units) - make(0.0, column.units)).to((make(1.0, shown.units) - make(0.0, shown.units)).units)
            u = None if u is None else [x * scale.magnitude for x in u]
            values, unit = shown.magnitude.tolist(), unit_label(shown.units)
        else:
            values = _floats(column)
        lost = [float("nan")] * (rows - len(values))
        found.append(SimpleNamespace(name=name or tr("columna {}", n), values=values + lost, u=u and [*u, *lost], unit=unit or ""))
    return SimpleNamespace(stat="data_table", columns=found, rows=rows, digits=digits,
                           without_u=[n for n, c in enumerate(found) if c.u is None])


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
