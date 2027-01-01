"""El código LaTeX de una estructura, de dos maneras que se ven igual.

- TikZ suelto (lo normal): compila en cualquier documento, solo con TikZ.
- Con las macros de data/sextant_estructuras.sty: más corto y más fácil de retocar. El archivo va junto al .tex.

Los sitios los da structure_layout.py, y los estilos del TikZ suelto se leen del propio .sty: así no hay dos
versiones del mismo dibujo. write_latex() es lo único que escribe archivos.
"""

import re
from functools import cache
from pathlib import Path
from types import SimpleNamespace

from sextant import __version__
from sextant.drawing import Point
from sextant.i18n import tr
from sextant.structure_layout import EDGE, layout
from sextant.structures import Span, Structure, along, check, circle, crown, distance, same

STYLE_FILE = "sextant_estructuras.sty"
STYLE_PATH = Path(__file__).parent / "data" / STYLE_FILE
PACKAGES = "\\usepackage{tikz}\n\\usetikzlibrary{arrows.meta, bending}"
MACROS = "\\usepackage{sextant_estructuras}"
DOCUMENT = r"""\documentclass[border=5mm]{standalone}
\usepackage{iftex}
\ifpdftex\usepackage[T1]{fontenc}\fi
\usepackage{lmodern}
<packages>

\begin{document}
<picture>\end{document}
"""


# --- Números y puntos ---

def _n(value: float) -> str:
    """2.50 → '2.5'; -0.0001 → '0'"""
    return f"{round(value, 3) + 0:.3f}".rstrip("0").rstrip(".")


def _xy(point: Point) -> str:
    return f"{_n(point[0])},{_n(point[1])}"


def _away(point: Point, origin: Point) -> str:
    """Lo que hay de un punto a otro: '0.3,-0.2'"""
    return _xy((point[0] - origin[0], point[1] - origin[1]))


def _angle(value: float) -> str:
    """Un ángulo entre −180° y 180°."""
    return _n(180 - (180 - value) % 360)


# --- El camino de las barras ---

def _joined(structure_members: list[Span]) -> list[list[tuple[Span, bool]]]:
    """Las barras unidas por sus extremos, para que las esquinas salgan limpias: [[(barra, del revés)...]...]"""
    left, chains = [m for m in structure_members if m.kind != "tie"], []
    while left:
        chain = [(left.pop(0), False)]
        for at_end in (True, False):
            while True:
                member, turned = chain[-1] if at_end else chain[0]
                tip = member.start if turned == at_end else member.end
                following = next((m for m in left if same(m.start, tip) or same(m.end, tip)), None)
                if following is None:
                    break
                left.remove(following)
                if at_end:
                    chain.append((following, not same(following.start, tip)))
                else:
                    chain.insert(0, (following, same(following.start, tip)))
        chains.append(chain)
    return chains


def _chain_path(chain: list[tuple[Span, bool]], name) -> str:
    """'(A) -- (B) -- (C)'; un arco, con arc o con parabola."""
    first, turned = chain[0]
    text = name(first.end if turned else first.start)
    for member, turned in chain:
        end = name(member.start if turned else member.end)
        if member.kind == "parabolic arch":
            text += f" parabola bend ({_xy(crown(member))}) {end}"
        elif member.kind == "circular arch":
            _, radius, start, sweep = circle(member)
            if turned:
                start, sweep = start + sweep, -sweep
            text += f" arc[start angle={_angle(start)}, delta angle={_n(sweep)}, radius={_n(radius)}]"
        else:
            text += f" -- {end}"
    return text


# --- Cada bloque, en los dos códigos ---

def _nodes(found, name, macros) -> list[str]:
    if macros:
        return [f"\\{'centro' if l.dot else 'nudo'}[{_away(l.text_at, l.at)}]{{{l.element.text}}}{{({_xy(l.at)})}}" for l in found.letters]
    lines = [f"\\coordinate ({l.element.text}) at ({_xy(l.at)});" for l in found.letters]
    lines += [f"\\fill ({l.element.text}) circle[radius=0.04];" for l in found.letters if l.dot]
    return lines + [f"\\path ({l.element.text}) ++({_away(l.text_at, l.at)}) node[letra] {{{l.element.text}}};" for l in found.letters]


def _dimensions(found, name, macros) -> list[str]:
    lines = []
    for d in found.dimensions:
        start, end = d.element.start, d.element.end
        middle, centre = along(start, end, 0.5), along(d.a, d.b, 0.5)
        if macros:
            moved = [] if same(d.text_at, centre) else [f"texto={{{_away(d.text_at, middle)}}}"]
            moved += [f"{side}={_n(start)}" for side, start in zip(("desde P", "desde Q"), d.starts) if _n(start) != _n(EDGE)]
            points = f"{{{_bare(name(start))}}}{{{_bare(name(end))}}}"
            if d.element.direction == "normal":
                size = ((d.a[0] - start[0]) * (start[1] - end[1]) + (d.a[1] - start[1]) * (end[0] - start[0])) / distance(start, end)
                lines.append(f"\\cota{_options([f'desfase={_n(size)}', *moved])}{points}{{{d.tex}}}")
            else:
                flat = d.element.direction == "x"
                lines.append(f"\\cota{'H' if flat else 'V'}{_options(moved)}{points}{{{_n(d.a[1] if flat else d.a[0])}}}{{{d.tex}}}")
            continue
        lines += [f"\\draw[auxiliar] ({_xy(a)}) -- ({_xy(b)});" for a, b in d.edges]
        line = f"\\draw[cota] ({_xy(d.a)}) -- ({_xy(d.b)})"
        if same(d.text_at, centre):
            lines.append(f"{line} node[midway, texto cota] {{{d.tex}}};")
        else:
            lines += [f"{line};", f"\\node[texto cota] at ({_xy(d.text_at)}) {{{d.tex}}};"]
    return lines


def _bare(name: str) -> str:
    """El punto como argumento de una macro: '(A)' → 'A'; '(3,0)' se queda igual."""
    return name if "," in name else name[1:-1]


def _guides(found, name, macros) -> list[str]:
    paths = [f"{name(g.start)} -- {name(g.end)}" for g in found.guides]
    return [f"\\guia{{{p}}}" if macros else f"\\draw[guia] {p};" for p in paths]


def _bars(found, name, macros) -> list[str]:
    chains, lines = [_chain_path(chain, name) for chain in _joined(found.members)], []
    if chains and macros:
        lines.append(f"\\barras{{{'  '.join(chains)}}}")
    elif chains:
        lines += [f"\\draw[{style}] {'  '.join(chains)};" for style in ("borde", "relleno")]
    for m in found.members:
        if m.kind != "tie":
            continue
        a, b = name(m.start), name(m.end)
        lines += [f"\\tirante{{{_bare(a)}}}{{{_bare(b)}}}"] if macros else [
            f"\\draw[tirante] {a} -- {b};",
            f"\\draw[tirante, fill=white] {a} circle[radius=0.07] {b} circle[radius=0.07];"]
    return lines


SUPPORTS = {"pinned support": ("apoyoFijo", "apoyo fijo"), "roller support": ("apoyoMovil", "apoyo movil"),
            "fixed support": ("empotramiento", "empotramiento")}


def _supports(found, name, macros) -> list[str]:
    lines = []
    for s in found.supports:
        macro, pic = SUPPORTS[s.kind]
        angle = _angle(s.angle)
        if macros:
            lines.append(f"\\{macro}{'' if angle == '0' else f'[angulo={angle}]'}{{{_bare(name(s.at))}}}")
        else:
            lines.append(f"\\pic{'' if angle == '0' else f'[rotate={angle}]'} at {name(s.at)} {{{pic}}};")
    return lines + [f"\\rotula{{{_bare(name(h.at))}}}" if macros else f"\\draw[rotula] {name(h.at)} circle[radius=0.12];"
                    for h in found.hinges]


def _moving(a: Point, b: Point, count: int) -> str:
    """El punto número \\i de los que dividen a-b en partes iguales: '({6*\\i/12},0.14)'"""
    def one(start: float, size: float) -> str:
        if _n(size) == "0":
            return _n(start)
        first = "" if _n(start) == "0" else _n(start)
        return f"{{{first}{'-' if size < 0 else '+' if first else ''}{_n(abs(size))}*\\i/{count}}}"

    return f"({one(a[0], b[0] - a[0])},{one(a[1], b[1] - a[1])})"


def _loads(found, name, macros) -> list[str]:
    lines = []
    for l in found.loads:
        e, middle = l.element, along(l.element.start, l.element.end, 0.5)
        if macros:
            options = [f"alto={_n(e.height)}"] if e.height != 0.7 else []
            if e.direction != "projected":
                options += [f"separacion={_n(l.away)}"] if _n(l.away) != "0.14" else []
                options += ["vertical"] if e.direction == "vertical" else []
            options.append(f"flechas={l.count}")
            options += [("debajo" if e.direction == "projected" else "derecha")] if e.flipped else []
            options += ["tira"] if l.pull else []
            options += [f"texto={{{_away(l.text_at, middle)}}}"] if l.tex else []
            level = f"{{{_n(l.polygon[0][1])}}}" if e.direction == "projected" else ""
            lines.append(f"\\carga{'Horizontal' if level else ''}[{', '.join(options)}]{{{_bare(name(e.start))}}}{{{_bare(name(e.end))}}}"
                         f"{level}{{{_n(e.q1)}}}{{{_n(e.q2)}}}{{{l.tex}}}")
            continue
        lines += [f"\\draw[guia] {name(p)} -- ({_xy(q)});" for p, q in l.ends]
        lines.append("\\draw[carga, fill=colorCarga!8] " + " -- ".join(f"({_xy(p)})" for p in l.polygon) + (" -- cycle;" if e.direction == "projected" else ";"))
        foot, top = _moving(l.polygon[0], l.polygon[3], l.count), _moving(l.polygon[1], l.polygon[2], l.count)
        tail, tip = (foot, top) if l.pull else (top, foot)
        lines.append(f"\\foreach \\i in {{{l.arrows[0]},...,{l.arrows[-1]}}}")
        lines.append(f"  \\draw[flecha carga] {tail} -- {tip};")
        if l.tex:
            lines.append(f"\\node[texto, text=colorCarga!70!black] at ({_xy(l.text_at)}) {{{l.tex}}};")
    return lines


def _forces(found, name, macros) -> list[str]:
    lines = []
    for f in found.forces:
        at = name(f.at)
        if macros:
            options = [f"largo={_n(f.long)}"] if _n(f.long) != "0.95" else []
            options += [f"separacion={_n(f.away)}"] if _n(f.away) != "0.14" else []
            options += ["empuja"] if f.push and not f.weight else []
            options += [f"lado={_n(f.shift)}"] if f.shift else []
            options += [f"texto={{{_away(f.text_at, f.at)}}}"] if f.tex else []
            angle = "" if f.weight else f"{{{_angle(f.angle)}}}"
            lines.append(f"\\{'peso' if f.weight else 'fuerza'}{_options(options)}"
                         f"{{{_bare(at)}}}{angle}{{{f.tex}}}")
            continue
        tail, tip = (f.near, f.far) if f.push else (f.far, f.near)
        lines.append(f"\\draw[fuerza] {at} ++({_away(tail, f.at)}) -- ++({_angle(f.angle)}:{_n(f.long)});")
        if f.weight:
            lines.append(f"\\fill[colorFuerza] {at} circle[radius=0.06];")
        if f.tex:
            lines.append(f"\\path {at} ++({_away(f.text_at, f.at)}) node[texto, text=colorFuerza!75!black] {{{f.tex}}};")
    for m in found.moments:
        at, half = name(m.at), abs(m.last - m.first) / 2
        if macros:
            options = ["horario"] if m.element.clockwise else []
            options += [f"radio={_n(m.radius)}"] if m.radius != 0.42 else []
            options += [f"centro={_angle(m.middle)}"] if _angle(m.middle) != "90" else []
            options += [f"abre={_n(half)}"] if half != 65 else []
            options += [f"texto={{{_away(m.text_at, m.at)}}}"] if m.tex else []
            lines.append(f"\\momento{_options(options)}{{{_bare(at)}}}{{{m.tex}}}")
            continue
        lines.append(f"\\draw[momento] {at} ++({_angle(m.first)}:{_n(m.radius)}) arc[start angle={_angle(m.first)}, "
                     f"delta angle={_n(m.last - m.first)}, radius={_n(m.radius)}];")
        lines.append(f"\\fill[colorMomento] {at} circle[radius=0.045];")
        if m.tex:
            lines.append(f"\\path {at} ++({_away(m.text_at, m.at)}) node[texto, text=colorMomento!80!black] {{{m.tex}}};")
    return lines


def _options(options: list[str]) -> str:
    return f"[{', '.join(options)}]" if options else ""


def _angles(found, name, macros) -> list[str]:
    lines = []
    for a in found.angles:
        at, first, sweep, radius = name(a.at), _angle(a.first), _n(a.sweep), _n(a.radius)
        for way in a.sides:
            side = f"{at} -- ++({_angle(way)}:{_n(a.radius + 0.35)})"
            lines.append(f"\\guia{{{side}}}" if macros else f"\\draw[guia] {side};")
        if macros:
            options = ([f"radio={radius}"] if a.radius != 0.5 else []) + [f"texto={{{_away(a.text_at, a.at)}}}"]
            lines.append(f"\\angulo{_options(options)}{{{_bare(at)}}}{{{first}}}{{{sweep}}}{{{a.tex}}}")
            continue
        lines += [f"\\draw[angulo] {at} ++({first}:{radius}) arc[start angle={first}, delta angle={sweep}, radius={radius}];",
                  f"\\path {at} ++({_away(a.text_at, a.at)}) node[texto angulo] {{{a.tex}}};"]
    return lines


# --- La leyenda ---

def _criterion(found) -> SimpleNamespace:
    """Los nombres de los ejes y de los esfuerzos, y las filas de la tabla: solo lo que hay en el dibujo."""
    flat = found.structure.notation == "xz"      # z hacia abajo; con xy, y hacia arriba
    names = SimpleNamespace(axis="z" if flat else "y", turn=-90 if flat else 90, shear="V_z" if flat else "V_y",
                            bending="M_y" if flat else "M_z")
    side = "$z$" if flat else "$-y$"
    kinds = {e.kind for e in found.structure.elements}
    rows = [("Fuerza", tr("Fuerzas y reacciones"), tr("hacia $X$ y hacia $Y$"))]
    rows += [("Momento", tr("Momentos"), tr("antihorarios"))]
    rows += [("Carga", tr("Cargas repartidas"), tr("hacia {} (abajo, en una viga)", side))] if "distributed load" in kinds else []
    rows += [("Esfuerzo", tr("Axil {}", "$N_x$"), tr("tracción")),
             ("Esfuerzo", tr("Cortante {}", f"${names.shear}$"), tr("gira la rebanada en sentido horario")),
             ("Esfuerzo", tr("Flector {}", f"${names.bending}$"), tr("tracciona la fibra del lado {}", side))]
    names.rows = rows
    names.titles = (tr("Ejes globales"), tr("Ejes de cada barra"), tr("Esfuerzos positivos"))
    return names


def _axes(found, name, macros) -> list[str]:
    names, lines = _criterion(found), []
    for a in found.axes:
        if a is None:
            continue
        at, angle = f"({_xy(a.at)})", _angle(a.angle)
        if macros:
            lines.append(f"\\ejes{'' if names.turn == -90 else '[giro=90]'}{{{at}}}{{{angle}}}{{x}}{{{names.axis}}}")
            continue
        for way, letter in ((a.angle, "x"), (a.angle + names.turn, names.axis)):
            lines.append(f"\\draw[eje] {at} -- ++({_angle(way)}:0.5);")
            lines.append(f"\\path {at} ++({_angle(way)}:0.64) node[texto eje] {{${letter}$}};")
    return lines


def _legend(found, name, macros) -> list[str]:
    if found.legend is None:
        return []
    names, at = _criterion(found), f"({_xy(found.legend)})"
    marks = "\\marca{{{}}}" if macros else "\\textcolor{{color{}}}{{\\rule{{1ex}}{{1ex}}}}"
    rows = [f"{marks.format(colour)} & {what} & {positive}\\\\" for colour, what, positive in names.rows]
    if macros:
        titles = "".join(f"{{{title}}}" for title in names.titles)
        options = [f"titulos={{{titles}}}"] + ([] if names.axis == "z" else
                                               ["giro=90", "eje=y", f"cortante={names.shear}", f"flector={names.bending}"])
        return [f"\\criterio[{', '.join(options)}]{{{at}}}{{%", *(f"  {row}" for row in rows), "}"]
    titles = [f"\\node[leyenda, anchor=base west] at ({x},-0.4) {{\\bfseries {title}}};"
              for x, title in zip(("0.2", "2.6", "5.7"), names.titles)]
    body = [line.replace("<giro>", str(names.turn)).replace("<eje>", names.axis).replace("<V>", names.shear)
            .replace("<M>", names.bending) for line in LEGEND]
    table = ["\\node[leyenda, anchor=north west] (tabla) at (0.2,-2.5) {\\renewcommand\\arraystretch{1.1}%",
             "  \\begin{tabular}{@{}c@{\\ \\ }l@{\\quad}l@{}}", *(f"    {row}" for row in rows), "  \\end{tabular}};"]
    frame = ["\\draw[black!25] (0,-2.35) -- (8.7,-2.35);",
             "\\draw[black!35, rounded corners=2pt] (0,0) rectangle ([yshift=-0.15cm]8.7,0 |- tabla.south);"]
    return [f"\\begin{{scope}}[shift={{{at}}}]", *(f"  {line}" for line in titles + body + table + frame), "\\end{scope}"]


LEGEND = r"""\draw[eje] (0.5,-2) -- ++(0.9,0) node[texto eje, right] {$X$};
\draw[eje] (0.5,-2) -- ++(0,0.9) node[texto eje, above] {$Y$};
\draw[momento] (0.5,-2) ++(12:0.6) arc[start angle=12, end angle=78, radius=0.6];
\node[texto eje, text=colorMomento] at (1.12,-1.38) {$M$};
\draw[borde] (2.9,-1.5) -- (4.7,-1.5);
\draw[relleno] (2.9,-1.5) -- (4.7,-1.5);
\draw[eje] (3.3,-1.5) -- ++(1,0) node[texto eje, above=3pt] {$x$};
\draw[eje] (3.3,-1.5) -- ++(<giro>:0.65) node[texto eje, right=2pt] {$<eje>$};
\fill[colorBarra!15] (6.75,-1.8) rectangle (7.35,-1.2);
\draw[line width=0.7pt] (6.75,-1.8) rectangle (7.35,-1.2);
\begin{scope}[draw=colorEsfuerzo, line width=1pt, -{Stealth[length=1.9mm, width=1.5mm, bend]}]
  \draw (6.55,-1.5) -- (5.85,-1.5);  \draw (7.55,-1.5) -- (8.25,-1.5);
  \draw (6.6,-1.8) -- (6.6,-1.2);    \draw (7.5,-1.2) -- (7.5,-1.8);
  \draw[halo] (7.05,-1.5) ++(220:0.85) arc[start angle=220, end angle=140, radius=0.85];
  \draw[halo] (7.05,-1.5) ++(-40:0.85) arc[start angle=-40, end angle=40, radius=0.85];
\end{scope}
\begin{scope}[every node/.style={texto eje, text=colorEsfuerzo}]
  \node at (5.85,-1.72) {$N_x$};  \node at (8.25,-1.72) {$N_x$};
  \node at (6.6,-1.02) {$<V>$};  \node at (7.5,-1.98) {$<V>$};
  \node at (6.1,-0.85) {$<M>$};   \node at (8,-0.85) {$<M>$};
\end{scope}""".splitlines()


# --- El dibujo entero ---

BLOCKS = (
    (tr("Nudos"), _nodes), (tr("Líneas de guía"), _guides), (tr("Barras"), _bars), (tr("Cotas"), _dimensions),
    (tr("Cargas repartidas"), _loads), (tr("Apoyos y rótulas"), _supports), (tr("Fuerzas y momentos"), _forces),
    (tr("Ángulos"), _angles), (tr("Ejes de cada barra"), _axes), (tr("Criterio de signos"), _legend),
)
PICS = {
    "apoyo fijo": r"""apoyo fijo/.pic={
  \draw[apoyo] (0,-0.11) -- (-0.22,-0.43) -- (0.22,-0.43) -- cycle;
  \draw[apoyo] (-0.34,-0.43) -- (0.34,-0.43);
  \foreach \i in {0,...,8} \draw[rayado] ({-0.34+0.085*\i},-0.43) -- ++(-0.09,-0.13);
}""",
    "apoyo movil": r"""apoyo movil/.pic={
  \draw[apoyo] (0,-0.11) -- (-0.22,-0.36) -- (0.22,-0.36) -- cycle;
  \draw[apoyo] (-0.11,-0.415) circle[radius=0.055] (0.11,-0.415) circle[radius=0.055];
  \draw[apoyo] (-0.34,-0.47) -- (0.34,-0.47);
  \foreach \i in {0,...,8} \draw[rayado] ({-0.34+0.085*\i},-0.47) -- ++(-0.09,-0.13);
}""",
    "empotramiento": r"""empotramiento/.pic={
  \draw[apoyo] (-0.4,-0.11) -- (0.4,-0.11);
  \foreach \i in {0,...,8} \draw[rayado] ({-0.4+0.1*\i},-0.11) -- ++(-0.09,-0.13);
}""",
}


@cache
def _styles() -> tuple[dict[str, str], dict[str, str]]:
    """({color: RGB}, {estilo: lo que lleva}) del .sty, con los nombres del TikZ suelto."""
    text = STYLE_PATH.read_text(encoding="utf-8")
    colours = dict(re.findall(r"\\definecolor\{sxe(\w+)\}\{RGB\}\{([\d,]+)\}", text))
    styles = dict(re.findall(r"^    sxe/([\w ]+)/\.style\s*= \{(.*)\},$", text, re.M))
    return colours, {name: re.sub(r"sxe([A-Z])", r"color\1", value.replace("sxe/", "")) for name, value in styles.items()}


def _used(body: str) -> tuple[list[str], list[str]]:
    """Los colores y los estilos que usa un dibujo: solo se escriben esos."""
    colours, styles = _styles()
    pics = [pic for name, pic in PICS.items() if f"{{{name}}}" in body]
    options = [styles["dibujo"]]
    wanted = set()
    grown = body + "".join(pics)
    while True:
        more = {name for name in styles if name not in wanted and re.search(rf"[\[{{ ,]{name}[\],}}]", grown)}
        if not more:
            break
        wanted |= more
        grown += "".join(f"{{{styles[name]}}}" for name in more)
    options += [f"{name}/.style={{{value}}}" for name, value in styles.items() if name in wanted and name != "dibujo"]
    options += pics
    return [f"\\definecolor{{color{name}}}{{RGB}}{{{rgb}}}" for name, rgb in colours.items() if f"color{name}" in grown], options


def picture_latex(structure: Structure, macros: bool = False) -> str:
    """El dibujo, en TikZ suelto o con las macros. Lanza un ValueError si hay algo mal puesto."""
    check(structure)
    found = layout(structure)
    names = [(l.at, l.element.text) for l in found.letters]
    name = lambda point: next((f"({text})" for at, text in names if same(at, point)), f"({_xy(point)})")
    blocks = [(title, write(found, name, macros)) for title, write in BLOCKS]
    body = "\n".join("".join(f"  {line}\n" for line in [f"% {title}", *lines]) for title, lines in blocks if lines)
    if macros:
        return f"\\begin{{estructuraplana}}\n{body}\\end{{estructuraplana}}\n"
    colours, options = _used(body)
    style = ",\n".join("  " + option.replace("\n", "\n  ") for option in options)
    return ("\\begingroup\n" + "".join(f"{line}\n" for line in colours)
            + f"\\begin{{tikzpicture}}[\n{style}]\n{body}\\end{{tikzpicture}}\n\\endgroup\n")


def structure_latex(structure: Structure, document: bool = False, macros: bool = False) -> str:
    """El código de una estructura: un fragmento para pegar o, con document, un documento completo."""
    heading = "% " + tr("Estructura generada por Sextant {}", __version__) + "\n"
    if structure.scale:
        heading += "% " + tr("Escala del dibujo: {}", structure.scale.strip()) + "\n"
    picture = picture_latex(structure, macros)
    packages = MACROS if macros else PACKAGES
    if document:
        return heading + DOCUMENT.replace("<packages>", packages).replace("<picture>", picture)
    needs = tr("Tu preámbulo necesita, con {} en la misma carpeta:", STYLE_FILE) if macros else tr("Tu preámbulo necesita:")
    return heading + f"% {needs}\n" + "".join(f"%     {line}\n" for line in packages.splitlines()) + picture


# --- Exportar ---

def other_style(path: str | Path) -> Path | None:
    """El sextant_estructuras.sty que hay junto a un .tex, si no es igual que el de Sextant."""
    style = Path(path).expanduser().parent / STYLE_FILE
    try:
        return None if style.read_text(encoding="utf-8") == STYLE_PATH.read_text(encoding="utf-8") else style
    except FileNotFoundError:
        return None
    except UnicodeDecodeError:
        return style


def write_latex(path: str | Path, structure: Structure, document: bool = False, macros: bool = False,
                overwrite: bool = False, replace_style: bool = False) -> list[Path]:
    """Exporta una estructura y devuelve los archivos que ha escrito. Con las macros, copia el .sty junto al .tex.

    Lanza FileExistsError, sin escribir nada, si el .tex ya existe o si hay otro .sty distinto con ese
    nombre y no se ha dado permiso para cambiarlos: son dos permisos, uno para cada archivo.
    """
    path = Path(path).expanduser()
    if path.suffix.lower() != ".tex":
        path = path.with_name(path.name + ".tex")
    text = structure_latex(structure, document, macros)
    if path.exists() and not overwrite:
        raise FileExistsError(tr("ya existe {}", path))
    if macros and other_style(path) and not replace_style:
        raise FileExistsError(tr("ya hay un {} distinto en {}", STYLE_FILE, path.parent))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    style = path.with_name(STYLE_FILE)
    if not macros or style.exists() and not other_style(path):
        return [path]
    style.write_bytes(STYLE_PATH.read_bytes())
    return [path, style]
