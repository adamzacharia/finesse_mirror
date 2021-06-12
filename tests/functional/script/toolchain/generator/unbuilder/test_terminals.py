import pytest
from finesse.script.generator import ElementContainer
from ...data import NONE, BOOLEANS, STRINGS, INTEGERS, FLOATS, IMAGINARIES


@pytest.fixture
def unbuilder(unbuilder, fake_element_noparam_cls):
    unbuilder.spec.register_element(
        ("fake_noparam",),
        {"setter": fake_element_noparam_cls, "getter": fake_element_noparam_cls},
    )
    return unbuilder


@pytest.mark.parametrize("keyword_defaults", (True, False))
@pytest.mark.parametrize(
    "_,expected,arg", NONE + BOOLEANS + STRINGS + INTEGERS + FLOATS + IMAGINARIES
)
def test_terminal_value(
    unbuilder, fake_element_noparam_cls, model, _, expected, arg, keyword_defaults
):
    """Values like ints, floats, strings; those without additional dependencies."""
    script = unbuilder.unbuild(
        ElementContainer(fake_element_noparam_cls("myelement", arg)),
        keyword_defaults=keyword_defaults,
    )
    # If a is none, it won't get generated if keyword_defaults is False.
    a = f" a={expected}" if (expected != "none" or keyword_defaults) else ""
    bdefault = " b=none" if keyword_defaults else ""
    assert script == f"fake_noparam myelement{a}{bdefault}"
