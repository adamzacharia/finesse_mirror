# pylint: disable=no-member

"""Kat file parser reference syntax tests."""

import pytest
from finesse.parse import KatParserError


def test_reference(parser):
    """Test parameter reference syntax."""
    parser.parse("l l1 (P=&l2.P)")
