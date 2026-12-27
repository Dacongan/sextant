"""columnas('ensayo.csv') en la Hoja: las columnas de stats.read_columns(), con su unidad y su incertidumbre.

Con las cabeceras «V [V]» y «u(V) [V]», d.V lleva voltios y cada fila, su ±, que sheet.py propaga
como el de V = [1.02, 2.05] ± 0.02 [V]. Las funciones que no saben de columnas siguen recibiendo
los números del archivo.
"""

import math
import re

from sextant.i18n import tr
from sextant.modules.stats import read_columns
from sextant.modules.units import parse_unit, registry
from sextant.uncertainty import in_value_unit

HEADER = re.compile(r"(.*?)\s*\[([^\[\]]+)\]\s*")
UNCERTAINTY = re.compile(r"\s*u\s*\((.+)\)\s*")
NO_UNCERTAINTY = tr("A u({}) le falta el dato en las filas {}, y {} sí lo tiene")


def _split(header: str) -> tuple[str, str | None]:
    """'V [V]' → ('V', 'V'); sin unidad, o si no se entiende, None."""
    match = HEADER.fullmatch(header)
    if match is None:
        return header.strip(), None
    try:
        parse_unit(match[2])
    except ValueError:
        return match[1], None
    return match[1], match[2]


def read(file: str):
    """Las columnas de un CSV, con las unidades y las incertidumbres de sus cabeceras."""
    import numpy as np

    data = read_columns(file)
    data.uncertain, data.no_unit = {}, []
    written = {alias: getattr(data, alias) for _, alias, _ in data.names}
    heads = {alias: _split(header) for _, alias, header in data.names}
    for name, alias, header in data.names:
        text, unit = heads[alias]
        column = written[alias]
        if HEADER.fullmatch(header) and unit is None:
            data.no_unit.append(header)
        if unit is not None:
            column = registry().Quantity(np.array([*column, *[math.nan] * (data.rows - len(column))], dtype=float),
                                         parse_unit(unit))
            column.written = written[alias]      # lo que ven las funciones sin unidades
        setattr(data, name, column)
        setattr(data, alias, column)

    for _, alias, _ in data.names:
        match = UNCERTAINTY.fullmatch(heads[alias][0])
        of = next(((name, a) for name, a, _ in data.names if match and heads[a][0] == match[1].strip()), None)
        if of is None:
            continue
        name, other = of
        unit, u_unit = heads[other][1], heads[alias][1]
        if u_unit and not unit:                  # u(V) [mV] sin la unidad de V: no se sabe qué es
            data.no_unit.append(heads[other][0])
            continue
        values = written[other]
        us = [*written[alias], *[math.nan] * (len(values) - len(written[alias]))][:len(values)]
        missing = [n for n, (v, u) in enumerate(zip(values, us), 1) if v == v and u != u]
        if missing:
            raise ValueError(NO_UNCERTAINTY.format(match[1], ", ".join(map(str, missing)), match[1]))
        us, _ = in_value_unit(values, us, unit, None, u_unit)
        us = [0.0 if v != v else u for v, u in zip(values, us)]        # sin dato no hay qué mover
        data.uncertain[name] = getattr(data, name).uncertain = us
    return data
