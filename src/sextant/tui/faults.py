"""Que un fallo de Sextant al calcular o exportar no cierre la app: sale como un mensaje y se sigue trabajando."""

from collections.abc import Callable

from sextant.i18n import tr

RERAISE = False     # los tests lo ponen a True, para que un fallo sea un error y no pase por un mensaje más


class Fault(ValueError):
    """Un fallo de Sextant, con un texto para enseñarlo."""


def safely(work: Callable, *args, still: str = tr("El circuito sigue abierto")):
    """Llama a work(*args). `still` dice qué no se ha perdido. Los errores previstos (ValueError y OSError) salen igual; los demás, como un Fault."""
    try:
        return work(*args)
    except (OSError, ValueError):
        raise
    except Exception as error:
        if RERAISE:
            raise
        raise Fault(tr("es un fallo de Sextant, no tuyo ({}). {}", f"{type(error).__name__}: {error}", still)) from error
