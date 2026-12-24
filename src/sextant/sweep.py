"""Tablas paramétricas de la Hoja: resolverla varias veces cambiando un dato.

`barrido(P_alta, 10 [bar], 100 [bar], eta, m)` resuelve la hoja entera para cada
valor de P_alta y apunta lo que valen eta y m, como la Parametric Table de EES.
Los datos se escriben una vez: solo cambia la línea `P_alta = 30 [bar]`.

Funciones puras: sheet.solve_sheet encuentra la línea, traduce los corchetes a
unidad(...) y llama a parse_sweep y run_sweep. El texto lo pone format.py.
"""

import ast
import re
from types import SimpleNamespace

from sextant.evaluator import evaluate, matrices, raw_strings, reserved_names
from sextant.format import electric, is_quantity, pretty_label, unit_label
from sextant.i18n import tr
from sextant.solver import SYMBOLS, names_in, solve_system

SWEEP = re.compile(r"^\s*(barrido|sweep)\s*\(")
POINTS = 10          # valores de la variable si no se da n
MAX_POINTS = 1000

USAGE = tr("Escribe barrido(variable, desde, hasta, resultados): barrido(P_alta, 10 [bar], 100 [bar], eta)")
NOT_A_DATUM = tr("Solo se puede barrer un dato de la hoja, con una línea como «P = 30 [bar]», "
               "y {} no lo es")
NOT_A_NUMBER = tr("{} no es un número real: pide uno, como e1.h o abs(Z)")
UNITS_DIFFER = tr("Las unidades de «desde» y «hasta» no cuadran con las de {} en la hoja")
WRONG_POINTS = tr("n es el número de puntos: un entero entre 2 y {}")
WRONG_OPTION = tr("barrido no admite «{}»: las opciones son n=20 y file='tabla.csv'")


def is_sweep(code: str) -> bool:
    """True si la línea es un barrido(...)."""
    return SWEEP.match(code) is not None


def parse_sweep(code: str) -> SimpleNamespace:
    """'barrido(P, 1, 5, eta, n=20)' → name, start, stop, outputs [(etiqueta, código)], n y file.

    El código llega con las unidades ya traducidas: unidad(10, 'bar').
    """
    text = raw_strings(matrices(code.strip().replace("^", "**")))
    try:
        call = ast.parse(text, mode="eval").body
    except SyntaxError:
        raise ValueError(tr("Sintaxis no válida")) from None
    alone = isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id in ("barrido", "sweep")
    if not alone or len(call.args) < 4 or not isinstance(call.args[0], ast.Name):
        raise ValueError(USAGE)

    options = {"n": POINTS, "file": ""}
    for keyword in call.keywords:
        if keyword.arg not in options:
            raise ValueError(WRONG_OPTION.format(keyword.arg))
        options[keyword.arg] = evaluate(ast.get_source_segment(text, keyword.value), {})
    if not isinstance(options["n"], int) or not 2 <= options["n"] <= MAX_POINTS:
        raise ValueError(WRONG_POINTS.format(MAX_POINTS))

    name, start, stop, *outputs = [ast.get_source_segment(text, arg) for arg in call.args]
    labels = [_label(text, node) for node in call.args[3:]]
    return SimpleNamespace(name=name, start=start, stop=stop,
                           outputs=list(zip(labels, outputs)), **options)


def _label(text: str, node) -> str:
    """Lo que escribió el usuario, sin la unidad: unidad(m, 'kg/h') → m."""
    if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "unidad":
        node = node.args[0]
    label = ast.get_source_segment(text, node).replace("**", "^").replace(".HR/100", ".HR").replace(".RH/100", ".RH")
    return re.sub(r"\br(?=['\"])", "", label)   # raw_strings puso r'Water'


def _without_datum(equations: list, name: str) -> list:
    """Las ecuaciones sin la línea del dato («P = 30 [bar]»), que es la que se barre."""
    fixed = reserved_names() - SYMBOLS
    for equation in equations:
        _, left, right = equation
        for side, other in ((left, right), (right, left)):
            if side.strip() == name and not set(names_in(matrices(other))) - fixed:
                return [e for e in equations if e is not equation]
    raise ValueError(NOT_A_DATUM.format(name))


def _values(sweep: SimpleNamespace, session: dict) -> list:
    """Los valores de la variable, repartidos por igual, en la unidad de «desde»."""
    import numpy as np

    start, stop = (evaluate(text, dict(session)) for text in (sweep.start, sweep.stop))
    datum = session[sweep.name]
    if not is_quantity(datum) and not is_quantity(start) and not is_quantity(stop):
        try:
            return np.linspace(float(start), float(stop), sweep.n).tolist()
        except (TypeError, ValueError):
            raise ValueError(NOT_A_NUMBER.format(tr("«desde» o «hasta»"))) from None
    try:
        start.to(datum.units)
        ends = float(start.magnitude), float(stop.to(start.units).magnitude)
    except Exception:   # falta una unidad, o es de otra magnitud
        raise ValueError(UNITS_DIFFER.format(sweep.name)) from None
    return [type(start)(value, start.units) for value in np.linspace(*ends, sweep.n).tolist()]


def _output(label: str, code: str, session: dict):
    """El valor de un resultado: un número real, con unidad o sin ella, o None si no existe."""
    value = evaluate(code, dict(session))
    if value is None:   # el título de un vapor sobrecalentado, por ejemplo
        return None
    try:
        float(value.magnitude if is_quantity(value) else value)
    except (TypeError, ValueError):
        raise ValueError(NOT_A_NUMBER.format(label)) from None
    return value


def _column(label: str, values: list) -> SimpleNamespace:
    """Una columna de la tabla: etiqueta, unidad común y números (None donde falta)."""
    first = next((v for v in values if v is not None), None)
    if not is_quantity(first):
        return SimpleNamespace(label=label, unit="",
                               values=[None if v is None else float(v) for v in values])
    units = electric(first).units
    return SimpleNamespace(label=label, unit=unit_label(units),
                           values=[None if v is None else float(v.to(units).magnitude)
                                   for v in values])


def run_sweep(sweep: SimpleNamespace, equations: list, session: dict,
              guesses: dict | None = None, limits: dict | None = None) -> SimpleNamespace:
    """Resuelve el sistema para cada valor de la variable y devuelve la tabla.

    equations, guesses y limits son los de solver.solve_system; session, la hoja ya
    resuelta con el dato que tiene escrito. Devuelve columns (la primera es la
    variable), failed [(valor, motivo)], plot (gráfica de plot.py) y file.
    Un punto sin solución queda vacío; si fallan todos, ValueError.
    """
    if sweep.name not in session:
        raise ValueError(NOT_A_DATUM.format(sweep.name))
    others = _without_datum(equations, sweep.name)
    guesses = {n: v for n, v in (guesses or {}).items() if n != sweep.name}
    limits = {n: v for n, v in (limits or {}).items() if n != sweep.name}
    points = _values(sweep, session)
    for label, code in sweep.outputs:
        _output(label, code, session)   # un resultado mal escrito falla aquí, no en cada punto

    rows, failed, near = [], [], guesses
    for point in points:
        known = {sweep.name: point}
        try:
            try:   # se parte de la solución del punto anterior, que está cerca
                values = solve_system(others, known, near, limits).values if others else {}
            except ValueError:
                values = solve_system(others, known, guesses, limits).values
            rows.append([_output(label, code, known | values) for label, code in sweep.outputs])
            near = {name: values[name] for name in guesses}
        except Exception as error:
            rows.append([None] * len(sweep.outputs))
            failed.append((point, str(error) or type(error).__name__))
    if len(failed) == len(points):
        raise ValueError(tr("Ningún punto tiene solución. {}", failed[0][1]))

    table = SimpleNamespace(
        sweep=sweep.name, failed=failed, file="",
        columns=[_column(sweep.name, points)] + [
            _column(label, [row[i] for row in rows]) for i, (label, _) in enumerate(sweep.outputs)])
    table.plot = _plot(table.columns)
    if sweep.file:
        table.file = _save(table, sweep.file)
    return table


def _axis(name: str, unit: str) -> str:
    return f"{name} [{unit}]" if unit else name


def _plot(columns: list) -> SimpleNamespace:
    """Gráfica del primer resultado y de los que tengan su unidad, para no mezclar escalas."""
    x, first, *_ = columns
    drawn = [c for c in columns[1:] if c.unit == first.unit]
    series = [SimpleNamespace(kind="line", label=pretty_label(c.label), tex=pretty_label(c.label), xs=x.values,
                              ys=[float("nan") if v is None else v for v in c.values])
              for c in drawn]
    labels = (_axis(pretty_label(x.label), x.unit),
              _axis(", ".join(pretty_label(c.label) for c in drawn), first.unit))
    return SimpleNamespace(dim=2, labels=labels, tex_labels=labels, series=series,
                           view=None, file="")


def _save(table: SimpleNamespace, file: str) -> str:
    """Guarda la tabla (.csv) o la gráfica (.pdf, .svg, .png) y devuelve la ruta."""
    import csv
    from pathlib import Path

    path = Path(file).expanduser()
    if path.suffix.lower() != ".csv":
        from sextant.modules.plot import export

        return export(table.plot, file)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow([_axis(c.label, c.unit) for c in table.columns])
        writer.writerows(zip(*(["" if v is None else v for v in c.values] for c in table.columns)))
    return str(path.resolve())
