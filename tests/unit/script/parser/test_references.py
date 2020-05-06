"""Kat file parser reference syntax tests."""

import pytest
from finesse.script import KatParserError


def test_reference(parser):
    """Test parameter reference syntax."""
    parser.parse(
        """
    l l1
    l l2 ( P=&l1.P )
    """
    )


@pytest.mark.xfail(reason="No detection of non-existent targets yet - see #55")
def test_non_existent_reference_parameter_invalid(parser):
    """Test a component parameter that references a non-existent component is invalid."""
    with pytest.raises(KatParserError):
        parser.parse("l l1 (P=&l2.P)")


@pytest.mark.xfail(reason="No detection of self-references yet - see #55")
def test_self_reference_parameter_invalid(parser):
    """Test a component parameter that references itself is invalid."""
    with pytest.raises(KatParserError):
        parser.parse("l l1 (P=&l1.P)")
