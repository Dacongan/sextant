"""Números complejos y fasores. Ángulos en grados hacia el usuario.

Aceptan números o cantidades Pint (`(3+4j) [Ω]`, `230 [V]`): con unidad, el
módulo y el resultado la conservan. El ángulo que devuelve `polar` es un número en
grados; el que recibe `rect` puede llevar unidad (`30 [deg]`, `0.52 [rad]`).
"""

from cmath import phase
from math import cos, degrees, radians, sin

from sextant.i18n import tr

CATEGORY = tr("Complejos")   # categoría del menú de funciones (Ctrl+F en la Hoja)
CATEGORY_ORDER = 30      # su posición en el menú

BAD_ANGLE = tr("El ángulo va en grados o en radianes: 30, 30 [deg] o 0.52 [rad]")


def _number(z) -> complex:
    """El número de z, sin su unidad si es una cantidad Pint."""
    return complex(z.magnitude if hasattr(z, "units") else z)


def _degrees(angle) -> float:
    """El ángulo en grados: sin unidad ya lo está; con unidad de ángulo, se convierte."""
    if not hasattr(angle, "units"):
        return angle
    from sextant.modules.units import is_angle

    unit = str(angle.units)
    if is_angle(unit):
        return angle.to("degree").magnitude
    if angle.unitless and (unit == "dimensionless" or "/" in unit):
        return angle.to("dimensionless").magnitude  # un cociente, como 30*P1/P2
    raise ValueError(BAD_ANGLE)  # voltios, %...


def polar(z: complex) -> tuple[float, float]:
    """Binómica → polar (módulo, ángulo en grados)"""
    return abs(z), degrees(phase(_number(z)))


def rect(r: float, ang_deg: float) -> complex:
    """Polar → binómica"""
    a = radians(_degrees(ang_deg))
    return r * complex(cos(a), sin(a))  # r puede llevar unidad: el resultado la conserva


def par(*z: complex) -> complex:
    """Impedancias en paralelo: 1 / (1/Z1 + 1/Z2 + ...)"""
    if not z:
        raise ValueError(tr("Hace falta al menos una impedancia"))
    if any(zi == 0 for zi in z):
        return 0j  # una rama en cortocircuito anula el paralelo
    total = sum(1 / zi for zi in z)
    if total == 0:
        raise ValueError(tr("Resonancia: las admitancias se anulan (impedancia infinita)"))
    return 1 / total


def power(v: complex, i: complex) -> complex:
    """Potencia compleja S = V·I* (fasores eficaces): P + jQ"""
    conjugate = i.conjugate() if hasattr(i, "units") else complex(i).conjugate()
    return v * conjugate


def roots(z: complex, n: int) -> list[complex]:
    """Las n raíces n-ésimas de z"""
    if n < 1:
        raise ValueError(tr("n debe ser un entero positivo"))
    r, ang = polar(z)
    return [rect(r ** (1 / n), (ang + 360 * k) / n) for k in range(n)]
