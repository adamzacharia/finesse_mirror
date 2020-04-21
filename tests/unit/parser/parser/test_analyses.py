"""Kat file parser analysis (action tree) building tests."""

import pytest
from finesse.parse import KatParserError

# TODO: check all analysis types defined in the parser.


def test_script_with_single_xaxis_analysis(parser):
    """Test that a kat script with an xaxis analysis builds a model with said xaxis analysis."""
    parser.parse(
        """
    mirror m1
    xaxis m1.phi lin 0 90 100 name=myxaxis
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert model.analysis.name == "myxaxis"


def test_script_with_single_x2axis_analysis(parser):
    """Test that a kat script with an x2axis analysis builds a model with said x2axis analysis."""
    parser.parse(
        """
    mirror m1
    mirror m2
    x2axis m1.phi lin 0 90 100 m2.phi lin 0 180 200 name=myxaxis
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert model.analysis.name == "myxaxis"


def test_script_with_single_x3axis_analysis(parser):
    """Test that a kat script with an x3axis analysis builds a model with said x3axis analysis."""
    parser.parse(
        """
    mirror m1
    mirror m2
    mirror m3
    x3axis m1.phi lin 0 90 100 m2.phi lin 0 180 200 m3.phi lin 0 180 200 name=myxaxis
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert model.analysis.name == "myxaxis"


def test_script_with_single_abcd_analysis(parser):
    """Test that a kat script with an abcd analysis builds a model with said abcd analysis."""
    parser.parse(
        """
    mirror m1
    mirror m2
    space s1 m1.p1 m2.p1
    cavity cav1 m1.p1.o m1.p1.i
    abcd from_node=m1.p1.o to_node=m1.p1.i name=myabcd
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert model.analysis.name == "myabcd"


def test_script_with_nested_analysis__serial(parser):
    """Test that a kat script with a serial analysis builds a model with said serial analysis."""
    parser.parse(
        """
    mirror m1
    mirror m2
    serial (
        xaxis (
            m1.phi lin 0 90 100 name=myxaxis1
        )
        xaxis (
            m2.phi lin 0 90 100 name=myxaxis2
        )
    )
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert len(model.analysis.args) == 2


def test_script_with_nested_analysis__parallel(parser):
    """Test that a kat script with a parallel analysis builds a model with said parallel \
    analysis."""
    parser.parse(
        """
    mirror m1
    mirror m2
    parallel (
        xaxis (
            m1.phi lin 0 90 100 name=myxaxis1
        )
        xaxis (
            m2.phi lin 0 90 100 name=myxaxis2
        )
    )
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert len(model.analysis.args) == 2


def test_script_with_multiple_nested_analysis(parser):
    """Test that a kat script with a multiple levels of nesting works."""
    parser.parse(
        """
    mirror m1
    mirror m2
    parallel (
        xaxis (
            m1.phi lin 0 90 100
        )
        parallel(
            serial (
                xaxis (
                    m1.phi lin 0 90 100
                )
                xaxis (
                    m2.phi lin 0 90 100
                )
            )
        )
        serial(
            parallel (
                xaxis (
                    m1.phi lin 0 90 100
                )
                xaxis (
                    m2.phi lin 0 90 100
                )
            )
        )
    )
    """
    )
    model = parser.build()
    # FIXME: check more properties of analysis here - but not yet available - see #93
    assert len(model.analysis.args) == 3


def test_script_with_multiple_actions_is_invalid(parser):
    """Test that a kat script with multiple actions throws an error.

    Scripts should combine actions in serial() or parallel().
    """
    with pytest.raises(KatParserError):
        parser.parse(
            """
        mirror m1
        xaxis m1.phi lin 0 90 100 name=myxaxis
        xaxis m1.phi lin 0 90 100 name=myxaxis
        """
        )
        parser.build()
