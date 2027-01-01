"""Línea de comandos: `sextant` abre la TUI y `sextant calc "<expr>"` responde al momento."""

import sys

import typer
from rich.console import Console
from rich.markup import escape
from typer.core import TyperGroup

from sextant import SIGNATURE
from sextant.i18n import LANGUAGES, tr


class SheetGroup(TyperGroup):
    """`sextant archivo.sx` es lo mismo que `sextant hoja archivo.sx`, con un .sxc, `sextant circuitos`, y con
    un .sxe, `sextant estructuras`."""

    def parse_args(self, ctx, args):
        # El archivo va al final, también con opciones delante: sextant --theme x ciclo.sx
        # (pero no si ya hay un subcomando: sextant solve ciclo.sx).
        from pathlib import Path

        tools = {".sx": "hoja", ".sxc": "circuitos", ".sxe": "estructuras"}
        if args and Path(args[-1]).suffix in tools and not set(self.commands) & set(args):
            args = [*args[:-1], tools[Path(args[-1]).suffix], args[-1]]
        return super().parse_args(ctx, args)


app = typer.Typer(
    cls=SheetGroup,
    help=tr("Sextant: calculadora de ingeniería para la terminal."),
    epilog=tr(
        "Ejemplos:\n\n"
        "  sextant                         abre la interfaz en la Hoja\n\n"
        "  sextant ciclo.sx                abre esa hoja (alias: sextant hoja ciclo.sx)\n\n"
        "  sextant solve ciclo.sx          resuelve la hoja como sistema (alias: resolver)\n\n"
        "  sextant latex ciclo.sx          exporta la hoja a LaTeX (ciclo.tex)\n\n"
        "  sextant informe hojas/          sus valores, para citarlos en LaTeX (alias: report)\n\n"
        '  sextant calc "(3+4j)*(2-1j)"    resultado directo\n\n'
        '  sx calc "solve(x^2-4, x)"       alias corto\n\n'
        "  sextant thermo agua P=10 T=300  estado del agua (alias: termo)\n\n"
        "  sextant psychro T=25 HR=50      aire húmedo (alias: psicro)\n\n"
        "  sextant naval                   casco en 3D, hidrostáticas y estabilidad\n\n"
        "  sextant circuits filtro.sxc     dibuja un circuito y da su código circuitikz (alias: circuitos)\n\n"
        "  sextant structures viga.sxe     dibuja una viga o un pórtico y da su código TikZ (alias: estructuras)\n\n"
        "  sextant materials 7075-T6       propiedades y su fuente (alias: materiales)\n\n"
        "  sextant elements                tabla periódica (alias: elementos)\n\n"
        '  sextant units "250 MPa" ksi     cambia de unidad (alias: unidades)\n\n'
        '  sextant plot "x*y, (x,-1,1), (y,-1,1)"  gráfica 2D o 3D\n\n'
        "  sextant --theme ansi-dark       otro tema solo esta vez (el de Ctrl+P se guarda)\n\n"
        "  sextant --lang en               en inglés solo esta vez (el de Ctrl+P se guarda)\n\n"
        "{}", SIGNATURE
    ),
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console(soft_wrap=True, highlight=False)
NOT_FOUND = tr("no existe ese archivo")
error_console = Console(stderr=True, highlight=False)

session_theme: str | None = None   # el tema de --theme: vale solo para esta sesión


def _utf8_output() -> None:
    """En Windows, la salida a un archivo o a otro programa no admite γ, ρ ni ∠ si no es UTF-8."""
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", "-V", help=tr("Muestra la versión y el autor.")),
    theme: str = typer.Option(None, "--theme", help=tr("Tema de la interfaz solo para esta vez "
                                 "(sextant, ansi-dark...). El que eliges con Ctrl+P se guarda.")),
    lang: str = typer.Option(None, "--lang", help=tr("Idioma solo para esta vez: es o en. "
                                "El que eliges con Ctrl+P se guarda.")),
) -> None:
    """Sin subcomando abre la interfaz en la Hoja."""
    global session_theme
    _utf8_output()
    if version:
        console.print(SIGNATURE, markup=False)
        raise typer.Exit()
    if lang is not None and lang not in LANGUAGES:
        error_console.print(tr("[red]Error:[/red] no hay idioma «{}». Idiomas: {}",
                               escape(lang), ', '.join(LANGUAGES)))
        raise typer.Exit(1)
    session_theme = theme
    if theme is not None:
        from sextant.tui.theme import theme_names

        if theme not in theme_names():
            error_console.print(tr("[red]Error:[/red] no hay ningún tema «{}». Temas: {}",
                                   escape(theme), ', '.join(theme_names())))
            raise typer.Exit(1)
    if ctx.invoked_subcommand is None:
        from sextant.tui.app import run

        run(theme=session_theme)


SHEET_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant hoja ciclo.sx   abre la hoja (si no existe, se crea al guardar)\n\n"
    "  sextant ciclo.sx        lo mismo\n\n"
    "En la Hoja: Ctrl+S guarda, Ctrl+O abre otra, Ctrl+G abre la gráfica de la línea\n"
    "y Ctrl+R (o F2) resuelve la hoja entera como un sistema de ecuaciones."
)


def sheet(path: str = typer.Argument(..., help=tr("Archivo .sx de la hoja."))) -> None:
    """Abre la interfaz en la Hoja con un archivo .sx."""
    from sextant.tui.app import run

    run(path=path, theme=session_theme)


app.command("sheet", help=tr(sheet.__doc__), epilog=SHEET_EXAMPLES)(sheet)
app.command("hoja", hidden=True, help=tr(sheet.__doc__), epilog=SHEET_EXAMPLES)(sheet)


SOLVE_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant solve ciclo.sx      tabla con la solución, los bloques y los residuos\n\n"
    "  sextant resolver ciclo.sx   lo mismo\n\n"
    "  sextant solve rankine.sxt   un ciclo termodinámico: sus estados, trabajos, calores y rendimiento\n\n"
    "En el archivo, cada línea con «=» es una ecuación, en cualquier orden.\n"
    "T2 ~ 300 [C] da un valor inicial y 0 <= x2 <= 1 (o x2 >= 0) unos límites."
)


def _solve_cycle(path: str) -> None:
    """sextant solve ciclo.sxt: los resultados del ciclo, en texto."""
    from sextant.cycle_file import read_cycle
    from sextant.cycle_report import report
    from sextant.cycle_solver import solve_cycle

    try:
        cycle = read_cycle(path)
    except (OSError, ValueError) as error:
        reason = NOT_FOUND if isinstance(error, FileNotFoundError) else getattr(error, "strerror", None) or str(error)
        error_console.print(tr("[red]Error:[/red] no se pudo abrir {}: {}", escape(path), escape(reason)))
        raise typer.Exit(1)
    try:
        text = report(solve_cycle(cycle))
    except ValueError as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(text, markup=False, highlight=False, soft_wrap=True)


def solve(path: str = typer.Argument(..., help=tr("Archivo .sx de una hoja o .sxt de un ciclo."))) -> None:
    """Resuelve una hoja .sx como sistema de ecuaciones, o un ciclo .sxt, sin abrir la interfaz."""
    if path.endswith(".sxt"):
        _solve_cycle(path)
        return
    from rich.table import Table

    from rich.text import Text

    from sextant.format import format_result, is_sweep_table, name_parts, pretty_name
    from sextant.sheet import (
        block_rows, newer_format_warning, read_sheet, result_text, solution_rows,
        solution_summary, solve_sheet,
    )
    from sextant.uncertainty import part_rows

    try:
        text, version = read_sheet(path)
    except (OSError, ValueError) as error:   # ValueError: no es texto UTF-8
        reason = NOT_FOUND if isinstance(error, FileNotFoundError) else \
            getattr(error, "strerror", None) or str(error)
        error_console.print(tr("[red]Error:[/red] no se pudo abrir {}: {}",
                               escape(path), escape(reason)))
        raise typer.Exit(1)
    warning = newer_format_warning(version)
    if warning:
        error_console.print(tr("[yellow]Aviso:[/yellow] {}", escape(warning)))
    try:
        results, _, report = solve_sheet(text)
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)

    table = Table(title=tr("Solución de {}", path), title_justify="left", box=None,
                  header_style="bold", pad_edge=False)
    table.add_column(tr("variable"))
    table.add_column(tr("valor"))
    for name, value in solution_rows(report):
        base, tail = name_parts(name)   # W_neto → W y «neto» en tenue, como en la Hoja
        table.add_row(Text.assemble(base, (tail, "dim")), value)
    console.print(table)
    shown = [(n, r) for n, r in enumerate(results, 1)
             if r.kind is None and (r.value is not None or r.error is not None)]
    if shown:   # las líneas sin «=» se evalúan con la solución: «m [kg/h]»
        console.print(tr("\nOtras líneas:"), markup=False)
        for n, r in shown:
            text = f"✗ {r.error}" if r.error is not None else result_text(r)
            console.print(f"  {n:>3}  {r.code}  →  {text}", markup=False)
    parts = [(r.target or r.code, part_rows(r.uncertainty)) for r in results
             if r.uncertainty is not None and not r.uncertainty.written and r.uncertainty.parts]
    if parts:   # de dónde sale cada ±: «P: R 57 % · V 43 %»
        console.print(tr("\nLo que aporta cada dato a la incertidumbre:"), markup=False)
        for name, rows in parts:
            shares = " · ".join(f"{pretty_name(datum)} {share}" for datum, _, share in rows)
            console.print(f"  {pretty_name(name)}: {shares}", markup=False)
    for n, r in enumerate(results, 1):
        if r.warning:
            console.print(tr("⚠ Línea {}: {}", n, r.warning), style="yellow", markup=False)
    for _, r in shown:
        if is_sweep_table(r.value):   # la tabla de un barrido(...), entera
            console.print(f"\n{format_result(r.value)}", markup=False)
    console.print(tr("\nBloques, en el orden en que se resuelven:"), markup=False)
    for row in block_rows(report):
        console.print(f"  {row}", markup=False)
    console.print(f"\n{solution_summary(report)}", markup=False)


app.command("solve", help=tr(solve.__doc__), epilog=SOLVE_EXAMPLES)(solve)
app.command("resolver", hidden=True, help=tr(solve.__doc__), epilog=SOLVE_EXAMPLES)(solve)


LATEX_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant latex ciclo.sx               ciclo.tex, para incluirlo con \\input en tu documento\n\n"
    "  sextant latex ciclo.sx --document    un documento completo, listo para compilar\n\n"
    "  sextant latex ciclo.sx -o cap2.tex   con otro nombre\n\n"
    "  sextant latex viga.sxe               el dibujo de una estructura, en TikZ; con --macros, más corto\n\n"
    "Las gráficas se guardan al lado, en PDF: ciclo-1.pdf, ciclo-2.pdf…\n"
    "Si la hoja necesita Ctrl+R, se resuelve antes. Lo que ya existe no se sobrescribe sin --force."
)


def latex(
    path: str = typer.Argument(..., help=tr("Archivo .sx de una hoja o .sxe de una estructura.")),
    output: str = typer.Option(None, "--output", "-o", help=tr("Archivo .tex (si no, el mismo nombre).")),
    document: bool = typer.Option(False, "--document", "-d",
                                  help=tr("Un documento completo, en lugar de un fragmento.")),
    force: bool = typer.Option(False, "--force", "-f", help=tr("Sobrescribe los archivos que ya existan.")),
    macros: bool = typer.Option(False, "--macros", "-m",
                                help=tr("Solo una estructura: con las macros de sextant_estructuras.sty, que se copia al lado.")),
) -> None:
    """Exporta a LaTeX una hoja .sx, con sus gráficas en PDF, o el dibujo de una estructura .sxe."""
    from pathlib import Path

    if path.endswith(".sxe"):
        _export_structure(path, output or Path(path).with_suffix(".tex"), document, macros, force)
        return
    if macros:
        error_console.print(tr("[red]Error:[/red] --macros solo vale con una estructura, un archivo .sxe"))
        raise typer.Exit(1)
    from sextant.latex import exported_text, prepare_export, write_export
    from sextant.sheet import newer_format_warning, read_sheet

    try:
        text, version = read_sheet(path)
    except (OSError, ValueError) as error:   # ValueError: no es texto UTF-8
        reason = NOT_FOUND if isinstance(error, FileNotFoundError) else \
            getattr(error, "strerror", None) or str(error)
        error_console.print(tr("[red]Error:[/red] no se pudo abrir {}: {}",
                               escape(path), escape(reason)))
        raise typer.Exit(1)
    warning = newer_format_warning(version)
    if warning:
        error_console.print(tr("[yellow]Aviso:[/yellow] {}", escape(warning)))
    try:
        export = prepare_export(text, output or Path(path).with_suffix(".tex"), document,
                                source=Path(path).name)
        write_export(export, overwrite=force)
    except FileExistsError as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        error_console.print(tr("Con --force se sobrescriben."))
        raise typer.Exit(1)
    except (OSError, ValueError) as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(exported_text(export), markup=False)


def _export_structure(path: str, output, document: bool, macros: bool, force: bool) -> None:
    """sextant latex viga.sxe: su dibujo. Antes de cambiar un .sty distinto que ya esté allí, pregunta."""
    from pathlib import Path

    from sextant.structure_file import read_structure
    from sextant.structure_latex import STYLE_FILE, other_style, write_latex
    from sextant.structures import warnings

    try:
        structure = read_structure(path)
    except (OSError, ValueError) as error:
        reason = NOT_FOUND if isinstance(error, FileNotFoundError) else getattr(error, "strerror", None) or str(error)
        error_console.print(tr("[red]Error:[/red] no se pudo abrir {}: {}", escape(path), escape(reason)))
        raise typer.Exit(1)
    try:
        other = other_style(output) if macros and (force or not Path(output).exists()) else None
        if other and not typer.confirm(tr("Ya hay un {} distinto en {}. ¿Lo cambio por el de Sextant?", STYLE_FILE, other.parent)):
            error_console.print(tr("No se ha escrito nada."))
            raise typer.Exit(1)
        written = write_latex(output, structure, document, macros, overwrite=force, replace_style=bool(other))
        for warning in warnings(structure):
            error_console.print(tr("[yellow]Aviso:[/yellow] {}", escape(warning)))
    except FileExistsError as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        error_console.print(tr("Con --force se sobrescribe."))
        raise typer.Exit(1)
    except (OSError, ValueError) as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    names = ", ".join(file.name for file in written[1:])
    console.print(tr("Exportada a {}, con {}", written[0], names) if names else tr("Exportada a {}", written[0]), markup=False)


app.command("latex", help=tr(latex.__doc__), epilog=LATEX_EXAMPLES)(latex)


REPORT_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant informe hojas/           exporta a hojas/sextant.tex las hojas que han cambiado\n\n"
    "  sextant informe hojas/ --check   dice cuáles han cambiado sin exportar, y no escribe nada\n\n"
    "En tu documento, {} en el preámbulo. Después de {}, {} escribe el valor de P de motor.sx.",
    f"\\input{{{tr('hojas')}/sextant}}", tr("\\sxhoja") + "{motor}", "\\sx{P}"
)


def report(
    folder: str = typer.Argument(..., help=tr("Carpeta con las hojas .sx.")),
    check: bool = typer.Option(False, "--check", "-c", help=tr("Solo mira qué hojas han cambiado: no escribe nada.")),
    force: bool = typer.Option(False, "--force", "-f",
                               help=tr("Exporta todas, y sobrescribe lo que se haya cambiado a mano.")),
) -> None:
    """Exporta los valores, las tablas y las gráficas de una carpeta de hojas, para citarlos en LaTeX."""
    from sextant.report import check_folder, export_folder

    try:
        if check:
            changed = check_folder(folder)
            for name, why in changed:
                error_console.print(f"{name}: {why}", markup=False)
            if changed:
                raise typer.Exit(1)
            console.print(tr("Todo está al día"))
            return
        found = export_folder(folder, force)
    except FileExistsError as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        error_console.print(tr("Con --force se sobrescribe."))
        raise typer.Exit(1)
    except (OSError, ValueError) as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    for name, warning in found.warnings:
        error_console.print(tr("[yellow]Aviso:[/yellow] {}", escape(f"{name}, {warning}")))
    if found.done:
        console.print(tr("Exportadas a {}: {}", found.path, ", ".join(found.done)), markup=False)
    if found.same:
        console.print(tr("Sin cambios: {}", ", ".join(found.same)), markup=False)
    if found.removed:
        console.print(tr("Quitadas, porque ya no están: {}", ", ".join(found.removed)), markup=False)
    for name, error in found.errors:
        error_console.print(tr("[red]Error:[/red] {} no se ha exportado, y se queda como estaba: {}",
                               escape(name), escape(error)))
    if found.errors:
        raise typer.Exit(1)


app.command("informe", help=tr(report.__doc__), epilog=REPORT_EXAMPLES)(report)
app.command("report", hidden=True, help=tr(report.__doc__), epilog=REPORT_EXAMPLES)(report)


CALC_EXAMPLES = tr(
    "Ejemplos:\n\n"
    '  sextant calc "(3+4j)*(2-1j)"\n\n'
    '  sextant calc "sqrt(-4)"\n\n'
    '  sextant calc "sqrt(8)"        (aproximado: 2.8284)\n\n'
    '  sextant calc "solve(x^2-2, x)"  (exacto, con SymPy)'
)


def calc(expr: str = typer.Argument(..., help=tr("Expresión a evaluar, entre comillas."))) -> None:
    """Evalúa una expresión y muestra el resultado."""
    from sextant.evaluator import error_text, evaluate, result_warning
    from sextant.format import format_result
    from sextant.sheet import replace_units

    try:
        value = evaluate(replace_units(expr), {})
        warning = result_warning(replace_units(expr), value, {})
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(error_text(error))}")
        raise typer.Exit(1)
    console.print(format_result(value), markup=False)
    if warning:
        console.print(f"⚠ {warning}", style="yellow", markup=False)


app.command("calc", context_settings={"ignore_unknown_options": True},
            help=tr(calc.__doc__), epilog=CALC_EXAMPLES)(calc)


PLOT_EXAMPLES = tr(
    "Ejemplos:\n\n"
    '  sextant plot "sin(x), cos(x), (x, 0, 2*pi)"\n\n'
    '  sextant plot "sin(x)*cos(y), (x, -3, 3), (y, -3, 3)"   (3D: gira con las flechas)\n\n'
    '  sextant plot "rk4(x+y, 0, 1, 0.1, 1), euler(x+y, 0, 1, 0.1, 1)"\n\n'
    "En el visor: ←→ azimut, ↑↓ elevación (Mayús: de 1° en 1°), r vista clásica,\n"
    "e exportar a PDF/SVG/PNG con la vista que se ve, Esc salir.\n\n"
    'Sin visor, en texto: sextant calc "plot(sin(x), (x, 0, 2*pi))"'
)


def plot(args: str = typer.Argument(..., help=tr("Lo que va dentro de plot(...), entre comillas."))) -> None:
    """Abre una gráfica 2D o 3D en el visor; en 3D se gira con el teclado."""
    from sextant.evaluator import error_text, evaluate

    try:
        value = evaluate(f"plot({args})", {})
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(error_text(error))}")
        raise typer.Exit(1)
    from sextant.tui.plot_view import PlotApp

    PlotApp(value, session_theme).run()


app.command("plot", context_settings={"ignore_unknown_options": True},
            help=tr(plot.__doc__), epilog=PLOT_EXAMPLES)(plot)


def _thermo_table(result):
    """Tabla Rich de un estado o una saturación."""
    from rich.table import Table

    from sextant.modules.thermo_format import (
        saturation_notes, saturation_rows, state_rows, thermo_title,
    )

    table = Table(title=thermo_title(result), title_justify="left", box=None,
                  header_style="bold", pad_edge=False)
    if hasattr(result, "phase"):
        for name, side in (("", "left"), (tr("valor"), "right"), (tr("unidad"), "left")):
            table.add_column(name, justify=side)
        for _, label, value, unit in state_rows(result):
            table.add_row(label, value, unit)
    else:
        for name, side in (("", "left"), (tr("líquido (f)"), "right"), (tr("vapor (g)"), "right"),
                           ("fg", "right"), (tr("unidad"), "left")):
            table.add_column(name, justify=side)
        for _, label, f, g, fg, unit in saturation_rows(result):
            table.add_row(label, f, g, fg, unit)
        table.caption = "   ".join(saturation_notes(result)) or None
        table.caption_justify = "left"
    return table


def _show_diagram(make) -> None:
    """Con --file guarda el diagrama y dice dónde; si no, lo abre en el visor."""
    try:
        plot = make()
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    if plot.file:
        console.print(tr("Diagrama guardado en {}", plot.file), markup=False)
        return
    from sextant.tui.plot_view import PlotApp

    PlotApp(plot, session_theme).run()


def thermo(
    fluid: str = typer.Argument(None, help=tr("Fluido: agua, R134a, amoniaco, R454B…")),
    props: list[str] = typer.Argument(None, help=tr("Propiedades: P=10bar T=300C. Con una sola, saturación.")),
    ref: str = typer.Option("ASHRAE", "--ref", help=tr("Referencia de refrigerantes: ASHRAE, IIR o NBP.")),
    show_list: bool = typer.Option(False, "--lista", "--list", help=tr("Muestra los fluidos disponibles.")),
    diagram: str = typer.Option(None, "--diagram", help=tr("Abre el diagrama T-s, p-h, P-v o h-s en el visor.")),
    file: str = typer.Option("", "--file", help=tr("Exporta el diagrama a PDF, SVG o PNG (T-s si no se dice).")),
) -> None:
    """Estado o saturación de un fluido. Sin argumentos abre la pantalla de Termodinámica."""
    from sextant.evaluator import parse_assignments
    from sextant.modules import thermo as th

    if show_list:
        for group, names in th.fluids().items():
            console.print(f"[bold]{group}[/bold] ({len(names)})")
            console.print("  " + ", ".join(names), markup=False)
        return
    if fluid is None:
        from sextant.tui.app import run

        run("thermo", theme=session_theme)
        return
    try:
        values = parse_assignments(props or [])
        if len(values) == 1:
            result = th.saturation(fluid, ref, **values)
        else:
            result = th.state(fluid, ref, **values)
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(_thermo_table(result))
    if diagram or file:
        _show_diagram(lambda: th.diagram(result, diagram or "T-s", file=file))


THERMO_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant thermo agua P=10bar T=300C      vapor sobrecalentado\n\n"
    "  sextant thermo R134a P=2bar x=1         vapor saturado\n\n"
    "  sextant thermo agua P=10                saturación a 10 bar\n\n"
    "  sextant thermo R454B T=-10              mezcla: T de burbuja y de rocío\n\n"
    "  sextant thermo R134a T=0 x=0 --ref IIR  otra referencia\n\n"
    "  sextant thermo --lista                  fluidos disponibles\n\n"
    "  sextant thermo agua P=10 T=300 --diagram p-h         diagrama en el visor\n\n"
    "  sextant thermo agua P=10 T=300 --file ts.pdf         diagrama T-s a PDF\n\n"
    "Sin unidad: T en °C, P en bar, h y u en kJ/kg, s en kJ/kg·K, v en m³/kg."
)
NEGATIVE_VALUES = {"ignore_unknown_options": True}   # T=-10 no es una opción
app.command("thermo", context_settings=NEGATIVE_VALUES,
            help=tr(thermo.__doc__), epilog=THERMO_EXAMPLES)(thermo)
app.command("termo", hidden=True, context_settings=NEGATIVE_VALUES,
            help=tr(thermo.__doc__), epilog=THERMO_EXAMPLES)(thermo)


def table(
    fluid: str = typer.Argument(..., help=tr("Fluido: agua, R134a, amoniaco, R454B…")),
    kind: str = typer.Argument(..., help=tr("satT, satP, sobrecalentado o liquido.")),
    start: str = typer.Argument(..., help=tr("Primer valor (T en °C o P en bar, o con unidad).")),
    stop: str = typer.Argument(..., help=tr("Último valor.")),
    step: str = typer.Argument(..., help=tr("Paso, en la misma unidad.")),
    extra: list[str] = typer.Argument(None, help=tr("P=10 en las tablas de sobrecalentado y líquido.")),
    ref: str = typer.Option("ASHRAE", "--ref", help=tr("Referencia de refrigerantes: ASHRAE, IIR o NBP.")),
) -> None:
    """Tabla tipo Çengel: saturación por T o por P, vapor sobrecalentado o líquido comprimido."""
    from sextant.evaluator import parse_assignments
    from sextant.modules import thermo as th

    try:
        values = parse_assignments(extra or [])
        if set(values) - {"P"}:
            raise ValueError(tr("Solo se admite P=..., para sobrecalentado y líquido"))
        tab = th.table(fluid, kind, start, stop, step, ref, P=values.get("P"))
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    # Texto plano: con muchas columnas, Rich las recortaría con «…» en terminales estrechas.
    from sextant.format import format_result

    console.print(format_result(tab), markup=False)


TABLE_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant table agua satT 0 100 10                  saturación cada 10 °C\n\n"
    "  sextant table agua satP 1 10 1                    saturación de 1 a 10 bar\n\n"
    "  sextant table agua sobrecalentado 200 600 50 P=10 vapor a 10 bar\n\n"
    "  sextant table agua liquido 20 260 20 P=5MPa       líquido comprimido\n\n"
    "  sextant tabla R134a satT -40 40 5                 refrigerante (alias: tabla)\n\n"
    "En las de saturación, el rango es de T (satT) o de P (satP). Máximo 200 filas."
)
app.command("table", context_settings=NEGATIVE_VALUES,
            help=tr(table.__doc__), epilog=TABLE_EXAMPLES)(table)
app.command("tabla", hidden=True, context_settings=NEGATIVE_VALUES,
            help=tr(table.__doc__), epilog=TABLE_EXAMPLES)(table)


def psychro(
    props: list[str] = typer.Argument(None, help=tr("Dos datos: T=25 HR=50. Opcional: P=95kPa o altitud=1500.")),
    diagram: bool = typer.Option(False, "--diagram", help=tr("Abre el diagrama psicrométrico en el visor.")),
    file: str = typer.Option("", "--file", help=tr("Exporta el diagrama psicrométrico a PDF, SVG o PNG.")),
) -> None:
    """Estado del aire húmedo. Sin argumentos abre la pantalla de Psicrometría."""
    from sextant.evaluator import parse_assignments
    from sextant.format import format_result
    from sextant.modules import psychro as ps

    if not props:
        from sextant.tui.app import run

        run("psychro", theme=session_theme)
        return
    try:
        values = parse_assignments(props)
        P = values.pop("P", None)
        altitude = values.pop("altitud", None)
        state = ps.air(P=P, altitude=altitude, **values)
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(format_result(state), markup=False)
    if diagram or file:
        _show_diagram(lambda: ps.diagram(state, file=file))


PSYCHRO_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant psychro T=25 HR=50              aire a 1 atm\n\n"
    "  sextant psychro T=30 Twb=22             con la temperatura húmeda\n\n"
    "  sextant psychro T=25 HR=50 altitud=1500 a 1500 m (atmósfera estándar)\n\n"
    "  sextant psicro T=20 W=8g/kg P=95kPa     alias en español\n\n"
    "  sextant psychro T=30 HR=50 --diagram    diagrama en el visor\n\n"
    "  sextant psychro T=30 HR=50 --file carta.pdf   diagrama a PDF\n\n"
    "Datos: T, Twb (húmeda), Tdp (rocío), HR (%), W (kg/kg a.s.), h (kJ/kg a.s.), v (m³/kg a.s.).\n\n"
    "Sin unidad: T en °C y P en kPa. Los procesos (mezcla, batería...) se calculan en la Hoja."
)
app.command("psychro", context_settings=NEGATIVE_VALUES,
            help=tr(psychro.__doc__), epilog=PSYCHRO_EXAMPLES)(psychro)
app.command("psicro", hidden=True, context_settings=NEGATIVE_VALUES,
            help=tr(psychro.__doc__), epilog=PSYCHRO_EXAMPLES)(psychro)


NAVAL_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant naval                      abre la pantalla con un casco de ejemplo\n\n"
    "  sextant --theme ansi-dark naval    con otro tema\n\n"
    "Flechas o ratón giran el casco, + y - acercan, g/G sube y baja G, a/d escora, c corta,\n"
    "1-7 cambia de vista (2: plano de formas), t enseña las tablas, h lo envía a la Hoja y Esc vuelve a ella."
)


def naval() -> None:
    """Ingeniería naval: casco en 3D con K, B, G y M, hidrostáticas y estabilidad."""
    from sextant.tui.app import run

    run("naval", theme=session_theme)


app.command("naval", help=tr(naval.__doc__), epilog=NAVAL_EXAMPLES)(naval)


CIRCUITS_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant circuits               abre el editor, vacío\n\n"
    "  sextant circuits filtro.sxc    abre ese circuito (si no existe, se crea al guardar)\n\n"
    "  sextant filtro.sxc             lo mismo\n\n"
    "Se dibuja con el teclado o el ratón. Ctrl+S guarda, Ctrl+L copia el código circuitikz\n"
    "y Esc vuelve a la Hoja."
)


def circuits(path: str = typer.Argument(None, help=tr("Archivo .sxc del circuito."))) -> None:
    """Editor de circuitos: se dibujan y salen en código circuitikz."""
    from sextant.tui.app import run

    run("circuits", path, theme=session_theme)


app.command("circuits", help=tr(circuits.__doc__), epilog=CIRCUITS_EXAMPLES)(circuits)
app.command("circuitos", hidden=True, help=tr(circuits.__doc__), epilog=CIRCUITS_EXAMPLES)(circuits)


STRUCTURES_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant structures             abre el editor, vacío\n\n"
    "  sextant structures viga.sxe    abre esa estructura (si no existe, se crea al guardar)\n\n"
    "  sextant viga.sxe               lo mismo\n\n"
    "  sextant latex viga.sxe         su código, sin abrir el editor\n\n"
    "Se dibuja con el teclado o el ratón. Ctrl+S guarda, Ctrl+L copia el código TikZ, p abre el PDF\n"
    "y Esc vuelve a la Hoja."
)


def structures(path: str = typer.Argument(None, help=tr("Archivo .sxe de la estructura."))) -> None:
    """Editor de estructuras: vigas, pórticos y arcos con sus cargas, en código TikZ."""
    from sextant.tui.app import run

    run("structures", path, theme=session_theme)


app.command("structures", help=tr(structures.__doc__), epilog=STRUCTURES_EXAMPLES)(structures)
app.command("estructuras", hidden=True, help=tr(structures.__doc__), epilog=STRUCTURES_EXAMPLES)(structures)


ELEMENTS_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant elements           abre la tabla periódica\n\n"
    "  sextant elements Fe        las propiedades del hierro (también: hierro o 26)\n\n"
    "Flechas o ratón eligen, escribir un símbolo lleva a él, espacio cambia entre la tabla\n"
    "normal y la ampliada, Enter lo envía a la Hoja y Esc vuelve a ella."
)


def elements(
    name: str = typer.Argument("", help=tr("Símbolo, nombre o número atómico. Sin él, abre la tabla.")),
) -> None:
    """Tabla periódica: los 118 elementos y sus propiedades."""
    if not name:
        from sextant.tui.app import run

        run("elements", theme=session_theme)
        return
    from sextant.format import format_result
    from sextant.modules.elements import element

    try:
        result = element(name)
    except ValueError as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(format_result(result), markup=False)


app.command("elements", help=tr(elements.__doc__), epilog=ELEMENTS_EXAMPLES)(elements)
app.command("elementos", hidden=True,
            help=tr(elements.__doc__), epilog=ELEMENTS_EXAMPLES)(elements)


def materials(
    name: str = typer.Argument("", help=tr("Material: 7075-T651, 4130, Ti-6Al-4V… (o parte del nombre).")),
    index: str = typer.Option("", "--index", help=tr("Ordena por un índice de Ashby: E^0.5/rho.")),
    where: str = typer.Option("", "--where", help=tr("Filtro: \"rho<3000 and Sy>300\".")),
    top: int = typer.Option(10, "--top", help=tr("Cuántos materiales salen en el ranking.")),
    t: str = typer.Option(None, "--t", help=tr("Espesor de la pieza: 10mm, 0.5in.")),
    basis: str = typer.Option("", "--basis", help=tr("Base del dato: A, B, S o media.")),
    direction: str = typer.Option("", "--direction", help=tr("Metales: L, LT o ST. Compuestos y maderas: 1 (fibra) o 2.")),
    temp: float = typer.Option(None, "--temp", help=tr("Compuestos: temperatura del ensayo, en °C.")),
    wet: bool = typer.Option(False, "--wet", help=tr("Compuestos: ensayos con humedad. Maderas: en verde.")),
    curve: bool = typer.Option(False, "--curve", help=tr("Abre su curva de tensión-deformación.")),
    bibtex: bool = typer.Option(False, "--bibtex", help=tr("Referencia del material en BibTeX.")),
    diagram: str = typer.Option("", "--diagram", help=tr("Abre un diagrama de Ashby: E-rho, Sy-rho, Sy-E.")),
    file: str = typer.Option("", "--file", help=tr("Exporta el diagrama a PDF, SVG o PNG.")),
) -> None:
    """Materiales: propiedades, filtros e índices de Ashby, siempre con su fuente."""
    from sextant.format import format_result
    from sextant.modules import materials as mat

    if not any((name, index, where, diagram, file)):
        from sextant.tui.app import run

        run("materials", theme=session_theme)
        return

    def card():
        return mat.material(name, t=t, basis=basis, direction=direction, temp=temp, wet=wet)

    if curve:
        _show_diagram(lambda: mat.stress_strain(card(), file))
        return
    if diagram or file:
        _show_diagram(lambda: mat.ashby(diagram or "E-rho", index, where, file))
        return
    try:
        if index:
            result = mat.rank(index, where, top, name)
        elif not name or where:
            result = mat.find(name, where)
        else:
            result = mat.reference(card(), bibtex=True) if bibtex else card()
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(format_result(result), markup=False)


MATERIALS_EXAMPLES = tr(
    "Ejemplos:\n\n"
    "  sextant materials                                 abre el catálogo\n\n"
    "  sextant materials 7075-T651 --t 10mm              ficha del material\n\n"
    "  sextant materials AS4/3501-6 --temp 93 --wet      un compuesto, en caliente y con humedad\n\n"
    "  sextant materials 7075-T651 --curve               su curva de tensión-deformación\n\n"
    "  sextant materials Ti-6Al-4V --bibtex              su referencia, para la bibliografía\n\n"
    '  sextant materials --where "rho<3000 and Sy>400"   los que cumplen un filtro\n\n'
    '  sextant materials --where "sea>=3 and St>=300"    en agua de mar y con 300 MPa a tracción\n\n'
    '  sextant materials --index "E^0.5/rho" --top 5     ranking: viga rígida y ligera\n\n'
    '  sextant materials --diagram E-rho --index "E^0.5/rho"   diagrama de Ashby\n\n'
    "  sextant materials --diagram Sy-rho --file sy.pdf  el diagrama, a PDF\n\n"
    "Tus datos: archivos CSV en ~/.config/sextant/materials/"
)
app.command("materials", help=tr(materials.__doc__), epilog=MATERIALS_EXAMPLES)(materials)
app.command("materiales", hidden=True,
            help=tr(materials.__doc__), epilog=MATERIALS_EXAMPLES)(materials)


def units(
    value: str = typer.Argument(..., help=tr("Número con su unidad, entre comillas: \"250 MPa\".")),
    unit: str = typer.Argument(..., help=tr("Unidad a la que se pasa: ksi.")),
) -> None:
    """Cambia un valor de unidad."""
    from sextant.format import format_result
    from sextant.modules.units import change_unit

    try:
        result = change_unit(value, unit)
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(format_result(result), markup=False)


UNITS_EXAMPLES = tr(
    "Ejemplos:\n\n"
    '  sextant units "250 MPa" ksi          36.259 ksi\n\n'
    '  sextant units "1200 cfm" m3/h        caudal\n\n'
    '  sextant units "1 Btu/lb-R" kJ/kg-K   el guion multiplica, como en EES\n\n'
    "  sextant units 25C F                  C y F son grados si las dos son temperaturas\n\n"
    '  sextant unidades "3 TR" kW           lo mismo (alias: unidades)'
)
app.command("units", context_settings=NEGATIVE_VALUES,
            help=tr(units.__doc__), epilog=UNITS_EXAMPLES)(units)
app.command("unidades", hidden=True, context_settings=NEGATIVE_VALUES,
            help=tr(units.__doc__), epilog=UNITS_EXAMPLES)(units)
