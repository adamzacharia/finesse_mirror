"""Kat file parser analysis parsing tests."""

import pytest
from finesse.script import KatParserError
from ....util import actions_equivalent


def test_no_namespace(parser):
    """Test that kat script with actions specified with and without "model" are equivalent."""
    model_with = parser.parse(
        """
    mirror m1
    analysis xaxis m1.phi lin 0 90 100 name=myxaxis
    """
    )
    model_without = parser.parse(
        """
    mirror m1
    xaxis m1.phi lin 0 90 100 name=myxaxis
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


def test_parallel_actions__parentheses(parser):
    """Test that kat script with parallel actions with parentheses parse correctly."""
    model = parser.parse(
        """
        l L0 P=1

        s s0 L0.p1 m1.p1
        m m1 T=1-&m1.R R=0

        pd P m1.p2.o

        parallel (
            xaxis (m1.R lin 0 1 10)
            xaxis (L0.P lin 0 1 10)
        )
    """
    )
    # FIXME: check more properties of the analysis here
    # - needs properties available on actions - see #93
    assert model.analysis.args[0].name == "xaxis"
    assert model.analysis.args[1].name == "xaxis"


@pytest.mark.xfail(
    reason="Nested analyses without parentheses are not supported - see #126. Before v1.0 we "
    "should document this fact and convert this test to check for a thrown exception instead."
)
def test_parallel_actions__no_parentheses(parser):
    """Test that kat script with parallel actions without parentheses parse correctly.

    Parsing of parallel actions without parentheses requires a precedence rule in the parser to
    work correctly.
    """
    model = parser.parse(
        """
        l L0 P=1

        s s0 L0.p1 m1.p1
        m m1 T=1-&m1.R R=0

        pd P m1.p2.o

        parallel (
            xaxis m1.R lin 0 1 10
            xaxis L0.P lin 0 1 10
        )
    """
    )
    # FIXME: check more properties of the analysis here
    # - needs properties available on actions - see #93
    assert model.analysis.args[0].name == "xaxis"
    assert model.analysis.args[1].name == "xaxis"
