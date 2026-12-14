from typer.testing import CliRunner

from sextant.cli import app

runner = CliRunner()


def test_calc_complex():
    result = runner.invoke(app, ["calc", "(3+4j)*(2-1j)"])
    assert result.exit_code == 0
    assert "10 + 5j" in result.output


def test_calc_leading_minus_is_not_an_option():
    result = runner.invoke(app, ["calc", "-2+3"])
    assert result.exit_code == 0
    assert result.output.strip() == "1"


def test_calc_invalid_expression():
    result = runner.invoke(app, ["calc", "2+"])
    assert result.exit_code != 0
    assert "Sintaxis no válida" in result.output


def test_help_has_examples():
    result = runner.invoke(app, ["calc", "--help"])
    assert result.exit_code == 0
    assert "Ejemplos" in result.output
