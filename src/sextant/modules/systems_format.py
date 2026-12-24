"""Cómo se muestran los resultados de systems.py: los pasos de Gauss-Jordan y los autovalores.

det, inv y rank devuelven números o matrices de SymPy: los muestra format.py.
"""

import re
from types import SimpleNamespace

from sextant.format import columns, electric, number, unit_label
from sextant.format import format_result as show
from sextant.i18n import tr

SUBSCRIPTS = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")

UNITS_LINE = tr("Unidades: A, {}; b, {}; x, {}")
NO_UNIT = tr("sin unidad")


def _text(value) -> str:
    """Elemento exacto en una línea: 3/2, sqrt(2), 1/5 - 2j/5..."""
    text = re.sub(r"\bI\b", "j", str(value).replace("**", "^"))
    return text.replace("*j", "j").replace("*", "·")


def _unit(unit) -> str:
    """Nombre de la unidad de una solución; V/Ω se lee como A si no hay que cambiar el número."""
    from sextant.modules.units import registry

    named = electric(registry().Quantity(1.0, unit))
    return unit_label(named.units if abs(named.magnitude - 1) < 1e-9 else unit)


def _value(text: str, unit) -> str:
    """Un valor ya escrito, con su unidad detrás: 5 m, (5 - 2·t₁) m"""
    if unit is None or not text:
        return text
    return f"({text}) {_unit(unit)}" if " " in text else f"{text} {_unit(unit)}"


def _numbers(solution: list) -> list:
    """Los elementos de la solución sin su unidad."""
    return [getattr(v, "magnitude", v) for v in solution]


def _approx(value) -> str:
    """Valor decimal de un autovalor con raíces (sqrt(33)/2 → 2.8723); "" si ya es exacto y simple."""
    import sympy as sp

    if not value.is_number or not value.atoms(sp.Pow, sp.Function):
        return ""
    z = complex(value)
    if z.imag == 0:
        return number(z.real)
    sign = "-" if z.imag < 0 else "+"
    return f"{number(z.real)} {sign} {number(abs(z.imag))}j"


def _matrix(M, cols: int, augmented: bool) -> str:
    """Matriz alineada; con b, una barra │ antes de la última columna."""
    rows = []
    for r in range(M.rows):
        row = [_text(M[r, c]) for c in range(cols)]
        if augmented:
            row += ["│", _text(M[r, cols])]
        rows.append(row)
    return columns(rows, right=True)


def _unknown(i: int) -> str:
    return f"x{str(i + 1).translate(SUBSCRIPTS)}"


def _title(r: SimpleNamespace) -> str:
    """Primera línea (la que sale en la columna de la Hoja)."""
    if not r.augmented:
        return tr("Forma escalonada reducida (rango {})", r.rank)
    if r.kind == "determinado":
        x = "(" + ", ".join(_text(v) for v in _numbers(r.solution)) + ")"
        if r.unit is not None:
            x += f" {_unit(r.unit)}"
        return f"x = {x}  (Gauss-Jordan)"
    if r.kind == "indeterminado":
        n = len(r.params)
        if n == 1:
            return tr("Compatible indeterminado: 1 parámetro")
        return tr("Compatible indeterminado: {} parámetros", n)
    return tr("Incompatible: sin solución")


def _gauss(r: SimpleNamespace) -> str:
    lines = [_title(r), "", tr("Matriz ampliada [A│b]") if r.augmented else tr("Matriz A"),
             _matrix(r.start, r.cols, r.augmented)]
    if r.augmented and (r.unit_a is not None or r.unit_b is not None):
        names = [NO_UNIT if u is None else _unit(u) for u in (r.unit_a, r.unit_b, r.unit)]
        lines.append(UNITS_LINE.format(*names))
    for i, (ops, M) in enumerate(r.steps, start=1):
        lines += ["", f"{i}) " + ",   ".join(ops), _matrix(M, r.cols, r.augmented)]
    if not r.steps:
        lines += ["", tr("Ya está en forma escalonada reducida")]
    if not r.augmented:
        return "\n".join(lines)

    lines += ["", tr("rango A = {}, rango [A│b] = {}, incógnitas = {}", r.rank, r.rank_ab, r.cols)]
    if r.kind == "incompatible":
        lines.append(tr("Rangos distintos: sistema incompatible"))
        return "\n".join(lines)
    if r.kind == "indeterminado":
        lines.append(tr("Rango menor que el número de incógnitas: compatible indeterminado"))
    else:
        lines.append(tr("Rango igual al número de incógnitas: compatible determinado"))
    lines += [f"{_unknown(i)} = {_value(_text(v), r.unit)}"
              for i, v in enumerate(_numbers(r.solution))]
    if r.reference is not None:
        lines += ["", f"{r.ref_name}: {show(r.reference)}",
                  tr("error máximo = {}", show(r.error))]
    return "\n".join(lines)


def _vector(v) -> str:
    return "(" + ", ".join(_text(x) if hasattr(x, "free_symbols") else show(x)
                           for x in v) + ")"


def _eigen(r: SimpleNamespace) -> str:
    title = (tr("Autovalores (exactos)") if r.exact else
             tr("Autovalores (numéricos, numpy.linalg.eig)"))
    rows = [["λ", "≈", "mult.", tr("autovectores")]]
    for value, mult, vectors in r.eigen:
        exact = _value(_text(value) if r.exact else show(value), r.unit)
        approx = _value(_approx(value), r.unit) if r.exact else ""
        rows.append([exact, approx, str(mult), "  ".join(_vector(v) for v in vectors)])
    if not any(row[1] for row in rows[1:]):
        rows = [[row[0], *row[2:]] for row in rows]
    return title + "\n" + columns(rows)


def format_result(value) -> str | None:
    """Texto de un resultado de gauss() o eigen(); None si el valor no es de systems.py."""
    if not isinstance(value, SimpleNamespace):
        return None
    if hasattr(value, "steps") and hasattr(value, "rref"):
        return _gauss(value)
    if hasattr(value, "eigen"):
        return _eigen(value)
    return None
