"""Psicrometría: aire húmedo con HAPropsSI de CoolProp, procesos y diagrama.

Funciones puras: la pestaña Psicro solo dibuja lo que devuelven.

Unidades sin indicar: T en °C, HR en %, W en kg de agua por kg de aire seco,
h en kJ/kg de aire seco, v en m³/kg de aire seco y P en kPa (1 atm si no se da).
Los caudales sin unidad son kg/s de aire seco; con unidad pueden ser
volumétricos ("3000 m^3/h"), medidos a la entrada.
"""

from types import SimpleNamespace
from typing import TYPE_CHECKING

from sextant.i18n import tr
from sextant.modules.units import Q_, quantity

if TYPE_CHECKING:
    import pint

# Pestaña Psicro: vista propia en tui/psychro_tab.py.
TAB_NAME = tr("Psicro")
TAB_ORDER = 40
CATEGORY = tr("Psicrometría")
CATEGORY_ORDER = 20

# Lo que puede dar el usuario: nombre → (clave de HAPropsSI, unidad SI, unidad por defecto).
INPUTS = {
    "T": ("T", "K", "degC"),
    "Twb": ("Twb", "K", "degC"),
    "Tdp": ("Tdp", "K", "degC"),
    "HR": ("R", None, None),      # en %, a HAPropsSI va de 0 a 1
    "W": ("W", "kg/kg", "kg/kg"),
    "h": ("H", "J/kg", "kJ/kg"),
    "v": ("V", "m^3/kg", "m^3/kg"),
}
# Pares que HAPropsSI no resuelve (Tdp y W son en realidad el mismo dato).
UNSUPPORTED = [{"Twb", "h"}, {"Twb", "v"}, {"h", "v"}, {"Tdp", "W"}]
ATMOSPHERE = "101.325 kPa"


def _ha():
    """HAPropsSI de CoolProp, importado la primera vez que hace falta."""
    import CoolProp  # noqa: F401  (primero el paquete: ver thermo._cp)
    from CoolProp.HumidAirProp import HAPropsSI

    return HAPropsSI


def pressure_at(altitude) -> "pint.Quantity":
    """Presión de la atmósfera estándar a una altitud (m), según ASHRAE Fundamentals"""
    z = quantity(altitude, "m").to("m").magnitude
    if z >= 1 / 2.25577e-5:
        raise ValueError(tr("Esa altitud está fuera de la atmósfera estándar"))
    return Q_(101.325 * (1 - 2.25577e-5 * z) ** 5.2559, "kPa")


def _pressure(P, altitude) -> float:
    """Presión en Pa a partir de P o de la altitud (1 atm si no se da ninguna)."""
    if P is not None and altitude is not None:
        raise ValueError(tr("Da la presión o la altitud, no las dos"))
    if altitude is not None:
        return pressure_at(altitude).to("Pa").magnitude
    return quantity(ATMOSPHERE if P is None else P, "kPa").to("Pa").magnitude


def _percent(HR) -> float:
    """Humedad relativa de 0 a 100: 50, "50%" o 50 [%] (en la Hoja, una magnitud de Pint)."""
    if hasattr(HR, "units"):
        hr = quantity(HR, "percent").to("percent").magnitude
    else:
        try:
            hr = float(str(HR).strip().rstrip("%"))
        except ValueError:
            raise ValueError(tr("No entiendo la humedad relativa «{}»: escribe HR=50 o HR=50 [%]",
                                HR)) from None
    if not 0 <= hr <= 100:
        raise ValueError(tr("La humedad relativa va de 0 a 100 %"))
    return hr


def _fraction(value) -> float:
    """Eficiencia o factor de bypass de 0 a 1: 0.8 o 80 [%]."""
    return quantity(value, "").to("").magnitude if hasattr(value, "units") else value


def _to_coolprop(name: str, value) -> tuple[str, float]:
    """Una propiedad del usuario → (clave de HAPropsSI, valor en SI)."""
    if name not in INPUTS:
        raise ValueError(tr("Propiedad desconocida: {}. Usa T, Twb, Tdp, HR, W, h o v", name))
    key, si_unit, default_unit = INPUTS[name]
    if name == "HR":
        return key, _percent(value) / 100
    return key, quantity(value, default_unit).to(si_unit).magnitude


def air(P=None, altitude=None, **props) -> SimpleNamespace:
    """Estado del aire húmedo con dos datos: T, Twb, Tdp, HR, W, h o v"""
    if len(props) != 2:
        raise ValueError(tr("Da exactamente dos datos, por ejemplo T=25 y HR=50"))
    if set(props) in UNSUPPORTED:
        raise ValueError(tr("CoolProp no admite el par {}: usa otro dato", tr(" y ").join(props)))
    p = _pressure(P, altitude)
    (k1, v1), (k2, v2) = (_to_coolprop(n, v) for n, v in props.items())
    HA = _ha()

    def get(output):
        return HA(output, "P", p, k1, v1, k2, v2)

    try:
        T, Twb, Tdp, R, W, h, v, rho_inv = (
            get(o) for o in ("T", "Twb", "Tdp", "R", "W", "H", "V", "Vha"))
        Ws = HA("W", "P", p, "T", T, "R", 1)
        cp, mu, k, pw = (get(o) for o in ("cp", "mu", "k", "P_w"))
    except ValueError as error:
        raise ValueError(tr("CoolProp no puede calcular ese estado: ¿lleva más agua de la que "
                            "admite el aire (HR > 100 %)? ({})", error)) from None
    if R > 1 + 1e-6:
        raise ValueError(tr("Ese estado tiene HR = {:.1f} %: el aire no admite tanta agua",
                            100 * R))

    return SimpleNamespace(
        P=Q_(p, "Pa").to("kPa"),
        T=Q_(T, "K").to("degC"),
        Twb=Q_(Twb, "K").to("degC"),
        Tdp=Q_(Tdp, "K").to("degC"),
        HR=100 * R,               # %
        W=W,                      # kg de agua / kg de aire seco
        Ws=Ws,                    # W del aire saturado a la misma T
        sat_degree=W / Ws,        # grado de saturación μ
        pv=Q_(pw, "Pa").to("kPa"),
        h=Q_(h, "J/kg").to("kJ/kg"),
        v=Q_(v, "m^3/kg"),
        rho=Q_(1 / rho_inv, "kg/m^3"),   # aire húmedo
        cp=Q_(cp, "J/(kg*K)").to("kJ/(kg*K)"),
        mu=Q_(mu, "Pa*s"),
        k=Q_(k, "W/(m*K)"),
    )


# --- Procesos ---

def _same(state: SimpleNamespace, **props) -> SimpleNamespace:
    """Otro estado a la misma presión que state."""
    return air(P=state.P, **props)


def _dry_air_flow(flow, inlet: SimpleNamespace) -> float:
    """Caudal de aire seco en kg/s: másico (kg/s, kg/h) o volumétrico a la entrada (m³/h)."""
    try:
        return quantity(flow, "kg/s").to("kg/s").magnitude
    except ValueError:
        pass
    try:
        return (quantity(flow, "m^3/s") / inlet.v).to("kg/s").magnitude
    except ValueError:
        raise ValueError(tr("El caudal va en kg/s (aire seco) o en m³/h (a la entrada)")) from None


def _liquid_water_h(T) -> float:
    """Entalpía del agua líquida saturada a T, en J/kg (condensado o agua pulverizada)."""
    from CoolProp.CoolProp import PropsSI

    return PropsSI("H", "T", T.to("K").magnitude, "Q", 0, "Water")


def process(inlet: SimpleNamespace, outlet: SimpleNamespace, flow, water_h=None) -> SimpleNamespace:
    """Balance entre dos estados: Q sensible, latente y total, agua y SHF"""
    m = _dry_air_flow(flow, inlet)
    h1, h2 = inlet.h.to("J/kg").magnitude, outlet.h.to("J/kg").magnitude
    # Sensible: cambio de T con W fija. Latente: cambio de W con T fija. El punto
    # intermedio va a la T más alta con la W del estado más frío, para no pasar del 100 %.
    if outlet.T >= inlet.T:
        h_mid = _same(inlet, T=outlet.T, W=inlet.W).h.to("J/kg").magnitude
        Qs, Ql = m * (h_mid - h1), m * (h2 - h_mid)
    else:
        h_mid = _same(inlet, T=inlet.T, W=outlet.W).h.to("J/kg").magnitude
        Ql, Qs = m * (h_mid - h1), m * (h2 - h_mid)
    water = m * (outlet.W - inlet.W)      # kg/s: + añadida, − condensada
    hw = _liquid_water_h(outlet.T) if water_h is None else water_h
    Q = m * (h2 - h1) - water * hw         # el agua que entra o sale también lleva energía
    return SimpleNamespace(
        inlet=inlet,
        outlet=outlet,
        m_da=Q_(m, "kg/s"),
        V_in=Q_(m * inlet.v.magnitude, "m^3/s").to("m^3/h"),
        Qs=Q_(Qs, "W").to("kW"),
        Ql=Q_(Ql, "W").to("kW"),
        Q=Q_(Q, "W").to("kW"),
        water=Q_(water, "kg/s").to("kg/h"),
        SHF=Qs / (Qs + Ql) if abs(Qs + Ql) > 1e-9 else None,
    )


def sensible(inlet: SimpleNamespace, flow, T) -> SimpleNamespace:
    """Calentamiento o enfriamiento sensible (W constante) hasta la temperatura T"""
    if quantity(T, "degC").to("K") < inlet.Tdp.to("K"):
        raise ValueError(tr("Por debajo del punto de rocío condensa: usa cooling_coil"))
    return process(inlet, _same(inlet, T=T, W=inlet.W), flow)


def cooling_coil(inlet: SimpleNamespace, flow, adp, bypass: float) -> SimpleNamespace:
    """Batería de frío con deshumidificación: punto de rocío del aparato (ADP) y factor de bypass"""
    bypass = _fraction(bypass)
    if not 0 <= bypass < 1:
        raise ValueError(tr("El factor de bypass va de 0 a 1"))
    surface = _same(inlet, T=adp, HR=100)
    # La salida está en la recta entre la superficie (ADP) y la entrada.
    W = surface.W + bypass * (inlet.W - surface.W)
    h = surface.h + bypass * (inlet.h - surface.h)
    try:
        outlet = _same(inlet, W=W, h=h)
    except ValueError:
        # Con aire de entrada muy húmedo, esa recta corta la curva de saturación.
        raise ValueError(tr("Con esa ADP y ese bypass la salida queda sobresaturada (niebla): "
                            "sube la ADP o el factor de bypass")) from None
    result = process(inlet, outlet, flow)
    result.adp = surface
    return result


def steam(inlet: SimpleNamespace, flow, HR=None, W=None, T_steam=100) -> SimpleNamespace:
    """Humidificación con vapor saturado (a T_steam, 100 °C por defecto) hasta HR o W"""
    if HR is not None and W is not None:
        raise ValueError(tr("Da la humedad de salida: HR o W (solo una)"))
    from CoolProp.CoolProp import PropsSI

    hg = PropsSI("H", "T", quantity(T_steam, "degC").to("K").magnitude, "Q", 1, "Water")
    # Balance de energía: h2 = h1 + (W2 − W1)·hg. Se busca la T a la que se cumple con la HR pedida.
    h1 = inlet.h.to("J/kg").magnitude
    if W is not None:
        W2 = quantity(W, "kg/kg").to("kg/kg").magnitude
        outlet = _same(inlet, W=W2, h=Q_(h1 + (W2 - inlet.W) * hg, "J/kg"))
    elif HR is not None:
        outlet = _steam_outlet(inlet, _percent(HR), hg)
    else:
        raise ValueError(tr("Da la humedad de salida: HR o W"))
    return process(inlet, outlet, flow, water_h=hg)


def _steam_outlet(inlet: SimpleNamespace, HR: float, hg: float) -> SimpleNamespace:
    """Estado tras inyectar vapor hasta HR: bisección en W (la T sube muy poco)."""
    h1 = inlet.h.to("J/kg").magnitude

    def after(W2):
        return _same(inlet, W=W2, h=Q_(h1 + (W2 - inlet.W) * hg, "J/kg"))

    low, high = inlet.W, _same(inlet, T=inlet.T.magnitude + 30, HR=100).W
    for _ in range(60):
        W2 = (low + high) / 2
        try:
            too_wet = after(W2).HR > HR
        except ValueError:   # sobresaturado: CoolProp no lo admite
            too_wet = True
        low, high = (low, W2) if too_wet else (W2, high)
    return after(low)


def evaporative(inlet: SimpleNamespace, flow, efficiency=None, HR=None) -> SimpleNamespace:
    """Enfriamiento evaporativo (T húmeda constante) por eficiencia (0-1) o hasta una HR"""
    if efficiency is not None and HR is not None:
        raise ValueError(tr("Da la eficiencia o la HR de salida (solo una)"))
    if HR is not None:
        outlet = _same(inlet, Twb=inlet.Twb, HR=HR)
    elif efficiency is None:
        raise ValueError(tr("Da la eficiencia o la HR de salida"))
    else:
        efficiency = _fraction(efficiency)
        if not 0 <= efficiency <= 1:
            raise ValueError(tr("La eficiencia va de 0 a 1"))
        T1, Twb = inlet.T.to("K").magnitude, inlet.Twb.to("K").magnitude
        outlet = _same(inlet, Twb=inlet.Twb, T=Q_(T1 - efficiency * (T1 - Twb), "K"))
    return process(inlet, outlet, flow)


def mix(a: SimpleNamespace, flow_a, b: SimpleNamespace, flow_b) -> SimpleNamespace:
    """Mezcla adiabática de dos corrientes de aire"""
    if abs((a.P - b.P).to("kPa").magnitude) > 1e-6:
        raise ValueError(tr("Las dos corrientes deben estar a la misma presión"))
    ma, mb = _dry_air_flow(flow_a, a), _dry_air_flow(flow_b, b)
    m = ma + mb
    W = (ma * a.W + mb * b.W) / m
    h = (ma * a.h + mb * b.h) / m
    outlet = _same(a, W=W, h=h)
    return SimpleNamespace(
        outlet=outlet,
        m_da=Q_(m, "kg/s"),
        V_out=Q_(m * outlet.v.magnitude, "m^3/s").to("m^3/h"),
        fraction_a=ma / m,
    )


def shf_line(room: SimpleNamespace, shf: float, T) -> SimpleNamespace:
    """Estado de la recta de factor de calor sensible del local a la temperatura T"""
    if not 0 < shf <= 1:
        raise ValueError(tr("El factor de calor sensible va de 0 a 1"))
    # Desde el local: primero solo sensible hasta T (W fijo) y luego latente a T,
    # de modo que (sensible) / (total) = SHF.
    sensible_only = _same(room, T=T, W=room.W)
    h = room.h - (room.h - sensible_only.h) / shf
    return _same(room, T=T, h=h)


def supply(room: SimpleNamespace, Qs, Ql, T) -> SimpleNamespace:
    """Aire de impulsión a T para vencer las cargas sensible Qs y latente Ql de un local"""
    qs, ql = quantity(Qs, "kW").to("W").magnitude, quantity(Ql, "kW").to("W").magnitude
    if qs <= 0:
        raise ValueError(tr("La carga sensible debe ser positiva (local que hay que enfriar)"))
    shf = qs / (qs + ql)
    state = shf_line(room, shf, T)
    m = (qs + ql) / (room.h - state.h).to("J/kg").magnitude
    return SimpleNamespace(
        supply=state,
        room=room,
        SHF=shf,
        m_da=Q_(m, "kg/s"),
        V_supply=Q_(m * state.v.magnitude, "m^3/s").to("m^3/h"),
    )


# --- Diagrama psicrométrico ---

def chart(P=None, altitude=None, T_min: float = -10, T_max: float = 50,
          W_max: float = 30) -> dict[str, list]:
    """Líneas del diagrama psicrométrico: puntos (T en °C, W en g/kg) de HR, h, Twb y v"""
    p = _pressure(P, altitude)
    HA = _ha()
    temps = [T_min + i for i in range(int(T_max - T_min) + 1)]

    def line(key, value):
        """Puntos de una línea con key=value fija, dentro del diagrama y sin pasar del 100 %."""
        points = []
        for t in temps:
            try:
                T = t + 273.15
                W = HA("W", "P", p, "T", T, key, value)
                if 0 <= W * 1000 <= W_max and HA("R", "P", p, "T", T, "W", W) <= 1 + 1e-9:
                    points.append((t, W * 1000))
            except ValueError:
                continue
        return points

    return {
        "HR": [(f"{hr} %", line("R", hr / 100)) for hr in range(10, 101, 10)],
        "h": [(f"{h} kJ/kg", line("H", h * 1000)) for h in range(0, 121, 10)],
        "Twb": [(f"{t} °C", line("Twb", t + 273.15)) for t in range(-10, 36, 5)],
        "v": [(f"{v:.2f} m³/kg", line("V", v)) for v in (0.76, 0.80, 0.84, 0.88, 0.92, 0.96)],
    }


def chart_point(state: SimpleNamespace) -> tuple[float, float]:
    """Posición de un estado en el diagrama: (T en °C, W en g/kg)"""
    return state.T.to("degC").magnitude, state.W * 1000


def diagram(states=None, join: bool = True, file: str = "", P=None,
            altitude=None) -> SimpleNamespace:
    """Diagrama psicrométrico con los estados numerados (y unidos si join); file="carta.pdf" lo exporta"""
    import math

    if states is None:
        states = []
    points = list(states) if isinstance(states, (list, tuple)) else [states]
    if not points:   # sin estados: el diagrama vacío a la presión o altitud dada (1 atm si no)
        pressure = Q_(_pressure(P, altitude), "Pa").to("kPa")
    elif P is not None or altitude is not None:
        raise ValueError(tr("Con estados, la presión es la suya: no des P ni altitude"))
    pressures = [st.P.to("kPa").magnitude for st in points] or [pressure.magnitude]
    if max(pressures) - min(pressures) > 1e-3:
        raise ValueError(tr("Los estados están a presiones distintas ({}): el diagrama es "
                            "de una sola presión", ", ".join(f"{p:.4g} kPa" for p in pressures)))

    xy = [chart_point(st) for st in points]
    T_min = min([-10] + [math.floor(t) - 5 for t, _ in xy])
    T_max = max([50] + [math.ceil(t) + 5 for t, _ in xy])
    W_max = max([30] + [math.ceil(w) + 5 for _, w in xy])
    lines = chart(P=f"{pressures[0]} kPa", T_min=T_min, T_max=T_max, W_max=W_max)

    def line(xy, style):
        return SimpleNamespace(kind="line", label="", tex="", style=style,
                               xs=[p[0] for p in xy], ys=[p[1] for p in xy])

    series, texts = [], []
    for label, curve in lines["HR"]:
        if curve:
            series.append(line(curve, "guide"))
            # Etiqueta lejos del borde de arriba y del eje W. Las curvas que salen por
            # arriba van muy juntas: ahí solo se etiquetan las de 20 en 20.
            inside = [p for p in curve if p[1] <= 0.8 * W_max and p[0] <= T_max - 6]
            reaches_right = inside and inside[-1][0] >= T_max - 7
            if inside and (reaches_right or int(label.split()[0]) % 20 == 0):
                texts.append((label.replace(" ", ""), *inside[-1]))
    for group in ("h", "Twb", "v"):
        series += [line(curve, "faint") for _, curve in lines[group] if curve]
    if join and len(xy) > 1:
        series.append(line(xy, "main"))
    if xy:
        series.append(SimpleNamespace(kind="points", label="", tex="", style="dots",
                                      xs=[p[0] for p in xy], ys=[p[1] for p in xy]))
    texts += [(str(i), t, w) for i, (t, w) in enumerate(xy, start=1)]

    result = SimpleNamespace(
        dim=2, view=None, file="", series=series, texts=texts,
        labels=(tr("T seca [°C]"), tr("W [g/kg a.s.]")),
        tex_labels=("$T$ [°C]", tr("$W$ [g/kg aire seco]")),
        xlim=(T_min, T_max), ylim=(0, W_max), yaxis="right",
        title=tr("Diagrama psicrométrico · P = {:.4g} kPa", pressures[0]),
    )
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result
