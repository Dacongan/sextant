"""El equivalente de Thévenin y el de Norton entre dos puntos de un circuito.

Todo sale de solve(): V_th, con un voltímetro donde estaba la carga; Z_th, con las fuentes
independientes a 0 y una de prueba de 1 A; y la corriente de Norton, con un amperímetro. Puede faltar
uno de los dos: sin Z_th (infinita) no hay Thévenin, y con Z_th = 0 no hay Norton.
circuit_report.py lo escribe.
"""

import math
import re
from typing import NamedTuple

from sextant.circuit_report import TEXT, Writer, both, difference, rounded, polar_text, rect_text, step_blocks
from sextant.circuit_solver import BALANCE, Solution, labels, solve, turned_off
from sextant.circuits import KINDS, TOLERANCE, Branch, Circuit, Device, Point
from sextant.i18n import tr

BETWEEN = "A–B"                       # cómo se llama lo que se pone entre los dos terminales


class Thevenin(NamedTuple):
    whole: Solution                   # el circuito entero
    ends: tuple[Point, Point]         # los terminales A, el +, y B
    load: int | None                  # el puesto de la carga que se quita; None si se han dado dos nudos
    source: Solution                  # sin la carga: en vacío o, si no se puede, en cortocircuito
    probe: Solution                   # con las fuentes a 0 y una de prueba de 1 A o, si no se puede, de 1 V
    voltage: complex | None           # V_th; None si no hay Thévenin
    current: complex | None           # I_N; None si no hay Norton
    impedance: complex | None         # Z_th; None si es infinita

    @property
    def base(self) -> Circuit:
        """El circuito sin la carga."""
        return without(self.whole.circuit, self.load)


def without(circuit: Circuit, load: int | None) -> Circuit:
    return circuit._replace(elements=[e for k, e in enumerate(circuit.elements) if k != load])


def find_ends(whole: Solution, text: str) -> tuple[tuple[Point, Point], int | None]:
    """Los puntos A y B, y la carga, de lo que se escribe: 'R_3', o dos nudos, '2, 0' o 'A, B'."""
    names = [name for name in re.split(r"[\s,;]+", text.strip()) if name]
    if len(names) == 1:
        return _ends_of_load(whole, names[0])
    if len(names) != 2:
        raise ValueError(tr("Escribe la carga, como R_1, o dos nudos, como 1, 0"))
    points, found = [], []
    for name in names:
        n = next((n for n, node in enumerate(whole.nodes) if name == str(n) or name in node.names), None)
        if n is None:
            raise ValueError(tr("No hay ningún nudo {}. Hay del 0 al {}", name, len(whole.nodes) - 1))
        found.append(n)
        points.append(whole.nodes[n].points[0])
    if found[0] == found[1]:
        raise ValueError(tr("Los dos nudos son el mismo: elige dos distintos"))
    return tuple(points), None


def _ends_of_load(whole: Solution, name: str) -> tuple[tuple[Point, Point], int]:
    elements = whole.circuit.elements
    k = next((k for k, label in enumerate(labels(whole.circuit)) if label == name and elements[k].kind != "wire"), None)
    if k is None:
        raise ValueError(tr("No hay ningún elemento que se llame {}", name))
    load = elements[k]
    if isinstance(load, Device):
        raise ValueError(tr("{} no puede ser la carga: tiene que ser un elemento de dos terminales", name))
    for e in elements:
        what = KINDS[e.kind].control
        if what and e is not load and e.control and e.control == getattr(load, what):
            raise ValueError(tr("{} depende de {}, que es de {}: si se quita, el circuito cambia. No se puede hallar "
                                "su equivalente", labels(whole.circuit)[elements.index(e)], e.control, name))
    plus_first = (not KINDS[load.kind].source) != load.voltage_reversed
    return ((load.start, load.end) if plus_first else (load.end, load.start)), k


def thevenin(whole: Solution, text: str) -> Thevenin:
    """El equivalente que ve una carga, o entre dos nudos. ValueError si no existe ninguno, con el motivo."""
    ends, load = find_ends(whole, text)
    a, b = ends
    base = without(whole.circuit, load)
    source, kinds = "ac " if whole.ac else "", {"ac": whole.ac}
    try:
        opened = solve(base, [Branch("voltmeter", a, b, BETWEEN)], **kinds)
        trouble = ""
    except ValueError as error:
        opened, trouble = None, str(error)
    # Una de corriente sale por su `end`, que es A; una de tensión tiene ahí el +.
    tests = [Branch(f"{source}current source", b, a, BETWEEN, "1 [A]"), Branch(f"{source}voltage source", b, a, BETWEEN, "1 [V]")]
    if opened:
        probe = solve(turned_off(base), tests[:1], **kinds)
        voltage, impedance = opened.voltages[-1], probe.voltages[-1]
        current = voltage / impedance if impedance else None
        found = Thevenin(whole, ends, load, opened, probe, voltage, current, impedance)
    else:
        # En vacío no tiene solución: si no pasa nada con 1 V de prueba, Z_th es infinita y queda el Norton.
        try:
            short = solve(base, [Branch("ammeter", a, b, BETWEEN)], **kinds)
            probe = solve(turned_off(base), tests[1:], **kinds)
        except ValueError:
            probe = None
        if probe is None or probe.currents[-1]:
            raise ValueError(tr("Sin la carga no hay ningún equivalente. {}", trouble) if load is not None else trouble)
        found = Thevenin(whole, ends, load, short, probe, None, short.currents[-1], None)
    _check(found)
    return found


def load_state(found: Thevenin) -> tuple[complex, complex, float, float]:
    """La tensión de la carga, de A a B, y su corriente en ese sentido, en el circuito entero; y sus redondeos."""
    whole = found.whole
    k = next(k for k, part in enumerate(whole.parts) if part.owner == found.load)
    way = -1 if whole.parts[k].leaves_plus else 1
    return whole.voltages[k], way * whole.currents[k], whole.voltage_noise[k], whole.current_noise[k]


def _check(found: Thevenin) -> None:
    """La carga tiene que quedar igual con el equivalente que en el circuito entero; sin carga, se mira el corto."""
    z, bad = found.impedance, tr("El equivalente no da lo mismo que el circuito: no se enseña. Es un fallo de Sextant")
    if found.load is not None:
        v, i, dv, di = load_state(found)
        if z is None:
            terms, noise = [i, -found.current], di + found.source.current_noise[-1]
        else:
            terms = [v, -found.voltage, z * i]
            noise = dv + found.source.voltage_noise[-1] + abs(z) * di + abs(i) * found.probe.voltage_noise[-1]
    elif z:
        a, b = found.ends
        short = solve(found.base, [Branch("ammeter", a, b, BETWEEN)], ac=found.whole.ac)
        terms = [found.voltage, -z * short.currents[-1]]
        noise = found.source.voltage_noise[-1] + abs(z) * short.current_noise[-1] \
            + abs(short.currents[-1]) * found.probe.voltage_noise[-1]
    else:
        return
    if abs(sum(terms)) > BALANCE * sum(map(abs, terms)) + noise:
        raise ValueError(bad)


# --- Los dibujos ---

def with_terminals(circuit: Circuit, ends: tuple[Point, Point]) -> Circuit:
    """El circuito, con los terminales A y B dibujados."""
    taken = {e.name for e in circuit.elements}
    marks = [Device("terminal", point, name=name if name not in taken else f"{name}_th")
             for name, point in zip("AB", ends)]
    # Un punto o un terminal que ya estuviera ahí se cambia por el nuestro; en un cable no hay que tocar nada.
    kept = [e for e in circuit.elements if not (isinstance(e, Device) and e.kind in ("node", "terminal")
                                                and any(math.dist(e.at, mark.at) < TOLERANCE for mark in marks))]
    return circuit._replace(elements=[*kept, *marks])


def killed(circuit: Circuit) -> Circuit:
    """Para dibujarlo: las fuentes de tensión, un cable; las de corriente, nada; las alimentaciones, una tierra."""
    elements = []
    for e in circuit.elements:
        kind = KINDS[e.kind]
        if kind.net == "supply":
            e = Device("ground", e.at, e.angle)
        elif kind.source and not kind.control:
            if kind.source == "current":
                continue
            e = Branch("wire", e.start, e.end, current=e.current, current_reversed=e.current_reversed)
        elements.append(e)
    return circuit._replace(elements=elements)


def written(value: complex, unit: str, polar: bool = False) -> str:
    """Un valor como se escribe en el circuito: '6.6667 [V]', '194.04∠32.48° [V]', '7.116+4.5302j [Ω]'"""
    text = polar_text(value, unit) if polar and rounded(value).imag else rect_text(value, unit)
    number, _, unit = text.rpartition(" ")
    return f"{number.replace(' ', '').strip('()')} [{unit}]"


def equivalents(found: Thevenin) -> list[Circuit]:
    """Los dibujos de los dos equivalentes, o del que exista, para la solución entera."""
    ac = "ac " if found.whole.ac else ""
    load, name = ("impedance", "Z_th") if ac else ("resistor", "R_th")
    marks = [Device("terminal", (4, 3), name="A"), Device("terminal", (4, 0), name="B")]
    z = written(found.impedance, "Ω") if found.impedance else ""
    drawn = []
    if found.voltage is not None:
        top = Branch(load, (0, 3), (4, 3), name, z) if z else Branch("wire", (0, 3), (4, 3))
        drawn.append([Branch(f"{ac}voltage source", (0, 0), (0, 3), "V_th", written(found.voltage, "V", True)), top,
                      Branch("wire", (0, 0), (4, 0)), *marks])
    if found.current is not None:
        across = [Branch(load, (2.5, 3), (2.5, 0), name, z)] if z else []
        drawn.append([Branch(f"{ac}current source", (0, 0), (0, 3), "I_N", written(found.current, "A", True)), *across,
                      Branch("wire", (0, 3), (4, 3)), Branch("wire", (0, 0), (4, 0)), *marks])
    return [Circuit(elements, found.whole.circuit.resistors, found.whole.circuit.inductors) for elements in drawn]


# --- Los pasos ---

def thevenin_blocks(found: Thevenin, w: Writer = TEXT) -> list[tuple]:
    """Los trozos de circuit_report.py: el circuito sin la carga, V_th, Z_th y los equivalentes."""
    whole, source, probe = found.whole, found.source, found.probe
    ac, z = whole.ac, w.name("Z_th" if whole.ac else "R_th")
    across, along = w.name("V_th"), w.name("I_N")
    a, b = source.parts[-1].plus, source.parts[-1].minus
    base = with_terminals(found.base, found.ends)

    def amounts(value: complex, unit: str) -> list[str]:
        return list(map(w.amount, both(whole, value, unit)))

    blocks = [("title", tr("Equivalente entre A y B"), 1),
              ("text", tr("La carga es {}, y se quita. A es el terminal del + y B, el del −.",
                          w.inline(w.name(labels(whole.circuit)[found.load]))) if found.load is not None else
               tr("No se quita nada. A es el primer nudo elegido, el +, y B, el segundo.")),
              ("rows", _summary(found, w)),
              ("title", tr("1. Circuito sin la carga") if found.load is not None else tr("1. El circuito, con A y B"), 1),
              ("drawing", [base], ""),
              ("text", tr("A está en el nudo {} y B, en el {}.", a, b))]
    if found.voltage is not None:
        blocks += [("title", tr("2. Tensión en vacío"), 1),
                   ("text", tr("{} es la tensión de A a B sin nada conectado.", w.inline(across))),
                   *step_blocks(source, w, 2),
                   ("rows", [[f"{across} = {difference(a, b, w)} =", *amounts(found.voltage, "V")]])]
    else:
        blocks += [("title", tr("2. Corriente de cortocircuito"), 1),
                   ("text", tr("En vacío, el circuito no tiene solución. {} es la corriente de A a B con los dos unidos por un "
                               "cable, que en las ecuaciones es A–B.", w.inline(along))),
                   *step_blocks(source, w, 2),
                   ("rows", [[f"{along} =", *amounts(found.current, "A")]])]
    gap = difference(probe.parts[-1].plus, probe.parts[-1].minus, w)
    gap = f"({gap})" if w.minus in gap else gap
    blocks += [("title", tr("3. Impedancia equivalente") if ac else tr("3. Resistencia equivalente"), 1),
               ("text", tr("Las fuentes independientes, a 0: las de tensión son un cable y las de corriente, un circuito "
                           "abierto. Las dependientes se quedan.")),
               ("drawing", [with_terminals(killed(found.base), found.ends)], "")]
    if found.impedance is not None:
        blocks += [("text", tr("Una fuente de prueba, que en las ecuaciones es A–B, mete 1 A por A y lo saca por B.")),
                   *step_blocks(probe, w, 2, brief=True),
                   ("rows", [[f"{z} = {gap} / {w.amount('1 A')} =", *amounts(found.impedance, "Ω")]])]
    else:
        blocks += [("text", tr("Una fuente de prueba de 1 V entre A y B, que en las ecuaciones es A–B, no da corriente: la "
                               "impedancia es infinita.")), *step_blocks(probe, w, 2, brief=True)]
    blocks.append(("title", tr("4. Los equivalentes"), 1))
    if found.voltage is None:
        blocks.append(("text", tr("No hay equivalente de Thévenin: la impedancia es infinita. El circuito se comporta como una "
                                  "fuente de corriente ideal.")))
    elif found.current is None:
        blocks.append(("text", tr("No hay equivalente de Norton: la impedancia es 0. El circuito se comporta como una fuente "
                                  "de tensión ideal.")))
    else:
        blocks.append(("rows", [[f"{along} = {across} / {z} =", *amounts(found.current, "A")]]))
    blocks.append(("drawing", equivalents(found), ""))
    if found.load is not None:
        blocks += _load_blocks(found, w, amounts)
    return blocks


def _summary(found: Thevenin, w: Writer) -> list[list[str]]:
    rows = [(w.name("V_th"), found.voltage, "V", tr("no existe")), (w.name("I_N"), found.current, "A", tr("no existe")),
            (w.name("Z_th" if found.whole.ac else "R_th"), found.impedance, "Ω", tr("infinita"))]
    return [[f"{name} =", *(map(w.amount, both(found.whole, value, unit)) if value is not None else
                            [w.words(missing)] + [""] * found.whole.ac)] for name, value, unit, missing in rows]


def _load_blocks(found: Thevenin, w: Writer, amounts) -> list[tuple]:
    """La comprobación: la carga recibe lo mismo del equivalente que del circuito entero."""
    voltage, current, *_ = load_state(found)
    if found.impedance is None:
        name, value, other = "I", found.current, current
    else:
        name, value, other = "V", found.voltage - found.impedance * current, voltage
    how = {"I": w.name("I_N"), "V": f"{w.name('V_th')} {w.minus} {w.name('Z_th' if found.whole.ac else 'R_th')}{w.dot}I"}[name]
    unit = "A" if name == "I" else "V"
    rows = [["I =", *amounts(current, "A"), w.words(tr("en el circuito entero"))]] if name == "V" else []
    return [("title", tr("5. Comprobación con la carga"), 1),
            ("text", tr("La tensión de A a B y la corriente que entra en la carga por A son las mismas:")),
            ("rows", [*rows, [f"{name} =", *amounts(other, unit), w.words(tr("en el circuito entero"))],
                      [f"{name} = {how} =", *amounts(value, unit), w.words(tr("con el equivalente"))]])]
