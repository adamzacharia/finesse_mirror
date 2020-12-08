"""Test parsing of beam property detectors."""

import pytest
from finesse.detectors.bpdetector import BP_KEYWORDS


@pytest.mark.parametrize("keyword,expected", BP_KEYWORDS.items())
def test_beam_property_detector(parser, keyword, expected):
    """Test that beam property detector properties parse correctly."""
    model = parser.parse(
        f"""
        m m1 R=0.99 T=0.01
        bp m1bp {keyword} m1.p2.o
        """
    )

    assert model.m1bp.prop == expected
