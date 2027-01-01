import io
import os
import subprocess
import sys

from typer.testing import CliRunner

from sextant import cli
from sextant.cli import app

runner = CliRunner()


def test_calc_complex():
    result = runner.invoke(app, ["calc", "(3+4j)*(2-1j)"])
    assert result.exit_code == 0
    assert "10 + 5j" in result.output


def test_calc_improper_integral():
    result = runner.invoke(app, ["calc", "integral(exp(-x), 0, inf)"])
    assert result.exit_code == 0
    assert "∞" in result.output


def test_calc_leading_minus_is_not_an_option():
    result = runner.invoke(app, ["calc", "-2+3"])
    assert result.exit_code == 0
    assert result.output.strip() == "1"


def test_calc_invalid_expression():
    result = runner.invoke(app, ["calc", "2+"])
    assert result.exit_code != 0
    assert "Sintaxis no válida" in result.output


def test_calc_and_solve_warn_when_the_ideal_gas_is_liquid(tmp_path):
    warning = "⚠ el fluido real es líquido en estas condiciones: el modelo de gas ideal no vale"
    path = tmp_path / "hoja.sx"
    path.write_text("h1 = gas_ideal('agua', T=20 [C], P=10 [bar]).h\n", encoding="utf-8")
    result = runner.invoke(app, ["calc", "gas_ideal('agua', T=20, P=10).h"])
    assert result.exit_code == 0 and warning in " ".join(result.output.split())
    result = runner.invoke(app, ["solve", str(path)])
    assert result.exit_code == 0
    assert warning.replace("⚠", "⚠ Línea 1:") in " ".join(result.output.split())
    assert "⚠" not in runner.invoke(app, ["calc", "gas_ideal('aire', T=300 [K], P=1)"]).output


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


def test_table_command():
    result = runner.invoke(app, ["table", "agua", "sobrecalentado", "200", "300", "100", "P=10"])
    assert result.exit_code == 0
    assert "Vapor sobrecalentado a 10 bar" in result.output
    assert "sat 179.88" in result.output and "2828.3" in result.output


def test_table_alias_negative_values_and_no_truncation():
    result = runner.invoke(app, ["tabla", "R134a", "satT", "-40", "-20", "10"])
    assert result.exit_code == 0
    assert "…" not in result.output
    assert "225.86" in result.output


def test_table_errors():
    result = runner.invoke(app, ["table", "agua", "sobrecalentado", "200", "300", "50"])
    assert result.exit_code == 1 and "presión" in result.output
    result = runner.invoke(app, ["table", "agua", "satT", "0", "10", "5", "T=3"])
    assert result.exit_code == 1 and "Solo se admite P" in result.output


def test_psychro_state():
    result = runner.invoke(app, ["psychro", "T=30", "HR=50"])
    assert result.exit_code == 0
    assert "Aire húmedo" in result.output and "kg/kg a.s." in result.output
    assert "22.001" in result.output   # T húmeda


def test_psychro_alias_altitude_and_error():
    result = runner.invoke(app, ["psicro", "T=25", "HR=50", "altitud=1500"])
    assert result.exit_code == 0 and "84.556" in result.output
    result = runner.invoke(app, ["psychro", "T=25"])
    assert result.exit_code == 1 and "dos datos" in result.output
    assert "Ejemplos" in runner.invoke(app, ["psychro", "--help"]).output


def test_version_shows_author():
    from sextant import AUTHOR, __version__

    for flag in ("--version", "-V"):
        result = runner.invoke(app, [flag])
        assert result.exit_code == 0
        assert __version__ in result.output and AUTHOR in result.output
        assert "github.com/Dacongan" in result.output
    assert AUTHOR in runner.invoke(app, ["--help"]).output


def test_readme_badge_shows_the_current_version():
    from pathlib import Path

    from sextant import __version__

    root = Path(__file__).parent.parent
    assert f'alt="Version {__version__}"' in (root / "README.md").read_text(encoding="utf-8")
    assert f'alt="Versión {__version__}"' in (root / "README.es.md").read_text(encoding="utf-8")
    assert f"\nversion: {__version__}\n" in (root / "CITATION.cff").read_text(encoding="utf-8")


def test_calc_plot_as_text():
    result = runner.invoke(app, ["calc", "plot(-x**2, (x, -1, 1))"])
    assert result.exit_code == 0 and "-x**2" in result.output


def test_plot_command_error():
    result = runner.invoke(app, ["plot", "x+y+z"])
    assert result.exit_code != 0 and "Demasiadas variables" in result.output


def test_sx_file_opens_the_sheet(monkeypatch):
    import sextant.tui.app as tui

    calls = []
    monkeypatch.setattr(tui, "run", lambda tool="", path=None, theme=None: calls.append(path))
    assert runner.invoke(app, ["ciclo.sx"]).exit_code == 0
    assert runner.invoke(app, ["hoja", "otra.sx"]).exit_code == 0
    assert calls == ["ciclo.sx", "otra.sx"]
    assert "2" in runner.invoke(app, ["calc", "1+1"]).output   # los subcomandos siguen igual


def test_sxc_file_opens_the_circuit_editor(monkeypatch):
    import sextant.tui.app as tui

    calls = []
    monkeypatch.setattr(tui, "run", lambda tool="", path=None, theme=None: calls.append((tool, path)))
    for args in (["filtro.sxc"], ["circuits", "filtro.sxc"], ["circuitos"]):
        assert runner.invoke(app, args).exit_code == 0
    assert calls == [("circuits", "filtro.sxc")] * 2 + [("circuits", None)]


def test_sxe_file_opens_the_structure_editor(monkeypatch):
    import sextant.tui.app as tui

    calls = []
    monkeypatch.setattr(tui, "run", lambda tool="", path=None, theme=None: calls.append((tool, path)))
    for args in (["viga.sxe"], ["structures", "viga.sxe"], ["estructuras"]):
        assert runner.invoke(app, args).exit_code == 0
    assert calls == [("structures", "viga.sxe")] * 2 + [("structures", None)]


def test_thermo_diagram_to_file(tmp_path):
    path = tmp_path / "ph.pdf"
    result = runner.invoke(app, ["thermo", "agua", "P=10bar", "T=300C",
                                 "--diagram", "p-h", "--file", str(path)])
    assert result.exit_code == 0 and path.exists()
    assert "Diagrama guardado en" in result.output and "3051" in result.output


def test_thermo_diagram_bad_kind():
    result = runner.invoke(app, ["thermo", "agua", "P=10", "T=300", "--diagram", "x-y",
                                 "--file", "x.pdf"])
    assert result.exit_code == 1 and "Diagrama desconocido" in result.output


def test_psychro_diagram_to_file(tmp_path):
    path = tmp_path / "carta.svg"
    result = runner.invoke(app, ["psychro", "T=30", "HR=50", "--file", str(path)])
    assert result.exit_code == 0 and path.exists()


def test_solve_command(tmp_path):
    path = tmp_path / "gas.sx"
    path.write_text('"Gas ideal"\nP*V = W\nW = 30 [kJ]\nP = 5 [bar]\nV [L]\n', encoding="utf-8")
    result = runner.invoke(app, ["solve", str(path)])
    assert result.exit_code == 0
    assert "0.06 m³" in result.output
    assert "5  V [L]  →  60 l" in result.output
    assert "3 incógnitas en 3 bloques" in result.output
    assert runner.invoke(app, ["resolver", str(path)]).exit_code == 0   # alias


def test_solve_command_shows_subscripts_without_underscore(tmp_path):
    path = tmp_path / "ciclo.sx"
    path.write_text("W_neto = Q_1 - (2 [kJ])\nQ_1 = 5 [kJ]\n", encoding="utf-8")
    result = runner.invoke(app, ["solve", str(path)])
    assert result.exit_code == 0
    assert "Wneto" in result.output and "Q₁" in result.output


def test_solve_command_errors(tmp_path):
    path = tmp_path / "mal.sx"
    path.write_text("a = 1\nb = 1/0\n", encoding="utf-8")
    result = runner.invoke(app, ["solve", str(path)])
    assert result.exit_code == 1 and "Línea 2: División por cero" in result.output
    result = runner.invoke(app, ["solve", str(tmp_path / "no-existe.sx")])
    assert result.exit_code == 1 and "no se pudo abrir" in result.output


def test_solve_command_newer_format(tmp_path):
    path = tmp_path / "futura.sx"
    path.write_text("// sx-format: 4 · Sextant 9.0.0\nx + 1 = 3\n", encoding="utf-8")
    result = runner.invoke(app, ["solve", str(path)])
    assert result.exit_code == 0
    assert "Aviso:" in result.output and "usa el formato 4" in result.output
    assert "solo lee hasta el 3" in result.output


def test_units_command():
    result = runner.invoke(app, ["units", "250 MPa", "ksi"])
    assert result.exit_code == 0 and "36.259 ksi" in result.output
    result = runner.invoke(app, ["unidades", "-40 C", "F"])
    assert result.exit_code == 0 and "-40 °F" in result.output


def test_units_command_errors():
    result = runner.invoke(app, ["units", "250 MPa", "m"])
    assert result.exit_code == 1 and "No se puede pasar" in result.output


def test_naval_opens_its_screen(monkeypatch):
    import sextant.tui.app as tui

    calls = []
    monkeypatch.setattr(tui, "run", lambda tool="", path=None, theme=None: calls.append(tool))
    assert runner.invoke(app, ["naval"]).exit_code == 0
    assert calls == ["naval"]


def test_calc_accepts_units():
    result = runner.invoke(app, ["calc", "3 [m] * 2 [kN]"])
    assert result.exit_code == 0 and "6 kN·m" in result.output


# --- Salida a un archivo o a otro programa en Windows (cp1252 en vez de UTF-8) ---

def run_with_cp1252(code):
    return subprocess.run([sys.executable, "-c", code], capture_output=True,
                          env={**os.environ, "PYTHONIOENCODING": "cp1252"})


def test_output_is_utf8_even_with_cp1252():
    result = run_with_cp1252("from sextant.cli import app; "
                             "app(['thermo', 'Water', 'P=10bar', 'T=300C'])")
    assert result.returncode == 0, result.stderr.decode("utf-8", "replace")
    assert "γ" in result.stdout.decode("utf-8")


def test_importing_the_cli_does_not_change_the_streams():
    result = run_with_cp1252("import sys, sextant.cli; print(sys.stdout.encoding, sys.stderr.encoding)")
    assert result.stdout.split() == [b"cp1252", b"cp1252"]


def test_utf8_output_ignores_streams_that_cannot_change(monkeypatch):
    monkeypatch.setattr(sys, "stdout", None)
    monkeypatch.setattr(sys, "stderr", io.StringIO())
    cli._utf8_output()
