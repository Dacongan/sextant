import inspect

import pytest

from sextant.evaluator import SHORTCUTS
from sextant.menu import (
    call_text, catalog, common_prefix, completions, label, quote, signature_hint,
)
from sextant.modules import calculus, odes, phasors, stats
from sextant.sheet import evaluate_sheet


def test_catalog_categories_in_menu_order():
    assert list(catalog()) == ["Termodinámica", "Gas ideal", "Psicrometría", "Complejos", "Trifásica",
                               "Sistemas", "Cálculo", "EDOs", "Laplace", "Estadística", "Naval", "Secciones", "Vigas", "Tensiones", "Pandeo", "Materiales", "Química",
                               "Gráficas",
                               "Unidades"]


def test_catalog_uses_first_sheet_name_in_definition_order():
    menu = {category: [name for name, _ in entries] for category, entries in catalog().items()}
    assert menu["Complejos"] == ["pol", "rect", "par", "power", "roots", "conj", "re", "im"]
    assert menu["Termodinámica"] == ["estado", "tabla"]
    assert menu["Gas ideal"] == ["gas_ideal"]
    assert "euler_exp" not in menu["EDOs"] and menu["EDOs"][:2] == ["edo", "euler"]
    assert menu["Gráficas"] == ["plot", "diagrama"]
    assert menu["Unidades"] == ["convert", "converttemp"]


def test_catalog_hides_agua_sat_and_unidad():
    names = {name for entries in catalog().values() for name, _ in entries}
    assert not names & {"agua", "sat", "unidad"}


def test_every_function_in_the_menu_is_a_sheet_name():
    for entries in catalog().values():
        for name, func in entries:
            assert SHORTCUTS[name] is func
            assert label(func)   # todas tienen docstring para la etiqueta


def test_quote():
    assert quote("R134a") == "'R134a'"
    assert quote("'R134a'") == "'R134a'"
    assert quote("y'' + 4*y = 0") == '"y\'\' + 4*y = 0"'


def test_call_text_positional_and_var_args():
    assert call_text("pol", phasors.polar, ["3+4j"]) == "pol(3+4j)"
    assert call_text("par", phasors.par, ["10, 10"]) == "par(10, 10)"


def test_call_text_skips_empty_optionals_and_names_the_rest():
    # ci_mean(data=None, conf, sigma=None, ...): sin data, conf va por su nombre.
    text = call_text("ic_media", stats.ci_mean, ["", "0.95", "", "10", "2", "25"])
    assert text.startswith("ic_media(conf=0.95, ")
    assert "sigma" not in text


def test_call_text_quotes_str_params():
    text = call_text("edo", odes.solve_ode, ["y' = y", ""])
    assert text == "edo(\"y' = y\")"
    assert call_text("integral", calculus.definite, ["x**2", "0", "1", "x"]) == \
        "integral(x**2, 0, 1, x)"


def test_call_text_missing_required():
    with pytest.raises(ValueError, match="Falta el valor de z"):
        call_text("pol", phasors.polar, [""])


def test_call_text_is_reproducible_in_the_sheet():
    line = "r1 = " + call_text("rect", phasors.rect, ["10", "-30"])
    results, session = evaluate_sheet(line, {})
    assert results[0].error is None
    assert session["r1"] == pytest.approx(phasors.rect(10, -30))


def test_preview_works_like_the_sheet():
    from sextant.menu import preview

    session = {"a": 2}
    assert preview("a * 10 [bar]", session).to("bar").magnitude == pytest.approx(20)
    assert session == {"a": 2}
    solution = preview('edo("y\'\' + 4*y = 0", "y(0)=1, y\'(0)=0")', {})
    assert "cos(2*x)" in str(solution)


def test_completions_and_common_prefix():
    assert completions("rk4") == ["rk4", "rk4_sis"]
    assert completions("") == []
    assert completions("zzz") == []
    assert common_prefix(["contraste_media", "contraste_medias"]) == "contraste_media"
    assert common_prefix([]) == ""


def test_signature_hint():
    assert signature_hint("pol") == "pol(z: complex)  Binómica → polar (módulo, ángulo en grados)"


def test_convert_form_writes_the_units_as_text():
    func = dict(catalog()["Unidades"])["convert"]
    assert call_text("convert", func, ["m3/h", "L/s"]) == "convert('m3/h', 'L/s')"


def test_search_functions_in_every_category():
    from sextant.menu import search

    menu = catalog()
    names = [name for name, _ in search(menu, "media")]
    assert names[:2] == ["media", "ic_media"] and "describir" in names      # antes, las del nombre
    assert "limite" in [name for name, _ in search(menu, "LÍMITE")]
    assert {"flotacion", "estabilidad"} <= {name for name, _ in search(menu, "naval")}
    assert search(menu, "nadaquever") == []


def test_every_example_belongs_to_a_parameter():
    from sextant.menu import EXAMPLES

    params = {(name, param) for entries in catalog().values() for name, func in entries
              for param in inspect.signature(func).parameters}
    for key in EXAMPLES:
        assert key in params or key in {param for _, param in params}, key
