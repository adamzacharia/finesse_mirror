"""Kat file parser analysis parsing tests."""

import pytest
from finesse.script import KatParserError
from ....util import actions_equivalent


def test_no_namespace(parser):
    """Test that kat script with actions specified with and without "model" are equivalent."""
    model_with = parser.parse(
        """
    mirror m1
    model analysis xaxis m1.phi lin 0 90 100 name=myxaxis
    """
    )
    model_without = parser.parse(
        """
    mirror m1
    analysis xaxis m1.phi lin 0 90 100 name=myxaxis
    """
    )
    assert actions_equivalent(model_with.analysis, model_without.analysis)


def test_script_with_multiple_actions_is_invalid(parser):
    """Test that a kat script with multiple actions throws an error.

    Scripts should combine actions in serial() or parallel().
    """
    with pytest.raises(KatParserError):
        parser.parse(
            """
        mirror m1
        analysis xaxis m1.phi lin 0 90 100 name=myxaxis
        analysis xaxis m1.phi lin 0 90 100 name=myxaxis
        """
        )


def test_default_analysis(parser):
    """Test that noxaxis is added as an analysis if none is specified."""
    model = parser.parse("model lambda 1550e-9")
    assert model.analysis.name == "noxaxis"


def test_script_with_nested_analysis(parser):
    """Test that a kat script with a two level nested analysis builds correctly."""
    model = parser.parse(
        """
        mirror m1
        analysis xaxis (
            m1.phi lin 0 90 100
            pre_step=beam_trace(name="My Beam Trace")
            post_step=abcd("My ABCD")
            on_complete=plot(name="My Plot")
            name="myxaxis"
        )
    """
    )
    # FIXME: check more properties of the analysis here
    # - needs properties available on actions - see #93
    assert model.analysis.name == "myxaxis"
