"""Cómo se muestra una sección: sus valores, el dibujo con el centroide y los ejes, y la tabla de Steiner."""

import math
from itertools import zip_longest
from types import SimpleNamespace

from sextant.format import cell, columns, number, unit_label
from sextant.i18n import tr
from sextant.modules.units import Q_

ROWS, COLS = 11, 36        # lo que ocupa el dibujo en la pantalla, como mucho: así cabe entero en el panel de la Hoja
DOTS = ((0x01, 0x08), (0x02, 0x10), (0x04, 0x20), (0x40, 0x80))      # los puntos de una celda braille
PAPER = 5.0                # cm del lado largo de la sección en LaTeX

FROM_TOP = tr("desde arriba")
AXES_NOTE = tr("z a la derecha, y hacia arriba")
SKEW = tr("I_zy no es 0: los ejes z e y no son los principales, y σ = M·y/I_z no vale tal cual (flexión esviada)")
TAPERED = tr("{} tiene las alas inclinadas y aquí se calcula con alas de espesor constante: frente a las tablas, A sale en torno "
             "a un 2 % por encima, I_z un 3 % e I_y entre un 15 y un 18 %. Para el eje débil o el pandeo, usa la I_y de la tabla")
UNKNOWN = tr("No se sabe si {} tiene las alas inclinadas: se calcula con alas de espesor constante, como en un IPE o un HE. "
             "Si es un IPN o un UPN, I_y sale entre un 15 y un 18 % por encima de la de las tablas")
MOVED = tr("Hay una pieza por encima de y = 0: todo se mide desde el borde de arriba de la sección")


# --- Números ---

def _factor(value: float) -> int:
    """El exponente de ·10ⁿ con el que se escribe un número muy grande o muy pequeño: 0, 3, 6, −3..."""
    size = abs(value)
    if not size or 1e-3 <= size < 1e5:
        return 0
    return 3 * math.floor(math.log10(size) / 3)


def _power(n: int) -> str:
    return f"10{str(n).translate(str.maketrans('-0123456789', '⁻⁰¹²³⁴⁵⁶⁷⁸⁹'))}" if n else ""


def _plain(value: float) -> str:
    """'1.1719·10⁶', sin unidad"""
    n = _factor(value)
    return f"{cell(value / 10**n)}{f'·{_power(n)}' if n else ''}"


def _unit(s: SimpleNamespace, power: int) -> str:
    return unit_label(Q_(1, f"{s.unit}**{power}").units)


def _amount(s: SimpleNamespace, value: float, power: int) -> str:
    """'433.47·10⁶ mm⁴'"""
    return f"{_plain(value)} {_unit(s, power)}"


def _heading(name: str, unit: str, n: int) -> str:
    """'A·d² [10⁶ mm⁴]'"""
    return f"{name} [{f'{_power(n)} ' if n else ''}{unit}]"


# --- El dibujo ---

def _drawing(s: SimpleNamespace) -> list[str]:
    """La sección en braille, con el centroide (●) y los ejes z e y que pasan por él."""
    from sextant.modules.sections import _spans

    left, wide, high = s.axes.left, s.axes.right - s.axes.left, s.axes.h
    dot = max(high / (4 * ROWS), wide / (2 * COLS))         # lo que mide un punto, igual en las dos direcciones
    rows, cols = math.ceil(high / dot / 4 - 1e-9), math.ceil(wide / dot / 2 - 1e-9)
    cells = [[0] * cols for _ in range(rows)]
    for i in range(4 * rows):
        for start, end in _spans(s.shapes, (i + 0.5) * high / (4 * rows)):
            first, last = ((x - left) / wide * 2 * cols for x in (start, end))
            # Una chapa más fina que un punto se ve igual.
            for j in range(round(first), max(round(last), round(first) + 1)):
                if j < 2 * cols:
                    cells[i // 4][j // 2] |= DOTS[i % 4][j % 2]
    row, col = (min(int(value), size - 1) for value, size in ((s.axes.y / high * rows, rows), ((s.axes.x - left) / wide * cols, cols)))
    lines = []
    for i, line in enumerate(cells):
        text = [chr(0x2800 + bits) if bits else "─" if i == row else "│" if j == col else " " for j, bits in enumerate(line)]
        if i == row:
            text[col] = "●"
        lines.append(("──" if i == row else "  ") + "".join(text) + ("── z" if i == row else ""))
    axis = " " * (col + 2)
    return [f"{axis}y", f"{axis}│", *(line.rstrip() for line in lines), f"{axis}│"]


# --- La sección en texto ---

def _values(s: SimpleNamespace) -> list[list[str]]:
    a = s.axes
    rows = [["A", _amount(s, a.A, 2)], ["y_c", f"{_amount(s, a.y, 1)} {FROM_TOP}"]]
    if a.x:
        rows.append(["x_c", _amount(s, a.x, 1)])
    rows += [["I_z", _amount(s, a.Iz, 4)], ["I_y", _amount(s, a.Iy, 4)],
             ["W₁", f"{_amount(s, a.Iz / a.y, 3)} ({tr('arriba')})"], ["W₂", f"{_amount(s, a.Iz / (a.h - a.y), 3)} ({tr('abajo')})"],
             ["i_z", _amount(s, math.sqrt(a.Iz / a.A), 1)], ["i_y", _amount(s, math.sqrt(a.Iy / a.A), 1)]]
    if a.Izy:
        rows += [["I_zy", f"{_amount(s, a.Izy, 4)} ({AXES_NOTE})"], ["I₁", _amount(s, a.I1, 4)], ["I₂", _amount(s, a.I2, 4)],
                 ["θ", tr("{}° del eje z al de I₁, antihorario", number(round(a.theta, 2)))]]
    return rows


def _side_by_side(left: list[str], right: list[str]) -> list[str]:
    width = max(map(len, left)) + 3
    return [f"{a.ljust(width)}{b}".rstrip() for a, b in zip_longest(left, right, fillvalue="")]


def _tables(s: SimpleNamespace) -> list[tuple]:
    """Las tablas de Steiner, [(cabecera, filas, sumas, eje)]: la de I_z y, si alguna pieza está a un lado, la de I_y."""
    found = []
    for axis, own, distance, size in (("y", "Iz", "dy", s.axes.Iz), ("x", "Iy", "dx", s.axes.Iy)):
        if axis == "x" and not any(p.dx for p in s.parts):
            continue
        n = _factor(size)
        inertia = _unit(s, 4)
        moved = [p.A * getattr(p, distance)**2 for p in s.parts]
        head = [tr("pieza"), "", _heading("A", _unit(s, 2), 0), _heading(axis, _unit(s, 1), 0),
                _heading(tr("I propio"), inertia, n), _heading(f"d_{axis}", _unit(s, 1), 0),
                _heading(f"A·d_{axis}²", inertia, n)]
        rows = [[str(k), tr("hueco: {}", p.name) if p.hole else p.name, cell(p.A), cell(getattr(p, axis)),
                 cell(getattr(p, own) / 10**n), cell(getattr(p, distance)), cell(value / 10**n)]
                for k, (p, value) in enumerate(zip(s.parts, moved), 1)]
        sums = (sum(getattr(p, own) for p in s.parts), sum(moved))
        rows.append(["Σ", "", cell(s.axes.A), "", cell(sums[0] / 10**n), "", cell(sums[1] / 10**n)])
        found.append((head, rows, sums, axis))
    return found


def _plus(first: str, second: str) -> str:
    return f"{first} − {second[1:]}" if second.startswith("-") else f"{first} + {second}"


def _times(text: str, n: int) -> str:
    """'(286.79 + 530.23)·10⁶'"""
    return f"({text})·{_power(n)}" if n else text


def _sums(s: SimpleNamespace, sums: tuple, axis: str) -> list[tuple[str, str, str, str]]:
    """Las cuentas de debajo de la tabla: (nombre, fórmula, con números, resultado)."""
    a = s.axes
    size, center = (a.Iz, a.y) if axis == "y" else (a.Iy, a.x)
    n = _factor(size)
    own, moved = (cell(value / 10**n) for value in sums)
    return [(f"{axis}_c", f"ΣA·{axis} / ΣA", f"{_plain(a.A * center)} / {cell(a.A)}", _amount(s, center, 1)),
            ("I_z" if axis == "y" else "I_y", f"Σ({tr('I propio')} + A·d_{axis}²)",
             _times(_plus(own, moved), n), _amount(s, size, 4))]


def _product(s: SimpleNamespace) -> tuple[str, str]:
    """Las dos partes de I_zy: lo propio de cada pieza y lo de Steiner. En d_y, la y va hacia abajo; en I_zy, hacia arriba."""
    n = _factor(s.axes.Izy)
    own, moved = (cell(value / 10**n) for value in (sum(p.Izy for p in s.parts), -sum(p.A * p.dx * p.dy for p in s.parts)))
    return own, moved


def flange_notice(pieces: list) -> str | None:
    """El aviso de los perfiles con las alas inclinadas, o que podrían tenerlas. La Hoja lo enseña con ⚠; None si no hay."""
    notes = [(TAPERED if p.flanges == "tapered" else UNKNOWN).format(p.name) for p in pieces if p.flanges]
    return " · ".join(dict.fromkeys(notes)) or None


def _notes(s: SimpleNamespace) -> list[str]:
    return [note for note, applies in ((SKEW, s.axes.Izy), (MOVED, s.moved)) if applies]


def _whole(s: SimpleNamespace) -> str:
    count = len(s.parts)
    title = tr("sección de {} piezas", count) if count > 1 else tr("sección: {}", s.parts[0].name)
    lines = [f"{title} · A = {_amount(s, s.axes.A, 2)} · I_z = {_amount(s, s.axes.Iz, 4)}",
             *_side_by_side(columns(_values(s)).split("\n"), _drawing(s))]
    if count > 1:
        for head, rows, sums, axis in _tables(s):
            lines += ["", _aligned([head, *rows])]
            lines += [f"{name} = {formula} = {numbers} = {result}" for name, formula, numbers, result in _sums(s, sums, axis)]
        if s.axes.Izy:
            n, total = _factor(s.axes.Izy), _plus(*_product(s))
            lines.append(f"I_zy = Σ({tr('I propio')} − A·d_x·d_y) = {_times(total, n)} = {_amount(s, s.axes.Izy, 4)}")
    return "\n".join([*lines, *(f"⚠ {note}" for note in _notes(s))])


def _aligned(rows: list[list[str]]) -> str:
    """El número y el nombre de cada pieza, a la izquierda; los números, a la derecha."""
    names = columns([row[:2] for row in rows]).split("\n")
    width = max(map(len, names))
    return "\n".join(f"{name.ljust(width)}  {numbers}" for name, numbers in
                     zip(names, columns([row[2:] for row in rows], right=True).split("\n")))


def _cut_values(c: SimpleNamespace) -> SimpleNamespace:
    """Los números de un corte, ya escritos."""
    size = {name: getattr(c, name).magnitude for name in ("at", "Q", "A", "y", "b1", "b2")}
    powers = {"at": 1, "Q": 3, "A": 2, "y": 1, "b1": 1, "b2": 1}
    return SimpleNamespace(**{name: _amount(c, value, powers[name]) for name, value in size.items()})


def _cut(c: SimpleNamespace) -> str:
    v = _cut_values(c)
    width = tr("b = {} justo encima y {} justo debajo", v.b1, v.b2) if c.jump else f"b = {v.b1}"
    where = tr("en el eje neutro, a {} de arriba", v.at) if c.neutral else tr("a {} de arriba", v.at)
    lines = [f"Q = {v.Q} · {width}", where]
    if c.Q.magnitude:
        lines.append(tr("la parte de encima: A* = {}, con su centroide a {} del eje neutro", v.A, v.y))
    return "\n".join(lines)


def _piece(p: SimpleNamespace) -> str:
    from sextant.modules.sections import _sum

    area = _amount(p, float(_sum(p.shapes)[0]), 2)
    return tr("pieza: {} · A = {} · va dentro de {}", tr("hueco: {}", p.name) if p.hole else p.name, area, tr("seccion(…)"))


def format_result(value) -> str | None:
    """Una sección, una pieza o un corte en texto; None si el valor no es de sections.py."""
    kind = getattr(value, "section", None) if isinstance(value, SimpleNamespace) else None
    return {"whole": _whole, "piece": _piece, "cut": _cut}[kind](value) if kind else None


# --- LaTeX ---

def _tex_plain(value: float) -> str:
    n = _factor(value)
    return f"\\num{{{cell(value / 10**n)}{f'e{n}' if n else ''}}}"


def _tex_amount(s: SimpleNamespace, value: float, power: int) -> str:
    from sextant.latex import _with_unit

    return _with_unit(_tex_plain(value), _unit(s, power))


def _tex_heading(text: str) -> str:
    """'A·d_y² [10⁶ mm⁴]' → $A\\,d_y^2$ [$10^{6}$ \\unit{...}]"""
    from sextant.latex import latex_text, unit_latex

    name, _, unit = text.partition(" [")
    if not unit:
        return latex_text(name)
    power, _, unit = unit.rstrip("]").rpartition(" ")
    n = power.removeprefix("10").translate(str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789"))
    size = f"$10^{{{n}}}$\\,$" if power else "$"
    return f"{_tex_name(name)} [{size}\\unit{{{unit_latex(unit)}}}$]"


def _tex_name(name: str) -> str:
    from sextant.latex import latex_text

    found = {"A": "A", "y": "y", "x": "x", "d_y": "d_y", "d_x": "d_x", "A·d_y²": "A\\,d_y^2", "A·d_x²": "A\\,d_x^2"}
    return f"${found[name]}$" if name in found else latex_text(name)


def _tex_values(s: SimpleNamespace) -> str:
    a = s.axes
    rows = [f"A &= {_tex_amount(s, a.A, 2)} & y_c &= {_tex_amount(s, a.y, 1)}\\ \\text{{({FROM_TOP})}}",
            f"I_z &= {_tex_amount(s, a.Iz, 4)} & I_y &= {_tex_amount(s, a.Iy, 4)}",
            f"W_1 &= {_tex_amount(s, a.Iz / a.y, 3)}\\ \\text{{({tr('arriba')})}} & "
            f"W_2 &= {_tex_amount(s, a.Iz / (a.h - a.y), 3)}\\ \\text{{({tr('abajo')})}}",
            f"i_z &= {_tex_amount(s, math.sqrt(a.Iz / a.A), 1)} & i_y &= {_tex_amount(s, math.sqrt(a.Iy / a.A), 1)}"]
    if a.Izy:
        rows += [f"I_{{zy}} &= {_tex_amount(s, a.Izy, 4)} & \\theta &= \\ang{{{number(round(a.theta, 2))}}}",
                 f"I_1 &= {_tex_amount(s, a.I1, 4)} & I_2 &= {_tex_amount(s, a.I2, 4)}"]
    return "\\begin{align*}\n" + " \\\\\n".join(rows) + "\n\\end{align*}"


def _tex_sums(s: SimpleNamespace, sums: tuple, axis: str) -> str:
    from sextant.latex import latex_text

    a = s.axes
    size, center = (a.Iz, a.y) if axis == "y" else (a.Iy, a.x)
    n = _factor(size)
    own, moved = (f"\\num{{{cell(value / 10**n)}}}" for value in sums)
    total = f"{own} + {moved}"
    if n:
        total = f"\\left({total}\\right)\\times 10^{{{n}}}"
    name = "I_z" if axis == "y" else "I_y"
    return ("\\begin{align*}\n"
            f"{axis}_c &= \\frac{{\\sum A\\,{axis}}}{{\\sum A}} = \\frac{{{_tex_plain(a.A * center)}}}{{\\num{{{cell(a.A)}}}}}"
            f" = {_tex_amount(s, center, 1)} \\\\\n"
            f"{name} &= \\sum\\left(\\text{{{latex_text(tr('I propio'))}}} + A\\,d_{axis}^2\\right) = {total} = {_tex_amount(s, size, 4)}"
            "\n\\end{align*}")


def _tex_table(head: list[str], rows: list[list[str]]) -> str:
    from sextant.latex import latex_text, table_tex

    body = [[f"${row[0]}$" if row[0] != "Σ" else "$\\sum$", latex_text(row[1], numbers=True),
             *(f"$\\num{{{text}}}$" if text else "" for text in row[2:])] for row in rows]
    return table_tex([_tex_heading(text) for text in head], body, "ll" + "r" * (len(head) - 2))


def _tex_outline(parts: list, scale: float, place) -> str:
    """El contorno en TikZ: rectas y arcos. `scale` son los cm del papel por unidad, y place() pasa un punto al papel."""
    from sextant.modules.sections import _ends

    path, last = "", None
    for part in parts:
        start, end = _ends(part)
        if last is None or math.dist(start, last) > 1e-6 * (1 + math.dist(start, (0, 0))):
            path += (" -- cycle " if last else "") + place(start)
        if part.kind == "line":
            path += f" -- {place(end)}"
        else:                     # en el papel la y va hacia arriba: los ángulos cambian de signo
            path += f" arc[start angle={-math.degrees(part.first):.6g}, end angle={-math.degrees(part.last):.6g}, radius={scale * part.r:.5f}]"
        last = end
    return path + " -- cycle"


def picture(s: SimpleNamespace) -> str:
    """La sección en TikZ, a escala: cada pieza, el centroide, los ejes z e y, y las cotas."""
    from sextant.modules.sections import _sum

    a = s.axes
    left, right = a.left, a.right
    scale = PAPER / max(a.h, right - left)
    gap = 1 / scale                     # 1 cm del papel

    def place(point: tuple) -> str:     # en el papel, la y va hacia arriba
        return f"({scale * point[0]:.5f}, {-scale * point[1]:.5f})"

    lines = []
    # De la más grande a la más pequeña: lo que va dentro de un hueco se pinta después que él.
    for piece in sorted(s.pieces, key=lambda p: -abs(_sum(p.shapes)[0])):
        outline = " ".join(_tex_outline(shape.parts, scale, place) for shape in piece.shapes)
        lines.append(f"\\draw[fill={'white' if piece.hole else 'black!12'}, even odd rule] {outline};")
    low, high = -0.45 * gap, a.h + 0.45 * gap

    def dimension(start: tuple, end: tuple, value: float, side: str, name: str = "") -> str:
        return f"\\draw[stealth-stealth, thin] {place(start)} -- node[{side}] {{${name}{_tex_amount(s, value, 1)}$}} {place(end)};"

    lines += [f"\\draw[densely dash dot] {place((left - 0.3 * gap, a.y))} -- {place((right + 0.45 * gap, a.y))} node[right] {{$z$}};",
              f"\\draw[densely dash dot] {place((a.x, high))} -- {place((a.x, low))} node[above] {{$y$}};",
              f"\\fill {place((a.x, a.y))} circle[radius=0.06] node[below right=2pt] {{$C$}};",
              dimension((left - 0.7 * gap, 0), (left - 0.7 * gap, a.h), a.h, "left"),
              dimension((left, a.h + 0.75 * gap), (right, a.h + 0.75 * gap), right - left, "below"),
              dimension((right + 1.1 * gap, 0), (right + 1.1 * gap, a.y), a.y, "right", "y_c = "),
              f"\\draw[very thin] {place((right + 0.15 * gap, 0))} -- {place((right + 1.2 * gap, 0))};"]
    return ("\\begin{center}\n\\begin{tikzpicture}[font=\\small]\n" + "\n".join(lines) + "\n\\end{tikzpicture}\n\\end{center}")


def _whole_latex(s: SimpleNamespace) -> list[str]:
    from sextant.latex import latex_text

    blocks = [picture(s), _tex_values(s)]
    if len(s.parts) > 1:
        for head, rows, sums, axis in _tables(s):
            blocks += [_tex_table(head, rows), _tex_sums(s, sums, axis)]
        if s.axes.Izy:
            n = _factor(s.axes.Izy)
            own, moved = (f"\\num{{{text}}}" for text in _product(s))
            total = f"\\left({own} + {moved}\\right)\\times 10^{{{n}}}" if n else f"{own} + {moved}"
            blocks.append(f"\\begin{{align*}}\nI_{{zy}} &= \\sum\\left(\\text{{{latex_text(tr('I propio'))}}} - A\\,d_x\\,d_y\\right)"
                          f" = {total} = {_tex_amount(s, s.axes.Izy, 4)}\n\\end{{align*}}")
    if s.axes.Izy:
        blocks.append("\\noindent " + _tex_sentence(SKEW) + f" ({latex_text(AXES_NOTE)}.)")
    if s.moved:
        blocks.append(f"\\noindent {latex_text(MOVED)}.")
    return blocks


def _tex_sentence(text: str) -> str:
    from sextant.latex import latex_text

    before, formula, after = text.partition("σ = M·y/I_z")
    return latex_text(before).replace("I\\_zy", "$I_{zy}$") + (f"$\\sigma = M\\,y/I_z${latex_text(after)}" if formula else "") + "."


def latex_result(value) -> tuple[str, list[str]] | None:
    """(el resultado en una fórmula, lo que va debajo) en LaTeX; None si el valor no es de este módulo."""
    from sextant.latex import latex_text

    kind = getattr(value, "section", None) if isinstance(value, SimpleNamespace) else None
    if kind is None:
        return None
    if kind == "piece":
        return f"\\text{{{latex_text(value.name, numbers=True)}}}", []
    if kind == "whole":
        count = len(value.parts)
        title = tr("sección de {} piezas", count) if count > 1 else tr("sección: {}", value.parts[0].name)
        return f"\\text{{{latex_text(title, numbers=True)}}}", _whole_latex(value)
    amount = {name: _tex_amount(value, getattr(value, name).magnitude, power) for name, power in
              (("at", 1), ("Q", 3), ("A", 2), ("y", 1), ("b1", 1), ("b2", 1))}
    width = f"b = {amount['b1']}" if not value.jump else \
        f"b = {amount['b1']}\\ \\text{{({tr('encima')})}},\\ {amount['b2']}\\ \\text{{({tr('debajo')})}}"
    steps = [f"\\begin{{align*}}\nQ &= A^{{*}}\\,\\bar{{y}}^{{*}} = {amount['A']}\\cdot {amount['y']} = {amount['Q']}"
             f"\\qquad y = {amount['at']}\\ \\text{{{FROM_TOP}}}\n\\end{{align*}}"] if value.Q.magnitude else []
    return f"\\text{{$Q = {amount['Q']}$, ${width}$}}", steps
