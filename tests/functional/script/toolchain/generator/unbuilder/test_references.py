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


def test_reference(unbuilder, fake_element_cls, model):
    model.add(fake_element_cls("myel1"))
    model.add(fake_element_cls("myel2"))
    model.myel1.a = 1 - model.myel1.b.ref
    model.myel2.a = model.myel1.a.ref
    model.myel2.b = model.myel1.b.ref
    assert unbuilder.unbuild(model) == dedent_multiline(
        """
        fake_element myel1 a=(1-&myel1.b) b=none
        fake_element myel2 a=&myel1.a b=&myel1.b
        """
    )
