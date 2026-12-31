"""Cómo se muestra el pandeo de una barra: los dos planos, los valores y los pasos, en la pantalla y en LaTeX."""

import math
from types import SimpleNamespace

from sextant.format import columns, number
from sextant.i18n import tr
from sextant.modules.beams_format import TEXT, Step, Style, _label, _signed, _size, _stress, _tex_steps, _tex_style, _tex_values, _tex_words, _text, _text_steps
from sextant.modules.units import Q_

MIXED = tr("Los ejes principales están girados y los datos cambian de un plano a otro: se ha tomado lo más desfavorable en los dos, del lado de la seguridad")
ONLY = tr("Solo pandeo por flexión: no mira el pandeo por torsión ni la abolladura de las chapas")


def _limit_name(w: Style) -> str:
    return w.name("λ", tr("lím"))


def _plane_name(r: SimpleNamespace, p: SimpleNamespace) -> str:
    return tr("eje principal {}", p.axis) if r.skew else tr("plano {}, alrededor del eje {}", p.name, p.axis)


def _title(r: SimpleNamespace) -> str:
    kind = {"euler": tr("vale Euler"), "between": "Johnson-Ostenfeld", "short": "Johnson-Ostenfeld"}[r.zone]
    return tr("pandeo: P_c = {} · {}", f"{_text(r.Pc.magnitude)} kN", kind)


def _shown_planes(r: SimpleNamespace) -> list:
    """Los dos planos, o uno solo si son iguales, como en un tubo con los mismos apoyos."""
    one, two = r.planes
    alike = math.isclose(one.I.magnitude, two.I.magnitude) and one.Lk == two.Lk and one.beta == two.beta and getattr(one, "curve", "") == getattr(two, "curve", "")
    return [one] if alike else r.planes


def _governs(r: SimpleNamespace) -> str:
    return tr("los dos planos, igual") if r.same else _plane_name(r, r.worst)


# --- Los valores ---

def _planes_table(r: SimpleNamespace) -> list[list[str]]:
    size = _label(str(r.planes[0].Lk.units))
    rows = [[tr("plano"), "β", f"L_k [{size}]", f"i [{_label(r.sec.unit)}]", "λ", "σ_E [MPa]", "P_cr [kN]"]]
    planes = _shown_planes(r)
    for p in planes:
        rows.append([tr("los dos") if len(planes) == 1 else p.name if not r.skew else tr("eje {}", p.axis), *(_text(v) for v in (p.beta, p.Lk.magnitude, p.i.magnitude, p.slenderness,
                                                                                           p.sigma_E.magnitude, p.Pcr.magnitude))])
    return rows


def _values(r: SimpleNamespace) -> list[list[str]]:
    """[(nombre, valor, explicación)]"""
    kN = lambda q: f"{_text(q.magnitude)} kN"
    limit = tr("λ_lím")
    rows = [["λ", _text(r.slenderness), _governs(r)], [limit, _text(r.lambda_lim), tr("donde σ_E = σ_e")],
            [tr("√2·λ_lím"), _text(math.sqrt(2) * r.lambda_lim), tr("donde σ_E = σ_e/2: desde ahí vale Euler")],
            ["P_cr", kN(r.Pcr), tr("carga crítica de Euler")],
            ["σ_c", _stress(r.sigma_c), "Euler" if r.zone == "euler" else "Johnson-Ostenfeld"], ["P_c", kN(r.Pc), tr("la carga con la que pandea")]]
    if r.zone == "between":
        rows.append([tr("P_c con λ_lím"), kN(r.Pcr), tr("con el criterio de los problemas: Euler vale si λ ≥ λ_lím")])
    if hasattr(r, "n"):
        rows.append(["n", _text(r.n), tr("P_c/N, con N = {}", kN(r.N))])
        if r.zone == "between":
            rows.append([tr("n con λ_lím"), _text(float((r.Pcr / r.N).magnitude)), tr("P_cr/N, con el criterio de los problemas")])
    if hasattr(r, "chi"):
        p = r.weakest
        rows += [["χ", _text(p.chi), tr("Eurocódigo 3, curva {}: {}", p.curve, tr("los dos planos") if len(_shown_planes(r)) == 1 else _plane_name(r, p))],
                 ["N_b,Rd", kN(r.Nb), tr("con γ_M1 = {}", number(r.gamma_M1))]]
        if r.N is not None:
            rows.append(["N/N_b,Rd", _text(r.usage), tr("cumple") if r.usage <= 1 else tr("NO cumple")])
    return rows


# --- Los pasos ---

def _steps(r: SimpleNamespace, w: Style) -> list[Step]:
    s, MPa = r.sec, lambda q: w.qty(q.to("MPa").magnitude, "MPa")
    size = lambda q: w.qty(q.magnitude, _label(str(q.units)))
    lam, euler = w.name("λ", ""), w.name("σ", "E")
    pi2, area = w.square(w.pi), w.name("A", "")
    steps = []
    planes = _shown_planes(r)
    for p in planes:
        I, i, Lk = w.name("I", p.axis), w.name("i", p.axis), w.name("L", "k")
        title = tr("Pandeo, igual en los dos planos") if len(planes) == 1 else \
            tr("Pandeo alrededor del {}", _plane_name(r, p)) if r.skew else tr("Pandeo en el {}", _plane_name(r, p))
        steps.append(Step(title, [
            [Lk, f"{w.name('β', '')}{w.times}{w.name('L', '')}", f"{w.num(p.beta)}{w.by}{size(p.L)}", size(p.Lk)],
            [i, w.root(w.over(I, area)), w.root(w.over(size(p.I), size(s.A))), size(p.i)],
            [lam, w.over(Lk, i), w.over(size(p.Lk), size(p.i)), w.num(p.slenderness)],
            [euler, w.over(f"{pi2}{w.times}E", w.square(lam)), w.over(f"{pi2}{w.by}{size(r.E)}", w.square(w.num(p.slenderness))), MPa(p.sigma_E)],
            [w.name("P", "cr"), f"{euler}{w.times}{area}", f"{MPa(p.sigma_E)}{w.by}{size(s.A)}", w.qty(p.Pcr.magnitude, "kN")]]))
    steps.append(_validity_step(r, w))
    if hasattr(r, "n"):
        steps.append(Step(tr("Seguridad a pandeo"), [["n", w.over(w.name("P", "c"), w.name("N", "")),
                                                      w.over(w.qty(r.Pc.magnitude, "kN"), w.qty(r.N.magnitude, "kN")), w.num(r.n)]]))
    if hasattr(r, "chi"):
        steps += _eurocode_steps(r, w)
    return steps


def _validity_step(r: SimpleNamespace, w: Style) -> Step:
    """¿Vale Euler? Si no, Johnson-Ostenfeld. Entre los dos límites se cuentan las dos maneras."""
    MPa = lambda q: w.qty(q.to("MPa").magnitude, "MPa")
    e, euler, c, lim = w.name("σ", "e"), w.name("σ", "E"), w.name("σ", "c"), _limit_name(w)
    half = Q_(r.sigma_e.to("MPa").magnitude / 2, "MPa")
    A = w.qty(r.sec.A.magnitude, _label(str(r.sec.A.units)))
    rows = [[lim, f"{w.pi}{w.times}{w.root(w.over('E', e))}", w.num(r.lambda_lim)], [w.over(e, w.num(2)), MPa(half)]]
    if r.zone == "euler":
        rows.append([c, euler, MPa(r.sigma_c)])
        notes = (tr("σ_E ≤ σ_e/2: vale Euler"),)
    else:
        one = _signed([(1, w.num(1)), (-1, w.over(e, f"{w.num(4)}{w.times}{euler}"))], w)
        two = _signed([(1, w.num(1)), (-1, w.over(MPa(r.sigma_e), f"{w.num(4)}{w.by}{MPa(r.sigma_E)}"))], w)
        rows.append([c, f"{e}{w.times}{w.group(one)}", f"{MPa(r.sigma_e)}{w.by}{w.group(two)}", MPa(r.sigma_c)])
        notes = (tr("σ_E > σ_e/2: Euler no vale y se usa Johnson-Ostenfeld"),)
    rows.append([w.name("P", "c"), f"{c}{w.times}{w.name('A', '')}", f"{MPa(r.sigma_c)}{w.by}{A}", w.qty(r.Pc.magnitude, "kN")])
    if r.zone == "between":
        notes += (tr("λ está entre λ_lím y √2·λ_lím. En clase se ha usado de las dos maneras: con el límite de los problemas, λ ≥ λ_lím, Euler vale y P_c = P_cr = {}",
                     f"{_text(r.Pcr.magnitude)} kN"),)
    return Step(tr("Tensión crítica"), rows, None, notes)


def _eurocode_steps(r: SimpleNamespace, w: Style) -> list[Step]:
    bar, phi, chi = w.name("λ̄", ""), w.name("Φ", ""), w.name("χ", "")
    limit = w.qty(r.sigma_e.magnitude, _label(str(r.sigma_e.units)))
    steps, planes = [], _shown_planes(r)
    for p in planes:
        rows = [[bar, w.over(w.name("λ", ""), _limit_name(w)), w.over(w.num(p.slenderness), w.num(r.lambda_lim)), w.num(p.reduced)]]
        if p.reduced <= 0.2:
            rows.append([chi, w.num(1)])
            notes = (tr("λ̄ ≤ 0.2: no hay reducción"),)
        else:
            alpha = w.name("α", "")
            square = lambda a, x, plus: f"{w.num(0.5)}{w.times}{w.group(f'{w.num(1)} + {a}{w.times}{w.group(_signed([(1, x), (-1, w.num(0.2))], w))} + {plus}', square=True)}"
            rows += [[phi, square(alpha, bar, w.square(bar)), square(w.num(p.alpha), w.num(p.reduced), w.square(w.num(p.reduced))), w.num(p.phi)],
                     [chi, w.over(w.num(1), f"{phi} + {w.root(_signed([(1, w.square(phi)), (-1, w.square(bar))], w))}"), w.num(p.chi)]]
            notes = ()
        rows.append([w.name("N", "b,Rd"), w.over(f"{chi}{w.times}{w.name('A', '')}{w.times}{w.name('f', 'y')}", w.name("γ", "M1")),
                     w.over(f"{w.num(p.chi)}{w.by}{w.qty(r.sec.A.magnitude, _label(str(r.sec.A.units)))}{w.by}{limit}", w.num(r.gamma_M1)),
                     w.qty(p.Nb.magnitude, "kN")])
        where = tr("los dos planos") if len(planes) == 1 else _plane_name(r, p)
        steps.append(Step(tr("Eurocódigo 3 (EN 1993-1-1:2005, 6.3.1), {}: curva {}, α = {}", where, p.curve, number(p.alpha)), rows, None, notes))
    return steps


# --- En la pantalla y en LaTeX ---

def _whole(r: SimpleNamespace) -> str:
    lines = [_title(r), "", columns(_planes_table(r)), "", columns(_values(r)), "", ONLY, "", tr("PASOS"), *_text_steps(_steps(r, TEXT))]
    return "\n".join(lines).rstrip()


def _part(p: SimpleNamespace) -> str:
    text = f"λ = {_text(p.slenderness)} · L_k = {_size(p.Lk)} · i = {_size(p.i)} · P_cr = {_text(p.Pcr.magnitude)} kN"
    return text + (f" · χ = {_text(p.chi)} · N_b,Rd = {_text(p.Nb.magnitude)} kN" if hasattr(p, "chi") else "")


def format_result(value) -> str | None:
    """El pandeo de una barra en texto; None si el valor no es de buckling.py."""
    kind = getattr(value, "buckling", None) if isinstance(value, SimpleNamespace) else None
    return None if kind is None else _whole(value) if kind == "whole" else _part(value)


def _tex_planes(r: SimpleNamespace) -> str:
    from sextant.latex import table_tex, unit_latex

    head, *body = _planes_table(r)
    w, size = _tex_style(), unit_latex(_label(str(r.planes[0].Lk.units)))
    names = [_tex_words(head[0]), "$\\beta$", f"$L_k$ [$\\unit{{{size}}}$]", f"$i$ [$\\unit{{{unit_latex(_label(r.sec.unit))}}}$]", "$\\lambda$",
             "$\\sigma_E$ [$\\unit{MPa}$]", "$P_{\\text{cr}}$ [$\\unit{kN}$]"]
    rows = [[_tex_words(row[0]), *(f"${w.num(v)}$" for v in (p.beta, p.Lk.magnitude, p.i.magnitude, p.slenderness, p.sigma_E.magnitude, p.Pcr.magnitude))]
            for row, p in zip(body, _shown_planes(r))]
    return table_tex(names, rows, "lrrrrrr")


def latex_result(value) -> tuple[str, list[str]] | None:
    """(el título, los dos planos, los valores y los pasos) en LaTeX; None si el valor no es de este módulo."""
    kind = getattr(value, "buckling", None) if isinstance(value, SimpleNamespace) else None
    if kind is None:
        return None
    if kind != "whole":
        return f"\\text{{{_tex_words(_part(value))}}}", []
    return f"\\text{{{_tex_words(_title(value))}}}", [_tex_planes(value), _tex_values(_values(value)), f"\\noindent {_tex_words(ONLY)}.",
                                                      *_tex_steps(_steps(value, _tex_style()))]
