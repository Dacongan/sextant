"""Gas ideal con cp variable: P·v = R·T, y h, u y cp solo dependen de la temperatura.

h, u, s y cp de gas ideal los da CoolProp; aquí solo se usa P·v = R·T y, cuando la
temperatura no es un dato, se busca con SciPy la que cumple lo pedido.
"""

from math import exp, log, sqrt
from types import SimpleNamespace

from sextant.i18n import tr
from sextant.modules import thermo
from sextant.modules.units import Q_

CATEGORY = tr("Gas ideal")
CATEGORY_ORDER = 15

# La entropía se pide a CoolProp con esta densidad (kg/m³) y se pasa a la del estado con
# -R·ln(ρ/ρ0). Con una densidad tan baja, CoolProp nunca se encuentra con el líquido.
RHO_0 = 1e-3

LIQUID = tr("el fluido real es líquido en estas condiciones: el modelo de gas ideal no vale")


def _temperature(function, target: float, name: str) -> float:
    """La temperatura (K) en la que function(T) vale target. La función crece siempre con T."""
    from scipy.optimize import brentq

    low, high = _limits(name)
    if not function(low) <= target <= function(high):
        raise ValueError(_out_of_range(name))
    return brentq(lambda T: function(T) - target, low, high)


def _limits(name: str) -> tuple[float, float]:
    """Temperaturas mínima y máxima (K) en las que CoolProp tiene datos del fluido."""
    CP = thermo._cp()
    return CP.PropsSI("Tmin", name), CP.PropsSI("Tmax", name)


def _out_of_range(name: str) -> str:
    low, high = _limits(name)
    return tr("La temperatura se sale del rango de {}: de {} a {} °C",
              name, f"{low - 273.15:.0f}", f"{high - 273.15:.0f}")


def _is_liquid(name: str, T: float, P: float) -> bool:
    """True si el fluido real es líquido a T (K) y P (Pa): T < T crítica y P > P de saturación."""
    CP = thermo._cp()
    return T < CP.PropsSI("Tcrit", name) and P > CP.PropsSI("P", "T", T, "Q", 0, name)


def ideal_gas(fluid: str, ref: str = "ASHRAE", **props) -> SimpleNamespace:
    """Estado de un gas ideal (cp variable) a partir de dos propiedades: T, P, h, s, u, v o rho"""
    if len(props) != 2:
        raise ValueError(tr("Da exactamente dos propiedades, por ejemplo P=10 y T=300"))
    if "x" in props:
        raise ValueError(tr("Un gas ideal no tiene título x: usa estado(...)"))
    name = thermo.resolve(fluid)
    if name.endswith(".mix"):
        raise ValueError(tr("El gas ideal no admite mezclas aproximadas como {}", fluid))
    # En SI y con las claves de CoolProp: T, P, H, S, U y D (la densidad; v se da como 1/v).
    given = dict(thermo._to_coolprop(n, value) for n, value in props.items())
    if len(given) == 1:
        raise ValueError(tr("Las dos propiedades deben ser distintas (v y rho son la misma)"))
    if len(given.keys() & {"T", "H", "U"}) == 2:
        raise ValueError(tr("En un gas ideal, T, h y u dependen unas de otras: "
                            "da solo una de las tres, y además P, v, rho o s"))

    CP = thermo._cp()
    reference = thermo._apply_reference(name, ref)
    R = CP.PropsSI("GAS_CONSTANT", name) / CP.PropsSI("M", name)

    def get(output, T):
        return CP.PropsSI(output, "T", T, "D", RHO_0, name)

    def enthalpy(T):
        return get("HMASS_IDEALGAS", T)

    def energy(T):
        return get("UMASS_IDEALGAS", T)

    def entropy(T, rho):
        return get("SMASS_IDEALGAS", T) - R * log(rho / RHO_0)

    # 1. La temperatura.
    if "T" in given:
        T = given["T"]
    elif "H" in given:
        T = _temperature(enthalpy, given["H"], name)
    elif "U" in given:
        T = _temperature(energy, given["U"], name)
    elif "S" not in given:   # P y v
        T = given["P"] / (given["D"] * R)
    elif "P" in given:       # P y s
        T = _temperature(lambda T: entropy(T, given["P"] / (R * T)), given["S"], name)
    else:                    # v y s
        T = _temperature(lambda T: entropy(T, given["D"]), given["S"], name)
    low, high = _limits(name)
    if not low <= T <= high:
        raise ValueError(_out_of_range(name))

    # 2. La densidad, y con ella la presión.
    if "D" in given:
        rho = given["D"]
    elif "P" in given:
        rho = given["P"] / (R * T)
    else:                    # s y una de T, h o u
        rho = RHO_0 * exp((entropy(T, RHO_0) - given["S"]) / R)

    P = rho * R * T
    cp = get("CP0MASS", T)
    cv = cp - R
    return SimpleNamespace(
        fluid=name,
        ideal=True,
        reference=reference,
        ideal_warning=LIQUID if _is_liquid(name, T, P) else None,
        T=Q_(T, "K").to("degC"),
        P=Q_(P, "Pa").to("bar"),
        h=Q_(enthalpy(T), "J/kg").to("kJ/kg"),
        s=Q_(entropy(T, rho), "J/(kg*K)").to("kJ/(kg*K)"),
        u=Q_(energy(T), "J/kg").to("kJ/kg"),
        v=Q_(1 / rho, "m^3/kg"),
        rho=Q_(rho, "kg/m^3"),
        cp=Q_(cp, "J/(kg*K)").to("kJ/(kg*K)"),
        cv=Q_(cv, "J/(kg*K)").to("kJ/(kg*K)"),
        gamma=cp / cv,
        R=Q_(R, "J/(kg*K)").to("kJ/(kg*K)"),
        c=Q_(sqrt(cp / cv * R * T), "m/s"),
    )
