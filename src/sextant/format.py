"""Cómo se muestra cada tipo de resultado (texto plano, sin colores)."""

import cmath
import math

# Por debajo de esta fracción del módulo, una parte real o imaginaria se toma como 0
# (así exp(j*pi) se ve como -1 y no como -1 + 1.2246e-16j).
TINY = 1e-12


def _number(value: float) -> str:
    """Número real con 5 cifras significativas."""
    if math.isfinite(value) and value == int(value) and abs(value) < 1e15:
        return str(int(value))
    return f"{value:.5g}"


def _complex(z: complex) -> str:
    """Complejo en binómica y polar: 10 + 5j  =  11.180 ∠ 26.57°"""
    size = abs(z)
    re = 0.0 if abs(z.real) <= TINY * size else z.real
    im = 0.0 if abs(z.imag) <= TINY * size else z.imag
    if im == 0:
        return _number(re)

    if re == 0:
        binomial = f"{_number(im)}j"
    else:
        sign = "-" if im < 0 else "+"
        binomial = f"{_number(re)} {sign} {_number(abs(im))}j"
    angle = math.degrees(cmath.phase(complex(re, im)))
    return f"{binomial}  =  {size:#.5g} ∠ {angle:.2f}°"


def is_sympy(value) -> bool:
    """True si el valor (o algún elemento de una lista/tupla/dict) es de SymPy."""
    if isinstance(value, dict):
        return any(is_sympy(k) or is_sympy(v) for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return any(is_sympy(v) for v in value)
    return type(value).__module__.startswith("sympy")


def _approx(value) -> str | None:
    """Aproximación decimal de un resultado de SymPy, o None si no aporta nada."""
    import sympy as sp

    if isinstance(value, (list, tuple)):
        parts = [_approx(v) for v in value]
        if all(p is None for p in parts):
            return None
        shown = [p if p is not None else str(v) for p, v in zip(parts, value)]
        return "[" + ", ".join(shown) + "]"
    if not isinstance(value, sp.Basic) or not value.is_number:
        return None
    if isinstance(value, (sp.Integer, sp.Float)):
        return None
    return _complex(complex(value))


def _round_floats(value):
    """Los decimales de SymPy (también dentro de expresiones y listas) con 5 cifras."""
    import sympy as sp

    if isinstance(value, (list, tuple)):
        return type(value)(_round_floats(v) for v in value)
    if isinstance(value, (sp.Basic, sp.MatrixBase)):
        return value.xreplace({f: sp.Float(f, 5) for f in value.atoms(sp.Float)})
    return value


def _sympy(value) -> str:
    """Forma exacta (pretty print) y, si es un número, su valor decimal."""
    import sympy as sp

    if isinstance(value, sp.Float):
        return _number(float(value))
    exact = sp.pretty(_round_floats(value), use_unicode=True)
    approx = _approx(value)
    if approx is None:
        return exact
    return f"{exact}\n≈ {approx}"


def format_result(value) -> str:
    """Convierte cualquier resultado en el texto que ve el usuario."""
    if value is None:
        return ""
    if type(value).__module__ == "numpy" and hasattr(value, "tolist"):
        value = value.tolist()
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _number(value)
    if isinstance(value, complex):
        return _complex(value)
    if is_sympy(value):
        return _sympy(value)
    if isinstance(value, list):
        return "[" + ", ".join(format_result(v) for v in value) + "]"
    if isinstance(value, tuple):
        return "(" + ", ".join(format_result(v) for v in value) + ")"
    if isinstance(value, dict):
        items = [f"{k}: {format_result(v)}" for k, v in value.items()]
        return "{" + ", ".join(items) + "}"
    return str(value)
