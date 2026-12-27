"""La solución de un circuito en LaTeX: el circuito, sus resultados y los pasos, listos para un informe.

El contenido es el mismo que se ve en la terminal (circuit_report.py): aquí solo se escribe de otra manera.
"""

import math
import re

from sextant.circuit_report import Writer, balance_rows, both, frequency_text, power, real_text, step_blocks
from sextant.circuit_solver import Solution
from sextant.circuit_thevenin import Thevenin, thevenin_blocks
from sextant.circuit_unknown import Answer, answer_blocks, unknown_blocks
from sextant.circuits import PACKAGES, Branch, Circuit, picture_latex, place
from sextant.i18n import language, tr
from sextant.latex import (
    DOCUMENT, SPANISH_BABEL, _numbers, _quantity, _with_unit, latex_text, name_latex, table_tex,
)

CORNERS = ((-0.25, 0.25, "south east"), (0.25, 0.25, "south west"), (-0.25, -0.25, "north east"), (0.25, -0.25, "north west"))
FORMULA = re.compile("\x02([^\x03]*)\x03")          # una fórmula en mitad de una frase


def _name(text: str) -> str:
    """'R_1' → 'R_{1}'; 'T_1, primario' → 'T_{1},\\ \\text{primario}'"""
    name, comma, rest = text.partition(", ")
    tex = name_latex(name) if name.isidentifier() else f"\\text{{{latex_text(name)}}}"
    return tex + (f",\\ \\text{{{latex_text(rest)}}}" if comma else "")


def _amount(text: str) -> str:
    """'12.3 mA' → '\\qty{12.3}{mA}'; vale también '(3 - 4j) Ω' y '5 ∠ 53.13° V'"""
    value, _, unit = text.rpartition(" ")
    if not value or unit[-1:] in "°j)" or unit[-1:].isdigit():       # sin unidad
        return _numbers(text)
    if re.search("[j∠]", value):
        return _with_unit(_numbers(value), unit)
    return _quantity(value, unit)


LATEX = Writer(name=_name, amount=_amount, inline=lambda text: f"\x02{text}\x03",
               words=lambda text: f"\\text{{{latex_text(text)}}}", minus="-", dot="\\cdot ", omega="\\omega ", square="^{2}")


def _prose(text: str) -> str:
    """Una frase, con sus fórmulas."""
    parts = FORMULA.split(text)
    return "".join(f"${part}$" if k % 2 else latex_text(part, numbers=True) for k, part in enumerate(parts))


def _fitted(body: str) -> str:
    """Algo que no se puede partir: se encoge si no cabe a lo ancho."""
    return ("\\begin{center}\n\\resizebox{\\ifdim\\width>\\linewidth\\linewidth\\else\\width\\fi}{!}{%\n"
            f"{body}}}\n\\end{{center}}")


def blocks_latex(blocks: list[tuple]) -> str:
    """Los trozos de circuit_report.py, en LaTeX."""
    out = []
    for what, *content in blocks:
        if what == "title":
            out.append(f"\\{'subsection' if content[1] == 1 else 'subsubsection'}*{{{_prose(content[0])}}}")
        elif what == "text":
            out.append(_prose(content[0]))
        elif what == "notes":
            out.append("\n\n".join(f"\\noindent\\quad ${formula}$: {_prose(text)}" for formula, text in content[0]))
        elif what == "rows" and content[0]:
            if len(content[0][0]) == 1:       # una fórmula por renglón, que se parte sola si es larga
                out.append("\n\n".join(f"\\noindent\\hangindent=3em\\quad ${row[0]}$" for row in content[0]))
            else:
                rows = " \\\\\n".join(" & ".join(f"${cell}$" if cell else "" for cell in row) for row in content[0])
                out.append(_fitted(f"\\begin{{tabular}}{{{'l' * max(map(len, content[0]))}}}\n{rows}\n\\end{{tabular}}"))
        elif what == "system" and content[0]:
            names, matrix, known = content
            grid, unknowns, right = (" \\\\\n".join(rows) for rows in (
                [" & ".join(map(_numbers, row)) for row in matrix], names, map(_numbers, known)))
            out.append(_fitted(
                f"$\\left(\\begin{{array}}{{{'r' * len(names)}}}\n{grid}\n\\end{{array}}\\right)\n"
                f"\\left(\\begin{{array}}{{c}}\n{unknowns}\n\\end{{array}}\\right) =\n"
                f"\\left(\\begin{{array}}{{r}}\n{right}\n\\end{{array}}\\right)$"))
        elif what == "drawing":
            out.append(_fitted("%\n".join(picture_latex(circuit) + ("\\qquad" if k < len(content[0]) - 1 else "")
                                          for k, circuit in enumerate(content[0]))))
    return "\n\n".join(out)


def tables(solution: Solution) -> str:
    """Las tablas de los resultados: nudos, elementos y balance de potencias."""
    def cells(value: complex, unit: str) -> list[str]:
        return [f"${_amount(text)}$" for text in both(solution, value, unit)]

    def words(text: str) -> str:
        return latex_text(text)

    ac = solution.ac
    forms = [words(tr("binómica")), words(tr("polar"))] if ac else [words(tr("tensión"))]
    nodes = table_tex([words(tr("nudo")), *forms],
                      [[f"$V({n})$", *cells(v, "V")] for n, v in enumerate(solution.potentials)], "l" * (1 + len(forms)),
                      title=words(tr("Tensiones de los nudos")))
    rows = []
    for k, part in enumerate(solution.parts):
        if solution.voltages[k] is None:
            continue
        p, q = power(solution, k)
        rows.append([f"${_name(part.label)}$", cells(solution.voltages[k], "V")[-1], cells(solution.currents[k], "A")[-1],
                     *(f"${_amount(text)}$" for text in ([real_text(p, 'W')] + [real_text(q, 'VAr')] * ac))])
    elements = table_tex([words(tr("elemento")), "$V$", "$I$", "$P$", *(["$Q$"] if ac else [])], rows, "l" * (5 if ac else 4),
                         title=words(tr("Tensión, corriente y potencia de cada elemento")))
    head, *lines = balance_rows(solution)
    total = table_tex([words(cell) for cell in head], [[f"${name}$", *(f"${_amount(text)}$" for text in texts)] for name, *texts in lines],
                      "llll", title=words(tr("Balance de potencias")))
    signs = words(tr("Una potencia positiva es absorbida y una negativa, cedida."))
    notes = "".join(f"\n\n{words(note)}" for note in solution.notes)
    return f"{nodes}\n\n{elements}\n\n{signs}\n\n{total}{notes}"


def numbered_picture(solution: Solution, circuit: Circuit) -> str:
    """El dibujo del circuito, con el número de cada nudo."""
    # Dónde hay textos, más o menos: el nombre en el centro del elemento y la corriente, cerca de un extremo.
    texts = []
    for e in circuit.elements:
        if isinstance(e, Branch):
            half = math.dist(e.start, e.end) / 2
            texts += place(e, [(0, 0.6), (0, -0.6), *((x, y) for x in (half / 2 + 0.3, -half / 2 - 0.3) for y in (0.4, -0.4) if e.current)])
        else:
            texts.append(e.at)
    marks = []
    for n, node in enumerate(solution.nodes):
        places = [(point, corner) for corner in CORNERS for point in node.points]
        clear = [min((math.dist((x + dx, y + dy), text) for text in texts), default=1) for (x, y), (dx, dy, _) in places]
        point, (*_, anchor) = places[clear.index(max(clear))] if max(clear) < 0.6 else next(
            spot for spot, room in zip(places, clear) if room >= 0.6)
        marks.append((point, anchor, f"({n})"))
    return _fitted(picture_latex(circuit, marks))


def report_latex(circuit: Circuit, answer: Answer, found: Thevenin | None = None) -> str:
    """El informe: el circuito, la incógnita, los resultados, los pasos y, si se ha pedido, el equivalente."""
    first = answer.solutions[0]
    parts = [numbered_picture(first, circuit), _prose(frequency_text(first))]
    if answer.unknown:
        parts.append(blocks_latex(answer_blocks(circuit, answer.unknown, LATEX)))
        parts.append(blocks_latex(unknown_blocks(circuit, answer.unknown, LATEX)))
    for n, solution in enumerate(answer.solutions):
        title = tr("Resultados") if len(answer.solutions) == 1 else tr("Resultados de la solución {}", n + 1)
        parts.append(f"\\subsection*{{{latex_text(title)}}}\n\n{tables(solution)}")
        parts.append(blocks_latex(step_blocks(solution, LATEX)))
    if found:
        parts.append(blocks_latex(thevenin_blocks(found, LATEX)))
    return "\n\n".join(parts) + "\n"


def report_file(circuit: Circuit, answer: Answer, found: Thevenin | None = None, document: bool = False) -> str:
    """El .tex: un fragmento para incluir con \\input o, con `document`, un documento completo."""
    from sextant import __version__

    body = report_latex(circuit, answer, found)
    heading = "% " + tr("Circuito resuelto por Sextant {}", __version__) + "\n"
    needs = PACKAGES.replace("siunitx", "siunitx, booktabs, graphicx")
    if document:
        spanish = language() == "es"
        text = (DOCUMENT.replace("<babel>", SPANISH_BABEL if spanish else "english")
                .replace("<decimal>", "," if spanish else ".")
                .replace("\\usepackage{booktabs, graphicx, siunitx}", "\\usepackage{booktabs, graphicx, siunitx, circuitikz}"))
        return heading + text.replace("<body>", body)
    return (heading + "% " + tr("Tu preámbulo necesita (circuitikz 1.4.6 o posterior, de 2022):") + f"\n%     {needs}\n"
            + "\\par\\begingroup\n" + body + "\\par\\endgroup\n")
