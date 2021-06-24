import pytest
from ...data import NONE, BOOLEANS, STRINGS, INTEGERS, FLOATS, IMAGINARIES


# Override default element to take one argument.
@pytest.fixture
def fake_element_cls():
    class FakeElement:
        def __init__(self, name, a):
            self.name = name
            self.a = a

    return FakeElement


@pytest.fixture
def spec(spec, fake_element_adapter_factory, fake_element_cls):
    spec.register_element(fake_element_adapter_factory(fake_element_cls))
    return spec


@pytest.mark.parametrize(
    "_,expected,arg", NONE + BOOLEANS + STRINGS + INTEGERS + FLOATS + IMAGINARIES
)
def test_terminal_value(unbuilder, element_dump, fake_element_cls, _, expected, arg):
    """Values like ints, floats, strings; those without additional dependencies."""
    script = unbuilder.unbuild(
        element_dump("fake_element", fake_element_cls, fake_element_cls("myel", a=arg))
    )
    reference = f"fake_element myel a={expected}"
    assert script == reference
