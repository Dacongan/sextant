"""Números complejos y fasores. Ángulos en grados hacia el usuario."""

from cmath import phase
from math import cos, degrees, radians, sin

CATEGORY = "Complejos"   # categoría del menú de funciones (Ctrl+F en la Hoja)
CATEGORY_ORDER = 30      # su posición en el menú


def polar(z: complex) -> tuple[float, float]:
    """Binómica → polar (módulo, ángulo en grados)"""
    return abs(z), degrees(phase(z))


def rect(r: float, ang_deg: float) -> complex:
    """Polar → binómica"""
    a = radians(ang_deg)
    return complex(r * cos(a), r * sin(a))


def par(*z: complex) -> complex:
    """Impedancias en paralelo: 1 / (1/Z1 + 1/Z2 + ...)"""
    if not z:
        raise ValueError("Hace falta al menos una impedancia")
    if any(zi == 0 for zi in z):
        return 0j  # una rama en cortocircuito anula el paralelo
    total = sum(1 / zi for zi in z)
    if total == 0:
        raise ValueError("Resonancia: las admitancias se anulan (impedancia infinita)")
    return 1 / total


def power(v: complex, i: complex) -> complex:
    """Potencia compleja S = V·I* (fasores eficaces): P + jQ"""
    return v * complex(i).conjugate()


def roots(z: complex, n: int) -> list[complex]:
    """Las n raíces n-ésimas de z"""
    if n < 1:
        raise ValueError("n debe ser un entero positivo")
    r, ang = polar(z)
    return [rect(r ** (1 / n), (ang + 360 * k) / n) for k in range(n)]
