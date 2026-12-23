"""Cómo se muestra un elemento de elements.py. La primera línea es el resumen de la Hoja."""

from types import SimpleNamespace

from sextant.format import EMPTY, columns, number, quantity_text
from sextant.i18n import data_text, tr
from sextant.modules.elements import SOURCES

BLOCK_F = tr("bloque f (sin grupo)")
MEASURED = data_text("medido")
NO_MASS = tr("[{}] (radiactivo, sin masa estándar)")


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

    energy = text(e.IE) + (f"  ({e.IE_kind})" if e.IE_kind not in ("", MEASURED) else "")
    group = BLOCK_F if e.group is None else tr("{}, bloque {}", e.group, e.block)
    return [
        (tr("Número atómico"), str(e.Z)), (tr("Masa atómica"), mass_text(e)),
        (tr("Grupo"), group), (tr("Periodo"), str(e.period)), (tr("Tipo"), e.category),
        (tr("Estado a 25 °C"), e.state), (tr("Configuración"), e.config),
        (tr("Estados de oxidación"), e.oxidation or EMPTY),
        (tr("Electronegatividad"), EMPTY if e.EN is None else f"{number(e.EN)} (Pauling)"),
        (tr("Radio de Van der Waals"), text(e.radius)), (tr("Energía de ionización"), energy),
        (tr("Afinidad electrónica"), text(e.EA)), (tr("Punto de fusión"), _temperature(e.Tm)),
        (tr("Punto de ebullición"), _temperature(e.Tb)), (tr("Densidad"), text(e.rho)),
        (tr("Descubrimiento"), e.year or EMPTY),
    ]


def format_result(value) -> str | None:
    """Texto de un elemento, o None si el resultado no es de elements.py."""
    if not (hasattr(value, "symbol") and hasattr(value, "config")):
        return None
    return "\n".join([
        f"{value.symbol} · {value.name} · Z = {value.Z} · {mass_text(value)}",
        columns([list(row) for row in element_rows(value)]),
        *[tr("Fuente ({}): {}", what.lower(), source) for what, source in SOURCES]])
