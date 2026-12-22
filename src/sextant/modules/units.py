"""Unidades con Pint: registro común y lectura de valores como "10bar" o "300C".

Pint se importa en diferido (la primera vez que hace falta) para no frenar el
arranque de la interfaz, que importa todos los módulos al abrirse.
"""

import re
from functools import cache
from threading import Lock
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pint

# En una temperatura, "C" y "F" son grados (para Pint serían culombios y faradios).
# "ºC" con el ordinal del teclado español; "°C" ya lo entiende Pint.
TEMPERATURE_UNITS = {"C": "degC", "ºC": "degC", "F": "degF", "ºF": "degF"}

# Número al principio del texto (admite coma decimal) y unidad detrás.
NUMBER_AND_UNIT = re.compile(r"^\s*([-+]?(?:\d+[.,]?\d*|[.,]\d+)(?:[eE][-+]?\d+)?)\s*(.*?)\s*$")


# Las pestañas calculan en hilos. Sin esto, dos hilos que piden el registro a la vez al
# arrancar crean uno cada uno, y Pint no deja operar con cantidades de registros distintos.
REGISTRY_LOCK = Lock()


def registry() -> "pint.UnitRegistry":
    """Registro de unidades de Pint, compartido por todo Sextant."""
    with REGISTRY_LOCK:
        return _new_registry()


@cache
def _new_registry() -> "pint.UnitRegistry":
    import pint

    # Permite operar con °C (por ejemplo, cp * ΔT) pasando a kelvin por dentro.
    ureg = pint.UnitRegistry(autoconvert_offset_to_baseunit=True)
    # Potencia reactiva: para Pint es lo mismo que VA y W (misma dimensión).
    ureg.define("volt_ampere_reactive = volt * ampere = VAr = var = VAR")
    return ureg


def Q_(value: float, unit: str) -> "pint.Quantity":
    """Cantidad con unidad: Q_(10, "bar")"""
    return registry().Quantity(value, unit)


def _unit_text(unit: str, temperature: bool) -> str:
    """Traduce la unidad que escribe el usuario a la que entiende Pint."""
    if temperature and unit in TEMPERATURE_UNITS:
        return TEMPERATURE_UNITS[unit]
    # "kJ/kg·K" significa kJ/(kg·K): todo lo que va tras la barra está dividiendo.
    if "/" in unit:
        top, bottom = unit.split("/", 1)
        return f"{top}/({bottom.replace('·', '*')})"
    return unit.replace("·", "*")


def quantity(value: "float | str | pint.Quantity", default_unit: str) -> "pint.Quantity":
    """Número, texto ("10bar", "300 C") o cantidad → cantidad Pint con unidades compatibles"""
    ureg = registry()
    default = ureg.Quantity(0, default_unit)
    temperature = default.dimensionality == ureg.kelvin.dimensionality

    if isinstance(value, ureg.Quantity):
        result = value
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        result = ureg.Quantity(value, default_unit)
    elif isinstance(value, str):
        match = NUMBER_AND_UNIT.match(value)
        if not match:
            raise ValueError(f"No entiendo el valor «{value}». Ejemplos: 10, 10bar, 300 C")
        number = float(match.group(1).replace(",", "."))
        unit = match.group(2) or default_unit
        try:
            result = ureg.Quantity(number, _unit_text(unit, temperature))
        except Exception:
            raise ValueError(f"Unidad desconocida: {unit}") from None
    else:
        raise ValueError(f"Valor no válido: {value!r}")

    if result.dimensionality != default.dimensionality:
        raise ValueError(f"«{value}» no tiene unidades compatibles con {default_unit}")
    return result


# "C" o "ºC" dentro de una unidad compuesta (kJ/kg·C) es un salto de temperatura.
CELSIUS_IN_UNIT = re.compile(r"(?<![A-Za-z])[º°]?C(?![A-Za-z])")


# Entre corchetes, "F" sola es faradio; Fahrenheit se escribe [ºF] o [°F].
BRACKET_TEMPERATURES = {"C": "degC", "ºC": "degC", "°C": "degC", "ºF": "degF", "°F": "degF"}


def parse_unit(text: str) -> "pint.Unit":
    """Unidad escrita entre corchetes ("bar", "kJ/kg·K", "C", "uF") → unidad de Pint"""
    text = text.strip()
    if text in BRACKET_TEMPERATURES:
        pint_text = BRACKET_TEMPERATURES[text]
    else:
        pint_text = _unit_text(CELSIUS_IN_UNIT.sub("delta_degC", text), temperature=False)
    try:
        return registry().Unit(pint_text)
    except Exception:
        raise ValueError(f"Unidad desconocida: {text}") from None


def with_unit(value, unit: str) -> "pint.Quantity":
    """unidad(10, 'bar') pone la unidad; si el valor ya tiene una, lo convierte"""
    target = parse_unit(unit)
    ureg = registry()
    if isinstance(value, ureg.Quantity):
        try:
            return value.to(target)
        except Exception:
            raise ValueError(f"No se puede pasar {value.units:~P} a {unit}") from None
    return ureg.Quantity(value, target)
