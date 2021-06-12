import pytest
from finesse.symbols import FUNCTIONS, OPERATORS
from finesse.script.generator import ElementContainer


@pytest.fixture
def unbuilder(
    unbuilder,
    fake_element_cls,
    fake_element_noparam_cls,
    fake_detector_cls,
    fake_analysis_cls,
):
    unbuilder.spec.register_element(
        ("fake_element",), {"setter": fake_element_cls, "getter": fake_element_cls}
    )
    unbuilder.spec.binary_operators["-"] = OPERATORS["__sub__"]
    unbuilder.spec.unary_operators["-"] = FUNCTIONS["neg"]
    unbuilder.spec.expression_functions["sin"] = FUNCTIONS["sin"]
    unbuilder.spec.expression_functions["arctan2"] = FUNCTIONS["arctan2"]

    return unbuilder


@pytest.mark.parametrize("keyword_defaults", (True, False))
@pytest.mark.parametrize(
    "function,expected",
    (
        (FUNCTIONS["neg"](1), "-1"),
        (FUNCTIONS["sin"](1), "sin(1)"),
        (FUNCTIONS["arctan2"](1, 2), "arctan2(1, 2)"),
    ),
)
def test_expression_function(
    unbuilder, fake_element_cls, model, function, expected, keyword_defaults
):
    script = unbuilder.unbuild(
        ElementContainer(fake_element_cls("myel1", a=function)),
        keyword_defaults=keyword_defaults,
    )
    defaults = " b=none" if keyword_defaults else ""
    assert script == f"fake_element myel1 a={expected}{defaults}"
