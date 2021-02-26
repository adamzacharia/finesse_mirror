from textwrap import dedent
from finesse.model import Model
from finesse.script.spec import KatSpec


_MODEL = Model()
_SPEC = KatSpec()

# Supported kat script operators.
BINARY_OPERATORS = _SPEC.binary_operators
UNARY_OPERATORS = _SPEC.unary_operators
CONSTANTS = _SPEC.constants
EXPRESSION_FUNCTIONS = _SPEC.expression_functions

# Names that cannot be used for elements.
RESERVED_NAMES = {*dir(_MODEL), *_SPEC.reserved_names}


def dedent_multiline(text):
    """Dedent multiline text, stripping preceding and succeeding newlines.

    This is useful for specifying multiline strings in tests without having to compensate for the
    indentation.
    """
    return dedent(text).strip()
