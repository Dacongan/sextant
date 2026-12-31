"""Unidades con Pint: registro común y lectura de valores como "10bar" o "300C".

Pint se importa en diferido (la primera vez que hace falta) para no frenar el
arranque de la interfaz, que importa todos los módulos al abrirse.
"""

import re
from functools import cache
from threading import Lock
from typing import TYPE_CHECKING

from sextant.i18n import tr

if TYPE_CHECKING:
    import pint

# En una temperatura, "C" y "F" son grados (para Pint serían culombios y faradios).
# "ºC" con el ordinal del teclado español; "°C" ya lo entiende Pint.
TEMPERATURE_UNITS = {"C": "degC", "ºC": "degC", "F": "degF", "ºF": "degF"}

# Escalas de converttemp.
TEMPERATURE_SCALES = {**TEMPERATURE_UNITS, "°C": "degC", "°F": "degF", "K": "kelvin",
                      "R": "degR", "ºR": "degR", "°R": "degR"}

# Unidades que Pint no trae, o que entiende como otra cosa (cfm sería un centifermi).
# Formato de Pint: nombre = valor = símbolo que se muestra = otras formas de escribirla.
NEW_UNITS = [
    "volt_ampere_reactive = volt * ampere = VAr = var = VAR",   # para Pint, igual que VA y W
    "caballo_vapor = 75 * force_kilogram * meter / second = CV = cv = PS",
    "tonelada_refrigeracion = 12000 * Btu / hour = TR = tonref",
    "frigoria = kilocalorie = frig = fg = frigoría = frigorías",
    "tonelada_equivalente_petroleo = 1e10 * international_calorie = tep",
    "million_btu = 1e6 * Btu = MMBtu = MMBTU",
    "cubic_foot_per_minute = foot ** 3 / minute = cfm = CFM",
    "gallon_per_minute = gallon / minute = gpm = GPM",
    "metro_columna_agua = meter_H2O = mca",
    "milimetro_columna_agua = 1e-3 * meter_H2O = mmca",
    "barril_petroleo = 42 * gallon = bbl_oil",
    "pound_mole = 453.59237 * mole = lbmol",
    "part_per_billion = 1e-9 = ppb",
    "clo_unit = 0.155 * kelvin * meter ** 2 / watt = clo",      # aislamiento de la ropa
    "met_unit = 58.2 * watt / meter ** 2 = met",                # actividad metabólica
]

# Otras formas de escribir una unidad que ya existe.
SYNONYMS = {
    "R": "degR", "ºR": "degR", "ºF": "delta_degF", "ΔC": "delta_degC", "ΔºC": "delta_degC",
    "ΔF": "delta_degF", "ΔºF": "delta_degF", "º": "degree",
    "psia": "psi", "bara": "bar", "kp": "kgf", "kgm": "(kgf*m)",
    "Nm": "(N*m)", "kNm": "(kN*m)", "MNm": "(MN*m)",
    "btu": "Btu", "HP": "hp", "RPM": "rpm", "rev": "revolution", "lpm": "(L/min)",
    "lbm": "lb", "tn": "tonne", "LT": "long_ton",
    "bbl": "bbl_oil", "galUS": "gallon", "galUK": "imperial_gallon", "cuft": "(ft^3)",
    "nudo": "knot", "nudos": "knot", "NM": "nautical_mile", "milla": "mile", "millas": "mile",
    "gn": "g_0", "gee": "g_0", "día": "day", "días": "day", "año": "year", "años": "year",
    "kgK": "(kg*K)", "molK": "(mol*K)", "kmolK": "(kmol*K)", "m2K": "(m^2*K)", "m²K": "(m^2*K)",
}
WORD = re.compile(r"(?<!°)[^\W\d]\w*")

# «m3», «cm2», «s2»: longitudes y segundos con el exponente pegado, sin ^.
PLAIN_POWER = re.compile(r"(?<!\w)(km|dm|cm|mm|um|µm|μm|m|in|ft|yd|mi|s)([234])(?!\w)")
# «kJ/kg-K»: como en EES, el guion entre dos unidades multiplica.
EES_DASH = re.compile(r"(?<=[\w)])-(?=[^\W\d])")

# Presiones manométricas: pasarlas a bar o psi sin sumar la atmósfera daría un valor falso.
GAUGE_UNITS = {"barg": "bar", "mbarg": "mbar", "psig": "psi", "kPag": "kPa", "MPag": "MPa"}

# Cálculos con una matriz n×n de SymPy → exponente que lleva la unidad en el resultado.
# Sin esto, Pint llama al método de la matriz y pierde la unidad sin avisar.
MATRIX_POWERS = {
    "inv": lambda n: -1,
    "pinv": lambda n: -1,
    "det": lambda n: n,
    "adjugate": lambda n: n - 1,
    "norm": lambda n: 1,
}
# Métodos que solo sacan una parte de la matriz: la unidad no cambia.
MATRIX_PARTS = ("row", "col")

OFFSET_MATRIX = tr("Una matriz en {} no se puede operar así, porque el resultado dependería del "
                 "cero de la escala: escribe las temperaturas en K")

# Número al principio del texto (admite coma decimal) y unidad detrás.
NUMBER_AND_UNIT = re.compile(r"^\s*([-+]?(?:\d+[.,]?\d*|[.,]\d+)(?:[eE][-+]?\d+)?)\s*(.*?)\s*$")


# Las pantallas calculan en hilos. Sin esto, dos hilos que piden el registro a la vez al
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
    for definition in NEW_UNITS:
        ureg.define(definition)
    ureg.Quantity.__rmul__ = _left_product
    ureg.Quantity._op_priority = 20   # en A*F, SymPy le cede la cuenta a la cantidad
    for name, power in MATRIX_POWERS.items():
        setattr(ureg.Quantity, name, _matrix_method(name, power))
    for name in MATRIX_PARTS:
        setattr(ureg.Quantity, name, _matrix_method(name))
    ureg.Quantity.__str__ = ureg.Quantity.__repr__ = _text
    long_text = ureg.Quantity.__format__
    ureg.Quantity.__format__ = lambda q, spec: long_text(q, spec) if "~" in spec else _text(q, spec)
    ureg.Quantity.H = property(lambda q: type(q)(q.magnitude.H, q.units))
    return ureg


def _text(q: "pint.Quantity", spec: str = "") -> str:
    """Una cantidad dentro de un mensaje: «30 kW», y no «30 kilowatt» ni «0.5 dimensionless»"""
    from sextant.format import unit_label

    return f"{q.magnitude:{spec}} {unit_label(q.units)}".rstrip()


def _left_product(q: "pint.Quantity", left) -> "pint.Quantity":
    """left*q sin cambiar el orden: Pint calcula q*left, y con matrices no es lo mismo."""
    return type(q)(left, "dimensionless") * q if hasattr(left, "shape") else q * left


def _matrix_method(name: str, power=None):
    """Método de matriz que calcula con los números y pone la unidad al final (K.inv(), K.det()…)"""
    def method(q, *args, **kwargs):
        result = getattr(q.magnitude, name)(*args, **kwargs)
        if power is None:
            return type(q)(result, q.units)
        # 0 °C no es 0 K: con una escala así, el resultado no tiene sentido.
        if type(q)(0, q.units).to_root_units().magnitude != 0:
            raise ValueError(OFFSET_MATRIX.format(f"{q.units:~P}"))
        return type(q)(result, q.units ** power(q.magnitude.rows))
    return method


def Q_(value: float, unit: str) -> "pint.Quantity":
    """Cantidad con unidad: Q_(10, "bar")"""
    return registry().Quantity(value, unit)


def _unit_text(unit: str, temperature: bool) -> str:
    """Traduce la unidad que escribe el usuario a la que entiende Pint."""
    if temperature and unit in TEMPERATURE_UNITS:
        return TEMPERATURE_UNITS[unit]
    if unit in GAUGE_UNITS:
        plain = GAUGE_UNITS[unit]
        raise ValueError(tr("«{}» es presión manométrica: escribe la absoluta en {}, sumando la "
                            "atmosférica (1 atm)", unit, plain))
    unit = EES_DASH.sub("*", unit).replace("·", "*").replace("√m", "m^0.5")
    unit = unit.replace("W/mK", "W/m*K")   # mK serían milikelvin
    unit = PLAIN_POWER.sub(r"\1^\2", unit)
    # "kJ/kg·K" significa kJ/(kg·K): todo lo que va tras la barra está dividiendo.
    if "/" in unit:
        top, bottom = unit.split("/", 1)
        if "(" not in bottom:
            bottom = bottom.replace("/", "*")   # kJ/kg/K también es kJ/(kg·K)
        unit = f"{top}/({bottom})"
    return WORD.sub(lambda word: SYNONYMS.get(word.group(), word.group()), unit)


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
            raise ValueError(tr("No entiendo el valor «{}». Ejemplos: 10, 10bar, 300 C", value))
        number = float(match.group(1).replace(",", "."))
        unit = match.group(2) or default_unit
        pint_text = _unit_text(unit, temperature)
        try:
            result = ureg.Quantity(number, pint_text)
        except Exception:
            raise ValueError(tr("Unidad desconocida: {}", unit)) from None
    else:
        raise ValueError(tr("Valor no válido: {!r}", value))

    if result.dimensionality != default.dimensionality:
        from sextant.format import unit_label

        if not default_unit:
            raise ValueError(tr("«{}» lleva unidad, y ahí va un número sin ella", value))
        raise ValueError(tr("«{}» no tiene unidades compatibles con {}", value, unit_label(default.units)))
    return result


# "C" o "ºC" dentro de una unidad compuesta (kJ/kg·C) es un salto de temperatura.
CELSIUS_IN_UNIT = re.compile(r"(?<![A-Za-zΔº°])[º°]?C(?![A-Za-z])")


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
        raise ValueError(tr("Unidad desconocida: {}", text)) from None


def is_fraction(unit: str) -> bool:
    """True si la unidad es una parte de la unidad: %, ppm, mm/m... (los ángulos, no)."""
    ureg = registry()
    try:
        return ureg.get_base_units(parse_unit(unit))[1] == ureg.dimensionless
    except ValueError:   # barg...: el error, con su explicación, sale al calcular la línea
        return False


def is_angle(unit: str) -> bool:
    """True si la unidad es de ángulo: deg, °, rad..."""
    ureg = registry()
    try:
        return ureg.get_base_units(parse_unit(unit))[1] == ureg.radian
    except ValueError:
        return False


def with_unit(value, unit: str, written: bool = False) -> "pint.Quantity":
    """unidad(10, 'bar') pone la unidad; si el valor ya tiene una, lo convierte

    Una matriz lleva una sola unidad para todos sus elementos. Una lista de números queda
    en un array con su unidad, que se opera fila a fila (ver columns.py); en las demás
    listas, la lleva cada elemento.

    Con %, ppm…, un número calculado se convierte (0.25 → 25 %) y uno escrito tal
    cual, que la Hoja pasa como texto, ya está en esa unidad ('50' → 50 %). Con
    una matriz o una lista de números escritos, la Hoja pasa written=True.
    """
    if isinstance(value, (list, tuple)):
        if not value or not all(type(v) in (int, float) for v in value):
            from sextant.columns import pack     # aquí: columns.py usa este módulo

            return pack([with_unit(v, unit, written) for v in value])
        import numpy as np

        value = np.array(value, dtype=float)
    target = parse_unit(unit)
    ureg = registry()
    if isinstance(value, str):
        return ureg.Quantity(float(value), target)
    if not isinstance(value, ureg.Quantity) and is_fraction(unit) and not written:
        return ureg.Quantity(value, "dimensionless").to(target)
    if isinstance(value, ureg.Quantity):
        try:
            return value.to(target)
        except Exception:
            if value.unitless:
                raise ValueError(tr("Ese número no lleva unidad: no se puede pasar a {}", unit)) from None
            raise ValueError(tr("No se puede pasar {:~P} a {}", value.units, unit)) from None
    return ureg.Quantity(value, target)


def convert(unit_from: str, unit_to: str) -> "pint.Quantity":
    """Factor de conversión para multiplicar, como en EES: h1*convert('kJ/kg', 'Btu/lb')

    El factor lleva sus unidades (144 in²/ft²), para que al multiplicar se vaya la
    unidad de partida y quede la pedida.
    """
    ureg = registry()
    scales = [TEMPERATURE_SCALES.get(unit.strip()) for unit in (unit_from, unit_to)]
    if all(scales) and ("degC" in scales or "degF" in scales):
        raise ValueError(tr("Las temperaturas en °C o °F no se convierten multiplicando: usa "
                            "converttemp('{}', '{}', T)", unit_from, unit_to))
    source, target = parse_unit(unit_from), parse_unit(unit_to)
    if source.dimensionality != target.dimensionality:
        raise ValueError(tr("No se puede pasar {} a {}: miden cosas distintas",
                            unit_from, unit_to))
    return ureg.Quantity(ureg.Quantity(1, source).to(target).magnitude, target / source)


def converttemp(unit_from: str, unit_to: str, T: float) -> "pint.Quantity":
    """Pasa una temperatura de una escala a otra, como en EES: converttemp('C', 'F', 25)"""
    ureg = registry()
    source, target = (ureg.Unit(_temperature_text(unit)) for unit in (unit_from, unit_to))
    value = T if isinstance(T, ureg.Quantity) else ureg.Quantity(float(T), source)
    if value.dimensionality != ureg.kelvin.dimensionality:
        raise ValueError(tr("«{}» no es una temperatura", value))
    return value.to(target)


def _temperature_text(unit: str) -> str:
    """Escala de temperatura que escribe el usuario (C, F, K o R) → la de Pint"""
    if unit.strip() not in TEMPERATURE_SCALES:
        raise ValueError(tr("«{}» no es una escala de temperatura: usa C, F, K o R", unit))
    return TEMPERATURE_SCALES[unit.strip()]


def change_unit(text: str, unit: str) -> "pint.Quantity":
    """Valor con su unidad → la misma magnitud en otra: change_unit("250 MPa", "ksi")"""
    match = NUMBER_AND_UNIT.match(text)
    if not match or not match.group(2):
        raise ValueError(tr("No entiendo «{}»: escribe un número y su unidad, como 250 MPa", text))
    number, source = float(match.group(1).replace(",", ".")), match.group(2)
    if source in TEMPERATURE_SCALES and unit.strip() in TEMPERATURE_SCALES:
        return converttemp(source, unit, number)
    return with_unit(with_unit(number, source), unit)
