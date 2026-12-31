"""Una carpeta de hojas en un solo sextant.tex, para citar sus valores: `sextant informe hojas/`.

En el documento, \\sx{P} escribe el valor de P; \\sxtabla{t1}, una tabla, y \\sxgrafica{g1}, una gráfica.

- sheet_block: lo que se puede citar de una hoja, en LaTeX, y las gráficas que hay que guardar.
- read_report: el sextant.tex que ya hay, con un bloque por hoja.
- check_folder: qué hojas han cambiado, sin escribir nada.
- export_folder: exporta solo las que han cambiado.

Una hoja ha cambiado si es distinta su huella: la de su texto y los CSV que lee. Las fechas no
sirven, porque git o una carpeta sincronizada las cambian solas.
"""

import contextlib
import hashlib
import os
import re
import tempfile
import unicodedata
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from sextant import __version__
from sextant.config import decimal_mark, uncertainty_digits
from sextant.format import electric, is_matrix, is_plot, is_quantity, is_sweep_table, is_sympy, number, short_result, unit_label
from sextant.i18n import language, tr
from sextant.latex import (
    _data_latex, _numbers, _quantity, _sweep_latex, _with_names, module_latex, plot_stem, solve_if_needed, uncertain_latex,
    unit_latex, value_latex,
)
from sextant.modules.sections import catalog_path
from sextant.report_tex import macros, message
from sextant.sheet import evaluate_sheet, read_sheet, split_comment
from sextant.uncertainty import uncertain_text

REPORT = "sextant.tex"
SEAL = "%% sextant: "                      # la huella de todo lo demás: así se sabe si se ha tocado a mano
START, HASH, SETTINGS, IMAGE, END = "%% sheet: ", "%% hash: ", "%% settings: ", "%% image: ", "%% end"
FILE_OPTION = re.compile(r"file\s*=\s*'([^']*)'")
DATA_FILES = (".csv", ".txt", ".dat", ".tsv")
IMAGE_FILES = (".pdf", ".svg", ".png")
WORDS = re.compile(r"[^\W\d]\w*")
NAMED = re.compile(r"\s*([^\W\d]\w*)\s*=(?!=)")
REPEATED = tr("«{}» es una tabla o una gráfica, y se llaman igual las líneas {} y {}: cambia uno de los dos nombres")


# --- Lo que se puede citar de una hoja ---

def _plain(value) -> tuple[int | float | complex | None, str]:
    """(número, unidad) de un resultado; (None, '') si no es un número suelto."""
    unit = ""
    if is_quantity(value):
        if getattr(value.magnitude, "ndim", 0):
            return None, ""
        value = electric(value)
        value, unit = value.magnitude, unit_label(value.units)
    if type(value).__module__ == "numpy" and getattr(value, "ndim", 1) == 0:
        value = value.item()
    if is_matrix(value):
        return None, ""
    if is_sympy(value):
        try:
            value = complex(value)
        except (TypeError, ValueError):       # le quedan letras: x**2
            return None, ""
        value = value if value.imag else value.real
    if isinstance(value, bool) or not isinstance(value, (int, float, complex)) or value != value:
        return None, ""
    return value, unit


def _uncertain_fields(found: SimpleNamespace) -> dict[str, str]:
    """Un valor con su ±, tal como lo enseña la Hoja y con 1 y 2 cifras: all, value, u, all1, value1..."""
    fields = {}
    for digits, name in ((0, ""), (1, "1"), (2, "2")):
        shown = SimpleNamespace(value=found.value, u=found.u, unit=found.unit, written=found.written and not digits)
        fields[f"all{name}"] = uncertain_latex(shown, digits)
        shown.unit = ""
        tex = uncertain_latex(shown, digits)
        power = re.fullmatch(r"\((.*)\)( \\times 10\^\{-?\d+\})", tex)      # (1.235 ± 0.012) × 10⁶
        value, u = (power[1] if power else tex).split(" \\pm ")
        fields[f"value{name}"], fields[f"u{name}"] = (part + (power[2] if power else "") for part in (value, u))
    return fields


def _number_fields(value, found) -> dict[str, str] | None:
    """Los trozos de un número que \\sx puede escribir; None si no es un número suelto."""
    if found is not None and found.u is not None:
        if isinstance(found.value, list):
            return None
        fields, unit, text = _uncertain_fields(found), found.unit, uncertain_text(found, written=found.written)
    else:
        x, unit = _plain(value)
        if x is None:
            return None
        if isinstance(x, complex) or abs(x) == float("inf"):
            fields, text = {"all": value_latex(value)[0], "value": value_latex(x)[0]}, short_result(value)
        else:
            shown = number(x)
            fields = {"all": _quantity(shown, unit), "value": _numbers(shown), "raw": f"{x:.12g}"}
            text = f"{shown} {unit}".rstrip()
    if unit:
        fields["unit"] = unit_latex(unit)
    return fields | {"text": _bookmark(text)}


def _bookmark(text: str) -> str:
    """El valor en texto, para el índice del PDF (hyperref)."""
    if language() == "es":
        text = re.sub(r"(?<=\d)\.(?=\d)", ",", text)
    return "".join(c if c.isascii() and (c.isalnum() or c in " .,()+-/=") else f"\\unichar{{{ord(c)}}}" for c in text)


def _loose(table: str) -> str:
    """Una tabla sin su \\begin{center}: el entorno lo pone quien la cita."""
    return table.replace("\\begin{center}\n", "").replace("\n\\end{center}", "")


def _fields(result, used: dict) -> tuple[dict[str, str], object]:
    """({trozo: LaTeX}, la gráfica o None) de una línea con nombre."""
    value, name = result.value, result.target
    stat = getattr(value, "stat", None)
    if is_plot(value):
        return {"why": message(tr("es una gráfica: usa {}", tr("\\sxgrafica")))}, value
    if is_sweep_table(value):
        return {"why": message(tr("es una tabla: usa {}", tr("\\sxtabla"))), "table": _loose(_sweep_latex(value, used))}, value.plot
    if stat == "data_table":
        return {"why": message(tr("es una tabla: usa {}", tr("\\sxtabla"))), "table": _loose(_data_latex(value, used))}, None
    if stat == "fit":
        equation, blocks = module_latex(_with_names(result, used).value)
        why = tr("es un ajuste: usa {} o {}, o guarda antes un parámetro en la hoja, como m = {}.m",
                 tr("\\sxtabla"), tr("\\sx[ecuacion]"), name)
        return {"why": message(why), "table": _loose(blocks[0]), "equation": equation}, None
    found = _number_fields(value, result.uncertainty)
    if found is None:
        found = {"why": message(tr("no es un número suelto. Guarda antes en la hoja lo que quieras citar, como h1 = {}.h o V1 = {}[0]",
                                   name, name))}
    return found, None


def sheet_block(text: str, stem: str) -> tuple[str, list[tuple], list[str]]:
    """Una hoja en LaTeX: (sus piezas, [(archivo, gráfica, tamaño)], los avisos de sus líneas)."""
    try:
        results, report = solve_if_needed(text)
    except ValueError:
        _check_repeated(text)      # g = plot(...) dos veces sería una ecuación, con un error que no se entiende
        raise
    named = [(n, r) for n, r in enumerate(results, 1)
             if r.target and r.kind not in ("guess", "limits") and r.value is not None]
    if report is not None:                       # lo que ha hallado Ctrl+R sin despejarlo en ninguna línea
        known = {r.target for _, r in named}
        blank = results[0]._replace(code="", comment="", note=None, warning=None, kind=None, error=None)
        named += [(0, blank._replace(target=name, value=value, uncertainty=report.uncertainties.get(name)))
                  for name, value in report.values.items() if name not in known]
    used: dict = {}
    pieces, plots, warnings = {}, [], []
    for n, result in named:
        name = result.target
        fields, plot = _fields(result, used)
        before = pieces.get(name)
        if before and (plot or before[2] or "table" in fields or "table" in before[1]):
            raise ValueError(REPEATED.format(name, before[0], n))
        if plot is not None:
            file = f"{plot_stem(stem)}-{name}.pdf"
            size = FILE_OPTION.search(result.code)
            plots.append((file, plot, _size(size[1]) if size else ""))
            fields["plot"] = file
        pieces[name] = (n, fields, plot)
        if result.warning:
            warnings.append(tr("línea {}: {}", n, result.warning))
    written = {word: unicodedata.normalize("NFKC", word) for line in text.splitlines() for word in WORDS.findall(split_comment(line)[0])}
    lines = []
    for name, (_, fields, _) in pieces.items():
        # Python guarda µ (micro) como μ (mu): vale tal como está escrito en la hoja.
        for alias in [name, *(word for word, own in written.items() if own == name and word != name)]:
            lines += [f"\\SextantSet{{{alias}}}{{{field}}}{{{tex}}}" for field, tex in fields.items()]
    return "\n".join(lines), plots, warnings


def _check_repeated(text: str) -> None:
    """ValueError si dos líneas tienen el mismo nombre y una es una tabla o una gráfica."""
    seen = {}
    for n, result in enumerate(evaluate_sheet(text)[0], 1):
        match = NAMED.match(result.code)
        if match is None:
            continue
        value = result.value
        piece = is_plot(value) or is_sweep_table(value) or getattr(value, "stat", None) in ("fit", "data_table")
        if match[1] in seen and (piece or seen[match[1]][1]):
            raise ValueError(REPEATED.format(match[1], seen[match[1]][0], n))
        seen[match[1]] = (n, piece)


def _size(file: str) -> str:
    """'g.pdf 12x6 coma' → ' 12x6 coma'; también las opciones solas, sin archivo"""
    from sextant.modules.plot import FILE_AND_OPTIONS, ONLY_OPTIONS

    if ONLY_OPTIONS.fullmatch(file):
        return f" {file.strip()}"
    match = FILE_AND_OPTIONS.match(file.strip())
    return match[2] if match else ""


# --- Huellas ---

def _hash(data: str | bytes) -> str:
    return hashlib.sha256(data.encode("utf-8") if isinstance(data, str) else data).hexdigest()[:16]


def _settings() -> str:
    """Lo que cambia los números sin cambiar la hoja."""
    return f"{__version__} {language()} {uncertainty_digits()} {decimal_mark()}"


def _data_paths(text: str) -> list[str]:
    """Los archivos que nombra la hoja entre comillas: los datos que lee."""
    names = [name for line in text.splitlines() for name in re.findall("'([^']*)'", split_comment(line)[0])]
    return [name for name in dict.fromkeys(names) if name.lower().endswith(DATA_FILES)]


def _base(text: str, folder: Path) -> Path:
    """Desde dónde se leen los datos de una hoja: desde donde estás, como en la Hoja, o desde su carpeta."""
    names = [Path(name).expanduser() for name in _data_paths(text)]
    missing = [name for name in names if not name.is_file()]
    return folder if any((folder / name).is_file() for name in missing) else Path.cwd()


def _fingerprint(text: str, folder: Path) -> str:
    base = _base(text, folder)
    parts = [text]
    for name in _data_paths(text):
        path = base / Path(name).expanduser()
        parts.append(f"{name} {_hash(path.read_bytes()) if path.is_file() else ''}")
    if re.search(r"\b(perfil|profile)\s*\(", text) and (path := catalog_path()):       # tu CSV de perfiles
        parts.append(_hash(path.read_bytes()))
    return _hash("\n".join(parts))


# --- El archivo ---

def _seal(lines: list[str]) -> str:
    return _hash("\n".join(line for line in lines if not line.startswith(SEAL)))


def read_report(path: Path) -> SimpleNamespace:
    """El sextant.tex que ya hay: blocks {hoja: bloque}, exists y touched (se ha cambiado a mano, o no es de Sextant)."""
    if not path.exists():
        return SimpleNamespace(blocks={}, exists=False, touched=False, text="")
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    seal = next((line.removeprefix(SEAL) for line in lines if line.startswith(SEAL)), None)
    blocks, block = {}, None
    for line in lines:
        if line.startswith(START):
            block = SimpleNamespace(file=line.removeprefix(START), hash="", settings="", images={}, lines=[])
        if block is None:
            continue
        block.lines.append(line)
        if line.startswith(HASH):
            block.hash = line.removeprefix(HASH)
        elif line.startswith(SETTINGS):
            block.settings = line.removeprefix(SETTINGS)
        elif line.startswith(IMAGE):
            image, _, own = line.removeprefix(IMAGE).rpartition(" ")
            block.images[image] = own
        elif line == END:
            blocks[block.file] = block
            block = None
    return SimpleNamespace(blocks=blocks, exists=True, touched=seal != _seal(lines), text=text)


def _write(path: Path, blocks: dict, before: str) -> None:
    """Escribe sextant.tex, si cambia, de una vez: nunca queda a medias."""
    lines = ["% " + tr("Generado por Sextant {}. No lo cambies a mano: cambia la hoja y vuelve a exportar", __version__),
             "% " + tr("En el preámbulo, después de tus paquetes: {}", "\\input{" + path.parent.name + "/sextant}"),
             *macros().splitlines()]
    for name in sorted(blocks):
        lines += ["", *blocks[name].lines]
    lines.insert(2, SEAL + _seal(lines))
    text = "\n".join(lines) + "\n"
    if text == before:
        return
    new = path.with_name(path.name + ".new")
    new.write_text(text, encoding="utf-8", newline="\n")
    os.replace(new, path)


def _sheets(folder: Path) -> list[Path]:
    """Las hojas de la carpeta, sin las de sus subcarpetas."""
    if not folder.is_dir():
        raise ValueError(tr("No existe la carpeta {}", folder))
    paths = sorted(path for path in folder.iterdir()
                   if path.suffix == ".sx" and path.is_file() and not path.name.startswith("."))
    if not paths:
        raise ValueError(tr("No hay ninguna hoja .sx en {}", folder))
    return paths


def _name(path: Path) -> str:
    return unicodedata.normalize("NFC", path.name)      # macOS puede separar las tildes


def _why_changed(path: Path, block, folder: Path) -> str:
    """Por qué hay que exportar una hoja; '' si sigue igual."""
    if block is None:
        return tr("sin exportar")
    try:
        if block.hash != _fingerprint(read_sheet(path)[0], folder):
            return tr("ha cambiado")
    except (OSError, ValueError):
        return tr("no se puede leer")
    if block.settings != _settings():
        return tr("se exportó con otra versión, otro idioma, otras cifras u otro separador decimal")
    for image, own in block.images.items():
        file = folder / image
        if not file.is_file():
            return tr("falta {}", image)
        if _hash(file.read_bytes()) != own:
            return tr("{} no es la que se exportó", image)
    return ""


def check_folder(folder: str | Path) -> list[tuple[str, str]]:
    """[(hoja, por qué)] de lo que no está al día. No escribe nada, ni calcula las hojas."""
    folder = Path(folder).expanduser()
    paths, report = _sheets(folder), read_report(folder / REPORT)
    if report.touched:
        return [(REPORT, tr("se ha cambiado a mano"))]
    changed = [(_name(path), why) for path in paths if (why := _why_changed(path, report.blocks.get(_name(path)), folder))]
    names = {_name(path) for path in paths}
    return changed + [(name, tr("ya no está en la carpeta")) for name in report.blocks if name not in names]


def export_folder(folder: str | Path, force: bool = False) -> SimpleNamespace:
    """Exporta las hojas que han cambiado: path, done, same, removed, errors y warnings.

    Una hoja con errores no se exporta: se queda lo que había de ella. Con force, se exportan todas y se
    sobrescribe lo que no es de Sextant o se ha tocado a mano. FileExistsError si hace falta.
    """
    folder = Path(folder).expanduser()
    paths, path = _sheets(folder), folder / REPORT
    report = read_report(path)
    if report.touched and not force:
        raise FileExistsError(tr("{} no es de Sextant o se ha cambiado a mano, y se perdería lo que tiene", path))
    names = {_name(sheet) for sheet in paths}
    blocks = {name: block for name, block in report.blocks.items() if name in names}
    found = SimpleNamespace(path=path, done=[], same=[], errors=[], warnings=[],
                            removed=[name for name in report.blocks if name not in names])
    for sheet in paths:
        name = _name(sheet)
        if not force and not _why_changed(sheet, blocks.get(name), folder):
            found.same.append(name)
            continue
        try:
            blocks[name], warnings = _export_sheet(sheet, folder, blocks, force)
        except (OSError, ValueError) as error:
            found.errors.append((name, str(error)))
            continue
        found.done.append(name)
        found.warnings += [(name, warning) for warning in warnings]
    if blocks or report.exists:
        _write(path, blocks, report.text)
    return found


def _export_sheet(sheet: Path, folder: Path, blocks: dict, force: bool) -> tuple[SimpleNamespace, list[str]]:
    """Calcula una hoja y guarda sus gráficas: (su bloque, los avisos)."""
    from sextant.modules.plot import export

    name = _name(sheet)
    stem = name.removesuffix(".sx")
    if re.search(r"[\\{}%#^~]", stem) or stem != " ".join(stem.split()):
        raise ValueError(tr("LaTeX no admite ese nombre de archivo: quítale los símbolos y los espacios de más"))
    text = read_sheet(sheet)[0]
    own, base = _fingerprint(text, folder), _base(text, folder)
    old = blocks[name].images if name in blocks else {}
    with contextlib.chdir(base):
        body, plots, warnings = sheet_block(text, stem)
    others = {image.casefold(): block.file for block in blocks.values() if block.file != name for image in block.images}
    images = {}
    with tempfile.TemporaryDirectory() as temporary:
        for file, plot, size in plots:       # primero todas: si una falla, no se ha cambiado nada
            if file.casefold() in others:
                raise ValueError(tr("su gráfica {} se llama igual que otra de {}: cambia el nombre de una hoja", file, others[file.casefold()]))
            if (folder / file).exists() and file not in old and not force:
                raise ValueError(tr("ya existe {}, que no es de esta hoja. Bórralo o usa --force", file))
            if file in images or any(file.casefold() == image.casefold() for image in images):
                raise ValueError(tr("dos gráficas se llaman igual: {}", file))
            export(plot, f"{Path(temporary) / 'g.pdf'}{size}")
            images[file] = (Path(temporary) / "g.pdf").read_bytes()
    for file, data in images.items():
        (folder / file).write_bytes(data)
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [START + name, "% " + tr("Sale de {}, exportada el {}", name, now), HASH + own, SETTINGS + _settings(),
             *(f"{IMAGE}{file} {_hash(data)}" for file, data in images.items()),
             *("% " + tr("Aviso: {}", " ".join(warning.split())) for warning in warnings),
             f"\\SextantSheet{{{stem}}}", *body.splitlines(), END]
    return SimpleNamespace(file=name, lines=lines, images={file: _hash(data) for file, data in images.items()}), warnings
