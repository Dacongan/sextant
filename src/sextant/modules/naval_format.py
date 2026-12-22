"""Cómo se muestran los resultados de naval.py: la tabla de multiplicadores, productos
y sumas de cada integral, y los resultados. La primera línea es el resumen que sale
en la columna de la Hoja.
"""

from types import SimpleNamespace

from sextant.format import cell, columns, quantity_text
from sextant.modules.naval import SMALL_HEEL


def _signed(q) -> str:
    """Distancia a la maestra con signo: «+2.5 m» (proa), «−2.5 m» (popa) o «0 m»."""
    text = quantity_text(abs(q))
    if q.magnitude == 0:
        return text
    return f"+{text}" if q.magnitude > 0 else f"−{text}"


def _heading(r: SimpleNamespace, title: str) -> str:
    return f"{title} · {r.rule_name} · n = {r.n} · h = {quantity_text(r.h)}"


def _waterplane_table(r: SimpleNamespace) -> list[str]:
    head = ["i", "x", "y", "mult.", "f(A)", "f(M)", "f(I)", "y³", "f(Iₜ)"]
    rows = [head] + [[str(i), cell(x), cell(y), str(m), cell(fa), cell(fm), cell(fi),
                      cell(y3), cell(fc)] for i, x, y, m, fa, fm, fi, y3, fc in r.rows]
    s1, s2, s3, s4 = r.sums
    rows.append(["Σ", "", "", "", cell(s1), cell(s2), cell(s3), "", cell(s4)])
    return [_heading(r, "Flotación"), columns(rows, right=True),
            "f(A) = mult.·y   f(M) = x·f(A)   f(I) = x²·f(A)   f(Iₜ) = mult.·y³"]


def _waterplane_results(r: SimpleNamespace) -> list[str]:
    k = r.factor
    return [
        f"A_F = 2 · {k} · Σf(A) = {quantity_text(r.area)}",
        f"XF = Σf(M) / Σf(A) = {quantity_text(r.xf)} desde popa "
        f"({_signed(r.xf_mid)} desde la maestra, + hacia proa)",
        f"I_T = 2/3 · {k} · Σf(Iₜ) = {quantity_text(r.it)}",
        f"I_L popa = 2 · {k} · Σf(I) = {quantity_text(r.il_ap)}",
        f"I_L maestra = {quantity_text(r.il_mid)}",
        f"I_L F = I_L popa − A_F · XF² = {quantity_text(r.il)}",
    ]


def _waterplane(r: SimpleNamespace) -> str:
    summary = (f"A_F = {quantity_text(r.area)}, XF = {quantity_text(r.xf)}, "
               f"I_T = {quantity_text(r.it)}, I_L = {quantity_text(r.il)}  ({r.rule_name})")
    return "\n".join([summary, *_waterplane_table(r), *_waterplane_results(r)])


def _volume_table(r: SimpleNamespace, title: str, s: str, a: str) -> list[str]:
    head = ["i", s, a, "mult.", "f(V)", f"{s}·f(V)"]
    rows = [head] + [[str(i), cell(p), cell(v), str(m), cell(fv), cell(fm)]
                     for i, p, v, m, fv, fm in r.rows]
    rows.append(["Σ", "", "", "", cell(r.sums[0]), cell(r.sums[1])])
    return [_heading(r, title), columns(rows, right=True), f"f(V) = mult.·{a}"]


def _sections(r: SimpleNamespace) -> str:
    lines = [f"∇ = {quantity_text(r.volume)}, LCB = {quantity_text(r.lcb)}  ({r.rule_name})"]
    lines += _volume_table(r, "Áreas de las cuadernas", "x", "A")
    lines += [f"∇ = {r.factor} · Σf(V) = {quantity_text(r.volume)}",
              f"LCB = Σx·f(V) / Σf(V) = {quantity_text(r.lcb)} desde popa "
              f"({_signed(r.lcb_mid)} desde la maestra, + hacia proa)"]
    return "\n".join(lines)


def _waterlines(r: SimpleNamespace) -> str:
    lines = [f"∇ = {quantity_text(r.volume)}, KB = {quantity_text(r.kb)}  ({r.rule_name})"]
    lines += _volume_table(r, "Áreas de las flotaciones", "z", "A_w")
    lines += [f"∇ = {r.factor} · Σf(V) = {quantity_text(r.volume)}",
              f"KB = Σz·f(V) / Σf(V) = {quantity_text(r.kb)}"]
    return "\n".join(lines)


def _hydrostatics(r: SimpleNamespace) -> str:
    summary = (f"∇ = {quantity_text(r.volume)}, Δ = {quantity_text(r.displacement)}, "
               f"KB = {quantity_text(r.kb)}, KM_T = {quantity_text(r.kmt)}  ({r.rule_name})")
    results = [
        ["Calado T", quantity_text(r.draft)],
        ["Volumen de carena ∇", quantity_text(r.volume)],
        [f"Desplazamiento Δ = ρ·∇ (ρ = {quantity_text(r.rho)})", quantity_text(r.displacement)],
        ["KB", quantity_text(r.kb)],
        ["LCB desde popa", f"{quantity_text(r.lcb)}  ({_signed(r.lcb_mid)} maestra)"],
        ["Área de flotación A_F", quantity_text(r.area)],
        ["XF desde popa", f"{quantity_text(r.xf)}  ({_signed(r.xf_mid)} maestra)"],
        ["I_T", quantity_text(r.it)],
        ["I_L respecto a F", quantity_text(r.il)],
        ["BM_T = I_T / ∇", quantity_text(r.bmt)],
        ["BM_L = I_L / ∇", quantity_text(r.bml)],
        ["KM_T = KB + BM_T", quantity_text(r.kmt)],
        ["KM_L = KB + BM_L", quantity_text(r.kml)],
        ["TPC = ρ·A_F / 100", quantity_text(r.tpc)],
    ]
    return "\n".join([
        summary, columns(results), "",
        *_volume_table(r.sections, "Áreas de las cuadernas (2·∫y dz)", "x", "A"),
        "", *_volume_table(r.waterlines, "Áreas de las flotaciones (2·∫y dx)", "z", "A_w"),
        "", *_waterplane_table(r.waterplane),
        *_waterplane_results(r.waterplane),
    ])


SMALL_HEEL_WARNING = "Aviso: GZ = GM·sen φ solo vale para escoras pequeñas (hasta {}°)"


def _stability(r: SimpleNamespace) -> str:
    summary = f"GM = {quantity_text(r.gm)}, {r.state}"
    if r.heel.magnitude:
        summary += f", GZ = {quantity_text(r.gz)}"
    results = [
        ["KB", quantity_text(r.kb)],
        ["BM_T", quantity_text(r.bmt)],
        ["KM_T = KB + BM_T", quantity_text(r.kmt)],
        ["KG", quantity_text(r.kg)],
        ["GM_T = KM_T − KG", quantity_text(r.gm)],
        ["GM_L = KM_L − KG", quantity_text(r.gml)],
        ["Escora φ (+ a estribor)", quantity_text(r.heel)],
        ["GZ = GM_T·sen φ", quantity_text(r.gz)],
        ["Momento adrizante = Δ·GZ", quantity_text(r.moment)],
    ]
    lines = [summary, columns(results)]
    if not r.small:
        lines.append(SMALL_HEEL_WARNING.format(SMALL_HEEL))
    return "\n".join(lines)


FORMATS = {"flotacion": _waterplane, "cuadernas": _sections, "flotaciones": _waterlines,
           "hidrostaticas": _hydrostatics, "estabilidad": _stability}


def format_result(value) -> str | None:
    """Texto de un resultado de naval.py; None si el valor no es suyo."""
    if isinstance(value, SimpleNamespace) and getattr(value, "naval", None) in FORMATS:
        return FORMATS[value.naval](value)
    return None
