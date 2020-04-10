# pylint: disable=no-member

"""Kat file parser model building tests."""

import pytest
from finesse.parse import KatParserError


@pytest.mark.xfail(reason="No detection of non-existent targets yet - see #55")
def test_non_existent_reference_parameter_invalid(parser):
    """Test a component parameter that references a non-existent component is invalid."""
    parser.parse("l l1 (P=&l2.P)")

    with pytest.raises(KatParserError):
        parser.build()


@pytest.mark.xfail(reason="No detection of self-references yet - see #55")
def test_self_reference_parameter_invalid(parser):
    """Test a component parameter that references itself is invalid."""
    parser.parse("l l1 (P=&l1.P)")

    with pytest.raises(KatParserError):
        parser.build()
