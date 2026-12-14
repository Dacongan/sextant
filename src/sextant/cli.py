"""Línea de comandos: `sextant` abre la TUI y `sextant calc "<expr>"` responde al momento."""

import typer
from rich.console import Console
from rich.markup import escape

app = typer.Typer(
    help="Sextant: calculadora de ingeniería para la terminal.",
    epilog=(
        "Ejemplos:\n\n"
        "  sextant                         abre la interfaz\n\n"
        '  sextant calc "(3+4j)*(2-1j)"    resultado directo\n\n'
        '  sx calc "solve(x^2-4, x)"       alias corto'
    ),
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console(soft_wrap=True, highlight=False)
error_console = Console(stderr=True, highlight=False)


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """Sin subcomando abre la interfaz en la pestaña Calc."""
    if ctx.invoked_subcommand is None:
        error_console.print("La interfaz aún no está disponible. Usa: sextant calc \"<expr>\"")


@app.command(
    context_settings={"ignore_unknown_options": True},
    epilog=(
        "Ejemplos:\n\n"
        '  sextant calc "(3+4j)*(2-1j)"\n\n'
        '  sextant calc "sqrt(-4)"\n\n'
        '  sextant calc "sqrt(8)"        (aproximado: 2.8284)\n\n'
        '  sextant calc "solve(x^2-2, x)"  (exacto, con SymPy)'
    ),
)
def calc(expr: str = typer.Argument(..., help="Expresión a evaluar, entre comillas.")) -> None:
    """Evalúa una expresión y muestra el resultado."""
    from sextant.evaluator import evaluate
    from sextant.format import format_result

    try:
        value = evaluate(expr, {})
    except Exception as error:
        error_console.print(f"[red]Error:[/red] {escape(str(error))}")
        raise typer.Exit(1)
    console.print(format_result(value), markup=False)
