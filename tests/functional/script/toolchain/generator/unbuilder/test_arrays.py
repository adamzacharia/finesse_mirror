import pytest
from ...data import ARRAYS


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


@pytest.mark.parametrize("expected,array", ARRAYS)
def test_array(unbuilder, element_dump, fake_element_cls, array, expected):
    script = unbuilder.unbuild(
        element_dump(
            "fake_element", fake_element_cls, fake_element_cls("myel", a=array)
        )
    )
    reference = f"fake_element myel a={expected}"
    assert script == reference
