"""Kat file parser reference syntax tests."""

import pytest
from finesse.script import KatParserError


def test_reference(parser):
    """Test parameter reference syntax."""
    parser.parse(
        """
    l l1
    l l2 (
        P=&l1.P
    )
    """
    )


def test_default_reference(parser):
    """Test that references to elements (and not their model parameters) return their default."""
    model = parser.parse(
        """
    var myvar 180
    l l1
    l l2 (
        P=&l1.P
        phase=&myvar
    )
    """
    )

    assert model.l2.phase.eval() == 180


def test_reference_to_element_without_default_parameter_invalid(parser):
    """Test that references to elements without default model parameters is invalid."""
    with pytest.raises(
        ValueError,
        match=r"l1 cannot be referenced because Laser has no default model parameter",
    ):
        parser.parse(
            """
        l l1
        l l2 (
            P=&l1.P
            phase=&l1
        )
        """
        )


def test_non_existent_reference_parameter_invalid(parser):
    """Test a component parameter that references a non-existent component is invalid."""
    with pytest.raises(
        KatParserError, match=r"Element 'l2' does not exist in the model"
    ):
        parser.parse(
            """
            l l1 (
                P=&l2.P
            )
        """
        )


def test_self_reference_parameter_invalid(parser):
    """Test a component parameter that references itself is invalid."""
    with pytest.raises(
        KatParserError, match=r"Cannot set value of l1.P to refer to itself"
    ):
        parser.parse(
            """
            l l1 (
                P=&l1.P
            )
        """
        )
