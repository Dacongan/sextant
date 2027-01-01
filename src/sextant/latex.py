"""La hoja en LaTeX: `sextant latex hoja.sx` y Ctrl+L en la Hoja.

Funciones puras hasta write_export, que es la única que escribe archivos:

- latex_text, unit_latex, name_latex: un texto, una unidad o un nombre de variable.
- formula: una expresión tal como se escribió. Sale del árbol de Python (ast) y no de
  SymPy, que la reordenaría y la simplificaría.
- value_latex: un resultado, con los mismos números que enseña la Hoja.
- sheet_latex: la hoja entera, y las gráficas que hay que guardar junto a ella.
- prepare_export y write_export: qué archivos se van a escribir, y escribirlos.

Los números van en \\num y las unidades en \\unit (paquete siunitx), para que todos usen el
separador decimal del documento donde se incluya el fragmento.
"""

import ast
import re
import unicodedata
from itertools import groupby
from pathlib import Path
from types import SimpleNamespace

from sextant import __version__
from sextant.evaluator import matrices, raw_strings
from sextant.format import (
    EMPTY, GREEK, SWEEP_FAILED, _approx, _round_floats, electric, format_modules, format_result, is_matrix,
    is_plot, is_quantity, is_sweep_table, is_sympy, name_parts, number, short_result, unit_label,
)
from sextant.i18n import language, tr
from sextant.modules.units import is_fraction, parse_unit
from sextant.sheet import (
    ARC_FUNCTIONS, FIT_CALL, GUESS, NAME_WITH_UNIT, LineResult, evaluate_sheet, is_unit, replace_units,
    solve_sheet,
)
from sextant.solver import split_equation
from sextant.uncertainty import has_plus_minus, rounded

WIDE = 62          # caracteres de una fórmula con su resultado: con más, el resultado va debajo
LONG_TEXT = 50     # caracteres de un resultado de texto antes de partirlo en renglones
TABLE_ROWS = 40    # filas de una tabla antes de partirla, para que quepa en la página
LONG_LIST = 12     # elementos de una lista antes de cortarla

SUMMARY_ONLY = tr("Solo sale el resumen de este resultado; entero se ve en Sextant")
LIST_CUT = tr("La lista tiene {} elementos y aquí solo salen los primeros; entera se ve en Sextant")
EMPTY_SHEET = tr("La hoja está vacía: no hay nada que exportar")
WITH_ERRORS = tr("La hoja tiene errores y no se ha exportado:")
EXISTING = tr("Ya existe y no se ha sobrescrito: {}")


# --- Texto ---

GREEK_LETTERS = {letter: f"\\{name}" for name, letter in GREEK.items() if name != "omicron"}
GREEK_LETTERS |= {letter.upper(): f"\\{name.capitalize()}" for name, letter in GREEK.items()
                  if name in ("gamma", "delta", "theta", "lambda", "xi", "pi", "sigma", "upsilon",
                              "phi", "psi", "omega")}
# Las demás mayúsculas griegas son iguales que las latinas: LaTeX no tiene orden para ellas.
GREEK_LETTERS |= {greek: f"\\mathrm{{{latin}}}" for greek, latin in zip("ΑΒΕΖΗΙΚΜΝΟΡΤΧ", "ABEZHIKMNOPTX")}
GREEK_LETTERS |= {"ο": "o", "ϵ": "\\epsilon", "ϕ": "\\phi", "ς": "\\varsigma"}

MATH_SYMBOLS = GREEK_LETTERS | {
    "µ": "\\mu", "∆": "\\Delta", "°": "^{\\circ}", "·": "\\cdot", "⋅": "\\cdot", "×": "\\times",
    "÷": "\\div", "−": "-", "±": "\\pm", "≈": "\\approx", "≠": "\\neq", "≤": "\\leq", "≥": "\\geq",
    "→": "\\to", "←": "\\leftarrow", "↔": "\\leftrightarrow", "⇒": "\\Rightarrow",
    "↑": "\\uparrow", "↓": "\\downarrow", "∞": "\\infty", "√": "\\surd", "∠": "\\angle",
    "∫": "\\int", "∂": "\\partial", "∑": "\\sum", "∈": "\\in", "∇": "\\nabla", "∝": "\\propto", "ħ": "\\hbar",
    "ℎ": "h", "½": "\\frac{1}{2}", "¼": "\\frac{1}{4}", "¾": "\\frac{3}{4}",
}
MATH_SYMBOLS |= {char: f"^{{{digit}}}" for char, digit in zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")}
MATH_SYMBOLS |= {char: f"_{{{digit}}}" for char, digit in zip("₀₁₂₃₄₅₆₇₈₉₊ₙᵢₜ", "0123456789+nit")}

# Adornos de una letra: Q̇, ẍ, x̄, v̂.
ACCENTS = {"\u0307": "\\dot", "\u0308": "\\ddot", "\u0304": "\\bar", "\u0302": "\\hat"}

ESCAPES = {
    "\\": "\\textbackslash{}", "{": "\\{", "}": "\\}", "$": "\\$", "&": "\\&", "#": "\\#",
    "%": "\\%", "_": "\\_", "^": "\\textasciicircum{}", "~": "\\textasciitilde{}",
    "<": "\\textless{}", ">": "\\textgreater{}", "|": "\\textbar{}", "`": "\\textasciigrave{}",
    # Con babel en español, unas comillas seguidas de una letra son una orden ("a → ª).
    '"': "{\\char34}",
    "–": "\\textendash{}", "—": "\\textemdash{}", "…": "\\dots{}", "‰": "\\textperthousand{}",
}
# Lo que las fuentes T1 de pdflatex tienen además del ASCII y las letras de Latin-1.
T1_CHARS = set("¡¿«»“”‘’€£§©®ºªĂăĄąĆćČčĎďĐđĘęĚěĞğİıĹĺĽľŁłŃńŇňŐőŒœŔŕŘřŚśŞşŠšŢţŤťŮůŰűŸŹźŻżŽž")

# Un número con decimales o exponente dentro de un texto: «P = 0.1 bar», «2.5e-06».
DECIMAL = re.compile(r"(?<![\w.])\d+(?:\.\d+(?:e[-+]?\d+)?|e[-+]?\d+)(?![\w.])")


def _char(char: str) -> str:
    """Un carácter (con sus tildes, si las lleva sueltas) en LaTeX, o '' si pdflatex no lo tiene."""
    letter, *accent = unicodedata.normalize("NFD", char)
    if len(accent) == 1 and accent[0] in ACCENTS and letter.isascii() and char not in T1_CHARS \
            and not (len(char) == 1 and ord(char) < 0x100):
        return f"${ACCENTS[accent[0]]}{{{letter}}}$"      # ṁ, x̄
    if len(char) > 1:
        return ""
    if char in ESCAPES:
        return ESCAPES[char]
    if char in MATH_SYMBOLS:
        return f"${MATH_SYMBOLS[char]}$"
    if char.isspace():
        return " "
    printable = char.isascii() or char in T1_CHARS or (char.isalpha() and ord(char) < 0x100)
    return char if printable and char.isprintable() else ""


def latex_text(text: str, numbers: bool = False) -> str:
    """Un texto cualquiera, listo para LaTeX: '50 % de η_t' → '50 \\% de $\\eta$\\_t'

    Con numbers, los decimales van en \\num, como en las fórmulas: para los textos que
    escribe Sextant. Los comentarios del usuario se dejan como están.
    """
    if numbers:
        parts, end = [], 0
        for match in DECIMAL.finditer(text):
            parts += [latex_text(text[end:match.start()]), f"\\num{{{match.group()}}}"]
            end = match.end()
        return "".join(parts) + latex_text(text[end:])

    out = []
    chars = re.findall("(?s).[\u0300-\u036f]*", unicodedata.normalize("NFC", text))
    for known, run in groupby(chars, lambda char: _char(char) != ""):
        if known:
            out.append("".join(map(_char, run)))
        else:   # lualatex y xelatex sí los escriben, si la fuente los trae; si no, sale su código
            run = "".join(run)
            codes = "[" + " ".join(f"U+{ord(char):04X}" for char in run) + "]"
            out.append(f"\\ifdefined\\Umathchar\\iffontchar\\font{ord(run[0])} {run}"
                       f"\\else {codes}\\fi\\else {codes}\\fi{{}}")
    # Dos guiones o dos comillas seguidos se juntarían en otro signo.
    return re.sub("([-'])(?=\\1)", r"\1{}", "".join(out))


# --- Números y unidades ---

NUMBER = re.compile(r"-?\d+(?:\.\d*)?(?:e[-+]?\d+)?")


def _numbers(text: str) -> str:
    """Un número real o complejo de format.py: '10 + 5j  =  11.180 ∠ 26.57°'."""
    def one(match):
        value = match[1].rstrip(".")
        return f"\\ang{{{value}}}" if match[2] else f"\\num{{{value}}}"

    text = re.sub(f"({NUMBER.pattern})(°?)", one, text)
    text = re.sub(r"∠ (\S+)", r"\\angle{\1}", text)
    text = text.replace("inf", "\\infty").replace("nan", "\\text{nan}")
    return re.sub(r"\s+", " ", text)


# Unidades que siunitx escribe a su manera (30° va pegado al número; 25 °C, no).
UNIT_MACROS = {"°": "\\degree", "deg": "\\degree", "°C": "\\degreeCelsius", "%": "\\percent",
               "Ω": "\\ohm"}
SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⋅", "0123456789-.")
POWER = re.compile(r"([⁰¹²³⁴⁵⁶⁷⁸⁹⁻½](?:[⁰¹²³⁴⁵⁶⁷⁸⁹⋅]*[⁰¹²³⁴⁵⁶⁷⁸⁹])?)$")


def _unit_char(char: str) -> str:
    """Un carácter de una unidad: \\unit admite letras y órdenes de fórmula, pero no $...$."""
    if char.isascii() and char.isalnum():
        return char
    if char in "µμ":
        return "\\micro "
    if char in UNIT_MACROS:
        return UNIT_MACROS[char] + " "
    if char in MATH_SYMBOLS:
        return MATH_SYMBOLS[char] + " "
    return "\\_" if char == "_" else f"\\text{{{latex_text(char)}}}"


def _unit_symbol(symbol: str) -> str:
    """'m³' → 'm^{3}'; 'µF' → '\\micro F'; vale también lo que siunitx no conoce: 'mH2O_4C'."""
    match = POWER.search(symbol)
    if match:
        power = match[1].replace("½", "0.5").translate(SUPERSCRIPTS)
        power = power if power.lstrip("-").isdigit() else _numbers(power)
        return f"{_unit_symbol(symbol[:match.start()])}^{{{power}}}"
    if symbol in UNIT_MACROS:
        return UNIT_MACROS[symbol]
    if symbol in ("µ", "μ"):   # la micra: en siunitx, \micro es solo un prefijo
        return "\\mu"
    return "".join(_unit_char(char) for char in re.findall("°C|.", symbol))


def unit_latex(label: str) -> str:
    """Una unidad como la escribe la Hoja → lo que va en \\unit: 'kJ/kg·K' → 'kJ/(kg.K)'"""
    # Un punto entre dos unidades las multiplica; entre dos superíndices es un decimal (m⁰⋅⁵).
    label = re.sub("(?<![⁰¹²³⁴⁵⁶⁷⁸⁹])⋅|⋅(?![⁰¹²³⁴⁵⁶⁷⁸⁹])", "·", label)
    top, *bottom = [[_unit_symbol(symbol) for symbol in part.split("·")]
                    for part in label.split("/")]
    below = [symbol for part in bottom for symbol in part]
    text = ".".join(top)
    if below:
        text += f"/({'.'.join(below)})" if len(below) > 1 else f"/{below[0]}"
    return text


def _with_unit(tex: str, unit: str) -> str:
    """Una magnitud que no es un número suelto (una matriz, un complejo) con su unidad detrás."""
    return f"{tex}\\,\\unit{{{unit_latex(unit)}}}" if unit else tex


def _quantity(text: str, unit: str) -> str:
    """Un número (texto) con su unidad: ('10', 'bar') → '\\qty{10}{bar}'"""
    if not NUMBER.fullmatch(text):
        return _with_unit(_numbers(text), unit)   # inf
    return f"\\qty{{{text}}}{{{unit_latex(unit)}}}" if unit else f"\\num{{{text}}}"


def uncertain_latex(found: SimpleNamespace, digits: int = 0) -> str:
    """'(1058 ± 28) W'. El ± va escrito aquí: siunitx, según se configure, pondría 1058(28)."""
    if isinstance(found.value, list):          # una columna: con la unidad detrás, una sola vez
        rows = [f"\\text{{{EMPTY}}}" if x != x else uncertain_latex(SimpleNamespace(value=x, u=u, unit="", written=found.written))
                for x, u in zip(found.value[:LONG_LIST], found.u)]
        cut = [f"\\dots\\text{{ ({len(found.value)})}}"] if len(found.value) > LONG_LIST else []
        return _with_unit(f"\\left[{_separator().join(rows + cut)}\\right]", found.unit)
    text = (f"{number(found.value)} ± {number(found.u)}" if found.written
            else rounded(found.value, found.u, digits))
    match = re.fullmatch(r"\((.*)\)e(-?\d+)", text)   # (1.235 ± 0.012)e6
    value, u = (match[1] if match else text).split(" ± ")
    tex = f"{_numbers(value)} \\pm {_numbers(u)}"
    if match:
        return _with_unit(f"({tex}) \\times 10^{{{match[2]}}}", found.unit)
    return _with_unit(f"({tex})", found.unit) if found.unit else tex


# --- Nombres de variables ---

def _word(text: str, style: str = "\\mathit") -> str:
    """Una letra suelta va en cursiva; una palabra, seguida (\\mathit) para que no parezca un producto."""
    if text in GREEK_LETTERS:
        return GREEK_LETTERS[text]
    if len(text) == 1 and text.isascii() and style == "\\mathit":
        return text
    if text.isascii():
        return f"{style}{{{text.replace('_', chr(92) + '_')}}}"
    return f"\\text{{{latex_text(text)}}}"   # las fuentes de fórmulas no tienen ñ ni tildes


def name_latex(name: str, used: dict | None = None) -> str:
    """Q_dot_in → '\\dot{Q}_{\\mathrm{in}}'; P1 y P_1 → 'P_{1}'; eta_t → '\\eta_{\\mathrm{t}}'

    used: {nombre en LaTeX: nombre en la hoja}. Si dos variables distintas salieran iguales
    (P1 y P_1), la segunda se deja tal como se escribe.
    """
    base, tail = name_parts(name)
    delta, core, digits = re.fullmatch("(Δ?)(.*?)([₀-₉]*)", base).groups()
    subscript = [str(unicodedata.digit(d)) for d in digits]
    subscript = ["".join(subscript)] if digits else []
    glued = re.fullmatch(r"([^\W\d_])(\d\w*)", core)
    if glued:                          # P1, e2s
        core = glued[1]
        subscript.append(glued[2])
    subscript += tail.split(",") if tail else []
    letter = unicodedata.normalize("NFD", core)
    if len(letter) == 2 and letter[1] in ACCENTS:
        tex = f"{ACCENTS[letter[1]]}{{{_word(letter[0])}}}"
    else:
        tex = _word(core) if core else ""
    tex = ("\\Delta " if delta and core else "\\Delta" if delta else "") + tex
    if subscript:
        tex += "_{" + ",".join(s if s.isdigit() else _word(s, "\\mathrm") for s in subscript) + "}"
    if used is not None and used.setdefault(tex, name) != name:
        tex = f"\\text{{{latex_text(name)}}}"
        used[tex] = name
    return tex


# --- Fórmulas ---

# Cuánto «aprieta» cada operación, para saber dónde hacen falta los paréntesis.
COMPARE, ADD, MINUS, TIMES, FRACTION, CALL, ATOM = range(7)

COMPARISONS = {ast.Eq: "=", ast.NotEq: "\\neq", ast.Lt: "<", ast.LtE: "\\leq", ast.Gt: ">",
               ast.GtE: "\\geq"}
FUNCTIONS = {name: f"\\{name}" for name in ("sin", "cos", "tan", "sinh", "cosh", "tanh", "exp",
                                            "ln", "min", "max", "det")}
# log es el logaritmo natural: escrito como «log» se leería como decimal.
FUNCTIONS |= {"log": "\\ln", "log10": "\\log_{10}", "asin": "\\arcsin", "acos": "\\arccos",
              "atan": "\\arctan", "re": "\\operatorname{Re}", "im": "\\operatorname{Im}"}
CONSTANTS = {"pi": "\\pi", "oo": "\\infty", "inf": "\\infty"}
DOT = "\\text{.}"   # con babel en español, un punto suelto en una fórmula sale como coma


def _separator() -> str:
    """Entre datos: con coma decimal, «0,5; 3» y no «0,5, 3»."""
    return ";\\ " if language() == "es" else ",\\ "


def _call_name(node) -> str:
    return node.func.id if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) else ""


def _is_number(node) -> bool:
    """True si es un número escrito, con signo o sin él (también '50', de «50 [%]»)."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        node = node.operand
    if not isinstance(node, ast.Constant) or isinstance(node.value, bool):
        return False
    return isinstance(node.value, (int, float)) or (
        isinstance(node.value, str) and re.fullmatch(r"[-+]?[\d.]+(e[-+]?\d+)?", node.value, re.I) is not None)


def _is_constant(node) -> bool:
    """True si no hay nada que calcular: 10 [bar], [1 2; 3 4], 'texto'."""
    if _call_name(node) in ("unidad", "matrix"):
        return _is_constant(node.args[0])
    if isinstance(node, (ast.List, ast.Tuple)):
        return all(map(_is_constant, node.elts))
    return isinstance(node, ast.Constant) or _is_number(node)


class _Formula:
    """Pasa a LaTeX el árbol de una expresión. Guarda su código y los nombres ya usados."""

    def __init__(self, code: str, used: dict) -> None:
        self.code, self.used = code, used

    def tex(self, node, least: int = COMPARE) -> str:
        """El nodo en LaTeX, entre paréntesis si aprieta menos que `least`."""
        tex, level = self.node(node)
        written = level == ADD and least >= ADD and self.in_parentheses(node)
        return f"\\left({tex}\\right)" if level < least or written else tex

    def in_parentheses(self, node) -> bool:
        """True en el a - b de «(a - b) - c»: no hacen falta, pero el usuario los ha puesto."""
        code = self.code.encode()   # ast cuenta en bytes
        return code[:node.col_offset].rstrip().endswith(b"(") \
            and code[node.end_col_offset:].lstrip().startswith(b")")

    def node(self, node) -> tuple[str, int]:
        if isinstance(node, ast.Constant):
            return self.constant(node)
        if isinstance(node, ast.Name):
            return CONSTANTS.get(node.id) or name_latex(node.id, self.used), ATOM
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            sign = "-" if isinstance(node.op, ast.USub) else "+"
            return sign + self.tex(node.operand, TIMES), MINUS
        if isinstance(node, ast.BinOp):
            return self.operation(node)
        if isinstance(node, ast.Compare):
            parts = [self.tex(node.left, ADD)]
            for op, other in zip(node.ops, node.comparators):
                parts += [COMPARISONS[type(op)], self.tex(other, ADD)]
            return " ".join(parts), COMPARE
        if isinstance(node, ast.Call):
            return self.call(node)
        if isinstance(node, ast.Attribute):
            least = CALL if isinstance(node.value, ast.Call) else ATOM   # aire(...).HR, sin paréntesis
            return f"{self.tex(node.value, least)}{DOT}{_word(node.attr)}", ATOM
        if isinstance(node, ast.Subscript):
            index = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
            return f"{self.tex(node.value, ATOM)}\\left[{self.items(index)}\\right]", ATOM
        if isinstance(node, ast.List):
            return f"\\left[{self.items(node.elts)}\\right]", ATOM
        if isinstance(node, ast.Tuple):
            return f"\\left({self.items(node.elts)}\\right)", ATOM
        raise ValueError(type(node).__name__)   # formula() deja el código tal cual

    def items(self, nodes) -> str:
        return _separator().join(self.tex(node) for node in nodes)

    def constant(self, node) -> tuple[str, int]:
        if isinstance(node.value, str):
            return f"\\text{{{latex_text(node.value.replace('**', '^'))}}}", ATOM
        if isinstance(node.value, bool):
            return f"\\text{{{node.value}}}", ATOM
        written = ast.get_source_segment(self.code, node).replace("_", "").lower()
        imaginary = written.endswith("j")
        tex = f"\\num{{{_tidy(written.rstrip('j'))}}}"
        return (f"{tex}j", TIMES) if imaginary else (tex, CALL if "e" in written else ATOM)

    def operation(self, node) -> tuple[str, int]:
        left, right, op = node.left, node.right, type(node.op)
        if op in (ast.Add, ast.Sub):
            sign = "+" if op is ast.Add else "-"
            return f"{self.tex(left, ADD)} {sign} {self.tex(right, TIMES)}", ADD
        if op in (ast.Mult, ast.MatMult):
            return f"{self.tex(left, MINUS)} \\cdot {self.tex(right, FRACTION)}", TIMES
        if op is ast.Div:
            return f"\\frac{{{self.tex(left)}}}{{{self.tex(right)}}}", FRACTION
        if op is ast.Pow:
            return f"{self.tex(left, ATOM)}^{{{self.tex(right)}}}", CALL
        if op is ast.Mod:
            return f"{self.tex(left, MINUS)} \\bmod {self.tex(right, FRACTION)}", TIMES
        raise ValueError(op.__name__)

    def call(self, node) -> tuple[str, int]:
        name, args = _call_name(node), node.args
        if name == "unidad":
            return self.with_unit(node)
        if name == "matrix":
            rows = [" & ".join(self.tex(e) for e in row.elts) for row in args[0].elts]
            return _matrix(rows, len(args[0].elts[0].elts)), ATOM
        if len(args) == 1 and not node.keywords:
            inner = self.tex(args[0])
            if name == "sqrt":
                return f"\\sqrt{{{inner}}}", ATOM
            if name == "abs":
                return f"\\left|{inner}\\right|", ATOM
            if name == "conj":
                return f"\\overline{{{inner}}}", ATOM
        if name == "log" and len(args) == 2:
            return f"\\log_{{{self.tex(args[1])}}}\\left({self.tex(args[0])}\\right)", CALL
        if name:
            function = FUNCTIONS.get(name) or _word(name, "\\operatorname")
        else:                                       # K.inv()
            function = self.tex(node.func, ATOM)
        named = [f"{_word(k.arg)} = {self.tex(k.value)}" for k in node.keywords]
        inside = _separator().join([self.tex(arg) for arg in args] + named)
        if name in ("seccion", "section", "viga", "beam", "pandeo", "buckling") and len(args) > 1:       # un dato por renglón: en uno solo no caben
            pieces = f"{_separator()}\\\\ &".join([*map(self.tex, args), *([_separator().join(named)] if named else [])])
            inside = f"\\begin{{aligned}}&{pieces}\\end{{aligned}}"
        return f"{function}\\left({inside}\\right)", CALL

    def with_unit(self, node) -> tuple[str, int]:
        """10 [bar] es una magnitud; en (h1 - h2) [kJ/kg] el corchete se deja a la vista."""
        value, unit = _written(node)
        label = unit_label(parse_unit(unit))
        if _is_number(value):
            text = value.value if isinstance(value, ast.Constant) and isinstance(value.value, str) \
                else ast.get_source_segment(self.code, value)
            return _quantity(_tidy(text), label), CALL
        if _is_constant(value):
            return _with_unit(self.tex(value, ATOM), label), CALL
        return f"{self.tex(value, FRACTION)}\\,[\\unit{{{unit_latex(label)}}}]", TIMES


def _written(node) -> tuple:
    """El valor y la unidad de un unidad(...), sin las cuentas que añade replace_units."""
    value, unit = node.args[0], node.args[1].value
    if _call_name(value) == "unidad" and _call_name(value.args[0]) in ARC_FUNCTIONS \
            and value.args[1].value == "rad":
        value = value.args[0]     # atan(1) [deg] pasa por radianes
    if is_fraction(unit) and isinstance(value, ast.BinOp) and isinstance(value.op, ast.Div) \
            and isinstance(value.left, ast.Attribute) and value.left.attr in ("HR", "RH") \
            and isinstance(value.right, ast.Constant):
        value = value.left        # a1.HR [%] se divide entre 100
    return value, unit


def _has_variables(node) -> bool:
    """True si la expresión usa alguna variable (los nombres de función no cuentan)."""
    functions = {id(n.func) for n in ast.walk(node) if isinstance(n, ast.Call)}
    return any(isinstance(n, ast.Name) and id(n) not in functions and n.id not in CONSTANTS
               for n in ast.walk(node))


def _tidy(text: str) -> str:
    """Un número como lo escribe Python → como lo lee siunitx: '.5' → '0.5'; '1.' → '1'"""
    text = text.replace(" ", "").replace("_", "").lower().removeprefix("+")
    text = re.sub(r"^(-?)\.", r"\g<1>0.", text)
    return re.sub(r"\.(?=e|$)", "", text)


def _matrix(rows: list[str], columns: int) -> str:
    return (f"\\left(\\begin{{array}}{{{'c' * columns}}}"
            + " \\\\ ".join(rows) + "\\end{array}\\right)")


def _parse(code: str) -> tuple[ast.expr, str]:
    """El árbol de una expresión de la Hoja con las unidades ya traducidas, y su código."""
    python = raw_strings(matrices(code.strip().replace("^", "**")))
    return ast.parse(python, mode="eval").body, python


def formula(code: str, used: dict | None = None, result_unit: bool = False) -> str:
    """Una expresión de la Hoja tal como se escribió: 'V^2/R' → '\\frac{V^{2}}{R}'

    Llega con las unidades traducidas por replace_units. Con result_unit, la unidad de toda la
    expresión («m*(h1 - h2) [kW]») no se pone: ya la enseña el resultado, que va al lado.
    Lo que no tiene forma en LaTeX (una lista por comprensión...) sale como código.
    """
    try:
        node, python = _parse(code)
        if result_unit and _call_name(node) == "unidad" and _has_variables(node.args[0]):
            node = _written(node)[0]
        return _Formula(python, {} if used is None else used).tex(node)
    except (SyntaxError, ValueError, KeyError, AttributeError):
        return f"\\texttt{{{latex_text(code)}}}"


# --- Resultados ---

def value_latex(value) -> tuple[str, str]:
    """(resultado en LaTeX, aviso si no sale entero), con los números de la Hoja.

    Los resultados propios de un módulo (un estado, los pasos de gauss...) salen como en la
    columna de la Hoja: su título, en una línea.
    """
    if type(value).__module__ == "numpy" and hasattr(value, "tolist"):
        value = value.tolist()
    if is_quantity(value) and getattr(value.magnitude, "ndim", 0):
        value = list(electric(value))
    elif is_quantity(value):
        value = electric(value)
        unit, size = unit_label(value.units), value.magnitude
        if is_matrix(size) or (is_sympy(size) and size.free_symbols):
            return _with_unit(_sympy_latex(size), unit), ""
        if isinstance(size, complex):
            text = format_result(size)
            if "∠" in text and unit:
                return _with_unit(f"\\left({_numbers(text)}\\right)", unit), ""
            return _quantity(text, unit), ""
        return _quantity(number(float(size)), unit), ""
    if isinstance(value, (bool, str)):
        return f"\\text{{{latex_text(str(value))}}}", ""
    if isinstance(value, (int, float, complex)):
        return _numbers(format_result(value).lower()), ""
    if isinstance(value, (list, tuple)):
        parts = [(f"\\text{{{EMPTY}}}", "") if getattr(v, "magnitude", v) != getattr(v, "magnitude", v) else value_latex(v)
                 for v in value[:LONG_LIST]]        # un nan es un dato que falta
        notes = [note for _, note in parts if note]
        if len(value) > LONG_LIST:
            parts.append(("\\dots", ""))
            notes.append(LIST_CUT.format(len(value)))
        left, right = "[]" if isinstance(value, list) else "()"
        inside = _separator().join(tex for tex, _ in parts)
        return f"\\left{left}{inside}\\right{right}", notes[0] if notes else ""
    if isinstance(value, dict):
        parts = [f"{value_latex(k)[0]} = {value_latex(v)[0]}" for k, v in value.items()]
        return f"\\left\\{{{_separator().join(parts)}\\right\\}}", ""
    if is_sympy(value):
        exact, approx = _sympy_latex(value), _approx(value)
        return exact if approx is None else f"{exact} \\approx {_numbers(approx)}", ""
    own = module_latex(value)
    if own is not None:
        return own[0], ""
    text = short_result(value)
    whole = text.removesuffix(" …")
    return f"\\text{{{latex_text(whole, numbers=True)}}}", SUMMARY_ONLY if whole != text else ""


def module_latex(value) -> tuple[str, list[str]] | None:
    """(el resultado en una fórmula, los pasos que van debajo) de un resultado propio de un módulo.

    Lo da la latex_result() de su modules/*_format.py. None si no la tiene: sale solo su título.
    """
    for module in format_modules():
        found = module.latex_result(value) if hasattr(module, "latex_result") else None
        if found is not None:
            return found
    return None


def _sympy_latex(value) -> str:
    """Un resultado de SymPy, con sus decimales en \\num."""
    import sympy as sp

    tex = sp.latex(_round_floats(value), mat_delim="(", mat_str="matrix")
    return re.sub(r"(?<![\d.])\d+\.\d+", lambda match: f"\\num{{{match.group()}}}", tex)


def _is_text(value) -> bool:
    """True si de este resultado solo sale un texto: 'Water · vapor sobrecalentado'."""
    return value_latex(value)[0].startswith("\\text")


# --- La hoja ---

def _width(tex: str) -> int:
    """Más o menos, cuántos caracteres ocupa una fórmula."""
    tex = re.sub(r"\\(?:left|right|text|mathrm|mathit|operatorname|unit|num|qty|frac)\b", "", tex)
    return len(re.sub(r"\\[a-zA-Z]+", "x", re.sub(r"[{}$_^\s]", "", tex)))


def _is_datum(python: str) -> bool:
    """True si la expresión es un valor escrito y no una cuenta: su resultado sería repetirlo."""
    try:
        return _is_constant(_parse(python)[0])
    except (SyntaxError, ValueError):
        return False


def _equation(code: str, used: dict) -> tuple[str, str, bool]:
    """(lado izquierdo, lado derecho, ¿es un dato escrito?) de una línea con «=»."""
    left, right = split_equation(code)
    match = NAME_WITH_UNIT.match(left)
    alone = match is not None and is_unit(match[2])
    if alone:                       # phi [deg] = 30 es phi = 30 [deg]
        left = match[1]
        if re.fullmatch(r"[-+]?[\d.]+(?:[eE][-+]?\d+)?", right):
            right = f"{right} [{match[2]}]"
    whole = left.isidentifier()
    python = replace_units(right, whole=whole)
    return (formula(replace_units(left, whole=False), used), formula(python, used, result_unit=whole),
            whole and _is_datum(python))


def _row(result: LineResult, used: dict) -> tuple[str, list[str], str]:
    """Una línea de la hoja: (lado izquierdo, lo que va detrás, aviso si no sale entero)."""
    code, value = result.code, result.value
    if result.kind == "guess":
        name, _ = GUESS.match(code).groups()
        return name_latex(name, used), [f"\\approx {value_latex(value)[0]}"
                                        f"\\quad\\text{{({latex_text(tr('valor inicial'))})}}"], ""
    if result.kind == "limits":
        return "", [formula(replace_units(code, whole=False), used)], ""
    if has_plus_minus(code):        # V = 230 ± 2 [V]
        return name_latex(result.target, used), [f"= {uncertain_latex(result.uncertainty)}"], ""

    sides = split_equation(code)
    if sides is None:
        python = replace_units(code)
        left, parts, datum = "", [formula(python, used, result_unit=True)], _is_datum(python)
    else:
        left, right, datum = _equation(code, used)
        parts = [f"= {right}"]
    if result.kind == "solved":     # el valor sale en la tabla de la solución
        return left, parts, ""

    found = result.uncertainty
    if found is not None and found.u is not None:
        shown, note = uncertain_latex(found), ""
    else:
        shown, note = value_latex(value)
    if shown == parts[0].removeprefix("= ") or (
            datum and not (sides and NAME_WITH_UNIT.match(sides[0]))):
        return left, parts, ""      # P = 10 bar, y no P = 10 bar = 10 bar
    if sides is not None and result.note:                        # despejada
        parts.append(f"\\Rightarrow {name_latex(result.target, used)} = {shown}")
    else:
        sign = "\\to" if _is_text(value) or getattr(value, "stat", None) == "fit" or getattr(value, "stress", None) else "="
        if _is_text(value) and _width(shown) > LONG_TEXT:   # en varios renglones
            shown = shown.replace("\\text{", "\\parbox[t]{0.75\\linewidth}{\\raggedright ", 1)
        parts.append(f"{sign} {shown}")
    return left, parts, note


def _with_names(result: LineResult, used: dict) -> LineResult:
    """Un ajuste con los nombres de sus dos columnas, para su ecuación: ajuste_lineal(I, V) → I y V."""
    try:
        node, python = _parse(replace_units((split_equation(result.code) or ("", result.code))[1]))
        calls = [n for n in ast.walk(node) if isinstance(n, ast.Call) and FIT_CALL.match(f"{_call_name(n)}(")]
        given = calls[0].args[1 if _call_name(calls[0]) in ("ajuste", "fit", "fit_curve") else 0:][:2]
        given += [k.value for name in ("x", "y")[len(given):] for k in calls[0].keywords if k.arg == name]
        if len(given) < 2 or not all(_has_variables(n) for n in given):
            return result          # ajuste_lineal([1 2; 3 4]): x e y
        x, y = (_Formula(python, used).tex(n) for n in given)
        if not isinstance(given[0], (ast.Name, ast.Attribute)):
            x = f"\\left({x}\\right)"
    except (SyntaxError, ValueError, KeyError, AttributeError, IndexError):
        return result
    return result._replace(value=SimpleNamespace(**vars(result.value) | {"names": (x, y)}))


def _remarks(result: LineResult) -> list[str]:
    """Los avisos de una línea, que también tienen que verse en el documento."""
    remarks = [tr("Aviso: {}", result.warning)] if result.warning else []
    if result.kind == "limits" and result.note and not result.note.startswith("✓"):
        remarks.append(tr("Aviso: {}", result.note.removeprefix("✗ ")))
    if getattr(result.value, "stat", None) == "fit" and result.value.skipped:
        remarks.append(tr("Aviso: {}", tr("Filas sin usar, porque les falta x o y: {}", result.value.skipped)))
    if result.kind is None and result.note and " · " in result.note:   # tiene más soluciones
        remarks.append(tr("Nota: {}", result.note))
    return remarks


def table_tex(head: list[str], rows: list[list[str]], align: str, title: str = "") -> str:
    """Una tabla, partida cada TABLE_ROWS filas y encogida si no cabe a lo ancho."""
    tables = []
    top = [f"{title}\\\\*[\\smallskipamount]"] if title else []   # el * no deja que se separen
    for start in range(0, len(rows), TABLE_ROWS):
        lines = [" & ".join(row) + " \\\\" for row in rows[start:start + TABLE_ROWS]]
        tables.append("\n".join([
            "\\begin{center}", *top,
            "\\resizebox{\\ifdim\\width>\\linewidth\\linewidth\\else\\width\\fi}{!}{%",
            f"\\begin{{tabular}}{{{align}}}", "\\toprule", " & ".join(head) + " \\\\", "\\midrule",
            *lines, "\\bottomrule", "\\end{tabular}}", "\\end{center}"]))
    return "\n\n".join(tables)


def _sweep_latex(table: SimpleNamespace, used: dict) -> str:
    """La tabla de un barrido(...), con los puntos que no tienen solución."""
    def cell(x):
        return "\\textemdash{}" if x is None else f"${_numbers(number(x))}$"

    head = [f"${formula(c.label, used)}$" + (f" [\\unit{{{unit_latex(c.unit)}}}]" if c.unit else "")
            for c in table.columns]
    rows = [[cell(v) for v in row] for row in zip(*(c.values for c in table.columns))]
    text = table_tex(head, rows, "r" * len(head))
    if table.failed:
        missing = SWEEP_FAILED.format(len(table.failed), len(rows)).removeprefix("⚠ ")
        text += f"\n\n\\noindent {latex_text(missing)}"
        for point, reason in table.failed:
            reason = latex_text(str(reason), numbers=True)
            text += f"\\\\\n{head[0].split(' [')[0]} $= {value_latex(point)[0]}$: {reason}"
    return text


def _data_latex(table: SimpleNamespace, used: dict) -> str:
    """La tabla de tabla_datos(...): el ± va escrito, y los números, con siunitx."""
    def title(column):
        try:
            name = f"${formula(column.name, used)}$"
        except (SyntaxError, ValueError):      # un nombre puesto a mano: «columna 1»
            name = latex_text(column.name)
        return name + (f" [\\unit{{{unit_latex(column.unit)}}}]" if column.unit else "")

    def cell(column, n):
        x = column.values[n]
        if x != x:
            return "\\textemdash{}"
        if column.u is None:
            return f"${_numbers(number(x))}$"
        return f"${uncertain_latex(SimpleNamespace(value=x, u=column.u[n], unit='', written=False), table.digits)}$"

    rows = [[cell(column, n) for column in table.columns] for n in range(table.rows)]
    return table_tex([title(column) for column in table.columns], rows, "r" * len(table.columns))


def _solution_latex(report: SimpleNamespace, used: dict) -> str:
    """La tabla con la solución de Ctrl+R."""
    rows = []
    for name, value in report.values.items():
        found = report.uncertainties.get(name)
        if found is not None and found.u is not None:
            shown, note = uncertain_latex(found), ""
        else:
            shown, note = value_latex(value)
        comment = f"% {name}: {note}\n" if note else ""
        rows.append([f"{comment}${name_latex(name, used)}$", f"${shown}$"])
    head = [latex_text(tr("variable")), latex_text(tr("valor"))]
    return table_tex(head, rows, "ll", title=latex_text(tr("Solución del sistema")))


def solve_if_needed(text: str, solve: bool = False) -> tuple[list[LineResult], SimpleNamespace | None]:
    """Los resultados de la hoja y el informe de Ctrl+R, si hace falta (o si se pide).

    ValueError si está vacía, si no se puede resolver o si alguna línea tiene un error: un
    documento al que le falta un resultado podría pasar por completo.
    """
    results, _ = evaluate_sheet(text)
    if not any(result.code or result.comment for result in results):
        raise ValueError(EMPTY_SHEET)
    report = None
    if solve or any(result.kind == "system" for result in results):
        try:
            results, _, report = solve_sheet(text)
        except ValueError as error:
            raise ValueError(f"{WITH_ERRORS}\n  {error}") from None
    errors = [tr("línea {}: {}", n, r.error) for n, r in enumerate(results, 1) if r.error is not None]
    if errors:
        raise ValueError("\n  ".join([WITH_ERRORS, *errors]))
    return results, report


def sheet_latex(results: list[LineResult], report: SimpleNamespace | None, stem: str) -> tuple[str, list]:
    """El cuerpo del .tex y sus gráficas: [(nombre del archivo, gráfica)].

    Las fórmulas seguidas van en un mismo align*, alineadas por el «=»; un comentario, una
    gráfica o una línea en blanco lo cierran.
    """
    used: dict = {}
    blocks, rows, plots = [], [], []    # rows: las filas del align* que está abierto

    def close():
        if rows:
            blocks.append("\n".join(["\\begin{align*}", *_joined(rows), "\\end{align*}"]))
            rows.clear()

    def paragraph(text):
        close()
        blocks.append(f"\\noindent {text}")

    def picture(plot, code):
        close()
        name = f"{plot_stem(stem)}-{len(plots) + 1}.pdf"
        plots.append((name, plot))
        blocks.append(f"% {code}\n\\begin{{center}}\n\\includegraphics{{{name}}}\n\\end{{center}}")

    for result in results:
        comment = latex_text(result.comment)
        if not result.code:
            if comment:
                paragraph(comment)
            else:
                close()
            continue
        table = getattr(result.value, "stat", None) == "data_table"
        if is_plot(result.value) or is_sweep_table(result.value) or table:
            if comment:
                paragraph(comment)
            close()
            if table:
                blocks.append(f"% {result.code}\n{_data_latex(result.value, used)}")
            elif is_sweep_table(result.value):
                blocks.append(f"% {result.code}\n{_sweep_latex(result.value, used)}")
                picture(result.value.plot, result.code)
            else:
                picture(result.value, result.code)
            continue
        if getattr(result.value, "stat", None) == "fit":
            result = _with_names(result, used)
        left, parts, note = _row(result, used)
        width = _width(left + "".join(parts))
        if comment and width + len(result.comment) > WIDE:
            paragraph(comment)
        elif comment:
            parts[-1] += f"\\qquad\\text{{{comment}}}"
        if width > WIDE and len(parts) > 1:     # el resultado, debajo de la fórmula
            lines = [f"{left} &{parts[0]}", *(f"&{part}" for part in parts[1:])]
        else:
            lines = [f"{left} &{' '.join(parts)}"]
        rows.append((f"% {result.code}: {note}\n" if note else "") + " \\\\\n".join(lines).strip())
        own = module_latex(result.value)
        if own is not None and own[1]:          # los pasos, debajo
            close()
            blocks.extend(own[1])
        for remark in _remarks(result):
            paragraph(latex_text(remark, numbers=True))
    close()
    if report is not None:
        blocks.append(_solution_latex(report, used))
    body = ""
    for block in blocks:     # sin línea en blanco delante: con ella, align* deja un hueco
        body += ("\n" if block.startswith("\\begin{align*}") else "\n\n") + block
    return body.strip() + "\n", plots


def _joined(rows: list[str]) -> list[str]:
    return [row + " \\\\" for row in rows[:-1]] + rows[-1:]


# --- Archivos ---

PACKAGES = "\\usepackage{amsmath, booktabs, graphicx, siunitx}"

SPANISH_BABEL = "spanish, es-noshorthands"

DOCUMENT = r"""\documentclass[11pt, a4paper]{article}
\usepackage{iftex}
\ifpdftex\usepackage[T1]{fontenc}\fi
\usepackage{lmodern}
\usepackage[<babel>]{babel}
\usepackage[margin=2.5cm]{geometry}
\usepackage[fleqn]{amsmath}
\usepackage{booktabs, graphicx, siunitx}
\sisetup{output-decimal-marker={<decimal>}}
\setlength{\parskip}{\medskipamount}

\begin{document}
\allowdisplaybreaks

<body>
\end{document}
"""


def plot_stem(stem: str) -> str:
    """El nombre de las gráficas, sin lo que \\includegraphics no admite (%, #, ~...)."""
    return re.sub(r"[^\w .()+=@,-]", "-", unicodedata.normalize("NFC", stem))


def _packages(body: str) -> str:
    """Lo que necesita el preámbulo: tikz, solo si hay una sección dibujada."""
    return PACKAGES.replace("siunitx", "siunitx, tikz") if "\\begin{tikzpicture}" in body else PACKAGES


def _strength_style(body: str) -> str:
    """Con una viga: el paquete de macros de Resistencia de Materiales, solo si está instalado o junto al .tex."""
    return "\\IfFileExists{resistencia_macros.sty}{\\usepackage{resistencia_macros}}{}" if "\\ley[" in body else ""


def _heading(source: str) -> str:
    return "% " + tr("Generado por Sextant {} a partir de {}", __version__, source) + "\n"


def _instructions(stem: str, packages: str = PACKAGES, style: str = "") -> str:
    """El comentario del principio de un fragmento: qué necesita el documento que lo incluye."""
    lines = [
        tr("Para incluirlo en tu documento:"),
        f"    \\input{{{stem}}}",
        tr("Tu preámbulo necesita (siunitx, de 2021 o posterior):"),
        "    \\usepackage[T1]{fontenc}   " + tr("solo con pdflatex"),
        f"    {packages}",
        *([tr("Opcional, para dibujar la viga y sus diagramas con las macros de resistencia_macros.sty:"), f"    {style}"] if style else []),
        tr("El separador decimal es el de tu documento. Para fijar la coma o el punto:"),
        "    \\sisetup{output-decimal-marker={,}}",
        "    \\sisetup{output-decimal-marker={.}}",
        tr("Si este archivo y sus gráficas están en una subcarpeta, por ejemplo «hojas», pon en el "
           "preámbulo dónde están las gráficas (la barra del final hace falta):"),
        f"    \\graphicspath{{{{{tr('hojas')}/}}}}",
        f"    \\input{{{tr('hojas')}/{stem}}}",
    ]
    return "".join(f"% {line}\n" for line in lines)


def prepare_export(text: str, path: str | Path, document: bool = False, solve: bool = False,
                   source: str = "") -> SimpleNamespace:
    """Calcula la hoja y prepara su .tex, sin escribir nada.

    Devuelve path, tex, plots [(ruta, gráfica)], solved (si se ha resuelto con Ctrl+R) y
    existing (los archivos, el .tex o las gráficas, que ya existen y se sobrescribirían).
    """
    path = Path(path).expanduser()
    if path.suffix.lower() != ".tex":
        path = path.with_name(path.name + ".tex")
    results, report = solve_if_needed(text, solve)
    body, plots = sheet_latex(results, report, path.stem)
    heading = _heading(source or tr("una hoja sin guardar"))
    if document:
        spanish = language() == "es"
        tex = heading + (DOCUMENT.replace("<babel>", SPANISH_BABEL if spanish else "english")
                         .replace("<decimal>", "," if spanish else ".").replace("<body>", body))
        if _packages(body) != PACKAGES:
            tex = tex.replace("\\usepackage{booktabs, graphicx, siunitx}", "\\usepackage{booktabs, graphicx, siunitx, tikz}")
        if style := _strength_style(body):
            tex = tex.replace("\\sisetup{output", f"{style}\n\\sisetup{{output", 1)
    else:
        tex = f"{heading}{_instructions(path.stem, _packages(body), _strength_style(body))}\n\\par\\begingroup\\allowdisplaybreaks\n{body}\\endgroup\n"
    export = SimpleNamespace(path=path, tex=tex, solved=report is not None,
                             plots=[(path.with_name(name), plot) for name, plot in plots])
    export.existing = _existing(export)
    return export


def _existing(export: SimpleNamespace) -> list[Path]:
    return [path for path in (export.path, *(path for path, _ in export.plots)) if path.exists()]


def write_export(export: SimpleNamespace, overwrite: bool = False) -> None:
    """Escribe las gráficas y el .tex. Si algo ya existe y no se ha dado permiso, no escribe nada."""
    from sextant.modules.plot import export as export_plot

    existing = _existing(export)
    if existing and not overwrite:
        raise FileExistsError(EXISTING.format(", ".join(map(str, existing))))
    export.path.parent.mkdir(parents=True, exist_ok=True)
    for path, plot in export.plots:
        export_plot(plot, str(path))
    export.path.write_text(export.tex, encoding="utf-8")


def exported_text(export: SimpleNamespace) -> str:
    """'Exportada a ciclo.tex, con ciclo-1.pdf': lo que dicen la Hoja y la CLI al terminar."""
    names = ", ".join(path.name for path, _ in export.plots)
    text = tr("Exportada a {}, con {}", export.path, names) if names else tr("Exportada a {}", export.path)
    return f"{text} {tr('(resuelta antes con Ctrl+R)')}" if export.solved else text
