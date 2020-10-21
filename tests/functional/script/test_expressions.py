"""Test that generated kat script for expressions parses back into equivalent expressions."""

import pytest
from finesse import Model
from finesse.components import Laser
from finesse.symbols import Constant
from ...util import assert_parameters_equivalent


@pytest.mark.parametrize(
    "expression,expected",
    (
        # Standard precendence.
        (Constant(2) + Constant(3) * Constant(4), 14),
        (Constant(3) * Constant(4) + Constant(2), 14),
        (Constant(3) + Constant(5) ** Constant(2), 28),
        (Constant(3) * Constant(5) ** Constant(2), 75),
        # Bracket-enforced precendence.
        ((Constant(3) * Constant(5)) ** Constant(2), 225),
        ((Constant(2) + Constant(3)) * Constant(4), 20),
    ),
)
def test_expression_precedence(parser, generator, expression, expected):
    """Test that expression precedence is respected by the generator."""
    model = Model()
    model.add(Laser("l1", P=expression))

    script = generator.dump(model)
    parsed_model = parser.parse(script)

    assert_parameters_equivalent(model.l1.P, parsed_model.l1.P, expected=expected)
