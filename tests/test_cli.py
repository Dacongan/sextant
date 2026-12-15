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


def test_thermo_state():
    result = runner.invoke(app, ["thermo", "agua", "P=10bar", "T=300C"])
    assert result.exit_code == 0
    assert "vapor sobrecalentado" in result.output
    assert "3051.6" in result.output


def test_thermo_saturation_with_one_property():
    result = runner.invoke(app, ["termo", "agua", "P=10"])
    assert result.exit_code == 0
    assert "179.88" in result.output and "líquido (f)" in result.output


def test_thermo_reference_option():
    result = runner.invoke(app, ["thermo", "R134a", "T=0", "x=0", "--ref", "IIR"])
    assert result.exit_code == 0
    assert "referencia IIR" in result.output and " 200 " in result.output


def test_thermo_error():
    result = runner.invoke(app, ["thermo", "kriptonita", "P=1", "T=20"])
    assert result.exit_code == 1
    assert "Fluido desconocido" in result.output


def test_thermo_list_and_help():
    result = runner.invoke(app, ["thermo", "--lista"])
    assert result.exit_code == 0 and "R454B" in result.output
    result = runner.invoke(app, ["thermo", "--help"])
    assert "Ejemplos" in result.output
