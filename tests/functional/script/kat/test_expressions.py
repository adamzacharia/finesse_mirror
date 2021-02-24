"""Kat builder expression unit tests."""

import pytest
from ..util import dedent_multiline
from .data import CONSTANTS, EAGER_EXPRESSIONS


@pytest.mark.parametrize("name,constant", CONSTANTS)
def test_constants(builder, name, constant):
    model = builder.build(f"var myvar {name}")
    assert model.myvar.value.value == constant


@pytest.mark.parametrize("number,expected", EAGER_EXPRESSIONS)
def test_expressions_eager(builder, number, expected):
    """Expressions that should be eagerly evaluated."""
    model = builder.build(f"var myvar {number}")
    assert model.myvar.value.value == expected


@pytest.mark.parametrize(
    "script,attr,expected",
    (
        (
            dedent_multiline(
                """
                var order 2
                modulator mod1 10M 0.1 1+&order.value
                """
            ),
            "mod1.order",
            3,
        ),
    ),
)
def test_expressions_with_info_parameter_arguments(builder, script, attr, expected):
    """Test that info parameter arguments can be referenced in expressions.

    See #130 and !57.
    """
    model = builder.build(script)
    assert model.reduce_get_attr(attr) == expected
