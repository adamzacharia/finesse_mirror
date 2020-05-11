"""Kat file parser analysis parsing tests."""

import pytest
from finesse.script import KatParserError
from ....util import assert_actions_equivalent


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
    assert_actions_equivalent(model_with.analysis, model_without.analysis)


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
    assert model.analysis.parameter == model.analysis.parameter1 == model.m1.phi
    assert model.analysis.mode == model.analysis.mode1 == "lin"
    assert model.analysis.start == model.analysis.start1 == 0
    assert model.analysis.stop == model.analysis.stop1 == 90
    assert model.analysis.steps == model.analysis.steps1 == 100
    assert model.analysis.name == "myxaxis"
    # FIXME: test pre_step, etc. too - see #93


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
            xaxis (L0.P lin 10 100 20 name="myxaxis")
        )
    """
    )
    # First xaxis.
    assert (
        model.analysis.args[0].parameter
        == model.analysis.args[0].parameter1
        == model.m1.R
    )
    assert model.analysis.args[0].mode == model.analysis.args[0].mode1 == "lin"
    assert model.analysis.args[0].start == model.analysis.args[0].start1 == 0
    assert model.analysis.args[0].stop == model.analysis.args[0].stop1 == 1
    assert model.analysis.args[0].steps == model.analysis.args[0].steps1 == 10
    assert model.analysis.args[0].name == "xaxis"

    # Second xaxis.
    assert (
        model.analysis.args[1].parameter
        == model.analysis.args[1].parameter1
        == model.L0.P
    )
    assert model.analysis.args[1].mode == model.analysis.args[1].mode1 == "lin"
    assert model.analysis.args[1].start == model.analysis.args[1].start1 == 10
    assert model.analysis.args[1].stop == model.analysis.args[1].stop1 == 100
    assert model.analysis.args[1].steps == model.analysis.args[1].steps1 == 20
    assert model.analysis.args[1].name == "myxaxis"

    # FIXME: test pre_step, etc. too - see #93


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
            xaxis L0.P lin 10 100 20 name="myxaxis"
        )
    """
    )
    # First xaxis.
    assert (
        model.analysis.args[0].parameter
        == model.analysis.args[0].parameter1
        == model.m1.R
    )
    assert model.analysis.args[0].mode == model.analysis.args[0].mode1 == "lin"
    assert model.analysis.args[0].start == model.analysis.args[0].start1 == 0
    assert model.analysis.args[0].stop == model.analysis.args[0].stop1 == 1
    assert model.analysis.args[0].steps == model.analysis.args[0].steps1 == 10
    assert model.analysis.args[0].name == "xaxis"

    # Second xaxis.
    assert (
        model.analysis.args[1].parameter
        == model.analysis.args[1].parameter1
        == model.L0.P
    )
    assert model.analysis.args[1].mode == model.analysis.args[1].mode1 == "lin"
    assert model.analysis.args[1].start == model.analysis.args[1].start1 == 10
    assert model.analysis.args[1].stop == model.analysis.args[1].stop1 == 100
    assert model.analysis.args[1].steps == model.analysis.args[1].steps1 == 20
    assert model.analysis.args[1].name == "myxaxis"

    # FIXME: test pre_step, etc. too - see #93
