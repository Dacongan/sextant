"""Nombres de función en inglés: `state(...)` es lo mismo que `estado(...)`.

Los dos valen siempre, esté Sextant en el idioma que esté, para que una hoja `.sx` funcione
en cualquier ordenador. Un nombre inglés solo es una función delante de un paréntesis: una
hoja que use `air` o `state` como variable sigue funcionando.
"""
import ast

from sextant.i18n import language

# Nombre en inglés → atajo de evaluator.SHORTCUTS.
ENGLISH_NAMES = {
    "water": "agua", "state": "estado", "table": "tabla", "diagram": "diagrama",
    "ideal_gas": "gas_ideal",
    "air": "aire", "mix": "mezcla", "process": "proceso", "coil": "bateria",
    "humidify": "humidificar", "evaporative": "evaporativo", "supply": "impulsion",
    "altitude": "altitud",
    "antiderivative": "primitiva", "derivative": "derivada", "limit_at": "limite",
    "trapezoid": "trapecios",
    "ode": "edo", "midpoint": "punto_medio", "euler_sys": "euler_sis",
    "euler_imp_sys": "euler_imp_sis", "rk4_sys": "rk4_sis",
    "inverse_laplace": "laplace_inversa", "three_phase": "trifasica", "compensate": "compensar",
    "sweep": "barrido", "rank": "rango", "eigen": "autovalores",
    "mean": "media", "stdev": "desviacion",
    "t_dist": "t_student", "f_dist": "f_snedecor", "exponential": "exponencial", "describe": "describir",
    "ci_mean": "ic_media", "ci_proportion": "ic_proporcion", "ci_variance": "ic_varianza",
    "test_mean": "contraste_media", "test_proportion": "contraste_proporcion",
    "test_variance": "contraste_varianza", "test_two_means": "contraste_medias",
    "test_two_variances": "contraste_varianzas",
    "fit_linear": "ajuste_lineal", "fit_poly": "ajuste_pol", "fit_exp": "ajuste_exp",
    "fit_power": "ajuste_pot", "fit": "ajuste", "fit_plot": "grafica_ajuste",
    "columns": "columnas", "data_table": "tabla_datos", "common": "comun",
    "waterplane": "flotacion", "sections_volume": "carena_cuadernas",
    "waterlines_volume": "carena_flotaciones", "hydrostatics": "hidrostaticas",
    "stability": "estabilidad", "gz_curve": "curva_gz", "gz_diagram": "diagrama_gz",
    "section": "seccion", "rectangle": "rectangulo", "circle": "circulo", "tube": "tubo", "triangle": "triangulo",
    "polygon": "poligono", "profile": "perfil", "profile_I": "perfil_I", "profile_U": "perfil_U",
    "beam": "viga", "support": "apoyo", "fixed": "empotrado", "hinge": "rotula", "load": "carga", "distributed": "repartida",
    "moment": "momento", "mohr": "mohr", "buckling": "pandeo",
    "find_material": "buscar_material", "stress_strain": "tension_deformacion",
    "reference": "referencia", "element": "elemento",
}
# Funciones que en español también son nombres corrientes de variable: como los nombres ingleses,
# solo son la función delante de un paréntesis, y «media = media(R)» funciona.
FREE_NAMES = {"media", "desviacion", "comun", "tabla_datos", "seccion", "rectangulo", "circulo", "tubo", "triangulo",
              "poligono", "perfil", "perfil_I", "perfil_U", "viga", "apoyo", "empotrado", "rotula", "carga", "repartida", "momento", "mohr", "pandeo"}
# Datos de las funciones que también tienen nombre inglés: air(T=25, RH=50).RH
ENGLISH_DATA = {"RH": "HR"}
# Y al revés, los que se llaman en inglés: ajuste_lineal(I, V, ponderado=True), tabla_datos(V, I, cifras=2). Cada
# nombre inglés es de un solo dato en todas las funciones: así el menú sabe cómo escribirlo en español.
SPANISH_DATA = {"ponderado": "weighted", "cifras": "digits",
                "carga": "load", "neutro": "neutral", "linea": "line", "secuencia": "sequence", "tension": "voltage",
                "origen": "origin", "desde": "from_pf", "caracter": "nature", "fp": "pf",
                "giro": "rotation", "hueco": "hole",
                "seccion": "section", "angulo": "angle", "fijo": "pinned", "apoyos": "supports", "curva": "curve"}
# Los resultados con nombre en español: b.antes.fp
SPANISH_RESULTS = {"fp": "pf", "antes": "before", "despues": "after",
                   "flecha": "deflection", "xflecha": "xdeflection", "giro": "slope", "plano": "plane", "tau_plano": "tau_plane",
                   "encima": "above", "debajo": "below", "izquierda": "left", "derecha": "right", "esbeltez": "slenderness"}


def is_english_call(node) -> bool:
    """True si el nodo es la llamada a una función por su nombre inglés: state(...)."""
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id in ENGLISH_NAMES)


def is_free_call(node) -> bool:
    """True si el nodo es la llamada a una función cuyo nombre no está reservado: state(...), media(...)."""
    return is_english_call(node) or (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                                     and node.func.id in FREE_NAMES)


def to_spanish(tree) -> None:
    """Cambia en el árbol los nombres ingleses por los del evaluador: air(RH=50) → aire(HR=50)."""
    for node in ast.walk(tree):
        if is_english_call(node):
            node.func.id = ENGLISH_NAMES[node.func.id]
        if isinstance(node, ast.Call):
            for keyword in node.keywords:
                keyword.arg = (ENGLISH_DATA | SPANISH_DATA).get(keyword.arg, keyword.arg)
        elif isinstance(node, ast.Attribute):
            node.attr = (ENGLISH_DATA | SPANISH_RESULTS).get(node.attr, node.attr)


def used_names(tree) -> list[str]:
    """Nombres del árbol en el orden en que se escriben, sin las funciones de nombre no reservado."""
    calls = {id(node.func) for node in ast.walk(tree) if is_free_call(node)}
    nodes = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and id(n) not in calls]
    nodes.sort(key=lambda n: (n.lineno, n.col_offset))
    return list(dict.fromkeys(n.id for n in nodes))


def shown_name(name: str) -> str:
    """El nombre de una función o de un dato en el idioma de la interfaz: estado → state."""
    if language() == "en":
        names = {spanish: english for english, spanish in reversed((ENGLISH_NAMES | ENGLISH_DATA).items())}
    else:
        names = {english: spanish for spanish, english in SPANISH_DATA.items()}
    return names.get(name, name)
