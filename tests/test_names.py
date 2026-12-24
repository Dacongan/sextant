import re

import pytest

from sextant.english import ENGLISH
from sextant.evaluator import SHORTCUTS, evaluate, parse_assignments, reserved_names
from sextant.format import format_result
from sextant.menu import completions, signature_hint
from sextant.names import ENGLISH_NAMES
from sextant.sheet import evaluate_sheet, solve_sheet


def values(text: str) -> list:
    results, _ = evaluate_sheet(text)
    assert [r.error for r in results] == [None] * len(results)
    return [r.value for r in results]


def test_english_names_exist_and_are_new():
    assert set(ENGLISH_NAMES.values()) <= set(SHORTCUTS)
    # «rank» ya era un atajo. Los demás no están reservados: pueden ser variables.
    assert set(ENGLISH_NAMES) & reserved_names() == {"rank"}


@pytest.mark.parametrize("english, spanish", [
    ("state('Water', P=10 [bar], T=300 [C]).h", "estado('Water', P=10 [bar], T=300 [C]).h"),
    ("ideal_gas('Air', P=1 [bar], T=300 [K]).h", "gas_ideal('Air', P=1 [bar], T=300 [K]).h"),
    ("air(T=25 [C], RH=50).W", "aire(T=25 [C], HR=50).W"),
    ("air(T=25 [C], RH=50).RH", "aire(T=25 [C], HR=50).HR"),
    ("air(T=25 [C], RH=50).RH [%]", "aire(T=25 [C], HR=50).HR [%]"),
    ("humidify(air(T=25 [C], RH=30), 1 [kg/s], RH=50).water",
     "humidificar(aire(T=25 [C], HR=30), 1 [kg/s], HR=50).water"),
    ("rank([1 2; 2 4])", "rango([1 2; 2 4])"),
    ("antiderivative(x^2)", "primitiva(x^2)"),
])
def test_same_result_with_both_names(english, spanish):
    a, b = values(f"{english}\n{spanish}")
    assert a == b


def test_english_names_can_be_variables():
    """Una hoja de antes que use «air» o «state» como variable sigue funcionando."""
    air, state, total, h = values("air = 3\nstate = 5\nair*state\n"
                                  "state('Water', P=10 [bar], T=300 [C]).h")
    assert (air, state, total) == (3, 5, 15)
    assert h.magnitude == pytest.approx(3051.6, abs=0.1)


def test_english_names_as_unknowns_of_a_system():
    results = solve_sheet("table + state = 10\ntable - state = 2\n"
                          "h = state('Water', P=table*1 [bar], x=1).h")[0]
    assert results[2].value.magnitude == pytest.approx(
        evaluate("estado('Water', P=6, x=1).h", {}).magnitude)


def test_sweep_in_english():
    sheet = "P1 = 10 [bar]\nh = state('Water', P=P1, x=1).h\nsweep(P1, 1 [bar], 9 [bar], h, n=3)"
    english = solve_sheet(sheet)[0][2]
    spanish = solve_sheet(sheet.replace("sweep", "barrido"))[0][2]
    assert english.error is None
    assert format_result(english.value) == format_result(spanish.value)


def test_command_line_data_in_english():
    assert parse_assignments(["RH=50", "altitude=1500"]) == {"HR": "50", "altitud": "1500"}


def test_tab_completes_the_other_language_too():
    assert completions("esta") == ["estabilidad", "estado"]
    assert completions("stab") == ["stability"]
    assert "Estado" in signature_hint("state")


def test_translations_only_name_functions_that_exist():
    """Los textos en inglés hablan de sweep(...) o state(...): tienen que existir."""
    known = reserved_names() | set(ENGLISH_NAMES)
    named = {name for text in ENGLISH.values() for name in re.findall(r"\b([a-z_]\w+)\(", text)}
    assert named <= known
