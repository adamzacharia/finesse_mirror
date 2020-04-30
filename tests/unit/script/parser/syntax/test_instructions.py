"""Kat file parser instruction syntax tests."""

import pytest
from finesse.script import KatParserError


def test_components_with_no_name_invalid(parser, mock_parser_fakebuild):
    """Test components with no name throw an error."""
    with pytest.raises(KatParserError):
        parser.parse("l 1")
    with pytest.raises(KatParserError):
        parser.parse("l 1 l1")
    with pytest.raises(KatParserError):
        parser.parse("l 1 k1=1")


def test_detectors_with_no_name_invalid(parser, mock_parser_fakebuild):
    """Test detectors with no name throw an error."""
    with pytest.raises(KatParserError):
        parser.parse(
            """
        l l1
        pd l1.p1.o
        """
        )
