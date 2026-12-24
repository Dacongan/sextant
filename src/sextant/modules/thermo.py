"""Propiedades termodinámicas con CoolProp: estados, saturación y campana.

Funciones puras: no dibujan nada. La pantalla de Termodinámica usa dome(), isoline() y
coords() para pintar los diagramas; diagram() junta todo en una gráfica que
dibuja y exporta plot.py.

CoolProp se importa en diferido (tarda ~1 s): la interfaz importa todos los
módulos al abrirse.
"""

import re
from functools import cache
from types import SimpleNamespace

from sextant.i18n import language, tr
from sextant.modules.units import Q_, quantity, registry

CATEGORY = tr("Termodinámica")
CATEGORY_ORDER = 10

DIAGRAMS = ("T-s", "p-h", "P-v", "h-s")
REFERENCES = ("ASHRAE", "IIR", "NBP")
MIXTURE_WARNING = tr("aproximado (reglas de mezcla)")

# Nombres en español, que se aceptan al escribir y se enseñan en el catálogo.
# Los números R (R717, R744, R290...) ya los conoce CoolProp.
SPANISH_NAMES = {
    "Water": "agua", "HeavyWater": "agua pesada", "Air": "aire",
    "Nitrogen": "nitrógeno", "Oxygen": "oxígeno", "Argon": "argón",
    "Helium": "helio", "Neon": "neón", "Krypton": "kriptón", "Xenon": "xenón",
    "Hydrogen": "hidrógeno", "ParaHydrogen": "parahidrógeno",
    "OrthoHydrogen": "ortohidrógeno", "Deuterium": "deuterio",
    "CarbonMonoxide": "monóxido de carbono", "CarbonDioxide": "dióxido de carbono",
    "NitrousOxide": "óxido nitroso", "SulfurDioxide": "dióxido de azufre",
    "SulfurHexafluoride": "hexafluoruro de azufre",
    "HydrogenSulfide": "sulfuro de hidrógeno", "HydrogenChloride": "cloruro de hidrógeno",
    "Chlorine": "cloro", "Fluorine": "flúor", "Ammonia": "amoníaco",
    "Methane": "metano", "Ethane": "etano", "n-Propane": "propano",
    "n-Butane": "butano", "IsoButane": "isobutano", "n-Pentane": "pentano",
    "Isopentane": "isopentano", "n-Hexane": "hexano", "n-Heptane": "heptano",
    "n-Octane": "octano", "Propylene": "propileno", "Ethylene": "etileno",
    "Benzene": "benceno", "Toluene": "tolueno", "CycloHexane": "ciclohexano",
    "Cyclopentane": "ciclopentano", "Methanol": "metanol", "Ethanol": "etanol",
    "Acetone": "acetona", "CarbonylSulfide": "sulfuro de carbonilo",
    "OrthoDeuterium": "ortodeuterio", "ParaDeuterium": "paradeuterio",
    "1-Butene": "1-buteno", "cis-2-Butene": "cis-2-buteno", "trans-2-Butene": "trans-2-buteno",
    "IsoButene": "isobuteno", "Isohexane": "isohexano", "Neopentane": "neopentano",
    "n-Nonane": "nonano", "n-Decane": "decano", "n-Undecane": "undecano",
    "n-Dodecane": "dodecano", "CycloPropane": "ciclopropano", "EthylBenzene": "etilbenceno",
    "m-Xylene": "m-xileno", "o-Xylene": "o-xileno", "p-Xylene": "p-xileno",
    "Propyne": "propino", "Dichloroethane": "dicloroetano", "DiethylEther": "éter dietílico",
    "DimethylEther": "éter dimetílico", "DimethylCarbonate": "carbonato de dimetilo",
    "EthyleneOxide": "óxido de etileno", "PropyleneGlycol": "propilenglicol",
    "Tetrahydrofuran": "tetrahidrofurano", "VinylChloride": "cloruro de vinilo",
}


def _without_accents(text: str) -> str:
    from unicodedata import combining, normalize

    return "".join(c for c in normalize("NFD", text) if not combining(c))


# Nombre en español (con y sin tildes) → nombre de CoolProp.
ALIASES = {
    **{name: fluid for fluid, name in SPANISH_NAMES.items()},
    **{_without_accents(name): fluid for fluid, name in SPANISH_NAMES.items()},
}

# Gases inorgánicos del grupo «Aire y gases» del catálogo.
GASES = ("Air", "Nitrogen", "Oxygen", "Argon", "Helium", "Neon", "Krypton", "Xenon",
         "Hydrogen", "ParaHydrogen", "OrthoHydrogen", "Deuterium", "ParaDeuterium",
         "OrthoDeuterium", "CarbonMonoxide", "CarbonDioxide", "NitrousOxide",
         "SulfurDioxide", "SulfurHexafluoride", "HydrogenSulfide", "HydrogenChloride",
         "Chlorine", "Fluorine", "CarbonylSulfide")

# Refrigerantes naturales. Junto con los que empiezan por R, usan la referencia elegida.
NATURAL_REFRIGERANTS = ("Ammonia", "CarbonDioxide", "n-Propane", "IsoButane",
                        "n-Butane", "Propylene")

# Mezclas predefinidas que CoolProp 8 no consigue inicializar (comprobado; lo vigila un test).
BROKEN_MIXTURES = {
    "R401A", "R401B", "R401C", "R402A", "R402B", "R403A", "R403B", "R405A",
    "R406A", "R408A", "R409A", "R409B", "R412A", "R413A", "R414A", "R414B",
    "R416A", "R424A", "R426A", "R429A", "R435A", "R437A", "R438A", "R446A",
    "R453A", "R458A", "R461A", "R468A", "R468B", "R468C", "R473A",
}

# Lo que puede dar el usuario: nombre → (clave de CoolProp, unidad SI, unidad por defecto).
INPUTS = {
    "T": ("T", "K", "degC"),
    "P": ("P", "Pa", "bar"),
    "h": ("H", "J/kg", "kJ/kg"),
    "s": ("S", "J/(kg*K)", "kJ/(kg*K)"),
    "u": ("U", "J/kg", "kJ/kg"),
    "rho": ("D", "kg/m^3", "kg/m^3"),
    "v": ("D", "m^3/kg", "m^3/kg"),  # se pasa a densidad: D = 1/v
    "x": ("Q", None, None),
}

PHASES = {
    "liquid": tr("líquido comprimido"),
    "gas": tr("vapor sobrecalentado"),
    "twophase": tr("mezcla saturada"),
    "supercritical": tr("fluido supercrítico"),
    # Como en Çengel: T > Tc con P < Pc es vapor sobrecalentado, y P > Pc con
    # T < Tc es líquido comprimido. Solo es supercrítico si T y P superan las críticas.
    "supercritical_gas": tr("vapor sobrecalentado"),
    "supercritical_liquid": tr("líquido comprimido"),
    "critical_point": tr("punto crítico"),
}


def _cp():
    """Módulo de CoolProp, importado la primera vez que hace falta."""
    # Primero el paquete: si dos hilos importan a la vez dos submódulos suyos, se bloquean.
    import CoolProp  # noqa: F401
    import CoolProp.CoolProp as CP

    return CP


def _key(name: str) -> str:
    """Clave para comparar nombres: sin mayúsculas, espacios ni guiones."""
    return name.upper().replace(" ", "").replace("-", "")


@cache
def _pure_fluids() -> list[str]:
    return sorted(_cp().get_global_param_string("FluidsList").split(","), key=str.upper)


@cache
def _mixtures() -> list[str]:
    """Mezclas de refrigerantes que funcionan y no tienen modelo propio."""
    names = _cp().get_global_param_string("predefined_mixtures").split(",")
    pure = {_key(f) for f in _pure_fluids()}
    found = {n.rsplit(".", 1)[0].upper() for n in names if n.upper().startswith("R")}
    return sorted(m for m in found if m not in BROKEN_MIXTURES and _key(m) not in pure)


@cache
def _lookup() -> dict[str, str]:
    """Clave normalizada → nombre de CoolProp ("R454B.mix" en las mezclas)."""
    CP = _cp()
    table = {_key(m): m + ".mix" for m in _mixtures()}
    for fluid in _pure_fluids():
        for alias in CP.get_fluid_param_string(fluid, "aliases").split(","):
            if alias:
                table[_key(alias)] = fluid
        table[_key(fluid)] = fluid
    for alias, fluid in ALIASES.items():
        table[_key(alias)] = fluid
    return table


def resolve(fluid: str) -> str:
    """Nombre del usuario ("r134a", "amoniaco", "R454B") → nombre de CoolProp"""
    key = _key(fluid)
    if key in _lookup():
        return _lookup()[key]
    if key in BROKEN_MIXTURES:
        raise ValueError(tr("CoolProp no puede calcular la mezcla {}", fluid))
    raise ValueError(tr("Fluido desconocido: {}", fluid))


def _elements(fluid: str) -> set[str]:
    """Elementos de la fórmula de CoolProp ("C_{1}Cl_{1}F_{2}H_{1}", "CF3CH=CHCl"...).

    Vacío si CoolProp no da fórmula ("N/A"): mezclas como R404A o el aire.
    """
    formula = _cp().get_fluid_param_string(fluid, "formula")
    return set() if formula == "N/A" else set(re.findall(r"[A-Z][a-z]?", formula))


def fluids() -> dict[str, list[str]]:
    """Fluidos disponibles, por grupos"""
    pure = _pure_fluids()
    refrigerants = [f for f in pure if f.startswith("R")]
    pseudo = [f for f in refrigerants if not _elements(f)]  # mezclas sin fórmula
    synthetic = [f for f in refrigerants if f not in pseudo]
    olefins = [f for f in synthetic if re.match(r"R1\d{3}(?!\d)", f)]  # R1234yf, R1233zd(E)...
    chlorine = [f for f in synthetic if f not in olefins and "Cl" in _elements(f)]
    groups = {
        tr("Agua"): [f for f in pure if f in ("Water", "HeavyWater")],
        tr("Aire y gases"): [f for f in pure if f in GASES],
        tr("Refrigerantes naturales"): [f for f in pure if f in NATURAL_REFRIGERANTS],
        tr("Refrigerantes HFO y HCFO (R1xxx)"): olefins,
        tr("Refrigerantes sin cloro (HFC y PFC)"):
            [f for f in synthetic if f not in olefins and f not in chlorine],
        tr("Refrigerantes con cloro (CFC y HCFC)"): chlorine,
        tr("Mezclas (modelo propio)"): pseudo,
        tr("Mezclas aproximadas (reglas de mezcla)"): _mixtures(),
    }
    rest = [f for f in pure if f not in refrigerants
            and f not in groups[tr("Agua")] and f not in groups[tr("Aire y gases")]]
    groups[tr("Hidrocarburos")] = [f for f in rest if _elements(f) == {"C", "H"}]
    groups[tr("Siloxanos")] = [f for f in rest if "Si" in _elements(f)]
    groups[tr("Otros fluidos")] = [f for f in rest if f not in groups[tr("Hidrocarburos")]
                               and f not in groups[tr("Siloxanos")]
                               and f not in NATURAL_REFRIGERANTS]
    return groups


def fluid_label(fluid: str) -> str:
    """Nombre para el catálogo: "agua · Water", o el de CoolProp si no hay traducción"""
    if language() == "en":
        return fluid   # los nombres de CoolProp ya están en inglés
    spanish = SPANISH_NAMES.get(fluid)
    return f"{spanish} · {fluid}" if spanish else fluid


def _apply_reference(name: str, ref: str) -> str:
    """Fija en CoolProp el estado de referencia y devuelve cuál se usa."""
    if ref not in REFERENCES:
        raise ValueError(tr("Referencia desconocida: {}. Usa ASHRAE, IIR o NBP", ref))
    if name.endswith(".mix"):
        return tr("CoolProp por defecto")
    CP = _cp()
    if name == "Water":
        CP.set_reference_state(name, "DEF")
        return "IAPWS"
    if not (name.startswith("R") or name in NATURAL_REFRIGERANTS):
        CP.set_reference_state(name, "DEF")
        return tr("CoolProp por defecto")
    try:
        CP.set_reference_state(name, ref)
        return ref
    except ValueError:
        CP.set_reference_state(name, "DEF")
        return tr("CoolProp por defecto ({} no aplicable)", ref)


FROZEN = tr("Ahí el fluido está congelado: CoolProp solo calcula líquido y gas")
POSITIVE = {"P": tr("La presión debe ser mayor que cero (es la absoluta)"),
            "T": tr("La temperatura está por debajo del cero absoluto"),
            "v": tr("El volumen específico debe ser mayor que cero"),
            "rho": tr("La densidad debe ser mayor que cero")}


def _to_coolprop(name: str, value) -> tuple[str, float]:
    """Una propiedad del usuario → (clave de CoolProp, valor en SI)."""
    if name not in INPUTS:
        raise ValueError(tr("Propiedad desconocida: {}. Usa T, P, h, s, u, v, rho o x", name))
    key, si_unit, default_unit = INPUTS[name]
    if name == "x":
        x = float(value)
        if not 0 <= x <= 1:
            raise ValueError(tr("El título x va de 0 a 1"))
        return key, x
    si = quantity(value, default_unit).to(si_unit).magnitude
    if name in POSITIVE and si <= 0:
        raise ValueError(POSITIVE[name])
    return key, (1 / si if name == "v" else si)


def _optional(CP, output: str, key1: str, value1: float, key2: str, value2: float, name: str):
    """Propiedad que CoolProp puede no tener (transporte, mezclas): None si falla."""
    try:
        return CP.PropsSI(output, key1, value1, key2, value2, name)
    except ValueError:
        return None


def state(fluid: str, ref: str = "ASHRAE", **props) -> SimpleNamespace:
    """Estado de un fluido a partir de dos propiedades: T, P, h, s, u, v, rho o x"""
    if len(props) != 2:
        raise ValueError(tr("Da exactamente dos propiedades, por ejemplo P=10 y T=300"))
    name = resolve(fluid)
    (k1, v1), (k2, v2) = (_to_coolprop(n, v) for n, v in props.items())
    if k1 == k2:
        raise ValueError(tr("Las dos propiedades deben ser distintas (v y rho son la misma)"))
    CP = _cp()
    reference = _apply_reference(name, ref)

    def get(output):
        return CP.PropsSI(output, k1, v1, k2, v2, name)

    try:
        T, P, h, s, u, rho, x = (get(o) for o in ("T", "P", "H", "S", "U", "D", "Q"))
    except ValueError as error:
        if "below Tmelt" in str(error):
            raise ValueError(FROZEN) from None
        raise ValueError(tr("CoolProp no puede calcular ese estado ({})", error)) from None

    two_phase = 0 <= x <= 1
    if x == 0:
        phase = tr("líquido saturado")
    elif x == 1:
        phase = tr("vapor saturado")
    elif two_phase:
        phase = PHASES["twophase"]
    else:
        try:
            phase = PHASES.get(CP.PhaseSI(k1, v1, k2, v2, name), "desconocida")
        except ValueError:
            phase = tr("desconocida")

    def extra(output):
        """cp, cv, c y las de transporte no están definidas dentro de la campana."""
        if 0 < x < 1:
            return None
        return _optional(CP, output, k1, v1, k2, v2, name)

    cp, cv, c, mu, k, pr = (extra(o) for o in ("CPMASS", "CVMASS", "A", "V", "L", "Prandtl"))

    def q(value, si_unit, unit):
        return None if value is None else Q_(value, si_unit).to(unit)

    return SimpleNamespace(
        fluid=name.removesuffix(".mix"),
        reference=reference,
        warning=MIXTURE_WARNING if name.endswith(".mix") else None,
        phase=phase,
        T=Q_(T, "K").to("degC"),
        P=Q_(P, "Pa").to("bar"),
        h=Q_(h, "J/kg").to("kJ/kg"),
        s=Q_(s, "J/(kg*K)").to("kJ/(kg*K)"),
        u=Q_(u, "J/kg").to("kJ/kg"),
        v=Q_(1 / rho, "m^3/kg"),
        rho=Q_(rho, "kg/m^3"),
        x=x if two_phase else None,
        cp=q(cp, "J/(kg*K)", "kJ/(kg*K)"),
        cv=q(cv, "J/(kg*K)", "kJ/(kg*K)"),
        gamma=cp / cv if cp and cv else None,
        c=q(c, "m/s", "m/s"),
        mu=q(mu, "Pa*s", "Pa*s"),
        k=q(k, "W/(m*K)", "W/(m*K)"),
        Pr=pr,
    )


def saturation(fluid: str, ref: str = "ASHRAE", **prop) -> SimpleNamespace:
    """Saturación a una T o una P: líquido (f), vapor (g), diferencias fg y σ"""
    if len(prop) != 1 or next(iter(prop)) not in ("T", "P"):
        raise ValueError(tr("Da solo la temperatura o la presión, por ejemplo P=10"))
    (key, value), = prop.items()
    try:
        liquid = state(fluid, ref, x=0, **{key: value})
        vapor = state(fluid, ref, x=1, **{key: value})
    except ValueError as error:
        raise ValueError(tr("Sin saturación ahí: ¿por encima del punto crítico? ({})", error)) from None

    name = resolve(fluid)
    glide = vapor.T.to("K") - liquid.T.to("K")
    sigma = _optional(_cp(), "I", "T", liquid.T.to("K").magnitude, "Q", 0, name)
    return SimpleNamespace(
        fluid=liquid.fluid,
        reference=liquid.reference,
        warning=liquid.warning,
        liquid=liquid,
        vapor=vapor,
        hfg=vapor.h - liquid.h,
        sfg=vapor.s - liquid.s,
        ufg=vapor.u - liquid.u,
        vfg=vapor.v - liquid.v,
        # Deslizamiento de las mezclas: T de rocío − T de burbuja a la misma P (None si es puro).
        glide=glide if key == "P" and abs(glide.magnitude) > 1e-6 else None,
        sigma=None if sigma is None else Q_(sigma, "N/m"),
    )


# Diagramas: qué se pinta en cada eje (salidas de CoolProp) y su paso a unidades de usuario.
AXES = {"T-s": ("S", "T"), "p-h": ("H", "P"), "P-v": ("D", "P"), "h-s": ("S", "H")}
PLOT_UNITS = {
    "S": lambda si: si / 1e3,      # kJ/(kg·K)
    "H": lambda si: si / 1e3,      # kJ/kg
    "T": lambda si: si - 273.15,   # °C
    "P": lambda si: si / 1e5,      # bar
    "D": lambda si: 1 / si,        # v en m³/kg
}


def _check_diagram(diagram: str) -> None:
    if diagram not in DIAGRAMS:
        raise ValueError(tr("Diagrama desconocido: {}. Usa {}", diagram, ', '.join(DIAGRAMS)))


def _point(CP, diagram, key1, value1, key2, value2, name):
    """(x, y) del diagrama en unidades de usuario, o None si CoolProp falla."""
    try:
        return tuple(PLOT_UNITS[o](CP.PropsSI(o, key1, value1, key2, value2, name))
                     for o in AXES[diagram])
    except ValueError:
        return None


def _limits(CP, name) -> tuple[float, float | None, float | None]:
    """T mínima de los diagramas, T y P críticas (None si CoolProp no las da)."""
    def get(prop) -> float | None:
        try:
            return CP.PropsSI(prop, name)
        except ValueError:
            return None

    t_crit, p_crit = get("Tcrit"), get("pcrit")
    t_low = CP.PropsSI("Tmin", name)
    if t_crit:
        t_low = max(t_low, 0.4 * t_crit)  # sin bajar hasta el punto triple de los gases
    return t_low, t_crit, p_crit


def dome(fluid: str, diagram: str, ref: str = "ASHRAE", n: int = 80) -> tuple[list, list]:
    """Campana de saturación: puntos (x, y) del líquido y del vapor hasta el punto crítico"""
    _check_diagram(diagram)
    name = resolve(fluid)
    CP = _cp()
    _apply_reference(name, ref)
    t_low, t_crit, p_crit = _limits(CP, name)
    liquid, vapor = [], []

    if name.endswith(".mix") or t_crit is None:
        # Mezclas: se recorre la presión y se salta lo que CoolProp no resuelve.
        p_low = CP.PropsSI("P", "T", t_low, "Q", 0, name)
        p_high = 0.999 * (p_crit or 50 * p_low)
        for i in range(n):
            p = p_low * (p_high / p_low) ** (i / (n - 1))
            for q, line in ((0, liquid), (1, vapor)):
                point = _point(CP, diagram, "P", p, "Q", q, name)
                if point:
                    line.append(point)
        return liquid, vapor

    # Fluido puro: más puntos cerca del crítico, donde la campana se curva.
    for i in range(n):
        t = t_crit - (t_crit - t_low) * (1 - i / n) ** 2
        for q, line in ((0, liquid), (1, vapor)):
            point = _point(CP, diagram, "T", t, "Q", q, name)
            if point:
                line.append(point)
    critical = _point(CP, diagram, "T", t_crit, "D", CP.PropsSI("rhocrit", name), name)
    if critical:
        liquid.append(critical)
        vapor.append(critical)
    return liquid, vapor


def isoline(fluid: str, st: SimpleNamespace, diagram: str, ref: str = "ASHRAE", n: int = 80) -> list:
    """Isobara (T-s, h-s) o isoterma (p-h, P-v) que pasa por el estado st"""
    _check_diagram(diagram)
    name = resolve(fluid)
    CP = _cp()
    _apply_reference(name, ref)
    t_low, t_crit, p_crit = _limits(CP, name)
    t_top = t_crit or 1.5 * t_low

    if diagram in ("T-s", "h-s"):
        fixed, fixed_value = "P", st.P.to("Pa").magnitude
        varying = "T"
        low, high = t_low, max(1.25 * t_top, 1.1 * st.T.to("K").magnitude)
        values = [low + (high - low) * i / (n - 1) for i in range(n)]
    else:
        fixed, fixed_value = "T", st.T.to("K").magnitude
        varying = "P"
        low = CP.PropsSI("P", "T", t_low, "Q", 1, name)
        high = max(3 * (p_crit or 1e7), 2 * st.P.to("Pa").magnitude)
        values = [low * (high / low) ** (i / (n - 1)) for i in range(n)]

    # (valor que varía, orden dentro de la campana, punto). Al subir T se pasa de
    # líquido (x=0) a vapor (x=1); al subir P, al revés.
    points = []
    for value in values:
        point = _point(CP, diagram, fixed, fixed_value, varying, value, name)
        if point:
            points.append((value, 0.5, point))
    for q in (0, 1):
        sat = _point(CP, diagram, fixed, fixed_value, "Q", q, name)
        if sat:
            sat_value = CP.PropsSI(varying, fixed, fixed_value, "Q", q, name)
            order = q if varying == "T" else 1 - q
            points.append((sat_value, order, sat))
    points.sort(key=lambda item: (item[0], item[1]))
    return [point for _, _, point in points]


def coords(st: SimpleNamespace, diagram: str) -> tuple[float, float]:
    """Posición (x, y) de un estado en el diagrama, en las unidades de los ejes"""
    _check_diagram(diagram)
    values = {
        "S": st.s.to("kJ/(kg*K)").magnitude,
        "H": st.h.to("kJ/kg").magnitude,
        "T": st.T.to("degC").magnitude,
        "P": st.P.to("bar").magnitude,
        "D": st.v.to("m^3/kg").magnitude,
    }
    x_key, y_key = AXES[diagram]
    return values[x_key], values[y_key]


# Nombres de los ejes: en la terminal y en el PDF (LaTeX).
AXIS_LABELS = {
    "S": ("s [kJ/(kg·K)]", "$s$ [kJ/(kg·K)]"),
    "H": ("h [kJ/kg]", "$h$ [kJ/kg]"),
    "T": ("T [°C]", "$T$ [°C]"),
    "P": ("P [bar]", "$P$ [bar]"),
    "D": ("v [m³/kg]", "$v$ [m$^3$/kg]"),
}


def _states_list(states) -> list:
    """Lista de estados; un sat(...) cuenta como dos (líquido y vapor saturados)."""
    items = states if isinstance(states, (list, tuple)) else [states]
    result = []
    for item in items:
        if hasattr(item, "liquid") and hasattr(item, "vapor"):
            result += [item.liquid, item.vapor]
        else:
            result.append(item)
    return result


def diagram(states=None, diagram: str = "T-s", file: str = "", fluid: str = "",
            ref: str = "ASHRAE") -> SimpleNamespace:
    """Diagrama T-s, p-h, P-v o h-s con la campana y los estados numerados; file="ts.pdf" lo exporta"""
    _check_diagram(diagram)
    points = _states_list(states if states is not None else [])
    if not points:
        if not fluid:
            raise ValueError(tr("Da al menos un estado o el fluido: diagram([e1, e2], 'T-s') "
                                "o diagram(fluid='agua')"))
        name = resolve(fluid)
        return _diagram_result(diagram, name.removesuffix(".mix"), _apply_reference(name, ref),
                               ref, [], file)
    fluids = {st.fluid for st in points}
    if len(fluids) > 1:
        raise ValueError(tr("Los estados son de fluidos distintos ({}): un diagrama es de un "
                            "solo fluido", ', '.join(sorted(fluids))))
    references = {st.reference for st in points}
    if len(references) > 1:
        raise ValueError(tr("Los estados usan referencias distintas ({})",
                            ', '.join(sorted(references))))
    fluid, reference = points[0].fluid, points[0].reference
    ref = reference if reference in REFERENCES else "ASHRAE"  # el agua y los demás no la usan
    return _diagram_result(diagram, fluid, reference, ref, points, file)


def _diagram_result(diagram: str, fluid: str, reference: str, ref: str, points: list,
                    file: str) -> SimpleNamespace:
    """La campana, la isolínea de cada estado y los estados numerados (puede no haber ninguno)."""
    def line(xy, style, label=""):
        xs, ys = [p[0] for p in xy], [p[1] for p in xy]
        return SimpleNamespace(kind="line", label=label, tex=label, xs=xs, ys=ys, style=style)

    liquid, vapor = dome(fluid, diagram, ref)
    series = [line(liquid, "guide"), line(vapor, "guide")]

    # Isobara (T-s, h-s) o isoterma (p-h, P-v) de cada estado, sin repetir las iguales.
    seen = set()
    for st in points:
        if diagram in ("T-s", "h-s"):
            value, label = st.P.to("bar").magnitude, "P = {:.4g} bar"
        else:
            value, label = st.T.to("degC").magnitude, "T = {:.4g} °C"
        key = round(value, 6)
        if key not in seen:
            seen.add(key)
            series.append(line(isoline(fluid, st, diagram, ref), "main", label.format(value)))

    xy = [coords(st, diagram) for st in points]
    if xy:
        series.append(SimpleNamespace(kind="points", label="", tex="", xs=[p[0] for p in xy],
                                      ys=[p[1] for p in xy], style="dots"))
    x_key, y_key = AXES[diagram]
    title = tr("{} · {} · referencia {}", fluid, diagram, reference)
    if any(hasattr(st, "ideal") for st in points):   # la campana y las isolíneas son del fluido real
        title = tr("{} · {} · referencia {} · con estados de gas ideal", fluid, diagram, reference)
    result = SimpleNamespace(
        dim=2, view=None, file="", series=series,
        labels=(AXIS_LABELS[x_key][0], AXIS_LABELS[y_key][0]),
        tex_labels=(AXIS_LABELS[x_key][1], AXIS_LABELS[y_key][1]),
        xscale="log" if diagram == "P-v" else "linear",
        yscale="log" if diagram in ("p-h", "P-v") else "linear",
        title=title,
        texts=[(str(i), x, y) for i, (x, y) in enumerate(xy, start=1)],
    )
    if file:
        from sextant.modules.plot import export

        result.file = export(result, file)
    return result


# --- Tablas tipo Çengel ---

TABLE_KINDS = {
    "satT": "satT", "satP": "satP",
    "super": "super", "sobrecalentado": "super", "superheated": "super",
    "liquid": "liquid", "liquido": "liquid", "líquido": "liquid",
}
TABLE_TITLES = {
    "satT": tr("Saturación por temperatura"),
    "satP": tr("Saturación por presión"),
    "super": tr("Vapor sobrecalentado"),
    "liquid": tr("Líquido comprimido"),
}
SATURATION_COLUMNS = ["vf", "vg", "uf", "ufg", "ug", "hf", "hfg", "hg", "sf", "sfg", "sg"]
SINGLE_PHASE_COLUMNS = ["T", "v", "u", "h", "s"]
MAX_ROWS = 200


def _range(start, stop, step, unit: str) -> list[float]:
    """Valores de start a stop (incluido) cada step, en la unidad dada."""
    first = quantity(start, unit).to(unit).magnitude
    last = quantity(stop, unit).to(unit).magnitude
    # El paso es una diferencia: 10, 10 [K] o 10 [C] son lo mismo.
    step = quantity(step, unit)
    step = round((step.to(unit) - registry().Quantity(0, step.units).to(unit)).magnitude, 9)
    if step <= 0:
        raise ValueError(tr("El paso debe ser positivo"))
    if last < first:
        raise ValueError(tr("El final del rango debe ser mayor que el inicio"))
    count = int((last - first) / step + 1e-9) + 1
    if count > MAX_ROWS:
        raise ValueError(tr("Demasiadas filas ({}); el máximo es {}", count, MAX_ROWS))
    return [round(first + i * step, 10) for i in range(count)]


def _column(values: list):
    """Lista de cantidades Pint → una cantidad con un valor por fila."""
    unit = values[0].units
    return registry().Quantity([v.to(unit).magnitude for v in values], unit)


def _saturation_value(sat: SimpleNamespace, column: str):
    """Valor de una columna de la tabla de saturación: T, P, Tf, Pg, hf, hfg, sg..."""
    if column in ("ufg", "hfg", "sfg"):
        return getattr(sat, column)
    if column in ("T", "P"):
        return getattr(sat.liquid, column)
    side = sat.liquid if column.endswith("f") else sat.vapor
    return getattr(side, column[:-1])


def _has_glide(rows: list[SimpleNamespace]) -> bool:
    """True si líquido y vapor saturados no comparten T y P (mezclas zeotrópicas)."""
    for sat in rows:
        for prop in ("T", "P"):
            f = getattr(sat.liquid, prop).to_base_units().magnitude
            g = getattr(sat.vapor, prop).to_base_units().magnitude
            if abs(f - g) > 1e-6 * abs(f):
                return True
    return False


def table(fluid: str, kind: str, start, stop, step, ref: str = "ASHRAE", P=None) -> SimpleNamespace:
    """Tabla tipo Çengel: saturación por T (satT) o por P (satP), sobrecalentado o líquido comprimido"""
    if kind not in TABLE_KINDS:
        raise ValueError(tr("Tipo de tabla desconocido. Usa satT, satP, sobrecalentado o liquido"))
    kind = TABLE_KINDS[kind]
    name = resolve(fluid)
    skipped = []

    if kind in ("satT", "satP"):
        if P is not None:
            raise ValueError(tr("Las tablas de saturación no llevan P: el rango ya es de T o de P"))
        key, unit = ("T", "degC") if kind == "satT" else ("P", "bar")
        rows = []
        for value in _range(start, stop, step, unit):
            try:
                rows.append(saturation(fluid, ref, **{key: Q_(value, unit)}))
            except ValueError:
                skipped.append(value)   # por encima del punto crítico, por ejemplo
        if not rows:
            raise ValueError(tr("Ningún valor del rango tiene saturación (¿por encima del punto crítico?)"))
        other = "P" if key == "T" else "T"
        # En las mezclas zeotrópicas, burbuja (f) y rocío (g) tienen distinta T o P.
        firsts = [key, other + "f", other + "g"] if _has_glide(rows) else [key, other]
        columns = firsts + SATURATION_COLUMNS
        data = {c: _column([_saturation_value(sat, c) for sat in rows]) for c in columns}
        first = rows[0]
        saturation_row = None
        pressure = None
    else:
        if P is None:
            raise ValueError(tr("Da la presión de la tabla, por ejemplo P=10"))
        pressure = quantity(P, "bar")
        try:
            sat = saturation(fluid, ref, P=pressure)
            limit = sat.vapor if kind == "super" else sat.liquid
        except ValueError:
            limit = None   # presión supercrítica: no hay fila de saturación
        states = []
        for t in _range(start, stop, step, "degC"):
            if limit is not None:
                t_sat = limit.T.to("degC").magnitude
                if (kind == "super" and t <= t_sat) or (kind == "liquid" and t >= t_sat):
                    continue
            try:
                states.append(state(fluid, ref, P=pressure, T=Q_(t, "degC")))
            except ValueError:
                skipped.append(t)
        if not states:
            raise ValueError(tr("Ninguna temperatura del rango cae en esa fase a esa presión"))
        # La fila de saturación va donde la pone Çengel: arriba en el vapor, abajo en el líquido.
        saturation_row = None
        if limit is not None:
            states = [limit] + states if kind == "super" else states + [limit]
            saturation_row = 0 if kind == "super" else len(states) - 1
        columns = SINGLE_PHASE_COLUMNS
        data = {c: _column([getattr(st, c) for st in states]) for c in columns}
        first = states[0]

    return SimpleNamespace(
        fluid=name.removesuffix(".mix"),
        reference=first.reference,
        warning=first.warning,
        kind=kind,
        title=TABLE_TITLES[kind],
        pressure=pressure,   # presión de las tablas de sobrecalentado y líquido
        columns=columns,
        saturation_row=saturation_row,
        skipped=skipped,
        **data,
    )
