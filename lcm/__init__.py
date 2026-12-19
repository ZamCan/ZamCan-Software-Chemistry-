from .intent import ChemicalIntent, IntentKind
from .parser import parse
# The small offline router can load without the equation and element catalogs.
def __getattr__(name):
    if name in {"Interpretation", "interpret"}:
        from . import interpreter
        return getattr(interpreter, name)
    raise AttributeError(name)

__all__ = [
    "ChemicalIntent",
    "IntentKind",
    "Interpretation",
    "parse",
    "interpret",
]
