import pytest
from finesse.script.generator import ElementContainer
from ...data import ARRAYS


@pytest.fixture
def spec(spec, fake_element_noparam_cls):
    spec.register_element(
        ("fake_noparam",),
        {"setter": fake_element_noparam_cls, "getter": fake_element_noparam_cls},
    )
    return spec


@pytest.mark.parametrize("defaults", (True, False))
@pytest.mark.parametrize("expected,array", ARRAYS)
def test_array(unbuilder, fake_element_noparam_cls, model, array, expected, defaults):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_noparam_cls("myel1", a=array)), defaults=defaults,
    )
    defaults = " b=none" if defaults else ""
    reference = f"fake_noparam myel1 a={expected}{defaults}"
    assert script == reference
