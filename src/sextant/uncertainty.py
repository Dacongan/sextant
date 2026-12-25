"""Incertidumbres de la Hoja: V = 230 ± 2 [V] (o 230 +/- 2 [V], sin teclas raras).

La hoja se calcula con los datos tal cual y, después, dos veces por cada dato con
incertidumbre: con el dato más u y con el dato menos u. Lo que aporta cada dato es la
mitad de la diferencia, y las aportaciones se combinan en cuadratura (es el método
numérico de la GUM, JCGM 100:2008, apartado 5.1.3). Así vale para cualquier función,
también las de CoolProp y los sistemas de Ctrl+R. Supone que los datos son
independientes entre sí.

Funciones puras: sheet.py separa las líneas y las evalúa; aquí se lee el dato, se
combinan los resultados y se escribe «1058 ± 28 W».
"""

import math
import re
from types import SimpleNamespace

from sextant.format import electric, is_quantity, number, unit_label
from sextant.i18n import tr
from sextant.modules.units import is_fraction, parse_unit, registry

NUMBER = r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*"
UNIT = r"(?:\[([^\[\]]+)\])?\s*"
# «V = 230 [V] ± 1 [%]»: nombre (con su unidad o sin ella), valor, unidad, incertidumbre, unidad.
DATUM = re.compile(r"([A-Za-z_]\w*)\s*" + UNIT + "=" + NUMBER + UNIT + r"(?:±|\+/-)" + NUMBER + UNIT)
PARENTHESES = re.compile(r"=\s*\(([^()]*)\)\s*(\[[^\[\]]+\])?\s*$")   # V = (230 ± 2) [V]

ZERO = 1e-12     # una variación más pequeña que esto, relativa al valor, es redondeo
CURVED = 0.3     # parte de la incertidumbre que puede venir de la curvatura sin avisar

USAGE = tr("± va solo en un dato con nombre y con números: V = 230 ± 2 [V]. Después, usa V en las "
           "demás líneas")
NEGATIVE = tr("La incertidumbre no puede ser negativa")
PERCENT_OF_TEMPERATURE = tr("Un % de una temperatura en °C o °F no tiene sentido: escribe la "
                            "incertidumbre en grados, como 25 ± 0.5 [C]")
NOT_REAL = tr("La incertidumbre solo se calcula para números reales: pide uno, como e1.h o abs(Z)")
NO_RESULT = tr("sin incertidumbre: al variar {} no hay resultado")
ONE_SIDE = tr("al variar {} solo hay resultado hacia un lado: la incertidumbre es orientativa")
NOT_LINEAR = tr("el resultado no varía en línea recta con {} en ese margen: la incertidumbre es "
                "orientativa")


# --- El dato ---

def has_plus_minus(code: str) -> bool:
    """True si la línea lleva ± o +/- fuera de un texto entre comillas."""
    without_texts = re.sub(r"'[^']*'|\"[^\"]*\"", "", code)
    return "±" in without_texts or "+/-" in without_texts


def parse_datum(code: str) -> SimpleNamespace:
    """'V = 230 ± 2 [V]' → name 'V', head 'V =', value '230', tail ' [V]', u 2.0.

    `u` va en la unidad de `value`. Si el valor tiene su unidad y la incertidumbre va en
    [%], es una parte del valor: 230 [V] ± 1 [%] son ± 2.3 V.
    """
    match = DATUM.fullmatch(PARENTHESES.sub(r"= \1 \2", code).strip())
    if match is None:
        from sextant.evaluator import DECIMAL_COMMA   # aquí: evaluator importa este archivo

        raise ValueError(DECIMAL_COMMA if re.search(r"\d,\d", code) else USAGE)
    name, name_unit, value, value_unit, u, u_unit = match.groups()
    u = float(u)
    if u < 0:
        raise ValueError(NEGATIVE)
    own = value_unit or name_unit
    relative = bool(own and u_unit) and is_fraction(u_unit) and not is_fraction(own)
    if value_unit is None and not relative:
        value_unit = u_unit            # 230 ± 2 [V]: el corchete es de los dos números
    elif relative:
        zero = registry().Quantity(0.0, parse_unit(own)).to_base_units()
        if zero.magnitude != 0:        # °C o °F: el cero no es el cero de verdad
            raise ValueError(PERCENT_OF_TEMPERATURE)
        u = abs(float(value)) * _difference(u, u_unit, "")
    elif u_unit:
        u = _difference(u, u_unit, own)
    head = f"{name} [{name_unit}] =" if name_unit else f"{name} ="
    return SimpleNamespace(name=name, head=head, value=value, u=u,
                           tail=f" [{value_unit}]" if value_unit else "")


def _difference(u: float, unit: str, target: str) -> float:
    """Una diferencia, de una unidad a otra: 0.5 K son 0.5 °C (y no -272.65)."""
    ureg = registry()
    target = parse_unit(target) if target else ureg.dimensionless
    end, start = (ureg.Quantity(x, parse_unit(unit)).to(target).magnitude for x in (u, 0.0))
    return end - start


def datum_line(datum: SimpleNamespace, sign: int = 0) -> str:
    """La línea sin el ±: 'V = 230 [V]', o con el dato movido: 'V = 232.0 [V]'."""
    value = repr(float(datum.value) + sign * datum.u) if sign else datum.value
    return f"{datum.head} {value}{datum.tail}"


# --- Combinar ---

def _real(value, units=None) -> float | None:
    """El número de un valor real, en esa unidad si la lleva; None si no es un número real."""
    if isinstance(value, (bool, str)):
        return None
    try:
        if units is not None:
            value = value.to(units)
        x = float(value.magnitude if is_quantity(value) else value)
    except Exception:   # un complejo, una matriz, un estado, otra unidad...
        return None
    return x if math.isfinite(x) else None


def combine(value, shifted: list[tuple]) -> SimpleNamespace:
    """Incertidumbre de un resultado, a partir de lo que vale al mover cada dato.

    shifted: [(nombre del dato, valor con +u, valor con -u)], con None donde no hay
    resultado. Devuelve value y u (números en `unit`; u es None si no se puede calcular),
    parts [(nombre, aportación, fracción de u²)] de mayor a menor, warning (la
    incertidumbre no es de fiar) y note (por qué no la hay).
    """
    result = SimpleNamespace(value=None, u=None, unit="", parts=[], warning=None, note=None)
    units = None
    if is_quantity(value) and _real(value) is not None:
        value = electric(value)
        units = value.units
        result.unit = unit_label(units)
    result.value = x = _real(value)
    if x is None:
        result.note = NOT_REAL
        return result

    parts, bends, one_side, missing = [], [], [], []
    for name, high, low in shifted:
        moves = [None if y is None else y - x for y in (_real(high, units), _real(low, units))]
        up, down = [0.0 if m is not None and abs(m) <= ZERO * abs(x) else m for m in moves]
        if up is None and down is None:
            missing.append(name)
        elif up is None or down is None:
            one_side.append(name)
            parts.append((name, abs(down if up is None else up)))
        else:
            parts.append((name, abs(up - down) / 2))
            bends.append((name, abs(up + down) / 2))
    if missing:
        result.warning = NO_RESULT.format(", ".join(missing))
        return result

    result.u = math.hypot(*(part for _, part in parts))
    result.parts = sorted(((name, part, (part / result.u) ** 2) for name, part in parts if part > 0),
                          key=lambda item: -item[1])
    curved = [name for name, bend in bends if bend > CURVED * result.u]
    warnings = [text.format(", ".join(names))
                for text, names in ((ONE_SIDE, one_side), (NOT_LINEAR, curved)) if names]
    result.warning = " · ".join(warnings) or None
    return result


# --- Texto ---

def rounded(x: float, u: float) -> str:
    """'1058 ± 28': la incertidumbre con 2 cifras y el valor con los mismos decimales.

    Con números muy grandes o muy pequeños, con exponente: (1.235 ± 0.012)e6.
    """
    if u == 0:
        return f"{number(x)} ± 0"
    size = max(abs(x), u)
    power = math.floor(math.log10(size))
    if not -4 <= power < 6:
        return f"({rounded(x / 10**power, u / 10**power)})e{power}"
    digits = 1 - int(f"{u:.1e}".split("e")[1])   # decimales de la segunda cifra de u
    if digits <= 0:
        return f"{round(x, digits):.0f} ± {round(u, digits):.0f}".replace("-0 ±", "0 ±")
    x = round(x, digits) + 0.0   # + 0.0: sin «-0.00»
    return f"{x:.{digits}f} ± {u:.{digits}f}"


def uncertain_text(result: SimpleNamespace, written: bool = False) -> str:
    """'1058 ± 28 W'. Con written (la línea del dato), los números tal cual: '230 ± 2 V'."""
    numbers = (f"{number(result.value)} ± {number(result.u)}" if written
               else rounded(result.value, result.u))
    return f"{numbers} {result.unit}".rstrip()


def part_rows(result: SimpleNamespace) -> list[tuple[str, str, str]]:
    """[('R', '21 W', '57 %')]: lo que aporta cada dato, de más a menos."""
    return [(name, f"{number(float(f'{part:.1e}'))} {result.unit}".rstrip(), f"{100 * share:.0f} %")
            for name, part, share in result.parts]
