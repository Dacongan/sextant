"""Lógica del menú de funciones (Ctrl+F en la Hoja) y del autocompletado con Tab.

Funciones puras, sin Textual: qué funciones salen en cada categoría, cómo se escribe
la llamada que se inserta en la Hoja y qué nombres completa Tab. La vista está en
tui/function_menu.py y tui/module_tab.py.

Cada función sale con su nombre en la Hoja (el primer atajo de evaluator.SHORTCUTS)
y en la categoría que declara su módulo (CATEGORY y CATEGORY_ORDER). Un módulo nuevo
aparece solo en cuanto sus funciones tengan atajo en la Hoja.
"""

import inspect
import sys

from sextant.evaluator import SHORTCUTS, evaluate
from sextant.sheet import replace_units, split_comment

# En la Hoja, lo que va entre comillas dobles es un comentario.
DOUBLE_QUOTES = ("En la Hoja, las comillas dobles son un comentario: "
                 "este texto lleva comillas simples dentro y aún no se puede escribir")

# Atajos definidos en evaluator.py, que no tienen módulo propio: su categoría.
EXTRA_CATEGORIES = {"conj": "Complejos", "re": "Complejos", "im": "Complejos",
                    "diagrama": "Gráficas"}

# Atajos que no salen en el menú: el formulario de Termo ya escribe agua(...) y
# sat(...) como estado(...), y las unidades van entre corchetes.
HIDDEN = {"agua", "sat", "unidad"}


def _module_of(func):
    return sys.modules[func.__module__]


def catalog() -> dict[str, list[tuple[str, object]]]:
    """{categoría: [(nombre en la Hoja, función), ...]}, en el orden del menú.

    Dentro de cada categoría, las funciones van en el orden en que se definen en
    su módulo; las de EXTRA_CATEGORIES, al final.
    """
    seen, entries = set(), []
    for name, func in SHORTCUTS.items():
        if func in seen or name in HIDDEN:
            continue
        seen.add(func)
        module = _module_of(func)
        category = EXTRA_CATEGORIES.get(name) or getattr(module, "CATEGORY", None)
        if category is None:
            continue
        entries.append((category, name, func))

    orders = {}
    for name, func in SHORTCUTS.items():
        module = _module_of(func)
        if hasattr(module, "CATEGORY"):
            orders[module.CATEGORY] = module.CATEGORY_ORDER

    def position(entry):
        category, name, func = entry
        line = 10**6 if name in EXTRA_CATEGORIES else func.__code__.co_firstlineno
        return orders.get(category, 1000), line

    result: dict[str, list] = {}
    for category, name, func in sorted(entries, key=position):
        result.setdefault(category, []).append((name, func))
    return result


def label(func) -> str:
    """Primera línea del docstring: la etiqueta de la función en el menú."""
    doc = (func.__doc__ or "").strip().splitlines()
    return doc[0] if doc else ""


def quote(text: str) -> str:
    """Texto como argumento de la Hoja, entre comillas simples ('R134a').

    Si ya viene entre comillas, se deja; si lleva comillas simples dentro (y'' en
    una EDO), va entre dobles.
    """
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "'\"":
        return text
    return f'"{text}"' if "'" in text else f"'{text}'"


def call_text(name: str, func, texts: list[str]) -> str:
    """La llamada que se escribe en la Hoja, con lo escrito en cada casilla.

    Un texto por parámetro de la función, en orden. Las casillas vacías de los
    parámetros opcionales se omiten, y los que van detrás se pasan por su nombre.
    Los parámetros de tipo str van entre comillas. Falta un obligatorio → ValueError.
    """
    args, by_name = [], False
    for param, text in zip(inspect.signature(func).parameters.values(), texts):
        text = text.strip()
        if not text:
            if param.default is inspect.Parameter.empty and param.kind is not param.VAR_POSITIONAL:
                raise ValueError(f"Falta el valor de {param.name}")
            by_name = True
            continue
        if param.annotation is str:
            text = quote(text)
        if param.kind is param.VAR_POSITIONAL:
            args.append(text)
        elif by_name or param.kind is param.KEYWORD_ONLY:
            args.append(f"{param.name}={text}")
        else:
            args.append(text)
    return f"{name}({', '.join(args)})"


def preview(call: str, session: dict):
    """Valor de la llamada como lo calcularía la Hoja, sin cambiar la sesión."""
    code, comment = split_comment(call)
    if comment:
        raise ValueError(DOUBLE_QUOTES)
    return evaluate(replace_units(code), dict(session))


def sheet_names() -> list[str]:
    """Nombres de función que Tab completa en la Hoja, sin repetir."""
    return sorted(SHORTCUTS)


def completions(prefix: str) -> list[str]:
    """Nombres de función que empiezan por `prefix`."""
    if not prefix:
        return []
    return [name for name in sheet_names() if name.startswith(prefix)]


def common_prefix(names: list[str]) -> str:
    """Lo que tienen en común al principio todos los nombres ('rk4', 'rk4_sis' → 'rk4')."""
    if not names:
        return ""
    first, last = min(names), max(names)
    n = 0
    while n < len(first) and first[n] == last[n]:
        n += 1
    return first[:n]


def signature_hint(name: str) -> str:
    """La firma de un atajo con su etiqueta: 'pol(z: complex)  Binómica → polar ...'."""
    func = SHORTCUTS[name]
    try:
        signature = str(inspect.signature(func)).split(" -> ")[0]
    except (TypeError, ValueError):
        signature = "(...)"
    return f"{name}{signature}  {label(func)}".rstrip()
