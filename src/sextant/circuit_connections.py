"""Comprobar que un cambio en un circuito no suelta ni une nada que no toque.

El editor lo mira después de mover, girar, alargar, duplicar o poner un cable. Compara qué extremos
estaban en el mismo nudo antes y cuáles lo están después. Solo pueden cambiar tres cosas: lo que se deja encima
de algo se conecta ahí, un cable se corta donde le cae un elemento, y el extremo que se alarga
suelta lo que tenía. Un cable nuevo solo une lo que toca en sus dos extremos.
"""

import math

from sextant.circuit_edit import _cut, _placed, _touches, ends
from sextant.circuits import TOLERANCE, Branch, Circuit, Device, Point, describe, inside, nets
from sextant.i18n import tr

ASIDE = 1000          # cm a los que se aparta el original de una copia, para que no toque lo demás
Element = Branch | Device


def check_connections(before: Circuit, picked: set[int], after: Circuit, now: set[int],
                      copied: bool = False, freed: tuple[str, Point] | None = None) -> None:
    """Lanza un ValueError si se ha soltado o unido algo que no tocaba.

    `picked` son los elementos cambiados y `now`, sus puestos después. Con `copied`, `now` son las
    copias. Al alargar, `freed` dice qué extremo se mueve y a dónde: ("end", (3, 0)).
    """
    old, moved = list(before.elements), [after.elements[k] for k in sorted(now)]
    if copied:
        old += [_placed(old[k], lambda point: (point[0] + ASIDE, point[1])) for k in sorted(picked)]
        picked = set(range(len(before.elements), len(old)))
    if freed:
        moved = [old[k]._replace(**{freed[0]: freed[1]}) for k in picked]

    # Lo que tiene que seguir unido: lo de antes, con los cables ya cortados y el extremo ya suelto.
    kept = [None if k in picked else e for k, e in enumerate(old)]
    for element in moved:
        if element.kind != "wire":
            kept = _cut(kept, element)
    around, around_kept = [e for k, e in enumerate(old) if k not in picked], [e for e in kept if e]
    for k in picked:
        kept[k] = _let_go(old[k], freed[0]) if freed else old[k]

    # Cada extremo: de quién es, dónde estaba, dónde está en `kept` y dónde está ahora.
    spots = [(e, *points) for e, *same in zip(_symbols(old), _symbols(kept), _symbols(after.elements))
             for points in zip(ends(e), *map(ends, same))]
    spots += [(e, p, p, p) for e in around if e.kind == "wire" for p in ends(e)      # un cable a medio poner
              if sum(_touches(p, other) for other in old) == 1]
    landed = []                           # lo mismo, de los elementos cambiados, con el elemento de ahora
    if len(moved) == len(picked):         # si no, se han juntado dos cables del grupo
        for k, new in zip(sorted(picked), moved):
            landed += [(new, *points) for points in zip(ends(old[k]), ends(kept[k]), ends(new))]
    spots += [(old_wire, *points) for old_wire, *points in landed if old_wire.kind == "wire"]

    may, must, have = Nets(old), Nets(kept), Nets(after.elements)
    for _, at, at_kept, to in landed:     # lo que ya estaba unido y vuelve a tocarse sigue unido
        for point in _touching(to, around_kept):
            if may.of(at) == may.of(point):
                must.join(at_kept, point)
    for new, at, _, to in landed:
        along = [p for e in around for p in ends(e) if new.kind == "wire" and inside(p, new.start, new.end)]
        for point in _touching(to, around) + along:
            may.join(at, point)

    _compare([(e, may.of(at), must.of(at_kept), have.of(to)) for e, at, at_kept, to in spots])


def check_wire(before: Circuit, after: Circuit, start: Point, end: Point) -> None:
    """Lanza un ValueError si un cable nuevo une algo más que lo que toca en sus dos extremos."""
    old = list(before.elements)
    was, may, have = Nets(old), Nets(old), Nets(after.elements)
    met = _touching(start, old) + _touching(end, old)
    for point in met[1:]:
        may.join(met[0], point)
    _compare([(e, may.of(p), was.of(p), have.of(p)) for e in old for p in ends(e)])


def _compare(rows: list[tuple[Element, int | None, int | None, int | None]]) -> None:
    """Compara, de cada extremo, el nudo en el que puede estar, en el que tiene que seguir y en el que está."""
    wrong = []                            # antes, lo que pasa entre dos elementos distintos
    for n, (a, may_a, must_a, have_a) in enumerate(rows):
        for b, may_b, must_b, have_b in rows[:n]:
            if have_a != have_b and must_a == must_b:
                wrong.append((a is b, tr("Así se soltaría {}", describe(a)) if a is b else
                              tr("Así, {} se soltaría de {}", describe(b), describe(a))))
            elif have_a == have_b and may_a != may_b:
                wrong.append((a is b, tr("Así, {} quedaría en corto", describe(a)) if a is b else
                              tr("Así, {} se uniría con {}", describe(b), describe(a))))
    if wrong:
        raise ValueError(min(wrong)[1])


class Nets:
    """En qué nudo está cada punto de un circuito."""

    def __init__(self, elements: list[Element | None]) -> None:
        self.elements = [e for e in elements if e]
        self.known = {point: n for n, group in enumerate(nets(Circuit(self.elements))) for point in group}

    def of(self, point: Point) -> int | None:
        if point not in self.known:           # a mitad de un cable, o con los restos de un redondeo
            near = [n for p, n in self.known.items() if n is not None and math.dist(p, point) < TOLERANCE]
            near += [self.of(e.start) for e in self.elements if e.kind == "wire" and inside(point, e.start, e.end)]
            self.known[point] = near[0] if near else None
        return self.known[point]

    def join(self, a: Point, b: Point) -> None:
        a, b = self.of(a), self.of(b)
        self.known = {point: a if n == b else n for point, n in self.known.items()}


def _symbols(elements: list[Element | None]) -> list[Element]:
    """Los elementos que no son cables: ningún cambio los quita ni los cambia de orden."""
    return [e for e in elements if e and e.kind != "wire"]


def _let_go(element: Branch, which: str) -> Branch:
    """El elemento, con un extremo apartado un poco: lo justo para que no toque nada."""
    end, far = getattr(element, which), element.end if which == "start" else element.start
    part = 0.001 / math.dist(end, far)
    return element._replace(**{which: (end[0] + (far[0] - end[0]) * part, end[1] + (far[1] - end[1]) * part)})


def _touching(point: Point, others: list[Element]) -> list[Point]:
    """Un extremo de cada elemento con el que conecta un punto: el que está ahí o, a mitad de un cable, el primero."""
    return [point if point in ends(e) else ends(e)[0] for e in others
            if point in ends(e) or e.kind == "wire" and inside(point, *ends(e))]
