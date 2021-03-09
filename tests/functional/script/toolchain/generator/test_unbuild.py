import pytest
from ..data import NONE, BOOLEANS, STRINGS, INTEGERS, FLOATS, IMAGINARIES
from finesse.symbols import OPERATORS, FUNCTIONS


@pytest.fixture
def unbuilder(unbuilder, fake_element_noparam_cls):
    unbuilder.spec.register_element(("fake_noparam",), fake_element_noparam_cls)
    unbuilder.spec.binary_operators["+"] = OPERATORS["__add__"]
    unbuilder.spec.unary_operators["+"] = FUNCTIONS["pos"]
    unbuilder.spec.unary_operators["-"] = FUNCTIONS["neg"]

    return unbuilder


@pytest.mark.parametrize(
    "_,expected,arg", NONE + BOOLEANS + STRINGS + INTEGERS + FLOATS + IMAGINARIES
)
def test_terminal(unbuilder, fake_element_noparam_cls, model, _, expected, arg):
    """Values like ints, floats, strings; those without additional dependencies."""
    model.add(fake_element_noparam_cls("myelement", arg))
    assert unbuilder.unbuild(model) == f"fake_noparam myelement a={expected} b=none"


@pytest.mark.parametrize(
    "name,args,kwargs,expected",
    (
        ("myelement", [], {}, "fake_noparam myelement a=none b=none"),
        ("myelement", [None], {}, "fake_noparam myelement a=none b=none"),
        ("myelement", [None, None], {}, "fake_noparam myelement a=none b=none"),
        ("myelement", [None], {"b": None}, "fake_noparam myelement a=none b=none"),
        ("myelement", [], {"a": None}, "fake_noparam myelement a=none b=none"),
        ("myelement", [], {"b": None}, "fake_noparam myelement a=none b=none"),
        (
            "myelement",
            [],
            {"a": None, "b": None},
            "fake_noparam myelement a=none b=none",
        ),
        ("myelement", [1], {}, "fake_noparam myelement a=1 b=none"),
        ("myelement", [1, 2], {}, "fake_noparam myelement a=1 b=2"),
        ("myelement", [], {"a": 1}, "fake_noparam myelement a=1 b=none"),
        ("myelement", [], {"a": 1, "b": 2}, "fake_noparam myelement a=1 b=2"),
    ),
)
def test_element(
    unbuilder, fake_element_noparam_cls, model, name, args, kwargs, expected
):
    model.add(fake_element_noparam_cls(name, *args, **kwargs))
    assert unbuilder.unbuild(model) == expected
