"""Kat file generator custom function tests."""

from finesse.element import CONSTANTS
from finesse.components import Laser
from finesse.script.generator import KatGenerator


def test_custom_function_registration__one_arg(
    model, mock_katspec_instance, custom_function_1
):
    """Test that registering a custom function with one argument works."""
    mock_katspec_instance.register_function("custom_function", custom_function_1)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(
        Laser(
            "l1", P=mock_katspec_instance.functions["custom_function"](CONSTANTS["pi"])
        )
    )

    assert "laser l1 P=custom_function(pi)" in generator.dump(model)
    assert "laser l1 P=custom_function(pi) f=0 phase=0" in generator.dump(
        model, full=True
    )


def test_custom_function_registration__two_args(
    model, mock_katspec_instance, custom_function_2
):
    """Test that registering a custom function with two arguments works."""
    mock_katspec_instance.register_function("custom_function", custom_function_2)
    # NOTE: don't use a fixture for generator; instantiate it again here so it uses the mock KatSpec
    # instance.
    generator = KatGenerator()

    model.add(
        Laser(
            "l1",
            P=mock_katspec_instance.functions["custom_function"](
                CONSTANTS["pi"], CONSTANTS["pi"]
            ),
        )
    )

    assert "laser l1 P=custom_function(pi, pi)" in generator.dump(model)
    assert "laser l1 P=custom_function(pi, pi) f=0 phase=0" in generator.dump(
        model, full=True
    )
