"""Cómo se muestra un elemento de elements.py. La primera línea es el resumen de la Hoja."""

from types import SimpleNamespace

from sextant.format import EMPTY, columns, number, quantity_text
from sextant.modules.elements import SOURCES

BLOCK_F = "bloque f (sin grupo)"
NO_MASS = "[{}] (radiactivo, sin masa estándar)"


def mass_text(e: SimpleNamespace) -> str:
    return NO_MASS.format(e.mass_number) if e.mass is None else quantity_text(e.mass)


def _temperature(q) -> str:
    if q is None:
        return EMPTY
    return f"{quantity_text(q)}  ({number(round(q.magnitude - 273.15, 2))} °C)"


def element_rows(e: SimpleNamespace) -> list[tuple[str, str]]:
    """(nombre, valor) de todas las propiedades; las usa también la pantalla."""
    def text(q):
        return EMPTY if q is None else quantity_text(q)

    energy = text(e.IE) + (f"  ({e.IE_kind})" if e.IE_kind not in ("", "medido") else "")
    group = BLOCK_F if e.group is None else f"{e.group}, bloque {e.block}"
    return [
        ("Número atómico", str(e.Z)), ("Masa atómica", mass_text(e)),
        ("Grupo", group), ("Periodo", str(e.period)), ("Tipo", e.category),
        ("Estado a 25 °C", e.state), ("Configuración", e.config),
        ("Estados de oxidación", e.oxidation or EMPTY),
        ("Electronegatividad", EMPTY if e.EN is None else f"{number(e.EN)} (Pauling)"),
        ("Radio de Van der Waals", text(e.radius)), ("Energía de ionización", energy),
        ("Afinidad electrónica", text(e.EA)), ("Punto de fusión", _temperature(e.Tm)),
        ("Punto de ebullición", _temperature(e.Tb)), ("Densidad", text(e.rho)),
        ("Descubrimiento", e.year or EMPTY),
    ]


def format_result(value) -> str | None:
    """Texto de un elemento, o None si el resultado no es de elements.py."""
    if not (hasattr(value, "symbol") and hasattr(value, "config")):
        return None
    return "\n".join([
        f"{value.symbol} · {value.name} · Z = {value.Z} · {mass_text(value)}",
        columns([list(row) for row in element_rows(value)]),
        *[f"Fuente ({what.lower()}): {source}" for what, source in SOURCES]])
