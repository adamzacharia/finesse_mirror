import pytest
from finesse.script.generator import ElementContainer
from ...data import ARRAYS


@pytest.fixture
def unbuilder(unbuilder, fake_element_noparam_cls):
    unbuilder.spec.register_element(
        ("fake_noparam",),
        {"setter": fake_element_noparam_cls, "getter": fake_element_noparam_cls},
    )
    return unbuilder


@pytest.mark.parametrize("keyword_defaults", (True, False))
@pytest.mark.parametrize("expected,array", ARRAYS)
def test_array(
    unbuilder, fake_element_noparam_cls, model, array, expected, keyword_defaults
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_noparam_cls("myel1", a=array)),
        keyword_defaults=keyword_defaults,
    )
    defaults = " b=none" if keyword_defaults else ""
    reference = f"fake_noparam myel1 a={expected}{defaults}"
    assert script == reference
