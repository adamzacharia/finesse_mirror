import re
import pytest
from finesse.script.exceptions import KatScriptError
from finesse.symbols import OPERATORS, FUNCTIONS


@pytest.fixture
def compiler(compiler, fake_element_cls, fake_binop_cls, fake_unop_cls):
    compiler.spec.register_element(("fake_element",), fake_element_cls)
    # Have to use real Finesse operators here because the builder matches against Finesse
    # operations.
    compiler.spec.binary_operators["+"] = OPERATORS["__add__"]
    compiler.spec.unary_operators["-"] = FUNCTIONS["neg"]

    return compiler


@pytest.mark.parametrize(
    "value", ("1", "-1", "1+1", "(1+1)", "'string'", "none", "inf", "-inf", "1.5+2e5j"),
)
def test_invalid_keyword_argument(compiler, value):
    """Test keyword arguments that don't exist in the Python constructor cause an error.

    Error handler uses the parsed value object so we have to check different types of value.
    """
    error = (
        f"\nline 1: 'fake_element' got an unexpected keyword argument 'c'\n"
        f"-->1: fake_element myelement c={value}\n"
        f"                             ^"
    )
    with pytest.raises(KatScriptError, match=re.escape(error)):
        compiler.compile(f"fake_element myelement c={value}")
