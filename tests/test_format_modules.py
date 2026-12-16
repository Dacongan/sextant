"""El reparto de format.py: cada resultado de un módulo lo reconoce un solo *_format.py."""

from sextant.format import module_formatters


def _name(formatter) -> str:
    """thermo_format, psychro_format... (el archivo de la función)."""
    return formatter.__module__.rsplit(".", 1)[-1]


def test_formatters_are_in_alphabetical_order():
    names = [_name(f) for f in module_formatters()]
    assert names == sorted(names)
    assert {"psychro_format", "thermo_format"} <= set(names)


def test_exactly_one_formatter_claims_each_result():
    from sextant.modules.psychro import air, process
    from sextant.modules.thermo import saturation, state, table

    examples = {
        "estado de termo": (state("agua", P=10, T=300), "thermo_format"),
        "saturación": (saturation("agua", P=10), "thermo_format"),
        "tabla": (table("agua", "satT", 100, 200, 50), "thermo_format"),
        "estado de aire": (air(T=30, HR=50), "psychro_format"),
        "proceso de psicro": (process(air(T=30, HR=80), air(T=14, HR=100), "10 m^3/min"),
                              "psychro_format"),
    }
    for label, (value, owner) in examples.items():
        claimed = [_name(f) for f in module_formatters() if f(value) is not None]
        assert claimed == [owner], label
