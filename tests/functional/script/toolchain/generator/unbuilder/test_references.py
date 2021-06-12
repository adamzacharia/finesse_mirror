import pytest
from finesse.symbols import OPERATORS
from ......util import dedent_multiline


@pytest.fixture
def unbuilder(unbuilder, fake_element_cls):
    unbuilder.spec.register_element(
        ("fake_element",), {"setter": fake_element_cls, "getter": fake_element_cls}
    )
    unbuilder.spec.binary_operators["-"] = OPERATORS["__sub__"]
    return unbuilder


@pytest.mark.parametrize("keyword_defaults", (True, False))
def test_reference(unbuilder, fake_element_cls, model, keyword_defaults):
    model.add(fake_element_cls("myel1"))
    model.add(fake_element_cls("myel2"))
    model.myel1.a = 1 - model.myel1.b.ref
    model.myel2.a = model.myel1.a.ref
    model.myel2.b = model.myel1.b.ref
    script = unbuilder.unbuild(model, keyword_defaults=keyword_defaults)
    defaults = " b=none" if keyword_defaults else ""
    assert script == dedent_multiline(
        f"""
        fake_element myel1 a=(1-&myel1.b){defaults}
        fake_element myel2 a=&myel1.a b=&myel1.b
        """
    )
