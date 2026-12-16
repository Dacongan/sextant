"""Estadística con scipy.stats: normal, t, χ² y F; descriptiva, intervalos de confianza
y contrastes de hipótesis.

Los datos se dan como lista o como fila o columna de la Hoja ([1 2 3] o [1; 2; 3]).
Los intervalos y contrastes aceptan también el resumen de la muestra (mean, s, n).
"""

from math import sqrt
from types import SimpleNamespace

TAB_NAME = "Estadística"
TAB_ORDER = 70


# --- Datos ---

def _data(values) -> list[float]:
    """Lista, tupla o fila/columna de SymPy → lista de floats."""
    shape = getattr(values, "shape", None)
    if shape is not None and len(shape) == 2 and min(shape) > 1:
        raise ValueError("Los datos deben ser una fila o una columna, no una matriz")
    if hasattr(values, "tolist"):
        values = values.tolist()
    flat = []
    for v in values:
        flat.extend(v if isinstance(v, (list, tuple)) else [v])
    try:
        return [float(v) for v in flat]
    except TypeError as error:
        raise ValueError("Los datos deben ser números (sin unidades)") from error


def _sample(data, mean, s, n) -> tuple[float, float, int]:
    """(media, s, n) de los datos o del resumen dado."""
    if data is not None:
        values = _data(data)
        if len(values) < 2:
            raise ValueError("Hacen falta al menos 2 datos")
        import numpy as np

        return float(np.mean(values)), float(np.std(values, ddof=1)), len(values)
    if mean is None or s is None or n is None:
        raise ValueError("Da los datos o el resumen de la muestra (mean, s y n)")
    if n < 2:
        raise ValueError("n debe ser al menos 2")
    return float(mean), float(s), int(n)


def _spread(data, s, n) -> tuple[float, int]:
    """(s, n) de los datos o del resumen dado (sin la media)."""
    if data is None and (s is None or n is None):
        raise ValueError("Da los datos o el resumen de la muestra (s y n)")
    _, s, n = _sample(data, 0, s, n)
    return s, n


def _check(value: float, name: str) -> None:
    if not 0 < value < 1:
        raise ValueError(f"{name} debe estar entre 0 y 1 (no {value})")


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

    name = "Normal estándar" if (mu, sigma) == (0, 1) else f"Normal(μ={mu}, σ={sigma})"
    return _probability(stats.norm(mu, sigma), x, name, "Z" if (mu, sigma) == (0, 1) else "X")


def zq(p: float, mu: float = 0, sigma: float = 1) -> float:
    """Normal inversa: z con P(Z ≤ z) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.norm.ppf(p, mu, sigma))


def t_dist(t: float, df: float) -> SimpleNamespace:
    """t de Student: P(T ≤ t), colas y densidad"""
    from scipy import stats

    return _probability(stats.t(df), t, f"t de Student ({df:g} g.l.)", "T")


def tq(p: float, df: float) -> float:
    """t de Student inversa: t con P(T ≤ t) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.t.ppf(p, df))


def chi2(x: float, df: float) -> SimpleNamespace:
    """χ²: P(X ≤ x), colas y densidad"""
    from scipy import stats

    return _probability(stats.chi2(df), x, f"χ² ({df:g} g.l.)", "χ²")


def chi2q(p: float, df: float) -> float:
    """χ² inversa: x con P(X ≤ x) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.chi2.ppf(p, df))


def f_dist(x: float, df1: float, df2: float) -> SimpleNamespace:
    """F de Snedecor: P(F ≤ x), colas y densidad"""
    from scipy import stats

    return _probability(stats.f(df1, df2), x, f"F ({df1:g}, {df2:g} g.l.)", "F")


def fq(p: float, df1: float, df2: float) -> float:
    """F inversa: x con P(F ≤ x) = p"""
    from scipy import stats

    _check(p, "p")
    return float(stats.f.ppf(p, df1, df2))


# --- Descriptiva ---

def describe(data: list[float]) -> SimpleNamespace:
    """Media, desviación típica, mediana, cuartiles…"""
    import numpy as np

    values = _data(data)
    if len(values) < 2:
        raise ValueError("Hacen falta al menos 2 datos")
    s = float(np.std(values, ddof=1))
    q1, median, q3 = (float(q) for q in np.percentile(values, [25, 50, 75]))
    return SimpleNamespace(stat="describe", n=len(values), mean=float(np.mean(values)),
                           s=s, var=s**2, se=s / sqrt(len(values)), median=median,
                           q1=q1, q3=q3, min=min(values), max=max(values))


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
        raise ValueError("x debe estar entre 0 y n")
    p_hat = x / n
    p = (1 + conf) / 2
    crit = float(stats.norm.ppf(p))
    se = sqrt(p_hat * (1 - p_hat) / n)
    note = ""
    if min(n * p_hat, n * (1 - p_hat)) < 5:
        note = "n·p̂ o n·(1 − p̂) < 5: la aproximación normal no es fiable"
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
        raise ValueError("alt debe ser 'two-sided' (≠), 'less' (<) o 'greater' (>)")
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
    return _test(stats.t(n - 1), (mean - mu0) / (s / sqrt(n)), "t", f"t con {n - 1} g.l.",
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
    return _test(stats.chi2(n - 1), value, "χ²", f"χ² con {n - 1} g.l.",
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
        se, name = sqrt(pooled * (1 / n1 + 1 / n2)), f"t con {df} g.l. (varianzas iguales)"
    else:
        df = (a + b) ** 2 / (a**2 / (n1 - 1) + b**2 / (n2 - 1))
        se, name = sqrt(a + b), f"t con {df:.4g} g.l. (Welch)"
    return _test(stats.t(df), (mean1 - mean2) / se, "t", name, "μ₁ − μ₂", "0", alt, alpha)


def test_two_variances(data1: list[float] | None = None, data2: list[float] | None = None,
                       alt: str = "two-sided", alpha: float = 0.05,
                       s1: float | None = None, n1: int | None = None,
                       s2: float | None = None, n2: int | None = None) -> SimpleNamespace:
    """Contraste de dos varianzas (F = s₁²/s₂²)"""
    from scipy import stats

    s1, n1 = _spread(data1, s1, n1)
    s2, n2 = _spread(data2, s2, n2)
    return _test(stats.f(n1 - 1, n2 - 1), s1**2 / s2**2, "F", f"F con ({n1 - 1}, {n2 - 1}) g.l.",
                 "σ₁²/σ₂²", "1", alt, alpha)
