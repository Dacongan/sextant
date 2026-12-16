"""Hoja: varias líneas que se evalúan de arriba abajo, como en EES.

Funciones puras: separar comentarios, traducir las unidades entre corchetes,
ver de qué variables depende cada línea, evaluar la hoja entera y leer o
escribir archivos .sx. La pestaña Hoja de la TUI solo edita y muestra.

Sintaxis de una línea:
- `P1 = 10 [bar]` asigna; `P1 [kPa]` muestra P1 pasado a kPa.
- Comentarios entre comillas dobles ("...") o tras //.
- El texto de los argumentos va entre comillas simples: sat('R134a', T=-10).
- Matrices al estilo MATLAB: `A = [2 1 -1; -3 -1 2]` (ver evaluator.matrices).
- Una ecuación con una sola incógnita se despeja: `P_1 * V_1 [m^3] = W_12`
  (el corchete pegado a la incógnita es su unidad de salida). Ver solver.py.
"""

import ast
import re
from pathlib import Path
from typing import NamedTuple

from sextant.evaluator import evaluate, matrices
from sextant.modules.units import parse_unit
from sextant.solver import solve_equation, split_equation, unknowns

# «nombre =» al principio de la línea (y no «==»).
ASSIGNMENT = re.compile(r"^\s*[A-Za-z_]\w*\s*=(?!=)")

# Número con exponente a la izquierda del signo: el «1e» de «1e-3».
EXPONENT = re.compile(r"\d[eE]$")


class LineResult(NamedTuple):
    """Resultado de una línea de la hoja."""
    code: str              # la línea sin comentarios, tal como la escribió el usuario
    comment: str           # texto de los comentarios
    target: str | None     # variable que asigna, si asigna
    value: object = None   # resultado (None si la línea está vacía o da error)
    error: str | None = None
    note: str | None = None   # aviso: «despejada V_1 · 2 soluciones...»


# --- Comentarios ---

def split_comment(line: str) -> tuple[str, str]:
    """'P = 10 [bar] "presión"' → ('P = 10 [bar]', 'presión')"""
    code, comments = [], []
    i, quote = 0, False   # quote: dentro de un texto entre comillas simples
    while i < len(line):
        char = line[i]
        if char == "'":
            quote = not quote
        elif not quote and char == '"':
            end = line.find('"', i + 1)
            end = len(line) if end == -1 else end
            comments.append(line[i + 1:end].strip())
            i = end + 1
            continue
        elif not quote and line.startswith("//", i):
            comments.append(line[i + 2:].strip())
            break
        code.append(char)
        i += 1
    return "".join(code).strip(), " ".join(c for c in comments if c)


# --- Unidades entre corchetes ---

def is_unit(text: str) -> bool:
    """True si el texto de dentro de unos corchetes es una unidad (bar, kJ/kg·K...)."""
    if not text.strip() or re.search(r"[,;'\"]", text) or re.match(r"\s*[-+\d.]", text):
        return False
    try:
        parse_unit(text)
    except ValueError:
        return False
    return True


def _unit_bracket(code: str) -> tuple[int, int, str] | None:
    """Primer corchete con una unidad detrás de un valor: (inicio, fin, unidad)."""
    quote = False
    for i, char in enumerate(code):
        if char == "'":
            quote = not quote
        if quote or char != "[":
            continue
        end = code.find("]", i)
        if end == -1 or "[" in code[i + 1:end]:
            continue
        before = code[:i].rstrip()
        if before and (before[-1].isalnum() or before[-1] in "_.)") \
                and is_unit(code[i + 1:end]):
            return i, end + 1, code[i + 1:end].strip()
    return None


def _operand_start(code: str, end: int) -> int:
    """Dónde empieza el valor que acaba en `end`: 10, P1, (a+b), agua(P=10).h..."""
    i = len(code[:end].rstrip())
    while i > 0:
        char = code[i - 1]
        if char == ")":
            depth = 0
            while i > 0:
                i -= 1
                depth += {")": 1, "(": -1}.get(code[i], 0)
                if depth == 0:
                    break
        elif char.isalnum() or char in "_.":
            i -= 1
        elif char in "+-" and EXPONENT.search(code[:i - 1]):
            i -= 1   # el signo de 1e-3: el número sigue a la izquierda
        else:
            break
    return i


def replace_units(code: str, whole: bool = True) -> str:
    """'P = 10 [bar]' → "P = unidad(10, 'bar')"

    Si la línea acaba en una unidad y no tiene otra, la unidad es de todo el
    resultado: 'W = m*(h1 - h2) [kJ]'. Si no (o con whole=False, en cada lado
    de una ecuación), cada unidad es del valor que tiene justo delante:
    '10 [kN] * 2 [m]'.
    """
    code = code.strip()
    first = _unit_bracket(code)
    if first is None:
        return code

    start, end, unit = first
    if whole and end == len(code) and _unit_bracket(code[:start]) is None:
        match = ASSIGNMENT.match(code)
        head = match.group(0) + " " if match else ""
        expr = code[len(head.rstrip()) if match else 0:start].strip()
        return f"{head}unidad({expr}, {unit!r})".strip()

    while (bracket := _unit_bracket(code)) is not None:
        start, end, unit = bracket
        begin = _operand_start(code, start)
        code = f"{code[:begin]}unidad({code[begin:start].strip()}, {unit!r}){code[end:]}"
    return code


# --- Dependencias ---

def line_names(code: str) -> tuple[str | None, set[str]]:
    """'W = m*(h1 - h2)' → ('W', {'m', 'h1', 'h2'}). Sin asignación, target es None."""
    try:
        tree = ast.parse(matrices(code.replace("^", "**")))
    except (SyntaxError, ValueError):
        return None, set()
    target = None
    node = tree.body[0] if len(tree.body) == 1 else None
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
        target = node.targets[0].id
        node = node.value
    used = {n.id for n in ast.walk(node or tree) if isinstance(n, ast.Name)}
    return target, used


# --- Ecuaciones ---

def equation_sides(code: str, session: dict) -> tuple[str, str] | None:
    """Los dos lados (con las unidades traducidas) si la línea es una ecuación; si no, None.

    `expr = expr` es una ecuación. `nombre = expr` es una asignación, salvo que
    el nombre ya tenga valor y a la derecha haya una incógnita: W = P*V con W conocida.
    """
    sides = split_equation(code)
    if sides is None:
        return None
    left, right = (replace_units(side, whole=False) for side in sides)
    if ASSIGNMENT.match(code):
        try:
            if sides[0] not in session or not unknowns(right, session):
                return None
        except ValueError:
            return None   # error de sintaxis: lo dirá el evaluador
    return left, right


# --- Evaluar la hoja ---

MISSING = object()   # marca de «esta variable aún no existía»


def evaluate_sheet(text: str, cache: dict | None = None) -> tuple[list[LineResult], dict]:
    """Evalúa todas las líneas en orden. Devuelve un resultado por línea y la sesión.

    `cache` guarda los resultados de la pasada anterior. Una línea solo se vuelve
    a calcular si cambia su texto o alguna de las variables que usa, así que un
    rk4 o un agua(...) que no han cambiado no se repiten al escribir otra línea.
    """
    cache = {} if cache is None else cache
    previous, cache_now = dict(cache), {}
    session: dict = {}
    results = []

    for line in text.splitlines():
        code, comment = split_comment(line)
        if not code:
            results.append(LineResult(code, comment, None))
            continue
        sides = equation_sides(code, session)
        if sides is None:
            python = replace_units(code)
            target, used = line_names(python)
        else:
            python = " = ".join(sides)
            used = line_names(sides[0])[1] | line_names(sides[1])[1]
        inputs = {name: session.get(name, MISSING) for name in used}
        old = previous.get(python)
        if old is not None and old[0].keys() == inputs.keys() and all(
                old[0][name] is inputs[name] for name in inputs):
            target, value, error, note = old[1:]
        else:
            value, error, note = None, None, None
            try:
                if sides is None:
                    value = evaluate(python, dict(session))
                else:
                    target, value, note = solve_equation(*sides, session)
            except Exception as exc:
                error = str(exc) or type(exc).__name__
                if sides is not None:
                    target = None
        cache_now[python] = (inputs, target, value, error, note)

        if error is None:
            if target:
                session[target] = value
            session["ans"] = value
        results.append(LineResult(code, comment, target, value, error, note))

    cache.clear()
    cache.update(cache_now)
    return results, session


# --- Líneas que envían Termo y Psicro ---

# Número y, opcionalmente, su unidad: «10 bar», «300C», «-10 °C», «1e5 Pa».
NUMBER_AND_UNIT = re.compile(r"^([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)$")


def bracket_units(text: str) -> str:
    """'10 bar' → '10 [bar]', '300C' → '300 [C]', '50' → '50' (como se escribe en la Hoja)."""
    match = NUMBER_AND_UNIT.match(text.strip())
    if match is None:
        return text.strip()
    number, unit = match.groups()
    return f"{number} [{unit.strip()}]" if unit.strip() else number


def assigned_names(text: str) -> set[str]:
    """Variables que asigna alguna línea de la hoja."""
    names = set()
    for line in text.splitlines():
        code, _ = split_comment(line)
        if ASSIGNMENT.match(code):
            names.add(code.split("=", 1)[0].strip())
    return names


def free_name(text: str, prefix: str, start: int = 1) -> str:
    """Primer nombre libre de la hoja: e1, y si ya se usa, e2, e3..."""
    used = assigned_names(text)
    n = start
    while f"{prefix}{n}" in used:
        n += 1
    return f"{prefix}{n}"


def find_assignment(text: str, expr: str) -> str | None:
    """Nombre de la variable de la hoja que ya vale exactamente `expr`, si la hay."""
    for line in text.splitlines():
        code, _ = split_comment(line)
        if ASSIGNMENT.match(code):
            name, value = (part.strip() for part in code.split("=", 1))
            if value == expr:
                return name
    return None


# --- Archivos .sx ---

def read_sheet(path: str | Path) -> str:
    """Texto de una hoja guardada en un archivo .sx."""
    return Path(path).read_text(encoding="utf-8")


def write_sheet(path: str | Path, text: str) -> Path:
    """Guarda la hoja en un archivo .sx (añade la extensión si falta)."""
    path = Path(path)
    if path.suffix != ".sx":
        path = path.with_name(path.name + ".sx")
    path.write_text(text if text.endswith("\n") else text + "\n", encoding="utf-8")
    return path
